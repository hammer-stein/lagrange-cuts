"""λ*-Suche (`netz_sslp.orakel_labels.iterlag_separation`): Findet das MILP in der Restzeit keine Lösung (Status 9), endet
die Suche mit dem besten Stand statt abzustürzen (31.12.2026, Lernpfad cap121-b2). Andere Fehler bleiben Fehler."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pytest

CFLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CFLS))

from cfls import wirt  # noqa: E402

NAME = "synthetic:5,6,3,0"


class _Abbruch:
    """Szenario, dessen MILP ab dem Aufruf `ab` scheitert."""

    def __init__(self, sz, ab, status=9):
        self.sz, self.ab, self.status, self.n = sz, ab, status, 0

    def lagrange(self, pi, pi0, zeit):
        self.n += 1
        if self.n >= self.ab:
            raise RuntimeError(f"Lagrange-Unterproblem s=0: keine Lösung (Status {self.status})")
        return self.sz.lagrange(pi, pi0, zeit)


def _suche(ab, status=9, rest=None):
    from netz_sslp.orakel_labels import iterlag_separation
    ic = wirt.InstanzCFLS.laden(NAME)
    env = wirt.kern.umgebung(1)
    sz = ic.szenario(0, env)
    x = np.ones(ic.m) * 0.7
    hist = [[*np.ones(ic.m), sz.rekurs_exakt(np.ones(ic.m))]]
    alpha = 10 * float(np.abs(ic.c).sum())
    huelle = _Abbruch(sz, ab, status)
    ende = time.time() + 60
    e = iterlag_separation(env, huelle, ic.m, hist, x, 0.0, alpha, 1e-3, 1e-6,
                           rest or (lambda: max(ende - time.time(), 0.0)), skala=alpha)
    return e, huelle.n


def test_ohne_loesung_beim_ersten_milp():
    e, n = _suche(1)
    assert n == 1 and e["L"] is None and not e["cut"] and e["grund"] == "zeit"


def test_bester_stand_bleibt():
    voll, n = _suche(10**9)
    assert n >= 3
    e, _ = _suche(n)
    assert e["grund"] == "zeit" and e["L"] is not None and np.isfinite(e["verletzung"])
    assert e["verletzung"] <= voll["verletzung"] + 1e-9
    # Gleicher Stand wie eine Suche, deren Zeit nach denselben n - 1 MILPs abläuft
    zaehler = iter([60.0, 60.0] * (n - 1))
    z, _ = _suche(10**9, rest=lambda: next(zaehler, 0.0))
    assert z["L"] == e["L"] and np.array_equal(z["pi"], e["pi"]) and z["pi0"] == e["pi0"]


def test_andere_fehler_bleiben():
    with pytest.raises(RuntimeError, match="Status 3"):
        _suche(1, status=3)


def test_suche_ohne_vorschlag(monkeypatch):
    """`orakel_r.suche`: kein bisheriges λ* → kein Vorschlag für das Szenario, kein Absturz."""
    from reihung import orakel_r
    from sslp_wirte import problem
    ic = wirt.InstanzCFLS.laden(NAME)
    env = wirt.kern.umgebung(1)
    sz = ic.szenario(0, env)
    monkeypatch.setattr(problem, "szenario", lambda inst, s, env: _Abbruch(sz, 1))
    hist = [[*np.ones(ic.m), sz.rekurs_exakt(np.ones(ic.m))]]
    r = orakel_r.suche(ic, env, 0, np.ones(ic.m) * 0.7, 0.0, hist, None, 30.0, ersatz=True)
    assert r["pi_exakt"] is None and r["h"] is None
