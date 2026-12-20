"""R1: Lesarten des Nachbaus Deng & Xie und Schätzung von K (today/plan-smrcsp-dx-rls-nlrb.md, Abschnitt 1.5).

  python -m smrcsp.r1 anlegen [--zeit 600] [--saaten 1 2 3] [--label r1]
  python -m smrcsp.r1 starten ergebnisse/<suite> [--parallel 4] [--fortsetzen]
  python -m smrcsp.r1 auswerten ergebnisse/<suite>

Teil A (Lesarten): die vier Klassen mit |J| = 5 aus Tab. 2, K = 3, Saaten 1–3. Arme L, B, SB, R in den Lesarten
muster, muster_m, stern, stern_m (dx.LESARTEN), dazu EF als Kontext. Teil B (K): EF für K ∈ {1, …, 5} und Saaten 1–5
auf den Klassen mit N = 10 (bei N = 100 löst die EF nicht sicher in der Zeitgrenze; Probelauf: 30 s, offen).
Ein Thread je Auftrag, Python aus BDD3/SSLP/.venv-g10.

Regel (vorab festgelegt, Plan 1.5):
- Single oder Multi: R in „muster“ gegen „muster_m“, SGM (Shift 10 s) über alle Instanzen; Multi nur, wenn es mehr
  als 10 % schneller ist.
- Muster getroffen in der gewählten Form, wenn (a) R in ≥ 3 von 4 Klassen schneller als L und als B ist (SGM über
  die Saaten), (b) der Median der Knoten von R über die Instanzen mit |J_B| = 10 höchstens 25 ist und (c) das
  geometrische Mittel von (Knoten R + 1)/(Knoten SB + 1) über alle Instanzen zwischen 1/3 und 3 liegt.
- K: Abstand d(K) = Σ_{Klassen mit N = 10} |log(Median der optimalen EF-Werte / Tab. 2)|; gewählt wird argmin d, K = 3 bleibt,
  solange das beste K den Abstand nicht um mehr als 10 % gegenüber K = 3 senkt.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

WURZEL = Path(__file__).resolve().parents[1]
KLASSEN = [(5, 5, 10, 10), (5, 5, 10, 100), (5, 10, 10, 10), (5, 10, 10, 100)]
TAB2 = {(5, 5, 10, 10): 243.1, (5, 5, 10, 100): 256.1, (5, 10, 10, 10): 135.6, (5, 10, 10, 100): 139.9}
TAB2_ZEIT = {   # Deng & Xie, Tab. 2: Zeit (s) / Knoten je Arm
    (5, 5, 10, 10): {"L": (5.7, 1570), "B": (7.0, 1794), "SB": (8.4, 422), "R": (3.7, 428)},
    (5, 5, 10, 100): {"L": (47.7, 1574), "B": (56.3, 1717), "SB": (70.3, 390), "R": (30.7, 392)},
    (5, 10, 10, 10): {"L": (36.8, 1215), "B": (38.7, 1349), "SB": (2.2, 23), "R": (0.4, 1)},
    (5, 10, 10, 100): {"L": (321.3, 1248), "B": (332.1, 1337), "SB": (16.6, 11), "R": (3.7, 1)},
}
ARME = ("L", "B", "SB", "R")
LESARTEN = ("muster", "muster_m", "stern", "stern_m")
K_WERTE = (1, 2, 3, 4, 5)
SHIFT = 10.0


def anlegen(zeit: float, saaten: list[int], label: str, threads: int = 1) -> Path:
    from smrcsp.daten import erzeugen

    suite = WURZEL / "ergebnisse" / f"{time.strftime('%Y%m%d-%H%M%S')}_{label}"
    (suite / "instanzen").mkdir(parents=True)
    jobs = []
    for kl in KLASSEN:
        for K in K_WERTE:
            for saat in range(1, 6):
                if kl[3] != 10 and not (K == 3 and saat in saaten):
                    continue
                inst = erzeugen(*kl, saat=saat, K=K)
                pfad = suite / "instanzen" / f"{inst.name}.json"
                inst.speichern(pfad)
                verfahren = ["ef"]
                if K == 3 and saat in saaten:
                    verfahren += [f"dx-{a}-{l}" for l in LESARTEN for a in ARME]
                jobs += [(inst.name, v, pfad) for v in verfahren]
    for name, v, pfad in jobs:
        job = suite / "jobs" / f"{name}__{v}"
        (job / "Results").mkdir(parents=True)
        (job / "gurobi.env").write_text(f"Threads {threads}\n")
        (job / "auftrag.json").write_text(json.dumps({"instanz": str(pfad), "verfahren": v, "zeit": zeit,
                                                      "threads": threads}))
    meta = {"zeit": zeit, "saaten": saaten, "label": label, "threads": threads, "klassen": KLASSEN,
            "lesarten": LESARTEN, "K": K_WERTE, "jobs": len(jobs)}
    (suite / "meta.json").write_text(json.dumps(meta, indent=1))
    return suite


def starten(suite: Path, parallel: int, fortsetzen: bool = False, nur: str | None = None) -> None:
    from smrcsp.lauf import ausfuehren
    ausfuehren(suite, parallel, fortsetzen=fortsetzen, nur=nur)
    print(auswerten(suite))


# ---------------------------------------------------------------------------------------------------------------------
def _laden(suite: Path) -> dict:
    erg = {}
    for job in sorted((suite / "jobs").iterdir()):
        name, v = job.name.split("__")
        e = job / "ergebnis.json"
        if e.exists():
            erg[name, v] = json.loads(e.read_text())
    return erg


def _name(kl, K, saat) -> str:
    return f"smrcsp_{kl[0]}_{kl[1]}_{kl[2]}_{kl[3]}_k{K}_s{saat}"


def _sgm(werte) -> float:
    w = np.asarray(werte, float)
    return float(np.exp(np.mean(np.log(w + SHIFT))) - SHIFT)


def auswerten(suite: Path) -> str:
    meta = json.loads((suite / "meta.json").read_text())
    saaten, zeit = meta["saaten"], meta["zeit"]
    E = _laden(suite)
    out = [f"# R1: Lesarten Deng & Xie und K ({suite.name})", "",
           f"Zeitgrenze {zeit:.0f} s, Saaten {saaten}, K = 3. Zeit = SGM (Shift {SHIFT:.0f} s) über die Saaten, "
           "nicht gelöste Aufträge mit ihrer Laufzeit (≈ Grenze); Knoten = Median; „ungelöst“ = Zahl ohne Status 2.", ""]

    def zelle(kl, v):
        es = [E.get((_name(kl, 3, s), v)) for s in saaten]
        es = [e for e in es if e]
        if not es:
            return None
        t = _sgm([e["TotalTime"] for e in es])
        kn = float(np.median([e["Nodes"] for e in es]))
        offen = sum(int(e.get("status", 2) != 2) for e in es)
        return t, kn, offen, len(es)

    # Tabellen je Lesart
    for les in LESARTEN:
        out += [f"## Lesart {les}", "", "| Klasse | " + " | ".join(ARME) + " | EF |", "|---|" + "---|" * 5]
        for kl in KLASSEN:
            z = []
            for v in [f"dx-{a}-{les}" for a in ARME] + ["ef"]:
                c = zelle(kl, v)
                z.append("–" if c is None else f"{c[0]:.1f} / {c[1]:.0f}" + (f" ({c[2]} ungelöst)" if c[2] else ""))
            out.append(f"| {','.join(map(str, kl))} | " + " | ".join(z) + " |")
        out.append("")
    out += ["Deng & Xie, Tab. 2 (je eine Instanz, Zeit / Knoten):", "", "| Klasse | " + " | ".join(ARME) + " |",
            "|---|" + "---|" * 4]
    for kl in KLASSEN:
        out.append(f"| {','.join(map(str, kl))} | " + " | ".join(f"{TAB2_ZEIT[kl][a][0]} / {TAB2_ZEIT[kl][a][1]}"
                                                                  for a in ARME) + " |")
    out.append("")

    # Regel: Single oder Multi
    def r_zeiten(les):
        return [E[_name(kl, 3, s), f"dx-R-{les}"]["TotalTime"] for kl in KLASSEN for s in saaten
                if (_name(kl, 3, s), f"dx-R-{les}") in E]
    ts, tm = r_zeiten("muster"), r_zeiten("muster_m")
    wahl = "muster"
    if ts and tm and len(ts) == len(tm):
        sgm_s, sgm_m = _sgm(ts), _sgm(tm)
        wahl = "muster_m" if sgm_m < 0.9 * sgm_s else "muster"
        out += ["## Entscheide", "", f"- Single/Multi: R-SGM Single {sgm_s:.1f} s, Multi {sgm_m:.1f} s → **{wahl}**"]
    else:
        out += ["## Entscheide", "", "- Single/Multi: unvollständig, bleibt Single"]

    # Regel: Muster getroffen
    a_ok = 0
    for kl in KLASSEN:
        c = {a: zelle(kl, f"dx-{a}-{wahl}") for a in ARME}
        if all(c.values()) and c["R"][0] < c["L"][0] and c["R"][0] < c["B"][0]:
            a_ok += 1
    kn10 = [E[_name(kl, 3, s), f"dx-R-{wahl}"]["Nodes"] for kl in KLASSEN if kl[1] == 10 for s in saaten
            if (_name(kl, 3, s), f"dx-R-{wahl}") in E]
    med10 = float(np.median(kn10)) if kn10 else float("nan")
    quot = [(E[_name(kl, 3, s), f"dx-R-{wahl}"]["Nodes"] + 1) / (E[_name(kl, 3, s), f"dx-SB-{wahl}"]["Nodes"] + 1)
            for kl in KLASSEN for s in saaten
            if (_name(kl, 3, s), f"dx-R-{wahl}") in E and (_name(kl, 3, s), f"dx-SB-{wahl}") in E]
    gq = float(np.exp(np.mean(np.log(quot)))) if quot else float("nan")
    a, b, c = a_ok >= 3, med10 <= 25, (1 / 3 <= gq <= 3)
    out += [f"- (a) R schneller als L und B: {a_ok}/4 Klassen → {'erfüllt' if a else 'nicht erfüllt'}",
            f"- (b) Median Knoten R bei |J_B| = 10: {med10:.0f} → {'erfüllt' if b else 'nicht erfüllt'}",
            f"- (c) geom. Mittel (Knoten R + 1)/(Knoten SB + 1): {gq:.2f} → {'erfüllt' if c else 'nicht erfüllt'}",
            f"- **Muster {'getroffen' if a and b and c else 'nicht getroffen'}** (Lesart {wahl})"]

    # Regel: K
    d = {}
    KK = [kl for kl in KLASSEN if kl[3] == 10]
    zeilen_k = ["", "## K aus den Optimalwerten der erweiterten Form (Klassen mit N = 10)", "",
                "| K | " + " | ".join(','.join(map(str, kl)) for kl in KK) + " | Abstand d(K) |",
                "|---|" + "---|" * (len(KK) + 1)]
    for K in K_WERTE:
        med, summe, voll = [], 0.0, True
        for kl in KK:
            w = [E[_name(kl, K, s), "ef"]["ObjVal"] for s in range(1, 6)
                 if (_name(kl, K, s), "ef") in E and E[_name(kl, K, s), "ef"].get("status") == 2]
            if not w:
                med.append(float("nan")); voll = False
                continue
            m = float(np.median(w)); med.append(m)
            summe += abs(math.log(m / TAB2[kl]))
        d[K] = summe if voll else float("inf")
        zeilen_k.append(f"| {K} | " + " | ".join(f"{m:.1f}" for m in med) + f" | {d[K]:.3f} |")
    zeilen_k.append("| Tab. 2 | " + " | ".join(f"{TAB2[kl]}" for kl in KK) + " | |")
    best = min(d, key=d.get)
    K_wahl = best if d[best] < 0.9 * d.get(3, float("inf")) else 3
    zeilen_k += ["", f"- bestes K = {best} (d = {d[best]:.3f}), K = 3: d = {d.get(3, float('inf')):.3f} → **K = {K_wahl}**"]
    out += zeilen_k
    text = "\n".join(out) + "\n"
    (suite / "R1.md").write_text(text)
    (suite / "r1.json").write_text(json.dumps({"wahl": wahl, "a": a_ok, "med10": med10, "gq": gq,
                                               "getroffen": bool(a and b and c), "d": d, "K": K_wahl}, indent=1))
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("schritt", choices=["anlegen", "starten", "auswerten"])
    ap.add_argument("suite", nargs="?")
    ap.add_argument("--zeit", type=float, default=600)
    ap.add_argument("--saaten", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--label", default="r1")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--fortsetzen", action="store_true", help="fertige Aufträge überspringen")
    ap.add_argument("--nur", help="nur Aufträge, deren Name dies enthält, z. B. smrcsp_5_5_10_10_")
    args = ap.parse_args()
    if args.schritt == "anlegen":
        print(anlegen(args.zeit, args.saaten, args.label))
    elif args.schritt == "starten":
        starten(Path(args.suite), args.parallel, args.fortsetzen, args.nur)
    else:
        print(auswerten(Path(args.suite)))


if __name__ == "__main__":
    sys.path.insert(0, str(WURZEL))
    main()
