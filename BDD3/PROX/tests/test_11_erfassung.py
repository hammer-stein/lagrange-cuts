"""[K18] Datenerfassung je Anker und Datensatz für das Netz."""
import json

import numpy as np
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.checkpoint import find_checkpoint, load_checkpoint
from bdd3_cfls.data import make_synthetic
from bdd3_cfls.datensatz import build_dataset, load_split
from bdd3_cfls.erfassung import lade_anker
from bdd3_cfls.results import Config, ResourceProfile

ROOT = ResourceProfile("test_root", 60.0, 60.0, 0.0, True)


def _inst():
    return make_synthetic(n=7, m=9, S=4, seed=2)


def _cfg(**kw):
    return Config.build("core", resource_profile=ROOT, e2=True, **kw)


def _lbs(events):
    return [(e["anchor_id"], e["lb_after"]) for e in events if e["event"] == "iteration"]


def _events(run_dir):
    return [json.loads(line) for line in open(run_dir / "iterations.jsonl", encoding="utf-8")]


@pytest.fixture(scope="module")
def lauf(tmp_path_factory):
    inst = _inst()
    sv = BDD3Solver(inst, _cfg(), out_dir=tmp_path_factory.mktemp("lauf"))
    sv.run()
    return inst, sv


def test_erfassung_aendert_den_lauf_nicht(lauf):
    inst, sv = lauf
    ohne = BDD3Solver(inst, _cfg())                  # ohne Ergebnisordner: keine Erfassung
    ohne.run()
    assert _lbs(ohne.log.events) == _lbs(_events(sv.log.dir))


def test_ankerdateien_vollstaendig(lauf):
    inst, sv = lauf
    files = sorted((sv.log.dir / "anker").glob("*.npz"))
    ids = [e["anchor_id"] for e in _events(sv.log.dir) if e["event"] == "anker"]
    assert [f.stem.split("_", 1)[1] for f in files] == ["INIT", *ids, "ENDE"]
    seen_cuts = []
    for f in files[1:-1]:
        meta, a = lade_anker(f)
        assert a["sz_done"].all() and meta["vollstaendig"]
        assert a["lp_alpha"].shape == (inst.S, inst.m) and a["lp_sa_ok"].all()
        # Cuthöhe L + lambda^T y^k
        fin = np.isfinite(a["or_L"])
        np.testing.assert_allclose(a["or_L"][fin] + a["or_lam"][fin] @ a["y"], a["or_hoehe"][fin], rtol=1e-12)
        # Pool-Lösung 0 ist der Incumbent
        first = a["pool_ptr"][:-1]
        ok = a["or_point_ok"]
        assert np.array_equal(a["pool_z"][first[ok]], a["or_z"][ok])
        # x^LP dünn: Zeilensummen = Nachfrage bei optimalem LP
        for s in np.flatnonzero(a["lp_ok"]):
            lo, hi = a["lp_x_ptr"][s], a["lp_x_ptr"][s + 1]
            served = np.bincount(a["lp_x_idx"][lo:hi] % inst.m, weights=a["lp_x_val"][lo:hi], minlength=inst.m)
            assert np.all(served >= inst.d[s] - 1e-6)
        if "neu_cut_id" in a:
            seen_cuts += a["neu_cut_id"].tolist()
        assert meta["master"]["n_pi_rows"] == meta["master"]["n_cuts"] == len(seen_cuts) - len(
            a["neu_cut_id"] if "neu_cut_id" in a else [])
    assert seen_cuts == list(range(len(sv.cuts)))


def test_datensatz_split_und_pruefungen(lauf, tmp_path):
    inst, sv = lauf
    loader = lambda name: (inst, None, None)            # noqa: E731
    out = build_dataset(sv.log.dir.parent, tmp_path, test=(inst.instance_id,), loader=loader)
    man = json.loads((out / "manifest.json").read_text())
    assert man["split"]["test"] == [inst.instance_id] and man["split"]["train"] == []
    d = load_split(out, "test")[inst.instance_id]
    info = man["instanzen"][inst.instance_id]
    assert info["pruefung"]["lb_geprueft"] > 0 and info["pruefung"]["lb_max_rel_abw"] < 1e-6
    assert info["pruefung"]["pool_inkonsistent"] == 0
    N = len(d["bsp_szenario"])
    assert N == info["beispiele"] > 0
    assert d["ziel_lam"].shape == (N, inst.n) and d["E16"].shape == (N, inst.m)
    assert np.all(d["ziel_hoehe"] >= d["ziel_hoehe_sb"])
    assert len(d["schritt_ptr"]) == N + 1 and d["schritt_ptr"][-1] == len(d["schritt_t"])
    # E29 nur ab k = 2, aus dem vorigen Lagrange-Anker desselben Szenarios
    assert not d["E29_maske"][d["bsp_k"] == 1].any()
    for j in np.flatnonzero(d["E29_maske"]):
        prev = np.flatnonzero((d["bsp_szenario"] == d["bsp_szenario"][j]) & (d["bsp_k"] == d["bsp_k"][j] - 1))
        assert np.array_equal(d["E29"][j], d["ziel_lam"][prev[0]])


def test_fortsetzen_erfasst_ab_checkpoint(tmp_path):
    inst = _inst()
    teil = BDD3Solver(inst, _cfg(variante="BDD1"), out_dir=tmp_path / "suite")
    teil.run()
    ck = load_checkpoint(find_checkpoint(teil.log.dir))
    n_vorher = sum(i["iterations"] for i in ck.state["phase_info"].values())
    fort = BDD3Solver(inst, Config.from_dict(ck.state["config"], variante="BDD3", max_iterationen=2),
                      out_dir=tmp_path / "suite", checkpoint=ck)
    fort.run()
    files = sorted((fort.log.dir / "anker").glob("*.npz"))
    meta, a = lade_anker(files[0])
    assert meta["phase"] == "LAGRANGE" and meta["master"]["source"] == "checkpoint"
    assert meta["master"]["n_pi_rows"] == len(ck.cuts)
    assert meta["ord"] == n_vorher + 1
    out = build_dataset(tmp_path / "suite", tmp_path / "ds", test=(), loader=lambda n: (inst, None, None))
    info = json.loads((out / "manifest.json").read_text())["instanzen"][inst.instance_id]
    assert len(info["laeufe"]) == 2 and info["phasen"]["LP"]["anker"] > 0 and info["lagrange_anker"] == 2
