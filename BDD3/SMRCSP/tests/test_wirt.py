"""Nachbau-Wirt im Kern (`smrcsp.wirt`, Paket C) auf Kleinstinstanzen, Sekunden bis eine Minute.

1. Lagrange-Unterproblem exakt: Wert = min über alle zulässigen ersten Stufen (x, z) von λᵀ(x, z) + Q_s(x).
2. Benders-Steigung gültig: Q_s(x') ≥ const + gᵀx' an allen zulässigen x'.
3. Jede Masterzeile nach RLS* und nach NLrb (Orakel) ist gültig (Aufzählung, z im ungünstigsten Fall) und das B&C
   trifft das Optimum der erweiterten Form.
4. Merkmale: 26 Spalten, endlich, z-Zeilen ohne Rekursbezug; Problem-Adapter erkennt den Namen.
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "SSLP"))

from smrcsp import wirt  # noqa: E402
from smrcsp.daten import erzeugen  # noqa: E402
from smrcsp.ef import loese_ef  # noqa: E402


@pytest.fixture(scope="module")
def ic():
    return wirt.InstanzSMR.aus(erzeugen(3, 3, 6, 4, saat=7, K=2))


@pytest.fixture(scope="module")
def env():
    from sslp_wirte.modell import umgebung
    return umgebung(1)


def _zulaessig(ic):
    """Alle zulässigen ersten Stufen als (Vektor über x und z, erzwungene z)."""
    I = ic.roh
    xpos = {jt: i for i, jt in enumerate(ic.xidx)}
    zpos = {tk: ic.nx + i for i, tk in enumerate(ic.zidx)}
    for starts in itertools.product(*[list(I.fenster(j)) for j in range(I.nJ)]):
        v = np.zeros(ic.m)
        for j, t in enumerate(starts):
            v[xpos[(j, t)]] = 1.0
        zwang = np.zeros(ic.m, bool)
        for t in range(1, I.T0 + 1):
            for k in range(I.K):
                last = sum(I.r[j][k] for j in range(I.nJ) if starts[j] <= t <= starts[j] + I.p[j] - 1)
                zwang[zpos[(t, k)]] = last > I.R[k] + 1e-9
        yield v, zwang


def _alle_z(ic, v, zwang):
    frei = [i for i in range(ic.nx, ic.m) if not zwang[i]]
    for wahl in itertools.product((0.0, 1.0), repeat=len(frei)):
        w = v.copy()
        w[zwang] = 1.0
        w[frei] = wahl
        yield w


def test_lagrange_exakt(ic, env):
    rng = np.random.default_rng(3)
    for s in range(ic.S):
        sz = ic.szenario(s, env)
        Q = {}
        for _ in range(3):
            lam = rng.normal(0, 5, ic.m)
            e = sz.lagrange(lam, 1.0, 60)
            best = float("inf")
            for v, zwang in _zulaessig(ic):
                key = tuple(v[:ic.nx])
                if key not in Q:
                    Q[key] = sz.rekurs_exakt(v)
                for w in _alle_z(ic, v, zwang):
                    best = min(best, float(lam @ w) + Q[key])
            assert e.schranke <= best + 1e-6 * (1 + abs(best))
            assert e.wert == pytest.approx(best, rel=1e-4, abs=1e-6)


def test_benders_gueltig(ic, env):
    xs = [v for v, _ in _zulaessig(ic)]
    rng = np.random.default_rng(5)
    for s in range(ic.S):
        sz = ic.szenario(s, env)
        Q = [sz.rekurs_exakt(v) for v in xs]
        for _ in range(4):
            x0 = rng.random(ic.m)
            _, const, g = sz.benders(x0)
            for v, q in zip(xs, Q):
                assert q >= const + float(g @ v) - 1e-6 * (1 + abs(q))


def _cuts_gueltig(ic, env, datei: Path) -> int:
    c = np.load(datei)
    szen = [ic.szenario(s, env) for s in range(ic.S)]
    verletzt = 0
    for v, zwang in _zulaessig(ic):
        Q = np.array([sz.rekurs_exakt(v) for sz in szen])
        for s, a, b, rhs in zip(c["s"], c["a"], c["b"], c["rhs"]):
            lhs = a * Q[s] + float(b[:ic.nx] @ v[:ic.nx])
            for i in range(ic.nx, ic.m):
                lhs += b[i] if zwang[i] else min(0.0, b[i])
            verletzt += lhs < rhs - 1e-6 * (1 + abs(rhs))
    return verletzt


@pytest.mark.parametrize("verfahren", ["rls", "nlrb", "nlrb_ersatz"])
def test_cuts_gueltig_und_optimum(ic, env, tmp_path, verfahren):
    ef = loese_ef(ic.roh, 60)
    r = wirt.rls(ic, 60, ordner=tmp_path) if verfahren == "rls" else wirt.nlrb(
        ic, 60, ordner=tmp_path, null_ersatzskala=verfahren == "nlrb_ersatz")      # Weiche an: Rückfall-Variante
    assert r["n_cuts"] > 0
    assert _cuts_gueltig(ic, env, tmp_path / "cuts.npz") == 0
    assert r["wurzel_lb"] <= ef["ObjVal"] + 1e-6 * abs(ef["ObjVal"])
    assert r["bnc"]["optimal"]
    assert r["bnc"]["wert"] == pytest.approx(ef["ObjVal"], rel=2e-4)


def test_merkmale_und_adapter(ic, env):
    from sslp_wirte.problem import laden, merkmale_modul
    mm = merkmale_modul(ic)
    sz = ic.szenario(0, env)
    x = np.full(ic.m, 0.5)
    lp = mm.lp_bei(sz, x)
    X = mm.merkmale(ic, 0, x, 10.0, 1, lp, None, None, 0)
    assert X.shape == (ic.m, 26)
    assert np.all(np.isfinite(X))
    z = slice(ic.nx, ic.m)
    assert np.all(X[z, mm.NAMEN.index("a_best")] == -1.0)
    for spalte in ("a_erl", "a_bed", "b_last", "b_ueber", "b_bind", "b_erl"):
        assert np.all(X[z, mm.NAMEN.index(spalte)] == 0.0), spalte
    i2 = laden("smrcsp_5_5_10_10_k3_s1")
    assert i2.name == "smrcsp_5_5_10_10_k3_s1" and i2.m == i2.nx + len(i2.zidx)
