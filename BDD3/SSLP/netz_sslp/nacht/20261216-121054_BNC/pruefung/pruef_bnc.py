import json, sys
from pathlib import Path
import numpy as np

SSLP = Path(r"C:\Users\ufvsr\Documents\lagrange-cuts\BDD3\SSLP")
sys.path.insert(0, str(SSLP))
from netz_sslp import hoehe as H
from netz_sslp import nacht_t as NT

B = SSLP / "netz_sslp/nacht/20261216-121054_BNC"
T = SSLP / "netz_sslp/nacht/20261216-005905_T"
d = NT._daten(B)
N = len(d["inst"])
q1 = dict(np.load(B / "q1.npz"))
pb = dict(np.load(B / "punkte_bnc.npz"))
pk = dict(np.load(B / "punkte.npz"))
print("Zustände", N, "| Q0 endlich", np.isfinite(q1["Q0"]).mean().round(3))
Q, Tb, V = pb["Q"], pb["T"], pb["V"]
arten = [str(a) for a in pb["arten"]]
for c, a in enumerate(arten[:1] + arten[1:2] + arten[6:7]):
    cc = arten.index(a)
    print(f"  {a}: Q nan {np.isnan(Q[:, cc]).mean():.3f}, Nenner<=Grenze {((~V[:, cc]) & np.isfinite(Q[:, cc])).mean():.3f}")

# 1) R gleich Anker? (ganzzahliger Anker -> Duplikat)
x_int = np.array([np.all(np.abs(pk["P"][k, 0] - np.rint(pk["P"][k, 0])) < 1e-9) for k in range(N)])
print("Anker ganzzahlig:", x_int.mean().round(3))

# 2) Q0 aus Q1 gegen vorhandene exakte Cache-Zeilen des T-Laufs (gleiches (s, ȳ))
abw, n = [], 0
namen = [str(x) for x in d["namen"]]
import numpy as _np
for ii, nm in enumerate(namen):
    c = dict(np.load(T / "cache" / f"{nm}.npz"))
    tab = {}
    for s, z, q in zip(c["s"], c["z"], c["q"]):
        tab[(int(s), z.tobytes())] = q
    b = H.zustaende(nm)
    bs, bx = np.asarray(b["s"]), np.asarray(b["x"], float)
    ks = np.flatnonzero((d["inst"] == ii) & np.isfinite(q1["Q0"]))
    print(nm, len(ks), flush=True)
    for k in ks:
        i = int(d["idx"][k]); m = int(d["m"][k]); s = int(bs[i])
        y = np.rint(bx[i][:m]).astype(np.int8)
        q = tab.get((s, y.tobytes()))
        if q is not None:
            n += 1
            abw.append((q - q1["Q0"][k]) / max(1.0, abs(q1["Q0"][k])))
abw = np.array(abw)
print(f"Q0 gegen Cache: {n} Treffer, rel. Abw. max {np.abs(abw).max() if n else float('nan'):.2e}, "
      f"Cache < Q0 (>1e-6): {(abw < -1e-6).sum()}, Cache > Q0: {(abw > 1e-6).sum()}")

# 3) Bewertung: Klemme -3 und soft-min je Arm
with np.load(B / "bewertung/exakt_bnc.npz") as z:
    e = {k: z[k] for k in z.files}
arme = [str(a) for a in e["arme"]]
R = np.clip(H.relativ(e["H"], e["D"][:, None, :], e["V"][:, None, :]), -3, 1)
sp = e["runde"] >= 4
fa = d["faltung"][e["inst"]]
print("\nAnteil Zustände (spät) mit Minimum an der Klemme −3: Kern (3) / alle 14")
for j, a in enumerate(arme):
    mk = np.nanmin(R[sp, j, :3], 1) <= -2.999
    ma = np.nanmin(R[sp, j, :], 1) <= -2.999
    print(f"  {a:14s} {mk.mean():.3f} / {ma.mean():.3f}")
print("\nJe Faltung (spät): softmin Kern τ0.05 | softmin alle τ0.05 | h Anker  — U-B gegen U-B+RKM")
iu, ir = arme.index("U-B"), arme.index("U-B+RKM")
for f in (0, 1, 2):
    m = sp & (fa == f)
    w = lambda j, sl: np.nanmean(H.softmin(R[m, j, sl], 0.05))
    print(f"  F{f} n={m.sum()}: Kern {w(iu, slice(0,3)):.3f} / {w(ir, slice(0,3)):.3f} | alle "
          f"{w(iu, slice(None)):.3f} / {w(ir, slice(None)):.3f} | Anker {np.nanmean(R[m, iu, 0]):.3f} / {np.nanmean(R[m, ir, 0]):.3f}")
# 4) Zustand für Zustand: wo verliert RKM am Anker?
dA = R[sp, ir, 0] - R[sp, iu, 0]
print(f"\nAnker spät RKM − U-B: Median {np.nanmedian(dA):.3f}, Anteil besser {(dA > 0.01).mean():.2f}, schlechter {(dA < -0.01).mean():.2f}")
# Ausgabenorm der Vorhersagen
for z in ("U-B05_szen_F0", "U-B05+RKM_szen_F0", "U-B20_szen_F1", "U-B20+RKM_szen_F1"):
    v = np.load(B / f"bewertung/vorhersage_{z}.npz")
    u = v["u"]
    print(f"  |u| {z:20s} Median {np.median(np.abs(u)):.2f}, Anteil an Kappe {(np.abs(u) >= np.abs(u).max() - 1e-6).mean():.3f}, max {np.abs(u).max():.2f}")

