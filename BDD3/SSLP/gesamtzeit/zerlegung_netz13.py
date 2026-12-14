"""Zerlegung des Freigabelaufs Netzverfahren 1–3 (beschreibend, 14.12.2026): Wirtszeit in Vorschlag, MILPs und Rest,
B&C, Gegenrechnung ohne Vorschlagszeit, Leave-one-out und Bootstrap des SGM-Verhältnisses. Aufruf aus BDD3/SSLP:
.venv-g10/bin/python gesamtzeit/zerlegung_netz13.py"""
import json, sys, numpy as np
from pathlib import Path
sys.path.insert(0, ".")
from gesamtzeit.lauf import laden_lauf, gesamtzeit
L = Path("gesamtzeit/laeufe/20261213-184607_freigabe_netz13")
d, meta = laden_lauf(L)
arme, namen = meta["arme"], meta["instanzen"]
kappe = meta["zeitlimit"] + meta["bnc_limit"]
def zer(a, n, g=0.5):
    st = next(s for s in d[a, n]["staende"] if g in s["ziele"])
    V = [json.loads(z) for z in open(L / a / n / "verlauf.jsonl", encoding="utf-8")]
    v = next((r for r in V if r["runde"] >= st["i"]), V[-1])
    v0 = max((r for r in V if r["zeit"] <= st["zeit"] + 1e-6), key=lambda r: r["zeit"])
    return dict(T=gesamtzeit(d[a, n], g, kappe)[0], wirt=st["zeit"], bnc=st.get("zeit_bnc"), runden=st["i"], phase=st["phase"],
                vor=v0.get("vorschlag", 0.0), unter=v0["unter"], basis=v0.get("basis_mip", 0.0), nsep=v0["n_sep"], nor=v0["n_orakel"],
                ncuts=st["n"])
R = {(a, n): zer(a, n) for a in arme for n in namen}
kurz = {a: a.replace("reih_zent_b0.05_", "") for a in arme}
print("Median je Arm (KP 0,5 %):")
for a in arme:
    f = lambda k: np.median([R[a, n][k] for n in namen])
    print(f"{kurz[a]:12s} T {f('T'):6.0f} wirt {f('wirt'):5.0f} vorschl {f('vor'):5.1f} unter {f('unter'):5.0f} basis {f('basis'):4.0f} rest {np.median([R[a,n]['wirt']-R[a,n]['vor']-R[a,n]['unter']-R[a,n]['basis'] for n in namen]):5.0f} bnc {f('bnc'):5.0f} phase {f('phase'):3.0f} runden {f('runden'):4.0f} MILPs {f('nsep'):5.0f} cuts {f('ncuts'):5.0f} ms/MILP {1000*np.median([R[a,n]['unter']/max(R[a,n]['nsep'],1) for n in namen]):5.0f}")
sgm = lambda x: float(np.exp(np.mean(np.log(np.asarray(x) + 10))) - 10)
k, s, gn = "reih_zent_b0.05_ridge_k37", "reih_zent_b0.05_netz_szen", "reih_zent_b0.05_netz_gnn"
print("\nje Instanz szen / K37:  T, wirt, wirt ohne Vorschlag, bnc, Phasen, MILPs")
for n in namen:
    a, b = R[s, n], R[k, n]
    print(f"{n:18s} T {a['T']/b['T']:.2f} wirt {a['wirt']/b['wirt']:.2f} netto {(a['wirt']-a['vor'])/(b['wirt']-b['vor']):.2f} bnc {a['bnc']:6.0f}/{b['bnc']:6.0f} ph {a['phase']}/{b['phase']} MILPs {a['nsep']}/{b['nsep']}")
# Kontrafaktisch: K37 ohne Vorschlagszeit
for x in (k, gn):
    t_ohne = [R[x, n]["T"] - R[x, n]["vor"] for n in namen]
    print(f"\nSGM {kurz[x]} ohne Vorschlagszeit: {sgm(t_ohne):.0f} (mit {sgm([R[x,n]['T'] for n in namen]):.0f}); szen {sgm([R[s,n]['T'] for n in namen]):.0f}; szen/{kurz[x]}-ohne {sgm([R[s,n]['T'] for n in namen])/sgm(t_ohne):.3f}, schneller {sum(R[s,n]['T']<t for n,t in zip(namen,t_ohne))}/12")
print("\nSGM nur Wirt bis Stand:", {kurz[a]: round(sgm([R[a,n]['wirt'] for n in namen])) for a in arme})
print("SGM nur B&C:", {kurz[a]: round(sgm([R[a,n]['bnc'] for n in namen])) for a in arme})
print("\nLeave-one-out SGM szen/K37:")
for n0 in namen:
    rest = [n for n in namen if n != n0]
    print(n0, round(sgm([R[s,n]['T'] for n in rest]) / sgm([R[k,n]['T'] for n in rest]), 3), sum(R[s,n]['T'] < R[k,n]['T'] for n in rest))
rest = [n for n in namen if n not in ("gen103_20_100_50", "gen105_30_70_50")]
print("ohne gen103, gen105:", round(sgm([R[s,n]['T'] for n in rest]) / sgm([R[k,n]['T'] for n in rest]), 3))
rng = np.random.default_rng(0); r = []
for _ in range(5000):
    idx = rng.integers(0, 12, 12); ns = [namen[i] for i in idx]
    r.append(sgm([R[s,n]['T'] for n in ns]) / sgm([R[k,n]['T'] for n in ns]))
print("Bootstrap 90 %:", np.percentile(r, [5, 50, 95]).round(3), "P(>0,90)", np.mean(np.array(r) > 0.9).round(2))
print("B&C-Anteil an T (Median):", {kurz[a]: round(float(np.median([R[a,n]['bnc']/R[a,n]['T'] for n in namen])),2) for a in arme})
