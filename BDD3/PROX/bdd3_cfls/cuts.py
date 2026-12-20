"""Cutdarstellung, Auswertung, Separationstest und Einfügen (S3, S6; B3.7).

Ein Cut ist reine Daten:
    Optimalität (LP, SB, LAGRANGE):  theta_s >= intercept + slope @ y
    Zulässigkeit (FEAS):             0       >= intercept + slope @ y
Keine Wahrscheinlichkeit in intercept/slope, keine nachträgliche Rundung.
Das Zertifikat verweist auf das erzeugende Solve-Ergebnis und den Modellhash.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import gurobipy as gp
import numpy as np

from .results import eps_cut

KINDS = ("LP", "FEAS", "SB", "LAGRANGE")


@dataclass(frozen=True)
class Cut:
    scenario: int
    kind: str
    intercept: float
    slope: np.ndarray
    anchor: np.ndarray
    certificate: dict = field(default_factory=dict)

    def __post_init__(self):
        assert self.kind in KINDS, self.kind

    @property
    def is_feasibility(self) -> bool:
        return self.kind == "FEAS"

    def value(self, y: np.ndarray) -> float:
        """Rechte Seite des Cuts an der Stelle y."""
        return float(self.intercept + self.slope @ np.asarray(y, dtype=float))

    def value_at_anchor(self) -> float:
        return self.value(self.anchor)

    def as_record(self) -> dict:
        """Kompakte Protokolldarstellung (ohne große Arrays)."""
        return {"scenario": self.scenario, "kind": self.kind, "intercept": self.intercept,
                "value_at_anchor": self.value_at_anchor(), **self.certificate}


# ---------------------------------------------------------------------------
# Separation (B6.5): a = Cutwert am Punkt, b = theta_s bzw. 0.
# ---------------------------------------------------------------------------
def violation(cut: Cut, y: np.ndarray, theta: np.ndarray) -> tuple[float, float, bool]:
    a = cut.value(y)
    b = 0.0 if cut.is_feasibility else float(theta[cut.scenario])
    return a, b, a - b > eps_cut(a, b)


def best_at_anchor(candidates: list[Cut]) -> Cut | None:
    """Stärksten Cut am gemeinsamen Anker wählen (B4.8 Punkt 3).

    Die Liste ist in Erzeugungsreihenfolge (klassisch zuerst); nur ein streng
    größerer Wert ersetzt den bisherigen, sodass bei exaktem Gleichstand der
    klassische bzw. früher erzeugte Cut gewinnt.
    """
    best = None
    for cut in candidates:
        if best is None or cut.value_at_anchor() > best.value_at_anchor():
            best = cut
    return best


# ---------------------------------------------------------------------------
# Einfügen: als normale Zeile (Master) oder als Lazy-Ausdruck (Callback).
# Form: theta_s - slope @ y >= intercept   bzw.   -slope @ y >= intercept.
# ---------------------------------------------------------------------------
def cut_lhs(cut: Cut, y_vars: list, theta_vars: list) -> gp.LinExpr:
    lhs = gp.LinExpr((-cut.slope).tolist(), y_vars)
    if not cut.is_feasibility:
        lhs.add(theta_vars[cut.scenario])
    return lhs


def add_cut_to_model(model: gp.Model, y_vars: list, theta_vars: list, cut: Cut) -> gp.Constr:
    return model.addLConstr(cut_lhs(cut, y_vars, theta_vars), gp.GRB.GREATER_EQUAL,
                            float(cut.intercept), name=f"{cut.kind}_s{cut.scenario}")
