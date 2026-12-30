"""Wechselregel B „B&C-Proben“ (Nutzerentscheid 30./31.12.2026), Festlegung in `BDD3/WECHSELREGEL_B.md`.

Wertet Regel B nachträglich aus fertigen Aufträgen aus (S3 `S3_E`, Hauptlauf `H`): Wurzelzeiten, Schranken und Cuts
stammen aus `wurzel.json` und `cuts.npz`, neu gerechnet werden nur die Proben. Die Ordner der Läufe werden nur gelesen,
alles Neue liegt in `<suite>/proben_B/<stufe>/`. `netz_sslp/paket_c.py` bleibt unverändert (Teil des eingefrorenen
Hauptlaufs).

Aufruf aus dem Problemordner (z. B. `BDD3/CFLS`), nach dem Ende des Hauptlaufs:
  python ../SSLP/netz_sslp/proben.py plan     cfls.paket_c <suite> S3|H                  nur Obergrenzen, rechnet nichts
  python ../SSLP/netz_sslp/proben.py rechnen  cfls.paket_c <suite> S3|H --parallel 32    fortsetzbar, dann Bericht
  python ../SSLP/netz_sslp/proben.py bericht  cfls.paket_c <suite> S3|H
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SSLP = Path(__file__).resolve().parents[1]
sys.path[:] = [p for p in sys.path if Path(p or '.').resolve() != SSLP / "netz_sslp"]   # sonst verdecken Nachbarmodule
for _p in (str(SSLP), os.getcwd()):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from netz_sslp import paket_c as K  # noqa: E402

ANTEIL = 0.5      # Budget einer Probe = ANTEIL × Wurzelzeit am Stand
FAKTOR = 2.0      # nächste Probe frühestens bei FAKTOR × Wurzelzeit der letzten Probe
REGEL = SSLP.parent / "WECHSELREGEL_B.md"


# ---------------------------------------------------------------------------------------------------- die Regel
def ablauf(staende: dict, paper: int, limit: float, probe) -> dict:
    """Regel B auf einem Verlauf. `staende`: {i: dict(zeit, …)} mit −1 = LP-Wurzel, sonst Phasenenden. `probe(i, budget)`
    → dict(optimal, zeit, …) ist die Probe am Stand i. Ergebnis: ende „probe“ / „paper“ / „limit“, Stand, `verbraucht` =
    Zeit aller gescheiterten Proben. Bei „paper“ folgt das endgültige B&C am Paper-Stand (nicht hier gerechnet)."""
    verbraucht, naechste, proben = 0.0, 0.0, []
    staende = {int(j): s for j, s in staende.items()}
    for i in sorted(staende):
        t = float(staende[i]["zeit"])
        if verbraucht + t >= limit:
            return dict(ende="limit", stand=i, verbraucht=verbraucht, proben=proben, gesamt=limit)
        if i >= paper:
            return dict(ende="paper", stand=i, verbraucht=verbraucht, proben=proben, gesamt=None)
        if t < naechste:
            continue
        budget = min(ANTEIL * t, limit - verbraucht - t)
        naechste = FAKTOR * t
        r = probe(i, budget)
        proben.append(dict(stand=i, wurzel=t, budget=budget, **r))
        if r["optimal"]:
            return dict(ende="probe", stand=i, verbraucht=verbraucht, proben=proben, gesamt=verbraucht + t + r["zeit"])
        verbraucht += max(budget, r["zeit"])
    raise RuntimeError("Paper-Stand fehlt im Verlauf")


# ---------------------------------------------------------------------------------------------------- ein Auftrag
def _wurzel(o: Path) -> tuple[dict, dict, dict]:
    e, w = K.lesen(o / "ergebnis.json"), K.lesen(o / "wurzel.json")
    return e, w, {int(i): s for i, s in w["staende"].items()}


def einzel(w, quelle: Path, ziel: Path) -> None:
    """Proben eines Auftrags nacheinander, dazu die Kontrolle: das B&C am Paper-Stand noch einmal (nur Auskunft)."""
    e, wz, st = _wurzel(quelle)
    ic, cuts = w.laden(e["instanz"]), K.cuts_laden(quelle / "cuts.npz")
    if len(cuts) != wz["n_cuts"]:
        raise RuntimeError(f"cuts.npz passt nicht zu wurzel.json: {quelle}")

    def probe(i: int, budget: float) -> dict:
        k = K.kandidat(w, ic, cuts, st[i], st[i]["zeit"] + budget, ziel, i)
        return {f: k[f] for f in ("optimal", "zeit", "wert", "schranke", "status", "knoten") if f in k}

    t0 = time.time()
    r = ablauf(st, int(e["paper"]), float(e["zeitlimit"]), probe)
    kp, kontrolle = e["kandidaten"].get(str(e["paper"])), None
    if kp and kp["optimal"]:
        (ziel / "kontrolle").mkdir(exist_ok=True)
        b = w.baum(ic, cuts, kp["n_cuts"], 3 * kp["zeit"] + 60, ziel / "kontrolle" / f"baum_{e['paper']}.log",
                   kp["lb_wurzel"])
        kontrolle = dict(lauf=kp["zeit"], hier=b["zeit"], optimal=b["optimal"], knoten_lauf=kp.get("knoten"),
                         knoten_hier=b.get("knoten"))
    K.schreiben(ziel / "proben.json", dict(r, instanz=e["instanz"], arm=e["arm"], anteil=ANTEIL, faktor=FAKTOR,
                                           kontrolle=kontrolle, wandzeit=time.time() - t0))


def als_ergebnis(e: dict, p: dict) -> dict:
    """Auftrag unter Regel B im Format von `paket_c.vergleich` (Stand „B“ als Paper-Stand). Endet die Regel am
    Paper-Stand, zählt dessen B&C aus dem Lauf plus die Zeit der gescheiterten Proben."""
    kand = {f"probe_{q['stand']}": dict(q, gesamt=math.inf, optimal=False) for q in p["proben"]}   # nur Schranken
    limit = float(e["zeitlimit"])
    if p["ende"] == "probe":
        kand["B"] = dict(p["proben"][-1], gesamt=p["gesamt"])
    elif p["ende"] == "paper" and (k := e["kandidaten"].get(str(e["paper"]))):
        g = k["gesamt"] + p["verbraucht"]
        kand["B"] = dict(k, gesamt=g, optimal=bool(k["optimal"]) and g <= limit)
    return dict(e, paper="B", kandidaten=kand)


# ---------------------------------------------------------------------------------------------------- Suite
def auftraege(w, suite: Path, stufe: str) -> dict:
    """{Menge: {(Instanz, Arm): Ordner}} aller fertigen Aufträge; ohne die Stufe vollständig abgeschlossen: Fehler."""
    if stufe == "S3":
        s = K.lesen(suite / "s3.json")
        return {"E": {(n, a): K.job_ordner(suite / "S3_E", n, a, s["variante"]) for n in w.E for a in ("rls", "1")}}
    if not (suite / "bericht.json").exists():
        raise RuntimeError("Hauptlauf nicht abgeschlossen (bericht.json fehlt)")
    k = K.pruefen(w, suite)
    return {m: {(n, a): K.job_ordner(suite / "H", n, a, k["variante"]) for n in inst for a in k["arme"]}
            for m, inst in k["mengen"].items()}


def _jobs(w, suite: Path, stufe: str) -> list[tuple[Path, Path]]:
    aus = [(o, suite / "proben_B" / stufe / o.name) for v in auftraege(w, suite, stufe).values() for o in v.values()]
    return [(o, z) for o, z in aus if (o / "wurzel.json").exists()]        # BDD3 hat eigenen Ablauf und keine Stände


def plan(w, suite: Path, stufe: str, parallel: int) -> dict:
    """Obergrenze der Rechenzeit: alle Proben scheitern, dazu die Kontrolle. Rechnet nichts."""
    zeiten = []
    for o, _ in _jobs(w, suite, stufe):
        e, _w, st = _wurzel(o)
        r = ablauf(st, int(e["paper"]), float(e["zeitlimit"]), lambda i, b: dict(optimal=False, zeit=b))
        k = e["kandidaten"].get(str(e["paper"]))
        zeiten.append(r["verbraucht"] + (k["zeit"] if k and k["optimal"] else 0.0))
    aus = dict(auftraege=len(zeiten), summe_h=sum(zeiten) / 3600, laengster_h=max(zeiten) / 3600,
               wand_h_hoechstens=(sum(zeiten) / max(parallel, 1) + max(zeiten)) / 3600)
    print("PLAN " + json.dumps({k: round(v, 2) for k, v in aus.items()}), flush=True)
    return aus


def rechnen(modul: str, w, suite: Path, stufe: str, parallel: int) -> None:
    def eins(paar) -> None:
        o, z = paar
        if (z / "proben.json").exists():
            return
        z.mkdir(parents=True, exist_ok=True)
        with (z / "stdout.log").open("a", encoding="utf-8") as log:
            subprocess.run([sys.executable, str(Path(__file__).resolve()), "job", modul, str(suite), stufe, "--quelle",
                            str(o), "--ziel", str(z)], check=True, stdout=log, stderr=subprocess.STDOUT,
                           env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1"))
    jobs = _jobs(w, suite, stufe)
    ordner = suite / "proben_B" / stufe
    ordner.mkdir(parents=True, exist_ok=True)
    fest = dict(anteil=ANTEIL, faktor=FAKTOR, regel=K.sha(REGEL), code=K.sha(Path(__file__)))
    datei = ordner / "festlegung.json"
    if datei.exists() and K.lesen(datei) != fest:
        raise RuntimeError(f"Regel oder Code seit Beginn der Proben verändert: {datei}")
    K.schreiben(datei, fest)
    with ThreadPoolExecutor(max(1, parallel)) as pool:
        list(pool.map(eins, jobs))


def bericht(w, suite: Path, stufe: str) -> dict:
    """NLrb/RLS* unter Regel B gegen beide Bezüge: RLS* mit Regel B und RLS* mit seiner veröffentlichten Regel
    (= Paper-Stand). Dazu Paper gegen Paper, B gegen Paper je Verfahren, Kontrolle der Messbedingungen."""
    aus = dict(stufe=stufe, regel="B&C-Proben", anteil=ANTEIL, faktor=FAKTOR, mengen={})
    for menge, ordner in auftraege(w, suite, stufe).items():
        inst = list(dict.fromkeys(n for n, _ in ordner))
        arme = list(dict.fromkeys(a for _, a in ordner))
        erg, enden, kontrolle = {}, {}, {}
        for (n, a), o in ordner.items():
            e = K.lesen(o / "ergebnis.json")
            erg[n, a + "_paper"] = e
            erg[n, a] = e
            if (o / "wurzel.json").exists():
                p = K.lesen(suite / "proben_B" / stufe / o.name / "proben.json")
                erg[n, a] = als_ergebnis(e, p)
                enden.setdefault(a, []).append(p["ende"])
                q = p["kontrolle"]
                if q and q["optimal"] and q["knoten_lauf"] == q["knoten_hier"] and q["lauf"] >= 1:
                    kontrolle.setdefault(a, []).append(q["hier"] / q["lauf"])
        netze = [a for a in arme if a in K.SAATEN]
        v = {}
        for s in netze:
            v[f"{s} B / rls B"] = K.vergleich(erg, inst, s, "rls", "paper")
            v[f"{s} B / rls veröffentlicht"] = K.vergleich(erg, inst, s, "rls_paper", "paper")
            v[f"{s} Paper / rls veröffentlicht"] = K.vergleich(erg, inst, s + "_paper", "rls_paper", "paper")
            if "bdd3" in arme:
                v[f"{s} B / bdd3"] = K.vergleich(erg, inst, s, "bdd3", "paper")
        for a in ["rls", *netze]:
            v[f"{a} B / {a} Paper"] = K.vergleich(erg, inst, a, a + "_paper", "paper")
        # Schranken nur über die Aufträge und Proben, die einen gelösten Stand haben (Prüfung des Pakets C)
        falsch = K.unvertraeglich(erg, inst, tuple(arme) + tuple(a + "_paper" for a in arme))
        aus["mengen"][menge] = dict(
            vergleiche=v, unvertraeglich=falsch,
            zeiten={n: {a: dict(B=K.zeit(erg[n, a], "paper"), paper=K.zeit(erg[n, a + "_paper"], "paper")) for a in arme}
                    for n in inst},
            ende={a: {x: l.count(x) for x in ("probe", "paper", "limit")} for a, l in enden.items()},
            kontrolle={a: dict(n=len(l), median=sorted(l)[len(l) // 2]) for a, l in kontrolle.items()})
        for name, s in v.items():
            print(f"REGEL B {stufe} {menge} {name}: faktor={s['faktor']:.3f} siege={s['siege']}/{s['n']} p={s['p']:.3f}")
        print(f"REGEL B {stufe} {menge} unverträglich={len(falsch)} Kontrolle B&C hier/Lauf "
              f"{aus['mengen'][menge]['kontrolle']}", flush=True)
    K.schreiben(suite / f"bericht_proben_{stufe}.json", aus)
    return aus


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schritt", choices=("plan", "rechnen", "bericht", "job"))
    ap.add_argument("modul", help="Wirtsmodul des Problems, z. B. cfls.paket_c")
    ap.add_argument("suite", type=Path)
    ap.add_argument("stufe", choices=("S3", "H"))
    ap.add_argument("--parallel", type=int, default=32)
    ap.add_argument("--quelle", type=Path)
    ap.add_argument("--ziel", type=Path)
    a = ap.parse_args()
    suite = a.suite.resolve()
    w = importlib.import_module(a.modul).wirt(suite)
    if a.schritt == "job":
        einzel(w, a.quelle, a.ziel)
    elif a.schritt == "plan":
        plan(w, suite, a.stufe, a.parallel)
    else:
        if a.schritt == "rechnen":
            plan(w, suite, a.stufe, a.parallel)
            rechnen(a.modul, w, suite, a.stufe, a.parallel)
        bericht(w, suite, a.stufe)


if __name__ == "__main__":
    main()
