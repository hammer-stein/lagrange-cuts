"""Netzverfahren 1–3 (NETZ13_LUECKEN.md): Vorwärtsrechnung in numpy für den Wirt (ohne torch), gleiche Rechnung wie
`netz13_torch`. Gewichte als npz mit den state_dict-Namen der torch-Netze plus Normierung (`norm_*`).

Ein Zustand ist ein Szenario s an einem Anker x̂. Eingaben je Anlage j: F = Kern A–D (26) + E3 (2) + E7 (3), ohne E3
nur 29 Spalten. Ziel u = slog(λ*·sk) mit sk = m / max(|θ̂_s|, 1) wie bei Ridge.

- **gnn** (1): bipartiter Graph Anlagen–Kunden. SSLP ist vollständig bipartit; Kanten tragen q_ij/max q und q_ij/u
  (bei SSLP ist d = q); Kunden tragen Anwesenheit h_i^s, mittleres und größtes q_ij. Zwei Runden Message Passing mit
  Kanten-Gattern (sigmoid), Mittel über anwesende Kunden bzw. alle Anlagen, Residuum mit LayerNorm.
- **szen** (2): je Szenario ein Token (Mittel und Maximum der Anlagenkodierung), zwei Attention-Schichten über die
  Szenarien desselben Aufrufs (gleicher Anker), Ausgabe je Anlage aus Anlage, Anlagenmittel, -maximum und Token.
  Kontrolle `szen0`: dasselbe ohne Attention (nur die Feed-Forward-Schichten), also DeepSets über die Anlagen.
- **unroll** (3): ein gelernter Schritt u₁ = u₀ + f(F, u₀, z, x̂ − z, h_rel) ab u₀ = K37-Vorhersage; z und h_rel aus
  der Zwischenrelaxation des Lagrange-Unterproblems bei λ₀ (Kopien z ganzzahlig, Zuordnungen y stetig).
"""
from __future__ import annotations

import numpy as np

D = 64
M_MAX, N_MAX = 50, 100
LN_EPS = 1e-5
E3_SPALTEN = (26, 27)                   # Lage von E3 in F (Kern 0–25, E3 26–27, E7 28–30)


# ---------------------------------------------------------------- Daten je Instanz
def kanten(inst) -> np.ndarray:
    """(n, m, 2): q_ij / max q, q_ij / u (instanzweit)."""
    q = np.asarray(inst.q, float)
    return np.stack([q / q.max(), q / float(inst.u)], -1)


def kunden(inst, s: int) -> np.ndarray:
    """(n, 3): Anwesenheit h_i^s, Σ_j q_ij / (m · max q), max_j q_ij / max q."""
    q = np.asarray(inst.q, float)
    return np.column_stack([np.asarray(inst.h[:, s], float), q.sum(1) / (inst.m * q.max()), q.max(1) / q.max()])


def spalten(mit_e3: bool, n_f: int = 31) -> np.ndarray:
    return np.array([k for k in range(n_f) if mit_e3 or k not in E3_SPALTEN])


# ---------------------------------------------------------------- Bausteine
def _lin(W: dict, n: str, x: np.ndarray) -> np.ndarray:
    return x @ W[n + ".weight"].T + W[n + ".bias"]


def _relu(x):
    return np.maximum(x, 0.0)


def _mlp2(W, n, x):
    """Sequential(Linear, ReLU, Linear): Namen n.0, n.2."""
    return _lin(W, n + ".2", _relu(_lin(W, n + ".0", x)))


def _enc(W, n, x):
    """Sequential(Linear, ReLU, Linear, ReLU)."""
    return _relu(_lin(W, n + ".2", _relu(_lin(W, n + ".0", x))))


def _ln(W, n, x):
    mu = x.mean(-1, keepdims=True)
    var = ((x - mu) ** 2).mean(-1, keepdims=True)
    return (x - mu) / np.sqrt(var + LN_EPS) * W[n + ".weight"] + W[n + ".bias"]


def _sig(x):
    return 1.0 / (1.0 + np.exp(-x))


def _pool(h):
    """Mittel und Maximum über die Anlagen (Achse −2), auf die Anlagenachse zurück verbreitert."""
    return np.broadcast_to(h.mean(-2, keepdims=True), h.shape), np.broadcast_to(h.max(-2, keepdims=True), h.shape)


def _norm(W, F):
    return (F - W["norm_fm"]) / W["norm_fs"]


# ---------------------------------------------------------------- Netze (ein Zustand bzw. eine Gruppe, ohne Polster)
def gnn(W: dict, F: np.ndarray, E: np.ndarray, C: np.ndarray) -> np.ndarray:
    """F (m, f) roh, E (n, m, 2), C (n, 3) → u (m,)."""
    h = _enc(W, "enc", _norm(W, F))
    da = C[:, 0] > 0.5
    c = _relu(_lin(W, "cin.0", C))
    for r in range(2):
        g = _sig(_lin(W, f"gc.{r}", E))                                   # (n, m, d)
        a = (g * _lin(W, f"wf.{r}", h)[None]).mean(1)                    # (n, d)
        c = _ln(W, f"lnc.{r}", c + _mlp2(W, f"uc.{r}", np.concatenate([c, a], -1)))
        g2 = _sig(_lin(W, f"gf.{r}", E))
        wc = _lin(W, f"wc.{r}", c) * da[:, None]
        b = (g2 * wc[:, None]).sum(0) / max(float(da.sum()), 1.0)       # (m, d)
        mu, mx = _pool(h)
        h = _ln(W, f"lnf.{r}", h + _mlp2(W, f"uf.{r}", np.concatenate([h, b, mu, mx], -1)))
    return float(W["norm_ym"]) + float(W["norm_ys"]) * _mlp2(W, "out", h)[:, 0]


def szen(W: dict, F: np.ndarray, attention: bool) -> np.ndarray:
    """F (S_g, m, f) roh, alle Szenarien eines Aufrufs → u (S_g, m)."""
    h = _enc(W, "enc", _norm(W, F))
    mu, mx = _pool(h)
    t = _relu(_lin(W, "tin.0", np.concatenate([mu[:, 0], mx[:, 0]], -1)))        # (S_g, d)
    for l in range(2):
        if attention:
            q, k, v = _lin(W, f"wq.{l}", t), _lin(W, f"wk.{l}", t), _lin(W, f"wv.{l}", t)
            a = q @ k.T / np.sqrt(D)
            a = np.exp(a - a.max(-1, keepdims=True))
            a /= a.sum(-1, keepdims=True)
            t = _ln(W, f"ln1.{l}", t + _lin(W, f"wo.{l}", a @ v))
        t = _ln(W, f"ln2.{l}", t + _mlp2(W, f"ff.{l}", t))
    tt = np.broadcast_to(t[:, None], h.shape)
    return float(W["norm_ym"]) + float(W["norm_ys"]) * _mlp2(W, "out", np.concatenate([h, mu, mx, tt], -1))[..., 0]


def unroll_eingabe(W: dict, F: np.ndarray, u0: np.ndarray, x: np.ndarray, z: np.ndarray, hrel: float) -> np.ndarray:
    m = len(u0)
    un = (u0 - float(W["norm_ym"])) / float(W["norm_ys"])
    return np.column_stack([_norm(W, F), un, z, x - z, np.full(m, hrel)])


def unroll(W: dict, F: np.ndarray, u0: np.ndarray, x: np.ndarray, z: np.ndarray, hrel: float) -> np.ndarray:
    """Ein Schritt: u₁ = u₀ + ys · Δ."""
    h = _enc(W, "enc", unroll_eingabe(W, F, u0, x, z, hrel))
    mu, mx = _pool(h)
    h = _ln(W, "ln", h + _mlp2(W, "blk", np.concatenate([h, mu, mx], -1)))
    return u0 + float(W["norm_ys"]) * _mlp2(W, "out", h)[:, 0]


def hrel_skaliert(wert: float, lam: np.ndarray, x: np.ndarray, theta: float) -> float:
    """Höhe des relaxierten Lagrange-Cuts am Anker, slog(· / max(|θ̂|, 1))."""
    h = wert + float(lam @ x) - theta
    return float(np.sign(h) * np.log1p(abs(h) / max(abs(theta), 1.0)))


def laden(pfad) -> dict:
    with np.load(pfad) as z:
        return {k: z[k] for k in z.files}
