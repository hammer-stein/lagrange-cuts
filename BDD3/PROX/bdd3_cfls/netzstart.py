"""Netz-Start für die PROX-Suche (Experiment Netz-Prototyp, BDD3/netz_prototyp/anchor/MD/training.md).

Das Netz v1 aus netz_prototyp/anchor/ sagt je Szenario eine Korrektur Delta der LP-Steigung voraus:
    lambda_NN = lambda_hat + m * Q^LP/n * Delta,   m_i = 1[0 < y_i < 1].
Die Vorwärtsrechnung ist hier in numpy nachgebaut, damit die BDD3-Umgebung kein PyTorch braucht.
Gewichte und Normierung kommen aus `modell_numpy.npz` (netz_prototyp/anchor/exportieren.py).

Input je Standort (8) und je Szenario (4) wie in netz_prototyp/anchor/daten_aufbereiten.py:
    E07:y, E08:lh, E08:nz, E11:c, E11:rel, E11:naechste, E12:ausl, SB:R  |  E01:logQ, E03:sumy, E03:ceil, X:n50
SB:R = y - z_SB mit z_SB aus dem SB-Solve bei lambda_hat am aktuellen Anker (Schritt t = 0 der Suche).

Bezug (11.11.2026, netz_prototyp/LB/vorige): Netze mit meta_bezug = 1 sagen die Korrektur der Steigung des am vorigen
Lagrange-Anker gewählten Cuts voraus (Warmstart), lambda_NN = lambda_ref + m * Q^LP/n * Delta, lambda_ref = vorige
Steigung des Szenarios bzw. lambda_hat, solange es keine gibt. Dazu eine 9. Standortspalte V:ref = n (lambda_ref -
lambda_hat) / Q^LP (0 ohne vorige Steigung).
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import numpy as np

LN_EPS = 1e-5        # torch.nn.LayerNorm


class NetzStart:
    def __init__(self, pfad: str | Path, inst):
        self.pfad = Path(pfad)
        self.sha256 = hashlib.sha256(self.pfad.read_bytes()).hexdigest()
        with np.load(self.pfad) as z:
            self.w = {k: z[k].astype(np.float64) for k in z.files if not k.startswith("meta_")}
            self.bloecke = int(z["meta_bloecke"])
            self.bezug = int(z["meta_bezug"]) if "meta_bezug" in z.files else 0   # 1 = vorige Steigung
        # instanzfeste Teile der Inputs
        c = inst.c
        self.n = inst.n
        self.cbar = float(c.mean())
        self.naechste = np.sort(c, axis=1)[:, :min(5, inst.m)].mean(axis=1) / self.cbar
        u_sorted = np.sort(inst.u)[::-1]
        self.n_min = int(np.searchsorted(np.cumsum(u_sorted), inst.D_max - 1e-9) + 1)
        self.inst = inst
        self.z_letzt: dict[int, np.ndarray] = {}     # Netz pur: letzter Oracle-Punkt je Szenario (Input SB:R)
        self.aufrufe, self.sekunden = 0, 0.0

    # ------------------------------------------------------------------
    def inputs(self, s: int, y: np.ndarray, lam_hat: np.ndarray, q_lp: float, load: np.ndarray,
               z_sb: np.ndarray, lam_ref: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
        """12 Input-Variablen: (n x 8) je Standort, (4,) je Szenario; mit Bezug vorige Steigung (n x 9)."""
        inst, n = self.inst, self.n
        d = inst.d[s]
        e11 = (inst.c @ d) / d.sum()
        e08 = n * lam_hat / q_lp
        cap = inst.u * y
        ausl = np.where(cap > 0, load / np.where(cap > 0, cap, 1.0), 0.0)
        xs = np.stack([y, e08, (np.abs(e08) > 1e-9).astype(float), e11 / self.cbar,
                       (e11 - e11.mean()) / self.cbar, self.naechste, ausl, y - z_sb], axis=1)
        if self.bezug:
            xs = np.concatenate([xs, (n * (lam_ref - lam_hat) / q_lp)[:, None]], axis=1)
        xg = np.array([np.log10(q_lp), y.sum() / n, self.n_min / n, float(n == 50)])
        return xs, xg

    def delta(self, xs: np.ndarray, xg: np.ndarray) -> np.ndarray:
        """Vorwärtsrechnung Netz v1 (netz_prototyp/anchor/netz.py: NetzV1) für ein Szenario ohne Auffüllen."""
        w = self.w
        xs = (xs - w["norm_ms"]) / w["norm_ss"]
        xg = (xg - w["norm_mg"]) / w["norm_sg"]
        x = np.concatenate([xs, np.broadcast_to(xg, (len(xs), len(xg)))], axis=1)
        h = _lin(_relu(_lin(x, w, "ein.0")), w, "ein.2")
        for b in range(self.bloecke):
            p = f"bloecke.{b}"
            z = np.concatenate([h, np.broadcast_to(h.mean(0), h.shape), np.broadcast_to(h.max(0), h.shape)], axis=1)
            r = _lin(_relu(_lin(z, w, f"{p}.mlp.0")), w, f"{p}.mlp.2")
            h = _layernorm(h + r, w[f"{p}.norm.weight"], w[f"{p}.norm.bias"])
        return _lin(_relu(_lin(h, w, "aus.0")), w, "aus.2")[:, 0]

    def start(self, s: int, y: np.ndarray, lp, z_sb: np.ndarray, vorige: np.ndarray | None = None) -> np.ndarray:
        """lambda_NN für Szenario s am Anker y; lp = Kopie-LP mit `detail` (x^LP), z_sb = Oracle-Punkt bei lambda_hat,
        vorige = Steigung des am vorigen Lagrange-Anker gewählten Cuts (nur bei meta_bezug = 1 benutzt)."""
        t0 = time.perf_counter()
        ref = np.asarray(vorige, float) if self.bezug and vorige is not None else lp.slope
        q = lp.primal_value
        if not q or q <= 0:                  # log Q undefiniert: Bezugssteigung unverändert
            return ref.copy()
        det = lp.detail
        load = np.bincount(det["x_idx"] // self.inst.m, weights=det["x_val"], minlength=self.n)
        xs, xg = self.inputs(s, y, lp.slope, q, load, np.asarray(z_sb, float), ref)
        lam = self.steigung(y, ref, q, self.delta(xs, xg))
        self.aufrufe += 1
        self.sekunden += time.perf_counter() - t0
        return lam

    def z_aus_lauf(self, lauf: Path) -> str | None:
        """Netz pur am ersten Anker: Oracle-Punkte der letzten SB-Iteration des Ausgangslaufs (wie im Training)."""
        dateien = sorted((Path(lauf) / "anker").glob("*_SB-*.npz"))
        if not dateien:
            return None
        with np.load(dateien[-1], allow_pickle=True) as a:
            for s, z, ok in zip(a["or_szenario"], a["or_z"], a["or_point_ok"]):
                if ok:
                    self.z_letzt[int(s)] = np.asarray(z, float)
        return str(dateien[-1])

    def steigung(self, y: np.ndarray, lam_hat: np.ndarray, q_lp: float, delta: np.ndarray) -> np.ndarray:
        """lambda_NN = lambda_hat + m * Q/n * Delta (nur gebrochene Koordinaten); lam_hat = Bezugssteigung."""
        m = (y > 0) & (y < 1)
        return lam_hat + np.where(m, q_lp / self.n * delta, 0.0)


def _lin(x, w, name):
    return x @ w[f"{name}.weight"].T + w[f"{name}.bias"]


def _relu(x):
    return np.maximum(x, 0.0)


def _layernorm(x, g, b):
    mu = x.mean(axis=-1, keepdims=True)
    var = ((x - mu) ** 2).mean(axis=-1, keepdims=True)
    return (x - mu) / np.sqrt(var + LN_EPS) * g + b
