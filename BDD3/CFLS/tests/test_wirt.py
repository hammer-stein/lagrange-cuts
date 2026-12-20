"""CFL-S-Wirt für RLS auf Kleinstinstanzen (Sekunden).

1. Benders-Wert = direktes Transport-LP, Benders-Cuts gültig an allen zulässigen binären x.
2. Jede Masterzeile nach RLS an der Wurzel ist gültig (alle zulässigen x aufgezählt, θ_s = Q_s(x)).
3. RLS + B&C mit Ziellücke 0 trifft das aufgezählte Optimum.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "PROX" / "tests"))

from cfls import wirt  # noqa: E402
import referenzmodell as ref  # noqa: E402

FAELLE = [(5, 6, 3, 0), (6, 8, 4, 3), (5, 7, 5, 9)]


def _inst(n, m, S, seed):
    return wirt.InstanzCFLS.laden(f"synthetic:{n},{m},{S},{seed}")


@pytest.mark.parametrize("fall", FAELLE)
def test_benders_gleich_transport_und_gueltig(fall):
    ic = _inst(*fall)
    I = ic.roh
    z = wirt.zustand(ic)
    punkte = list(ref.binary_points(I))
    rng = np.random.default_rng(1)
    for s in range(I.S):
        for x in [punkte[k] for k in rng.choice(len(punkte), size=min(4, len(punkte)), replace=False)]:
            wert, const, g = z.szen[s].benders(x)
            assert wert == pytest.approx(ref.transport_value(I, s, x), rel=1e-7, abs=1e-6)
            for x2 in punkte:
                assert const + g @ x2 <= ref.transport_value(I, s, x2) + 1e-6 * (1 + abs(wert))


@pytest.mark.parametrize("fall", FAELLE)
def test_rls_zeilen_gueltig(fall):
    from sslp_wirte.cl import KonfigCL, rstr_lag
    ic = _inst(*fall)
    I = ic.roh
    z = wirt.zustand(ic)
    rstr_lag(ic, KonfigCL(zeitlimit=60, early=True), zustand=z)
    arten = {k[1] for k in z.master.cuts}
    assert 0 in arten
    Q = {tuple(x): [ref.transport_value(I, s, x) for s in range(I.S)] for x in ref.binary_points(I)}
    verletzt = 0
    for s, art, a, b, rhs in z.master.cuts:
        for x, q in Q.items():
            lhs = a * q[s] + float(np.asarray(b) @ np.asarray(x))
            if lhs < rhs - 1e-6 * (1 + abs(rhs)):
                verletzt += 1
    assert verletzt == 0


@pytest.mark.parametrize("fall", FAELLE)
def test_rls_bnc_optimum(fall, tmp_path):
    ic = _inst(*fall)
    opt, _ = ref.enumerated_optimum(ic.roh)
    erg = wirt.rls(ic, zeit=120, ziel=0.0, ordner=tmp_path)
    assert erg["bnc"]["optimal"]
    assert erg["bnc"]["wert"] == pytest.approx(opt, rel=1e-6)
    assert erg["bnc"]["ub_exakt"] == pytest.approx(opt, rel=1e-6)
    assert erg["wurzel_lb"] <= opt * (1 + 1e-9)
    assert (tmp_path / "cuts.npz").exists()
