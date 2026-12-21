"""Vollständige Datenerfassung je Masteranker ([K18]; netz-prototyp.md B2.4,
auftrag-datenerfassung-vollstaendig.md Abschnitte 1–2).

Je besuchtem Anker schreibt der Lauf eine komprimierte Datei
    <laufordner>/anker/<ord:04d>_<anchor_id>.npz
mit allem, was die laufenden Solves ohnehin liefern. Es gibt keinen zusätzlichen
Solve; der Lauf bleibt bitgleich, nur die Wanduhr wird etwas länger.

    meta          JSON: Instanz, Phase, Anker-ID, ord, binär, vollständig, Zeiten, Master-Status
    y, y_master, theta
                  Anker nach Einrasten, roher Masterpunkt, theta am Masterpunkt
    master_*      erzeugender Master-Solve (P7, P8): Duale der Cut-Zeilen dünn mit Cut-ID,
                  Kapazitätsdual, reduzierte Kosten von y, Ziel, LB, Laufzeit, Work, Iterationen
    sz_*, lp_*, feas_*, cut_*, such_*
                  je Szenario (S Zeilen, sz_done markiert bearbeitete): Kopie-LP mit Dualen
                  (P2), x^LP dünn als CSR (P3), Aufwand (P6), Basisstatus und RHS-Sensitivität
                  der Kopiegleichungen (P9), Zertifikat/Reparatur/Residuum (P10), FEAS-LP,
                  gewählter Cut mit Cut-ID und Einfügung, Ende der Suche, Zeitstempel (P11)
    or_*, prox_*, pool_*
                  je MILP-Solve am Anker in Ausführungsreihenfolge: lambda, L, U, z, c^T x,
                  Status, Aufwand (P6), PROX-QP des Schritts (P5), alle Pool-Lösungen (P1, CSR)
    bw_*          vollständige Bewertungen binärer Vektoren (P4): E2 nach dem Durchlauf,
                  all-open in 0000_INIT; je bearbeitetem Szenario Q_s(z), Status, Zertifikat
    neu_cut_*     alle an diesem Anker eingefügten Cuts (Durchlauf und E2) mit Cut-ID

Cut-ID = Zeilenindex im Master = Position in der Einfügereihenfolge. Der Master, der den
Anker erzeugt hat, besteht aus den Cuts mit ID < meta.master.n_cuts. Die Datei nach dem
letzten Anker (Phase ENDE) enthält nur den letzten Master-Solve.
Fehlende Werte: NaN (Zahlen), -1 (IDs, Indizes, z), "" (Texte), -9 (Basisstatus).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

VERSION = 1


def _num(v) -> float:
    return np.nan if v is None else float(v)


def _texts(values) -> np.ndarray:
    return np.array(["" if v is None else str(v) for v in values], dtype=str)


def _csr(rows: list, width: int | None = None, dtype=float):
    """Liste von Arrays je Zeile -> (ptr, flache Werte)."""
    ptr = np.zeros(len(rows) + 1, np.int64)
    ptr[1:] = np.cumsum([len(r) for r in rows])
    if rows and sum(len(r) for r in rows):
        flat = np.concatenate([np.asarray(r, dtype) for r in rows if len(r)])
    else:
        flat = np.zeros((0,) if width is None else (0, width), dtype)
    return ptr, flat


class Erfassung:
    def __init__(self, run_dir: Path | str, inst, clock):
        self.dir = Path(run_dir) / "anker"
        self.dir.mkdir(exist_ok=True)
        self.inst, self.clock = inst, clock
        self.ord = 0               # laufende Nummer des Ankers über alle Phasen
        self.master = None         # zuletzt gelöster Master; erzeugt den nächsten Anker
        self.a = None              # Puffer des offenen Ankers

    # ------------------------------------------------------------------
    # Ereignisse aus dem Lauf
    # ------------------------------------------------------------------
    def master_solve(self, mres, n_cuts: int, source: str = "solve") -> None:
        self.master = {"res": mres, "n_cuts": int(n_cuts), "source": source}

    def initial(self, ev, t_start: float) -> None:
        """all-open-Bewertung (P4) als Datei 0000_INIT."""
        a = self._new("INIT", "INIT", 0)
        a["bw"].append(("all_open", np.ones(self.inst.n), ev, {}, t_start, self.clock(), []))
        a["vollstaendig"] = bool(ev.complete)
        self._write(a)

    def anker(self, phase: str, anchor_id: str, y_raw, y, binaer: bool, theta) -> None:
        if self.a is not None:
            self.anker_ende(False)
        self.ord += 1
        a = self.a = self._new(phase, anchor_id, self.ord)
        a.update(y=np.asarray(y, float), y_master=np.asarray(y_raw, float), theta=np.asarray(theta, float),
                 binaer=bool(binaer), master=self.master)
        self.master = None

    def szenario(self, s: int, out, best, inserted: bool, cut_id: int, search, t_start: float) -> None:
        if self.a is not None:
            self.a["sz"][s] = (out, best, bool(inserted), int(cut_id), search, t_start, self.clock())

    def oracle(self, res, t: int, kind: str, delta, prox, height) -> None:
        if self.a is not None:
            self.a["or"].append((res, int(t), kind, delta, prox, height, self.clock()))

    def cut(self, cut_id: int, cut, source: str) -> None:
        if self.a is not None:
            self.a["cuts"].append((int(cut_id), cut, source))

    def bewertung(self, source: str, z, ev, info: dict | None, t_start: float, cut_ids: list) -> None:
        if self.a is not None:
            self.a["bw"].append((source, np.asarray(z), ev, info or {}, t_start, self.clock(), list(cut_ids)))

    def anker_ende(self, complete: bool) -> None:
        a, self.a = self.a, None
        if a is not None:
            a["vollstaendig"] = bool(complete)
            self._write(a)

    def ende(self) -> None:
        """Offenen Anker als unvollständig schließen, letzten Master-Solve sichern."""
        if self.a is not None:
            self.anker_ende(False)
        if self.master is not None:
            a = self._new("ENDE", "ENDE", self.ord + 1)
            a["master"], self.master = self.master, None
            self._write(a)

    # ------------------------------------------------------------------
    # Schreiben
    # ------------------------------------------------------------------
    def _new(self, phase: str, anchor_id: str, ord_: int) -> dict:
        return {"phase": phase, "anchor_id": anchor_id, "ord": ord_, "t_start": self.clock(), "master": None,
                "sz": {}, "or": [], "bw": [], "cuts": [], "vollstaendig": True, "binaer": None}

    def _write(self, a: dict) -> None:
        arrays = {}
        meta = {"version": VERSION, "instance": self.inst.instance_id, "phase": a["phase"],
                "anchor_id": a["anchor_id"], "ord": a["ord"], "binaer": a["binaer"],
                "vollstaendig": a["vollstaendig"], "t_start": a["t_start"], "t_end": self.clock(),
                "n": self.inst.n, "m": self.inst.m, "S": self.inst.S}
        for key in ("y", "y_master", "theta"):
            if key in a:
                arrays[key] = a[key]
        meta["master"] = self._master(a["master"], arrays)
        if a["phase"] not in ("INIT", "ENDE"):
            self._scenarios(a, arrays)
            self._oracles(a, arrays)
        self._evaluations(a, arrays)
        self._cuts(a, arrays)
        arrays["meta"] = np.array(json.dumps(meta, allow_nan=True))
        path = self.dir / f"{a['ord']:04d}_{a['anchor_id']}.npz"
        tmp = path.with_suffix(".tmp")
        with open(tmp, "wb") as fh:
            np.savez_compressed(fh, **arrays)
        os.replace(tmp, path)

    def _master(self, rec, arrays: dict) -> dict | None:
        """P7/P8: Duale aller Cut-Zeilen (nur von null verschiedene, mit Cut-ID)."""
        if rec is None:
            return None
        r, n = rec["res"], self.inst.n
        pi = np.zeros(0) if r.pi_rows is None else np.asarray(r.pi_rows, float)
        nz = np.flatnonzero(pi)
        arrays.update(
            master_pi_cut_id=nz.astype(np.int32), master_pi=pi[nz],
            master_rc_y=np.full(n, np.nan) if r.rc_y is None else np.asarray(r.rc_y, float),
            master_scalars=np.array([_num(r.pi_cap), _num(r.objective), _num(r.lower_bound),
                                     _num(r.runtime), _num(r.work), _num(r.iterations)]))
        return {"status": r.status, "ok": bool(r.ok), "reason": r.reason, "n_cuts": rec["n_cuts"],
                "source": rec["source"], "n_pi_rows": int(len(pi)),
                "scalars": ["pi_cap", "objective", "lower_bound", "runtime", "work", "iterations"]}

    def _scenarios(self, a: dict, arrays: dict) -> None:
        S, n, m = self.inst.S, self.inst.n, self.inst.m
        vec = lambda: np.full(S, np.nan)                                   # noqa: E731
        mat = lambda w: np.full((S, w), np.nan)                            # noqa: E731
        txt = {k: [""] * S for k in ("lp_status", "lp_reason", "feas_status", "cut_kind", "such_stop",
                                      "such_prox_fehler")}
        v = {k: vec() for k in ("sz_t_start", "sz_t_end", "lp_value", "lp_intercept", "lp_cert", "lp_repair",
                                 "lp_residual", "lp_runtime", "lp_work", "lp_iterations", "lp_rho",
                                 "feas_intercept", "feas_value", "feas_runtime", "feas_work",
                                 "feas_iterations", "cut_intercept", "cut_value")}
        mats = {k: mat(n) for k in ("lp_slope", "lp_mu", "lp_sa_low", "lp_sa_up", "feas_slope", "cut_slope")}
        mats["lp_alpha"] = mat(m)
        done, lp_ok, feas_ok, inserted = (np.zeros(S, bool) for _ in range(4))
        sa_ok = np.zeros(S, bool)
        basis = np.full((S, n), -9, np.int8)
        cut_id, cut_t, updates = (np.full(S, -1, np.int32) for _ in range(3))
        x_rows_idx, x_rows_val = [np.zeros(0, np.int32)] * S, [np.zeros(0)] * S
        for s, (out, best, ins, cid, search, t0, t1) in a["sz"].items():
            done[s], inserted[s], cut_id[s] = True, ins, cid
            v["sz_t_start"][s], v["sz_t_end"][s] = t0, t1
            lp = out.lp
            txt["lp_status"][s], txt["lp_reason"][s], lp_ok[s] = lp.status, lp.reason, lp.ok
            for key, val in (("lp_runtime", lp.runtime), ("lp_work", lp.work), ("lp_iterations", lp.iterations),
                             ("lp_value", lp.primal_value), ("lp_intercept", lp.intercept),
                             ("lp_cert", lp.certified_value), ("lp_repair", lp.dual_repair),
                             ("lp_residual", lp.primal_residual), ("lp_rho", lp.rho)):
                v[key][s] = _num(val)
            for key, val in (("lp_slope", lp.slope), ("lp_mu", lp.mu), ("lp_alpha", lp.alpha)):
                if val is not None:
                    mats[key][s] = val
            if lp.detail is not None:
                x_rows_idx[s], x_rows_val[s] = lp.detail["x_idx"], lp.detail["x_val"]
                if "sa_low" in lp.detail:
                    basis[s], sa_ok[s] = lp.detail["copy_basis"], True
                    mats["lp_sa_low"][s], mats["lp_sa_up"][s] = lp.detail["sa_low"], lp.detail["sa_up"]
            fe = out.feas
            if fe is not None:
                txt["feas_status"][s], feas_ok[s] = fe.status, fe.ok
                for key, val in (("feas_intercept", fe.intercept), ("feas_value", fe.certified_value),
                                 ("feas_runtime", fe.runtime), ("feas_work", fe.work),
                                 ("feas_iterations", fe.iterations)):
                    v[key][s] = _num(val)
                if fe.slope is not None:
                    mats["feas_slope"][s] = fe.slope
            if best is not None:
                txt["cut_kind"][s] = best.kind
                v["cut_intercept"][s], v["cut_value"][s] = best.intercept, best.value_at_anchor()
                mats["cut_slope"][s] = best.slope
                cut_t[s] = self._step_of(a, s, best)
            if search is not None:
                txt["such_stop"][s], updates[s] = search.stop_reason, search.updates
                if search.prox_failure is not None:
                    txt["such_prox_fehler"][s] = search.prox_failure["status"]
        ptr, idx = _csr(x_rows_idx, dtype=np.int32)
        _, val = _csr(x_rows_val)
        arrays.update(sz_done=done, lp_ok=lp_ok, feas_ok=feas_ok, cut_inserted=inserted, lp_sa_ok=sa_ok,
                      lp_copy_basis=basis, cut_id=cut_id, cut_t=cut_t, such_updates=updates,
                      lp_x_ptr=ptr, lp_x_idx=idx, lp_x_val=val,
                      **{k: _texts(t) for k, t in txt.items()}, **v, **mats)

    @staticmethod
    def _step_of(a: dict, s: int, best) -> int:
        """Schritt t des Oracle-Solves, aus dem der gewählte Cut stammt (-1: klassisch)."""
        if best.kind in ("LP", "FEAS"):
            return -1
        for res, t, *_ in a["or"]:
            if res.scenario == s and res.bound == best.intercept and np.array_equal(res.lam, best.slope):
                return t
        return -1

    def _oracles(self, a: dict, arrays: dict) -> None:
        n, rows = self.inst.n, a["or"]
        K = len(rows)
        lam, z, fixed = np.zeros((K, n)), np.full((K, n), -1, np.int8), np.zeros((K, n), bool)
        cols = {k: np.full(K, np.nan) for k in ("or_L", "or_U", "or_cx", "or_runtime", "or_work", "or_nodes",
                                                 "or_mip_gap", "or_gap_param", "or_delta", "or_hoehe",
                                                 "or_elapsed", "prox_eta", "prox_runtime", "prox_work")}
        scen, step, sol_count, surfaces = (np.full(K, -1, np.int32) for _ in range(4))
        point_ok, q_proven = np.zeros(K, bool), np.zeros(K, bool)
        kind, status, reason, prox_status = [], [], [], []
        pool_z, pool_cx, pool_obj, pool_ok = [], [], [], []
        for r, (res, t, knd, delta, prox, height, when) in enumerate(rows):
            scen[r], step[r], sol_count[r] = res.scenario, t, res.sol_count
            lam[r] = res.lam
            if res.z is not None:
                z[r] = res.z
            fixed[r, list(res.fixed)] = True
            point_ok[r], q_proven[r] = res.point_ok, res.q_proven
            for key, val in (("or_L", res.bound), ("or_U", res.incumbent), ("or_cx", res.cx),
                             ("or_runtime", res.runtime), ("or_work", res.work), ("or_nodes", res.nodes),
                             ("or_mip_gap", res.mip_gap), ("or_gap_param", res.mip_gap_param),
                             ("or_delta", delta), ("or_hoehe", height), ("or_elapsed", when)):
                cols[key][r] = _num(val)
            kind.append(knd), status.append(res.status), reason.append(res.reason)
            if prox is not None:
                cols["prox_eta"][r], cols["prox_runtime"][r] = _num(prox["eta"]), _num(prox["runtime"])
                cols["prox_work"][r], surfaces[r] = _num(prox["work"]), prox["surfaces"]
            prox_status.append(None if prox is None else prox["status"])
            pool_z.append(np.array([p[0] for p in res.pool], np.int8).reshape(len(res.pool), n))
            pool_cx.append([p[1] for p in res.pool]), pool_obj.append([p[2] for p in res.pool])
            pool_ok.append(np.array([p[3] for p in res.pool], bool))
        ptr, pz = _csr(pool_z, width=n, dtype=np.int8)
        arrays.update(or_szenario=scen, or_t=step, or_sol_count=sol_count, prox_surfaces=surfaces,
                      or_lam=lam, or_z=z, or_fixed=fixed, or_point_ok=point_ok, or_q_belegt=q_proven,
                      or_kind=_texts(kind), or_status=_texts(status), or_reason=_texts(reason),
                      prox_status=_texts(prox_status), pool_ptr=ptr, pool_z=pz,
                      pool_cx=_csr(pool_cx)[1], pool_obj=_csr(pool_obj)[1], pool_ok=_csr(pool_ok, dtype=bool)[1],
                      **cols)

    def _evaluations(self, a: dict, arrays: dict) -> None:
        n, rows = self.inst.n, a["bw"]
        B = len(rows)
        if B == 0:
            return
        z = np.zeros((B, n), np.int8)
        cols = {k: np.full(B, np.nan) for k in ("bw_ub", "bw_t_start", "bw_t_end", "bw_t_qualifiziert")}
        complete, discarded, improved = (np.zeros(B, bool) for _ in range(3))
        pool_vectors = np.full(B, -1, np.int32)
        source, reason, anchor_q = [], [], []
        sc, st, q, cert, rt, wk, cuts = [], [], [], [], [], [], []
        for b, (src, zz, ev, info, t0, t1, cut_ids) in enumerate(rows):
            z[b] = np.round(zz)
            complete[b], discarded[b] = ev.complete, ev.discarded
            improved[b] = info.get("improved", False)
            cols["bw_ub"][b], cols["bw_t_start"][b], cols["bw_t_end"][b] = _num(ev.ub), t0, t1
            cols["bw_t_qualifiziert"][b] = _num(info.get("t"))
            pool_vectors[b] = info.get("pool_vectors", -1)
            source.append(src), reason.append(ev.reason), anchor_q.append(info.get("anker"))
            outs = ev.results
            sc.append(np.array([o.lp.scenario for o in outs], np.int32))
            st.append([o.lp.status for o in outs])
            q.append([_num(o.lp.primal_value) for o in outs])
            cert.append([_num(o.lp.certified_value) for o in outs])
            rt.append([_num(o.lp.runtime) for o in outs]), wk.append([_num(o.lp.work) for o in outs])
            cuts.append(np.asarray(cut_ids, np.int32))
        ptr, scen = _csr(sc, dtype=np.int32)
        arrays.update(bw_z=z, bw_complete=complete, bw_discarded=discarded, bw_improved=improved,
                      bw_pool_vectors=pool_vectors, bw_quelle=_texts(source), bw_reason=_texts(reason),
                      bw_anker_qualifiziert=_texts(anchor_q), bw_ptr=ptr, bw_sz=scen,
                      bw_sz_status=_texts([x for r in st for x in r]), bw_sz_q=_csr(q)[1],
                      bw_sz_cert=_csr(cert)[1], bw_sz_runtime=_csr(rt)[1], bw_sz_work=_csr(wk)[1],
                      bw_cut_ptr=_csr(cuts, dtype=np.int32)[0], bw_cut_id=_csr(cuts, dtype=np.int32)[1], **cols)

    def _cuts(self, a: dict, arrays: dict) -> None:
        n, rows = self.inst.n, a["cuts"]
        if not rows:
            return
        arrays.update(
            neu_cut_id=np.array([r[0] for r in rows], np.int32),
            neu_cut_szenario=np.array([r[1].scenario for r in rows], np.int32),
            neu_cut_kind=_texts([r[1].kind for r in rows]),
            neu_cut_intercept=np.array([r[1].intercept for r in rows], float),
            neu_cut_slope=np.array([r[1].slope for r in rows], float).reshape(len(rows), n),
            neu_cut_anchor=np.array([r[1].anchor for r in rows], float).reshape(len(rows), n),
            neu_cut_quelle=_texts([r[2] for r in rows]))


def lade_anker(path: Path | str) -> tuple[dict, dict]:
    """Ankerdatei lesen: (meta, Arrays)."""
    with np.load(path, allow_pickle=False) as f:
        arrays = {k: f[k] for k in f.files if k != "meta"}
        meta = json.loads(str(f["meta"]))
    return meta, arrays
