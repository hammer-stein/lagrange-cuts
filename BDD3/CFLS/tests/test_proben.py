"""Wechselregel B (`netz_sslp.proben`): Reihenfolge und Budget der Proben, Uhr, Übergang zur Paper-Regel, Grenze."""
import math

import pytest

from cfls import paket_c  # noqa: F401  (setzt die Suchpfade)
from netz_sslp import proben as B

ZEITEN = {-1: 10.0, 0: 15.0, 1: 25.0, 2: 45.0, 3: 49.0, 4: 60.0, 5: 80.0}
STAENDE = {str(i): dict(zeit=t) for i, t in ZEITEN.items()}


def lauf(baum: dict, paper=5, limit=1e6):
    """`baum`: B&C-Zeit je Stand (fehlt = nie fertig); die Probe scheitert, wenn sie über dem Budget liegt."""
    def probe(i, b):
        t = baum.get(i, math.inf)
        return dict(optimal=t <= b, zeit=min(t, b))
    return B.ablauf(STAENDE, paper, limit, probe)


def test_reihenfolge_und_budget():
    r = lauf({})
    assert [(p["stand"], p["budget"]) for p in r["proben"]] == [(-1, 5.0), (1, 12.5), (4, 30.0)]     # 10, ≥ 20, ≥ 50
    assert r["ende"] == "paper" and r["stand"] == 5 and r["verbraucht"] == 47.5


def test_geloeste_probe_beendet():
    r = lauf({1: 12.0})
    assert r["ende"] == "probe" and r["gesamt"] == 5.0 + 25.0 + 12.0
    assert lauf({-1: 5.0})["gesamt"] == 15.0


def test_uhr_enthaelt_proben():
    r = lauf({}, limit=60.0)                               # 5 + 12,5 + 45 = 62,5 > 60 am Stand 2
    assert r["ende"] == "limit" and r["stand"] == 2 and r["gesamt"] == 60.0


def test_paper_stand_ohne_probe():
    r = lauf({4: 1.0}, paper=4)
    assert r["ende"] == "paper" and [p["stand"] for p in r["proben"]] == [-1, 1]


@pytest.mark.parametrize("zeit,limit,geloest", [(20.0, 1000.0, True), (20.0, 120.0, False)])
def test_als_ergebnis_paper(zeit, limit, geloest):
    k = dict(gesamt=80.0 + zeit, zeit=zeit, optimal=True, wert=1.0, schranke=1.0)
    e = dict(paper=5, zeitlimit=limit, kandidaten={"5": k})
    b = B.als_ergebnis(e, lauf({}, limit=limit))
    assert B.K.zeit(b, "paper") == (47.5 + 100.0 if geloest else limit)
