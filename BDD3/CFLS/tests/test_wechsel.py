import json

import pytest

from cfls import wechsel, wirt


def test_replay_rls(tmp_path):
    name = "synthetic:6,8,4,3"
    ic = wirt.InstanzCFLS.laden(name)
    erg = wirt.rls(ic, 10, ziel=0.01, ordner=tmp_path)
    (tmp_path / "kern.json").write_text(json.dumps(erg, default=float), encoding="utf-8")
    oracle = wechsel.rechnen(dict(quelle=tmp_path, instanz=name, arm="rls", zeit=10, ziel=0.01), tmp_path)
    assert oracle["staende"][0]["paper"]
    assert oracle["geloest"]
    assert oracle["bester_stand"]["bnc"]["ub_exakt"] == pytest.approx(erg["bnc"]["ub_exakt"], rel=0.01)
