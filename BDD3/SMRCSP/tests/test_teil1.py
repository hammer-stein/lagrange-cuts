"""SMRCSP Teil 1 (26.12.2026): Orakel-Probe auf dem gemeinsamen Treiber mit den Konfigurationen aus S3."""
from smrcsp import paket_c as P
from smrcsp.teil1 import SMRWirt


def test_probe_wie_s3():
    w = SMRWirt()
    assert w.rls_konfig(3600.0, False) == P.konfiguration("rls", 3600.0, False)
    assert w.nlrb_konfig(3600.0, False) == P.konfiguration("1", 3600.0, False)
    n, o = P.konfiguration("1", 3600.0, False), w.nlrb_konfig(3600.0, False, sigma=0.1)
    assert {k for k in n if n[k] != o[k]} == {"orakel_sigma", "vorschlag_uhr", "wand_max", "orakel_pool"}
    assert o["orakel_pool"] == 8                         # Hebel 2 (27.12.2026)
    assert o["orakel_sigma"] == 0.1 and o["paper_stopp"] is True and o["vorschlag_uhr"] is False
    assert set(w.POTENZIAL) <= set(P.namen("E")) and w.ZEIT == P.ZEIT
    assert (w.ORAKEL_POOL, w.KAPPE_PAPER, w.KAPPE_WECHSEL, w.WECHSEL_POOL) == (8, 2.0, 3.0, 4)
    if not P.RAUCH:
        assert len(w.POTENZIAL) == 6 and w.ZEIT == 3600.0 and w.POT_Q == 0.90
