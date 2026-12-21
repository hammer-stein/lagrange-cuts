"""RLS-Wirt FMCND: Gültigkeit aller Masterzeilen und Optimum gegen die erweiterte Form."""
import itertools

import numpy as np
import pytest

from fmcnd.ef import loese_ef
from fmcnd.rls_wirt import InstanzF, rls, zustand

from test_wirt import klein


def _q(z, x):
    return [sz.rekurs_exakt(x) for sz in z.szen]


@pytest.mark.parametrize("saat", [1, 2, 3, 4])
def test_rls_cuts_gueltig_und_optimum(saat):
    I = klein(saat)
    ic = InstanzF.aus(I)
    out = rls(ic, zeit=120, ziel=1e-6, early=False)
    # Gültigkeit: alle Zeilen des Masters an allen 2^m Punkten nachrechnen (neuer Zustand, gleiche Cuts)
    z = zustand(ic)
    from sslp_wirte.cl import KonfigCL, rstr_lag
    rstr_lag(ic, KonfigCL(K=10, delta=0.5, zeitlimit=60, early=False), zustand=z)
    arten = {k[1] for k in z.master.cuts}
    for bits in itertools.product([0, 1], repeat=ic.m):
        x = np.array(bits, float)
        q = _q(z, x)
        for s, art, a, b, rhs in z.master.cuts:
            if not np.isfinite(q[s]):
                continue                                   # nur zulässige x müssen erfüllt bleiben
            lhs = a * q[s] + float(b @ x)
            assert lhs >= rhs - 1e-6 * (1 + abs(rhs)), (art, bits, lhs, rhs)
    assert 0 in arten
    ef = loese_ef(I, stark=False)
    assert ef["status"] == 2
    assert out["bnc"]["optimal"]
    assert abs(out["bnc"]["ub_exakt"] - ef["ObjVal"]) <= 1e-5 * ef["ObjVal"]
    assert out["wurzel_lb"] <= ef["ObjVal"] + 1e-6


def test_zulaessigkeits_cuts_treten_auf():
    """Mindestens eine Kleininstanz erzeugt Zulässigkeits-Cuts (sonst prüft der Test oben sie nicht)."""
    n = 0
    for saat in (1, 2, 3, 4):
        z = zustand(InstanzF.aus(klein(saat)))
        z.benders_level()
        n += z.n_zul
    assert n > 0


def test_rls_wurzel_r04():
    """Wurzel auf r04.1 über der LP-Schranke und unter dem EF-Optimum (24.443,46)."""
    ic = InstanzF.laden("r04.1-c0-s16")
    out = rls(ic, zeit=120, ziel=0.01)
    assert out["lp_schranke"] - 1e-6 <= out["wurzel_lb"] <= 24443.46 * (1 + 1e-6)
    assert out["bnc"]["ub_exakt"] >= 24443.46 * (1 - 1e-6)


def test_level_zeitablauf_nach_projektion(monkeypatch):
    from fmcnd import rls_wirt

    z = zustand(InstanzF.laden("r04.5-c0-s16"))
    projektion = z.master.projektion
    zeit = [0.0]

    def projiziere(x, niveau):
        punkt = projektion(x, niveau)
        zeit[0] = 2.0
        return punkt

    monkeypatch.setattr(rls_wirt, "time", type("Uhr", (), {"time": staticmethod(lambda: zeit[0])}))
    monkeypatch.setattr(z.master, "projektion", projiziere)
    erg = z.benders_level(zeitlimit=1.0)
    assert zeit[0] == 2.0
    assert z.master.md.ObjVal == pytest.approx(erg["lb"])


def test_fmcnd_merkmale_auch_bei_unzulaessigem_anker():
    ic = InstanzF.aus(klein(1))
    z = zustand(ic)
    mm = ic.merkmale_modul
    for x in (np.zeros(ic.m), np.ones(ic.m)):
        lp = mm.lp_bei(z.szen[0], x)
        f = mm.merkmale(ic, 0, x, 0.0, 1, lp, None, None, 0)
        assert f.shape == (ic.m, 26)
        assert np.isfinite(f).all()
