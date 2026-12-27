"""Paket C (FMCND über `netz_sslp.paket_c`): Auftrag, Stände, B&C aus dem Cut-Protokoll, Orakel-Schritt."""
import pytest

from fmcnd import paket_c as F
from fmcnd.ef import loese_ef
from fmcnd.rls_wirt import InstanzF
from netz_sslp import paket_c as K

from test_wirt import klein


@pytest.fixture
def wirt_klein(monkeypatch):
    inst = {}

    def laden(self, name):
        return inst[name]
    monkeypatch.setattr(F.FWirt, "laden", laden)
    monkeypatch.setattr(F.FWirt, "WECHSEL_POOL", 1)      # Instanz nur im Testprozess bekannt
    return F.FWirt(), inst


@pytest.mark.parametrize("saat", [1, 2, 3])
def test_rls_hauptlauf_auftrag_staende_und_orakel(wirt_klein, tmp_path, saat):
    w, inst = wirt_klein
    I = klein(saat, S=4)
    ic = InstanzF.aus(I)
    inst[ic.name] = ic
    ordner = tmp_path / "job"
    ordner.mkdir()
    K.schreiben(ordner / "auftrag.json", K.auftrag(w, ic.name, "rls", {}, 120.0, True))
    K.einzel(w, ordner)
    e, wz = K.lesen(ordner / "ergebnis.json"), K.lesen(ordner / "wurzel.json")
    assert wz["art"] == "cl" and str(e["paper"]) in wz["staende"] and "-1" in wz["staende"]
    assert len(K.cuts_laden(ordner / "cuts.npz")) == wz["n_cuts"]
    opt = loese_ef(I, stark=False)["ObjVal"]
    k = e["kandidaten"][str(e["paper"])]
    assert k["optimal"] and k["schranke"] <= opt + 1e-6 <= k["wert"] + 2e-6
    K.orakel_einzel(w, ordner)
    q = K.lesen(ordner / "orakel.json")["kandidaten"]
    for kk in q.values():                                 # jeder Stand: gültiger Baum, Schranken um das Optimum
        if kk["optimal"]:
            assert kk["schranke"] <= opt + 1e-6 <= kk["wert"] + 2e-6
    erg = {(ic.name, "rls"): dict(e, kandidaten={**e["kandidaten"], **q})}
    assert K.unvertraeglich(erg, [ic.name], ("rls",)) == []
    assert K.zeit(erg[ic.name, "rls"], "orakel") <= K.zeit(erg[ic.name, "rls"], "paper")


def test_baum_prueft_lp_wert(wirt_klein, tmp_path):
    w, inst = wirt_klein
    ic = InstanzF.aus(klein(1, S=3))
    inst[ic.name] = ic
    ordner = tmp_path / "job"
    ordner.mkdir()
    K.schreiben(ordner / "auftrag.json", K.auftrag(w, ic.name, "rls", {}, 60.0, False))
    K.einzel(w, ordner)
    cuts = K.cuts_laden(ordner / "cuts.npz")
    st = K.lesen(ordner / "wurzel.json")["staende"]["-1"]
    with pytest.raises(RuntimeError, match="LP-Wert"):
        w.baum(ic, cuts, st["n_cuts"], 10.0, tmp_path / "b.log", st["lb"] + 1.0)


def test_konfigurationen():
    w = F.FWirt()
    r = w.rls_konfig(7200.0, False)
    assert (r["K"], r["delta"], r["alpha"], r["early"]) == (20, 0.5, 1.0, True)
    assert w.rls_konfig(7200.0, True)["early"] is False
    n = w.nlrb_konfig(7200.0, False)
    assert (n["K"], n["delta"], n["vorschlag_uhr"], n["paper_stopp"], n["orakel_sigma"]) == (20, 0.5, True, True, 0.0)
    o = w.nlrb_konfig(7200.0, False, sigma=0.1)
    assert (o["vorschlag_uhr"], o["orakel_sigma"], o["paper_stopp"]) == (False, 0.1, True)
    b = K.auftrag(w, "r04.1-c0-s16", "bdd3", {}, 36000.0, True)
    assert (b["konfig"], b["zeit_wurzel"], b["zeit_gesamt"]) == ("K3", 18000.0, 36000.0)
    assert set(F.POTENZIAL) <= set(F.E) and len(F.POTENZIAL) == 6
    assert (w.ORAKEL_POOL, w.KAPPE_PAPER, w.KAPPE_WECHSEL) == (4, None, None)    # Probe 26./27.12. ohne Hebel


def _scheitern(monkeypatch):
    """Lernpfad-Prozess, der ohne Zustände endet (plattformunabhängig, auch unter Windows)."""
    import subprocess
    from netz_sslp import kette
    monkeypatch.setattr(kette.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1))
    return kette


def test_leerer_lernpfad_wird_vermerkt_und_uebersprungen(tmp_path, monkeypatch):
    """Teil 1 (26.12.2026): Ein Lernpfad ohne Zustände hält die Kette nur ohne `leer_ok` an."""
    kette = _scheitern(monkeypatch)
    monkeypatch.delenv("NLRB_DATEN_PAUSE", raising=False)
    leer = kette.erfassen(tmp_path, ["a"], 1, 1.0, leer_ok=True)
    assert leer == ["a"] and (tmp_path / "a" / "leer.json").exists()
    assert kette.erfassen(tmp_path, ["a"], 1, 1.0, leer_ok=True) == ["a"]   # übersprungen
    with pytest.raises(RuntimeError, match="ohne Zustände"):
        kette.erfassen(tmp_path / "b", ["a"], 1, 1.0)


def test_pause_schreibt_kein_leer(tmp_path, monkeypatch):
    """Pause (27.12.2026): Abgebrochene Lernpfade bekommen kein leer.json, neue starten nicht, Teil 2 setzt fort."""
    kette = _scheitern(monkeypatch)
    marke = tmp_path / "daten.pause"
    marke.write_text("{}")
    monkeypatch.setenv("NLRB_DATEN_PAUSE", str(marke))
    with pytest.raises(RuntimeError, match="angehalten"):
        kette.erfassen(tmp_path / "q", ["a", "b"], 1, 1.0, leer_ok=True)
    assert not list((tmp_path / "q").glob("*/leer.json")) and not (tmp_path / "q" / "a" / "auftrag.json").exists()


# Treiber (27.12.2026), hier statt in SSLP/tests, damit die WS08 sie mitprüft
def test_zeit_zensiert_mit_wechsel_kappe():
    """Orakel-Wechsel mit Kappe (27.12.2026): ungelöst unter der Kappe zählt als Kappe, nicht als Zeitgrenze."""
    from netz_sslp import paket_c as K
    k = lambda g, o: dict(gesamt=g, optimal=o)
    e = dict(paper="3", zeitlimit=7200.0, kandidaten={"3": k(2000.0, True), "1": k(5000.0, False)},
             wechsel_kappe=1300.0)
    assert K.zeit(e, "paper") == 2000.0 and K.zeit(e, "orakel") == 1300.0
    assert not K._geloest(e, "orakel") and K._geloest(e, "paper")
    e["kandidaten"]["2"] = k(900.0, True)
    assert K.zeit(e, "orakel") == 900.0 and K._geloest(e, "orakel")
    assert K.zeit(dict(e, wechsel_kappe=None), "orakel") == 900.0


def test_daten_pause_beendet_prozessbaum(tmp_path):
    """Teil 1 (27.12.2026): Die Lerndatenaufnahme wird am Ende der Probe samt Kindprozessen angehalten."""
    import os
    import sys
    import time
    from netz_sslp import paket_c as K
    (tmp_path / "schlaf.py").write_text(
        "import os, subprocess, sys, time\n"
        "assert sys.argv[1] == 'daten' and os.environ['NLRB_DATEN_PAUSE'].endswith('daten.pause')\n"
        "k = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
        "open(os.path.join(sys.argv[2], 'kind.pid'), 'w').write(str(k.pid))\n"
        "k.wait()\n")

    class W(K.Wirt):
        MODUL, WURZEL = "schlaf", tmp_path
    suite = tmp_path / "suite"
    suite.mkdir()
    (suite / "daten.pause").write_text("{}")                 # alte Marke wird beiseitegelegt
    pr = K._daten_starten(W(), suite, 2)
    for _ in range(100):
        if (suite / "kind.pid").exists():
            break
        time.sleep(0.1)
    kind = int((suite / "kind.pid").read_text())
    d = K._daten_anhalten(pr, suite)
    assert d["zustand"] == "pausiert" and (suite / "daten.pause").exists()
    assert len(list(suite.glob("daten.pause.*"))) == 1
    time.sleep(0.5)
    if os.name != "nt":
        try:
            os.waitpid(kind, os.WNOHANG)
        except ChildProcessError:
            pass
        try:
            os.kill(kind, 0)
            lebt = True
        except ProcessLookupError:
            lebt = False
        assert not lebt


def test_cuts_laden_ohne_art(tmp_path):
    """BDD3-Arm bis 27.12.2026 schrieb cuts.npz ohne `art`; der Lader liest sie (2 = Zulässigkeit, sonst −1)."""
    import numpy as np
    np.savez_compressed(tmp_path / "c.npz", s=[0, 1], a=[1.0, 0.0], b=np.zeros((2, 3)), rhs=[1.0, 2.0])
    assert [c[1] for c in K.cuts_laden(tmp_path / "c.npz")] == [-1, 2]
