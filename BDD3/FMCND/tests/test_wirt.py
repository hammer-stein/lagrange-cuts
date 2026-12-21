import itertools

import numpy as np
import pytest

from fmcnd.algorithmus import BDD3, Konfig
from fmcnd.daten import Instanz, laden
from fmcnd.ef import loese_ef
from fmcnd.modell import Szenariomodell, loese_lp, umgebung


def klein(saat: int, S: int = 3) -> Instanz:
    rng = np.random.default_rng(saat)
    kanten = [(0, 1), (1, 3), (0, 2), (2, 3), (1, 2), (2, 1), (0, 3)]
    A = len(kanten)
    fuss = np.array([a for a, _ in kanten]); kopf = np.array([b for _, b in kanten])
    K = 2
    return Instanz(name=f"klein{saat}", n_knoten=4, fuss=fuss, kopf=kopf,
                   flusskosten=rng.integers(1, 10, A).astype(float),
                   kapazitaet=rng.integers(5, 15, A).astype(float),
                   fixkosten=rng.integers(20, 80, A).astype(float),
                   ursprung=np.array([0, 1]), ziel=np.array([3, 3]), nachfrage_det=np.array([5.0, 4.0]),
                   p=np.full(S, 1 / S), d=rng.integers(2, 9, (S, K)).astype(float))


def q_tabelle(I):
    env = umgebung()
    lp, feas = Szenariomodell(I, env, "lp"), Szenariomodell(I, env, "feas")
    tab = {}
    for bits in itertools.product([0, 1], repeat=I.A):
        y = np.array(bits, float)
        tab[bits] = [loese_lp(lp, feas, s, y, 60).wert if loese_lp(lp, feas, s, y, 60).zulaessig else None
                     for s in range(I.S)]
    return tab


@pytest.mark.parametrize("saat", [1, 2, 3])
def test_cuts_gueltig_und_optimum(saat):
    I = klein(saat)
    alg = BDD3(I, Konfig(zeit_wurzel=120, zeit_gesamt=240, ziel_gap=1e-6, mip_gap=0.0))
    out = alg.laufe()
    tab = q_tabelle(I)
    for c in alg.master.cuts:
        for bits, qs in tab.items():
            y = np.array(bits, float)
            if c.zulaessigkeit:
                if qs[c.s] is not None:
                    assert c.wert(y) <= 1e-6, (c.art, bits)
            elif qs[c.s] is not None:
                assert c.wert(y) <= qs[c.s] + 1e-6 * (1 + abs(qs[c.s])), (c.art, bits, c.wert(y), qs[c.s])
    ef = loese_ef(I, stark=False)
    assert ef["status"] == 2
    assert abs(out["ende"]["UB"] - ef["ObjVal"]) <= 1e-5 * ef["ObjVal"]
    assert out["ende"]["LB"] <= ef["ObjVal"] + 1e-6
    assert {c.art for c in alg.master.cuts} >= {"LP"}


def test_lp_zertifikat_r04():
    I = laden("r04", 5, "0", 16)
    env = umgebung()
    lp, feas = Szenariomodell(I, env, "lp"), Szenariomodell(I, env, "feas")
    rng = np.random.default_rng(0)
    for s in range(3):
        y = rng.uniform(0.3, 1.0, I.A)
        r = loese_lp(lp, feas, s, y, 60)
        assert r.zulaessig and r.abweichung <= 1e-6 * (1 + abs(r.wert))
        y0 = np.zeros(I.A)
        r0 = loese_lp(lp, feas, s, y0, 60)
        assert not r0.zulaessig and r0.L is not None and r0.L + r0.lam @ y0 > 0
