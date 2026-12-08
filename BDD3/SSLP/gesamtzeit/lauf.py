"""Gesamtzeit bis zum Optimum mit Abbruchregel der Wurzel, Stufe 1 auf |S| = 200 (Protokoll `reihung/PROTOKOLL.md`,
Abschnitte „Hauptgröße Gesamtzeit …“ und „Lauf Gesamtzeit, Stufe 1“).

Je Arm und Instanz ein Job aus zwei Prozessen (wie `kipppunkt.lauf`):
1. `wurzel`: der Wirt rechnet ohne eingebaute Regel bis zu seinem eigenen Ende (3.600 s Wirtsuhr, kein_cut bzw.
   RLS-Frühabbruch nur im Arm `cl`); danach alle Zeilen des Masters nach `cuts.npz`.
2. `bnc`: Stände an den Gitterpunkten der Abbruchregel (ΔLB je Phase < g, Phase = |S| bearbeitete Szenarien bzw.
   eine RLS-Runde) und am Ende; B&C (`kipppunkt.bnc`) je Stand von der kleinsten zur größten Lücke, Leiterregel wie im
   Kipppunkt-Lauf.

Arme: NLrb σ 0,1 (Orakel-Cache des Laufs |S| = 200 bis 1 %, danach frisch), σ 0,3 (frisch), NRLS σ 0,1 (RLS mit
zentrierter Suche Z3 um λ' = gestörtes λ*, frisch, mit Cache für den Wiederanlauf), Lbb, RLS ohne Frühabbruch (Regel),
RLS wie veröffentlicht (Frühabbruch, nur der Stand am Ende zählt).

Aufruf aus BDD3/SSLP (Umgebung .venv-g10):
  python -m gesamtzeit.lauf alle [--instanzen s200 | a,b] [--arme …] [--pool-orakel 6] [--pool-wirt 12]
                                 [--orakel-pool 8] [--bnc-limit 3600] [--zeit 3600] [--label gesamtzeit]
  python -m gesamtzeit.lauf alle --fortsetzen <lauf>
  python -m gesamtzeit.lauf bericht <lauf>
Ausgabe: gesamtzeit/laeufe/<zeit>_<label>/<arm>/<instanz>/ (auftrag.json, ergebnis.json, verlauf.jsonl, cuts.npz,
staende.json, bnc.jsonl, orakel_cache.jsonl, stdout.log).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "laeufe"
NLRB, S03, NRLS = "reih_zent_b0.05_s0.1", "reih_zent_b0.05_s0.3", "nrls_s0.1"
ARME = [S03, NRLS, NLRB, "lg", "cl_regel", "cl"]
NAMEN = {NLRB: "NLrb", S03: "NLrb σ 0,3", NRLS: "NRLS σ 0,1", "lg": "Lbb", "cl_regel": "RLS (Regel)",
         "cl": "RLS (veröffentlicht)"}
GITTER = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
ZIELE = GITTER + ["ende"]
QUELLE = SSLP / "reihung" / "laeufe" / "20261205-130106_s200"
BNC_LIMIT, SHIFT = 3600.0, 10.0


def orakel_arm(arm: str) -> bool:
    return arm.startswith(("reih", "zykl", "nrls"))


def rls_art(arm: str) -> bool:
    """Phase = eine Runde (RLS-Gerüst) statt |S| bearbeitete Szenarien (Lbb-Gerüst)."""
    return arm.startswith(("cl", "nrls"))


def luecke(z_stern: float, lb: float) -> float:
    return 100 * (z_stern - lb) / abs(z_stern)


# ---------- Wurzel ----------

class NrlsHook:
    """NRLS mit Orakel: zu Beginn jeder Runde λ* für alle Szenarien der Auswahl (parallel, Uhr steht), gestört mit σ
    wie bei NLrb (`reihung.orakel_r.OrakelR`, Cache je Aufruf = je Runde); die Separation ist Z3 um λ'."""

    def __init__(self, orakel):
        self.orakel, self.antw, self.exakt = orakel, {}, {}

    def runde_start(self, ktx, auswahl) -> None:
        self.antw = {}
        if not auswahl:
            return
        x = np.asarray(ktx.x, dtype=float)
        self.antw = self.orakel([(s, x.copy(), float(ktx.theta[s]), [list(h) for h in ktx.historie[s]],
                                  self.exakt.get(s)) for s in auswahl])
        for s, r in self.antw.items():
            if r["pi_exakt"] is not None:
                self.exakt[s] = r["pi_exakt"]

    def vorschlag(self, s: int, ktx, richtungen):
        r = self.antw.get(s)
        if r is None or r["pi"] is None or not np.all(np.isfinite(r["pi"])) or np.abs(r["pi"]).max() == 0:
            return None
        return -np.asarray(r["pi"], dtype=float)          # Code-Vorzeichen g = −λ


def _einzellauf(ordner: Path) -> None:
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    arm = a["arm"]
    if arm.startswith(("reih", "zykl")) or arm == "lg":
        from reihung.lauf import einzellauf
        return einzellauf(ordner)
    from sslp_wirte.cl import KonfigCL, rstr_lag
    from sslp_wirte.daten import laden
    inst = laden(a["instanz"])
    t0 = time.time()
    if arm in ("cl", "cl_regel"):
        erg = rstr_lag(inst, KonfigCL(**a["konfig"]), ausgabe=ordner / "ergebnis")
    else:
        from reihung.orakel_r import OrakelR
        orakel = OrakelR(inst.name, a["orakel_pool"], a["orakel_budget"], a["sigma"], cache=ordner / "orakel_cache.jsonl",
                         abbruch_nach=a.get("orakel_abbruch", 0))
        if orakel.alt:
            print(f"Wiederanlauf: {len(orakel.alt)} Orakelaufrufe im Cache", flush=True)
        hook = NrlsHook(orakel)
        try:
            erg = rstr_lag(inst, KonfigCL(**a["konfig"]), ausgabe=ordner / "ergebnis", vorschlag=hook.vorschlag,
                           runde_start=hook.runde_start)
        finally:
            print(f"Orakel-Cache: {orakel.treffer} Treffer, {orakel.abweichungen} Abweichungen, "
                  f"{orakel.neu} neu gerechnet", flush=True)
            orakel.schliessen()
    print(f"fertig: LB {erg['lb']}, Runden {erg['runden']}, Abbruch {erg['abbruch']}, Zeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)


def wurzel(ordner: Path) -> None:
    from sslp_wirte import benders
    gebaut = []
    alt = benders.Zustand.aufbauen.__func__

    def aufbauen(cls, *a, **kw):
        z = alt(cls, *a, **kw)
        gebaut.append(z)
        return z

    benders.Zustand.aufbauen = classmethod(aufbauen)
    _einzellauf(ordner)
    assert len(gebaut) == 1, f"{len(gebaut)} Zustände gebaut"
    z = gebaut[0]
    c = z.master.cuts
    if z.n_cuts != len(c):
        raise RuntimeError(f"n_cuts {z.n_cuts} != Zeilen im Master {len(c)}")
    tmp = ordner / "cuts.tmp.npz"                      # erst vollständig schreiben, dann umbenennen (Stopp-fest)
    np.savez_compressed(tmp, s=np.array([t[0] for t in c], np.int32),
                        art=np.array([t[1] for t in c], np.int8), a=np.array([t[2] for t in c], float),
                        b=np.array([t[3] for t in c], float), rhs=np.array([t[4] for t in c], float))
    os.replace(tmp, ordner / "cuts.npz")
    print(f"Master-Zeilen gesichert: {len(c)}", flush=True)


# ---------- Phasen und Stände ----------

def phasen(erg: dict, arm: str, S: int) -> list[dict]:
    """Vollständige Phasen: Ende (Index im Verlauf), LB davor und danach, ΔLB in %."""
    v, lb_alt, aus = erg["verlauf"], erg["lp_schranke"], []
    if rls_art(arm):
        enden = list(range(len(v)))
    else:
        enden, summe, naechste = [], 0, S
        for i, e in enumerate(v):
            summe += e["szenarien"]
            if summe >= naechste:
                enden.append(i)
                naechste = (summe // S + 1) * S
    for i in enden:
        lb = v[i]["lb"]
        aus.append(dict(i=i, lb_vor=lb_alt, lb=lb, dlb=100 * (lb - lb_alt) / abs(lb_alt)))
        lb_alt = lb
    return aus


def staende(erg: dict, arm: str, S: int, z_stern: float) -> list[dict]:
    """Je Gitterpunkt g der Stand am Ende der ersten Phase mit ΔLB < g (sonst Ende); gleiche Stände zusammengefasst,
    sortiert nach Lücke."""
    v, ph = erg["verlauf"], phasen(erg, arm, S)
    aus: dict[int, dict] = {}

    def eintragen(i: int, ziel, phase) -> None:
        e = v[i]
        d = aus.setdefault(e["n_cuts"], dict(n=e["n_cuts"], zeit=e["zeit"], lb=e["lb"], i=i, ziele=[], phase=phase,
                                             luecke=luecke(z_stern, e["lb"])))
        d["ziele"].append(ziel)

    for g in ([] if arm == "cl" else GITTER):        # RLS veröffentlicht: nur das Ende (Gitter = Arm cl_regel)
        p = next((k for k, q in enumerate(ph) if q["dlb"] < g), None)
        if p is None:
            eintragen(len(v) - 1, g, None)
        else:
            eintragen(ph[p]["i"], g, p + 1)
    eintragen(len(v) - 1, "ende", None)
    return sorted(aus.values(), key=lambda d: d["luecke"])


def cuts_ok(ordner: Path) -> bool:
    """Gesicherte Master-Zeilen vorhanden und lesbar (eine beim Stopp halb geschriebene Datei zählt als fehlend)."""
    f = ordner / "cuts.npz"
    if not f.exists():
        return False
    try:
        with np.load(f) as z:
            return all(len(z[k]) == len(z["s"]) for k in ("art", "a", "b", "rhs"))
    except Exception:
        return False


def zeilenende(datei: Path) -> None:
    """JSONL-Datei endet mit Zeilenumbruch (sonst hinge die nächste Zeile an einer abgeschnittenen)."""
    if datei.exists() and datei.stat().st_size > 0:
        with open(datei, "rb+") as fh:
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) != b"\n":
                fh.write(b"\n")


def bnc(ordner: Path) -> None:
    from kipppunkt.bnc import branch_and_cut, master_lp_wert
    from reihung.lauf import Z_STERN
    from sslp_wirte.daten import laden
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    inst = laden(a["instanz"])
    zs, limit = Z_STERN[inst.name], float(a["bnc_limit"])
    erg = json.loads((ordner / "ergebnis.json").read_text(encoding="utf-8"))
    st_liste = staende(erg, a["arm"], inst.S, zs)
    (ordner / "staende.json").write_text(json.dumps(dict(phasen=phasen(erg, a["arm"], inst.S), staende=st_liste),
                                                    indent=1, default=float), encoding="utf-8")
    cuts = dict(np.load(ordner / "cuts.npz"))
    datei, fertig = ordner / "bnc.jsonl", {}
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            if z.strip():
                try:
                    d = json.loads(z)
                except json.JSONDecodeError:              # beim Stopp abgeschnittene Zeile: Stand neu rechnen
                    continue
                fertig[d["n"]] = d
    abbruch = any(not d["optimal"] for d in fertig.values())
    for st in st_liste:
        if st["n"] in fertig:
            continue
        zeile = dict(st)
        if abbruch:
            zeile.update(optimal=False, uebersprungen=True)
        else:
            lp = master_lp_wert(inst, cuts, st["n"])
            zeile["lp_abweichung"] = (lp - st["lb"]) / max(abs(st["lb"]), 1.0)
            if abs(zeile["lp_abweichung"]) > 1e-6:
                raise RuntimeError(f"Stand {st['n']}: LP {lp} != Verlauf {st['lb']}")
            r = branch_and_cut(inst, cuts, st["n"], limit)
            zeile.update({f"bnc_{k}": v for k, v in r.items() if k != "optimal"}, optimal=r["optimal"],
                         uebersprungen=False, zeit_bnc=r["zeit"] - r["aufbau"],
                         optimum_abweichung=None if r["wert"] is None else (r["wert"] - zs) / abs(zs))
            print(f"Stand {st['ziele']} (Lücke {st['luecke']:.2f} %, {st['n']} Zeilen, Wirt {st['zeit']:.0f} s): "
                  f"{'optimal' if r['optimal'] else 'Limit'} nach {zeile['zeit_bnc']:.0f} s, {r['knoten']} Knoten",
                  flush=True)
            abbruch = not r["optimal"]
        with open(datei, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(zeile, default=float) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
    (ordner / "bnc_fertig").write_text("1", encoding="utf-8")


# ---------- Start ----------

def auftrag(arm: str, name: str, zeit: float, bnc_limit: float, orakel_pool: int) -> dict:
    from reihung.lauf import WAND_MAX, konfig
    a = dict(instanz=name, arm=arm, bnc_limit=bnc_limit)
    if arm.startswith(("reih", "zykl")):            # NLrb ohne Ende bei 1 % (kein z*), sonst wie im Lauf |S| = 200
        k = konfig(arm, zeit)
        k.update(wand_max=WAND_MAX, orakel_pool=orakel_pool)
        a.update(konfig=k, cache=True, orakel_abbruch=0)
    elif arm == "lg":
        k = konfig(arm, zeit)
        k["laufend"] = True
        a["konfig"] = k
    elif arm == "cl":
        a["konfig"] = dict(early=True, zeitlimit=zeit)
    elif arm == "cl_regel":
        a["konfig"] = dict(early=False, zeitlimit=zeit)
    elif arm.startswith("nrls_s"):
        a.update(konfig=dict(early=False, zeitlimit=zeit, uhr_ohne_vorschlag=True, vorschlag_modus="zentriert"),
                 sigma=float(arm.split("_s")[1]), orakel_pool=orakel_pool, orakel_budget=120.0, cache=True,
                 orakel_abbruch=0)
    else:
        raise ValueError(f"unbekannter Arm {arm}")
    return a


def alle(instanzen: list[str], arme: list[str], zeit: float, label: str, pool_orakel: int, pool_wirt: int,
         orakel_pool: int, bnc_limit: float, quelle: Path | None, fortsetzen: Path | None = None,
         rauch_abbruch: int = 0) -> Path:
    import gurobipy
    from reihung.lauf import _beiseite
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        instanzen, arme = meta["instanzen"], meta["arme"]   # wie beim Anlegen, nicht aus der Kommandozeile
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
        meta.setdefault("belegungen", []).append(dict(ab=jetzt.isoformat(timespec="seconds"), pool_orakel=pool_orakel,
                                                      pool_wirt=pool_wirt, orakel_pool=orakel_pool))
        for f in list(lauf.glob("*/*/orakel_cache.jsonl")) + list(lauf.glob("*/*/bnc.jsonl")):
            zeilenende(f)
        for f in lauf.glob("*/*/auftrag.json"):           # Rauchtest-Abbruch beim Fortsetzen aus
            a = json.loads(f.read_text(encoding="utf-8"))
            if a.get("orakel_abbruch"):
                a["orakel_abbruch"] = 0
                f.write_text(json.dumps(a, indent=1), encoding="utf-8")
    else:
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv), instanzen=instanzen,
                    arme=arme, zeitlimit=zeit, bnc_limit=bnc_limit, gitter=GITTER, pool_orakel=pool_orakel,
                    pool_wirt=pool_wirt, orakel_pool=orakel_pool,
                    quelle=None if quelle is None else str(quelle.relative_to(SSLP)), rechner=platform.platform(),
                    gurobi=".".join(map(str, gurobipy.gurobi.version())), rueckgaben={})
        for arm in arme:
            for name in instanzen:
                o = lauf / arm / name
                o.mkdir(parents=True)
                a = auftrag(arm, name, zeit, bnc_limit, orakel_pool)
                if rauch_abbruch and orakel_arm(arm):
                    a["orakel_abbruch"] = rauch_abbruch
                (o / "auftrag.json").write_text(json.dumps(a, indent=1), encoding="utf-8")
                if quelle is not None and (quelle / arm / name / "orakel_cache.jsonl").exists():
                    shutil.copy2(quelle / arm / name / "orakel_cache.jsonl", o / "orakel_cache.jsonl")
    print(lauf, flush=True)
    sperre = threading.Lock()

    def schreiben():
        (lauf / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    schreiben()
    env = dict(os.environ, PYTHONUNBUFFERED="1")

    def job(arm: str, name: str) -> None:
        o = lauf / arm / name
        if (o / "bnc_fertig").exists():
            return
        rc = 0
        with open(o / "stdout.log", "a", encoding="utf-8") as log:
            if not cuts_ok(o):
                if fortsetzen is not None:
                    _beiseite(o)
                    log.write(f"\n=== Fortsetzung {dt.datetime.now().astimezone().isoformat(timespec='seconds')}\n")
                    log.flush()
                with sperre:
                    print(f"Start Wurzel {arm} {name}", flush=True)
                rc = subprocess.call([sys.executable, "-m", "gesamtzeit.lauf", "wurzel", str(o)], cwd=SSLP,
                                     stdout=log, stderr=subprocess.STDOUT, env=env)
            if rc == 0:
                rc = subprocess.call([sys.executable, "-m", "gesamtzeit.lauf", "bnc", str(o)], cwd=SSLP,
                                     stdout=log, stderr=subprocess.STDOUT, env=env)
        with sperre:
            meta["rueckgaben"][f"{arm}/{name}"] = rc
            schreiben()
            print(f"fertig {arm} {name}: Rückgabe {rc}", flush=True)

    # Orakel-Arme in eigenem Pool (je Job bis zu 1 + orakel_pool Prozesse), teuerste zuerst; Wirte daneben
    oj = [(arm, n) for arm in arme if orakel_arm(arm) for n in instanzen]
    wj = [(arm, n) for arm in arme if not orakel_arm(arm) for n in instanzen]
    oj.sort(key=lambda t: (instanzen.index(t[1]), arme.index(t[0])))
    with ThreadPoolExecutor(max(pool_orakel, 1)) as eo, ThreadPoolExecutor(max(pool_wirt, 1)) as ew:
        fs = [eo.submit(job, *t) for t in oj] + [ew.submit(job, *t) for t in wj]
        for f in fs:
            f.result()
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    schreiben()
    return lauf


# ---------- Bericht ----------

def _sgm(werte: list[float]) -> float:
    return math.exp(sum(math.log(v + SHIFT) for v in werte) / len(werte)) - SHIFT


def _jsonl(datei: Path) -> list[dict]:
    """Zeilen einer JSONL-Datei; eine beim Stopp abgeschnittene Zeile wird übersprungen."""
    aus = []
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            try:
                aus.append(json.loads(z))
            except json.JSONDecodeError:
                pass
    return aus


def laden_lauf(lauf: Path) -> tuple[dict, dict]:
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    d = {}
    for arm in meta["arme"]:
        for name in meta["instanzen"]:
            o = lauf / arm / name
            st = _jsonl(o / "bnc.jsonl")
            erg = json.loads((o / "ergebnis.json").read_text(encoding="utf-8")) if (o / "ergebnis.json").exists() else None
            d[arm, name] = dict(staende=st, ergebnis=erg)
    return d, meta


def gesamtzeit(eintrag: dict, ziel, kappe: float) -> tuple[float, str]:
    for st in eintrag["staende"]:
        if ziel in st["ziele"]:
            if st.get("optimal"):
                return st["zeit"] + st["zeit_bnc"], "ok"
            return kappe, "übersprungen" if st.get("uebersprungen") else "Limit"
    return kappe, "fehlt"


def regel_g1(t_a: list[float], t_b: list[float]) -> dict:
    """Form G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25."""
    r = [(a + SHIFT) / (b + SHIFT) for a, b in zip(t_a, t_b)]
    v = math.exp(sum(map(math.log, r)) / len(r))
    schneller, langsamer = sum(q < 1 for q in r), sum(q > 1 for q in r)
    ok = v <= 0.75 and schneller >= math.ceil(0.75 * len(r)) and max(r) <= 1.25
    return dict(v=v, schneller=schneller, langsamer=langsamer, max=max(r), ueber=sum(q > 1.25 for q in r), ok=ok)


def bericht(lauf: Path, ziel: Path | None = None) -> str:
    d, meta = laden_lauf(lauf)
    arme, namen = meta["arme"], meta["instanzen"]
    limit, zeit = meta["bnc_limit"], meta["zeitlimit"]
    kappe = zeit + limit
    kurz = lambda a: NAMEN.get(a, a)
    gname = lambda g: "Ende" if g == "ende" else f"{g:g} %"
    T = {(a, n, g): gesamtzeit(d[a, n], g, kappe) for a in arme for n in namen for g in ZIELE}
    sgm = {(a, g): _sgm([T[a, n, g][0] for n in namen]) for a in arme for g in ZIELE}
    # beste Schwelle je Verfahren (eine für alle Instanzen); RLS wie veröffentlicht nur am eigenen Ende
    beste = {a: ("ende" if a == "cl" else min(ZIELE, key=lambda g: sgm[a, g])) for a in arme}
    zl = [f"# Gesamtzeit bis zum Optimum, Stufe 1: Ergebnis `{lauf.name}`", "",
          f"Lauf `{lauf.name}`, Rechner {meta['rechner']}, Gurobi {meta['gurobi']}, Wirt bis {zeit:.0f} s Wirtsuhr "
          f"(Orakelzeit nicht gezählt), B&C-Limit {limit:.0f} s, {len(namen)} Instanzen × {len(arme)} Arme. Gesamtzeit = "
          f"Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau). Nicht gelöst, übersprungen oder fehlend: {kappe:.0f} s. "
          f"SGM mit Shift {SHIFT:g} s. Abbruchregel: erste Phase mit ΔLB < g (Phase = |S| bearbeitete Szenarien bzw. "
          f"eine RLS-Runde). Regeln: `reihung/PROTOKOLL.md`.", ""]
    zl += ["## Gesamtzeit je Schwelle (SGM, s; gelöst)", "",
           "| Arm | " + " | ".join(gname(g) for g in ZIELE) + " | beste Schwelle | Spanne max/min |",
           "|---|" + "--:|" * len(ZIELE) + "---|--:|"]
    for a in arme:
        gz = ["ende"] if a == "cl" else ZIELE
        w = [sgm[a, g] for g in gz]
        zl.append(f"| {kurz(a)} | " + " | ".join(
            f"{sgm[a, g]:.0f} ({sum(T[a, n, g][1] == 'ok' for n in namen)})" if g in gz else "–" for g in ZIELE)
            + f" | {gname(beste[a])} | {max(w) / min(w):.2f} |")
    zl += ["", "RLS (veröffentlicht) zählt nur am eigenen Ende (Frühabbruch nach C&L).", ""]
    # Vorab-Regeln
    zl += ["## Vorab-Regeln", "", "| Regel | Vergleich | Schwellen | SGM-Verhältnis | schneller / langsamer | "
           "schlechtestes Einzel | Urteil |", "|---|---|---|--:|--:|--:|---|"]

    def vergleich(titel, a, b, ga, gb, urteil=True):
        if a not in arme or b not in arme:
            return
        r = regel_g1([T[a, n, ga][0] for n in namen], [T[b, n, gb][0] for n in namen])
        u = ("erfüllt" if r["ok"] else "nicht erfüllt") if urteil else "–"
        zl.append(f"| {titel} | {kurz(a)} / {kurz(b)} | {gname(ga)} / {gname(gb)} | {r['v']:.3f} | "
                  f"{r['schneller']} / {r['langsamer']} | {r['max']:.2f} | {u} |")

    vergleich("G1 (beste Schwelle)", NLRB, "lg", beste.get(NLRB), beste.get("lg"))
    vergleich("G1 (Schwelle 1 %)", NLRB, "lg", 1.0, 1.0)
    vergleich("σ 0,3 gegen Lbb (beschreibend)", S03, "lg", beste.get(S03), beste.get("lg"), False)
    vergleich("σ 0,3 gegen NLrb (beschreibend)", S03, NLRB, beste.get(S03), beste.get(NLRB), False)
    vergleich("NRLS gegen RLS (beschreibend)", NRLS, "cl_regel", beste.get(NRLS), beste.get("cl_regel"), False)
    vergleich("NLrb gegen NRLS (beschreibend)", NLRB, NRLS, beste.get(NLRB), beste.get(NRLS), False)
    vergleich("NLrb gegen RLS veröff. (beschreibend)", NLRB, "cl", beste.get(NLRB), "ende", False)
    vergleich("RLS Regel gegen veröff. (beschreibend)", "cl_regel", "cl", beste.get("cl_regel"), "ende", False)
    vergleich("Lbb Regel gegen ohne (beschreibend)", "lg", "lg", beste.get("lg"), "ende", False)
    zl += ["", "G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25. Stufe 1 "
           "wählt die Schwellen auf denselben Instanzen, auf denen sie misst; belastbar ist Stufe 2 (|S| = 50).", ""]
    # Lücke beim Abbruch, Wirt, B&C
    zl += ["## Stand je Schwelle (Median über Instanzen)", "",
           "| Arm | Schwelle | Phase | Lücke | Wirt (s) | B&C (s, gelöste) | Knoten | gelöst |",
           "|---|---|--:|--:|--:|--:|--:|--:|"]
    for a in arme:
        for g in ZIELE:
            st = [s for n in namen for s in d[a, n]["staende"] if g in s["ziele"]]
            if not st:
                continue
            ok = [s for s in st if s.get("optimal")]
            med = lambda v, f="{:.0f}": f.format(float(np.median(v))) if v else "–"
            ph = [s["phase"] for s in st if s.get("phase")]
            zl.append(f"| {kurz(a)} | {gname(g)} | {med(ph)} | {med([s['luecke'] for s in st], '{:.2f}')} | "
                      f"{med([s['zeit'] for s in st])} | {med([s['zeit_bnc'] for s in ok])} | "
                      f"{med([s['bnc_knoten'] for s in ok])} | {len(ok)}/{len(st)} |")
    # je Instanz an der besten Schwelle
    zl += ["", "## Gesamtzeit je Instanz an der besten Schwelle (s; * = nicht gelöst)", "",
           "| Arm (Schwelle) | " + " | ".join(namen) + " |", "|---|" + "--:|" * len(namen)]
    for a in arme:
        zl.append(f"| {kurz(a)} ({gname(beste[a])}) | " + " | ".join(
            f"{T[a, n, beste[a]][0]:.0f}" + ("" if T[a, n, beste[a]][1] == "ok" else "*") for n in namen) + " |")
    # Wirte
    zl += ["", "## Wirte", "", "| Arm | " + " | ".join(namen) + " |", "|---|" + "---|" * len(namen)]
    for a in arme:
        zellen = []
        for n in namen:
            e = d[a, n]["ergebnis"]
            zellen.append("–" if e is None else f"{e['runden']} / {e['abbruch']} / {e['zeit']:.0f}")
        zl.append(f"| {kurz(a)} | " + " | ".join(zellen) + " |")
    zl += ["", "Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).", ""]
    # Prüfungen
    abw = [abs(s["optimum_abweichung"]) for e in d.values() for s in e["staende"]
           if s.get("optimal") and s.get("optimum_abweichung") is not None]
    lp = [abs(s["lp_abweichung"]) for e in d.values() for s in e["staende"] if "lp_abweichung" in s]
    zl += ["## Prüfungen und Orakel", "",
           f"- Optimum des B&C gegen z*: größte relative Abweichung {max(abw) if abw else float('nan'):.2e} über "
           f"{len(abw)} gelöste Stände.",
           f"- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung "
           f"{max(lp) if lp else float('nan'):.2e} über {len(lp)} Stände.",
           f"- Rückgaben: {sum(v == 0 for v in meta['rueckgaben'].values())} von {len(meta['rueckgaben'])} mit 0."]
    for a in arme:
        if not orakel_arm(a):
            continue
        zeilen, suchen, h = [], 0, 0.0
        for n in namen:
            log = lauf / a / n / "stdout.log"
            if log.exists():
                z = [x for x in log.read_text(encoding="utf-8").splitlines() if x.startswith("Orakel-Cache")]
                if z:
                    zeilen.append(z[-1])
            c = lauf / a / n / "orakel_cache.jsonl"
            if c.exists():
                for x in c.read_text(encoding="utf-8").splitlines():
                    if x.strip():
                        for r in json.loads(x)["ergebnisse"].values():
                            suchen += 1
                            h += r["zeit"] / 3600
        abw_c = [z for z in zeilen if " 0 Abweichungen" not in z]
        zl.append(f"- {kurz(a)}: {suchen} Orakelsuchen im Cache, {h:.0f} CPU-h; Cache-Abweichungen: "
                  + ("keine" if not abw_c else "; ".join(abw_c)) + ".")
    zl += ["", "## Für Stufe 2 (|S| = 50) gewählte Schwellen", ""]
    zl += [f"- {kurz(a)}: {gname(beste[a])}" for a in arme]
    text = "\n".join(zl) + "\n"
    (ziel or lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def main() -> None:
    sys.path.insert(0, str(SSLP))
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht", "wurzel", "bnc"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--zeit", type=float, default=3600.0)
    ap.add_argument("--instanzen", default="s200")
    ap.add_argument("--arme", default=",".join(ARME))
    ap.add_argument("--label", default="gesamtzeit")
    ap.add_argument("--pool-orakel", type=int, default=6, help="Orakel-Jobs gleichzeitig")
    ap.add_argument("--pool-wirt", type=int, default=12, help="Jobs ohne Orakel gleichzeitig")
    ap.add_argument("--orakel-pool", type=int, default=8, help="Suchprozesse je Orakel-Job")
    ap.add_argument("--bnc-limit", type=float, default=BNC_LIMIT)
    ap.add_argument("--quelle", type=Path, default=QUELLE)
    ap.add_argument("--fortsetzen", type=Path, default=None)
    ap.add_argument("--rauch-abbruch", type=int, default=0, help="nur Rauchtest: Orakel-Arme brechen nach n Aufrufen ab")
    a = ap.parse_args()
    if a.was == "wurzel":
        return wurzel(a.lauf)
    if a.was == "bnc":
        return bnc(a.lauf)
    if a.was == "bericht":
        print(bericht(a.lauf))
        return
    from reihung.lauf import S200
    inst = S200 if a.instanzen == "s200" else a.instanzen.split(",")
    quelle = a.quelle if a.quelle and a.quelle.exists() else None
    lauf = alle(inst, a.arme.split(","), a.zeit, a.label, a.pool_orakel, a.pool_wirt, a.orakel_pool, a.bnc_limit,
                quelle, a.fortsetzen, a.rauch_abbruch)
    print(f"Lauf fertig: {lauf}")


if __name__ == "__main__":
    main()
