"""P0.5 Schritt 1: Datenprofil (Datenregel, Sicherheitsgrenze 6 h) und einheitlicher Wirt-Schalter."""
import dataclasses
import json
import types
from pathlib import Path

import pytest

from bdd3_cfls import cli
from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.checkpoint import find_checkpoint
from bdd3_cfls.data import make_synthetic
from bdd3_cfls.results import RESOURCE_PROFILES, WIRTE, Config


def _summary(out: Path) -> dict:
    """summary.json des einzigen Laufs unter out, ergänzt um die Konfiguration aus manifest.json."""
    files = sorted(out.rglob("summary.json"))
    assert len(files) == 1, files
    s = json.loads(files[0].read_text())
    s["config"] = json.loads((files[0].parent / "manifest.json").read_text())["config"]
    return s


def test_datenprofil_festwerte():
    rp = RESOURCE_PROFILES["daten"]
    assert (rp.total_seconds, rp.root_seconds, rp.global_gap, rp.root_only) == (21600.0, 21600.0, 0.01, True)


def test_wirte_setzen_nur_ihre_abweichung():
    basis = Config.build("core", "paper_root", e2=True)
    assert Config.build("core", "paper_root", e2=True, **WIRTE["pur"]) == basis
    assert Config.build("core", "paper_root", e2=True, **WIRTE["warmstart"]) == dataclasses.replace(basis, start="vorige")
    assert Config.build("core", "paper_root", e2=True, **WIRTE["allecuts"]) == dataclasses.replace(basis, alle_cuts=True)


def test_datenprofil_endet_regulaer():
    """Ohne Zeitdruck endet die Wurzel durch Ziel-Lücke oder Stagnation, nicht durch das Budget."""
    s = BDD3Solver(make_synthetic(n=6, m=8, S=4, seed=1), Config.build("core", "daten", e2=True)).run()
    reasons = [p["end_reason"] for p in s["phases"].values()]
    assert "root_budget" not in reasons
    assert reasons[-1] in ("stagnation", "gap_reached")


def test_sicherheitsgrenze_wird_gemeldet():
    """Sicherheitsgrenze (verkürzt simuliert): der Lauf endet mit end_reason root_budget im Ergebnis."""
    rp = dataclasses.replace(RESOURCE_PROFILES["daten"], total_seconds=0.3, root_seconds=0.3)
    s = BDD3Solver(make_synthetic(n=12, m=20, S=40, seed=3), Config.build("core", resource_profile=rp, e2=True)).run()
    assert "root_budget" in [p["end_reason"] for p in s["phases"].values()]


@pytest.mark.parametrize("wirt,feld,wert,marke", [("warmstart", "start", "vorige", "_START_vorige"),
                                                    ("allecuts", "alle_cuts", True, "_ALLECUTS")])
def test_cli_run_mit_wirt(tmp_path, wirt, feld, wert, marke):
    cli.main(["run", "synthetic:5,6,3,0", "--resources", "correctness", "--root-only", "--wirt", wirt,
              "--out", str(tmp_path)])
    s = _summary(tmp_path)
    assert s["config"][feld] == wert
    assert marke in next(tmp_path.rglob("summary.json")).parent.name


def test_cli_run_ohne_wirt_ist_pur(tmp_path):
    cli.main(["run", "synthetic:5,6,3,0", "--resources", "correctness", "--root-only", "--out", str(tmp_path)])
    c = _summary(tmp_path)["config"]
    assert c["start"] is None and c["alle_cuts"] is False


def test_suite_reicht_wirt_weiter(tmp_path):
    args = types.SimpleNamespace(max_iterationen=None, method="core", resources="correctness", variante="BDD3",
                                 root_only=True, e1=None, e2=None, e3=None, wirt="warmstart")
    cmd = cli._run_cmd(args, "cap101-b5", tmp_path)
    assert cmd[cmd.index("--wirt") + 1] == "warmstart" and "cap101-b5" in cmd


def test_fortsetzen_mit_wirt(tmp_path):
    inst = make_synthetic(n=6, m=8, S=4, seed=2)
    teil = BDD3Solver(inst, Config.build("core", "correctness", e2=True, root_only=True, variante="BDD1"),
                      out_dir=tmp_path / "teil")
    teil.run()
    ck = find_checkpoint(teil.log.dir)
    assert ck is not None
    cli.main(["fortsetzen", str(ck), "--wirt", "allecuts", "--out", str(tmp_path / "fort")])
    s = _summary(tmp_path / "fort")
    assert s["config"]["alle_cuts"] is True and "LAGRANGE" in s["phases"]


def test_gurobi_seed(tmp_path):
    """P3.1 rechnet je Paar drei Gurobi-Seeds: --gurobi-seed setzt Config.seed und steht im Laufnamen."""
    cli.main(["run", "synthetic:5,6,3,0", "--resources", "correctness", "--root-only", "--gurobi-seed", "2",
              "--out", str(tmp_path)])
    s = _summary(tmp_path)
    assert s["config"]["seed"] == 2 and "_seed2" in next(tmp_path.rglob("summary.json")).parent.name
