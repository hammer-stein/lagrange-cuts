"""Netz in numpy (P0.5 Schritte 6/7): Vorwärtsrechnung und Dateiformat, damit der Solver kein PyTorch braucht.

Architektur (Grundansatz 5, Gruppe B): äquivariant über die Variablen der ersten Stufe. Je Token
    h = MLP_ein([x_token, x_global]),  dann `bloecke` Austauschblöcke  h <- LayerNorm(h + MLP([h, mean(h), max(h)])),
    Ausgabe Delta_i = MLP_aus(h_i).
Korrektur nur auf gebrochenen Koordinaten (Konvention 12, geändert 16.11.2026):
    lambda_i = lambda_ref,i + Q_s^LP / n * Delta_i  für 0 < y^k_i < 1,  sonst lambda_ref,i.
Die Eingänge (und damit die Austauschblöcke) sehen weiter alle Variablen.
Eingaben vorher normiert mit Mittel und Streuung aus den Trainingsdaten (in der Datei).

Datei (npz): Gewichte unter ihren PyTorch-Namen, norm_ms/norm_ss (Token), norm_mg/norm_sg (global),
meta_json = {"bloecke", "spalten_token", "spalten_global", ...}.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

LN_EPS = 1e-5


def _lin(x, w, name):
    return x @ w[f"{name}.weight"].T + w[f"{name}.bias"]


def _relu(x):
    return np.maximum(x, 0.0)


def _layernorm(x, g, b):
    mu = x.mean(axis=-1, keepdims=True)
    var = ((x - mu) ** 2).mean(axis=-1, keepdims=True)
    return (x - mu) / np.sqrt(var + LN_EPS) * g + b


class NetzNumpy:
    def __init__(self, pfad: str | Path):
        self.pfad = Path(pfad)
        self.sha256 = hashlib.sha256(self.pfad.read_bytes()).hexdigest()
        with np.load(self.pfad, allow_pickle=False) as z:
            self.meta = json.loads(str(z["meta_json"]))
            self.w = {k: z[k].astype(np.float64) for k in z.files if k != "meta_json"}
        self.bloecke = int(self.meta["bloecke"])

    def delta(self, xs: np.ndarray, xg: np.ndarray) -> np.ndarray:
        """Korrektur Delta je Token für ein Szenario: xs (n x d), xg (g,) -> (n,)."""
        w = self.w
        xs = (np.asarray(xs, float) - w["norm_ms"]) / w["norm_ss"]
        xg = (np.asarray(xg, float) - w["norm_mg"]) / w["norm_sg"]
        x = np.concatenate([xs, np.broadcast_to(xg, (len(xs), len(xg)))], axis=1)
        h = _lin(_relu(_lin(x, w, "ein.0")), w, "ein.2")
        for b in range(self.bloecke):
            p = f"bloecke.{b}"
            z = np.concatenate([h, np.broadcast_to(h.mean(0), h.shape), np.broadcast_to(h.max(0), h.shape)], axis=1)
            h = _layernorm(h + _lin(_relu(_lin(z, w, f"{p}.mlp.0")), w, f"{p}.mlp.2"),
                           w[f"{p}.norm.weight"], w[f"{p}.norm.bias"])
        return _lin(_relu(_lin(h, w, "aus.0")), w, "aus.2")[:, 0]

    def steigung(self, lam_ref: np.ndarray, q_lp: float, xs: np.ndarray, xg: np.ndarray, y: np.ndarray) -> np.ndarray:
        n = len(lam_ref)
        y = np.asarray(y, float)
        gebrochen = (y > 0) & (y < 1)
        return np.asarray(lam_ref, float) + np.where(gebrochen, max(float(q_lp), 1e-9) / n * self.delta(xs, xg), 0.0)


def speichern(pfad: str | Path, gewichte: dict, norm: dict, meta: dict) -> Path:
    pfad = Path(pfad)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    arrays = {k: np.asarray(v, np.float64) for k, v in {**gewichte, **norm}.items()}
    arrays["meta_json"] = np.array(json.dumps(meta))
    np.savez(pfad, **arrays)
    return pfad
