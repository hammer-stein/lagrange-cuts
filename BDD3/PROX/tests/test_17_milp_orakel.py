"""P0.5 Schritt 4: MILP-Orakel außerhalb des Solvers (Maß A, Nachtraining). Gleiche Höhen wie im Lauf, gültige
Cuts, Obergradient y - z*, Abbrüche durch das Zeitlimit gezählt, Pool = seriell."""
import numpy as np
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.data import load_bodur, make_instance
from bdd3_cfls.erfassung import lade_anker
from bdd3_cfls.milp_orakel import ZEITLIMIT, MilpOrakel
from bdd3_cfls.results import Config, ResourceProfile

ROOT = ResourceProfile("test_root", 120.0, 120.0, 0.0, True)


@pytest.fixture(scope="module")
def lauf(tmp_path_factory):
    base, _ = load_bodur("cap101-b2")
    inst = make_instance("cap101-b2_S6", base.f, base.u, base.c, base.r_raw[:6])
    sv = BDD3Solver(inst, Config.build("core", resource_profile=ROOT, e2=True, max_iterationen=2),
                    out_dir=tmp_path_factory.mktemp("lauf"))
    sv.run()
    zeilen = []                                   # (s, lam, y, hoehe, z, cx, q_belegt) aller Lagrange-Oracle-Solves
    for p in sorted((sv.log.dir / "anker").glob("*_LAGRANGE-*.npz")):
        _, a = lade_anker(p)
        for r in range(len(a["or_szenario"])):
            zeilen.append((int(a["or_szenario"][r]), a["or_lam"][r], a["y"], a["or_hoehe"][r], a["or_z"][r],
                           a["or_cx"][r], bool(a["or_q_belegt"][r])))
    return inst, zeilen


def _aufgaben(inst, zeilen):
    return (["x"] * len(zeilen), [z[0] for z in zeilen], np.array([z[1] for z in zeilen]),
            np.array([z[2] for z in zeilen]))


def test_gleiche_hoehe_wie_im_lauf(lauf):
    inst, zeilen = lauf
    assert len(zeilen) >= 12
    with MilpOrakel({"x": inst}) as orakel:
        e = orakel.hoehen(*_aufgaben(inst, zeilen))
    assert np.allclose(e.hoehe, [z[3] for z in zeilen], rtol=1e-7, atol=1e-6)
    assert not e.abgebrochen.any() and orakel.abbrueche == 0 and orakel.loesungen == len(zeilen)


def test_cuts_gueltig_und_obergradient(lauf):
    """Zufällige lambda: (1) Cut L + lambda^T z <= Q_s(z) an allen belegten Punkten des Szenarios,
    (2) Konkavität: h(lambda + d) <= h(lambda) + (y - z*)^T d."""
    inst, zeilen = lauf
    rng = np.random.default_rng(0)
    punkte = {}
    for s, lam, y, h, z, cx, beleg in zeilen:
        if beleg:
            punkte.setdefault(s, []).append((z.astype(float), cx))
    ss = sorted(punkte)[:3]
    y = zeilen[0][2]
    lams = np.array([zeilen[0][1] + rng.normal(scale=5.0, size=inst.n) for _ in ss])
    d = rng.normal(scale=2.0, size=lams.shape)
    with MilpOrakel({"x": inst}) as orakel:
        e0 = orakel.hoehen(["x"] * len(ss), ss, lams, np.tile(y, (len(ss), 1)))
        e1 = orakel.hoehen(["x"] * len(ss), ss, lams + d, np.tile(y, (len(ss), 1)))
    g = e0.gradient(np.tile(y, (len(ss), 1)))
    for k, s in enumerate(ss):
        L = e0.hoehe[k] - lams[k] @ y
        for z, q in punkte[s]:
            assert L + lams[k] @ z <= q + 1e-6 * max(1.0, abs(q))
        assert e1.hoehe[k] <= e0.hoehe[k] + g[k] @ d[k] + 1e-6 * max(1.0, abs(e0.hoehe[k]))


def test_abbruch_wird_gezaehlt(lauf):
    inst, zeilen = lauf
    with MilpOrakel({"x": inst}, zeitlimit=0.0) as orakel:
        e = orakel.hoehen(*_aufgaben(inst, zeilen[:5]))
    assert e.abgebrochen.all() and orakel.abbrueche == 5
    exakt = np.array([z[3] for z in zeilen[:5]])
    ok = np.isfinite(e.hoehe)
    assert np.all(e.hoehe[ok] <= exakt[ok] + 1e-6)          # Schranke bleibt gültig (höchstens zu niedrig)


def test_pool_gleich_seriell(lauf):
    """Gleiche Höhen und gleiche z* unabhängig von der Prozesszahl (Reproduzierbarkeit des Trainings)."""
    inst, zeilen = lauf
    auf = _aufgaben(inst, zeilen[:24])
    with MilpOrakel({"x": inst}) as a:
        e1 = a.hoehen(*auf)
    with MilpOrakel({"x": inst}, prozesse=2) as b:
        e2 = b.hoehen(*auf)
    assert np.allclose(e1.hoehe, e2.hoehe, rtol=1e-9, atol=1e-9) and np.array_equal(e1.z, e2.z)


def test_zeitlimit_konvention():
    assert ZEITLIMIT == 60.0


def test_gemischte_groessen():
    """Aufgaben mit n = 25 und n = 50 in einem Aufruf: gleich wie getrennt, z* aufgefüllt, Gradient dort 0."""
    a = load_bodur("cap101-b2")[0]
    b = load_bodur("cap111-b2")[0]
    ia = make_instance("a", a.f, a.u, a.c, a.r_raw[:3])
    ib = make_instance("b", b.f, b.u, b.c, b.r_raw[:3])
    rng = np.random.default_rng(0)
    la, lb = rng.normal(size=25) * 50, rng.normal(size=50) * 50
    ya, yb = rng.random(25), rng.random(50)
    with MilpOrakel({"a": ia, "b": ib}) as o:
        e = o.hoehen(["a", "b"], [0, 1], [la, lb], [ya, yb])
        ea = o.hoehen(["a"], [0], [la], [ya])
        eb = o.hoehen(["b"], [1], [lb], [yb])
    assert np.allclose(e.hoehe, [ea.hoehe[0], eb.hoehe[0]]) and e.z.shape == (2, 50) and e.geloest.all()
    g = e.gradient([ya, yb])
    assert np.all(g[0, 25:] == 0) and np.allclose(g[0, :25], ya - ea.z[0]) and np.allclose(g[1], yb - eb.z[0])
