"""Block Q2 (`nacht_q.py`): Q̂_i(s, y) je Instanz i, torch-Teil.

Modell: MLP (y, one-hot s) → 128 → 128 → 1, Ziel log(Q − min_s + 1) je Szenario standardisiert (der Cache enthält
Lösungen mit sehr großen Strafkosten, bis 10⁵).
Daten (Plan: Masterpunkte, gekippte Punkte): alle Paare (s, z, Q) aus `<T>/cache/<instanz>.npz` (Bahn und Nachschärfung
aus T) und die exakten Paare aus Q1 (gerundeter Anker und seine m Kippungen) von 80 % der Zustände; die übrigen 20 %
nur zur Fehlermessung. 10 % der Paare zurückgehalten für das Abbruchkriterium (Geduld 5, höchstens 60 Epochen).

Ausgabe `<T>/qhat.npz` je Zustand (Index wie daten.npz):
- Qd: Q̂_s(ŷ) am (fraktionalen) Anker;
- Dd: Δ̂_j = Q̂_s(ŷ mit y_j auf die andere Seite gesetzt: 1 wenn ŷ_j < 0,5, sonst 0) − Q̂_s(ŷ);
- Gd: ∇_y Q̂_s(ŷ) (Autograd, in Zielfunktionseinheiten).
Dazu `<T>/qhat_fehler.json`: Fehler auf den zurückgehaltenen exakten Paaren aus Q1 (Q_s(ȳ) und Δ_j am gerundeten Anker).

Aufruf: python -m netz_sslp.nacht_q_torch <T-lauf> [--threads 8]
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
from torch import nn


def _netz(m: int, S: int) -> nn.Module:
    return nn.Sequential(nn.Linear(m + S, 128), nn.ReLU(), nn.Linear(128, 128), nn.ReLU(), nn.Linear(128, 1))


def instanz(lauf: Path, name: str, ii: int, Z: dict, q1: dict | None, saat: int = 0) -> dict:
    torch.manual_seed(saat + ii)
    rng = np.random.default_rng(saat + ii)
    c = np.load(lauf / "cache" / f"{name}.npz")
    k_i = np.flatnonzero(Z["inst"] == ii)
    m = int(Z["m"][k_i[0]])
    s_c, z_c, q_c = c["s"].astype(int), c["z"][:, :m].astype(np.float32), c["q"].astype(np.float32)
    # exakte Paare aus Q1 (gerundeter Anker und seine m Kippungen); 20 % der Zustände nur zur Fehlermessung
    test_k = np.zeros(0, int)
    if q1 is not None:
        kq = q1["k"][(Z["inst"][q1["k"]] == ii) & np.isfinite(q1["Q0"][q1["k"]])]
        test_k = kq[rng.random(len(kq)) < 0.2]
        for kk in np.setdiff1d(kq, test_k):
            y0 = np.rint(Z["x"][kk, :m]).astype(np.float32)
            Y = np.repeat(y0[None], m + 1, 0)
            Y[np.arange(1, m + 1), np.arange(m)] = 1 - Y[np.arange(1, m + 1), np.arange(m)]
            qq = np.r_[q1["Q0"][kk], q1["Q0"][kk] + q1["D"][kk, :m]].astype(np.float32)
            s_c, z_c, q_c = np.r_[s_c, np.full(m + 1, Z["s"][kk])], np.r_[z_c, Y], np.r_[q_c, qq]
    S = int(max(s_c.max(), Z["s"][k_i].max())) + 1
    # Ziel log(Q − min_s + 1) je Szenario standardisiert (der Cache enthält Lösungen mit sehr großen Strafkosten)
    qmin = np.array([q_c[s_c == s].min() - 1.0 if (s_c == s).any() else 0.0 for s in range(S)], np.float32)
    lq = np.log1p(q_c - qmin[s_c])
    mu = np.array([lq[s_c == s].mean() if (s_c == s).any() else 0.0 for s in range(S)], np.float32)
    sd = np.array([lq[s_c == s].std() + 1e-6 if (s_c == s).any() else 1.0 for s in range(S)], np.float32)
    lmax = float(lq.max()) + 1.0
    X = np.concatenate([z_c, np.eye(S, dtype=np.float32)[s_c]], 1)
    y = (lq - mu[s_c]) / sd[s_c]
    perm = rng.permutation(len(y))
    nv = max(1, len(y) // 10)
    va, tr = perm[:nv], perm[nv:]
    Xt, yt = torch.from_numpy(X), torch.from_numpy(y)
    net = _netz(m, S)
    opt = torch.optim.Adam(net.parameters(), lr=1e-3, weight_decay=1e-6)
    best, best_sd, geduld = np.inf, None, 0
    for ep in range(60):
        net.train()
        p = rng.permutation(tr)
        for a in range(0, len(p), 512):
            b = p[a:a + 512]
            opt.zero_grad()
            ((net(Xt[b])[:, 0] - yt[b]) ** 2).mean().backward()
            opt.step()
        net.eval()
        with torch.no_grad():
            v = float(((net(Xt[va])[:, 0] - yt[va]) ** 2).mean())
        if v < best - 1e-6:
            best, best_sd, geduld = v, {k: t.clone() for k, t in net.state_dict().items()}, 0
        else:
            geduld += 1
            if geduld >= 5:
                break
    net.load_state_dict(best_sd)
    net.eval()
    mu_t, sd_t, qmin_t = torch.from_numpy(mu), torch.from_numpy(sd), torch.from_numpy(qmin)

    def qhat(Y: np.ndarray, s: np.ndarray, grad: bool = False):
        Yt = torch.from_numpy(Y.astype(np.float32)).requires_grad_(grad)
        inp = torch.cat([Yt, torch.from_numpy(np.eye(S, dtype=np.float32)[s])], 1)
        out = torch.expm1((net(inp)[:, 0] * sd_t[s] + mu_t[s]).clamp(max=lmax)) + qmin_t[s]
        if not grad:
            return out.detach().numpy(), None
        g, = torch.autograd.grad(out.sum(), Yt)
        return out.detach().numpy(), g.numpy()

    ys, ss = Z["x"][k_i, :m].astype(np.float32), Z["s"][k_i].astype(int)
    Qd, Gd = qhat(ys, ss, True)
    Dd = np.zeros((len(k_i), m), np.float32)
    with torch.no_grad():
        for j in range(m):
            y2 = ys.copy()
            y2[:, j] = (ys[:, j] < 0.5).astype(np.float32)
            Dd[:, j] = qhat(y2, ss)[0] - Qd
    aus = dict(k=k_i, Qd=Qd, Dd=Dd, Gd=Gd, m=m, val_mse=best, n_paare=len(y))
    if len(test_k):                                      # Fehler auf zurückgehaltenen exakten Paaren
        kq = test_k
        yb = np.rint(Z["x"][kq, :m]).astype(np.float32)
        sq = Z["s"][kq].astype(int)
        with torch.no_grad():
            q0 = qhat(yb, sq)[0]
            Dq = np.zeros((len(kq), m), np.float32)
            for j in range(m):
                y2 = yb.copy()
                y2[:, j] = 1 - y2[:, j]
                Dq[:, j] = qhat(y2, sq)[0] - q0
        aus["fehler"] = dict(q_hat=q0, q=q1["Q0"][kq], d_hat=Dq.ravel(), d=q1["D"][kq, :m].ravel())
    return aus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lauf", type=Path)
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()
    lauf = a.lauf.resolve()
    torch.set_num_threads(1)
    daten = Path(json.loads((lauf / "meta.json").read_text(encoding="utf-8"))["daten"])
    with np.load(daten / "daten.npz") as z:
        Z = {k: z[k] for k in ("inst", "x", "s", "m", "namen", "U")}
    q1 = dict(np.load(lauf / "q1.npz")) if (lauf / "q1.npz").exists() else None
    namen = [str(n) for n in Z["namen"]]
    N, M = Z["U"].shape
    Qd, Dd, Gd = np.full(N, np.nan), np.zeros((N, M)), np.zeros((N, M))
    fe = dict(q_hat=[], q=[], d_hat=[], d=[])
    with ThreadPoolExecutor(a.threads) as ex:
        res = list(ex.map(lambda t: instanz(lauf, t[1], t[0], Z, q1), enumerate(namen)))
    info = {}
    for n, r in zip(namen, res):
        k, m = r["k"], r["m"]
        Qd[k], Dd[k, :m], Gd[k, :m] = r["Qd"], r["Dd"], r["Gd"]
        info[n] = dict(val_mse=r["val_mse"], paare=r["n_paare"])
        if "fehler" in r:
            for key in fe:
                fe[key].append(np.asarray(r["fehler"][key], float))
    np.savez(lauf / "qhat.npz", Qd=Qd, Dd=Dd, Gd=Gd)
    if fe["q"]:
        qh, q = np.concatenate(fe["q_hat"]), np.concatenate(fe["q"])
        dh, d = np.concatenate(fe["d_hat"]), np.concatenate(fe["d"])
        ok = np.isfinite(d)
        f = dict(q_rel=float(np.mean(np.abs(qh - q) / np.maximum(np.abs(q), 1.0))), q_korr=float(np.corrcoef(qh, q)[0, 1]),
                 d_korr=float(np.corrcoef(dh[ok], d[ok])[0, 1]), d_vorzeichen=float(np.mean(np.sign(dh[ok]) == np.sign(d[ok]))),
                 d_rel_streu=float(np.sqrt(np.mean((dh[ok] - d[ok]) ** 2)) / (np.std(d[ok]) + 1e-9)), instanzen=info)
        (lauf / "qhat_fehler.json").write_text(json.dumps(f, indent=1), encoding="utf-8")
        print(f"Q̂: Q rel. Fehler {f['q_rel']:.3%}, Δ Korrelation {f['d_korr']:.3f}", flush=True)
    else:
        (lauf / "qhat_fehler.json").write_text(json.dumps(dict(instanzen=info), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
