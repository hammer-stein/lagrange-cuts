"""Bericht zum |S|=200-Lauf U-B (Konzept `netz_sslp/KONZEPT_S200_UB.md`, Entscheide des Nutzers 18.12.2026).

Online (Stufe 10 von `gesamtzeit.lauf`): U-B mit Attention (A) und ohne (C), je Saaten 1–3, gegen RLS (veröffentlicht,
eigener Frühabbruch) und Lbb auf den 12 sslp*_200; Wirtslimit 7.200 s, der Wirt endet am Paper-Stand (`paper_stopp`).
Orakel (`gesamtzeit.orakel_staende --paper-zuerst`) nur für Saat 1 (A1, C1, RLS, Lbb).

Gesamtzeit = Wirt bis zum Paper-Stand + B&C; nicht gelöst = Wirtslimit + B&C-Limit (zensiert). SGM mit Shift 10 s;
„Mittel“ = je Instanz geometrisches Mittel der Saaten; p = exakter Wilcoxon zweiseitig auf log(t + 10). Eine Aussage
gegen einen Bezug gilt, wenn auch die schlechteste Saat vorn liegt (wie im Schlusslauf |S| = 50). A gegen C ist
beschreibend (Bezug: Grenze g = 5,1 % aus der Eichung des Bauform-Laufs).

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.s200_ub bericht gesamtzeit/laeufe/<O10> [--orakel gesamtzeit/laeufe/<Orakel-Lauf>]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
sys.path.insert(0, str(SSLP))

from netz_sslp.nacht2 import wilcoxon_p  # noqa: E402

PREFIX = "reih_zent_b0.05_netz_UB_"
ARM = re.compile(r"^UB_([AC])(\d)$")
SHIFT, G_BAUFORM = 10.0, 0.051
NAMEN = {"A": "A (mit Attention)", "C": "C (ohne Attention)"}


def _sgm(x) -> float:
    x = np.asarray(list(x), float)
    return float(np.exp(np.mean(np.log(x + SHIFT))) - SHIFT)


def _jl(p: Path) -> list[dict]:
    return [json.loads(z) for z in p.read_text(encoding="utf-8").splitlines() if z.strip()] if p.exists() else []


def _vgl(v: list[float], r: list[float]) -> dict:
    d = np.log(np.asarray(v) + SHIFT) - np.log(np.asarray(r) + SHIFT)
    return dict(q=(_sgm(v) + SHIFT) / (_sgm(r) + SHIFT), schneller=int(sum(a < b for a, b in zip(v, r))),
                p=float(wilcoxon_p(d)))


def bericht(o: Path, orakel: Path | None) -> str:
    meta = json.loads((o / "meta.json").read_text(encoding="utf-8"))
    inst, kappe = meta["instanzen"], meta["zeitlimit"] + meta["bnc_limit"]
    T, zens, abbr = {}, 0, {}
    for arm in meta["arme"]:
        for n in inst:
            r = next((r for r in _jl(o / arm / n / "bnc.jsonl") if "paper" in r["ziele"]), None)
            ok = r is not None and r.get("optimal")
            T[arm, n] = r["zeit"] + r["zeit_bnc"] if ok else kappe
            zens += not ok
            e = json.loads((o / arm / n / "ergebnis.json").read_text(encoding="utf-8"))
            k = abbr.setdefault(arm, {})
            k[e.get("abbruch") or "?"] = k.get(e.get("abbruch") or "?", 0) + 1
    ub = [a for a in meta["arme"] if a.startswith(PREFIX)]
    form = {}
    for a in ub:
        m = ARM.match(a[len(PREFIX) - 3:])
        form.setdefault(m.group(1), {})[int(m.group(2))] = a
    reihe = lambda a: [T[a, n] for n in inst]  # noqa: E731
    mittel = {f: [float(np.exp(np.mean([np.log(T[a, n] + SHIFT) for a in s.values()])) - SHIFT) for n in inst]
              for f, s in form.items()}
    rueck = meta.get("rueckgaben", {})
    zl = [f"# |S|=200-Lauf U-B: `{o.name}`", "",
          f"Paper-Regel (RLS mit eigenem Frühabbruch), Wirtslimit {meta['zeitlimit']:.0f} s mit Stopp am Paper-Stand, "
          f"B&C am Paper-Stand bis {meta['bnc_limit']:.0f} s; nicht gelöst = {kappe:.0f} s (zensiert). SGM mit Shift "
          f"{SHIFT:g} s, „Mittel“ = je Instanz geometrisches Mittel der Saaten, p = exakter Wilcoxon zweiseitig. "
          f"{len(inst)} Instanzen. Konzept `netz_sslp/KONZEPT_S200_UB.md`.", "",
          f"Rückgaben ≠ 0: {sum(1 for v in rueck.values() if v)} von {len(rueck)}; zensierte Zeiten: {zens}.", "",
          "## Ende des Wirts je Arm (Abbruchgrund: Anzahl)", "",
          "| Arm | Abbruch |", "|---|---|"]
    zl += [f"| {a[len(PREFIX):] if a.startswith(PREFIX) else a} | "
           + ", ".join(f"{k}: {v}" for k, v in sorted(abbr[a].items())) + " |" for a in meta["arme"]]
    zl += ["", "„paper“ = Stopp am Paper-Stand; „kein_cut“ = Wirt vor der Regel von selbst fertig; „zeit“ = Wirtslimit vor "
           "der Regel; „frueh“ = Frühabbruch von RLS.", ""]
    erg = dict(lauf=o.name, paper={}, a_c={}, orakel={})

    zl += ["## Paper-Regel (Hauptmaß)", ""]
    for f in sorted(form):
        zl += [f"### U-B {NAMEN[f]}", "", "| U-B | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |",
               "|---|--:|--:|--:|--:|--:|--:|--:|"]
        zeilen = {f"Saat {s}": reihe(a) for s, a in sorted(form[f].items())}
        zeilen["Mittel"] = mittel[f]
        erg["paper"][f] = {}
        for k, v in zeilen.items():
            c, l = _vgl(v, reihe("cl")), _vgl(v, reihe("lg"))
            erg["paper"][f][k] = dict(sgm=_sgm(v), cl=c, lg=l)
            zl.append(f"| {k} | {_sgm(v):.0f} | {c['q']:.3f} | {c['schneller']}/{len(inst)} | {c['p']:.3f} | "
                      f"{l['q']:.3f} | {l['schneller']}/{len(inst)} | {l['p']:.3f} |")
        for ref, name in (("cl", "RLS"), ("lg", "Lbb")):
            s = max((k for k in erg["paper"][f] if k.startswith("Saat")), key=lambda k: erg["paper"][f][k][ref]["q"])
            x = erg["paper"][f][s][ref]
            zl.append(f"- Gegen {name}: schlechteste Saat {s} mit {x['q']:.3f} ({x['schneller']}/{len(inst)}, "
                      f"p {x['p']:.3f}) → {'vorn' if x['q'] < 1 else 'nicht vorn'}"
                      + (", signifikant" if x["q"] < 1 and x["p"] < 0.05 else "") + ".")
        zl.append("")
    zl += [f"RLS {_sgm(reihe('cl')):.0f} s, Lbb {_sgm(reihe('lg')):.0f} s; Lbb / RLS "
           f"{_vgl(reihe('lg'), reihe('cl'))['q']:.3f}.", ""]

    if {"A", "C"} <= set(form):
        zl += ["## A gegen C (beschreibend)", "", "| C / A | Verhältnis | schneller |", "|---|--:|--:|"]
        for s in sorted(set(form["A"]) & set(form["C"])):
            x = _vgl(reihe(form["C"][s]), reihe(form["A"][s]))
            erg["a_c"][f"Saat {s}"] = x
            zl.append(f"| Saat {s} | {x['q']:.3f} | {x['schneller']}/{len(inst)} |")
        x = _vgl(mittel["C"], mittel["A"])
        erg["a_c"]["Mittel"] = x
        zl += [f"| Mittel | {x['q']:.3f} | {x['schneller']}/{len(inst)} (p {x['p']:.3f}) |", "",
               f"Bezug: Grenze g = {100 * G_BAUFORM:.1f} % aus der Eichung des Bauform-Laufs (|S| = 50).", ""]

    if orakel is not None:
        from gesamtzeit.orakel_staende import ergebnisse
        E, om = ergebnisse(orakel.resolve())
        oi = om["instanzen"]
        zl += [f"## Orakel-Wechsel (Saat 1, `{orakel.name}`, Paper-Stand zuerst)", "",
               "Paper-Wert und Orakel aus demselben Lauf (Paper-Stand zuerst gelöst, Kappe = Paper-Wert); berichtet wird "
               "die Nachmessung des Orakel-Stands.", "",
               "| Arm | Orakel (s) | Paper im Orakel-Lauf (s) | Orakel / Paper | / RLS | schneller | p | / Lbb | schneller "
               "| p | B&C-Faktor zum Online-Lauf (Median) |", "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
        R = lambda a, k: [E[a, n][k] for n in oi]  # noqa: E731
        for a in om["arme"]:
            o2, pp = R(a, "T2"), R(a, "paper")
            fk = [E[a, n]["faktor"] for n in oi if E[a, n].get("faktor")]
            c = _vgl(o2, R("cl", "T2")) if a != "cl" else None
            l = _vgl(o2, R("lg", "T2")) if a != "lg" else None
            erg["orakel"][a] = dict(orakel=_sgm(o2), paper=_sgm(pp), cl=c, lg=l, faktor=float(np.median(fk)) if fk else None)
            nm = a[len(PREFIX):] if a.startswith(PREFIX) else {"cl": "RLS", "lg": "Lbb"}.get(a, a)
            fz = lambda x: f"{x['q']:.3f} | {x['schneller']}/{len(oi)} | {x['p']:.3f}" if x else "– | – | –"  # noqa: E731
            zl.append(f"| {nm} | {_sgm(o2):.0f} | {_sgm(pp):.0f} | {(_sgm(o2) + SHIFT) / (_sgm(pp) + SHIFT):.3f} | "
                      f"{fz(c)} | {fz(l)} | {np.median(fk) if fk else float('nan'):.2f} |")
        zl.append("")

    zl += ["## Je Instanz (Paper-Regel, Gesamtzeit in s)", "",
           "| Instanz | " + " | ".join(f"{f} Mittel" for f in sorted(form)) + " | RLS | Lbb |",
           "|---|" + "--:|" * (len(form) + 2)]
    for j, n in enumerate(inst):
        zl.append(f"| {n} | " + " | ".join(f"{mittel[f][j]:.0f}" for f in sorted(form))
                  + f" | {T['cl', n]:.0f} | {T['lg', n]:.0f} |")
    text = "\n".join(zl) + "\n"
    (o / "ERGEBNIS_S200.md").write_text(text, encoding="utf-8")
    (o / "ergebnis_s200.json").write_text(json.dumps(erg, indent=1, default=float), encoding="utf-8")
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["bericht"])
    ap.add_argument("lauf", type=Path)
    ap.add_argument("--orakel", type=Path, default=None)
    a = ap.parse_args()
    print(bericht(a.lauf.resolve(), a.orakel))


if __name__ == "__main__":
    main()
