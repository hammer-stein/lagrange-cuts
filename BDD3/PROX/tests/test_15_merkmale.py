"""P0.5 Schritt 2: Merkmalsrezept (Grundansatz 6). Formen, Normierung, Äquivarianz und vor allem Gleichheit der
Merkmale aus den Ankerdateien (Training) mit den Merkmalen, die der Solver im selben Lauf sieht (Einsatz)."""
import dataclasses

import numpy as np
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.data import load_bodur, make_instance, make_synthetic
from bdd3_cfls.merkmale import (GRUPPEN, SPALTEN, Zustand, eingaben, gruppen, kandidaten, spalten,
                                zustaende_aus_lauf)
from bdd3_cfls.results import WIRTE, Config, ResourceProfile

ROOT = ResourceProfile("test_root", 120.0, 120.0, 0.0, True)


def _klein_echt():
    """cap101 mit 6 Szenarien aus dem Trainingsblock 2: echte Lagrange-Fortschritte in wenigen Sekunden.
    (Synthetische Kleinstinstanzen stagnieren am ersten Lagrange-Anker und prüfen die Historie nicht.)"""
    base, _ = load_bodur("cap101-b2")
    return make_instance("cap101-b2_S6", base.f, base.u, base.c, base.r_raw[:6])


def _zustand(inst, rng, k=3, voll=True):
    n = inst.n
    v = lambda: rng.normal(size=n)                                     # noqa: E731
    return Zustand(s=1, k=k, y=rng.uniform(size=n), y_master=rng.uniform(size=n), theta_s=40.0,
                   lam_hat=v(), lam_ref=v(), q_lp=55.0, last=rng.uniform(size=n), mu=rng.uniform(size=n),
                   z_sb=rng.integers(0, 2, n).astype(float), master_steigung=v() if voll else None,
                   rc_y=v() if voll else None, vorige_cut=v() if voll else None, vorige_prox=v() if voll else None,
                   z_summe=rng.integers(0, 4, n).astype(float), z_anzahl=4 if voll else 0)


def test_formen_und_spalten():
    inst = make_synthetic(n=6, m=8, S=4, seed=1)
    z = _zustand(inst, np.random.default_rng(0))
    gr = gruppen(inst, z)
    assert tuple(gr) == GRUPPEN
    for g in GRUPPEN:
        assert gr[g][0].shape == (inst.n, len(SPALTEN[g][0])) and gr[g][1].shape == (len(SPALTEN[g][1]),)
        assert np.all(np.isfinite(gr[g][0])) and np.all(np.isfinite(gr[g][1]))
    tok, glob = eingaben(inst, z)
    ts, gs = spalten()
    assert tok.shape == (inst.n, len(ts)) and glob.shape == (len(gs),)
    assert ts[:3] == ["F:lam_ref", "F:lam_hat", "F:y_anker"]              # F immer zuerst, mit y^k
    assert "G:log_n" in gs and not any(c.startswith("F:") for c in kandidaten())
    assert len(kandidaten()) == len(ts) + len(gs) - 3


def test_fehlende_historie_ergibt_null_und_marke():
    inst = make_synthetic(n=6, m=8, S=4, seed=1)
    gr = gruppen(inst, _zustand(inst, np.random.default_rng(0), voll=False))
    assert np.all(gr["H"][0][:, :3] == 0) and np.all(gr["H"][1] == 0)
    assert np.all(gr["M"][0] == 0) and gr["M"][1][1] == 0


def test_kostenskala_kuerzt_sich():
    """Alle Kosten (erste und zweite Stufe, Multiplikatoren, Werte) mal a: die Merkmale bleiben gleich
    (bis auf log Q in G)."""
    base = make_synthetic(n=6, m=8, S=4, seed=1)
    a = 7.5
    scaled = make_instance("x", base.f * a, base.u, base.c * a, base.r_raw)
    z = _zustand(base, np.random.default_rng(3))
    za = dataclasses.replace(z, theta_s=z.theta_s * a, lam_hat=z.lam_hat * a, lam_ref=z.lam_ref * a, q_lp=z.q_lp * a,
                             mu=z.mu * a, master_steigung=z.master_steigung * a, rc_y=z.rc_y * a,
                             vorige_cut=z.vorige_cut * a, vorige_prox=z.vorige_prox * a)
    g0, g1 = gruppen(base, z), gruppen(scaled, za)
    for g in GRUPPEN:
        assert np.allclose(g0[g][0], g1[g][0], rtol=1e-12, atol=1e-12), g
        if g != "G":
            assert np.allclose(g0[g][1], g1[g][1], rtol=1e-12, atol=1e-12), g
    assert np.isclose(g1["G"][1][0] - g0["G"][1][0], np.log10(a))


def test_aequivarianz():
    """Vertauschen der Variablen der ersten Stufe vertauscht die Tokens, globale Merkmale bleiben."""
    base = make_synthetic(n=6, m=8, S=4, seed=1)
    perm = np.random.default_rng(5).permutation(base.n)
    perm_inst = make_instance("p", base.f[perm], base.u[perm], base.c[perm], base.r_raw)
    z = _zustand(base, np.random.default_rng(4))
    zp = dataclasses.replace(z, **{k: getattr(z, k)[perm] for k in ("y", "y_master", "lam_hat", "lam_ref", "last",
                                                                      "mu", "z_sb", "master_steigung", "rc_y",
                                                                      "vorige_cut", "vorige_prox", "z_summe")})
    t0, g0 = eingaben(base, z)
    t1, g1 = eingaben(perm_inst, zp)
    assert np.allclose(t0[perm], t1, rtol=1e-12, atol=1e-12) and np.allclose(g0, g1, rtol=1e-12, atol=1e-12)


@pytest.mark.parametrize("wirt", ["pur", "warmstart", "allecuts"])
def test_gleichheit_training_und_einsatz(tmp_path, wirt):
    """Kern von Schritt 2: Merkmale aus den Ankerdateien = Merkmale, die der Solver im selben Lauf sieht."""
    inst = _klein_echt()
    cfg = Config.build("core", resource_profile=ROOT, e2=True, max_iterationen=3, **WIRTE[wirt])
    solver = BDD3Solver(inst, cfg, out_dir=tmp_path)
    solver.mitschnitt = True
    solver.run()
    online = solver.ws.verlauf.mitschnitt
    offline = zustaende_aus_lauf(solver.log.dir, inst, start=cfg.start)
    assert len(online) >= 2 * inst.S                                   # mehrere Lagrange-Anker
    assert [(a, s) for a, s, _ in online] == [(a, s) for a, s, _ in offline]
    for (aid, s, zo), (_, _, zf) in zip(online, offline):
        to, go = eingaben(inst, zo)
        tf, gf = eingaben(inst, zf)
        assert np.allclose(to, tf, rtol=1e-12, atol=1e-12), (aid, s)
        assert np.allclose(go, gf, rtol=1e-12, atol=1e-12), (aid, s)
    # Historie und Master werden wirklich benutzt (nicht nur Nullen verglichen)
    spaet = [z for a, s, z in online if z.k >= 2]
    assert spaet and all(z.vorige_prox is not None and z.vorige_cut is not None for z in spaet)
    assert any(z.master_steigung is not None for _, _, z in online)
    assert all(z.z_anzahl > 0 for _, _, z in online)
    if wirt == "warmstart":
        assert any(not np.allclose(z.lam_ref, z.lam_hat) for z in spaet)
    else:
        assert all(np.array_equal(z.lam_ref, z.lam_hat) for _, _, z in online)


def test_ohne_mitschnitt_unveraendert(tmp_path):
    """Der Mitschnitt ändert den Lauf nicht: gleiche Bahn mit und ohne."""
    inst = _klein_echt()
    cfg = Config.build("core", resource_profile=ROOT, e2=True, max_iterationen=3)
    a = BDD3Solver(inst, cfg).run()
    sb = BDD3Solver(inst, cfg)
    sb.mitschnitt = True
    b = sb.run()
    assert a["lb_root"] == b["lb_root"] and a["counters"]["milp_solves"] == b["counters"]["milp_solves"]
