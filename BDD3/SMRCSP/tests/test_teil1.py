"""SMRCSP Teil 1 (26.12.2026): Orakel-Probe auf dem gemeinsamen Treiber mit den Konfigurationen aus S3."""
from smrcsp import paket_c as P
from smrcsp.teil1 import SMRWirt


def test_probe_wie_s3():
    w = SMRWirt()
    assert w.rls_konfig(3600.0, False) == P.konfiguration("rls", 3600.0, False)
    assert w.nlrb_konfig(3600.0, False) == P.konfiguration("1", 3600.0, False)
    n, o = P.konfiguration("1", 3600.0, False), w.nlrb_konfig(3600.0, False, sigma=0.1)
    assert {k for k in n if n[k] != o[k]} == {"orakel_sigma", "vorschlag_uhr", "wand_max"}
    assert o["orakel_sigma"] == 0.1 and o["paper_stopp"] is True and o["vorschlag_uhr"] is False
    assert w.POTENZIAL == P.namen("E") and w.ZEIT == P.ZEIT
    if not P.RAUCH:
        assert len(w.POTENZIAL) == 12 and w.ZEIT == 3600.0 and w.POT_Q == 0.90
