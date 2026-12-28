"""Paket C (SNIP über `netz_sslp.paket_c`): Konfiguration, Stände, B&C aus dem Cut-Protokoll, Orakel-Schritt."""
from dataclasses import replace

import pytest

from snip_wirt import paket_c as P
from snip_wirt import generator, wirt
from netz_sslp import paket_c as K


@pytest.fixture
def wirt_klein(monkeypatch, tmp_path):
    inst = {}

    def laden(self, name):
        if name not in inst:
            saat, b = name[1:].split("_")
            o = tmp_path / "daten" / f"k{saat}"
            generator.klein(o, int(saat))
            inst[name] = replace(wirt.laden(name, psi="berechnet", ordner=o), name=name)
        return inst[name]
    monkeypatch.setattr(P.SWirt, "laden", laden)
    monkeypatch.setattr(P.SWirt, "WECHSEL_POOL", 1)      # Instanz nur im Testprozess bekannt (WS08 28.12.)
    return P.SWirt()


@pytest.mark.parametrize("name", ["k1_2", "k2_3"])
def test_rls_hauptlauf_auftrag_staende_und_orakel(wirt_klein, tmp_path, name):
    w = wirt_klein
    ic = w.laden(name)
    opt = wirt.rls(ic, zeit=120.0)["bnc"]                # Bezug: zertifizierter B&C von RLS* (MIPGap 1e-4)
    assert opt["optimal"]
    ordner = tmp_path / "job"
    ordner.mkdir()
    K.schreiben(ordner / "auftrag.json", K.auftrag(w, name, "rls", {}, 120.0, True))
    K.einzel(w, ordner)
    e, wz = K.lesen(ordner / "ergebnis.json"), K.lesen(ordner / "wurzel.json")
    assert wz["art"] == "cl" and str(e["paper"]) in wz["staende"] and "-1" in wz["staende"]
    assert len(K.cuts_laden(ordner / "cuts.npz")) == wz["n_cuts"]
    k = e["kandidaten"][str(e["paper"])]
    tol = 1e-4 * abs(opt["wert"]) + 1e-7
    assert k["optimal"] and k["schranke"] <= opt["wert"] + tol and opt["wert"] <= k["wert"] + tol
    K.orakel_einzel(w, ordner)
    q = K.lesen(ordner / "orakel.json")["kandidaten"]
    for kk in q.values():                                 # jeder Stand: gültiger Baum, Schranken um das Optimum
        if kk["optimal"]:
            assert kk["schranke"] <= opt["wert"] + tol and opt["wert"] <= kk["wert"] + tol
    erg = {(name, "rls"): dict(e, kandidaten={**e["kandidaten"], **q})}
    assert K.unvertraeglich(erg, [name], ("rls",)) == []


def test_baum_prueft_lp_wert(wirt_klein, tmp_path):
    w = wirt_klein
    ordner = tmp_path / "job"
    ordner.mkdir()
    K.schreiben(ordner / "auftrag.json", K.auftrag(w, "k3_2", "rls", {}, 60.0, False))
    K.einzel(w, ordner)
    cuts = K.cuts_laden(ordner / "cuts.npz")
    st = K.lesen(ordner / "wurzel.json")["staende"]["-1"]
    with pytest.raises(RuntimeError, match="LP-Wert"):
        w.baum(w.laden("k3_2"), cuts, st["n_cuts"], 10.0, tmp_path / "b.log", st["lb"] + 1.0)


def test_konfigurationen():
    w = P.SWirt()
    r = w.rls_konfig(7200.0, False)
    assert (r["K"], r["delta"], r["alpha"], r["tol"], r["early"], r["mip"]) == (10, 0.5, 0.1, 1e-6, True, True)
    assert w.rls_konfig(7200.0, True)["early"] is False
    n = w.nlrb_konfig(7200.0, False)
    assert (n["K"], n["delta"], n["alpha"], n["vorschlag_uhr"], n["paper_stopp"], n["orakel_sigma"]) == \
        (10, 0.5, 0.1, True, True, 0.0)
    o = w.nlrb_konfig(7200.0, False, sigma=0.1)
    assert (o["vorschlag_uhr"], o["orakel_sigma"], o["paper_stopp"]) == (False, 0.1, True)
    s4 = K.auftrag(w, "g201_50", "1", {"1": "m.npz"}, 600.0, True, wurzel=300.0)
    assert s4["zeit"] == 600.0 and s4["konfig"]["zeitlimit"] == 300.0
    if not P.RAUCH:
        assert P.MENGEN["POT"] == P.MENGEN["E"] and len(P.MENGEN["E"]) == 4                  # 28.12.: nur E
        w = P.SWirt()
        assert (w.ORAKEL_POOL, w.KAPPE_PAPER, w.KAPPE_WECHSEL, w.WECHSEL_POOL) == (12, 1.5, 2.0, 4)
        assert set(P.MENGEN["VALID"]) <= set(P.MENGEN["L"]) and len(P.MENGEN["L"]) == 12
        assert len(P.MENGEN["HAUPT"]["P"]) == 20 and len(P.MENGEN["HAUPT"]["T"]) == 8
        assert not set(P.MENGEN["L"]) & set(P.MENGEN["E"]) and not set(P.MENGEN["E"]) & set(P.MENGEN["HAUPT"]["T"])


def test_teil1_mengen_und_zeitgrenze():
    """26.12.2026: Zeitgrenze 3 × 7200 s (Nachbau ≈ 3× langsamer), Probe auf E + 8 frischen Probe-Instanzen."""
    from snip_wirt import generator, paket_c as S
    if S.RAUCH:
        return
    assert S.SWirt.ZEIT == S.SWirt.ZEIT_HAUPT == 21600.0
    probe = generator.instanzen("probe")
    assert S.SWirt.POTENZIAL == S.SWirt.E                     # 28.12.2026: Probe nur auf E
    andere = {n for m in ("lernen", "pruefen", "test") for n in generator.instanzen(m)}
    assert len(probe) == 8 and not set(probe) & andere
