"""[K19] Nachlauf N1–N6 und seine Felder im Datensatz."""
import json

import numpy as np
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.data import make_synthetic
from bdd3_cfls.datensatz import build_dataset, load_split
from bdd3_cfls.nachlauf import basis_rundung, run_suite, rundungen
from bdd3_cfls.results import Config, ResourceProfile

ROOT = ResourceProfile("test_root", 60.0, 60.0, 0.0, True)


def _inst():
    return make_synthetic(n=7, m=9, S=4, seed=2)


def _cfg(**kw):
    return Config.build("core", resource_profile=ROOT, e2=True, **kw)


@pytest.fixture(scope="module")
def nachlauf(tmp_path_factory):
    """Hauptlauf mit kappa = 2, Nachlauf bis kappa = 4, Vergleichslauf mit kappa = 4
    (delta0 = 1 an die Kostenskala der synthetischen Instanz angepasst, damit Suchen an kappa enden)."""
    inst = _inst()
    base = tmp_path_factory.mktemp("nl")
    BDD3Solver(inst, _cfg(kappa=2, delta0=1.0), out_dir=base / "suite").run()
    rep = run_suite(base / "suite", base / "nachlauf", kappa=4, parallel=1)
    ref = BDD3Solver(inst, _cfg(kappa=4, delta0=1.0), out_dir=base / "ref")
    ref.run()
    loader = lambda name: (inst, None, None)            # noqa: E731
    ds = build_dataset(base / "suite", base / "ds", test=(inst.instance_id,), loader=loader,
                       nachlauf=base / "nachlauf")
    ds_ref = build_dataset(base / "ref", base / "ds_ref", test=(inst.instance_id,), loader=loader)
    return inst, rep, ds, ds_ref


def test_rundungen_zulaessig_und_eindeutig():
    inst = _inst()
    y = np.array([0.9, 0.1, 0.5, 0.0, 0.3, 1.0, 0.2])
    Z = rundungen(y, inst.u, inst.D_max, np.random.default_rng(0))
    assert len({z.tobytes() for z in Z}) == len(Z) >= 2
    assert np.all(Z @ inst.u >= inst.D_max - 1e-6)
    z0 = basis_rundung(y, inst.u, inst.D_max)
    assert z0 @ inst.u >= inst.D_max - 1e-6 and z0[0] == z0[5] == 1


def test_nachlauf_pruefungen(nachlauf):
    inst, rep, ds, _ = nachlauf
    assert all(r["status"] == "fertig" for r in rep["instanzen"].values())
    info = json.loads((ds / "manifest.json").read_text())["instanzen"][inst.instance_id]
    c = info["nachlauf"]["pruefung"]
    assert c["n1_wert_max_rel_abw"] < 1e-6
    assert c["bound_verletzung_max_rel"] < 1e-9           # Q_s(z) - lambda^T z >= L(lambda) für alle Schritte
    assert c["n6_fortgesetzt"] > 0 and c["n6_pruef_max_abw"] < 1e-9
    assert c["n5_kandidaten"] > 0 and c["n5_hauptlauf_max_rel_abw"] < 1e-9


def test_kappa_fortsetzung_gleich_vergleichslauf(nachlauf):
    """Labels nach Fortsetzung kappa 2 -> 4 = Labels eines Laufs mit kappa = 4 (erster Lagrange-Anker)."""
    inst, _, ds, ds_ref = nachlauf
    d = load_split(ds, "test")[inst.instance_id]
    r = load_split(ds_ref, "test")[inst.instance_id]
    a, b = d["bsp_k"] == 1, r["bsp_k"] == 1
    assert np.array_equal(d["bsp_szenario"][a], r["bsp_szenario"][b])
    assert d["ziel50_maske"][a].all()
    np.testing.assert_allclose(d["ziel50_hoehe"][a], r["ziel_hoehe"][b], rtol=1e-12)
    np.testing.assert_allclose(d["ziel50_lam"][a], r["ziel_lam"][b], rtol=1e-9, atol=1e-9)
    assert np.all(d["ziel50_hoehe"] >= d["ziel_hoehe"])


def test_datensatz_felder(nachlauf):
    inst, _, ds, _ = nachlauf
    d = load_split(ds, "test")[inst.instance_id]
    N, n = len(d["bsp_szenario"]), inst.n
    assert d["E09"].shape == d["E14"].shape == (N, n) and d["E09_maske"].all()
    for key in ("E22", "E23"):
        assert len(d[f"{key}_ptr"]) == N + 1 and d[f"{key}_ptr"][-1] == len(d[f"{key}_q"]) == len(d[f"{key}_z"])
    assert len(d["schritt50_ptr"]) == N + 1 and d["schritt50_ptr"][-1] == len(d["schritt50_t"])
    assert np.all(d["schritt50_t"] > 2)
    # E23 nur aus früher bearbeiteten Szenarien
    assert not np.isin(d["E23_quelle_sz"][d["E23_ptr"][0]:d["E23_ptr"][1]], d["bsp_szenario"][0]).any()
    # E14: Grenzkosten des Öffnens <= 0, Kandidaten vollständig bewertet
    assert np.all(d["E14"][d["E14_maske"]] <= 1e-6)
    assert d["kand_q"].shape == (len(d["kand_z"]), inst.S) and np.all(d["E24_anzahl"] >= 1)
    assert np.all(d["kosten_n2_lps"] > 0) and np.all(np.isfinite(d["kosten_n1_runtime"]))
