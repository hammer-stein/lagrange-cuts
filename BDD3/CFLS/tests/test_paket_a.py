"""Einheitstests für die Wahlregel von CFL-S Paket A (cfls.paket.regel)."""
from __future__ import annotations

from cfls import paket as P


def _ea_fuellen(lücken: dict[str, dict[str, tuple[float, float, float]]]) -> list[dict]:
    """lücken[konfig][gruppe] = (BDD1_gap, BDD3_gap, BDD3_ub_gap) in Prozent."""
    out = []
    for k, je_g in lücken.items():
        for g, insts in P.GRUPPEN.items():
            b1, b3, ub3 = je_g[g]
            for i in insts:
                out.append(dict(
                    instanz=i,
                    konfig=k,
                    seed=0,
                    wurzel={
                        "BDD1": {"gap_lb_prozent": b1},
                        "BDD3": {"gap_lb_prozent": b3, "gap_ub_prozent": ub3},
                    },
                ))
    return out


def _paper_passend() -> dict[str, tuple[float, float, float]]:
    return {g: (d["BDD1"], d["BDD3"], P.PAPER_T4[g]) for g, d in P.PAPER_T1.items()}


def test_regel_waehlt_k2_bei_vorrang():
    p = _paper_passend()
    k1 = {g: (b1, b3 * 0.99, ub) for g, (b1, b3, ub) in p.items()}
    k3 = {g: (b1, b3 * 1.5, ub) for g, (b1, b3, ub) in p.items()}
    r = P.regel(_ea_fuellen({"K1": k1, "K2": p, "K3": k3}))
    assert r["wahl"] == "K2"


def test_regel_waehlt_k3_wenn_k1_k3_nah():
    p = _paper_passend()
    k2 = {g: (b1, b3 * 2.0, ub) for g, (b1, b3, ub) in p.items()}
    k1 = {g: (b1, b3 * 1.10, ub) for g, (b1, b3, ub) in p.items()}
    k3 = {g: (b1, b3 * 1.11, ub) for g, (b1, b3, ub) in p.items()}
    r = P.regel(_ea_fuellen({"K1": k1, "K2": k2, "K3": k3}))
    assert r["wahl"] == "K3"


def test_regel_verwirft_ungueltige_ub_oder_rangfolge():
    p = _paper_passend()
    bad_ub = {g: (b1, b3, 1.8) for g, (b1, b3, _) in p.items()}      # > 1,5 %
    bad_rk = {g: (b1, b1 + 0.5, ub) for g, (b1, _, ub) in p.items()} # BDD3 > BDD1
    r = P.regel(_ea_fuellen({"K1": bad_ub, "K2": bad_rk, "K3": p}))
    assert r["wahl"] == "K3"


def test_regel_halt_wenn_keine_gueltig():
    p = _paper_passend()
    bad = {g: (b1, b1 + 0.5, 2.0) for g, (b1, _, _) in p.items()}
    r = P.regel(_ea_fuellen({"K1": bad, "K2": bad, "K3": bad}))
    assert r["wahl"] is None


def test_jobs_a_teilmenge_und_gurobi_major(tmp_path):
    meta = dict(instanzen=["cap101", "cap103"], saaten=[0], konfigs=["K1", "K3"], gurobi_major=13)
    jobs = P.jobs_a(tmp_path, meta)
    assert len(jobs) == 4
    import json
    a = json.loads((jobs[0] / "auftrag.json").read_text(encoding="utf-8"))
    assert a["gurobi_major"] == 13
    assert a["konfig"] == "K1"
    gm = P._gruppenmittel({"cap101": 1.0, "cap103": 2.0}, teilmenge=True)
    assert gm["101–104"] == 1.5
    assert gm["111–114"] is None
    jb = P.jobs_b(tmp_path, meta, "K3")
    assert len(jb) == 2
    b = json.loads((jb[0] / "auftrag.json").read_text(encoding="utf-8"))
    assert b["gurobi_major"] == 13 and b["konfig"] == "K3" and b["ressourcen"] == "paper_full"
