"""S3a: NLrb (Reihungs-Wirt, `reihung/wirt.py`) auf dem CFL-S-Kern über den Problem-Adapter (`sslp_wirte.problem`).

- gleicher Pfad wie RLS bis zur ersten Vorschlagsentscheidung: gleiche LP-Schranke, gleiche Startrunde (Benders-Cuts);
- NLrb mit Orakel-Vorschlag (σ = 0) läuft, und alle Zeilen des Masters sind gültig (θ_s ≤ Q_s(x) an allen zulässigen
  binären Punkten);
- Merkmale Kern A–D: m × 26, endlich, gleiche Spaltennamen wie SSLP; Netz-Vorschlag-Klasse lässt sich ohne
  SSLP-Graph bauen.
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

CFLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CFLS))

from cfls import wirt  # noqa: E402

NAME = "synthetic:5,6,3,0"


def _punkte(ic):
    I = ic.roh
    for bits in itertools.product((0, 1), repeat=ic.m):
        x = np.asarray(bits, float)
        if float(np.asarray(I.u) @ x) >= float(I.D_max) - 1e-9:
            yield x


def _konfig(zeit=60.0, **kw):
    from reihung.wirt import KonfigR
    return KonfigR(zeitlimit=zeit, reihung=True, suche="zentriert", beta=0.34, orakel_sigma=0.0, orakel_pool=1,
                   orakel_budget=30.0, **kw)


def test_pfad_wie_rls_bis_zum_vorschlag():
    from sslp_wirte.benders import Zustand
    ic = wirt.InstanzCFLS.laden(NAME)
    z1 = Zustand.aufbauen(ic)                     # über den Adapter
    z2 = wirt.zustand(ic)
    assert len(z1.master.cuts) == len(z2.master.cuts)
    for c1, c2 in zip(z1.master.cuts, z2.master.cuts):          # Startrunde bitgleich
        assert c1[:3] == c2[:3] and np.array_equal(c1[3], c2[3]) and c1[4] == c2[4]
    z1.benders_level(tol=1e-6)
    z2.benders_level(tol=1e-6)
    assert abs(z1.master.md.ObjVal - z2.master.md.ObjVal) <= 1e-9 * max(1.0, abs(z2.master.md.ObjVal))


@pytest.mark.parametrize("ersatz", [False, True])          # True: skalenfreie Suche (29.12.2026) wie im Paket C
def test_nlrb_orakel_cuts_gueltig(tmp_path, ersatz):
    from reihung.orakel_r import OrakelR
    from reihung.wirt import reihung_lag
    ic = wirt.InstanzCFLS.laden(NAME)
    orakel = OrakelR(NAME, pool=1, budget=30.0, ersatz=ersatz)
    try:
        erg = reihung_lag(ic, _konfig(), orakel, ausgabe=tmp_path / "ergebnis")
    finally:
        orakel.ex.shutdown()
    assert erg["lb"] >= erg["lp_schranke"] - 1e-6
    # alle Zeilen des Masters nachprüfen: Lauf noch einmal, den Zustand über den Haken an Zustand.aufbauen greifen
    from sslp_wirte import benders
    gebaut = []
    alt = benders.Zustand.aufbauen.__func__

    def mitschreiben(cls, *a, **k):
        z = alt(cls, *a, **k)
        gebaut.append(z)
        return z
    benders.Zustand.aufbauen = classmethod(mitschreiben)
    orakel = OrakelR(NAME, pool=1, budget=30.0, ersatz=ersatz)
    try:
        reihung_lag(ic, _konfig(), orakel)
    finally:
        orakel.ex.shutdown()
        benders.Zustand.aufbauen = classmethod(alt)
    z = gebaut[0]
    lagrange = [c for c in z.master.cuts if c[1] == 1]
    assert lagrange, "NLrb hat keinen Lagrange-Cut erzeugt"
    q = {}
    for x in _punkte(ic):
        for s in range(ic.S):
            q[(s, tuple(x))] = z.szen[s].rekurs_exakt(x)
    for s, art, a, b, rhs in z.master.cuts:          # Zeile a·θ_s + bᵀx ≥ rhs muss bei θ_s = Q_s(x) gelten
        for x in _punkte(ic):
            lhs = float(a) * q[(s, tuple(x))] + float(np.asarray(b, float) @ x)
            assert lhs >= float(rhs) - 1e-6 * max(1.0, abs(float(rhs))), (s, art, x, lhs, rhs)


def test_merkmale_form():
    from netz_sslp.ridge_merkmale import NAMEN as SSLP_NAMEN
    from cfls import merkmale as M
    from sslp_wirte.problem import merkmale_modul, szenario
    ic = wirt.InstanzCFLS.laden(NAME)
    assert merkmale_modul(ic) is M and M.NAMEN == SSLP_NAMEN
    z = wirt.zustand(ic)
    z.benders_level(tol=1e-6)
    x, th = z.master.werte()
    sz = szenario(ic, 0, z.env)
    lp = M.lp_bei(sz, x)
    X = M.merkmale(ic, 0, x, float(th[0]), 1, lp, None, None, 0)
    assert X.shape == (ic.m, 26) and np.all(np.isfinite(X))
    assert np.all(lp.ueber >= -1e-6) and np.all(lp.last >= -1e-9)


def test_netz_vorschlag_ohne_graph():
    import netz_sslp.netz13_online as O
    assert "if art == \"gnn\"" in Path(O.__file__).read_text(encoding="utf-8")
