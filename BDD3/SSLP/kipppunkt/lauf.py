"""Kipppunkt Wurzel → Branch & Cut (Protokoll `kipppunkt/PROTOKOLL.md`).

Je Arm (RLS, Lbb, NLrb) und Instanz mit |S| = 200 ein Job aus zwei Schritten, jeder als eigener Prozess:
1. `wurzel`: der Wirt rechnet wie im Lauf |S| = 200 (`reihung.lauf.einzellauf`, gleiche Aufträge; NLrb mit dem
   Orakel-Cache jenes Laufs, also ohne neue Orakelsuchen, solange der Pfad derselbe ist). Am Ende werden alle Zeilen
   des Masters (`Master.cuts`, in Einfügereihenfolge) nach `cuts.npz` geschrieben.
2. `bnc`: Stände der Wurzel bei den Lücken `LUECKEN` und am Ende der Wurzel (erste Iteration mit Lücke ≤ g, Zeilen
   bis dorthin laut `n_cuts` im Verlauf; geprüft gegen den LP-Wert des Masters), dann Branch & Cut (`kipppunkt.bnc`)
   je Stand, vom kleinsten zum größten Abstand zu z*. Erreicht ein Stand das B&C-Limit, werden die Stände mit
   größerer Lücke nicht mehr gerechnet (Leiterregel, vorab festgelegt) und zählen als nicht gelöst.

Aufruf aus BDD3/SSLP (Umgebung .venv-g10):
  python -m kipppunkt.lauf alle [--instanzen a,b | s200] [--arme cl,lg,reih_zent_b0.05_s0.1] [--pool 18]
                                [--bnc-limit 3600] [--zeit 3600] [--label kipppunkt] [--quelle <lauf |S|=200>]
  python -m kipppunkt.lauf alle --fortsetzen <lauf>
  python -m kipppunkt.lauf bericht <lauf>      (auf dem Mac; braucht die C&L-Dateien nur für die Bezugsspalte)
Ausgabe: kipppunkt/laeufe/<zeit>_<label>/<arm>/<instanz>/ (auftrag.json, ergebnis.json, verlauf.jsonl, cuts.npz,
bnc.jsonl, stdout.log).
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
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "laeufe"
LUECKEN = [10.0, 5.0, 3.0, 2.0, 1.5, 1.0]
ARME = ["cl", "lg", "reih_zent_b0.05_s0.1"]
NAMEN = {"cl": "RLS", "lg": "Lbb", "reih_zent_b0.05_s0.1": "NLrb"}
QUELLE = SSLP / "reihung" / "laeufe" / "20261205-130106_s200"
BNC_LIMIT = 3600.0
SHIFT = 10.0


def luecke(z_stern: float, lb: float) -> float:
    return 100 * (z_stern - lb) / abs(z_stern)


# ---------- Schritt 1: Wurzel ----------

def wurzel(ordner: Path) -> None:
    """Wirt wie im Lauf |S| = 200; danach alle Zeilen des Masters nach `cuts.npz`."""
    from sslp_wirte import benders
    from reihung.lauf import einzellauf
    gebaut = []
    alt = benders.Zustand.aufbauen.__func__

    def aufbauen(cls, *a, **kw):
        z = alt(cls, *a, **kw)
        gebaut.append(z)
        return z

    benders.Zustand.aufbauen = classmethod(aufbauen)
    einzellauf(ordner)
    assert len(gebaut) == 1, f"{len(gebaut)} Zustände gebaut"
    z = gebaut[0]
    c = z.master.cuts
    if z.n_cuts != len(c):
        raise RuntimeError(f"n_cuts {z.n_cuts} != Zeilen im Master {len(c)}")
    np.savez_compressed(ordner / "cuts.npz", s=np.array([t[0] for t in c], np.int32),
                        art=np.array([t[1] for t in c], np.int8), a=np.array([t[2] for t in c], float),
                        b=np.array([t[3] for t in c], float), rhs=np.array([t[4] for t in c], float))
    print(f"Master-Zeilen gesichert: {len(c)}", flush=True)


# ---------- Schritt 2: Stände und Branch & Cut ----------

def staende(verlauf: list[dict], z_stern: float) -> list[dict]:
    """Stände bei den Lücken LUECKEN (erste Iteration mit Lücke ≤ g) und am Ende; gleiche Stände zusammengefasst."""
    aus: dict[int, dict] = {}
    for g in LUECKEN:
        for v in verlauf:
            if luecke(z_stern, v["lb"]) <= g + 1e-12:
                aus.setdefault(v["n_cuts"], dict(n=v["n_cuts"], zeit=v["zeit"], lb=v["lb"], runde=v["runde"],
                                                 ziele=[]))["ziele"].append(g)
                break
    v = verlauf[-1]
    aus.setdefault(v["n_cuts"], dict(n=v["n_cuts"], zeit=v["zeit"], lb=v["lb"], runde=v["runde"], ziele=[]))[
        "ziele"].append("ende")
    return sorted(aus.values(), key=lambda d: luecke(z_stern, d["lb"]))


def bnc(ordner: Path) -> None:
    from kipppunkt.bnc import branch_and_cut, master_lp_wert
    from reihung.lauf import Z_STERN
    from sslp_wirte.daten import laden
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    inst = laden(a["instanz"])
    zs = Z_STERN[inst.name]
    limit = float(a["bnc_limit"])
    erg = json.loads((ordner / "ergebnis.json").read_text(encoding="utf-8"))
    cuts = dict(np.load(ordner / "cuts.npz"))
    datei = ordner / "bnc.jsonl"
    fertig = {}
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            if z.strip():
                d = json.loads(z)
                fertig[d["n"]] = d
    abbruch = any(not d["optimal"] for d in fertig.values())
    for st in staende(erg["verlauf"], zs):
        if st["n"] in fertig:
            continue
        # zeit = Wirtszeit bis zum Stand; Felder des B&C mit Vorsilbe bnc_ (zeit_bnc = B&C ohne Aufbau der Modelle,
        # die in einem gemeinsamen Prozess schon stünden; die Wirtsuhr enthält den Aufbau ebenfalls nicht)
        zeile = dict(st, luecke=luecke(zs, st["lb"]))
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
            print(f"Stand {st['ziele']} (Lücke {zeile['luecke']:.2f} %, {st['n']} Zeilen, Wirt {st['zeit']:.0f} s): "
                  f"{'optimal' if r['optimal'] else 'Limit'} nach {zeile['zeit_bnc']:.0f} s "
                  f"(Aufbau {r['aufbau']:.0f} s), {r['knoten']} Knoten", flush=True)
            abbruch = not r["optimal"]
        with open(datei, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(zeile, default=float) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
    (ordner / "bnc_fertig").write_text("1", encoding="utf-8")


# ---------- Start ----------

def auftrag(arm: str, name: str, zeit: float, bnc_limit: float) -> dict:
    from reihung.lauf import Z_STERN, ZIEL_200, WAND_MAX, POOL_200, konfig, neu
    k = konfig(arm, zeit)
    a = dict(instanz=name, arm=arm, konfig=k, bnc_limit=bnc_limit)
    if neu(arm):          # wie im Lauf |S| = 200: Ende bei 1 % oder 12 h Wandzeit, Orakel aus dem Cache
        k.update(z_stern=Z_STERN[name], ziel_luecke=ZIEL_200, wand_max=WAND_MAX, orakel_pool=POOL_200)
        a.update(cache=True, orakel_abbruch=0)
    elif arm.startswith("lg"):
        k["laufend"] = True
    return a


def alle(instanzen: list[str], arme: list[str], zeit: float, label: str, pool: int, bnc_limit: float,
         quelle: Path | None, fortsetzen: Path | None = None) -> Path:
    import threading
    import gurobipy
    from reihung.lauf import _beiseite
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
    else:
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv), instanzen=instanzen,
                    arme=arme, zeitlimit=zeit, bnc_limit=bnc_limit, luecken=LUECKEN, pool=pool,
                    quelle=None if quelle is None else str(quelle.relative_to(SSLP)), rechner=platform.platform(),
                    gurobi=".".join(map(str, gurobipy.gurobi.version())), rueckgaben={})
        for arm in arme:
            for name in instanzen:
                o = lauf / arm / name
                o.mkdir(parents=True)
                (o / "auftrag.json").write_text(json.dumps(auftrag(arm, name, zeit, bnc_limit), indent=1),
                                                encoding="utf-8")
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
            if not (o / "cuts.npz").exists():
                if fortsetzen is not None:
                    _beiseite(o)
                    log.write(f"\n=== Fortsetzung {dt.datetime.now().astimezone().isoformat(timespec='seconds')}\n")
                    log.flush()
                with sperre:
                    print(f"Start Wurzel {arm} {name}", flush=True)
                rc = subprocess.call([sys.executable, "-m", "kipppunkt.lauf", "wurzel", str(o)], cwd=SSLP,
                                     stdout=log, stderr=subprocess.STDOUT, env=env)
            if rc == 0:
                rc = subprocess.call([sys.executable, "-m", "kipppunkt.lauf", "bnc", str(o)], cwd=SSLP,
                                     stdout=log, stderr=subprocess.STDOUT, env=env)
        with sperre:
            meta["rueckgaben"][f"{arm}/{name}"] = rc
            schreiben()
            print(f"fertig {arm} {name}: Rückgabe {rc}", flush=True)

    # NLrb zuerst (längste Wurzel), dann Lbb, dann RLS; innerhalb nach Instanzliste
    reihenfolge = sorted(((arm, name) for arm in arme for name in instanzen),
                         key=lambda t: (-arme.index(t[0]), instanzen.index(t[1])))
    with ThreadPoolExecutor(pool) as ex:
        list(ex.map(lambda t: job(*t), reihenfolge))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    schreiben()
    return lauf


# ---------- Bericht ----------

def _sgm(werte: list[float]) -> float:
    return math.exp(sum(math.log(v + SHIFT) for v in werte) / len(werte)) - SHIFT


def laden_lauf(lauf: Path) -> tuple[dict, dict]:
    """{(arm, instanz): {"staende": [...], "ergebnis": …}} und meta."""
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    d = {}
    for arm in meta["arme"]:
        for name in meta["instanzen"]:
            o = lauf / arm / name
            st = [json.loads(z) for z in (o / "bnc.jsonl").read_text(encoding="utf-8").splitlines() if z.strip()] \
                if (o / "bnc.jsonl").exists() else []
            erg = json.loads((o / "ergebnis.json").read_text(encoding="utf-8")) if (o / "ergebnis.json").exists() else None
            d[arm, name] = dict(staende=st, ergebnis=erg)
    return d, meta


def gesamtzeit(eintrag: dict, ziel, limit: float, zeit: float) -> tuple[float, str]:
    """Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau). Nicht gelöst, übersprungen oder Stand nicht erreicht: feste
    Obergrenze Zeitlimit des Wirts + B&C-Limit (größer als jede gelöste Gesamtzeit, also nie ein „bester Stand“)."""
    for st in eintrag["staende"]:
        if ziel in st["ziele"]:
            if st.get("optimal"):
                return st["zeit"] + st["zeit_bnc"], "ok"
            return zeit + limit, "übersprungen" if st.get("uebersprungen") else "Limit"
    return zeit + limit, "nicht erreicht"


def _cl_bezug(name: str) -> float | None:
    """Gesamtzeit RLS + B&C bei C&L (`_BnC.txt`, anderer Rechner, Gurobi 8.1): nur beschreibend."""
    try:
        from sslp_wirte.auswertung import PAPER
        z = (PAPER / f"{name}_BnC.txt").read_text().strip().splitlines()[-1]
        return float(z.split("TotalTime: ")[1].split()[0])
    except Exception:
        return None


def bericht(lauf: Path, ziel: Path | None = None) -> str:
    from reihung.lauf import Z_STERN
    d, meta = laden_lauf(lauf)
    arme, namen = meta["arme"], meta["instanzen"]
    limit, zeit = meta["bnc_limit"], meta["zeitlimit"]
    ziele = LUECKEN + ["ende"]
    T = {(a, n, g): gesamtzeit(d[a, n], g, limit, zeit) for a in arme for n in namen for g in ziele}
    kurz = lambda a: NAMEN.get(a, a)
    gname = lambda g: "Ende" if g == "ende" else f"{g:g} %"
    zl = [f"# Kipppunkt Wurzel → Branch & Cut: Ergebnis `{lauf.name}`", "",
          f"Lauf `{lauf.name}`, Rechner {meta['rechner']}, Gurobi {meta['gurobi']}, Wirt bis {zeit:.0f} s Wirtsuhr "
          f"(NLrb: Orakel aus dem Cache von `{meta.get('quelle')}`), B&C-Limit {limit:.0f} s, {len(namen)} Instanzen × "
          f"{len(arme)} Arme, höchstens {meta['pool']} Jobs gleichzeitig. Gesamtzeit = Wirtszeit bis zum Stand + "
          f"B&C-Zeit (ohne Aufbau der Modelle). Nicht gelöst, übersprungen (Leiterregel) oder Stand nicht erreicht: "
          f"{zeit:.0f} + {limit:.0f} s. SGM mit Shift {SHIFT:g} s. Regeln: `kipppunkt/PROTOKOLL.md`.", ""]
    # 1. SGM je Arm und Stand
    zl += ["## Gesamtzeit bis zum Optimum je Stand (SGM, s; gelöst / erreicht)", "",
           "| Arm | " + " | ".join(gname(g) for g in ziele) + " | bester Stand |", "|---|" + "--:|" * len(ziele) + "---|"]
    beste = {}
    for a in arme:
        werte = {g: _sgm([T[a, n, g][0] for n in namen]) for g in ziele}
        beste[a] = min(werte, key=werte.get)
        zellen = []
        for g in ziele:
            ok = sum(T[a, n, g][1] == "ok" for n in namen)
            err = sum(T[a, n, g][1] != "nicht erreicht" for n in namen)
            zellen.append(f"{werte[g]:.0f} ({ok}/{err})")
        zl.append(f"| {kurz(a)} | " + " | ".join(zellen) + f" | {gname(beste[a])} |")
    zl += ["", "Je Instanz bester Stand (kürzeste Gesamtzeit):", ""]
    for a in arme:
        b = [min(ziele, key=lambda g: T[a, n, g][0]) for n in namen]
        zl.append(f"- {kurz(a)}: " + ", ".join(f"{gname(g)} × {b.count(g)}" for g in ziele if b.count(g)))
    # 2. Wirtszeit und B&C-Zeit getrennt
    zl += ["", "## Wirtszeit bis zum Stand und B&C-Zeit (Median über die gelösten Fälle, s; Knoten Median)", "",
           "| Arm | Stand | Lücke (Median) | Zeilen (Median) | Wirt | B&C | Knoten | gelöst |",
           "|---|---|--:|--:|--:|--:|--:|--:|"]
    for a in arme:
        for g in ziele:
            st = [s for n in namen for s in d[a, n]["staende"] if g in s["ziele"]]
            ok = [s for s in st if s.get("optimal")]
            if not st:
                continue
            med = lambda v, f="{:.0f}": f.format(float(np.median(v))) if v else "–"
            zl.append(f"| {kurz(a)} | {gname(g)} | {med([s['luecke'] for s in st], '{:.2f}')} | "
                      f"{med([s['n'] for s in st])} | {med([s['zeit'] for s in ok])} | "
                      f"{med([s['zeit_bnc'] for s in ok])} | {med([s['bnc_knoten'] for s in ok])} | {len(ok)}/{len(st)} |")
    # 3. Vergleich der Arme
    zl += ["", "## Vergleich der Arme (SGM-Verhältnis der Gesamtzeit, schneller / langsamer)", "",
           "| Vergleich | " + " | ".join(gname(g) for g in ziele) + " | je am besten Stand |",
           "|---|" + "--:|" * (len(ziele) + 1)]
    paare = [(x, y) for x, y in [("reih_zent_b0.05_s0.1", "lg"), ("reih_zent_b0.05_s0.1", "cl"), ("cl", "lg")]
             if x in arme and y in arme]
    for x, y in paare:
        zellen = []
        for g in ziele + [None]:
            gx, gy = (beste[x], beste[y]) if g is None else (g, g)
            r = [(T[x, n, gx][0] + SHIFT) / (T[y, n, gy][0] + SHIFT) for n in namen]
            v = math.exp(sum(map(math.log, r)) / len(r))
            zellen.append(f"{v:.3f} ({sum(q < 1 for q in r)}/{sum(q > 1 for q in r)})")
        zl.append(f"| {kurz(x)} / {kurz(y)} | " + " | ".join(zellen) + " |")
    # 4. je Instanz
    zl += ["", "## Gesamtzeit je Instanz (s; * = nicht gelöst, – = Stand nicht erreicht)", "",
           "| Arm | Stand | " + " | ".join(namen) + " |", "|---|---|" + "--:|" * len(namen)]
    for a in arme:
        for g in ziele:
            zellen = []
            for n in namen:
                t, art = T[a, n, g]
                zellen.append("–" if art == "nicht erreicht" else f"{t:.0f}" + ("" if art == "ok" else "*"))
            zl.append(f"| {kurz(a)} | {gname(g)} | " + " | ".join(zellen) + " |")
    zl.append("| C&L: RLS + B&C (anderer Rechner) | – | " + " | ".join(
        "–" if _cl_bezug(n) is None else f"{_cl_bezug(n):.0f}" for n in namen) + " |")
    # 5. Prüfungen
    abw = [abs(s["optimum_abweichung"]) for e in d.values() for s in e["staende"]
           if s.get("optimal") and s.get("optimum_abweichung") is not None]
    lp = [abs(s["lp_abweichung"]) for e in d.values() for s in e["staende"] if "lp_abweichung" in s]
    fehlt = [f"{kurz(a)}/{n}" for a in arme for n in namen if not d[a, n]["staende"]]
    zl += ["", "## Prüfungen", "",
           f"- Optimum des B&C gegen z* (C&L): größte relative Abweichung {max(abw) if abw else float('nan'):.2e} "
           f"über {len(abw)} gelöste Stände (Gurobi-MIPGap 1e-4).",
           f"- LP-Wert des Masters aus den Zeilen des Stands gegen die Schranke im Verlauf: größte relative Abweichung "
           f"{max(lp) if lp else float('nan'):.2e} über {len(lp)} Stände.",
           f"- Rückgaben: {sum(v == 0 for v in meta['rueckgaben'].values())} von {len(meta['rueckgaben'])} mit 0"
           + (f"; ohne B&C-Ergebnis: {', '.join(fehlt)}" if fehlt else "") + "."]
    for a in arme:
        if a.startswith("reih"):
            for n in namen:
                log = lauf / a / n / "stdout.log"
                zeilen = [z for z in log.read_text(encoding="utf-8").splitlines() if z.startswith("Orakel-Cache")] \
                    if log.exists() else []
                if zeilen and " 0 Abweichungen, 0 neu" not in zeilen[-1]:
                    zl.append(f"- {kurz(a)}/{n}: {zeilen[-1]}")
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
    ap.add_argument("--label", default="kipppunkt")
    ap.add_argument("--pool", type=int, default=18, help="höchstens so viele Jobs gleichzeitig")
    ap.add_argument("--bnc-limit", type=float, default=BNC_LIMIT)
    ap.add_argument("--quelle", type=Path, default=QUELLE, help="Lauf |S| = 200 mit den Orakel-Caches")
    ap.add_argument("--fortsetzen", type=Path, default=None)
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
    lauf = alle(inst, a.arme.split(","), a.zeit, a.label, a.pool, a.bnc_limit, quelle, a.fortsetzen)
    print(f"Lauf fertig: {lauf}")


if __name__ == "__main__":
    main()
