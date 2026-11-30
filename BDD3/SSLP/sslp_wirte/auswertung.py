"""Suite der eigenen Wirte je Instanz mit einer Ergebnisdatei von Chen & Luedtke vergleichen.

  ../PROX/.venv-bdd3/bin/python -m sslp_wirte.auswertung ergebnisse/<suite> [--cl IterRstrLag_0.5_10_True_1.0_0.01_True]

Schreibt <suite>/auswertung.md und <suite>/auswertung.json. Lücke = 100·(z* − LB)/|z*|, z* = ObjVal aus
<instanz>_BnC.txt von C&L (alle 24 gelöst). LB-Verlauf auf Rundenebene aus ergebnis.txt bzw. der C&L-Datei
(beide im selben Format: Runde, Zeit, LB, …), Zeiten ab Programmstart.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

from .daten import SSLP

PAPER = SSLP / "daten" / "chen_luedtke" / "Results_in_the_paper"
ZEITEN = (600, 1800, 3600)


def lesen(pfad: Path) -> tuple[list[tuple[float, float]], float | None]:
    """Letzten Lauf einer Datei im C&L-Format: [(zeit, LB)] und ggf. ObjVal des B&C-Abschlusses."""
    zeilen, objval = [], None
    for z in pfad.read_text().splitlines():
        t = z.split("\t")
        if not z.strip():
            continue
        if z.startswith("ObjVal:"):
            objval = float(dict(x.split(": ", 1) for x in t)["ObjVal"])
        elif t[0].isdigit():
            zeilen.append((float(t[1]), float(t[2])))
        else:                                   # Kopfzeile = neuer Lauf
            zeilen, objval = [], None
    return zeilen, objval


def luecke(lb: float, z: float) -> float:
    return 100 * (z - lb) / abs(z)


def kennzahlen(zeilen: list[tuple[float, float]], z: float) -> dict:
    k = {"runden": len(zeilen), "zeit_ende": zeilen[-1][0], "lb_ende": zeilen[-1][1],
         "luecke_ende": luecke(zeilen[-1][1], z)}
    for t in ZEITEN:
        vor = [lb for (zt, lb) in zeilen if zt <= t]
        k[f"luecke_{t}"] = luecke(vor[-1], z) if vor else None
    erreicht = [zt for (zt, lb) in zeilen if luecke(lb, z) <= 1.0]
    k["zeit_1pz"] = erreicht[0] if erreicht else None
    return k


def sgm(werte: list[float], shift: float = 10.0) -> float:
    return math.exp(statistics.fmean(math.log(w + shift) for w in werte)) - shift


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("suite")
    p.add_argument("--cl", default="IterRstrLag_0.5_10_True_1.0_0.01_True")
    a = p.parse_args()
    suite = Path(a.suite) if Path(a.suite).is_absolute() else SSLP / a.suite
    meta = json.loads((suite / "meta.json").read_text())
    zeilen_md, daten = [], {}
    for inst in meta["instanzen"]:
        _, z = lesen(PAPER / f"{inst}_BnC.txt")
        job = next(suite.glob(f"{inst}__*"))
        eig = kennzahlen(lesen(job / "ergebnis.txt")[0], z)
        eig["abbruch"] = json.loads((job / "ergebnis.json").read_text())["abbruch"]
        cl = kennzahlen(lesen(PAPER / f"{inst}_{a.cl}.txt")[0], z)
        daten[inst] = {"z_stern": z, "eigen": eig, "cl": cl}

    def f(x, n=2):
        return "–" if x is None else f"{x:.{n}f}"

    md = [f"# Auswertung {suite.name}", "",
          f"Verfahren {meta['verfahren']} gegen C&L `<instanz>_{a.cl}.txt`. Lücke in % zu z* (`_BnC.txt`), "
          "Rundenebene, Zeiten ab Programmstart. Rechner verschieden: Wandzeiten nur grob vergleichbar.", "",
          "| Instanz | Runden eigen/C&L | Ende eigen | Lücke 600 s | Lücke 1800 s | Lücke Ende | Zeit bis 1 % |",
          "|---|---|---|---|---|---|---|"]
    for inst, d in daten.items():
        e, c = d["eigen"], d["cl"]
        md.append(f"| {inst} | {e['runden']}/{c['runden']} | {e['zeit_ende']:.0f} s, {e['abbruch']} | "
                  f"{f(e['luecke_600'])} / {f(c['luecke_600'])} | {f(e['luecke_1800'])} / {f(c['luecke_1800'])} | "
                  f"{f(e['luecke_ende'])} / {f(c['luecke_ende'])} | {f(e['zeit_1pz'], 0)} / {f(c['zeit_1pz'], 0)} |")
    md += ["", "Je Zelle: eigen / C&L.", ""]
    for wer, name in (("eigen", "eigen"), ("cl", "C&L")):
        t = [d[wer]["zeit_1pz"] for d in daten.values()]
        drin = [x for x in t if x is not None]
        md.append(f"- {name}: 1 % erreicht auf {len(drin)}/{len(t)}, Median der erreichten "
                  f"{f(statistics.median(drin) if drin else None, 0)} s, verschobenes geom. Mittel (Shift 10 s, "
                  f"nicht erreicht = 3600 s) {sgm([x if x is not None else 3600.0 for x in t]):.0f} s, "
                  f"mittlere Endlücke {statistics.fmean(d[wer]['luecke_ende'] for d in daten.values()):.2f} %")
    (suite / "auswertung.md").write_text("\n".join(md) + "\n")
    (suite / "auswertung.json").write_text(json.dumps(daten, indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main()
