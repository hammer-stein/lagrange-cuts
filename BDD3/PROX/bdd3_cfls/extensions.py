"""Später zuschaltbare Paper-Erweiterungen E1–E3 (S7; B7.2–B7.5).

E1  sichere Fixierung nach Proposition 3: z_i = 1 und lambda_i = lambda_hat_i
    für y_i^k >= 1 - eps und lambda_hat_i >= upsilon (Vorzeichen nach B3.1).
E2  Pool binärer Oracle-Vektoren; ab tau Vorkommen vollständige UB-Bewertung.
E3  frühes Beenden innerer MILPs (MIPGap 0,5 %); Cuts bleiben bound-basiert.
Im Profil `core` sind alle drei aus. Keine Erweiterung ändert Cut-Familie oder
Phasenfolge.
"""
from __future__ import annotations

import numpy as np

from .oracles import CandidateEvaluation, Workspace, evaluate_candidate
from .results import Config


# ---------------------------------------------------------------------------
# E1 (B7.2): Auswahl je Szenario und Anker, konstant während des Suchlaufs.
# ---------------------------------------------------------------------------
def e1_select(cfg: Config, anchor: np.ndarray, lam_hat: np.ndarray) -> tuple:
    if not cfg.method.e1_fixing:
        return ()
    mask = (anchor >= 1.0 - cfg.e1_eps) & (lam_hat >= cfg.e1_upsilon)
    return tuple(int(i) for i in np.flatnonzero(mask))


# ---------------------------------------------------------------------------
# E3 (B7.4): einziger Effekt ist der innere MIPGap-Parameter.
# ---------------------------------------------------------------------------
def inner_mip_gap(cfg: Config) -> float:
    return cfg.e3_mip_gap if cfg.method.e3_inner_gap else 0.0


# ---------------------------------------------------------------------------
# E2 (B7.3): Häufigkeit je Bitvektor; jede neu ausgeführte Oracle-Lösung mit
# geprüftem binärem Punkt zählt genau einmal (verschiedene Szenarien zählen
# getrennt). Jeder Vektor wird höchstens einmal vollständig bewertet.
# ---------------------------------------------------------------------------
class CandidatePool:
    def __init__(self, tau: int):
        self.tau = tau
        self.counts: dict[bytes, int] = {}
        self.evaluated: set[bytes] = set()
        self.queue: list[np.ndarray] = []
        self.qualified_info: dict[bytes, dict] = {}   # [K18] P4: Zeitpunkt/Anker der Qualifikation

    @staticmethod
    def key(z: np.ndarray) -> bytes:
        return np.packbits(np.asarray(z, dtype=np.uint8)).tobytes() + bytes([len(z) % 256])

    def record(self, z: np.ndarray, info: dict | None = None) -> None:
        k = self.key(z)
        self.counts[k] = self.counts.get(k, 0) + 1
        if self.counts[k] == self.tau and k not in self.evaluated:
            self.queue.append(np.asarray(z, dtype=np.int8).copy())
            self.qualified_info[k] = {**(info or {}), "pool_vectors": len(self.counts)}

    def pop_qualified(self) -> list[np.ndarray]:
        out, self.queue = self.queue, []
        return out

    def evaluate(self, ws: Workspace, z: np.ndarray, best_ub: float) -> CandidateEvaluation:
        """Vollständige Bewertung in allen Szenarien; frühzeitige Verwerfung nur
        über die sichere untere Teilsumme (zertifizierte LP-Werte)."""
        self.evaluated.add(self.key(z))
        return evaluate_candidate(ws.inst, ws.lp, ws.feas, z, ws.time_left, ws.counters,
                                  ws.model_hash, discard_above=best_ub)
