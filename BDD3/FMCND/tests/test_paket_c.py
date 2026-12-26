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
    assert set(F.POTENZIAL) <= set(F.E) and len(F.POTENZIAL) == 12
    assert all(sum(n.startswith(r) for n in F.POTENZIAL) == 3 for r in ("r04", "r05", "r07", "r08"))


def test_leerer_lernpfad_wird_vermerkt_und_uebersprungen(tmp_path):
    """Teil 1 (26.12.2026): Ein Lernpfad ohne Zustände hält die Kette nur ohne `leer_ok` an."""
    import pytest
    from netz_sslp import kette
    leer = kette.erfassen(tmp_path, ["a"], 1, 1.0, python="/usr/bin/false", leer_ok=True)
    assert leer == ["a"] and (tmp_path / "a" / "leer.json").exists()
    assert kette.erfassen(tmp_path, ["a"], 1, 1.0, python="/usr/bin/false", leer_ok=True) == ["a"]   # übersprungen
    with pytest.raises(RuntimeError, match="ohne Zustände"):
        kette.erfassen(tmp_path / "b", ["a"], 1, 1.0, python="/usr/bin/false")
