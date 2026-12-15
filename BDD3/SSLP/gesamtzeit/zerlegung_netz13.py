"""Zerlegung eines Gesamtzeitlaufs der Stufe 5/6 (beschreibend, 14.12.2026): Wirtszeit in Vorschlag, MILPs und Rest,
B&C, Gegenrechnung ohne Vorschlagszeit, gelöste Instanzen, Leave-one-out und Bootstrap des SGM-Verhältnisses je Paar.
Aufruf aus BDD3/SSLP:  .venv-g10/bin/python gesamtzeit/zerlegung_netz13.py <laufordner> <arm_a>:<arm_b> [...]
(ohne Paare: Stufe 5 Netz 2 / K37, Stufe 6 Netz 2 / Lbb und Netz 2 / Kern)."""
import json, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, ".")
from gesamtzeit.lauf import laden_lauf, gesamtzeit

L = Path(sys.argv[1] if len(sys.argv) > 1 else "gesamtzeit/laeufe/20261213-184607_freigabe_netz13")
d, meta = laden_lauf(L)
arme, namen = meta["arme"], meta["instanzen"]
kappe = meta["zeitlimit"] + meta["bnc_limit"]
P = "reih_zent_b0.05_"
paare = [tuple(p.split(":")) for p in sys.argv[2:]] or (
    [(P + "netz_szen", "lg"), (P + "netz_szen", P + "ridge_kern"), (P + "ridge_kern", "lg")] if meta.get("stufe") == 6
    else [(P + "netz_szen", P + "ridge_k37"), (P + "netz_gnn", P + "ridge_k37")])


def zer(a, n, g=0.5):
    T, status = gesamtzeit(d[a, n], g, kappe)
    st = next(s for s in d[a, n]["staende"] if g in s["ziele"])
    V = [json.loads(z) for z in open(L / a / n / "verlauf.jsonl", encoding="utf-8")]
    v0 = max((r for r in V if r["zeit"] <= st["zeit"] + 1e-6), key=lambda r: r["zeit"])
    return dict(T=T, ok=status == "ok", wirt=st["zeit"], bnc=st.get("zeit_bnc") or float("nan"), phase=st["phase"],
                vor=v0.get("vorschlag", 0.0), unter=v0["unter"], nsep=v0["n_sep"], ncuts=st["n"])


R = {(a, n): zer(a, n) for a in arme for n in namen}
kurz = lambda a: a.replace(P, "")
sgm = lambda x: float(np.exp(np.mean(np.log(np.asarray(x) + 10))) - 10)
print(f"Lauf {L.name}, Stufe {meta.get('stufe')}, KP 0,5 %\n\nMedian je Arm:")
for a in arme:
    f = lambda k: np.nanmedian([R[a, n][k] for n in namen])
    print(f"{kurz(a):12s} gelöst {sum(R[a, n]['ok'] for n in namen):2d}/12  T {f('T'):6.0f}  wirt {f('wirt'):5.0f}  vorschl "
          f"{f('vor'):5.1f}  MILPs-Zeit {f('unter'):5.0f}  B&C {f('bnc'):5.0f}  Phasen {f('phase'):3.0f}  MILPs {f('nsep'):5.0f}  "
          f"ms/MILP {1000 * np.median([R[a, n]['unter'] / max(R[a, n]['nsep'], 1) for n in namen]):5.0f}")
print("\nSGM nur Wirt bis Stand:", {kurz(a): round(sgm([R[a, n]['wirt'] for n in namen])) for a in arme})
print("SGM Wirt ohne Vorschlag:", {kurz(a): round(sgm([R[a, n]['wirt'] - R[a, n]['vor'] for n in namen])) for a in arme})
print("\nje Instanz T (s; * = nicht gelöst):")
print(f"{'':18s}" + "".join(f"{kurz(a):>12s}" for a in arme))
for n in namen:
    print(f"{n:18s}" + "".join(f"{R[a, n]['T']:11.0f}{'' if R[a, n]['ok'] else '*'}{' ' if R[a, n]['ok'] else ''}" for a in arme))
rng = np.random.default_rng(0)
for x, y in paare:
    if x not in arme or y not in arme:
        continue
    v = lambda ns: sgm([R[x, n]['T'] for n in ns]) / sgm([R[y, n]['T'] for n in ns])
    ohne = sgm([R[x, n]['T'] - R[x, n]['vor'] for n in namen]) / sgm([R[y, n]['T'] - R[y, n]['vor'] for n in namen])
    loo = {n0: v([n for n in namen if n != n0]) for n0 in namen}
    b = [v([namen[i] for i in rng.integers(0, 12, 12)]) for _ in range(5000)]
    beide = [n for n in namen if R[x, n]['ok'] and R[y, n]['ok']]
    print(f"\n{kurz(x)} / {kurz(y)}: {v(namen):.3f}; ohne Vorschlagszeit beider {ohne:.3f}; nur beide gelöst "
          f"({len(beide)}) {v(beide):.3f}")
    print("  Leave-one-out:", ", ".join(f"{n.split('_')[0]}_{n.split('_')[1]} {q:.3f}" for n, q in loo.items()))
    print(f"  Bootstrap 5/50/95 %: {np.percentile(b, [5, 50, 95]).round(3)}; P(≤ 0,75) {np.mean(np.array(b) <= 0.75):.2f}, "
          f"P(≤ 0,90) {np.mean(np.array(b) <= 0.90):.2f}, P(> 1) {np.mean(np.array(b) > 1):.2f}")
