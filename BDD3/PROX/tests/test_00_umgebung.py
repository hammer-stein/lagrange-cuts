"""Abnahmetor Umgebung (B2.4): Versionen, kleine LP/MILP/QP-Solves, Lizenzgröße."""
import platform
import sys

import gurobipy as gp
import pytest

from bdd3_cfls.cli import environment_check


@pytest.fixture(scope="module")
def report():
    return environment_check()


def test_versionen_eingefroren():
    assert sys.version_info[:2] == (3, 12)
    assert gp.gurobi.version() == (13, 0, 1)
    assert platform.machine() in ("arm64", "x86_64")  # Laptop (M1) bzw. bwUniCluster


def test_kleine_solves_lp_milp_qp(report):
    assert report["lp_with_pi"]["ok"] and report["lp_with_pi"]["pi_ok"]
    milp = report["binary_milp"]
    assert milp["ok"] and milp["sol_count"] > 0 and milp["bound"] <= milp["incumbent"] + 1e-9
    assert report["free_convex_qp"]["ok"] and report["free_convex_qp"]["lambda"] < 0  # freie Variable


@pytest.mark.lizenz
def test_lizenz_reicht_fuer_originales_50x50_szenario(report):
    """Scheitert mit der größenbeschränkten Gurobi-Lizenz (Umgebungshindernis)."""
    res = report["original_50x50_scenario"]
    assert res["ok"], f"Lizenzhindernis: {res.get('error')}"
    assert res["copy_lp_ok"]
