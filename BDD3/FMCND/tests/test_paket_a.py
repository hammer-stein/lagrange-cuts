"""Einheitstests für die Entscheidungsregeln von FMCND Paket A (S1: Wahl K1–K3 und Gate G-FMCND)."""
from __future__ import annotations

import pytest

from fmcnd import paket as P


def _opt(val: float = 100.0) -> dict[str, dict]:
    return {i: dict(wert=val, schranke=val, optimal=True) for i in P.P}


def _ea_fuellen(lücken: dict[str, dict[str, tuple[float, float, float]]]) -> list[dict]:
    """lücken[konfig][netz] = (BD_gap, BDD1_gap, BDD3_gap) in Prozent."""
    out = []
    for k, je_netz in lücken.items():
        for n in P.NETZE:
            bd, b1, b3 = je_netz[n]
            for v in P.VERH:
                inst = f"{n}.{v}-c0-s16"
                out.append(dict(
                    instanz=inst,
                    konfig=k,
                    seed=0,
                    wurzel={
                        "BD": {"LB": 100.0 - bd, "zeit": 1.0, "UB": 100.0},
                        "BDD1": {"LB": 100.0 - b1, "zeit": 2.0, "UB": 100.0},
                        "BDD3": {"LB": 100.0 - b3, "zeit": 10.0, "UB": 100.0 + 0.5, "grund": "tol"},
                    },
                ))
    return out


def _paper_passend() -> dict[str, tuple[float, float, float]]:
    return {n: (d["BD"], d["BDD1"], d["BDD3"]) for n, d in P.PAPER_T1.items()}


def test_regel_s1_waehlt_k1_bei_vorrang_und_besteht_gate():
    p = _paper_passend()
    k2 = {n: (bd, b1, max(0.1, b3 * 0.99)) for n, (bd, b1, b3) in p.items()}
    k3 = {n: (bd, b1, b3 * 1.5) for n, (bd, b1, b3) in p.items()}
    r = P.regel_s1(_ea_fuellen({"K1": p, "K2": k2, "K3": k3}), _opt())
    assert r["wahl"] == "K1"
    assert r["gate"]["bestanden"] is True
    assert r["gate"]["G1"] and r["gate"]["G2"] and r["gate"]["G3"]


def test_regel_s1_waehlt_k2_wenn_k1_deutlich_schlechter():
    p = _paper_passend()
    k1 = {n: (bd, b1, min(b1 - 0.5, b3 * 2.0)) for n, (bd, b1, b3) in p.items()}
    k3 = {n: (bd, b1, min(b1 - 0.5, b3 * 1.8)) for n, (bd, b1, b3) in p.items()}
    r = P.regel_s1(_ea_fuellen({"K1": k1, "K2": p, "K3": k3}), _opt())
    assert r["wahl"] == "K2"
    assert r["gate"]["bestanden"] is True


def test_regel_s1_waehlt_k3_wenn_k1_k2_ungueltig():
    p = _paper_passend()
    schlecht = {n: (bd, b1, b1 + 1.0) for n, (bd, b1, b3) in p.items()}  # BDD3 > BDD1 => ungültig
    r = P.regel_s1(_ea_fuellen({"K1": schlecht, "K2": schlecht, "K3": p}), _opt())
    assert r["wahl"] == "K3"
    assert r["gate"]["bestanden"] is True


@pytest.mark.parametrize("stoerung, feld", [
    ("g1", "G1"),
    ("g2", "G2"),
    ("g3", "G3"),
])
def test_regel_s1_gate_erkennt_verletzung(stoerung, feld):
    p = _paper_passend()
    if stoerung == "g1":
        p["r04"] = (p["r04"][0] + 4.0, p["r04"][1], p["r04"][2])       # BD > ±3 pp
    elif stoerung == "g2":
        p["r04"] = (p["r04"][0], p["r04"][0] + 1.0, p["r04"][2])       # BDD1 > BD
    else:
        p = {n: (bd, bd - 0.5, bd - 1.0) for n, (bd, _, _) in p.items()}  # BDD3 > 0.5 * BD
    r = P.regel_s1(_ea_fuellen({"K1": p, "K2": p, "K3": p}), _opt())
    assert r["gate"]["bestanden"] is False
    assert r["gate"][feld] is False


def test_regel_s1_keine_gueltige_konfig():
    p = _paper_passend()
    schlecht = {n: (bd, b1, b1 + 1.0) for n, (bd, b1, _) in p.items()}
    r = P.regel_s1(_ea_fuellen({"K1": schlecht, "K2": schlecht, "K3": schlecht}), _opt())
    assert r["wahl"] is None
    assert r["gate"] is None


def test_daten_sha_vorhanden():
    import json
    soll = json.loads(P.SHA_DATEI.read_text(encoding="utf-8"))
    assert len(soll) > 0
