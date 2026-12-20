"""Checkpoint am Ende einer Wurzelphase und Fortsetzen ([K17]).

Ein Checkpoint enthält alles, was ein neuer Prozess braucht, um mit der nächsten
Wurzelphase genau dort weiterzumachen, wo der ursprüngliche Lauf stand:
    * alle Cuts des Masters in Einfügereihenfolge (Szenario, Art, a, lambda, Anker),
    * Schranken, beste Lösung, Phaseninfos, Zähler, verbrauchte Zeit, E2-Pool,
    * den zuletzt gelösten Masterpunkt (= nächster Anker) mit seinen Dualwerten ([K18]) und
    * die Simplex-Basen von Master, Kopie-LP und FEAS-LP (gleicher Warmstart).
Nicht gesichert wird der interne Zustand des binären Oracles; die MILPs werden
mit MIPGap 0 gelöst, ihr Wert L hängt davon nicht ab.

Datei: <laufordner>/checkpoint_<PHASE>.npz (komprimiert, ohne Pickle).
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

import gurobipy as gp
import numpy as np

from .cuts import KINDS, Cut
from .oracles import MasterResult
from .results import INF, VARIANTS, finite_or_none

VERSION = 1
PHASES = VARIANTS["BDD3"]


@dataclass
class Checkpoint:
    state: dict
    cuts: list[Cut]
    bases: dict          # Modellname -> (VBasis, CBasis)
    source: str          # Pfad der Datei

    @property
    def phase(self) -> str:
        return self.state["phase"]


# ---------------------------------------------------------------------------
# Simplex-Basis lesen und setzen (fehlt, wenn das Modell zuletzt nicht optimal war).
# ---------------------------------------------------------------------------
def _basis(model: gp.Model):
    model.update()          # sonst fehlen nie gelöstem Modell (z. B. FEAS-LP) Variablen und Zeilen
    try:
        return (np.asarray(model.getAttr("VBasis", model.getVars()), np.int8),
                np.asarray(model.getAttr("CBasis", model.getConstrs()), np.int8))
    except gp.GurobiError:  # keine Basis vorhanden
        return None


def _set_basis(model: gp.Model, basis) -> None:
    model.update()
    model.setAttr("VBasis", model.getVars(), basis[0].tolist())
    model.setAttr("CBasis", model.getConstrs(), basis[1].tolist())


# ---------------------------------------------------------------------------
# Sichern
# ---------------------------------------------------------------------------
def save_checkpoint(path: Path, solver, phase: str, mres: MasterResult) -> None:
    sv = solver
    pool = None if sv.pool is None else {
        "counts": {k.hex(): v for k, v in sv.pool.counts.items()},
        "evaluated": sorted(k.hex() for k in sv.pool.evaluated)}
    state = {
        "version": VERSION, "phase": phase, "instance": sv.inst.instance_id,
        "model_sha256": sv.model_hash, "config": sv.cfg.describe(), "elapsed": sv.deadline.elapsed(),
        "lb_root": finite_or_none(sv.lb_root), "lb_global": finite_or_none(sv.lb_global),
        "ub": finite_or_none(sv.ub), "ub_root": finite_or_none(sv.ub_root),
        "y_best": None if sv.y_best is None else sv.y_best.tolist(),
        "phase_info": sv.phase_info, "inner_stats": sv.inner_stats, "counters": asdict(sv.counters),
        "timing": sv.timing, "diagnostics": sv.diagnostics, "pool": pool,
        "master": {"status": mres.status, "y": mres.y.tolist(), "theta": mres.theta.tolist(),
                   "objective": mres.objective, "lower_bound": mres.lower_bound, "ok": mres.ok,
                   "runtime": mres.runtime, "pi_cap": mres.pi_cap, "work": mres.work,
                   "iterations": mres.iterations, "reason": mres.reason},
    }
    cuts = sv.cuts
    arrays = {
        "state": np.array(json.dumps(state, allow_nan=False)),
        "cut_scenario": np.array([c.scenario for c in cuts], np.int32),
        "cut_kind": np.array([KINDS.index(c.kind) for c in cuts], np.int8),
        "cut_intercept": np.array([c.intercept for c in cuts], float),
        "cut_slope": np.array([c.slope for c in cuts], float).reshape(len(cuts), sv.inst.n),
        "cut_anchor": np.array([c.anchor for c in cuts], float).reshape(len(cuts), sv.inst.n),
    }
    if mres.pi_rows is not None:                  # [K18] Duale des Master-Solves, der den nächsten Anker erzeugt
        arrays["master_pi_rows"], arrays["master_rc_y"] = mres.pi_rows, mres.rc_y
    for name, model in (("master", sv.master.model), ("copy_lp", sv.ws.lp.model), ("feas_lp", sv.ws.feas.model)):
        b = _basis(model)
        if b is not None:
            arrays[f"vbasis_{name}"], arrays[f"cbasis_{name}"] = b
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as fh:          # atomar: erst vollständig schreiben, dann umbenennen
        np.savez_compressed(fh, **arrays)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Laden und Fortsetzen
# ---------------------------------------------------------------------------
def find_checkpoint(path: Path | str) -> Path | None:
    """Datei direkt, sonst im Laufordner den Checkpoint der spätesten Phase."""
    path = Path(path)
    if path.is_file():
        return path
    found = [p for p in path.glob("checkpoint_*.npz") if p.stem.split("_", 1)[1] in PHASES]
    return max(found, key=lambda p: PHASES.index(p.stem.split("_", 1)[1]), default=None)


def load_checkpoint(path: Path | str) -> Checkpoint:
    path = Path(path)
    with np.load(path, allow_pickle=False) as f:
        state = json.loads(str(f["state"]))
        if state["version"] != VERSION:
            raise ValueError(f"Checkpoint-Version {state['version']} statt {VERSION}: {path}")
        cuts = [Cut(int(s), KINDS[int(k)], float(a), sl.copy(), an.copy(), {"source": "checkpoint"})
                for s, k, a, sl, an in zip(f["cut_scenario"], f["cut_kind"], f["cut_intercept"],
                                           f["cut_slope"], f["cut_anchor"])]
        bases = {n: (f[f"vbasis_{n}"], f[f"cbasis_{n}"]) for n in ("master", "copy_lp", "feas_lp")
                 if f"vbasis_{n}" in f.files}
        if "master_pi_rows" in f.files:           # [K18]; ältere Checkpoints ohne Duale
            state["master"]["pi_rows"], state["master"]["rc_y"] = f["master_pi_rows"], f["master_rc_y"]
    return Checkpoint(state, cuts, bases, str(path))


def _num(v, default: float) -> float:
    return default if v is None else float(v)


def restore(solver, ck: Checkpoint) -> MasterResult:
    """Zustand in einen frisch gebauten Solver (`_build`) übernehmen; liefert den
    gespeicherten Masterpunkt als Anker der ersten fortgesetzten Iteration."""
    sv, s = solver, ck.state
    if s["instance"] != sv.inst.instance_id or s["model_sha256"] != sv.model_hash:
        raise ValueError(f"Checkpoint gehört zu {s['instance']}, nicht zu {sv.inst.instance_id}")
    sv.lb_root, sv.lb_global = _num(s["lb_root"], -INF), _num(s["lb_global"], -INF)
    sv.ub, sv.ub_root = _num(s["ub"], INF), _num(s["ub_root"], INF)
    sv.y_best = None if s["y_best"] is None else np.asarray(s["y_best"], float)
    sv.phase_info, sv.inner_stats, sv.diagnostics = s["phase_info"], s["inner_stats"], s["diagnostics"]
    sv.timing = {**s["timing"], "model_build_fortsetzen": sv.timing["model_build"]}
    for k, v in s["counters"].items():           # gleiche Instanz, die ws.counters referenziert
        setattr(sv.counters, k, v)
    if sv.pool is not None and s["pool"] is not None:
        sv.pool.counts = {bytes.fromhex(k): v for k, v in s["pool"]["counts"].items()}
        sv.pool.evaluated = {bytes.fromhex(k) for k in s["pool"]["evaluated"]}
    sv.ws.vorige = {int(k): np.asarray(v, float) for k, v in s.get("vorige", {}).items()}   # nur aus Ankerdateien
    for cut in ck.cuts:
        sv.master.add_cut(cut)
        sv.cuts.append(cut)
    for name, model in (("master", sv.master.model), ("copy_lp", sv.ws.lp.model), ("feas_lp", sv.ws.feas.model)):
        if name in ck.bases:
            _set_basis(model, ck.bases[name])
    m = s["master"]
    if m["y"] is None:                            # Checkpoint aus Ankerdateien ohne Masterpunkt
        return MasterResult(m["status"], 0.0)
    return MasterResult(m["status"], m.get("runtime", 0.0), y=np.asarray(m["y"], float),
                        theta=np.asarray(m["theta"], float), objective=m["objective"],
                        lower_bound=m["lower_bound"], ok=m["ok"], reason=m.get("reason", ""),
                        pi_rows=m.get("pi_rows"), pi_cap=m.get("pi_cap"), rc_y=m.get("rc_y"),
                        work=m.get("work"), iterations=m.get("iterations"))


# ---------------------------------------------------------------------------
# Checkpoint mitten in Phase 3 aus den Ankerdateien ([K18]) zusammensetzen
# ---------------------------------------------------------------------------
def checkpoint_aus_ankern(run_dir: Path | str) -> Path:
    """Zustand nach dem letzten vollständigen Lagrange-Anker eines Laufs: checkpoint_SB plus alle Cuts,
    Pool-Zählungen und Bewertungen der Lagrange-Ankerdateien bis dorthin; der nächste Masterpunkt ist der
    Master-Solve, der in der folgenden Ankerdatei (unvollständiger Anker oder ENDE) protokolliert ist.
    Ein Nachlauf setzt damit die Phase fort, ohne die vorhandenen Anker neu zu rechnen.
    Nicht nachgeführt: Zähler, Zeiten und inner_stats (Stand SB) sowie die Master-Basis (kalter Start).
    Datei: <laufordner>/checkpoint_LAGRANGE_k<k>.npz"""
    from .erfassung import lade_anker
    from .extensions import CandidatePool

    run_dir = Path(run_dir)
    with np.load(run_dir / "checkpoint_SB.npz", allow_pickle=False) as f:
        arrays = {k: f[k] for k in f.files if not k.endswith("_master") and not k.startswith("master_")}
        state = json.loads(str(f["state"]))
    dateien = [(lade_anker(p), p) for p in sorted((run_dir / "anker").glob("*.npz"))]
    lag = [x for x in dateien if x[0][0]["phase"] == "LAGRANGE"]
    k = next((i for i, ((m, _), _) in enumerate(lag) if not m["vollstaendig"]), len(lag))
    if k == 0:
        raise ValueError(f"kein vollständiger Lagrange-Anker in {run_dir}")
    fertig = lag[:k]
    ord_k = fertig[-1][0][0]["ord"]
    naechste = next((x for x in dateien if x[0][0]["ord"] == ord_k + 1), None)   # fehlt bei Abbruch im Anker k+1

    # Cuts in Einfügereihenfolge
    neu = {key: [arrays[key]] for key in ("cut_scenario", "cut_kind", "cut_intercept", "cut_slope", "cut_anchor")}
    n_cuts = len(arrays["cut_scenario"])
    for (_, a), p in fertig:
        ids = a.get("neu_cut_id", np.zeros(0, np.int32))
        if not np.array_equal(ids, np.arange(n_cuts, n_cuts + len(ids))):
            raise ValueError(f"Cut-IDs nicht fortlaufend in {p.name}")
        neu["cut_scenario"].append(a["neu_cut_szenario"].astype(np.int32))
        neu["cut_kind"].append(np.array([KINDS.index(str(t)) for t in a["neu_cut_kind"]], np.int8))
        for key in ("intercept", "slope", "anchor"):
            neu[f"cut_{key}"].append(a[f"neu_cut_{key}"])
        n_cuts += len(ids)
    if naechste is not None:
        (meta_n, arr_n), datei_n = naechste
    if naechste is not None and (meta_n["master"] is None or meta_n["master"]["n_cuts"] != n_cuts):
        raise ValueError(f"{datei_n.name}: Master mit {meta_n['master'] and meta_n['master']['n_cuts']} Cuts, "
                         f"rekonstruiert {n_cuts}")
    arrays.update({key: np.concatenate(v) for key, v in neu.items()})

    # E2-Pool: jeder belegte Oracle-Punkt zählt, jede Bewertung markiert
    pool = CandidatePool(state["config"]["e2_tau"])
    pool.counts = {bytes.fromhex(h): c for h, c in state["pool"]["counts"].items()}
    pool.evaluated = {bytes.fromhex(h) for h in state["pool"]["evaluated"]}
    for (_, a), _p in fertig:
        for z, ok in zip(a["or_z"], a["or_point_ok"]):
            if ok:
                key = pool.key(z)
                pool.counts[key] = pool.counts.get(key, 0) + 1
        for z, quelle in zip(a.get("bw_z", ()), a.get("bw_quelle", ())):
            if str(quelle) == "e2_pool":
                pool.evaluated.add(pool.key(z))
    state["pool"] = {"counts": {key.hex(): c for key, c in pool.counts.items()},
                     "evaluated": sorted(key.hex() for key in pool.evaluated)}

    # Schranken, beste Lösung und Phasenzustand aus dem Ereignisprotokoll bis zum Ende von Anker k
    anker_id, y_anker, offen, ub, y_best = f"LAGRANGE-{k}", None, None, state["ub"], state["y_best"]
    for line in open(run_dir / "iterations.jsonl", encoding="utf-8"):
        e = json.loads(line)
        if e["event"] == "anker":
            y_anker = e["y"]
        elif e["event"] == "ub" and e["elapsed"] > state["elapsed"]:
            ub = e["value"]
            if e["source"] == "e2_pool":
                offen = ub
            else:
                y_best = y_anker
        elif e["event"] == "pool_evaluation" and offen is not None and e["improved"]:
            if abs(e["ub"] - offen) > 1e-9 * abs(offen):
                raise ValueError("UB-Ereignis ohne passende Pool-Bewertung")
            y_best, offen = e["z"], None
        elif e["event"] == "iteration" and e["anchor_id"] == anker_id:
            it = e
            break
    else:
        raise ValueError(f"Iteration {anker_id} fehlt im Protokoll")
    if offen is not None or abs(it["ub"] - ub) > 1e-9 * abs(ub):
        raise ValueError(f"UB {ub} passt nicht zu {it['ub']}")
    sb = state["phase_info"]["SB"]
    state["phase_info"]["LAGRANGE"] = {"start": sb["end"], "iterations": k, "lb_start": sb["lb_end"],
                                       "laufend": True, "stagnation": it["stagnation"]}
    # Startregel vorige: Steigung des am letzten Anker je Szenario gewählten Cuts (beste Höhe, erster Schritt bei
    # Gleichstand, wie best_at_anchor und das Label ziel_lam in datensatz.py)
    vorige = {}
    for (_, a), _p in fertig:
        for s in np.unique(a["or_szenario"]):
            rows = np.flatnonzero(a["or_szenario"] == s)
            rows = rows[np.argsort(a["or_t"][rows], kind="stable")]
            h = a["or_hoehe"][rows]
            hb = np.where(np.isfinite(h), h, -np.inf)
            b = int(np.argmax(hb))
            if np.isfinite(hb[b]):
                vorige[str(int(s))] = np.asarray(a["or_lam"][rows[b]], float).tolist()
    state["vorige"] = vorige
    state.update(phase="LAGRANGE", elapsed=it["elapsed"], lb_root=it["lb_after"], ub=ub,
                 ub_root=min(ub, state["ub_root"]), y_best=y_best,
                 aus_ankern={"lagrange_anker": k, "naechste_datei": None if naechste is None else datei_n.name})
    path = run_dir / f"checkpoint_LAGRANGE_k{k}.npz"
    if naechste is None:                         # ohne Datei des nächsten Ankers: Master wird neu gelöst
        state["master"] = {"status": "neu_loesen", "y": None}
        arrays.update(state=np.array(json.dumps(state, allow_nan=False)))
        return _schreibe(path, arrays)

    # Masterpunkt des nächsten Ankers
    sc = dict(zip(meta_n["master"]["scalars"], arr_n["master_scalars"].tolist()))
    pi = np.zeros(meta_n["master"]["n_pi_rows"])
    pi[arr_n["master_pi_cut_id"]] = arr_n["master_pi"]
    nan = lambda v: None if v != v else v                                        # noqa: E731
    punkt = "y_master" in arr_n                  # ENDE-Datei: nur Duale, Masterpunkt wird neu gelöst
    state["master"] = {"status": meta_n["master"]["status"], "y": arr_n["y_master"].tolist() if punkt else None,
                       "theta": arr_n["theta"].tolist() if punkt else None, "objective": nan(sc["objective"]),
                       "lower_bound": nan(sc["lower_bound"]), "ok": meta_n["master"]["ok"],
                       "runtime": nan(sc["runtime"]), "pi_cap": nan(sc["pi_cap"]), "work": nan(sc["work"]),
                       "iterations": nan(sc["iterations"]), "reason": meta_n["master"]["reason"]}
    arrays.update(state=np.array(json.dumps(state, allow_nan=False)), master_pi_rows=pi,
                  master_rc_y=arr_n["master_rc_y"])
    return _schreibe(path, arrays)


def _schreibe(path: Path, arrays: dict) -> Path:
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as fh:
        np.savez_compressed(fh, **arrays)
    os.replace(tmp, path)
    return path
