"""Äußere Steuerung: Wurzelphasen LP -> SB -> LAGRANGE und Branch-and-Cut (S4; B4.1–B4.9).

Zustände (B4.8): INITIALIZE -> ROOT_LP -> ROOT_SB -> ROOT_LAGRANGE -> TREE -> FINISHED.
Root-only lässt TREE aus; Ressourcenabbruch ist aus jedem Zustand möglich.
Am Ende jeder Wurzelphase außer der letzten entsteht ein Checkpoint, ab dem ein
neuer Lauf die folgenden Phasen fortsetzen kann ([K17], checkpoint.py).

Übersicht eines Laufs (`BDD3Solver.run`):
    1. INITIALIZE  Umgebungen und Modelle bauen, all-open vollständig bewerten (Start-UB).
    2. ROOT_*      je Phase äußere Iterationen bis drei Iterationen ohne LB-Verbesserung.
    3. TREE        binärer Master mit allen Wurzelcuts, MIPSOL-Callback mit klassischen Cuts.
    4. FINISHED    Schranken, Status und Messwerte in summary.json.
"""
from __future__ import annotations

import math
import platform
import sys
import time
from pathlib import Path

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from . import __version__
from .checkpoint import Checkpoint, restore, save_checkpoint
from .cuts import Cut, best_at_anchor, cut_lhs, violation
from .data import Instance, Reference, build_manifest
from .erfassung import Erfassung
from .extensions import CandidatePool, e1_select, inner_mip_gap
from .lagrangian import local_search, sb_cut
from .merkmale import Verlauf
from .netzstart import NetzStart
from .models import BinaryOracle, CopyLP, FeasLP, Master, get_values, make_env
from .oracles import (Workspace, classic_evaluation, evaluate_candidate, solve_master_lp,
                      status_name)
from .results import (INF, VARIANTS, BoundError, Config, Counters, Deadline, RunAbort, RunLog, Status,
                      eps_cut, finite_or_none, gap_reached, global_gap, lb_improved, peak_rss_mib)

PHASES = VARIANTS["BDD3"]
NEAR_BINARY = 1e-6   # Abstand, ab dem ein Masterpunkt als binär behandelt wird


def snap_binary(y: np.ndarray, inst: Instance) -> tuple[np.ndarray, bool]:
    """Nahezu ganzzahligen Punkt auf den tatsächlich verwendeten binären Vektor
    festlegen (B4.1); nur wenn dieser die Gesamtkapazität erfüllt."""
    y_bin = np.round(y)
    if np.max(np.abs(y - y_bin), initial=0.0) <= NEAR_BINARY \
            and inst.u @ y_bin >= inst.D_max - 1e-6 * max(1.0, inst.D_max):
        return y_bin, True
    return y, False


def abort_from_gurobi(exc: gp.GurobiError) -> RunAbort:
    """Gurobi-Fehler auf unterscheidbare Ausgänge abbilden (B2.4, B6.4)."""
    if exc.errno == 10010:     # Modell zu groß für die größenbeschränkte Lizenz
        return RunAbort(Status.LICENSE_ERROR, f"Lizenzgrenze: {exc}")
    if exc.errno in (10009,):  # keine/ungültige Lizenz
        return RunAbort(Status.LICENSE_ERROR, f"Lizenzfehler: {exc}")
    if exc.errno == 10001:     # Speicher
        return RunAbort(Status.MEMORY_LIMIT, f"Speicher: {exc}")
    return RunAbort(Status.NUMERICAL_FAILURE, f"Gurobi-Fehler {exc.errno}: {exc}")


class BDD3Solver:
    def __init__(self, inst: Instance, cfg: Config, out_dir=None, run_name: str | None = None,
                 data_manifest: dict | None = None, reference: Reference | None = None,
                 checkpoint: Checkpoint | None = None):
        self.inst = inst
        self.cfg = cfg
        self.reference = reference
        self.checkpoint = checkpoint          # gesetzt: Lauf setzt nach checkpoint.phase fort [K17]
        variant = "" if cfg.variante == "BDD3" else f"_{cfg.variante}"
        resumed = "" if checkpoint is None else f"_ab_{checkpoint.phase}"
        netz = "" if not cfg.netz else "_NETZPUR" if cfg.netz_pur else "_NETZ" + ("" if cfg.kappa == 10 else f"_k{cfg.kappa}")
        start = "" if not cfg.start else f"_START_{cfg.start}"
        start += (f"_SPANN{cfg.spann}" if cfg.spann else "") + ("_ALLECUTS" if cfg.alle_cuts else "")
        start += ("_KOMITEE" if cfg.komitee else "") + (f"_seed{cfg.seed}" if cfg.seed else "")
        start += "" if cfg.delta0 == Config().delta0 else f"_delta{cfg.delta0:g}"    # δ₀ abweichend von [K12]
        name = run_name or f"{inst.instance_id}_{cfg.method.name}_{cfg.resources.name}{variant}{resumed}{netz}{start}"
        self.log = RunLog(out_dir, name)
        self.data_manifest = data_manifest or build_manifest(inst)
        self.model_hash = self.data_manifest["model_sha256"]
        self.counters = Counters()
        # Globale Schranken (B6.2): nur zertifizierte bzw. vollständig geprüfte Werte
        self.lb_root = -INF
        self.lb_global = -INF
        self.ub = INF
        self.ub_root = INF          # beste geprüfte UB am Ende der Wurzel (Abschnitt 8.3)
        self.y_best: np.ndarray | None = None
        self.cuts: list[Cut] = []
        self.status: str | None = None
        self.message = ""
        self.state = "INITIALIZE"
        self.phase_info: dict[str, dict] = {}
        self.inner_stats = {"searches": 0, "updates": 0, "stop_reasons": {}, "best_lift": 0.0}
        self.timing = {"model_build": 0.0, "initial_ub": 0.0}
        self.tree_info: dict = {}
        self.diagnostics: list[str] = []
        self.pool = CandidatePool(cfg.e2_tau) if cfg.method.e2_pool else None
        self.erfassung: Erfassung | None = None     # [K18] nur mit Ergebnisordner
        self._master_letzt = (None, 0)              # P0.5: letzter Master-Solve und Zahl der Cuts dabei
        self.mitschnitt = False                     # P0.5: Merkmalszustände in ws.verlauf.mitschnitt sammeln

    # ======================================================================
    # Öffentlicher Einstieg
    # ======================================================================
    def run(self) -> dict:
        cfg, ck = self.cfg, self.checkpoint
        self.deadline = Deadline(cfg.resources.total_seconds, cfg.resources.root_seconds,
                                 elapsed=0.0 if ck is None else ck.state["elapsed"])
        self.log.clock = self.deadline.elapsed                       # [K18] P11
        if self.log.dir is not None and cfg.erfassung:
            self.erfassung = Erfassung(self.log.dir, self.inst, self.deadline.elapsed)
        self.log.write_json("manifest.json", self._manifest())
        self.log.event("start", instance=self.inst.instance_id, profile=cfg.method.name,
                       resources=cfg.resources.name)
        try:
            if ck is None:
                self._initialize()
                self._root()
            else:
                self._build()
                mres = restore(self, ck)
                if mres.y is None:
                    mres = self._solve_master()
                self.log.event("resume", checkpoint=ck.source, phase=ck.phase, elapsed=self.deadline.elapsed())
                if self.ws.netz is not None and cfg.netz_pur:      # Input SB:R am ersten Anker wie im Training
                    quelle = self.ws.netz.z_aus_lauf(Path(ck.source).parent)
                    self.log.event("netz_z_start", quelle=quelle, szenarien=len(self.ws.netz.z_letzt))
                self._master_letzt = (mres, len(self.cuts))
                if self.erfassung is not None:       # Ankernummern laufen über den Checkpoint fort
                    self.erfassung.ord = sum(i["iterations"] for i in self.phase_info.values())
                    self.erfassung.master_solve(mres, len(self.cuts), source="checkpoint")
                self._root(mres, after=ck.phase)
            if self.status is None and not cfg.is_root_only:
                self._tree()
            if self.status is None:
                self.status = Status.TIME_LIMIT if self.deadline.expired() else Status.COMPLETED_ROOT
        except RunAbort as exc:
            self._abort(exc)
        except gp.GurobiError as exc:
            self._abort(abort_from_gurobi(exc))
        except BoundError as exc:
            self._abort(RunAbort(Status.NUMERICAL_FAILURE, str(exc)))
        finally:
            if self.erfassung is not None:
                try:
                    self.erfassung.ende()
                except Exception as exc:   # Erfassung darf den Abschluss nicht verhindern
                    self.diagnostics.append(f"Erfassung: {exc!r}")
            self.state = "FINISHED"
            summary = self._summary()
            self.log.write_json("summary.json", summary)
            self.log.event("finished", status=self.status)
            self.log.close()
            self._dispose()
        return summary

    def _abort(self, exc: RunAbort) -> None:
        self.status, self.message = exc.status, str(exc)
        self.log.event("abort", status=exc.status, message=str(exc), state=self.state)

    # ======================================================================
    # 1. INITIALIZE (B4.8 Punkt 1, B6.7)
    # ======================================================================
    def _initialize(self) -> None:
        inst = self.inst
        if inst.u.sum() < inst.D_max:
            raise RunAbort(Status.INFEASIBLE_DATA, "Gesamtkapazität kleiner als D_max")
        self._build()
        # Startkonvention all-open: zählt zum Gesamt- und Wurzelbudget.
        t0 = time.monotonic()
        t_start = self.deadline.elapsed()
        ev = evaluate_candidate(inst, self.ws.lp, self.ws.feas, np.ones(inst.n), self.ws.time_left,
                                self.counters, self.model_hash)
        self.timing["initial_ub"] = time.monotonic() - t0
        if self.erfassung is not None:
            self.erfassung.initial(ev, t_start)
        if ev.complete:
            self._update_ub(ev.ub, ev.y, "all_open")
        self.log.event("initial_ub", complete=ev.complete, ub=ev.ub, reason=ev.reason,
                       elapsed=self.deadline.elapsed())

    def _build(self) -> None:
        """Umgebungen, Szenariomodelle und leeren kontinuierlichen Master bauen."""
        inst, cfg = self.inst, self.cfg
        t0 = time.monotonic()
        self.env_master = make_env(cfg, self.log.solver_log("master"))
        self.env_sub = make_env(cfg, self.log.solver_log("sub") if cfg.sub_solver_log else "")
        self.ws = Workspace(
            inst=inst, cfg=cfg, env=self.env_sub,
            lp=CopyLP(inst, self.env_sub, cfg), feas=FeasLP(inst, self.env_sub, cfg),
            oracle=BinaryOracle(inst, self.env_sub, cfg), counters=self.counters, log=self.log,
            model_hash=self.model_hash, time_left=lambda: self.deadline.remaining(root=True),
            mip_gap=inner_mip_gap(cfg), erfassung=self.erfassung,
            netz=NetzStart(cfg.netz, inst) if cfg.netz else None, cuts=lambda: self.cuts)
        self.ws.verlauf = Verlauf(mitschnitt=[] if self.mitschnitt else None)
        if cfg.komitee:
            from .komitee import Komitee
            self.ws.komitee = Komitee(cfg.komitee, inst)
            self.log.event("komitee", **self.ws.komitee.bericht())
        if self.ws.netz is not None:
            self.log.event("netz", pfad=str(self.ws.netz.pfad), sha256=self.ws.netz.sha256)
        self.master = Master(inst, self.env_master, cfg, binary=False)
        self.timing["model_build"] = self.timing.get("model_build", 0.0) + time.monotonic() - t0

    def _update_ub(self, value: float, y: np.ndarray, source: str) -> bool:
        if self.state != "TREE":
            self.ub_root = min(self.ub_root, float(value))
        if value < self.ub:
            self.ub, self.y_best = float(value), np.asarray(y, dtype=float).copy()
            self.log.event("ub", value=self.ub, source=source, elapsed=self.deadline.elapsed())
            return True
        return False

    def _gap_reached(self, lb: float) -> bool:
        return gap_reached(lb, self.ub, self.cfg.resources.global_gap)

    # ======================================================================
    # 2. Wurzelphasen (B4.2–B4.5, B4.7)
    # ======================================================================
    def _root(self, mres=None, after: str | None = None) -> None:
        """Wurzelphasen; fortgesetzt [K17] ab dem gespeicherten Masterpunkt `mres`
        mit den Phasen nach `after`."""
        dl = self.deadline
        mres = mres or self._solve_master()
        phases = [p for p in VARIANTS[self.cfg.variante]          # BD/BDD1 brechen früher ab [K15]
                  if after is None or PHASES.index(p) > PHASES.index(after)
                  or self.phase_info.get(p, {}).get("laufend")]     # mitten in der Phase fortsetzen
        stop_all = False
        for phase in phases:
            if stop_all:
                break
            self.state = f"ROOT_{phase}"
            alt = self.phase_info.get(phase, {})
            if alt.get("laufend"):              # Checkpoint aus Ankerdateien: Zählung läuft weiter
                info = self.phase_info[phase] = {k: v for k, v in alt.items() if k not in ("laufend", "stagnation")}
                stagnation, reason = alt["stagnation"], "stagnation"
            else:
                info = self.phase_info[phase] = {"start": dl.elapsed(), "iterations": 0,
                                                 "lb_start": finite_or_none(self.lb_root)}
                stagnation, reason = 0, "stagnation"
            while stagnation < self.cfg.stagnation:
                if self._gap_reached(self.lb_root):
                    reason, stop_all, self.status = "gap_reached", True, Status.GAP_REACHED
                    break
                if dl.expired(root=True) or mres.y is None:
                    reason, stop_all = "root_budget", True     # budgetbedingter Phasenabbruch
                    break
                if self.cfg.max_iterationen is not None and info["iterations"] >= self.cfg.max_iterationen:
                    reason = "iteration_limit"                  # nur diese Phase endet [K17]
                    break
                info["iterations"] += 1
                anchor_id = f"{phase}-{info['iterations']}"
                added, complete = self._root_pass(phase, anchor_id, mres.y, mres.theta)
                self._pool_step()
                if self.erfassung is not None:
                    self.erfassung.anker_ende(complete)
                lb_before = self.lb_root
                mres = self._solve_master()
                improved = mres.ok and lb_improved(lb_before, mres.lower_bound)
                if not complete:
                    stagnation_note = "incomplete_pass"
                elif improved:
                    stagnation, stagnation_note = 0, "improved"
                else:
                    stagnation, stagnation_note = stagnation + 1, "no_improvement"
                self.log.event("iteration", phase=phase, anchor_id=anchor_id, complete=complete,
                               cuts_added=added, lb_before=lb_before, lb_after=self.lb_root,
                               master_objective=mres.objective, improved=improved,
                               stagnation=stagnation, note=stagnation_note, ub=self.ub,
                               elapsed=dl.elapsed())
                self.log.write_json("summary.json", self._summary())   # Fortschrittssicherung
                if not complete:
                    reason, stop_all = "root_budget", True
                    break
                if sum(added.values()) == 0 and self.pool is None and stagnation < self.cfg.stagnation:
                    # [K] Master unverändert -> identische Wiederholungen überspringen (B4.5)
                    self.log.event("skip_identical", phase=phase, from_stagnation=stagnation)
                    stagnation = self.cfg.stagnation
            info.update(end=dl.elapsed(), end_reason=reason, lb_end=finite_or_none(self.lb_root),
                        ub_end=finite_or_none(self.ub))
            self.log.event("phase_end", phase=phase, **info)
            # Checkpoint nach normalem Phasenende; auch nach --max-iterationen (Prüfläufe ab Checkpoint)
            if reason in ("stagnation", "iteration_limit") and phase != PHASES[-1] and mres.y is not None:
                self._save_checkpoint(phase, mres)
        self.lb_global = max(self.lb_global, self.lb_root)

    def _save_checkpoint(self, phase: str, mres) -> None:
        """[K17] Zustand nach `phase` sichern; der nächste Anker ist der Masterpunkt `mres`."""
        if self.log.dir is None:
            return
        path = self.log.dir / f"checkpoint_{phase}.npz"
        save_checkpoint(path, self, phase, mres)
        anchor, is_binary = snap_binary(mres.y, self.inst)
        self.log.event("checkpoint", phase=phase, datei=path.name, naechster_anker=anchor,
                       y_master=mres.y, theta=mres.theta, binaer=is_binary, lb=self.lb_root,
                       elapsed=self.deadline.elapsed())

    def _solve_master(self):
        """Kontinuierlichen Master lösen; nur das duale Zertifikat hebt die Wurzel-LB."""
        res = solve_master_lp(self.master, self.deadline.remaining(root=True), self.counters)
        self._master_letzt = (res, len(self.cuts))                # P0.5: erzeugender Master des nächsten Ankers
        if self.erfassung is not None:
            self.erfassung.master_solve(res, len(self.cuts))
        if res.ok:
            self.lb_root = max(self.lb_root, res.lower_bound)
        elif res.y is not None:      # optimal, aber Dualprüfung gescheitert: keine neue Zahl
            self.diagnostics.append(f"{self.state}: {res.reason}")
        elif res.status != "time_limit":
            raise RunAbort(Status.NUMERICAL_FAILURE, f"kontinuierlicher Master: {res.status}")
        return res

    def _root_pass(self, phase: str, anchor_id: str, y_raw: np.ndarray, theta_raw: np.ndarray):
        """Ein vollständiger Durchlauf aller Szenarien am eingefrorenen Anker (B4.1)."""
        inst, ws, dl = self.inst, self.ws, self.deadline
        anchor, is_binary = snap_binary(y_raw, inst)
        # [K17] Anker vollständig protokollieren: y^k (nach Einrasten), Rohpunkt und theta
        self.log.event("anker", phase=phase, anchor_id=anchor_id, y=anchor, y_master=y_raw,
                       theta=theta_raw, binaer=is_binary)
        erf = self.erfassung
        if erf is not None:
            erf.anker(phase, anchor_id, y_raw, anchor, is_binary, theta_raw)
        ws.verlauf.anker(y_raw, theta_raw, *self._master_letzt)     # P0.5: erzeugender Master
        added = {k: 0 for k in ("LP", "FEAS", "SB", "LAGRANGE")}
        q_sum, all_optimal = 0.0, True
        for s in range(inst.S):                      # Originalreihenfolge
            if dl.expired(root=True):
                return added, False
            t_s = dl.elapsed()
            out = classic_evaluation(ws.lp, ws.feas, s, anchor, ws.time_left, self.counters,
                                     self.model_hash,
                                     detail=erf is not None or ws.netz is not None or ws.komitee is not None
                                            or ws.verlauf.mitschnitt is not None)
            if not out.complete:
                return added, False
            candidates = [out.cut] if out.cut is not None else []
            search, orakel = None, []
            if out.lp_optimal:
                q_sum += inst.p[s] * out.lp.primal_value
                if phase == "SB":
                    res = sb_cut(ws, s, anchor, anchor_id, out.lp)
                    orakel = [res]
                    self._pool_record([res], anchor_id)
                    sb = res.cut("SB", anchor, self.model_hash)
                    if sb is not None:
                        candidates.append(sb)
                elif phase == "LAGRANGE":
                    fixed = e1_select(self.cfg, anchor, out.lp.slope)
                    self.counters.e1_fixed_components += len(fixed)
                    search = local_search(ws, s, anchor, anchor_id, out.lp, out.cut, fixed)
                    self._pool_record(search.oracle_results, anchor_id)
                    orakel = search.oracle_results
                    self._record_search(search)
                    candidates = [search.best] if search.best is not None else candidates
            else:
                all_optimal = False
            best = best_at_anchor(candidates)
            inserted = best is not None and violation(best, y_raw, theta_raw)[2]
            cut_id = len(self.cuts) if inserted else -1          # [K18] Cut-ID = Zeile im Master
            if inserted:
                if erf is not None:
                    erf.cut(cut_id, best, "durchlauf")
                self.master.add_cut(best)
                self.cuts.append(best)
                self.counters.cuts[best.kind] += 1
                added[best.kind] += 1
            if self.cfg.alle_cuts and search is not None:     # P1.5: weitere verletzte Kandidaten der Suche
                for c in search.kandidaten:
                    if c is best or not violation(c, y_raw, theta_raw)[2]:
                        continue
                    if erf is not None:
                        erf.cut(len(self.cuts), c, "zusatz")
                    self.master.add_cut(c)
                    self.cuts.append(c)
                    self.counters.cuts[c.kind] += 1
                    added[c.kind] += 1
            self._log_scenario(anchor_id, s, out, best, inserted, search)
            ws.verlauf.szenario_ende(s, phase, best, orakel)
            if erf is not None:
                erf.szenario(s, out, best, inserted, cut_id, search, t_s)
        if is_binary and all_optimal:
            self._update_ub(float(inst.f @ anchor) + q_sum, anchor, f"root_{phase}")
        return added, True

    def _log_scenario(self, anchor_id: str, s: int, out, best, inserted: bool, search) -> None:
        """[K17] Je Anker und Szenario: klassisches LP (Q^LP, a, lambda-Dach), gewählter
        Cut und Ende der Multiplikatorsuche; Oracle-Schritte stehen in den inner-Ereignissen."""
        lp, fe = out.lp, out.feas
        self.log.event(
            "szenario", anchor_id=anchor_id, scenario=s, lp_status=lp.status,
            lp_value=lp.primal_value if lp.ok else None, lp_intercept=lp.intercept if lp.ok else None,
            lp_slope=lp.slope if lp.ok else None,
            feas=None if fe is None else {"status": fe.status, "ok": fe.ok, "intercept": fe.intercept,
                                          "slope": fe.slope, "value": fe.certified_value},
            chosen=None if best is None else {"kind": best.kind, "intercept": best.intercept,
                                              "value_at_anchor": best.value_at_anchor()},
            inserted=bool(inserted),
            search=None if search is None else {"stop_reason": search.stop_reason, "updates": search.updates})

    def _record_search(self, search) -> None:
        st = self.inner_stats
        st["searches"] += 1
        st["updates"] += search.updates
        st["stop_reasons"][search.stop_reason] = st["stop_reasons"].get(search.stop_reason, 0) + 1
        st["best_lift"] = max(st["best_lift"], search.lift_over_classic)

    # -- E2: Pool (B7.3) ------------------------------------------------------
    def _pool_record(self, results, anchor_id: str) -> None:
        if self.pool is None:
            return
        for res in results:
            if res.point_ok:
                self.pool.record(res.z, {"t": self.deadline.elapsed(), "anker": anchor_id})
                self.counters.e2_pool_vectors = len(self.pool.counts)

    def _pool_step(self) -> None:
        """Qualifizierte Kandidaten vollständig bewerten; klassische Cuts übernehmen."""
        if self.pool is None:
            return
        for z in self.pool.pop_qualified():
            if self.deadline.expired(root=True):
                return
            t_start = self.deadline.elapsed()
            ev = self.pool.evaluate(self.ws, z, self.ub)
            self.counters.e2_evaluations += 1
            improved = ev.complete and self._update_ub(ev.ub, z, "e2_pool")
            n_cuts, cut_ids = 0, []
            if improved:
                self.counters.e2_ub_improvements += 1
                # [K] Cuts aus den optimalen LPs des verbesserten Kandidaten einfügen
                for out in ev.results:
                    if out.cut is not None:
                        cut_ids.append(len(self.cuts))
                        if self.erfassung is not None:
                            self.erfassung.cut(cut_ids[-1], out.cut, "e2")
                        self.master.add_cut(out.cut)
                        self.cuts.append(out.cut)
                        self.counters.cuts[out.cut.kind] += 1
                        n_cuts += 1
            if self.erfassung is not None:
                info = {**self.pool.qualified_info.get(self.pool.key(z), {}), "improved": bool(improved)}
                self.erfassung.bewertung("e2_pool", z, ev, info, t_start, cut_ids)
            self.log.event("pool_evaluation", z=z, complete=ev.complete, ub=ev.ub,
                           discarded=ev.discarded, reason=ev.reason, improved=bool(improved),
                           cuts_added=n_cuts)

    # ======================================================================
    # 3. Branch-and-Cut (B4.6, B4.8 Punkte 5–8, B4.9)
    # ======================================================================
    def _tree(self) -> None:
        if self._gap_reached(self.lb_global):
            self.status = Status.GAP_REACHED
            return
        if self.deadline.expired():
            self.status = Status.TIME_LIMIT
            return
        self.state = "TREE"
        t_start = self.deadline.elapsed()
        # Kontinuierlichen Master freigeben, binären Master mit allen Cuts neu bauen
        self.master.dispose()
        self.master = Master(self.inst, self.env_master, self.cfg, binary=True, cuts=self.cuts)
        md = self.master.model
        md.Params.LazyConstraints = 1
        md.Params.MIPGap = 0.0
        md.Params.MIPGapAbs = 0.0
        self.master.set_time_limit(self.deadline.remaining())
        self.ws.time_left = lambda: self.deadline.remaining()      # Baum: Gesamtbudget
        cb = TreeCallback(self)
        # Gurobi 10 nimmt nur eine Funktion als Callback, kein aufrufbares Objekt (Gurobi 13 beides)
        md.optimize(lambda model, where: cb(model, where))

        # Auswertung: nach Callback-Fehler nur Wurzel-LB und geprüfte UB (B4.9)
        self.tree_info = {"start": t_start, "end": self.deadline.elapsed(),
                          "gurobi_status": status_name(md.Status), "node_count": md.NodeCount,
                          "callback_clean": cb.error is None, "lazy_cuts": self.counters.lazy_cuts}
        if cb.error is not None:
            raise cb.error
        if md.Status in (GRB.OPTIMAL, GRB.TIME_LIMIT, GRB.INTERRUPTED, GRB.MEM_LIMIT):
            bound = md.ObjBound
            if math.isfinite(bound) and abs(bound) < 1e100:
                self.lb_global = max(self.lb_global, float(bound))
        elif md.Status == GRB.INFEASIBLE:
            raise RunAbort(Status.INFEASIBLE, "binärer Master unzulässig")
        if self._gap_reached(self.lb_global):
            self.status = Status.GAP_REACHED
        elif md.Status == GRB.MEM_LIMIT:
            self.status = Status.MEMORY_LIMIT
        elif md.Status in (GRB.TIME_LIMIT, GRB.INTERRUPTED) or self.deadline.expired():
            self.status = Status.TIME_LIMIT
        else:
            raise RunAbort(Status.NUMERICAL_FAILURE,
                           f"Baum beendet ({status_name(md.Status)}) ohne geprüfte Gap")

    # ======================================================================
    # 4. Ausgabe (B6.4, Abschnitt 8.3, B6.8)
    # ======================================================================
    def _manifest(self) -> dict:
        return {
            "data": self.data_manifest,
            "config": self.cfg.describe(),
            "fortgesetzt_aus": None if self.checkpoint is None else self.checkpoint.source,
            "versions": {"bdd3_cfls": __version__, "python": sys.version.split()[0],
                         "gurobi": ".".join(map(str, gp.gurobi.version())),
                         "numpy": np.__version__},
            "hardware": {"machine": platform.machine(), "platform": platform.platform(),
                         "processor": platform.processor()},
            "solver_settings": {"threads": self.cfg.threads, "seed": self.cfg.seed,
                                "FeasibilityTol": 1e-8, "OptimalityTol": 1e-8, "IntFeasTol": 1e-8,
                                "SoftMemLimit_GB": self.cfg.soft_mem_gb,
                                "presolve_cuts_heuristics": "Gurobi-Versionsdefaults"},
            "conventions": {"start_ub": "all_open", "cut_scaling": "ungewichtet",
                            "oracle_objective": "unverschoben c^T x - lambda^T z",
                            "kappa_counting": "t=0 SB-Start, t=1..kappa Updates"},
        }

    def _summary(self) -> dict:
        lb = max(self.lb_global, self.lb_root)
        try:
            gap = global_gap(lb, self.ub)
        except BoundError as exc:
            gap = None
            self.diagnostics.append(str(exc))
        summary = {
            "instance": self.inst.instance_id,
            "status": self.status,
            "state": self.state,
            "message": self.message,
            "profile": self.cfg.method.name,
            "variante": self.cfg.variante,
            "switches": {"E1": self.cfg.method.e1_fixing, "E2": self.cfg.method.e2_pool,
                         "E3": self.cfg.method.e3_inner_gap},
            "resources": self.cfg.resources.name,
            "root_only": self.cfg.is_root_only,
            "fortgesetzt_aus": None if self.checkpoint is None else self.checkpoint.source,
            "lb_root": finite_or_none(self.lb_root),
            "lb_global": finite_or_none(lb),
            "ub_root": finite_or_none(self.ub_root),
            "ub": finite_or_none(self.ub),
            "gap": finite_or_none(gap) if gap is not None else None,
            "y_best": None if self.y_best is None else self.y_best.astype(int).tolist(),
            "elapsed_seconds": self.deadline.elapsed() if hasattr(self, "deadline") else 0.0,
            "timing": self.timing,
            "phases": self.phase_info,
            "tree": self.tree_info,
            "inner_search": self.inner_stats,
            "counters": vars(self.counters),
            "cuts_in_master": len(self.cuts),
            "peak_rss_mib": peak_rss_mib(),
            "diagnostics": self.diagnostics,
            "model_sha256": self.model_hash,
        }
        komitee = getattr(getattr(self, "ws", None), "komitee", None)
        if komitee is not None:
            summary["komitee"] = komitee.bericht()
        netz = getattr(getattr(self, "ws", None), "netz", None)
        if netz is not None:
            summary["netz"] = {"pfad": str(netz.pfad), "sha256": netz.sha256, "pur": self.cfg.netz_pur,
                               "vorhersagen": netz.aufrufe, "sekunden": netz.sekunden}
        if self.reference is not None:
            from .reference import reference_gaps
            summary["reference"] = reference_gaps(self.reference, self.lb_root, self.ub_root)
        # Orakel [K13]: wahres Optimum und Lücken der End-LB/-UB (bei Root-only = Wurzel)
        from .orakel import load_orakel, orakel_gaps
        if getattr(self, "_orakel", None) is None:
            self._orakel = load_orakel(self.inst)        # einmal je Lauf lesen
        summary["orakel"] = orakel_gaps(self._orakel, summary["lb_global"], summary["ub"])
        # [K15] Wurzelergebnisse der enthaltenen Paper-Varianten (BD, BDD1, BDD3) mit Orakel-Lücken
        from .tabellen import wurzel_varianten
        summary["wurzel_varianten"] = wurzel_varianten(self.phase_info, self.cfg.variante, self._orakel)
        return summary

    def _dispose(self) -> None:
        for obj in ("ws", "master"):
            if hasattr(self, obj):
                try:
                    if obj == "ws":
                        for md in (self.ws.lp, self.ws.feas, self.ws.oracle):
                            md.model.dispose()
                    else:
                        self.master.dispose()
                except gp.GurobiError:
                    pass
        for env in ("env_master", "env_sub"):
            if hasattr(self, env):
                getattr(self, env).dispose()


# ---------------------------------------------------------------------------
# MIPSOL-/MIP-Callback (B4.8 Punkte 6–8, B4.9).
# ---------------------------------------------------------------------------
class TreeCallback:
    def __init__(self, solver: BDD3Solver):
        self.solver = solver
        self.error: RunAbort | None = None

    def __call__(self, model: gp.Model, where: int) -> None:
        if self.error is not None:
            return
        try:
            if where == GRB.Callback.MIPSOL:
                self._candidate(model)
            elif where == GRB.Callback.MIP:
                self._progress(model)
        except RunAbort as exc:
            self.error = exc
            model.terminate()
        except gp.GurobiError as exc:
            self.error = abort_from_gurobi(exc)
            model.terminate()
        except Exception as exc:   # jede andere Ausnahme: kontrolliert beenden
            self.error = RunAbort(Status.NUMERICAL_FAILURE, f"Callback-Ausnahme: {exc!r}")
            model.terminate()

    def _progress(self, model: gp.Model) -> None:
        """Nur Fortschritt, Deadline und Zertifikats-Gap beobachten."""
        sv = self.solver
        if sv.deadline.expired():
            model.terminate()
            return
        bound = model.cbGet(GRB.Callback.MIP_OBJBND)
        if math.isfinite(bound) and abs(bound) < 1e100:
            if sv._gap_reached(max(sv.lb_global, bound)):
                sv.lb_global = max(sv.lb_global, bound)
                model.terminate()

    def _candidate(self, model: gp.Model) -> None:
        sv = self.solver
        inst, ws, master = sv.inst, sv.ws, sv.master
        y_raw = np.asarray(model.cbGetSolution(master.y), dtype=float)
        theta_raw = np.asarray(model.cbGetSolution(master.theta), dtype=float)
        y_bin = np.round(y_raw)
        sv.counters.candidates_checked += 1
        if np.max(np.abs(y_raw - y_bin), initial=0.0) > NEAR_BINARY:
            raise RunAbort(Status.NUMERICAL_FAILURE, "MIPSOL-Kandidat nicht eindeutig binär")
        if inst.u @ y_bin < inst.D_max - 1e-6 * max(1.0, inst.D_max):
            raise RunAbort(Status.NUMERICAL_FAILURE, "gerundeter Kandidat kapazitätsunzulässig")

        submitted, deficit, all_optimal, q_sum, qs = False, False, True, 0.0, []
        for s in range(inst.S):
            if sv.deadline.expired():
                raise RunAbort(Status.TIME_LIMIT, "Zeitlimit während Kandidatenprüfung")
            out = classic_evaluation(ws.lp, ws.feas, s, y_bin, ws.time_left, sv.counters,
                                     sv.model_hash)
            if not out.complete:
                raise RunAbort(Status.TIME_LIMIT, "Kandidatenprüfung unvollständig")
            # Verletzung am *rohen* Callback-Punkt prüfen; kein Duplikatfilter
            if out.cut is not None and violation(out.cut, y_raw, theta_raw)[2]:
                model.cbLazy(cut_lhs(out.cut, master.y, master.theta) >= out.cut.intercept)
                sv.counters.lazy_cuts += 1
                submitted = True
            qs.append(out.lp.primal_value if out.lp_optimal else None)     # [K18] P12
            if out.lp_optimal:
                q = out.lp.primal_value
                q_sum += inst.p[s] * q
                if q - theta_raw[s] > eps_cut(q, theta_raw[s]):
                    deficit = True
            else:
                all_optimal = False
        if all_optimal:
            sv._update_ub(float(inst.f @ y_bin) + q_sum, y_bin, "tree_candidate")
        if deficit and not submitted:
            raise RunAbort(Status.NUMERICAL_FAILURE,
                           "Kostendefekt ohne hinreichende Cutverletzung am Rohpunkt")
        sv.log.event("candidate", y=y_bin.astype(int), submitted=submitted, ub=sv.ub, q=qs,
                     elapsed=sv.deadline.elapsed())
