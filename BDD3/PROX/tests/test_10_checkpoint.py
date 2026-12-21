"""[K17] Vollständiges Protokoll, Checkpoint nach Phase 2 und Fortsetzen von Phase 3."""
import json

import numpy as np
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.checkpoint import find_checkpoint, load_checkpoint
from bdd3_cfls.data import make_synthetic
from bdd3_cfls.results import Config, ResourceProfile

ROOT = ResourceProfile("test_root", 60.0, 60.0, 0.0, True)


def _inst():
    return make_synthetic(n=7, m=9, S=4, seed=2)


def _cfg(**kw):
    return Config.build("core", resource_profile=ROOT, e2=True, **kw)


def _events(run_dir):
    return [json.loads(line) for line in open(run_dir / "iterations.jsonl", encoding="utf-8")]


def test_protokoll_rekonstruiert_jeden_anker():
    inst = _inst()
    solver = BDD3Solver(inst, _cfg())
    solver.run()
    ev = solver.log.events
    anchors = {e["anchor_id"]: np.asarray(e["y"]) for e in ev if e["event"] == "anker"}
    assert set(anchors) == {e["anchor_id"] for e in ev if e["event"] == "iteration"}
    inner = [e for e in ev if e["event"] == "inner" and e["L"] is not None]
    assert inner
    for e in inner:                               # Cutwert am Anker = L + lambda^T y^k
        assert e["shifted_value"] == pytest.approx(e["L"] + np.asarray(e["lam"]) @ anchors[e["anchor_id"]],
                                                   rel=1e-12, abs=1e-9)
        assert (e["z"] is not None) == e["point_ok"] and (e["cx"] is not None) == e["point_ok"]
    scen = [e for e in ev if e["event"] == "szenario"]
    for aid in anchors:                            # vollständige Durchläufe: je Szenario ein Eintrag
        assert sorted(e["scenario"] for e in scen if e["anchor_id"] == aid) == list(range(inst.S))
    lp = [e for e in scen if e["lp_slope"] is not None]
    assert lp and all(len(e["lp_slope"]) == inst.n for e in lp)
    assert all(e["search"] is not None for e in scen if e["anchor_id"].startswith("LAGRANGE"))


def test_fortsetzen_ab_phase2_gleich_durchgehendem_lauf(tmp_path):
    inst = _inst()
    voll = BDD3Solver(inst, _cfg(), out_dir=tmp_path / "voll")
    sv = voll.run()
    teil = BDD3Solver(inst, _cfg(variante="BDD1"), out_dir=tmp_path / "teil")
    st = teil.run()
    assert list(st["phases"]) == ["LP", "SB"] and st["phases"]["SB"]["end_reason"] == "stagnation"

    path = find_checkpoint(teil.log.dir)
    assert path.name == "checkpoint_SB.npz"
    ck = load_checkpoint(path)
    assert len(ck.cuts) == len(teil.cuts)
    assert all(a.intercept == b.intercept and np.array_equal(a.slope, b.slope) for a, b in zip(ck.cuts, teil.cuts))
    # der protokollierte nächste Anker ist der erste Lagrange-Anker des durchgehenden Laufs
    nxt = [e for e in _events(teil.log.dir) if e["event"] == "checkpoint" and e["phase"] == "SB"][0]["naechster_anker"]
    first = [e for e in _events(voll.log.dir) if e["event"] == "anker" and e["anchor_id"] == "LAGRANGE-1"][0]["y"]
    assert nxt == first

    fort = BDD3Solver(inst, Config.from_dict(ck.state["config"], variante="BDD3"), out_dir=tmp_path / "fort",
                      checkpoint=ck)
    sf = fort.run()
    assert sf["fortgesetzt_aus"] == str(path)
    assert sf["phases"]["SB"] == sv["phases"]["SB"] | {"end": sf["phases"]["SB"]["end"],
                                                         "start": sf["phases"]["SB"]["start"]}
    lag = lambda d: [e["lb_after"] for e in _events(d) if e["event"] == "iteration" and e["phase"] == "LAGRANGE"]
    assert lag(fort.log.dir) == lag(voll.log.dir)                       # bitgleicher Verlauf
    assert sf["lb_root"] == sv["lb_root"] and len(fort.cuts) == len(voll.cuts)
    assert sf["counters"]["milp_solves"] == sv["counters"]["milp_solves"]


def test_fortsetzen_cli_mit_iterationsgrenze(tmp_path):
    from bdd3_cfls import cli

    inst = _inst()
    teil = BDD3Solver(inst, _cfg(variante="BDD1"), out_dir=tmp_path)
    teil.run()
    assert cli.main(["fortsetzen", str(teil.log.dir), "--out", str(tmp_path / "f"), "--max-iterationen", "1"]) == 0
    s = json.loads(next((tmp_path / "f").glob("*_ab_SB/summary.json")).read_text())
    assert s["phases"]["LAGRANGE"]["iterations"] == 1
    assert s["phases"]["LAGRANGE"]["end_reason"] == "iteration_limit"


def test_checkpoint_auch_nach_iterationslimit(tmp_path):
    """Prüfläufe (P1_MAXIT): auch eine durch --max-iterationen beendete SB-Phase hinterlässt checkpoint_SB."""
    teil = BDD3Solver(_inst(), _cfg(variante="BDD1", max_iterationen=1), out_dir=tmp_path / "teil")
    st = teil.run()
    assert st["phases"]["SB"]["end_reason"] == "iteration_limit"
    path = find_checkpoint(teil.log.dir)
    assert path.name == "checkpoint_SB.npz"
    ck = load_checkpoint(path)
    fort = BDD3Solver(_inst(), Config.from_dict(ck.state["config"], variante="BDD3", max_iterationen=1),
                      out_dir=tmp_path / "fort", checkpoint=ck)
    assert fort.run()["phases"]["LAGRANGE"]["iterations"] == 1
