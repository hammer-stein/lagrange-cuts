"""P0.5 Schritt 3: Aufteilung (Folds, innere Aufteilungen, Blöcke) und Datensatz aus den Ankerdateien."""
import numpy as np
import pytest

from bdd3_cfls import aufteilung as au
from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.beispiele import (auswahl_spalten, beispiele_aus_lauf, gewichte, laden, master_zielwert,
                                 speichern)
from bdd3_cfls.data import ALL_INSTANCES, load_bodur, make_instance
from bdd3_cfls.merkmale import eingaben, spalten, zustaende_aus_lauf
from bdd3_cfls.results import Config, ResourceProfile

ROOT = ResourceProfile("test_root", 120.0, 120.0, 0.0, True)


def test_folds_lateinisches_quadrat():
    alle = [i for f in range(4) for i in au.zurueckgehalten(f)]
    assert sorted(alle) == sorted(ALL_INSTANCES)                       # jede Instanz genau einmal Test
    for f in range(4):
        zur = au.zurueckgehalten(f)
        assert sorted(i[:5] for i in zur) == list(au.KLASSEN)          # je Klasse eine
        assert sorted(i[5] for i in zur) == ["1", "2", "3", "4"]       # je Index eine
        assert len(au.training(f)) == 12 and not set(zur) & set(au.training(f))
    assert au.zurueckgehalten(0) == ["cap101", "cap112", "cap123", "cap134"]


@pytest.mark.parametrize("fold", range(4))
def test_innere_aufteilungen(fold):
    inn = au.innere(fold)
    assert len(inn) == 3
    val = [v for i in inn for v in i["validierung"]]
    assert sorted(val) == sorted(au.training(fold))                    # jede Trainingsinstanz genau einmal
    for i in inn:
        assert len(i["training"]) == 8 and len(i["validierung"]) == 4
        assert sorted(v[:5] for v in i["validierung"]) == list(au.KLASSEN)
        assert not set(i["validierung"]) & set(au.zurueckgehalten(fold))
        assert not set(i["training"]) & (set(i["validierung"]) | set(au.zurueckgehalten(fold)))


def test_bloecke_und_sperre():
    assert au.namen(["cap101"], (1, 2)) == ["cap101", "cap101-b2"]
    belegt = [b for v in au.BLOECKE.values() for b in v]
    assert sorted(belegt) == list(range(1, 21))                        # jeder Block genau einem Zweck
    au.pruefe_kein_testblock(au.namen(au.training(0), au.BLOECKE["training"]) + au.namen(["cap101"], (5,)))
    for b in (1, 6, 20):
        with pytest.raises(ValueError):
            au.pruefe_kein_testblock(au.namen(["cap102"], (b,)))


def test_gewichte_je_instanz_eins():
    namen = ["cap102-b2", "cap102-b3", "cap102-b4", "cap103-b2"]
    anzahl = [10, 20, 5, 7]
    w = gewichte(namen, anzahl)
    assert np.isclose(sum(wi * n for wi, n in zip(w[:3], anzahl[:3])), 1.0)
    assert np.isclose(w[3] * 7, 1.0)
    assert np.isclose(w[0] * 10, w[1] * 20)                            # Blöcke zu gleichen Teilen


@pytest.fixture(scope="module")
def lauf(tmp_path_factory):
    base, _ = load_bodur("cap101-b2")
    inst = make_instance("cap101-b2_S6", base.f, base.u, base.c, base.r_raw[:6])
    out = tmp_path_factory.mktemp("lauf")
    sv = BDD3Solver(inst, Config.build("core", resource_profile=ROOT, e2=True, max_iterationen=3), out_dir=out)
    sv.run()
    return inst, sv.log.dir


def test_datensatz_aus_lauf(lauf, tmp_path):
    inst, run_dir = lauf
    b = beispiele_aus_lauf(run_dir, inst)
    zust = zustaende_aus_lauf(run_dir, inst)
    eingefuegt = dict(zip(b["anker_ord"], b["anker_eingefuegt"]))
    assert b["xs"].shape[0] > 0 and all(eingefuegt[o] for o in b["ord"])       # Datenregel
    ok = {(int(o), int(s)) for o, s in zip(b["ord"], b["s"])}
    assert len(ok) == len(b["s"])
    # Merkmale = merkmale.eingaben des Zustands (Training sieht dieselben Eingaben wie der Solver, Schritt 2)
    by_key = {(a, s): z for a, s, z in zust}
    for e in range(len(b["s"])):
        z = by_key[(f"LAGRANGE-{b['k'][e]}", int(b["s"][e]))]
        tok, glob = eingaben(inst, z)
        assert np.allclose(b["xs"][e], tok, rtol=1e-6, atol=1e-6) and np.allclose(b["xg"][e], glob, rtol=1e-6, atol=1e-6)
        assert np.array_equal(b["lam_ref"][e], z.lam_ref)
    assert np.all(np.isfinite(b["label"])) and np.all(np.isfinite(b["hoehe_wirt"]))
    # Spaltenauswahl
    tok, glob = auswahl_spalten(b["meta"], ("L:auslastung", "G:log_q"))
    assert [b["meta"]["spalten_token"][i] for i in tok] == ["F:lam_ref", "F:lam_hat", "F:y_anker", "L:auslastung"]
    assert [b["meta"]["spalten_global"][i] for i in glob] == ["G:log_q"]
    with pytest.raises(ValueError):
        auswahl_spalten(b["meta"], ("Q",))                                 # ganze Gruppen gibt es nicht mehr
    # Speichern und Laden
    c = laden(speichern(b, tmp_path / "x.npz"))
    assert c["meta"] == b["meta"] and all(np.array_equal(c[k], b[k]) for k in b if k != "meta")


def test_fester_master_rekonstruiert(lauf):
    """Der aus den gespeicherten Cuts neu gebaute Master hat den protokollierten Zielwert (Grundlage für Ziel c)."""
    inst, run_dir = lauf
    b = beispiele_aus_lauf(run_dir, inst)
    assert len(b["anker_ord"]) >= 2
    for i in range(len(b["anker_ord"])):
        assert np.isclose(master_zielwert(inst, b, i), b["anker_master_obj"][i], rtol=1e-7, atol=1e-6)
