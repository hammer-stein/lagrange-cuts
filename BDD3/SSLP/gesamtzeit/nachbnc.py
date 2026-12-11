"""Gesamtzeit Stufe 3, Nachrechnung (beschreibend, 11.12.2026): Branch & Cut an weiteren Ständen derselben Wirtsläufe.

Anlass (`reihung/PROTOKOLL.md`, Ergebnis Stufe 3): NLrb-Ridge erreicht die Schranke so schnell wie NLrb-Orakel σ 0,1,
am Stand der 1-%-Regel braucht der B&C aber 9× so lange. Frage: Wie lange bräuchte der B&C an späteren Ständen
derselben Wirtsläufe, und wie stark stützen die Ridge-Cuts den B&C bei gleicher Lücke im Vergleich zu Lbb?

Keine neuen Wirtsläufe: Die Master-Zeilen (`cuts.npz`) und Verläufe des Stufe-3-Laufs werden gelesen, nicht
geändert. Ein Stand ist ein Anfangsstück der Zeilen (Zahl n aus dem Verlauf), genau wie im Lauf selbst.

Stände je Wirtslauf, gleiche Stände zusammengefasst:
- **Regel-Stände** (umsetzbar, ohne z*): KP ∈ {0,25; 0,5; 0,75; 1; 1,5; 2} % wie im Gitter von Stufe 1, dazu „ende“;
- **Lücken-Stände** (nur Diagnose, braucht z*): erster Stand mit Lücke zu z* ≤ 1 %, 0,5 %, 0,25 % („L1“, „L0.5“,
  „L0.25“).

B&C wie im Lauf (`kipppunkt/bnc.py`, 1 Thread, Limit 3.600 s, LP-Prüfung ≤ 1e-6), **Leiterregel**: Stände nach
Lücke aufsteigend; nach dem ersten Stand ohne Optimum werden alle Stände mit größerer Lücke übersprungen.
Gesamtzeit = Wirtszeit bis zum Stand (aus dem Lauf) + B&C-Zeit (dieser Lauf). Alle Jobs zugleich, Lastprobe wie im
Lauf.

Alles hier ist **beschreibend** (nachträgliche Wahl eines Standes auf denselben Instanzen); keine Vorab-Regel.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m gesamtzeit.nachbnc alle gesamtzeit/laeufe/<stufe3-lauf> [--arme a,b] [--bnc-limit 3600] [--instanzen …]
  python -m gesamtzeit.nachbnc alle --fortsetzen gesamtzeit/laeufe/<nach-lauf>
  python -m gesamtzeit.nachbnc bericht gesamtzeit/laeufe/<nach-lauf>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from gesamtzeit.lauf import (AUS, GITTER, NAMEN, SHIFT, SSLP, VERFAHREN2, _jsonl, _sgm, cuts_ok, luecke, regel_g1,
                             ridge_arm, staende, z_stern, zeilenende)

LUECKEN = [1.0, 0.5, 0.25]
REGEL = GITTER + ["ende"]


def ziele_je_arm() -> list:
    return REGEL + [f"L{g:g}" for g in LUECKEN]


def staende_nach(erg: dict, arm: str, S: int, zs: float) -> list[dict]:
    """Regel-Stände (`lauf.staende` mit dem Gitter) und Lücken-Stände, gleiche n zusammengefasst, nach Lücke sortiert."""
    st = {d["n"]: d for d in staende(erg, arm, S, zs, REGEL)}
    v = erg["verlauf"]
    for g in LUECKEN:
        i = next((k for k, e in enumerate(v) if luecke(zs, e["lb"]) <= g), None)
        if i is None:
            continue
        e = v[i]
        d = st.setdefault(e["n_cuts"], dict(n=e["n_cuts"], zeit=e["zeit"], lb=e["lb"], i=i, ziele=[], phase=None,
                                            luecke=luecke(zs, e["lb"])))
        d["ziele"].append(f"L{g:g}")
    return sorted(st.values(), key=lambda d: d["luecke"])


def job(ordner: Path) -> None:
    """B&C an allen Ständen eines Wirtslaufs (eigener Prozess)."""
    from kipppunkt.bnc import branch_and_cut, master_lp_wert
    from sslp_wirte.daten import laden
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    quelle = SSLP / a["quelle"]
    inst = laden(a["instanz"])
    zs, limit = z_stern(inst.name), float(a["bnc_limit"])
    erg = json.loads((quelle / "ergebnis.json").read_text(encoding="utf-8"))
    st_liste = staende_nach(erg, a["arm"], inst.S, zs)
    (ordner / "staende.json").write_text(json.dumps(st_liste, indent=1, default=float), encoding="utf-8")
    if not cuts_ok(quelle):
        raise RuntimeError(f"cuts.npz fehlt oder ist unlesbar: {quelle}")
    cuts = dict(np.load(quelle / "cuts.npz"))
    datei, fertig = ordner / "bnc.jsonl", {}
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(z)
                fertig[d["n"]] = d
            except json.JSONDecodeError:
                continue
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


def alle(quelle: Path | None, arme: list[str] | None, instanzen: list[str] | None, bnc_limit: float, pool: int,
         label: str, fortsetzen: Path | None) -> Path:
    import gurobipy
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen.resolve()
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
        for f in lauf.glob("*/*/bnc.jsonl"):
            zeilenende(f)
    else:
        quelle = quelle.resolve()
        qm = json.loads((quelle / "meta.json").read_text(encoding="utf-8"))
        arme = arme or [a for a in qm["arme"] if ridge_arm(a)] + ["lg"]
        instanzen = instanzen or qm["instanzen"]
        fehlt = [f"{a}/{n}" for a in arme for n in instanzen if not cuts_ok(quelle / a / n)]
        if fehlt:
            sys.exit(f"cuts.npz fehlt für {len(fehlt)} Wirtsläufe, z. B. {fehlt[:3]}")
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv), art="nachbnc",
                    quelle=str(quelle.relative_to(SSLP)), quelle_meta=dict(zeitlimit=qm["zeitlimit"],
                                                                         ridge_modelle=qm.get("ridge_modelle")),
                    arme=arme, instanzen=instanzen, bnc_limit=bnc_limit, ziele=ziele_je_arm(), pool=pool,
                    rechner=platform.platform(), gurobi=".".join(map(str, gurobipy.gurobi.version())), rueckgaben={})
        for arm in arme:
            for n in instanzen:
                o = lauf / arm / n
                o.mkdir(parents=True)
                (o / "auftrag.json").write_text(json.dumps(dict(instanz=n, arm=arm, bnc_limit=bnc_limit,
                                                                quelle=str((quelle / arm / n).relative_to(SSLP))),
                                                           indent=1), encoding="utf-8")
    print(lauf, flush=True)
    sperre, halt = threading.Lock(), threading.Event()
    env = dict(os.environ, PYTHONUNBUFFERED="1")

    def schreiben():
        (lauf / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    schreiben()

    def lastprobe() -> None:
        while not halt.is_set():
            try:
                aus = subprocess.run([sys.executable, "-m", "gesamtzeit.lauf", "probe"], cwd=SSLP, env=env,
                                     capture_output=True, text=True, timeout=600)
                with open(lauf / "lastprobe.jsonl", "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(dict(t=time.time(), sekunden=float(aus.stdout.strip()))) + "\n")
            except Exception as e:
                print(f"Lastprobe: {e}", flush=True)
            halt.wait(300.0)

    threading.Thread(target=lastprobe, daemon=True).start()

    def eins(arm: str, n: str) -> None:
        o = lauf / arm / n
        if (o / "bnc_fertig").exists():
            return
        t0 = time.time()
        with open(o / "stdout.log", "a", encoding="utf-8") as log:
            rc = subprocess.call([sys.executable, "-m", "gesamtzeit.nachbnc", "job", str(o)], cwd=SSLP, stdout=log,
                                 stderr=subprocess.STDOUT, env=env)
        with sperre:
            meta["rueckgaben"][f"{arm}/{n}"] = rc
            meta.setdefault("jobzeiten", {}).setdefault(f"{arm}/{n}", []).append([t0, time.time()])
            schreiben()
            print(f"fertig {arm} {n}: Rückgabe {rc}", flush=True)

    jobs = [(a, n) for n in meta["instanzen"] for a in meta["arme"]]          # instanzweise verschränkt
    with ThreadPoolExecutor(max(pool, 1)) as ex:
        for f in [ex.submit(eins, *j) for j in jobs]:
            f.result()
    halt.set()
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    schreiben()
    bericht(lauf)
    return lauf


# ---------------------------------------------------------------- Bericht
def bericht(lauf: Path) -> str:
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    quelle = SSLP / meta["quelle"]
    namen, arme = meta["instanzen"], meta["arme"]
    kappe = meta["quelle_meta"]["zeitlimit"] + meta["bnc_limit"]
    D = {(a, n): _jsonl(lauf / a / n / "bnc.jsonl") for a in arme for n in namen}

    def eintrag(a, n, ziel):
        return next((s for s in D[a, n] if ziel in s["ziele"]), None)

    def gz(a, n, ziel):
        s = eintrag(a, n, ziel)
        if s is None:
            return np.nan if str(ziel).startswith("L") else kappe       # Lücke nie erreicht: keine Zeit
        return s["zeit"] + s["zeit_bnc"] if s.get("optimal") else kappe

    nm = lambda a: NAMEN.get(a, a)
    zl = [f"# Gesamtzeit Stufe 3, Nachrechnung des B&C an weiteren Ständen: `{lauf.name}`", "",
          f"Quelle `{meta['quelle']}` (Wirtsläufe und Master-Zeilen unverändert), Rechner {meta['rechner']}, Gurobi "
          f"{meta['gurobi']}, {len(namen)} Instanzen, B&C-Limit {meta['bnc_limit']:.0f} s, Leiterregel; nicht gelöst "
          f"oder übersprungen: {kappe:.0f} s. SGM mit Shift {SHIFT:.0f} s. **Beschreibend** (Stand nachträglich gewählt). "
          "Verfahren im Kopf von `gesamtzeit/nachbnc.py`.", "",
          "## Regel-Stände: Gesamtzeit (SGM, s) und gelöst je KP", "",
          "| Arm | " + " | ".join(f"KP {g}" if g != "ende" else "Ende" for g in REGEL) + " |",
          "|---|" + "--:|" * len(REGEL)]
    for a in arme:
        zellen = []
        for g in REGEL:
            t = [gz(a, n, g) for n in namen]
            ok = sum(bool(eintrag(a, n, g) and eintrag(a, n, g).get("optimal")) for n in namen)
            zellen.append(f"{_sgm(t):.0f} ({ok}/{len(namen)})")
        zl.append(f"| {nm(a)} | " + " | ".join(zellen) + " |")
    zl += ["", "## Gegen Lbb mit Regel (0,25 %, in diesem Lauf nachgerechnet)", "",
           "| Arm, Stand | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel |", "|---|--:|--:|--:|"]
    if "lg" in arme:
        tb = [gz("lg", n, 0.25) for n in namen]
        for a in [x for x in arme if x != "lg"]:
            for g in REGEL:
                r = regel_g1([gz(a, n, g) for n in namen], tb)
                zl.append(f"| {nm(a)}, KP {g} | {r['v']:.3f} | {r['schneller']} / {r['langsamer']} | {r['max']:.2f} |")
    zl += ["", "## Gleiche Lücke zu z*: B&C-Zeit und Knoten (Median über Instanzen, die die Lücke erreichen)", "",
           "| Arm | " + " | ".join(f"L ≤ {g:g} %: B&C s / Knoten / Zeilen / Wirt s (n)" for g in LUECKEN) + " |",
           "|---|" + "--:|" * len(LUECKEN)]
    for a in arme:
        zellen = []
        for g in LUECKEN:
            e = [eintrag(a, n, f"L{g:g}") for n in namen]
            e = [x for x in e if x is not None and not x.get("uebersprungen")]
            if not e:
                zellen.append("–")
                continue
            bz = [x["zeit_bnc"] if x["optimal"] else meta["bnc_limit"] for x in e]
            zellen.append(f"{np.median(bz):.0f} / {np.median([x['bnc_knoten'] for x in e]):.0f} / "
                          f"{np.median([x['n'] for x in e]):.0f} / {np.median([x['zeit'] for x in e]):.0f} "
                          f"({len(e)}, {sum(not x['optimal'] for x in e)} Limit)")
        zl.append(f"| {nm(a)} | " + " | ".join(zellen) + " |")
    zl += ["", "## Je Instanz: Gesamtzeit am Stand mit KP 0,25 % und 1 % (s; * = nicht gelöst)", "",
           "| Arm, KP | " + " | ".join(namen) + " |", "|---|" + "--:|" * len(namen)]
    for a in arme:
        for g in (1.0, 0.25):
            zl.append(f"| {nm(a)}, {g} | " + " | ".join(
                f"{gz(a, n, g):.0f}" + ("" if (eintrag(a, n, g) or {}).get("optimal") else "*") for n in namen) + " |")
    alle_st = [s for v in D.values() for s in v if not s.get("uebersprungen")]
    opt = [abs(s["optimum_abweichung"]) for s in alle_st if s.get("optimal") and s.get("optimum_abweichung") is not None]
    zl += ["", "## Prüfungen", "",
           f"- Optimum des B&C gegen z*: größte relative Abweichung {max(opt) if opt else float('nan'):.2e} über "
           f"{len(opt)} gelöste Stände.",
           f"- LP-Wert der Stände gegen den Verlauf: größte relative Abweichung "
           f"{max((abs(s['lp_abweichung']) for s in alle_st), default=float('nan')):.2e} über {len(alle_st)} Stände.",
           f"- Rückgaben: {sum(v == 0 for v in meta['rueckgaben'].values())} von {len(meta['rueckgaben'])} mit 0."]
    text = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def main():
    sys.path.insert(0, str(SSLP))
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "job", "bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--arme", default=None)
    ap.add_argument("--instanzen", default=None)
    ap.add_argument("--bnc-limit", type=float, default=3600.0)
    ap.add_argument("--pool", type=int, default=60)
    ap.add_argument("--label", default="stufe3_nach")
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.was == "job":
        return job(a.lauf)
    if a.was == "bericht":
        print(bericht(a.lauf.resolve()))
        return
    lauf = alle(a.lauf, a.arme.split(",") if a.arme else None, a.instanzen.split(",") if a.instanzen else None,
                a.bnc_limit, a.pool, a.label, a.fortsetzen)
    print(f"Lauf fertig: {lauf}", flush=True)


if __name__ == "__main__":
    main()
