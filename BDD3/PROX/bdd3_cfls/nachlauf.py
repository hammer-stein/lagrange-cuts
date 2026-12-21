"""Getrennter Nachlauf N1–N6 auf den Ankerdateien einer Suite ([K19]; auftrag-datenerfassung-vollstaendig.md
Abschnitt 4, netz-prototyp.md 7.4).

    python -m bdd3_cfls.cli nachlauf ergebnisse/<suite> [--parallel 4] [--teile N1,N2,N3,N4,N5,N6]

schreibt ergebnisse/<zeit>_nachlauf_<suite>/
    nachlauf.json                       Konfiguration, Status und Prüfungen je Instanz
    <instanz>/<ord>_<anker>.npz         N1–N4 und N6 je Lagrange-Anker (nur Beispiele: Szenarien mit Suche)
    <instanz>/n5_kandidaten.npz         N5 je Instanz
    <instanz>/zusammenfassung.json      Zählungen, Laufzeiten, Prüfungen
Mit --fortsetzen <nachlauf-ordner> werden vorhandene Dateien übersprungen.

Q_s(z) ist der Optimalwert des Kopie-LPs am binären z (dualer Simplex wie im Hauptlauf). Muster mit
u^T z < D_max sind unzulässig (Status "kapazitaet", Wert NaN).

  N1  Kopie-LP an (y^k, s) mit Barrier ohne Crossover: lambda aus dem Inneren der dualen Optimalmenge (E9).
  N2  Q_s(z) für die Rundungen R(y^k) (E22) wie im Gedächtnis-Test 7.4: Top-k nach fallendem y für
      k = k0..k0+12 (k0 kleinste Zahl mit Kapazität >= D_max) und 12 Zufallsrundungen
      z_i ~ Bernoulli(min(1, a y_i)), a = 1, 2, 4, je 4, aufgefüllt nach fallendem y. Zufall fest je (Instanz, ord).
  N3  Basis z0 = Rundung y_i >= 1/2, aufgefüllt; je Standort Q_s(z0 mit z_i = 1) und Q_s(z0 mit z_i = 0) (E14 =
      Differenz). Ausgangsmuster und Veränderung (Standort i) sind damit gespeichert.
  N4  Q_s(z) für die geprüften Oracle-Punkte der fünf unmittelbar zuvor bearbeiteten Szenarien am selben Anker
      (E23, sequenzieller Einsatz). Quelle (Szenario, t) und Ziel s gespeichert.
  N5  alle Kandidaten aus bw_* (All-open und E2) für alle Szenarien (E24).
  N6  PROX-Suche bis kappa = 50: Suchen, die im Hauptlauf an kappa endeten, laufen ab t = kappa+1 nach denselben
      Regeln weiter (delta_t = delta0/(t+1), gamma, Abbruchgründe wie lagrangian.local_search). kappa begrenzt nur
      die Schleife, die Schritte bis kappa sind also dieselben; das PROX-Modell wird aus den gespeicherten Flächen
      aufgebaut. Prüfung: lambda^kappa aus den Flächen t < kappa nachgerechnet. Labels für kleinere kappa sind
      Präfixe derselben Suche. Andere Suchenden gelten unverändert.
Kosten je Teil und Beispiel (Kennzahl 3): Zahl der LPs, Laufzeit und Work, als liefe der Teil allein
(gemeinsam genutzte Q_s(z) zählen in jedem Teil). Der Zwischenspeicher gilt je Anker.
"""
from __future__ import annotations

import dataclasses
import json
import os
import time
import traceback
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

import gurobipy as gp
import numpy as np

from .datensatz import anchor_files, run_chain, suite_runs
from .erfassung import lade_anker
from .lagrangian import ProxModel
from .models import BinaryOracle, CopyLP, make_env
from .oracles import _rel_tol, _solve_lp, solve_copy_lp, solve_oracle
from .results import Config, Counters, RunAbort, inner_improved

TEILE = ("N1", "N2", "N3", "N4", "N5", "N6")
KAPPA = 50
N4_VORGAENGER = 5
LP_LIMIT = 60.0
MILP_LIMIT = 600.0


# ---------------------------------------------------------------------------
# Muster
# ---------------------------------------------------------------------------
def _auffuellen(z: np.ndarray, order: np.ndarray, u: np.ndarray, D: float) -> np.ndarray:
    for i in order:
        if u @ z >= D - _rel_tol(D):
            break
        z[i] = 1
    return z


def rundungen(y: np.ndarray, u: np.ndarray, D: float, rng: np.random.Generator) -> np.ndarray:
    """N2: Rundungen von y (eindeutig, in Erzeugungsreihenfolge)."""
    n = len(y)
    order = np.argsort(-y, kind="stable")
    k0 = int(np.searchsorted(np.cumsum(u[order]), D - _rel_tol(D)) + 1)
    out = []
    for k in range(k0, min(n, k0 + 12) + 1):
        z = np.zeros(n, np.int8)
        z[order[:k]] = 1
        out.append(z)
    for a in (1, 2, 4):
        for _ in range(4):
            out.append(_auffuellen((rng.random(n) < np.minimum(1.0, a * y)).astype(np.int8), order, u, D))
    return _eindeutig(out)


def _eindeutig(zs) -> np.ndarray:
    seen, out = set(), []
    for z in zs:
        if z.tobytes() not in seen:
            seen.add(z.tobytes())
            out.append(z)
    return np.array(out, np.int8)


def basis_rundung(y: np.ndarray, u: np.ndarray, D: float) -> np.ndarray:
    """N3: z0 = Rundung y_i >= 1/2, aufgefüllt nach fallendem y."""
    return _auffuellen((y >= 0.5).astype(np.int8), np.argsort(-y, kind="stable"), u, D)


# ---------------------------------------------------------------------------
# Solves
# ---------------------------------------------------------------------------
class Rechner:
    """Kopie-LP (Simplex), Kopie-LP (Barrier ohne Crossover) und binäres Oracle einer Instanz."""

    def __init__(self, inst, cfg: Config):
        self.inst, self.cfg = inst, cfg
        self.env = make_env(cfg)
        self.lp = CopyLP(inst, self.env, cfg)
        self.bar = CopyLP(inst, self.env, cfg)
        self.bar.model.Params.Method = 2
        self.bar.model.Params.Crossover = 0
        self.oracle = BinaryOracle(inst, self.env, cfg)
        self.counters = Counters()
        self.cache: dict = {}
        self.ns = SimpleNamespace(inst=inst, env=self.env, cfg=cfg)

    def q(self, s: int, z: np.ndarray) -> tuple:
        """(Q_s(z), Status, Laufzeit, Work) mit Zwischenspeicher."""
        key = (int(s), z.tobytes())
        if key not in self.cache:
            inst = self.inst
            if inst.u @ z < inst.D_max - _rel_tol(inst.D_max):
                self.cache[key] = (np.nan, "kapazitaet", 0.0, 0.0)
            else:
                r = solve_copy_lp(self.lp, s, z.astype(float), LP_LIMIT, self.counters)
                self.cache[key] = (r.primal_value if r.ok else np.nan, "ok" if r.ok else (r.reason or r.status),
                                   r.runtime, r.work or 0.0)
        return self.cache[key]

    def qs(self, s: int, Z: np.ndarray) -> tuple:
        """Q_s für alle Zeilen von Z: Werte, ok-Maske, Kosten (LPs, Laufzeit, Work)."""
        res = [self.q(s, z) for z in Z]
        vals = np.array([r[0] for r in res], float)
        ok = np.array([r[1] == "ok" for r in res], bool)
        cost = (sum(r[1] != "kapazitaet" for r in res), sum(r[2] for r in res), sum(r[3] for r in res))
        return vals, ok, cost

    def dispose(self):
        for st in (self.lp, self.bar, self.oracle):
            st.model.dispose()
        self.env.dispose()


# ---------------------------------------------------------------------------
# N6: Fortsetzung einer Suche
# ---------------------------------------------------------------------------
def fortsetzen(R: Rechner, arr: dict, s: int, kappa_haupt: int, kappa: int) -> dict:
    cfg, y = R.cfg, arr["y"]
    rows = np.flatnonzero(arr["or_szenario"] == s)
    rows = rows[np.argsort(arr["or_t"][rows], kind="stable")]
    out = {"status": "unveraendert", "pruef_abw": np.nan, "schritte": []}
    stop = str(arr["such_stop"][s])
    if stop != "kappa":
        out["stop"], out["updates"] = stop, int(arr["such_updates"][s])
        if stop == "time_limit":
            out["status"] = "zeitende_hauptlauf"
        return out
    if (len(rows) != kappa_haupt + 1 or not arr["or_point_ok"][rows].all()
            or arr["or_fixed"][rows].any() or not np.array_equal(arr["or_t"][rows], np.arange(kappa_haupt + 1))):
        out.update(status="inkonsistent", stop=stop, updates=int(arr["such_updates"][s]))
        return out
    gap = float(arr["or_gap_param"][rows[0]])
    prox = ProxModel(R.ns, y, (), arr["lp_slope"][s])
    for r in rows[:-1]:
        prox.add_surface(float(arr["or_cx"][r]), arr["or_z"][r].astype(float))
    # Prüfung: lambda^kappa aus den Flächen t < kappa
    lam_chk = prox.solve(arr["or_lam"][rows[-2]], cfg.delta0 / (kappa_haupt + 1), MILP_LIMIT)
    if lam_chk is not None:
        ref = arr["or_lam"][rows[-1]]
        out["pruef_abw"] = float(np.max(np.abs(lam_chk - ref)) / max(1.0, np.max(np.abs(ref))))
    prox.add_surface(float(arr["or_cx"][rows[-1]]), arr["or_z"][rows[-1]].astype(float))
    prev_value, prev_lam = float(arr["or_hoehe"][rows[-1]]), arr["or_lam"][rows[-1]]
    out.update(status="fortgesetzt", stop="kappa", updates=kappa_haupt)
    for t in range(kappa_haupt + 1, kappa + 1):
        delta = cfg.delta0 / (t + 1)
        lam_t = prox.solve(prev_lam, delta, MILP_LIMIT)
        R.counters.prox_solves += 1
        if lam_t is None:
            out["stop"] = "prox_not_optimal"
            break
        res = solve_oracle(R.oracle, s, lam_t, MILP_LIMIT, gap, R.counters)
        out["updates"] = t
        out["schritte"].append((t, res, delta, dict(prox.last)))
        if res.point_ok:
            prox.add_surface(res.cx, res.z)
        if res.bound is None or not res.point_ok:
            out["stop"] = "no_bound_or_point"
            break
        value = res.value_at(y)
        if not inner_improved(prev_value, value, cfg.gamma):
            out["stop"] = "insufficient_lift"
            break
        prev_value, prev_lam = value, lam_t
    prox.dispose()
    return out


# ---------------------------------------------------------------------------
# Ein Lagrange-Anker
# ---------------------------------------------------------------------------
def anker(R: Rechner, name: str, meta: dict, arr: dict, teile: tuple, kappa_haupt: int, kappa: int) -> dict:
    inst, y, n = R.inst, arr["y"], R.inst.n
    R.cache = {}
    samples = np.flatnonzero(arr["sz_done"] & (arr["such_stop"] != ""))
    samples = samples[[np.any(arr["or_szenario"] == s) for s in samples]] if len(samples) else samples
    N = len(samples)
    out: dict = {"sz": samples.astype(np.int32)}
    chk = {}
    t0 = time.monotonic()

    if "N1" in teile:
        lam, val, ok, st, rt, wk, it = (np.full((N, n), np.nan), np.full(N, np.nan), np.zeros(N, bool),
                                        [], np.zeros(N), np.zeros(N), np.zeros(N))
        for a, s in enumerate(samples):
            r = _solve_lp(R.bar, inst, int(s), y, LP_LIMIT, "LP")
            R.counters.lp_solves += 1
            st.append(r.status)
            rt[a], wk[a], it[a] = r.runtime, r.work or 0.0, r.iterations or 0.0
            if r.slope is not None:
                lam[a], val[a], ok[a] = r.slope, r.primal_value, r.ok
        out.update(n1_lam=lam, n1_wert=val, n1_ok=ok, n1_status=np.array(st, dtype=str), n1_runtime=rt,
                   n1_work=wk, n1_iter=it)
        ref = arr["lp_value"][samples]
        fin = np.isfinite(val) & np.isfinite(ref)
        chk["n1_wert_max_rel_abw"] = float(np.max(np.abs(val[fin] - ref[fin]) / np.maximum(1.0, np.abs(ref[fin])),
                                                  initial=0.0))

    def kosten(prefix, costs):
        c = np.array(costs, float).reshape(N, 3)
        out[f"{prefix}_lps"], out[f"{prefix}_runtime"], out[f"{prefix}_work"] = c[:, 0].astype(np.int32), c[:, 1], c[:, 2]

    if "N2" in teile:
        rng = np.random.default_rng([zlib.crc32(name.encode()), int(meta["ord"])])
        Z = rundungen(y, inst.u, inst.D_max, rng)
        q, ok, costs = np.full((N, len(Z)), np.nan), np.zeros((N, len(Z)), bool), []
        for a, s in enumerate(samples):
            q[a], ok[a], c = R.qs(int(s), Z)
            costs.append(c)
        out.update(n2_z=Z, n2_q=q, n2_ok=ok)
        kosten("n2", costs)

    if "N3" in teile:
        z0 = basis_rundung(y, inst.u, inst.D_max)
        auf, zu = np.repeat(z0[None], n, 0), np.repeat(z0[None], n, 0)
        auf[np.arange(n), np.arange(n)], zu[np.arange(n), np.arange(n)] = 1, 0
        q0, qa, qz = np.full(N, np.nan), np.full((N, n), np.nan), np.full((N, n), np.nan)
        oka, okz, costs = np.zeros((N, n), bool), np.zeros((N, n), bool), []
        for a, s in enumerate(samples):
            q0[a] = R.q(int(s), z0)[0]
            qa[a], oka[a], ca = R.qs(int(s), auf)
            qz[a], okz[a], cz = R.qs(int(s), zu)
            # z0 selbst kommt in auf oder zu vor; je Muster einmal zählen
            used = {z.tobytes(): R.q(int(s), z) for z in (*auf, *zu)}
            costs.append((sum(v[1] != "kapazitaet" for v in used.values()), sum(v[2] for v in used.values()),
                          sum(v[3] for v in used.values())))
        out.update(n3_basis=z0, n3_q_basis=q0, n3_q_auf=qa, n3_q_zu=qz, n3_ok_auf=oka, n3_ok_zu=okz)
        kosten("n3", costs)

    if "N4" in teile:
        done = np.flatnonzero(arr["sz_done"])
        order = done[np.argsort(arr["sz_t_start"][done], kind="stable")]
        pos = {int(s): p for p, s in enumerate(order)}
        ors, ok_pt = arr["or_szenario"], arr["or_point_ok"]
        ptr, zs, qs, oks, qsz, qt, costs = [0], [], [], [], [], [], []
        for s in samples:
            p = pos[int(s)]
            prev = order[max(0, p - N4_VORGAENGER):p]
            seen, Z, src = set(), [], []
            for v in prev:
                rows = np.flatnonzero((ors == v) & ok_pt)
                for r in rows[np.argsort(arr["or_t"][rows], kind="stable")]:
                    key = arr["or_z"][r].tobytes()
                    if key not in seen:
                        seen.add(key)
                        Z.append(arr["or_z"][r])
                        src.append((int(v), int(arr["or_t"][r])))
            Z = np.array(Z, np.int8).reshape(len(Z), n)
            v_, o_, c = R.qs(int(s), Z) if len(Z) else (np.zeros(0), np.zeros(0, bool), (0, 0.0, 0.0))
            zs.append(Z), qs.append(v_), oks.append(o_), costs.append(c)
            qsz.append(np.array([x[0] for x in src], np.int32)), qt.append(np.array([x[1] for x in src], np.int32))
            ptr.append(ptr[-1] + len(Z))
        cat = lambda xs, dt, w=None: np.concatenate(xs).astype(dt) if xs else np.zeros((0,) if w is None else (0, w), dt)  # noqa: E731
        out.update(n4_ptr=np.array(ptr, np.int64), n4_z=cat(zs, np.int8, n).reshape(-1, n), n4_q=cat(qs, float),
                   n4_ok=cat(oks, bool), n4_quelle_sz=cat(qsz, np.int32), n4_quelle_t=cat(qt, np.int32))
        kosten("n4", costs)

    # Prüfungen N2–N4: Q_s(z) - lambda_t^T z >= L_t für alle Schritte der Suche (Gültigkeit der Bounds),
    # Q_s(z) = c^T x an belegten Oracle-Punkten
    viol, belegt_abw, belegt_n = 0.0, 0.0, 0
    for a, s in enumerate(samples):
        rows = np.flatnonzero(arr["or_szenario"] == s)
        Ls, lams = arr["or_L"][rows], arr["or_lam"][rows]
        fin = np.isfinite(Ls)
        pts = []
        if "n2_z" in out:
            pts.append((out["n2_z"][out["n2_ok"][a]], out["n2_q"][a][out["n2_ok"][a]]))
        if "n4_ptr" in out:
            lo, hi = out["n4_ptr"][a], out["n4_ptr"][a + 1]
            m_ = out["n4_ok"][lo:hi]
            pts.append((out["n4_z"][lo:hi][m_], out["n4_q"][lo:hi][m_]))
        for Z, qv in pts:
            if len(Z) and fin.any():
                g = qv[:, None] - Z.astype(float) @ lams[fin].T - Ls[fin][None, :]
                viol = max(viol, float(np.max(-g / np.maximum(1.0, np.abs(Ls[fin]))[None, :], initial=0.0)))
        bel = rows[arr["or_q_belegt"][rows]]
        for r in bel:
            key = (int(s), arr["or_z"][r].tobytes())
            if key in R.cache and R.cache[key][1] == "ok":
                belegt_n += 1
                belegt_abw = max(belegt_abw, abs(R.cache[key][0] - arr["or_cx"][r]) / max(1.0, abs(arr["or_cx"][r])))
    chk.update(bound_verletzung_max_rel=viol, belegt_geprueft=belegt_n, belegt_max_rel_abw=belegt_abw)

    if "N6" in teile:
        st, stop, upd, abw = [], [], np.zeros(N, np.int32), np.full(N, np.nan)
        ptr, cols = [0], {k: [] for k in ("t", "lam", "L", "U", "z", "cx", "hoehe", "status", "runtime", "work",
                                          "nodes", "delta", "eta", "flaechen", "qp_status", "q_belegt")}
        for a, s in enumerate(samples):
            try:
                o = fortsetzen(R, arr, int(s), kappa_haupt, kappa)
            except RunAbort as exc:
                o = {"status": "fehler", "stop": f"fehler: {exc}", "updates": int(arr["such_updates"][s]),
                     "pruef_abw": np.nan, "schritte": []}
            st.append(o["status"]), stop.append(o["stop"])
            upd[a], abw[a] = o["updates"], o["pruef_abw"]
            for t, res, delta, last in o["schritte"]:
                h = res.value_at(y)
                cols["t"].append(t), cols["lam"].append(res.lam), cols["L"].append(np.nan if res.bound is None else res.bound)
                cols["U"].append(np.nan if res.incumbent is None else res.incumbent)
                cols["z"].append(res.z if res.z is not None else np.full(n, -1, np.int8))
                cols["cx"].append(np.nan if res.cx is None else res.cx), cols["hoehe"].append(np.nan if h is None else h)
                cols["status"].append(res.status), cols["runtime"].append(res.runtime), cols["work"].append(res.work)
                cols["nodes"].append(res.nodes), cols["delta"].append(delta)
                cols["eta"].append(np.nan if last.get("eta") is None else last["eta"])
                cols["flaechen"].append(last["surfaces"]), cols["qp_status"].append(last["status"])
                cols["q_belegt"].append(res.q_proven)
            ptr.append(ptr[-1] + len(o["schritte"]))
        out.update(n6_status=np.array(st, dtype=str), n6_stop=np.array(stop, dtype=str), n6_updates=upd,
                   n6_pruef_abw=abw, n6_schritt_ptr=np.array(ptr, np.int64))
        for k, v in cols.items():
            if k == "lam":
                out[f"n6_schritt_{k}"] = np.array(v, float).reshape(len(v), n)
            elif k == "z":
                out[f"n6_schritt_{k}"] = np.array(v, np.int8).reshape(len(v), n)
            elif k in ("status", "qp_status"):
                out[f"n6_schritt_{k}"] = np.array(v, dtype=str)
            elif k == "q_belegt":
                out[f"n6_schritt_{k}"] = np.array(v, bool)
            else:
                out[f"n6_schritt_{k}"] = np.array(v, float)
        fin = np.isfinite(abw)
        chk.update(n6_fortgesetzt=int(np.sum(np.array(st) == "fortgesetzt")),
                   n6_pruef_max_abw=float(np.max(abw[fin], initial=0.0)), n6_milp=int(len(cols["t"])))
    chk["laufzeit"] = time.monotonic() - t0
    return out, chk


# ---------------------------------------------------------------------------
# N5: Kandidaten einer Instanz
# ---------------------------------------------------------------------------
def kandidaten(R: Rechner, files: list[Path]) -> tuple[dict, dict]:
    inst = R.inst
    seen, Z, ords, quelle, ref = {}, [], [], [], []
    for f in files:
        meta, arr = lade_anker(f)
        if "bw_z" not in arr:
            continue
        for b in range(len(arr["bw_z"])):
            key = arr["bw_z"][b].tobytes()
            lo, hi = arr["bw_ptr"][b], arr["bw_ptr"][b + 1]
            if key not in seen:
                seen[key] = len(Z)
                Z.append(arr["bw_z"][b]), ords.append(meta["ord"]), quelle.append(str(arr["bw_quelle"][b]))
            ref.append((seen[key], arr["bw_sz"][lo:hi], arr["bw_sz_q"][lo:hi], arr["bw_sz_status"][lo:hi]))
    C, S = len(Z), inst.S
    q, st = np.full((C, S), np.nan), np.full((C, S), "", dtype="<U10")
    rt, wk = np.zeros((C, S)), np.zeros((C, S))
    t0 = time.monotonic()
    for c, z in enumerate(Z):
        R.cache = {}
        for s in range(S):
            q[c, s], st[c, s], rt[c, s], wk[c, s] = R.q(s, z)
    abw, n_ref = 0.0, 0
    for c, sz, qq, ss in ref:
        m_ = (ss == "optimal") & np.isfinite(qq) & (st[c, sz] == "ok")
        n_ref += int(m_.sum())
        if m_.any():
            abw = max(abw, float(np.max(np.abs(q[c, sz[m_]] - qq[m_]) / np.maximum(1.0, np.abs(qq[m_])))))
    ok = st == "ok"
    ub = np.where(ok.all(axis=1), np.array(Z, float) @ inst.f + np.where(ok, q, 0.0) @ inst.p, np.nan) if C else np.zeros(0)
    data = {"z": np.array(Z, np.int8).reshape(C, inst.n), "ord": np.array(ords, np.int32),
            "quelle": np.array(quelle, dtype=str), "q": q, "status": st, "runtime": rt, "work": wk, "ub": ub}
    return data, {"kandidaten": C, "lps": int(np.sum(st != "kapazitaet")), "hauptlauf_verglichen": n_ref,
                  "hauptlauf_max_rel_abw": abw, "laufzeit": time.monotonic() - t0}


# ---------------------------------------------------------------------------
# Eine Instanz
# ---------------------------------------------------------------------------
def _config(run_dir: Path) -> Config:
    man = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    c = man["config"]
    keys = ("kappa", "delta0", "gamma", "threads", "seed", "soft_mem_gb")
    return dataclasses.replace(Config(), **{k: c[k] for k in keys})


def _speichern(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp.npz")
    with open(tmp, "wb") as fh:
        np.savez_compressed(fh, **data)
    os.replace(tmp, path)


def run_instance(name: str, run_dir: str, out_dir: str, teile: tuple = TEILE, kappa: int = KAPPA,
                 loader=None) -> dict:
    from .cli import _quiet_gurobi, load_any

    _quiet_gurobi()
    run_dir, out_dir = Path(run_dir), Path(out_dir) / name
    out_dir.mkdir(parents=True, exist_ok=True)
    inst = (loader or load_any)(name)[0]
    cfg = _config(run_dir)
    R = Rechner(inst, cfg)
    files = anchor_files(run_chain(run_dir))
    t0 = time.monotonic()
    summ = {"instanz": name, "lauf": str(run_dir), "teile": list(teile), "kappa": kappa,
            "kappa_hauptlauf": cfg.kappa, "anker": {}, "n5": None}
    anker_teile = tuple(t for t in teile if t != "N5")
    try:
        if anker_teile:
            for f in files:
                meta, arr = lade_anker(f)
                if meta["phase"] != "LAGRANGE":
                    continue
                target = out_dir / f.name
                if target.exists():
                    summ["anker"][f.stem] = json.loads(str(np.load(target)["meta"]))["pruefung"]
                    continue
                data, chk = anker(R, name, meta, arr, anker_teile, cfg.kappa, kappa)
                info = {"instanz": name, "ord": meta["ord"], "anchor_id": meta["anchor_id"], "quelle": str(f),
                        "teile": list(anker_teile), "kappa": kappa, "kappa_hauptlauf": cfg.kappa,
                        "n4_vorgaenger": N4_VORGAENGER, "pruefung": chk}
                data["meta"] = np.array(json.dumps(info, default=float))
                _speichern(target, data)
                summ["anker"][f.stem] = chk
                print(f"{name} {meta['anchor_id']}: {len(data['sz'])} Beispiele, {chk['laufzeit']:.0f} s", flush=True)
        if "N5" in teile:
            target = out_dir / "n5_kandidaten.npz"
            if target.exists():
                summ["n5"] = json.loads(str(np.load(target)["meta"]))
            else:
                data, chk = kandidaten(R, files)
                data["meta"] = np.array(json.dumps(chk, default=float))
                _speichern(target, data)
                summ["n5"] = chk
                print(f"{name} N5: {chk['kandidaten']} Kandidaten, {chk['laufzeit']:.0f} s", flush=True)
        summ["status"] = "fertig"
    except Exception as exc:  # noqa: BLE001 – Fehler je Instanz melden, andere Instanzen laufen weiter
        summ["status"], summ["fehler"] = "fehler", f"{exc}\n{traceback.format_exc()}"
    finally:
        R.dispose()
    summ["laufzeit"] = time.monotonic() - t0
    summ["zaehler"] = dataclasses.asdict(R.counters)
    (out_dir / "zusammenfassung.json").write_text(json.dumps(summ, indent=1, default=float) + "\n", encoding="utf-8")
    return summ


def run_suite(suite_dir: Path, out_dir: Path, instances=None, teile: tuple = TEILE, kappa: int = KAPPA,
              parallel: int = 4, loader=None) -> dict:
    runs = suite_runs(suite_dir)
    names = [n for n in runs if instances is None or n in instances]
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"suite": str(suite_dir), "teile": list(teile), "kappa": kappa, "n4_vorgaenger": N4_VORGAENGER,
              "lp_limit": LP_LIMIT, "milp_limit": MILP_LIMIT, "parallel": parallel,
              "gurobi": ".".join(map(str, gp.gurobi.version())), "gestartet": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "instanzen": {}}
    path = out_dir / "nachlauf.json"
    path.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    names.sort(key=lambda n: -len(list((runs[n] / "anker").glob("*LAGRANGE*"))))   # größte zuerst
    args = [(n, str(runs[n]), str(out_dir), teile, kappa, loader) for n in names]
    if parallel <= 1:
        results = [run_instance(*a) for a in args]
    else:
        with ProcessPoolExecutor(max_workers=parallel) as ex:
            futs = [ex.submit(run_instance, *a) for a in args]
            results = []
            for fu in as_completed(futs):
                r = fu.result()
                results.append(r)
                report["instanzen"][r["instanz"]] = {k: r[k] for k in ("status", "laufzeit")}
                path.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
                print(f"{r['instanz']}: {r['status']} ({r['laufzeit']:.0f} s)", flush=True)
    for r in results:
        report["instanzen"][r["instanz"]] = {k: r[k] for k in ("status", "laufzeit")}
    report["fertig"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    path.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return report
