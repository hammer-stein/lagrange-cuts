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


def _erg_pair(inst: str, lb10: float, lb13: float, ub10: float = 1.0, ub13: float = 1.0, t10: float = 3600.0, t13: float = 3600.0):
    return [
        dict(instanz=inst, _job=f"{inst}__bdd3_K3__g10__s0", wurzel={"BDD3": {"gap_lb_prozent": lb10, "gap_ub_prozent": ub10, "zeit_s": t10}}),
        dict(instanz=inst, _job=f"{inst}__bdd3_K3__g13__s0", wurzel={"BDD3": {"gap_lb_prozent": lb13, "gap_ub_prozent": ub13, "zeit_s": t13}}),
    ]


def test_entscheide_g10_vs_g13_waehlt_g13_nur_bei_klarem_vorteil():
    from cfls.s1b_g10_g13 import CHECK8, entscheide_g10_g13
    # G13 auf 7/8 klar besser (Delta LB = 0.50 pp, UB gleich) -> G13
    erg = []
    for idx, i in enumerate(CHECK8):
        erg += _erg_pair(i, lb10=2.5, lb13=2.0 if idx < 7 else 2.5, ub10=1.0, ub13=0.8)
    r = entscheide_g10_g13(erg, CHECK8)
    assert r["wahl"] == "G13" and r["major"] == 13 and r["siege_g13"] == 7

    # Kleiner Vorteil (Delta LB = 0.15 pp < 0.25) -> Standard G10
    erg_klein = []
    for i in CHECK8:
        erg_klein += _erg_pair(i, lb10=2.5, lb13=2.35, ub10=1.0, ub13=1.0)
    r2 = entscheide_g10_g13(erg_klein, CHECK8)
    assert r2["wahl"] == "G10" and r2["major"] == 10

    # UB deutlich schlechter -> Standard G10
    erg_ub = []
    for i in CHECK8:
        erg_ub += _erg_pair(i, lb10=2.5, lb13=2.0, ub10=0.5, ub13=1.5)
    r3 = entscheide_g10_g13(erg_ub, CHECK8)
    assert r3["wahl"] == "G10" and r3["major"] == 10
