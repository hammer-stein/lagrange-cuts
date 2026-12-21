"""Gemeinsame Fixtures. Alle synthetischen Instanzen bleiben unter der Größe
der eingeschränkten Gurobi-Lizenz; sie dienen nur der Korrektheitsprüfung."""
from __future__ import annotations

import sys
from pathlib import Path

import gurobipy as gp
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bdd3_cfls.data import make_synthetic  # noqa: E402
from bdd3_cfls.models import BinaryOracle, CopyLP, FeasLP, make_env  # noqa: E402
from bdd3_cfls.oracles import Workspace  # noqa: E402
from bdd3_cfls.results import Config, Counters, RunLog  # noqa: E402

gp.setParam("OutputFlag", 0)


def pytest_configure(config):
    config.addinivalue_line("markers", "lizenz: benötigt eine Gurobi-Lizenz für Originalmodellgröße")


@pytest.fixture(scope="session")
def small():
    """Kleine Standardinstanz: 5 Standorte, 6 Kunden, 3 Szenarien."""
    return make_synthetic(n=5, m=6, S=3, seed=1)


def make_workspace(inst, cfg: Config | None = None) -> Workspace:
    cfg = cfg or Config()
    env = make_env(cfg)
    return Workspace(inst, cfg, env, CopyLP(inst, env, cfg), FeasLP(inst, env, cfg),
                     BinaryOracle(inst, env, cfg), Counters(), RunLog(None, inst.instance_id),
                     inst.model_hash(), time_left=lambda: 60.0)


@pytest.fixture
def ws(small):
    w = make_workspace(small)
    yield w
    w.env.dispose()


@pytest.fixture(scope="session")
def rng():
    return np.random.default_rng(12345)
