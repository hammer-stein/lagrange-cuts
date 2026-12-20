"""Regeln des WS08-Pakets (smrcsp/paket.py) auf künstlichen Ergebnissen: jede Entscheidungszeile einmal."""
import json
import math

import pytest

from smrcsp import paket as P


def _konf(tmp_path, **kw):
    k = P.Konf(basis=tmp_path)
    for a, b in kw.items():
        setattr(k, a, b)
    return k


def _job(suite_dir, saat, name, v, erg, ok=True):
    j = suite_dir / "jobs" / f"s{saat:04d}__{name}__{v}"
    j.mkdir(parents=True, exist_ok=True)
    (j / "auftrag.json").write_text("{}")
    (j / "status.json").write_text(json.dumps({"ok": ok}))
    if erg is not None:
        (j / "ergebnis.json").write_text(json.dumps(erg))


def _opt(obj, t, nodes=10):
    return {"status": 2, "ObjVal": obj, "ObjBnd": obj, "TotalTime": t, "Nodes": nodes}


def _offen(obj, lb, t, nodes=10):
    return {"status": 9, "ObjVal": obj, "ObjBnd": lb, "TotalTime": t, "Nodes": nodes}


def test_geloest_und_zeit():
    assert P.geloest(_opt(1, 5), 60)
    assert not P.geloest(_offen(2, 1, 60), 60)
    cl = {"ObjVal": 100.0, "ObjBnd": 99.995, "TotalTime": 10}          # C&L-Arm ohne Status, Lücke 0,005 %
    assert P.geloest(cl, 60)
    assert not P.geloest({"ObjVal": 100.0, "ObjBnd": 99.0, "TotalTime": 10}, 60)
    assert P.zeit_von(None, 60) == 60 and P.zeit_von(_offen(2, 1, 61), 60) == 60 and P.zeit_von(_opt(1, 5), 60) == 5
    assert abs(P.sgm([0, 0]) - 0) < 1e-12 and abs(P.sgm([10, 10]) - 10) < 1e-12


@pytest.mark.parametrize("ziel_K, faktor", [(3, 1.0), (1, None)])
def test_s1a_k_regel(tmp_path, ziel_K, faktor):
    """K = 3 bleibt, wenn es Tab. 2 trifft; trifft nur K = 1, wird K = 1 gewählt."""
    k = _konf(tmp_path, s1_saaten=[1, 2, 3], klassen=list(P.KLASSEN), k_werte=(1, 3))
    d = tmp_path / "s1a"
    for kl in P.KLASSEN_N10:
        for K in (1, 3):
            for s in (1, 2, 3):
                tab = P.TAB2[kl][0]
                obj = tab if K == ziel_K else 2 * tab
                _job(d, s, P.iname(kl, K, s), "ef", _opt(obj, 1))
    u = P.s1a_auswerten(k)
    assert u["K"] == ziel_K


def test_s1a_zu_wenig_geloest(tmp_path):
    """K mit < 80 % gelösten Instanzen zählt nicht; K = 3 nicht auswertbar → bestes auswertbares K."""
    k = _konf(tmp_path, s1_saaten=[1, 2, 3, 4, 5], k_werte=(1, 3))
    d = tmp_path / "s1a"
    for kl in P.KLASSEN_N10:
        for s in range(1, 6):
            _job(d, s, P.iname(kl, 1, s), "ef", _opt(1.5 * P.TAB2[kl][0], 1))
            erg = _opt(P.TAB2[kl][0], 1) if s == 1 else _offen(1e3, 1, 600)
            _job(d, s, P.iname(kl, 3, s), "ef", erg)
    u = P.s1a_auswerten(k)
    assert u["K"] == 1 and math.isinf(float(u["d"]["3"]))


def _s1b_fuellen(d, k, K, r_knoten, r_zeit=1.0):
    for kl in k.klassen:
        for s in k.s1_saaten:
            n = P.iname(kl, K, s)
            for v in P.VERF_S1B:
                t, kn = 50.0, 1000
                if v == "dx-R-muster":
                    t, kn = r_zeit, r_knoten
                if v == "dx-SB-muster":
                    kn = r_knoten
                _job(d, s, n, v, _opt(100.0, t, kn))


def test_s1b_muster_getroffen_und_nicht(tmp_path):
    k = _konf(tmp_path, s1_saaten=[1, 2], klassen=list(P.KLASSEN))
    _s1b_fuellen(tmp_path / "s1b", k, 3, r_knoten=1)
    u = P.s1b_auswerten(k, 3)
    assert u["urteil"] == "ok" and u["muster"] == "getroffen"
    k2 = _konf(tmp_path / "b", s1_saaten=[1, 2], klassen=list(P.KLASSEN))
    _s1b_fuellen(tmp_path / "b" / "s1b", k2, 3, r_knoten=500)        # (b) verfehlt
    u2 = P.s1b_auswerten(k2, 3)
    assert u2["muster"] == "nicht_getroffen" and u2["urteil"] == "ok"


def test_s1b_falsches_optimum_haelt(tmp_path):
    k = _konf(tmp_path, s1_saaten=[1], klassen=[(5, 5, 10, 10)])
    d = tmp_path / "s1b"
    n = P.iname((5, 5, 10, 10), 3, 1)
    for v in P.VERF_S1B:
        _job(d, 1, n, v, _opt(100.0 if v != "lbc" else 101.0, 5))
    u = P.s1b_auswerten(k, 3)
    assert u["urteil"] == "halt_fehler" and u["fehler"]


@pytest.mark.parametrize("t_rls, t_bbc, t_ef, gate", [
    (500, 3600, 3600, "bestanden"), (500, 600, 3600, "halt_bbc"), (500, 3600, 400, "halt_ef")])
def test_s1g_gate(tmp_path, t_rls, t_bbc, t_ef, gate):
    k = _konf(tmp_path, s1g_saaten=[1, 2, 3], g_klassen=[(10, 10, 10, 100), (10, 20, 10, 100)])
    d = tmp_path / "s1g"
    for kl, faktor in zip(k.g_klassen, (0.1, 1.0)):       # erste Klasse zu leicht (RLS 50 s), zweite im Band
        for s in k.s1g_saaten:
            n = P.iname(kl, 3, s)
            zeiten = {"lbc": t_rls * faktor, "bbc": t_bbc, "ef": t_ef, "dx-L-muster": 3600, "dx-SB-muster": 3600}
            for v, t in zeiten.items():
                erg = ({"ObjVal": 100.0, "ObjBnd": 100.0, "TotalTime": t} if v in ("lbc", "bbc")
                       else (_opt(100.0, t) if t < 3600 else _offen(110.0, 50.0, 3600)))
                _job(d, s, n, v, erg)
    u = P.s1g_auswerten(k, 3)
    assert u["klasse"] == [10, 20, 10, 100] and u["gate"] == gate
    assert u["urteil"] == ("ok" if gate == "bestanden" else gate)


def test_s1g_ohne_band_naechste(tmp_path):
    k = _konf(tmp_path, s1g_saaten=[1], g_klassen=[(10, 10, 10, 100), (10, 20, 10, 100)])
    d = tmp_path / "s1g"
    for kl, t in zip(k.g_klassen, (20, 200)):
        n = P.iname(kl, 3, 1)
        for v in P.VERF_S1G:
            tt = t if v == "lbc" else 3600
            _job(d, 1, n, v, {"ObjVal": 1.0, "ObjBnd": 1.0, "TotalTime": tt} if v in ("lbc", "bbc")
                 else _offen(2.0, 1.0, 3600))
    assert P.s1g_auswerten(k, 3)["klasse"] == [10, 20, 10, 100]


@pytest.mark.parametrize("faktor_k5, siege_alle, wahl, urteil", [
    (1.0, True, "lbc", "zusatz"),          # alle gleich: knapp → Zusatzrunde, Standard
    (0.5, True, "lbc-K5-d0.5", "ok"),      # K5 halb so schnell auf allen → gewinnt
    (0.5, False, "lbc", "ok")])            # K5 im Mittel schneller, aber nur auf 6/12 → Standard bleibt
def test_s2_regel(tmp_path, faktor_k5, siege_alle, wahl, urteil):
    saaten = list(range(2001, 2013))
    k = _konf(tmp_path, s2_saaten=saaten)
    kl = (10, 20, 10, 100)
    d = tmp_path / "s2"
    for i, s in enumerate(saaten):
        n = P.iname(kl, 3, s)
        for v in P.RLS_KANDIDATEN:
            t = 100.0 if v != "lbc" else 100.0
            if v == "lbc-K20-d0.5":
                t = 300.0
            if v == "lbc-K10-d0.2":
                t = 200.0
            if v == "lbc-K5-d0.5":
                t = 100.0 * faktor_k5 if (siege_alle or i % 2 == 0) else 150.0
            _job(d, s, n, v, {"ObjVal": 50.0, "ObjBnd": 50.0, "TotalTime": t})
        _job(d, s, n, "ef", _opt(50.0, 3000))
    u = P.s2_auswerten(k, kl, 3, zusatz=False)
    assert u["rls"] == wahl and u["urteil"] == urteil


def test_naechste_und_stand(tmp_path):
    k = _konf(tmp_path)
    assert "S0" in P.naechste({})
    st = {s: {"urteil": "ok"} for s in P.STUFEN}
    assert P.naechste(st).startswith("HALT: Teil 1 fertig")
    st["s1g"] = {"urteil": "halt_ef", "kurz": "x"}
    assert P.naechste(st).startswith("HALT nach S1G")
    P.stand_setzen(k, "s0", {"urteil": "ok", "kurz": "P = 4"})
    assert "S0 | ok" in (tmp_path / "STAND.md").read_text()


def test_lbc_parameter():
    from smrcsp.auftrag import LBC, lbc_parameter
    assert lbc_parameter("lbc") == LBC
    kw = lbc_parameter("lbc-K20-d0.5")
    assert kw["maxNum"] == 20 and kw["gapTolCoef"] == 0.5 and kw["earlyTmn"] is True
    with pytest.raises(ValueError):
        lbc_parameter("lbc-X1")


def test_s1g_zensierte_klasse_nicht_gewaehlt(tmp_path):
    """RLS löst eine Klasse nicht (Median = Grenze, nah am Band): gewählt wird die gelöste, nicht die zensierte."""
    k = _konf(tmp_path, s1g_saaten=[1, 2], g_klassen=[(10, 10, 10, 100), (10, 20, 10, 100)])
    d = tmp_path / "s1g"
    for kl, t in zip(k.g_klassen, (3600, 100)):
        for s in k.s1g_saaten:
            n = P.iname(kl, 3, s)
            for v in P.VERF_S1G:
                if v == "lbc":
                    erg = ({"ObjVal": 1.0, "ObjBnd": 0.5, "TotalTime": 3600} if t == 3600
                           else {"ObjVal": 1.0, "ObjBnd": 1.0, "TotalTime": t})
                else:
                    erg = _offen(2.0, 1.0, 3600)
                _job(d, s, n, v, erg)
    u = P.s1g_auswerten(k, 3)
    assert u["klasse"] == [10, 20, 10, 100]


def test_s1g_rls_loest_nirgends(tmp_path):
    k = _konf(tmp_path, s1g_saaten=[1], g_klassen=[(10, 10, 10, 100)])
    d = tmp_path / "s1g"
    n = P.iname((10, 10, 10, 100), 3, 1)
    for v in P.VERF_S1G:
        _job(d, 1, n, v, {"ObjVal": 1.0, "ObjBnd": 0.5, "TotalTime": 3600} if v in ("lbc", "bbc")
             else _offen(2.0, 1.0, 3600))
    u = P.s1g_auswerten(k, 3)
    assert u["klasse"] is None and u["urteil"] == "halt_daten"


def test_s1g_fehlende_ef_saat_verhindert_freigabe(tmp_path):
    kl = (10, 10, 10, 100)
    k = _konf(tmp_path, s1g_saaten=[1, 2], g_klassen=[kl])
    for s in k.s1g_saaten:
        n = P.iname(kl, 3, s)
        _job(tmp_path / "s1g", s, n, "lbc", _opt(100, 500))
        _job(tmp_path / "s1g", s, n, "bbc", _opt(100, 1500))
    _job(tmp_path / "s1g", 1, P.iname(kl, 3, 1), "ef", _opt(100, 1500))
    assert P.s1g_auswerten(k, 3)["urteil"] == "halt_daten"


def test_s1a_ohne_auswertbares_k_haelt(tmp_path):
    k = _konf(tmp_path, s1_saaten=[1])
    u = P.s1a_auswerten(k)
    assert u["urteil"] == "halt_daten" and u["K"] is None


def test_cl_zeitlimit_ohne_loesung_geht_sauber_in_bnc(monkeypatch):
    """Endet ein Szenario-Unterproblem in IterRstrLag am Zeitlimit ohne Lösung (Status 9, SolCount 0), bricht
    cl_klasse.lauf nicht mit AttributeError ab, sondern übergibt den zertifizierten Master sauber an BendersBnC."""
    from smrcsp import cl_klasse

    aufrufe = []

    class DummyInst:
        def __init__(self, pfad):
            aufrufe.append("init")

        def readData(self):
            aufrufe.append("read")

        def BuildPrimal(self):
            aufrufe.append("build")

        def IterRstrLag(self, **kw):
            aufrufe.append("rstr")
            raise cl_klasse._ZeitlimitOhneLoesung("scensub[42] am Zeitlimit (0.00 s) ohne Lösung")

        def BendersBnC(self, **kw):
            aufrufe.append(("bnc", kw["methodName"]))

        def FreeMemory(self):
            aufrufe.append("free")

    monkeypatch.setattr(cl_klasse, "SMRCSPinst", DummyInst)
    cl_klasse.lauf("dummy.json", method=4, ifBnC=True, tTotalLimit=300.0, earlyTmn=True)
    assert aufrufe == ["init", "read", "build", "rstr", ("bnc", "BnC"), "free"]
