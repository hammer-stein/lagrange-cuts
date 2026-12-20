"""Szenarioblöcke (Ablaufplan, Feste Regeln „Szenarioblöcke“): cap101-bK = Archivzeilen (K-1)*250 .. K*250-1.

Block 1 ist die bisherige Instanz und muss bitgleich bleiben (Manifest, Modellhash, Orakel).
"""
import json

import numpy as np
import pytest

from bdd3_cfls.data import (ALL_INSTANCES, DATA_DIR, DataError, N_BLOCKS, RAW_DIR, is_bodur, load_bodur,
                            parse_seven_arrays, split_block)
from bdd3_cfls.orakel import load_orakel


def test_namen():
    assert split_block("cap101") == ("cap101", 1)
    assert split_block("cap134-b4") == ("cap134", 4)
    assert split_block(f"cap112-b{N_BLOCKS}") == ("cap112", N_BLOCKS)
    for bad in ("cap101-b1", "cap101-b0", f"cap101-b{N_BLOCKS + 1}", "cap141", "cap101_b2", "synthetic:1,2,3,4"):
        assert not is_bodur(bad)
        with pytest.raises(DataError):
            split_block(bad)


@pytest.mark.parametrize("name", ALL_INSTANCES)
def test_block1_unveraendert(name):
    """Manifest gleich dem gespeicherten Manifest (inkl. Modellhash) -> Orakel und Checkpoints gelten weiter."""
    _, man = load_bodur(name)
    stored = json.loads((DATA_DIR / "manifeste" / f"{name}.json").read_text(encoding="utf-8"))
    assert man == stored


def test_bloecke_sind_archivzeilen_und_disjunkt():
    H = np.asarray(parse_seven_arrays((RAW_DIR / "cap123.dat").read_text(encoding="utf-8"))[4])
    base, _ = load_bodur("cap123")
    seen = set()
    for k in (1, 2, 4, N_BLOCKS):
        inst, man = load_bodur("cap123" if k == 1 else f"cap123-b{k}")
        rows = H[(k - 1) * 250:k * 250, :inst.m]
        assert inst.S == 250 and np.array_equal(inst.r_raw, rows)
        assert np.array_equal(inst.d, np.maximum(rows, 0))
        assert np.array_equal(inst.f, base.f) and np.array_equal(inst.u, base.u) and np.array_equal(inst.c, base.c)
        assert man["scenario_indices"] == f"{(k - 1) * 250}..{k * 250 - 1}"
        assert inst.D_max == inst.d.sum(axis=1).max()
        keys = {r.tobytes() for r in inst.r_raw}
        assert not keys & seen
        seen |= keys
        if k > 1:
            assert inst.instance_id == f"cap123-b{k}" and man["model_sha256"] != base.model_hash()
            assert load_orakel(inst).status in ("unbekannt", "solver_optimal", "solver_schranken")
