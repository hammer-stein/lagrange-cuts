"""Nachtlauf Block T (15.12.2026, `netz_sslp/NACHTLAUF_PLAN.md`): Training von Netz 2 (oder GNN) auf die Cuthöhe
statt auf das Label λ*. Läuft in der torch-Umgebung ohne Gurobi; die exakten MILPs rechnet der Treiber
`netz_sslp/nacht_t.py` zwischen den Runden (Nachschärfen des Caches).

**Ersatzmodell:** L_s(λ) ≈ min über den Cache der bekannten (z, Q_s(z)) von Szenario s von Q_s(z) − λᵀz. Das ist eine
obere Schranke von L_s (wenige z), also überschätzt es die Höhe. Gegenmittel: (1) relative Höhe bei 1 gekappt (mehr
ist unmöglich), (2) u auf ±u_max geklemmt wie online, (3) Nachschärfen: Der Treiber rechnet je Runde das exakte MILP
an den Vorschlägen einer Teilmenge und legt die Lösungen in den Cache; Lücken des Caches werden so geschlossen.

**Ziele** (concept.md §2), relative Höhe h̃_q = h(λ, q) / Nenner_q (`hoehe.py`), auf [−3, 1] geklemmt:
- A: h̃ am Anker;
- B: soft-min_τ über die gültigen Punkte Anker, y*, ŷ_next;
- C: B + κ · w · h̃(y_neu) mit dem Masterpunkt y_neu nach Einfügen des Cuts und w = μ / p_s (Dual des Cuts; Hüllensatz:
  der Gradient des Mastergewinns ist der Höhengradient an y_neu, gewichtet mit μ). y_neu und w stammen aus der letzten
  exakten Bewertung des Zustands (Treiber), sonst entfällt der Term.
Zustandsgewicht ω = Nenner am Anker / Median der Instanz, auf [0,2; 5] geklemmt (Zustände mit mehr möglichem Gewinn
zählen mehr); Zustände ohne gültigen Anker zählen nicht.

**Ebenen:** SU = Start aus dem überwachten Netz 2 (`szen_ohne_e3_F<f>.npz`), U = Zufallsstart ohne Label (Ausgabe-
skalierung 0/1 statt Labelstatistik, Merkmalsnormierung aus den Lernzuständen). u-Kappe in Training und online gleich:
min(8, u_max des überwachten Modells der Faltung).

Aufruf: python -m netz_sslp.hoehe_torch <lauf> <zelle> <falte> --runde r [--epochen E] [--netz szen|gnn] [--threads 3]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import os
import numpy as np
import torch

from netz_sslp.netz13_np import spalten
from netz_sslp.netz13_torch import BATCH, Daten, _modell, _vorhersage, einheiten

LR = {"SU": 3e-4, "U": 1e-3, "SPU": 3e-4}
WD = 1e-5
KLEMME = (-3.0, 1.0)
U_MAX = 8.0


ZELLE = re.compile(r"^(SU|U|SPU)-([ABC])(\d\d)?([hm]*)(?:\+([RKM]+)(p?))?$")
KAPPA_P = 1.0          # Gewicht des Positivteils (Zusatz „p“, `PLAN_BNC_POSITIV.md`), fest
# Nachtlauf 2 (`PLAN_NACHT2.md`): Faltung −1 = Durchgang 1 (Lernen auf 8, Prüfen auf PRUEF4, je Größe eine Instanz),
# Faltung −2 = Durchgang 2 (Lernen auf allen 12; Prüfziel auf PRUEF4 nur mitgeschrieben, in der Stichprobe).
PRUEF4 = ("gen101", "gen105", "gen109", "gen110")


def zelle_teile(zelle: str, tau: float = 0.1, kappa: float = 0.5) -> dict:
    """Zellname <Ebene>-<Ziel><Parameter><Zusätze>, z. B. SU-B05, U-C10, SU-B20h, SPU-B05m.
    Ebene: SU (Start Netz 2 überwacht), U (ohne Label), SPU (Start Netz 2 auf entrauschtem Label S′).
    Parameter: bei B τ = Zahl/100 (05 → 0,05), bei C κ = Zahl/10 (03 → 0,3); ohne Zahl die Vorgaben.
    Zusätze: h = Verlaufseingaben (Typ 4a, Daten `daten_h`), m = T3 (Nachschärfen aller Zustände je Epoche, Treiber).
    Punkte (Paket BNC, `PLAN_BNC_PUNKTE.md`): „+“ und Buchstaben aus R, K, M, z. B. U-B05+RKM: zusätzliche B&C-Punkte
    aus `punkte_bnc.npz` im soft-min (R gerundeter Anker, K Kippungen, M Pool-Lösungen des Master-MIPs). Mit „p“ dahinter
    (z. B. U-B05+RKMp) nicht im soft-min, sondern als Positivteil: Ziel = soft-min über den Kern + KAPPA_P · Mittel über
    die gültigen Zusatzpunkte von min(max(h̃, 0), 1) (`PLAN_BNC_POSITIV.md`)."""
    g = ZELLE.match(zelle)
    if not g:
        raise ValueError(f"Zellname {zelle}")
    ebene, art, zahl, zus, pkt, pos = g.groups()
    if zahl and art == "B":
        tau = int(zahl) / 100
    if zahl and art == "C":
        kappa = int(zahl) / 10
    return dict(ebene=ebene, art=art, tau=tau, kappa=kappa, h="h" in zus, m="m" in zus, punkte=pkt or "",
                positiv=bool(pos))


def daten_ordner(lauf: Path, zelle: str) -> Path:
    if zelle_teile(zelle)["h"]:
        return lauf / "daten_h"
    return Path(json.loads((lauf / "meta.json").read_text(encoding="utf-8"))["daten"])


class Hoehe:
    """Punkte, Nenner, Gewichte und Cache als Tensoren. `punkte` (Buchstaben aus R, K, M): B&C-Punkte aus
    `punkte_bnc.npz` hinter den 3 Kernpunkten (Spalte 0 bleibt der Anker)."""

    def __init__(self, lauf: Path, D_: Daten, gkenn: str | None = None, punkte: str = "", positiv: bool = False):
        pk = np.load(lauf / "punkte.npz")
        P, Tp, Dn, V = pk["P"].astype(np.float32), pk["T"].astype(np.float32), pk["D"].astype(np.float32), pk["V"]
        if punkte:
            pb = np.load(lauf / "punkte_bnc.npz")
            sp = [c for c, a in enumerate(pb["arten"]) if str(a)[0] in punkte]
            Pb = np.zeros((len(P), len(sp), P.shape[2]), np.float32)
            Pb[:, :, :pb["P"].shape[2]] = pb["P"][:, sp]
            P, Tp = np.concatenate([P, Pb], 1), np.concatenate([Tp, pb["T"][:, sp].astype(np.float32)], 1)
            Dn = np.concatenate([Dn, (pb["Q"][:, sp] - pb["T"][:, sp]).astype(np.float32)], 1)
            V = np.concatenate([V, pb["V"][:, sp]], 1)
        self.positiv = positiv and bool(punkte)                          # Zusatzpunkte als Positivteil
        self.P = torch.from_numpy(P)                                     # (N, 3 [+ Zusatzpunkte], M)
        self.T = torch.from_numpy(Tp)
        V = V.astype(bool) & np.isfinite(Dn)
        self.V = torch.from_numpy(V)
        self.Dn = torch.from_numpy(np.where(V, Dn, 1.0).astype(np.float32))
        w = np.zeros(len(Dn), np.float32)
        for ii in np.unique(D_.inst):
            k = np.flatnonzero((D_.inst == ii) & V[:, 0])
            if len(k):
                w[k] = np.clip(Dn[k, 0] / np.median(Dn[k, 0]), 0.2, 5.0)
        self.w = torch.from_numpy(w)
        self.sk = torch.from_numpy(np.load(lauf / "sk.npy").astype(np.float32))
        self.schluessel = [(int(i), int(s)) for i, s in zip(D_.inst, D_.s)]
        M = D_.F.shape[1]
        self.cache = {}
        for ii, name in enumerate(D_.namen):
            c = np.load(lauf / "cache" / f"{name}.npz")
            for s in np.unique(c["s"]):
                k = c["s"] == s
                Z = np.zeros((k.sum(), M), np.float32)
                Z[:, :c["z"].shape[1]] = c["z"][k]
                self.cache[(ii, int(s))] = (torch.from_numpy(Z), torch.from_numpy(c["q"][k].astype(np.float32)))
        self.umax = U_MAX
        self.yneu = None
        g = lauf / "gpunkte" / f"{gkenn}.npz"
        if gkenn and g.exists():
            gp = np.load(g)
            self.yneu = torch.from_numpy(gp["y"].astype(np.float32))
            self.thneu = torch.from_numpy(gp["theta"].astype(np.float32))
            self.wneu = torch.from_numpy(gp["w"].astype(np.float32))          # 0 = kein Punkt

    def ersatz_L(self, lam: torch.Tensor, k: np.ndarray) -> torch.Tensor:
        """L_s(λ) ≈ min_r q_r − λᵀz_r je Zustand (Cache seines Szenarios)."""
        teile = [self.cache[self.schluessel[j]] for j in k]
        K = max(len(q) for _, q in teile)
        Z = torch.zeros(len(k), K, lam.shape[1])
        Q = torch.full((len(k), K), float("inf"))
        for a, (z, q) in enumerate(teile):
            Z[a, :len(q)], Q[a, :len(q)] = z, q
        return (Q - torch.einsum("bm,bkm->bk", lam, Z)).min(1).values

    def ziel(self, u: torch.Tensor, k: np.ndarray, art: str, tau: float, kappa: float) -> tuple[torch.Tensor, torch.Tensor]:
        """Mittel des Ziels (größer = besser) über die Zustände k, gewichtet; dazu das Gewicht."""
        u = u.clamp(-self.umax, self.umax)
        lam = torch.sign(u) * torch.expm1(u.abs()) / self.sk[k][:, None]
        L = self.ersatz_L(lam, k)
        H = L[:, None] + torch.einsum("bm,bpm->bp", lam, self.P[k]) - self.T[k]
        R = (H / self.Dn[k]).clamp(*KLEMME)
        V = self.V[k]
        if self.positiv:                                  # Kern im Ziel, Zusatzpunkte nur als Positivteil
            Vz = V[:, 3:]
            pz = torch.where(Vz, R[:, 3:].clamp(0.0, 1.0), torch.zeros_like(R[:, 3:])).sum(1) \
                / Vz.float().sum(1).clamp_min(1.0)
            R, V = R[:, :3], V[:, :3]
        if art == "A":
            z = R[:, 0]
        else:
            W = torch.where(V, -R / tau, torch.full_like(R, -float("inf")))
            z = -tau * torch.logsumexp(W, 1)
            if art == "C" and self.yneu is not None:
                wn = self.wneu[k]
                hn = L + (lam * self.yneu[k]).sum(1) - self.thneu[k]
                z = z + kappa * wn * (hn / self.Dn[k, 0]).clamp(*KLEMME)
        if self.positiv:
            z = z + KAPPA_P * pz
        g = self.w[k] * V[:, 0].float()
        return (g * torch.nan_to_num(z)).sum() / g.sum().clamp_min(1e-9), g.sum()


def _laden(netz: str, nf: int, pfad: Path, F_neu: np.ndarray | None = None):
    """Modell laden. Hat das Modell weniger Eingaben als nf (Typ 4a: neue Spalten hinten), bekommen die neuen Spalten
    Gewicht 0 in der ersten Schicht (Start = altes Netz) und ihre Normierung aus F_neu (Lernzustände, (n, f))."""
    W = np.load(pfad)
    net = _modell(netz, nf)
    sd = net.state_dict()
    nm = {k: W[k].astype(np.float32) for k in ("norm_fm", "norm_fs", "norm_ym", "norm_ys")}
    neu = {}
    for k in sd:
        w = W[k].astype(np.float32)
        if k == "enc.0.weight" and w.shape[1] < nf:
            w = np.concatenate([w, np.zeros((w.shape[0], nf - w.shape[1]), np.float32)], 1)
        neu[k] = torch.from_numpy(w)
    net.load_state_dict(neu)
    alt = len(nm["norm_fm"])
    if alt < nf:
        nm["norm_fm"] = np.r_[nm["norm_fm"], F_neu[:, alt:].mean(0)].astype(np.float32)
        nm["norm_fs"] = np.r_[nm["norm_fs"], F_neu[:, alt:].std(0) + 1e-6].astype(np.float32)
    return net, nm


def _speichern(net, nm, pfad: Path, umax: float) -> None:
    W = {k: v.detach().numpy().astype(np.float64) for k, v in net.state_dict().items()}
    W.update({k: np.asarray(v, np.float64) for k, v in nm.items()})
    W["meta_spalten"] = spalten(False, 31 + len(nm["norm_fm"]) - 29)
    W["meta_umax"] = np.float64(umax)
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez(tmp, **W)
    tmp.replace(pfad)


def vorhersagen(net, D_, nm, zust: np.ndarray, netz: str, umax: float = U_MAX) -> np.ndarray:
    P = np.zeros((len(D_.U), D_.U.shape[1]), np.float32)
    net.eval()
    with torch.no_grad():
        E = einheiten(D_, zust, netz)
        for a in range(0, len(E), 64):
            teil = E[a:a + 64]
            p, _ = _vorhersage(net, D_, nm, teil, netz)
            if netz in ("szen", "szen0"):
                for g, pg in zip(teil, p.numpy()):
                    P[g] = pg[:len(g)]
            else:
                P[np.asarray(teil)] = p.numpy()
    return np.clip(P[zust], -umax, umax)


def pruef_mass(net, D_, nm, Hh, zust, netz, art, tau, kappa) -> float:
    net.eval()
    s, n = 0.0, 0.0
    with torch.no_grad():
        E = einheiten(D_, zust, netz)
        for a in range(0, len(E), 32):
            teil = E[a:a + 32]
            p, fm = _vorhersage(net, D_, nm, teil, netz)
            k = np.concatenate(teil) if netz in ("szen", "szen0") else np.asarray(teil)
            if netz in ("szen", "szen0"):
                p = p[fm.sum(-1) > 0]
            v, g = Hh.ziel(p, k, art, tau, kappa)
            s += float(v) * float(g)
            n += float(g)
    return s / max(n, 1e-9)


def trainieren(lauf: Path, zelle: str, falte: int, runde: int, epochen: int, netz: str, threads: int, tau: float,
               kappa: float, n_scharf: int, saat: int, start: Path | None) -> dict:
    torch.set_num_threads(threads)
    t0 = time.time()
    zt = zelle_teile(zelle, tau, kappa)
    ebene, art, tau, kappa = zt["ebene"], zt["art"], zt["tau"], zt["kappa"]
    daten = daten_ordner(lauf, zelle)
    D_ = Daten(daten, netz, falte, False)
    Hh = Hoehe(lauf, D_, f"{zelle}_{netz}_F{falte}" if art == "C" else None, zt["punkte"], zt["positiv"])
    # u-Kappe wie online: die des überwachten Startmodells der Faltung, höchstens U_MAX (Training = online)
    Hh.umax = min(U_MAX, float(np.load(start)["meta_umax"])) if start is not None else U_MAX
    nf = D_.F.shape[2]
    alle = np.arange(len(D_.U))
    if falte in (-1, -2):
        pruef = tuple(os.environ["NLRB_TRAIN_VALID"].split(",")) if "NLRB_TRAIN_VALID" in os.environ else PRUEF4
        pruef_inst = [i for i, n in enumerate(D_.namen) if str(n) in pruef or str(n).split("_")[0] in pruef]
        assert len(pruef_inst) == len(pruef), D_.namen
        lern_inst = [i for i in range(len(D_.namen)) if falte == -2 or i not in pruef_inst]
        lern = alle[np.isin(D_.inst, lern_inst)]
    else:
        lern_inst = sorted(i for i, f in enumerate(D_.faltung) if f != falte)
        pruef_inst = [i for k, i in enumerate(sorted(lern_inst, key=lambda i: D_.namen[i])) if k % 4 == 0]
        lern = alle[np.isin(D_.inst, lern_inst) & ~np.isin(D_.inst, pruef_inst)]
    pruef = alle[np.isin(D_.inst, pruef_inst)]
    kenn = f"{zelle}_{netz}_F{falte}" + (f"_s{saat}" if saat else "")
    ck = lauf / "modelle" / f"{kenn}.npz"
    ck.parent.mkdir(exist_ok=True)
    torch.manual_seed(1000 * abs(falte) + 17 * runde + saat)
    rng = np.random.default_rng(1000 * abs(falte) + 17 * runde + saat)
    F_lern = D_.F[lern][D_.fm[lern].astype(bool)]
    if ck.exists():
        net, nm = _laden(netz, nf, ck)
    elif ebene in ("SU", "SPU"):
        net, nm = _laden(netz, nf, start, F_lern)
    else:
        net = _modell(netz, nf)
        nm = dict(norm_fm=F_lern.mean(0), norm_fs=F_lern.std(0) + 1e-6, norm_ym=np.float32(0.0), norm_ys=np.float32(1.0))
    opt = torch.optim.Adam(net.parameters(), lr=LR[ebene], weight_decay=WD)
    E = einheiten(D_, lern, netz)
    verlauf = [pruef_mass(net, D_, nm, Hh, pruef, netz, art, tau, kappa)]
    for ep in range(epochen):
        net.train()
        perm = rng.permutation(len(E))
        for a in range(0, len(E), BATCH[netz]):
            teil = [E[j] for j in perm[a:a + BATCH[netz]]]
            p, fm = _vorhersage(net, D_, nm, teil, netz)
            k = np.concatenate(teil) if netz in ("szen", "szen0") else np.asarray(teil)
            if netz in ("szen", "szen0"):
                p = p[fm.sum(-1) > 0]
            v, g = Hh.ziel(p, k, art, tau, kappa)
            if float(g) <= 0:
                continue
            opt.zero_grad()
            (-v).backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
            opt.step()
        verlauf.append(pruef_mass(net, D_, nm, Hh, pruef, netz, art, tau, kappa))
    _speichern(net, nm, ck, Hh.umax)
    # gemeinsamer Maßstab für die innere Wahl von τ (Treiber): soft-min τ 0,1 ohne G auf den inneren Prüfinstanzen
    gemein = pruef_mass(net, D_, nm, Hh, pruef, netz, "B", 0.1, 0.0)
    # Nachschärfen: Vorschläge auf einer Teilmenge der Lernzustände (späte Runden doppelt gewichtet)
    kand = lern[Hh.V[lern, 0].numpy()]
    runde_k = np.load(daten / "daten.npz")["runde"][kand]
    gew = np.where(runde_k >= 4, 2.0, 1.0)
    wahl = rng.choice(kand, size=min(n_scharf, len(kand)), replace=False, p=gew / gew.sum()) if n_scharf else kand[:0]
    U = vorhersagen(net, D_, nm, np.sort(wahl), netz, Hh.umax) if len(wahl) else np.zeros((0, D_.U.shape[1]))
    np.savez(lauf / "scharf" / f"{kenn}_r{runde}.npz", k=np.sort(wahl), u=U)
    info = dict(zelle=zelle, falte=falte, runde=runde, epochen=epochen, netz=netz, tau=tau, kappa=kappa, saat=saat,
                pruef_verlauf=verlauf, pruef_gemein=gemein, lern=len(lern), pruef=len(pruef), scharf=len(wahl),
                sekunden=round(time.time() - t0, 1))
    with open(lauf / "modelle" / f"{kenn}.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(info) + "\n")
    print(f"{kenn} Runde {runde}: Prüfziel {verlauf[0]:.4f} → {verlauf[-1]:.4f}, {info['sekunden']:.0f} s", flush=True)
    return info


def vorhersage_main(lauf: Path, kenn: str, netz: str, falte: int, ausgabe: Path) -> None:
    D_ = Daten(daten_ordner(lauf, kenn.split("_")[0]), netz, falte, False)
    net, nm = _laden(netz, D_.F.shape[2], lauf / "modelle" / f"{kenn}.npz")
    zust = np.flatnonzero(D_.faltung[D_.inst] == falte)            # Testinstanzen der Faltung
    np.savez(ausgabe, k=zust, u=vorhersagen(net, D_, nm, zust, netz, float(np.load(lauf / "modelle" / f"{kenn}.npz")["meta_umax"])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lauf", type=Path)
    ap.add_argument("zelle")
    ap.add_argument("falte", type=int)
    ap.add_argument("--runde", type=int, default=1)
    ap.add_argument("--epochen", type=int, default=3)
    ap.add_argument("--netz", default="szen")
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--tau", type=float, default=0.1)
    ap.add_argument("--kappa", type=float, default=0.5)
    ap.add_argument("--scharf", type=int, default=600)
    ap.add_argument("--saat", type=int, default=0)
    ap.add_argument("--start", type=Path, default=None)
    ap.add_argument("--vorhersage", type=Path, default=None, help="nur Vorhersage auf den Testinstanzen in diese Datei")
    a = ap.parse_args()
    lauf = a.lauf.resolve()
    if a.vorhersage:
        torch.set_num_threads(a.threads)
        kenn = f"{a.zelle}_{a.netz}_F{a.falte}" + (f"_s{a.saat}" if a.saat else "")
        return vorhersage_main(lauf, kenn, a.netz, a.falte, a.vorhersage)
    trainieren(lauf, a.zelle, a.falte, a.runde, a.epochen, a.netz, a.threads, a.tau, a.kappa, a.scharf, a.saat, a.start)


if __name__ == "__main__":
    main()
