"""Paket C (CFL-S über `netz_sslp.paket_c`): Konfiguration, Stände, B&C aus dem Cut-Protokoll, Orakel-Schritt."""
import pytest

from cfls import paket_c as P
from netz_sslp import paket_c as K


def optimum(w, name):
    from bdd3_cfls.orakel import solve_extensive_form
    o, _ = solve_extensive_form(w.laden(name).roh, 120, threads=1)
    return float(o.value)


@pytest.mark.parametrize("name", ["synthetic_n6_m8_S4_seed3", "synthetic_n5_m7_S5_seed9"])
def test_rls_hauptlauf_auftrag_staende_und_orakel(tmp_path, name):
    w = P.CWirt()
    opt = optimum(w, name)
    ordner = tmp_path / "job"
    ordner.mkdir()
    K.schreiben(ordner / "auftrag.json", K.auftrag(w, name, "rls", {}, 120.0, True))
    K.einzel(w, ordner)
    e, wz = K.lesen(ordner / "ergebnis.json"), K.lesen(ordner / "wurzel.json")
    assert wz["art"] == "cl" and str(e["paper"]) in wz["staende"] and "-1" in wz["staende"]
    assert len(K.cuts_laden(ordner / "cuts.npz")) == wz["n_cuts"]
    k = e["kandidaten"][str(e["paper"])]
    tol = 1e-6 * abs(opt) + 1e-6
    assert k["optimal"] and k["schranke"] <= opt + tol and opt <= k["wert"] + tol      # Ziel 1 %: UB ≥ Opt ≥ LB
    K.orakel_einzel(w, ordner)
    q = K.lesen(ordner / "orakel.json")["kandidaten"]
    for kk in q.values():
        if kk["optimal"]:
            assert kk["schranke"] <= opt + tol and opt <= kk["wert"] + tol
    erg = {(name, "rls"): dict(e, kandidaten={**e["kandidaten"], **q})}
    assert K.unvertraeglich(erg, [name], ("rls",)) == []


def test_baum_prueft_lp_wert(tmp_path):
    w = P.CWirt()
    name = "synthetic_n6_m8_S4_seed3"
    ordner = tmp_path / "job"
    ordner.mkdir()
    K.schreiben(ordner / "auftrag.json", K.auftrag(w, name, "rls", {}, 60.0, False))
    K.einzel(w, ordner)
    cuts = K.cuts_laden(ordner / "cuts.npz")
    st = K.lesen(ordner / "wurzel.json")["staende"]["-1"]
    with pytest.raises(RuntimeError, match="LP-Wert"):
        w.baum(w.laden(name), cuts, st["n_cuts"], 10.0, tmp_path / "b.log", st["lb"] + 1.0)


def test_konfigurationen():
    w = P.CWirt()
    r = w.rls_konfig(7200.0, False)
    assert (r["K"], r["delta"], r["alpha"], r["early"], r["mip"]) == (20, 0.5, 1.0, True, True)
    assert w.rls_konfig(7200.0, True)["early"] is False
    n = w.nlrb_konfig(7200.0, False)
    assert (n["K"], n["delta"], n["vorschlag_uhr"], n["paper_stopp"], n["orakel_sigma"]) == (20, 0.5, True, True, 0.0)
    o = w.nlrb_konfig(7200.0, False, sigma=0.1)
    assert (o["vorschlag_uhr"], o["orakel_sigma"], o["paper_stopp"]) == (False, 0.1, True)
    b = K.auftrag(w, "cap101", "bdd3", {}, 36000.0, True)
    assert (b["konfig"], b["ressourcen"], b["zeit"]) == ("K3", "paper_full", 36000.0)
    b = K.auftrag(w, "cap101", "bdd3", {}, 600.0, True)
    assert (b["ressourcen"], b["budget_rauch"]) == ("smoke_original", 600.0)
    if not P.RAUCH:
        assert set(P.MENGEN["POT"]) <= set(P.MENGEN["E"]) and len(P.MENGEN["E"]) == 16
        assert set(P.MENGEN["VALID"]) <= set(P.MENGEN["L"])
        assert {len(v) for v in P.MENGEN["HAUPT"].values()} == {16}


def test_bdd3_arm_rauch(tmp_path):
    """BDD3 K3 über `anderer_arm`: Ergebnis im Format der Kandidaten (Paper-Stand „ende“)."""
    w = P.CWirt()
    ordner = tmp_path / "job"
    ordner.mkdir()
    K.schreiben(ordner / "auftrag.json", K.auftrag(w, "synthetic_n6_m8_S4_seed3", "bdd3", {}, 30.0, True))
    K.einzel(w, ordner)
    e = K.lesen(ordner / "ergebnis.json")
    assert e["paper"] == "ende" and e["kandidaten"]["ende"]["schranke"] <= e["kandidaten"]["ende"]["wert"] + 1e-6


def test_teil1_probe_zwoelf():
    from cfls import paket_c as C
    if C.RAUCH:
        return
    assert len(C.POTENZIAL) == 6 and set(C.POTENZIAL) <= set(C.MENGEN["E"])
    assert not any(n.startswith("cap13") for n in C.POTENZIAL)


@pytest.mark.parametrize("nlrb_wechsel, frei", [(140.0, True), (200.0, False)])
def test_s3_freigabe_nach_orakel_wechsel(tmp_path, monkeypatch, nlrb_wechsel, frei):
    """Nutzerentscheid 30.12.2026: Orakel-Wechsel zählt, Halt nur über S3_SCHLECHT; die Paper-Regel hält nie an."""
    def e(*zeiten):
        return dict(paper=9, zeitlimit=7200.0, kandidaten={
            str(9 - i): dict(gesamt=t, optimal=True, schranke=1.0, wert=1.0) for i, t in enumerate(zeiten)})
    w = P.CWirt()
    w.E, w.S3_SCHLECHT = ["a", "b"], 1.5
    paper = {(n, a): e(t) for n in w.E for a, t in (("rls", 200.0), ("1", 2000.0))}
    wechsel = {(n, a): e(p, o) for n in w.E for a, p, o in (("rls", 200.0, 100.0), ("1", 2000.0, nlrb_wechsel))}
    monkeypatch.setattr(K, "messen", lambda *a, **k: paper)
    monkeypatch.setattr(K, "_s3_wechsel", lambda *a, **k: wechsel)
    monkeypatch.setattr(K, "mitschreiben", lambda *a, **k: None)
    K.s3(w, tmp_path, {}, 2)
    s = K.lesen(tmp_path / "s3.json")
    assert s["frei"] is frei and s["statistik"]["faktor"] > 9 and 1.3 < s["statistik_orakel"]["faktor"] < 2.0
