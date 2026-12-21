"""P0.5 Schritt 7: Komitee im Solver. Mittel der Netze, Spalten passend zum Datensatz, Lauf mit Komitee gültig und
gezählt, CLI, Wirte, fortgesetzte Läufe gesperrt. (Netze hier mit Zufallsgewichten: nur Funktion.)"""
import json

import numpy as np
import pytest

from bdd3_cfls import cli
from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.beispiele import auswahl_spalten, beispiele_aus_lauf
from bdd3_cfls.checkpoint import find_checkpoint
from bdd3_cfls.data import load_bodur, make_instance
from bdd3_cfls.komitee import Komitee
from bdd3_cfls.merkmale import eingaben, spalten
from bdd3_cfls.netz_numpy import NetzNumpy, speichern
from bdd3_cfls.results import WIRTE, Config, ResourceProfile

ROOT = ResourceProfile("test_root", 120.0, 120.0, 0.0, True)
AUSWAHL = ("Q:kosten2_mittel", "L:auslastung", "H:sb_abstand", "G:log_q", "G:log_n")
B = 64


def _netz(pfad, seed, auswahl=AUSWAHL, skala=0.05):
    rng = np.random.default_rng(seed)
    alle_t, alle_g = spalten()
    ts = [c for c in alle_t if c.startswith("F:") or c in auswahl]
    gs = [c for c in alle_g if c in auswahl]
    d = len(ts) + len(gs)
    w = {}
    lin = lambda name, a, b: w.update({f"{name}.weight": rng.normal(scale=skala, size=(a, b)),   # noqa: E731
                                       f"{name}.bias": rng.normal(scale=skala, size=a)})
    lin("ein.0", B, d), lin("ein.2", B, B)
    for k in range(2):
        lin(f"bloecke.{k}.mlp.0", B, 3 * B), lin(f"bloecke.{k}.mlp.2", B, B)
        w[f"bloecke.{k}.norm.weight"], w[f"bloecke.{k}.norm.bias"] = np.ones(B), np.zeros(B)
    lin("aus.0", B, B), lin("aus.2", 1, B)
    norm = {"norm_ms": np.zeros(len(ts)), "norm_ss": np.ones(len(ts)), "norm_mg": np.zeros(len(gs)),
            "norm_sg": np.ones(len(gs))}
    return speichern(pfad, w, norm, {"bloecke": 2, "auswahl": list(auswahl), "spalten_token": ts, "spalten_global": gs})


@pytest.fixture(scope="module")
def netze(tmp_path_factory):
    d = tmp_path_factory.mktemp("netze")
    return [str(_netz(d / f"m{j}.npz", j)) for j in range(3)]


def _klein():
    base, _ = load_bodur("cap101-b2")
    return make_instance("cap101-b2_S6", base.f, base.u, base.c, base.r_raw[:6])


def test_mittel_und_gleiche_netze(netze, tmp_path):
    inst = _klein()
    sv = BDD3Solver(inst, Config.build("core", resource_profile=ROOT, e2=True, max_iterationen=2))
    sv.mitschnitt = True
    sv.run()
    z = sv.ws.verlauf.mitschnitt[0][2]
    k3 = Komitee(netze, inst)
    xs, xg = k3.eingaben(z)
    einzeln = [NetzNumpy(p).steigung(z.lam_ref, z.q_lp, xs, xg, z.y) for p in netze]
    assert np.allclose(k3.lam(z), np.mean(einzeln, axis=0))
    k1 = Komitee([netze[0]] * 3, inst)
    assert np.allclose(k1.lam(z), einzeln[0])
    ganz = (z.y <= 0) | (z.y >= 1)                    # Konvention 12: ganzzahlige Koordinaten behalten lambda_ref
    assert ganz.any() and np.allclose(k3.lam(z)[ganz], z.lam_ref[ganz], rtol=1e-14, atol=0)   # Mittel: Rundung
    assert not np.allclose(k3.lam(z)[~ganz], z.lam_ref[~ganz])


def test_spalten_wie_im_datensatz(netze, tmp_path):
    """Die Eingaben des Komitees sind genau die Spalten, die das Training aus dem Datensatz nimmt."""
    inst = _klein()
    sv = BDD3Solver(inst, Config.build("core", resource_profile=ROOT, e2=True, max_iterationen=2), out_dir=tmp_path)
    sv.mitschnitt = True
    sv.run()
    b = beispiele_aus_lauf(sv.log.dir, inst)
    ti, gi = auswahl_spalten(b["meta"], AUSWAHL)
    k = Komitee(netze, inst)
    by = {(f"LAGRANGE-{kk}", int(s)): e for e, (kk, s) in enumerate(zip(b["k"], b["s"]))}
    geprueft = 0
    for aid, s, z in sv.ws.verlauf.mitschnitt:
        if (aid, s) in by:
            e = by[(aid, s)]
            xs, xg = k.eingaben(z)
            assert np.allclose(xs, b["xs"][e][:, ti], rtol=1e-6, atol=1e-6)
            assert np.allclose(xg, b["xg"][e][gi], rtol=1e-6, atol=1e-6)
            geprueft += 1
    assert geprueft > 0


def test_falsche_spalten_abgelehnt(tmp_path, netze):
    anders = str(_netz(tmp_path / "x.npz", 9, auswahl=("Q:kosten2_mittel",)))
    with pytest.raises(ValueError):
        Komitee([netze[0], netze[1], anders], _klein())


@pytest.mark.parametrize("wirt", ["pur", "warmstart", "allecuts"])
def test_lauf_mit_komitee(netze, tmp_path, wirt):
    inst = _klein()
    cfg = Config.build("core", resource_profile=ROOT, e2=True, max_iterationen=3, komitee=tuple(netze), **WIRTE[wirt])
    sv = BDD3Solver(inst, cfg, out_dir=tmp_path)
    s = sv.run()
    assert s["status"] == "completed_root" and s["lb_root"] <= s["ub"] + 1e-6
    assert s["komitee"]["vorhersagen"] > 0 and s["komitee"]["sekunden"] > 0
    assert s["komitee"]["vorhersagen"] == sum(1 for e in map(json.loads, open(sv.log.dir / "iterations.jsonl"))
                                             if e.get("event") == "inner" and e.get("kind") == "NETZ")
    assert "_KOMITEE" in sv.log.dir.name


def test_cli_und_fortsetzen_gesperrt(netze, tmp_path):
    cli.main(["run", "synthetic:6,8,4,1", "--resources", "correctness", "--root-only", "--komitee", *netze,
              "--out", str(tmp_path / "a")])
    runs = list((tmp_path / "a").rglob("manifest.json"))
    assert len(runs) == 1 and json.loads(runs[0].read_text())["config"]["komitee"] == netze
    teil = BDD3Solver(make_instance("x", *(_klein().f, _klein().u, _klein().c, _klein().r_raw)),
                      Config.build("core", "correctness", e2=True, root_only=True, variante="BDD1",
                                   komitee=tuple(netze)), out_dir=tmp_path / "b")
    teil.run()
    assert cli.main(["fortsetzen", str(find_checkpoint(teil.log.dir)), "--out", str(tmp_path / "c")]) == 1
