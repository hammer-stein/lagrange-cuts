"""Netzverfahren 1–3: Training in torch (NETZ13_LUECKEN.md). Läuft in einer Umgebung mit torch, ohne Gurobi; Daten
und Ausgabe über npz im Laufordner (`netz13.py` ruft dieses Modul als Unterprozess auf). Die Netze rechnen genau wie
`netz13_np` (dort die Beschreibung); Namen der Gewichte = state_dict-Namen.

Training je Netz und Faltung f (Ziel u = slog(λ*·sk), MSE über die Anlagen):
1. Lernen auf 6 der 8 Lerninstanzen, Prüfen auf 2 (jede 4. in Namensfolge); Prüfmaß = Mittel der MSE je Instanz
   (je Instanz normiert, Lehre aus der entarteten Epochenwahl); höchstens 60 Epochen, Geduld 8; beste Epoche E*.
2. Neu lernen auf allen 8 Lerninstanzen mit E* Epochen (gleiche Saat). Dieses Modell wird gespeichert und sagt alle
   Zustände vorher (auf den 4 Testinstanzen der Faltung außerhalb der Stichprobe).
Adam (lr 1e-3, weight decay 1e-5), Breite 64, Saat 1000·f + 1.

Aufruf: python -m netz_sslp.netz13_torch <lauf> <netz> <falte> [--ohne-e3] [--threads 4]
  netz ∈ gnn, szen, szen0 (Kontrolle ohne Attention), unroll
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from netz_sslp.netz13_np import D, spalten

EPOCHEN, GEDULD, LR, WD = 60, 8, 1e-3, 1e-5
BATCH = {"gnn": 32, "szen": 6, "szen0": 6, "unroll": 128}      # szen: Gruppen je Batch


def _mlp2(i, o):
    return nn.Sequential(nn.Linear(i, D), nn.ReLU(), nn.Linear(D, o))


def _enc(i):
    return nn.Sequential(nn.Linear(i, D), nn.ReLU(), nn.Linear(D, D), nn.ReLU())


def _pool(h, fm):
    """Maskiertes Mittel und Maximum über die Anlagen (Achse −2), verbreitert. fm (…, M) float."""
    f = fm[..., None]
    mu = (h * f).sum(-2, keepdim=True) / f.sum(-2, keepdim=True).clamp(min=1.0)
    mx = h.masked_fill(f == 0, -1e9).max(-2, keepdim=True).values
    return mu.expand_as(h), mx.expand_as(h)


class GNN(nn.Module):
    def __init__(self, nf):
        super().__init__()
        self.enc, self.cin = _enc(nf), nn.Sequential(nn.Linear(3, D), nn.ReLU())
        self.gc, self.gf = nn.ModuleList(nn.Linear(2, D) for _ in range(2)), nn.ModuleList(nn.Linear(2, D) for _ in range(2))
        self.wf, self.wc = nn.ModuleList(nn.Linear(D, D) for _ in range(2)), nn.ModuleList(nn.Linear(D, D) for _ in range(2))
        self.uc, self.uf = nn.ModuleList(_mlp2(2 * D, D) for _ in range(2)), nn.ModuleList(_mlp2(4 * D, D) for _ in range(2))
        self.lnc, self.lnf = nn.ModuleList(nn.LayerNorm(D) for _ in range(2)), nn.ModuleList(nn.LayerNorm(D) for _ in range(2))
        self.out = _mlp2(D, 1)

    def forward(self, F, fm, E, C, cm):
        """F (B,M,f) normiert, fm (B,M), E (B,N,M,2), C (B,N,3), cm (B,N) Kunde vorhanden (Polster 0)."""
        h = self.enc(F)
        da = C[..., 0] * cm
        c = self.cin(C)
        for r in range(2):
            g = torch.sigmoid(self.gc[r](E))
            a = (g * (self.wf[r](h) * fm[..., None])[:, None]).sum(2) / fm.sum(1)[:, None, None]
            c = self.lnc[r](c + self.uc[r](torch.cat([c, a], -1)))
            g2 = torch.sigmoid(self.gf[r](E))
            wc = self.wc[r](c) * da[..., None]
            b = (g2 * wc[:, :, None]).sum(1) / da.sum(1).clamp(min=1.0)[:, None, None]
            mu, mx = _pool(h, fm)
            h = self.lnf[r](h + self.uf[r](torch.cat([h, b, mu, mx], -1)))
        return self.out(h)[..., 0]


class Szen(nn.Module):
    def __init__(self, nf, attention: bool):
        super().__init__()
        self.attention = attention
        self.enc, self.tin = _enc(nf), nn.Sequential(nn.Linear(2 * D, D), nn.ReLU())
        self.wq, self.wk, self.wv, self.wo = (nn.ModuleList(nn.Linear(D, D) for _ in range(2)) for _ in range(4))
        self.ln1, self.ln2 = nn.ModuleList(nn.LayerNorm(D) for _ in range(2)), nn.ModuleList(nn.LayerNorm(D) for _ in range(2))
        self.ff = nn.ModuleList(_mlp2(D, D) for _ in range(2))
        self.out = _mlp2(4 * D, 1)

    def forward(self, F, fm, sm):
        """F (G,S,M,f) normiert, fm (G,S,M), sm (G,S) Zustand vorhanden."""
        h = self.enc(F)
        mu, mx = _pool(h, fm)
        t = self.tin(torch.cat([mu[:, :, 0], mx[:, :, 0]], -1))
        for l in range(2):
            if self.attention:
                q, k, v = self.wq[l](t), self.wk[l](t), self.wv[l](t)
                a = (q @ k.transpose(1, 2)) / D ** 0.5
                a = a.masked_fill(sm[:, None, :] == 0, -1e9).softmax(-1)
                t = self.ln1[l](t + self.wo[l](a @ v))
            t = self.ln2[l](t + self.ff[l](t))
        return self.out(torch.cat([h, mu, mx, t[:, :, None].expand_as(h)], -1))[..., 0]


class Unroll(nn.Module):
    def __init__(self, nf):
        super().__init__()
        self.enc, self.blk, self.ln, self.out = _enc(nf + 4), _mlp2(3 * D, D), nn.LayerNorm(D), _mlp2(D, 1)

    def forward(self, X, fm):
        """X (B,M,f+4) = [F normiert, u₀ normiert, z, x̂ − z, h_rel] → Δ (B,M)."""
        h = self.enc(X)
        mu, mx = _pool(h, fm)
        h = self.ln(h + self.blk(torch.cat([h, mu, mx], -1)))
        return self.out(h)[..., 0]


# ---------------------------------------------------------------- Daten
class Daten:
    def __init__(self, lauf: Path, netz: str, falte: int, mit_e3: bool):
        Z = np.load(lauf / "daten.npz")
        self.netz = netz
        sp = spalten(mit_e3, Z["F"].shape[2])
        self.F, self.U, self.m = Z["F"][:, :, sp].astype(np.float32), Z["U"].astype(np.float32), Z["m"]
        self.inst, self.s, self.grp, self.x = Z["inst"], Z["s"], Z["grp"], Z["x"].astype(np.float32)
        self.E, self.C, self.n = Z["E"].astype(np.float32), Z["C"].astype(np.float32), Z["n_kunden"]
        self.namen, self.faltung = list(Z["namen"]), Z["faltung"]
        M = self.F.shape[1]
        self.fm = (np.arange(M)[None] < self.m[:, None]).astype(np.float32)
        if netz == "unroll":
            Uz = np.load(lauf / f"unroll_F{falte}.npz")
            self.u0, self.z, self.hrel = Uz["u0"].astype(np.float32), Uz["z"].astype(np.float32), Uz["hrel"].astype(np.float32)

    def normierung(self, zust: np.ndarray) -> dict:
        w = self.fm[zust].astype(bool)
        Fz = self.F[zust][w]
        uz = self.U[zust][w]
        return dict(norm_fm=Fz.mean(0), norm_fs=Fz.std(0) + 1e-6, norm_ym=np.float32(uz.mean()),
                    norm_ys=np.float32(uz.std() + 1e-6))

    def stapel(self, idx: np.ndarray, nm: dict):
        """Tensoren für die Zustände idx (bei szen: idx = Gruppen-Liste von Zustandsindizes)."""
        t = lambda a: torch.from_numpy(np.ascontiguousarray(a))
        Fn = lambda k: (self.F[k] - nm["norm_fm"]) / nm["norm_fs"] * self.fm[k][..., None]
        if self.netz in ("szen", "szen0"):
            G, S, M = len(idx), max(len(g) for g in idx), self.F.shape[1]
            F = np.zeros((G, S, M, self.F.shape[2]), np.float32)
            fm, sm = np.zeros((G, S, M), np.float32), np.zeros((G, S), np.float32)
            U = np.zeros((G, S, M), np.float32)
            for a, g in enumerate(idx):
                F[a, :len(g)], fm[a, :len(g)], sm[a, :len(g)], U[a, :len(g)] = Fn(g), self.fm[g], 1.0, self.U[g]
            return (t(F), t(fm), t(sm)), t(U), t(fm)
        k = np.asarray(idx)
        if self.netz == "gnn":
            ii = self.inst[k]
            N = self.E.shape[1]
            cm = (np.arange(N)[None] < self.n[ii][:, None]).astype(np.float32)
            C = self.C[ii, self.s[k]]
            return (t(Fn(k)), t(self.fm[k]), t(self.E[ii]), t(C), t(cm)), t(self.U[k]), t(self.fm[k])
        un = (self.u0[k] - nm["norm_ym"]) / nm["norm_ys"]
        X = np.concatenate([Fn(k), un[..., None], self.z[k][..., None], (self.x[k] - self.z[k])[..., None],
                            np.broadcast_to(self.hrel[k][:, None, None], k.shape + (self.F.shape[1], 1))], -1)
        return (t(X * self.fm[k][..., None]), t(self.fm[k])), t(self.U[k]), t(self.fm[k])


def _modell(netz: str, nf: int) -> nn.Module:
    return {"gnn": lambda: GNN(nf), "szen": lambda: Szen(nf, True), "szen0": lambda: Szen(nf, False),
            "unroll": lambda: Unroll(nf)}[netz]()


def _vorhersage(net, D_: Daten, nm: dict, einheiten, netz: str) -> torch.Tensor:
    ein, _, fm = D_.stapel(einheiten, nm)
    out = net(*ein)
    if netz == "unroll":
        k = np.asarray(einheiten)
        return torch.from_numpy(D_.u0[k]) + float(nm["norm_ys"]) * out, fm
    return float(nm["norm_ym"]) + float(nm["norm_ys"]) * out, fm


def einheiten(D_: Daten, zust: np.ndarray, netz: str) -> list:
    """Lerneinheiten: Zustände, bei szen die Gruppen (gleicher Aufruf) innerhalb der Zustandsmenge."""
    if netz not in ("szen", "szen0"):
        return list(zust)
    g = D_.grp[zust]
    return [zust[g == v] for v in np.unique(g)]


def _pruefmass(net, D_, nm, zust, netz) -> float:
    """Mittel über die Instanzen der mittleren quadratischen Abweichung je Anlage (slog)."""
    se, n = {}, {}
    with torch.no_grad():
        E = einheiten(D_, zust, netz)
        for a in range(0, len(E), 64):
            teil = E[a:a + 64]
            p, fm = _vorhersage(net, D_, nm, teil, netz)
            k = np.concatenate(teil) if netz in ("szen", "szen0") else np.asarray(teil)
            if netz in ("szen", "szen0"):
                p, fm = p[fm.sum(-1) > 0], fm[fm.sum(-1) > 0]
            d = (((p - torch.from_numpy(D_.U[k])) ** 2) * fm).sum(-1).numpy()
            for i, v, mm in zip(D_.inst[k], d, fm.sum(-1).numpy()):
                se[i], n[i] = se.get(i, 0.0) + v, n.get(i, 0.0) + mm
    return float(np.mean([se[i] / n[i] for i in se]))


def _lernen(D_, netz, nf, nm, lern, pruef, epochen, saat):
    torch.manual_seed(saat)
    rng = np.random.default_rng(saat)
    net = _modell(netz, nf)
    opt = torch.optim.Adam(net.parameters(), lr=LR, weight_decay=WD)
    E = einheiten(D_, lern, netz)
    bester, beste_ep, zustand, geduld, verlauf = np.inf, 0, None, 0, []
    for ep in range(epochen):
        net.train()
        perm = rng.permutation(len(E))
        for a in range(0, len(E), BATCH[netz]):
            teil = [E[j] for j in perm[a:a + BATCH[netz]]]
            p, fm = _vorhersage(net, D_, nm, teil, netz)
            k = np.concatenate(teil) if netz in ("szen", "szen0") else np.asarray(teil)
            if netz in ("szen", "szen0"):
                p, fm = p[fm.sum(-1) > 0], fm[fm.sum(-1) > 0]
            loss = (((p - torch.from_numpy(D_.U[k])) ** 2) * fm).sum() / fm.sum()
            opt.zero_grad()
            loss.backward()
            opt.step()
        if pruef is None:
            continue
        net.eval()
        e = _pruefmass(net, D_, nm, pruef, netz)
        verlauf.append(e)
        if e < bester - 1e-5:
            bester, beste_ep, zustand, geduld = e, ep + 1, {k: v.clone() for k, v in net.state_dict().items()}, 0
        else:
            geduld += 1
            if geduld >= GEDULD:
                break
    if pruef is not None:
        net.load_state_dict(zustand)
    net.eval()
    return net, beste_ep, verlauf


def trainieren(lauf: Path, netz: str, falte: int, mit_e3: bool, threads: int) -> None:
    torch.set_num_threads(threads)
    t0 = time.time()
    D_ = Daten(lauf, netz, falte, mit_e3)
    nf = D_.F.shape[2]
    lern_inst = sorted(i for i, f in enumerate(D_.faltung) if f != falte)
    pruef_inst = [i for k, i in enumerate(sorted(lern_inst, key=lambda i: D_.namen[i])) if k % 4 == 0]
    alle = np.arange(len(D_.U))
    lern8 = alle[np.isin(D_.inst, lern_inst)]
    lern6, pruef2 = lern8[~np.isin(D_.inst[lern8], pruef_inst)], lern8[np.isin(D_.inst[lern8], pruef_inst)]
    saat = 1000 * falte + 1 if falte >= 0 else 9001
    endung = f"_F{falte}" if falte >= 0 else "_alle"   # falte < 0: Endmodell auf allen 12 Instanzen (Prüfung 3 von 12)
    nm6 = D_.normierung(lern6)
    _, e_stern, verlauf = _lernen(D_, netz, nf, nm6, lern6, pruef2, EPOCHEN, saat)
    nm = D_.normierung(lern8)
    net, _, _ = _lernen(D_, netz, nf, nm, lern8, None, max(e_stern, 1), saat)
    kenn = f"{netz}{'' if mit_e3 else '_ohne_e3'}"
    aus = lauf / "modelle"
    aus.mkdir(exist_ok=True)
    W = {k: v.detach().numpy().astype(np.float64) for k, v in net.state_dict().items()}
    W.update({k: np.asarray(v, np.float64) for k, v in nm.items()})
    W["meta_spalten"] = spalten(mit_e3, 31)
    W["meta_umax"] = np.float64(np.max(np.abs(D_.U[lern8]) * D_.fm[lern8]))
    np.savez(aus / f"{kenn}{endung}.npz", **W)
    P = np.zeros_like(D_.U)
    with torch.no_grad():
        E = einheiten(D_, alle, netz)
        for a in range(0, len(E), 64):
            teil = E[a:a + 64]
            p, fm = _vorhersage(net, D_, nm, teil, netz)
            if netz in ("szen", "szen0"):
                for g, pg in zip(teil, p.numpy()):
                    P[g] = pg[:len(g)]
            else:
                P[np.asarray(teil)] = p.numpy()
    (lauf / "vorhersagen").mkdir(exist_ok=True)
    np.savez(lauf / "vorhersagen" / f"{kenn}{endung}.npz", P=P)
    info = dict(netz=netz, falte=falte, mit_e3=mit_e3, epochen=e_stern, pruef_verlauf=verlauf,
                lern=[D_.namen[i] for i in lern_inst], pruef=[D_.namen[i] for i in pruef_inst],
                parameter=int(sum(p.numel() for p in net.parameters())), sekunden=round(time.time() - t0, 1))
    (aus / f"{kenn}{endung}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"{kenn}{endung}: {e_stern} Epochen, Prüfmaß {min(verlauf):.4f}, {info['parameter']} Parameter, "
          f"{info['sekunden']:.0f} s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lauf", type=Path)
    ap.add_argument("netz", choices=["gnn", "szen", "szen0", "unroll"])
    ap.add_argument("falte", type=int)
    ap.add_argument("--ohne-e3", action="store_true")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--epochen", type=int, default=None, help="nur Rauchtest: höchstens so viele Epochen")
    a = ap.parse_args()
    global EPOCHEN
    if a.epochen:
        EPOCHEN = a.epochen
    trainieren(a.lauf.resolve(), a.netz, a.falte, not a.ohne_e3, a.threads)


if __name__ == "__main__":
    main()
