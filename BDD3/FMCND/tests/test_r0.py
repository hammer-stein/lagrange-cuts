import numpy as np
import pytest

from fmcnd.daten import deterministisch, laden
from fmcnd.ef import loese_ef

NETZE = {"r04": (10, 60, 10), "r05": (10, 60, 25), "r06": (10, 60, 50), "r07": (10, 82, 10),
         "r08": (10, 83, 25), "r09": (10, 83, 50), "r10": (20, 120, 40)}


@pytest.mark.parametrize("netz", sorted(NETZE))
@pytest.mark.parametrize("v", [1, 3, 5, 7, 9])
def test_laden(netz, v):
    I = laden(netz, v, "0.2", 16)
    n, a, k = NETZE[netz]
    assert (I.n_knoten, I.A, I.K, I.S) == (n, a, k, 16)
    assert (I.kapazitaet > 0).all() and (I.d >= 0).all()


def test_szenarien_alle_dateien():
    for c in ["0", "0.2", "0.4", "0.6", "0.8"]:
        for s in [16, 32, 64]:
            I = laden("r04", 1, c, s)
            assert I.S == s and np.isclose(I.p.sum(), 1)


def test_ef_klein_starke_ungleichungen_gleiches_optimum():
    I = laden("r04", 1, "0", 16)
    a = loese_ef(I, zeit=300, stark=True)
    b = loese_ef(I, zeit=300, stark=False)
    assert a["status"] == 2 and b["status"] == 2
    assert abs(a["ObjVal"] - b["ObjVal"]) <= 1e-3 * a["ObjVal"]
    lp_s = loese_ef(I, stark=True, relax=True)["ObjVal"]
    lp_o = loese_ef(I, stark=False, relax=True)["ObjVal"]
    assert lp_o <= lp_s + 1e-6 and lp_s <= a["ObjVal"] + 1e-6
