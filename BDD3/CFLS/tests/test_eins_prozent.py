"""Zeit bis 1 % Lücke (`netz_sslp.eins_prozent`): Protokoll lesen, gemeinsamer Bezug, Wurzel, Baum, Zensur."""
import json

import pytest

from cfls import paket_c  # noqa: F401  (setzt die Suchpfade)
from netz_sslp import eins_prozent as E

LOG = """Optimize a model with 5 rows
alter Versuch
    0     0  100.00000    0   19          - 99.50000      -     -    1s
Optimize a model with 5 rows
     0     0   96.00000    0   19          -   96.00000      -     -    1s
    15    17   98.40000   15    7          -   98.20000      -  95.7    5s
*   23     8              23     100.00000   98.90000  1.10%  82.0    9s
H   24     8                     100.00000   98.95000  1.05%  82.0   10s

Explored 24 nodes (4308 simplex iterations) in 12.41 seconds (4.65 work units)
Best objective 1.000000000000e+02, best bound 9.920000000000e+01, gap 0.8000%
"""


def auftrag(tmp, name, lbs, paper, wert, schranke, log=LOG, limit=100.0, baum=12.5):
    o = tmp / name
    o.mkdir()
    st = {str(i): dict(zeit=10.0 * (i + 1), n_cuts=i, lb=lb) for i, lb in enumerate(lbs)}
    k = dict(gesamt=st[str(paper)]["zeit"] + baum, wurzel=st[str(paper)]["zeit"], zeit=baum, optimal=True, wert=wert,
             schranke=schranke)
    (o / "ergebnis.json").write_text(json.dumps(dict(paper=paper, zeitlimit=limit, kandidaten={str(paper): k})))
    (o / "wurzel.json").write_text(json.dumps(dict(staende=st)))
    if log:
        (o / f"baum_{paper}.log").write_text(log)
    return o


def test_spur_nur_letzter_versuch(tmp_path):
    f = tmp_path / "b.log"
    f.write_text(LOG)
    assert E.baum_spur(f) == [(1.0, 96.0), (5.0, 98.2), (9.0, 98.9), (10.0, 98.95), (12.41, 99.2)]


def test_wurzel_baum_und_gemeinsamer_bezug(tmp_path):
    a = auftrag(tmp_path, "i__1", [90, 99.1, 99.5], 2, 100.4, 99.6)      # eigene UB schlechter, zählt nicht
    b = auftrag(tmp_path, "i__rls", [90, 95, 96], 2, 100.0, 99.2)
    r = E.auswerten({("i", "1"): a, ("i", "rls"): b})
    z = r["instanzen"]["i"]
    assert z["u"] == 100.0 and z["u_rest_pct"] == pytest.approx(0.4)
    assert (z["1"]["t1"], z["1"]["wo"], z["1"]["stand"]) == (20.0, "wurzel", 1)
    assert (z["rls"]["t1"], z["rls"]["wo"], z["rls"]["grob"]) == (pytest.approx(42.41), "baum", False)
    assert r["vergleiche"]["1/rls"]["siege"] == 1


def test_stand_nach_paper_zaehlt_nicht(tmp_path):
    a = auftrag(tmp_path, "i__1", [90, 95, 99.9], 1, 100.0, 99.2)
    assert E.t1(a, 100.0)["wo"] == "baum"


def test_nicht_erreicht_und_grob(tmp_path):
    a = auftrag(tmp_path, "i__1", [90], 0, 100.0, 98.0, log=LOG.replace("9.92", "9.80"))
    assert E.t1(a, 100.0) == dict(t1=100.0, erreicht=False, grob=False, wo=None)
    b = auftrag(tmp_path, "j__1", [90], 0, 100.0, 99.2, log=None)
    assert E.t1(b, 100.0) == dict(t1=22.5, erreicht=True, grob=True, wo="baum")


def test_negative_zielwerte(tmp_path):
    a = auftrag(tmp_path, "i__1", [-110, -100.9], 1, -100.0, -100.1)
    assert E.t1(a, -100.0)["t1"] == 20.0


def test_fehler_haelt_nicht_an(tmp_path, capsys):
    assert E.mitschreiben({("i", "rls"): tmp_path / "fehlt"}, tmp_path / "x.json") is None
    assert "nicht berechnet" in capsys.readouterr().out
