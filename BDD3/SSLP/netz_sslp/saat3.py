"""Nachmessung Saat 3 der Bauform-Tests (Attention, Verlauf, T3) auf gen201–212, Paper-Regel.

Lauf: `gesamtzeit.lauf alle --stufe 8 --netz13 <L> --modelle-datei modelle_saat3.json --pool-wirt 60 --label bauform_S3`
(Arme A3, B3, C3, D3, C3T3 und A_alt). Bericht: `python -m netz_sslp.saat3 <O_S3>` → `<O_S3>/ERGEBNIS_SAAT3.md`.

- Saat 3 allein: C/A, D/C, B/A, C3T3/C3 aus dem neuen Lauf (gleiche Last für alle Arme).
- Alle 3 Saaten: je Instanz geometrisches Mittel der Saaten; Saaten 1, 2 aus Stufe 1+2 (`O8`) bzw. Stufe 3 (`O3`).
  Lastabgleich: A_alt neu / A_alt in O8; berichtet roh und mit diesem Faktor auf die Saat-3-Zeiten.
- Die Grenzen sind die des Plans (g aus der Eichung von Stufe 1+2, ≥ 7/12), hier nur berichtet, kein neuer Entscheid.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from netz_sslp.bauform import PREFIX, SSLP, _paper, _sgm

O8 = SSLP / "gesamtzeit/laeufe/20261217-200127_bauform_O"
O3 = SSLP / "gesamtzeit/laeufe/20261217-220745_bauform_T3"
PAARE = [("Attention weg", "C", "A"), ("Verlauf auf C", "D", "C"), ("Verlauf auf A (Kontrolle)", "B", "A"),
         ("T3 auf C", "CT3", "C")]


def zeiten(lauf: Path, inst: list) -> dict:
    T = {}
    for arm in json.loads((lauf / "meta.json").read_text(encoding="utf-8"))["arme"]:
        for n in inst:
            if (lauf / arm / n).exists():
                T[arm[len(PREFIX):], n] = _paper(lauf / arm / n)[0]
    return T


def main(o: Path) -> str:
    meta = json.loads((o / "meta.json").read_text(encoding="utf-8"))
    inst = meta["instanzen"]
    g = json.loads((O8 / "ergebnis_bauform.json").read_text(encoding="utf-8"))["eichung"]["g"]
    T3n, T8, T3a = zeiten(o, inst), zeiten(O8, inst), zeiten(O3, inst)
    last = _sgm([T3n["Aalt", n] for n in inst]) / _sgm([T8["Aalt", n] for n in inst])

    def s3(v, n):                                     # Saat 3 (neuer Lauf)
        return T3n["C3T3" if v == "CT3" else v + "3", n]

    def s12(v, n, s, quelle):                         # Saaten 1, 2 aus O8 bzw. O3 (T3-Vergleich)
        if quelle == "O3":
            return T3a[(f"C{s}T3" if v == "CT3" else f"{v}{s}"), n]
        return T8[f"{v}{s}", n]

    zl = [f"# Nachmessung Saat 3: `{o.name}`", "",
          f"Paper-Regel, gen201–212, SGM Shift 10 s. Grenze g = {100 * g:.1f} % aus Stufe 1+2 (nur berichtet). "
          f"Last: A_alt neu / A_alt in Stufe 1+2 = {last:.3f}. Rückgaben ≠ 0: "
          f"{sum(1 for v in meta.get('rueckgaben', {}).values() if v)} von {len(meta.get('rueckgaben', {}))}.", "",
          "| Vergleich | Saat 1 | Saat 2 | **Saat 3** | 3 Saaten roh | schneller | 3 Saaten lastbereinigt | schneller |",
          "|---|--:|--:|--:|--:|--:|--:|--:|"]
    erg = {}
    for name, x, y in PAARE:
        q = "O3" if x == "CT3" else "O8"
        je = [_sgm([s12(x, n, s, q) for n in inst]) / _sgm([s12(y, n, s, q) for n in inst]) for s in (1, 2)]
        je.append(_sgm([s3(x, n) for n in inst]) / _sgm([s3(y, n) for n in inst]))
        aus = []
        for f in (1.0, 1 / last):
            mx = [np.exp(np.mean(np.log([s12(x, n, 1, q) + 10, s12(x, n, 2, q) + 10, f * s3(x, n) + 10]))) - 10
                  for n in inst]
            my = [np.exp(np.mean(np.log([s12(y, n, 1, q) + 10, s12(y, n, 2, q) + 10, f * s3(y, n) + 10]))) - 10
                  for n in inst]
            aus.append((_sgm(mx) / _sgm(my), int(sum(a < b for a, b in zip(mx, my)))))
        erg[name] = dict(je_saat=je, drei_roh=aus[0], drei_last=aus[1])
        zl.append(f"| {name} ({x}/{y}) | {je[0]:.3f} | {je[1]:.3f} | **{je[2]:.3f}** | {aus[0][0]:.3f} | "
                  f"{aus[0][1]}/12 | {aus[1][0]:.3f} | {aus[1][1]}/12 |")
    zl += ["", "Lesart wie im Plan: Attention bleibt weg, solange C/A ≤ 1 + g; Verlauf und T3 tragen nur bei "
               f"≤ {1 - g:.3f} und ≥ 7/12."]
    text = "\n".join(zl) + "\n"
    (o / "ERGEBNIS_SAAT3.md").write_text(text, encoding="utf-8")
    (o / "ergebnis_saat3.json").write_text(json.dumps(dict(g=g, last=last, paare=erg), indent=1), encoding="utf-8")
    return text


if __name__ == "__main__":
    print(main(Path(sys.argv[1]).resolve()))
