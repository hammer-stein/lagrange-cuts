"""Daten (S1; B1.2–B1.4, B6.8): alle 16 Originalimporte, Formatstrenge, Invarianten."""
import json
from dataclasses import replace

import numpy as np
import pytest

from bdd3_cfls.data import (ALL_INSTANCES, DataError, file_sha256, load_audit, load_bodur,
                            load_reference, make_instance, make_synthetic, model_fingerprint,
                            parse_seven_arrays, RAW_DIR)


@pytest.fixture(scope="module")
def originals():
    return {name: load_bodur(name) for name in ALL_INSTANCES}


def test_alle_16_importe_gegen_audit(originals):
    audit = load_audit()
    assert set(originals) == set(audit) and len(originals) == 16
    for name, (inst, man) in originals.items():
        assert man["raw_sha256"] == audit[name]["raw_sha256"] == file_sha256(RAW_DIR / f"{name}.dat")
        assert inst.S == 250 and np.all(inst.p == 1 / 250)
        assert inst.scenario_ids == tuple(range(250))       # erste 250 in Originalreihenfolge
        assert man["data_source_status"] == "author_archive_verified"
        assert man["bdd_run_identity"] == "unconfirmed"
        assert man["demand_transform"] == "positive_part"
        assert man["capacity_rhs"] == "effective_max"
        assert man["model_sha256"] != man["raw_sha256"]


def test_negative_rohwerte_und_deff(originals):
    assert sum(m["negative_selected_values"] for _, m in originals.values()) == 2347
    larger = {n for n, (inst, _) in originals.items() if inst.D_max > inst.D_raw}
    assert larger == {"cap113", "cap114", "cap124"}
    for inst, _ in originals.values():
        assert np.array_equal(inst.d, np.maximum(inst.r_raw, 0))   # keine Beträge
        assert inst.D_max == inst.d.sum(axis=1).max()               # nicht aufgerundet


def test_kapazitaeten_je_gruppe(originals):
    expected = {"10": (25, 58268.0), "11": (50, 5000.0), "12": (50, 15000.0), "13": (50, 58268.0)}
    for name, (inst, _) in originals.items():
        n, cap = expected[name[3:5]]
        assert inst.n == n and inst.m == 50 and np.all(inst.u == cap)


def test_strikter_parser_weist_fehlerhafte_formate_ab():
    good = "[1] [2] [3] [4] [5] [6] [7]"
    assert len(parse_seven_arrays(good)) == 7
    for bad in ("[1] [2] [3] [4] [5] [6]",            # zu wenige Blöcke
                good + " [8]",                         # zusätzlicher Inhalt
                "[1] [2] [#NUM!] [4] [5] [6] [7]",     # ungültiger Token, keine Reparatur
                "[1] [2] 3 [4] [5] [6] [7]"):          # Block ohne Array
        with pytest.raises(DataError):
            parse_seven_arrays(bad)


def test_invarianten():
    inst = make_synthetic(seed=3)
    with pytest.raises(DataError):
        make_instance("x", inst.f, inst.u, inst.c, inst.r_raw, p=np.array([0.5, 0.5, 0.0]))
    with pytest.raises(DataError):
        make_instance("x", inst.f, inst.u, inst.c, inst.r_raw, p=np.array([0.5, 0.3, 0.3]))
    with pytest.raises(DataError):                    # all-open reicht nicht: infeasible_data
        make_instance("x", inst.f, inst.u * 0.01, inst.c, inst.r_raw)
    with pytest.raises(DataError):
        make_instance("x", inst.f, inst.u, -inst.c, inst.r_raw)


def test_fingerabdruck_reagiert_auf_jede_modellaenderung():
    inst = make_synthetic(seed=4)
    h = model_fingerprint(inst)
    assert h == model_fingerprint(make_synthetic(seed=4))
    f2 = inst.f.copy(); f2[0] += 1e-9
    assert model_fingerprint(replace(inst, f=f2)) != h
    assert model_fingerprint(replace(inst, D_max=inst.D_max + 1)) != h
    p2 = inst.p[::-1].copy()
    r2 = inst.r_raw[::-1].copy()
    assert model_fingerprint(make_instance(inst.instance_id, inst.f, inst.u, inst.c, r2, p2)) != h


def test_referenzen_nur_positive_teilfunktion():
    for name in ("cap101", "cap102", "cap103", "cap104"):
        ref = load_reference(name)
        assert ref.status == "certified_interval"
        assert 0 < ref.upper - ref.lower <= 1.1e-9
    assert load_reference("cap111").status == "unknown"
    raw = json.loads((RAW_DIR.parent / "rationale_zertifikate.json").read_text())
    abs_lower = next(e["lower"] for e in raw if e["instance"] == "cap101" and e["mode"] == "absolute")
    assert float(load_reference("cap101").lower) != abs_lower
