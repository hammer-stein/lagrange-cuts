"""[K16] Live-Status einer Suite: fertig, aktiv (Live-Werte), startet, ausstehend."""
import json

import pytest

from bdd3_cfls.orakel import Orakel
from bdd3_cfls.status import baue_status, formatiere_status

ORAKEL = Orakel("x", "solver_optimal", 100.0, 100.0, "test")


def _summary(path, state, phases, lb_root, ub_root, wv=None, status="running"):
    path.mkdir(parents=True)
    (path / "manifest.json").write_text("{}")
    (path / "summary.json").write_text(json.dumps({
        "state": state, "status": status, "phases": phases, "lb_root": lb_root, "ub_root": ub_root,
        "ub": ub_root, "elapsed_seconds": 50.0, "wurzel_varianten": wv or {}}))


def test_status_tabelle(tmp_path):
    suite = {"instances": ["cap101", "cap102", "cap103", "cap104"], "resources": "paper_root",
             "profile": "core+E2", "parallel": 2, "gestartet": {"cap101": "", "cap102": "", "cap103": ""},
             "runs": [], "fertig": False}
    (tmp_path / "suite.json").write_text(json.dumps(suite))
    done = {"LP": {"end": 1, "iterations": 5}, "SB": {"end": 2, "iterations": 3}, "LAGRANGE": {"end": 3, "iterations": 4}}
    wv = {"BD": {"gap_lb_prozent": 20.0}, "BDD1": {"gap_lb_prozent": 19.0}, "BDD3": {"gap_lb_prozent": 1.0}}
    _summary(tmp_path / "1_cap101_core+E2_paper_root", "FINISHED", done, 99.0, 100.5, wv, "completed_root")
    active = {"LP": {"end": 1, "iterations": 5}, "SB": {"end": 2, "iterations": 3}, "LAGRANGE": {"iterations": 7}}
    _summary(tmp_path / "2_cap102_core+E2_paper_root", "ROOT_LAGRANGE", active, 95.0, 110.0,
             {"BD": {"gap_lb_prozent": 22.0}, "BDD1": {"gap_lb_prozent": 21.0}})
    st = baue_status(tmp_path, lambda name: ORAKEL)
    rows = {r["instanz"]: r for r in st["rows"]}
    assert rows["cap101"]["zustand"] == "fertig" and rows["cap101"]["BDD3"] == pytest.approx(1.0)
    assert rows["cap101"]["UB"] == pytest.approx(0.5) and not rows["cap101"]["live"]
    a = rows["cap102"]
    assert a["zustand"] == "aktiv" and a["phase"] == "Lagrange (7)"
    assert a["BD"] == pytest.approx(22.0) and a["BDD3"] == pytest.approx(5.0) and a["live"] == {"BDD3", "UB"}
    assert rows["cap103"]["zustand"] == "startet" and rows["cap104"]["zustand"] == "ausstehend"
    text = formatiere_status(st)
    assert "✔ fertig" in text and "▶ aktiv" in text and "· ausstehend" in text and "5,00 *" in text
    assert "fertig 1/4 · aktiv 2 · ausstehend 1" in text and "Mittel der 1 fertigen" in text
