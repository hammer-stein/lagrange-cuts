"""Trainingsdatensatz für das Netz aus den Ankerdateien einer Suite ([K18]; netz-prototyp.md
S2, B2.2–B2.4, B3.1–B3.2; auftrag-datenerfassung-vollstaendig.md Abschnitte 3 und 5).

    python -m bdd3_cfls.cli datensatz ergebnisse/<suite>

schreibt BDD3/PROX/datensatz/<zeitstempel>_<suite>/ mit (der aktuelle Datensatz liegt in BDD3/Trainingsdaten und BDD3/Testdaten)
    train/<instanz>.npz   die 12 Trainingsinstanzen
    test/<instanz>.npz    cap101, cap112, cap123, cap134 (B2.2)
    manifest.json         Quelle, Split, Zählungen, Schema aller Felder
    uebersicht.md         Anker/Solves/Abbruchgründe je Phase, Stichprobenprüfungen, Deckungsmatrix

Ein Beispiel ist ein Paar (Lagrange-Anker k, Szenario s) mit protokollierter PROX-Suche.
Vorhersagezeitpunkt = Beginn der Bearbeitung von s am Anker (nach Kopie-LP, vor dem ersten MILP).
Alle Eingaben (E..) nutzen nur, was zu diesem Zeitpunkt bekannt war (B3.1):
    * Kopie-LP an (y^k, s) und theta aus dem erzeugenden Master-Solve,
    * Gedächtnis = Oracle-Punkte desselben Szenarios aus früheren Ankern (ord < ord des Ankers),
    * Cuts des erzeugenden Masters (Cut-ID < anker_n_cuts) und dessen Dualwerte.
Ergebnisse der eigenen PROX-Suche stehen nur in ziel_* und schritt_* (Ziel-/Vergleichsdaten).
Der erste Prototyp nutzt die Beispiele mit bsp_k == 1.

Punkt-Tabelle pkt_*: jede geprüfte Oracle-Lösung und jede Pool-Lösung aller SB-/Lagrange-Anker.
Gedächtnisregeln für ein Beispiel (ord_a, s):
    E19 M1   pkt_szenario == s, pkt_phase == "SB"
    E28 M4   pkt_szenario == s, pkt_phase == "LAGRANGE", pkt_ord < ord_a, pkt_quelle == "orakel"
    E20      pkt_szenario == s, pkt_ord < ord_a, pkt_quelle == "pool"
    E23      pkt_ord == ord_a, pkt_szenario < s (nur sequenzieller Einsatz; Q_s(z) erst im Nachlauf N4)
pkt_q_belegt: c^T x = Q_s(z) belegt (Oracle optimal mit U = L). Pool-Lösungen sind zulässig,
c^T x ist dort nur obere Schranke von Q_s(z) (die Fläche c^T x - lambda^T z bleibt gültig).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from .data import BDD3_DIR
from .erfassung import lade_anker

TEST_INSTANCES = ("cap101", "cap112", "cap123", "cap134")      # B2.2
DATASET_DIR = BDD3_DIR / "datensatz"
VERSION = 1


# ---------------------------------------------------------------------------
# Laufordner finden: neuester Lauf je Instanz, frühere Läufe über den Checkpoint
# ---------------------------------------------------------------------------
def run_chain(run_dir: Path) -> list[Path]:
    """Laufordner in zeitlicher Reihenfolge (fortgesetzte Läufe hinter ihrer Quelle)."""
    chain = [run_dir]
    while True:
        man = json.loads((chain[0] / "manifest.json").read_text(encoding="utf-8"))
        src = man.get("fortgesetzt_aus")
        if not src:
            return chain
        p = Path(src)
        p = p if p.is_absolute() else BDD3_DIR / p
        chain.insert(0, p.parent)


def anchor_files(chain: list[Path]) -> list[Path]:
    """Je ord die Datei des spätesten Laufs; ENDE nur, wenn sie die letzte ist.
    Ein fortgesetzter Lauf ersetzt seine Quelle ab seinem ersten ord ganz (11.11.2026): spätere Anker der Quelle,
    die der Fortsetzung nicht mehr entsprechen (z. B. Warmstart ab checkpoint_SB, kürzer als der Ausgangslauf),
    fallen weg. Für Fortsetzungen, die weiter reichen als ihre Quelle (anker25), ändert sich nichts."""
    by_ord: dict[int, Path] = {}
    for d in chain:
        files = sorted((d / "anker").glob("*.npz"))
        if files:
            first = min(int(f.name.split("_", 1)[0]) for f in files)
            by_ord = {k: v for k, v in by_ord.items() if k < first}
        for f in files:
            by_ord[int(f.name.split("_", 1)[0])] = f
    out = [by_ord[k] for k in sorted(by_ord)]
    return [f for i, f in enumerate(out) if not f.stem.endswith("_ENDE") or i == len(out) - 1]


def suite_runs(suite_dir: Path) -> dict[str, Path]:
    runs = {}
    for summ in sorted(suite_dir.glob("*/summary.json"), key=lambda s: (len(run_chain(s.parent)), s.parent.name)):
        runs[json.loads(summ.read_text(encoding="utf-8"))["instance"]] = summ.parent
    return runs


# ---------------------------------------------------------------------------
# Hilfen
# ---------------------------------------------------------------------------
def _eps(a, b):
    return 1e-7 + 1e-9 * max(1.0, abs(a), abs(b))


def _master_lb(inst, n_cuts, pi_id, pi, pi_cap, c_scen, c_kind, c_a, c_lam) -> float:
    """Duale LB des Masters aus gespeicherten Dualen und Cut-Tabelle (wie oracles.master_certificate)."""
    w = np.zeros(n_cuts)
    w[pi_id] = np.maximum(pi, 0.0)
    scen = np.where(c_kind[:n_cuts] == "FEAS", -1, c_scen[:n_cuts])
    tot = np.bincount(scen[scen >= 0], weights=w[scen >= 0], minlength=inst["S"])
    scale = np.where(tot > inst["p"], inst["p"] / np.where(tot > 0, tot, 1.0), 1.0)
    w = np.where(scen >= 0, w * scale[np.maximum(scen, 0)], w)
    pc = max(pi_cap, 0.0)
    b = inst["D_max"] * pc + c_a[:n_cuts] @ w
    ay = inst["u"] * pc - c_lam[:n_cuts].T @ w
    return float(b + np.minimum(0.0, inst["f"] - ay).sum())


# ---------------------------------------------------------------------------
# Eine Instanz
# ---------------------------------------------------------------------------
def _nachlauf_anker(nl_dir: Path | None, fname: str):
    """[K19] Nachlaufdatei eines Ankers: ({Szenario: Zeile}, Arrays, Prüfung) oder None."""
    if nl_dir is None or not (nl_dir / fname).exists():
        return None
    with np.load(nl_dir / fname, allow_pickle=False) as z:
        arr = {k: z[k] for k in z.files}
    return {int(s): r for r, s in enumerate(arr["sz"])}, arr, json.loads(str(arr["meta"]))["pruefung"]


def build_instance(name: str, run_dir: Path, inst_obj, manifest: dict | None,
                   nachlauf_dir: Path | None = None) -> tuple[dict, dict]:
    chain = run_chain(run_dir)
    files = anchor_files(chain)
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    n, m, S = inst_obj.n, inst_obj.m, inst_obj.S
    inst = {"f": inst_obj.f, "u": inst_obj.u, "c": inst_obj.c, "d": inst_obj.d, "p": inst_obj.p,
            "D_max": float(inst_obj.D_max), "S": S}

    anchors, metas = [], []
    pkt = {k: [] for k in ("szenario", "ord", "phase", "t", "quelle", "z", "cx", "q_belegt")}
    cuts = {k: [] for k in ("id", "szenario", "kind", "a", "lam", "ord", "quelle")}
    bw = {k: [] for k in ("ord", "quelle", "z", "ub", "complete", "n_sz", "sz", "q", "status")}
    checks = {"hoehe_max_abw": 0.0, "lb_max_rel_abw": 0.0, "lb_geprueft": 0, "pool_inkonsistent": 0,
              "pool_geprueft": 0}
    stats = {}
    for f in files:
        meta, arr = lade_anker(f)
        metas.append(meta)
        anchors.append(arr)
        ph = meta["phase"]
        st = stats.setdefault(ph, {"anker": 0, "vollstaendig": 0, "szenarien": 0, "lp": 0, "feas": 0,
                                   "milp": 0, "pool_loesungen": 0, "e2_bewertungen": 0})
        if ph not in ("INIT", "ENDE"):
            st["anker"] += 1
            st["vollstaendig"] += int(meta["vollstaendig"])
            st["szenarien"] += int(arr["sz_done"].sum())
            st["lp"] += int(arr["sz_done"].sum())
            st["feas"] += int((arr["feas_status"] != "").sum())
            st["milp"] += len(arr["or_t"])
            st["pool_loesungen"] += len(arr["pool_cx"])
        if "bw_z" in arr:
            st["e2_bewertungen"] += len(arr["bw_z"])
            for b in range(len(arr["bw_z"])):
                lo, hi = arr["bw_ptr"][b], arr["bw_ptr"][b + 1]
                bw["ord"].append(meta["ord"]), bw["quelle"].append(arr["bw_quelle"][b])
                bw["z"].append(arr["bw_z"][b]), bw["ub"].append(arr["bw_ub"][b])
                bw["complete"].append(arr["bw_complete"][b]), bw["n_sz"].append(hi - lo)
                bw["sz"].append(arr["bw_sz"][lo:hi]), bw["q"].append(arr["bw_sz_q"][lo:hi])
                bw["status"].append(arr["bw_sz_status"][lo:hi])
        if "neu_cut_id" in arr:
            for key, src in (("id", "neu_cut_id"), ("szenario", "neu_cut_szenario"), ("kind", "neu_cut_kind"),
                             ("a", "neu_cut_intercept"), ("lam", "neu_cut_slope"), ("quelle", "neu_cut_quelle")):
                cuts[key].append(arr[src])
            cuts["ord"].append(np.full(len(arr["neu_cut_id"]), meta["ord"]))
        if ph in ("SB", "LAGRANGE"):
            ok = arr["or_point_ok"]
            K = len(ok)
            pkt["szenario"].append(arr["or_szenario"][ok]), pkt["ord"].append(np.full(ok.sum(), meta["ord"]))
            pkt["phase"].append(np.full(ok.sum(), ph)), pkt["t"].append(arr["or_t"][ok])
            pkt["quelle"].append(np.full(ok.sum(), "orakel")), pkt["z"].append(arr["or_z"][ok])
            pkt["cx"].append(arr["or_cx"][ok]), pkt["q_belegt"].append(arr["or_q_belegt"][ok])
            cnt = np.diff(arr["pool_ptr"])
            pok = arr["pool_ok"]
            rows = np.repeat(np.arange(K), cnt)
            pkt["szenario"].append(arr["or_szenario"][rows][pok]), pkt["ord"].append(np.full(pok.sum(), meta["ord"]))
            pkt["phase"].append(np.full(pok.sum(), ph)), pkt["t"].append(arr["or_t"][rows][pok])
            pkt["quelle"].append(np.full(pok.sum(), "pool")), pkt["z"].append(arr["pool_z"][pok])
            pkt["cx"].append(arr["pool_cx"][pok]), pkt["q_belegt"].append(np.zeros(pok.sum(), bool))
            # Prüfungen: Cuthöhe L + lambda^T y^k, Pool-Lösung 0 = Incumbent
            L = arr["or_L"]
            fin = np.isfinite(L)
            if fin.any():
                h = L[fin] + arr["or_lam"][fin] @ arr["y"]
                checks["hoehe_max_abw"] = max(checks["hoehe_max_abw"],
                                              float(np.max(np.abs(h - arr["or_hoehe"][fin]) /
                                                           np.maximum(1.0, np.abs(h)))))
            first = arr["pool_ptr"][:-1][cnt > 0]
            sel = np.flatnonzero(cnt > 0)
            good = ok[sel]
            checks["pool_geprueft"] += int(good.sum())
            checks["pool_inkonsistent"] += int(np.sum(
                (np.any(arr["pool_z"][first[good]] != arr["or_z"][sel[good]], axis=1))
                | (np.abs(arr["pool_cx"][first[good]] - arr["or_cx"][sel[good]]) > 1e-6 *
                   np.maximum(1.0, np.abs(arr["or_cx"][sel[good]])))))

    cat = lambda xs, dt=None, w=None: (np.concatenate(xs) if xs else          # noqa: E731
                                       np.zeros((0,) if w is None else (0, w), dt or float))
    C = {k: cat(v, w=n if k == "lam" else None) for k, v in cuts.items()}
    order = np.argsort(C["id"], kind="stable")
    C = {k: v[order] for k, v in C.items()}
    if len(C["id"]) and not np.array_equal(C["id"], np.arange(len(C["id"]))):
        raise ValueError(f"{name}: Cut-IDs nicht lückenlos")
    P = {k: cat(v, w=n if k == "z" else None) for k, v in pkt.items()}

    # ------------------------------------------------------------------
    # Anker-Tabelle (alle Phasen) und Master-Duale (P7, P8)
    # ------------------------------------------------------------------
    real = [i for i, mt in enumerate(metas) if mt["phase"] not in ("INIT", "ENDE")]
    A = {"ord": np.array([metas[i]["ord"] for i in real], np.int32),
         "phase": np.array([metas[i]["phase"] for i in real]),
         "id": np.array([metas[i]["anchor_id"] for i in real]),
         "binaer": np.array([bool(metas[i]["binaer"]) for i in real]),
         "vollstaendig": np.array([bool(metas[i]["vollstaendig"]) for i in real]),
         "t_start": np.array([metas[i]["t_start"] for i in real]),
         "t_end": np.array([metas[i]["t_end"] for i in real]),
         "y": np.array([anchors[i]["y"] for i in real]).reshape(len(real), n),
         "y_master": np.array([anchors[i]["y_master"] for i in real]).reshape(len(real), n),
         "theta": np.array([anchors[i]["theta"] for i in real]).reshape(len(real), S)}
    nc, mlb, mobj, mcap, mok = [], [], [], [], []
    rc, pi_ids, pi_vals = [], [], []
    for i in real:
        mt, arr = metas[i]["master"], anchors[i]
        if mt is None:
            nc.append(-1), mlb.append(np.nan), mobj.append(np.nan), mcap.append(np.nan), mok.append(False)
            rc.append(np.full(n, np.nan)), pi_ids.append(np.zeros(0, np.int32)), pi_vals.append(np.zeros(0))
            continue
        sc = arr["master_scalars"]
        nc.append(mt["n_cuts"]), mcap.append(sc[0]), mobj.append(sc[1]), mlb.append(sc[2]), mok.append(mt["ok"])
        rc.append(arr["master_rc_y"]), pi_ids.append(arr["master_pi_cut_id"]), pi_vals.append(arr["master_pi"])
        if mt["ok"] and mt["n_pi_rows"] == mt["n_cuts"]:
            lb = _master_lb(inst, mt["n_cuts"], arr["master_pi_cut_id"], arr["master_pi"], sc[0],
                            C["szenario"], C["kind"], C["a"], C["lam"])
            checks["lb_geprueft"] += 1
            checks["lb_max_rel_abw"] = max(checks["lb_max_rel_abw"], abs(lb - sc[2]) / max(1.0, abs(sc[2])))
    A.update(n_cuts=np.array(nc, np.int64), master_lb=np.array(mlb), master_obj=np.array(mobj),
             master_pi_cap=np.array(mcap), master_ok=np.array(mok, bool),
             master_rc_y=np.array(rc).reshape(len(real), n))
    pi_ptr = np.zeros(len(real) + 1, np.int64)
    pi_ptr[1:] = np.cumsum([len(x) for x in pi_ids])
    A["pi_ptr"], A["pi_cut_id"], A["pi_wert"] = pi_ptr, cat(pi_ids, np.int32), cat(pi_vals)
    A["k"] = np.zeros(len(real), np.int32)
    for ph in set(A["phase"]):
        sel = A["phase"] == ph
        A["k"][sel] = np.arange(1, sel.sum() + 1)

    # ------------------------------------------------------------------
    # Beispiele: (Lagrange-Anker, Szenario)
    # ------------------------------------------------------------------
    by_scen_pts = {}
    orc = (P["quelle"] == "orakel") & P["q_belegt"]
    for s in range(S):
        idx = np.flatnonzero(orc & (P["szenario"] == s))
        by_scen_pts[s] = idx[np.argsort(P["ord"][idx], kind="stable")]
    cut_by_scen = {s: np.flatnonzero((C["szenario"] == s) & (C["kind"] != "FEAS")) for s in range(S)}
    c_bar = float(inst_obj.c.mean())
    f_ref = float(np.median(inst_obj.f[inst_obj.f > 0])) if np.any(inst_obj.f > 0) else 0.0
    u_sorted = np.sort(inst_obj.u)[::-1]
    n_min = int(np.searchsorted(np.cumsum(u_sorted), inst_obj.D_max - 1e-9) + 1)
    near5 = np.sort(inst_obj.c, axis=1)[:, :min(5, m)].mean(axis=1)

    out = {k: [] for k in SAMPLE_KEYS + NL_KEYS}
    steps = {k: [] for k in STEP_KEYS}
    steps50 = {k: [] for k in STEP50_KEYS}
    nl_checks = {}
    prev_label: dict[int, np.ndarray] = {}
    for ai, i in enumerate(real):
        if metas[i]["phase"] != "LAGRANGE":
            continue
        arr, ord_a, y = anchors[i], metas[i]["ord"], anchors[i]["y"]
        nl = _nachlauf_anker(nachlauf_dir, files[i].name)
        if nl is not None:
            for k, v in nl[2].items():
                if isinstance(v, (int, float)) and k != "laufzeit":
                    nl_checks[k] = (nl_checks.get(k, 0) + v) if k.endswith(("geprueft", "fortgesetzt", "milp")) \
                        else max(nl_checks.get(k, 0.0), v)
        n_cuts = int(A["n_cuts"][ai])
        lo_pi, hi_pi = A["pi_ptr"][ai], A["pi_ptr"][ai + 1]
        pi_full = np.zeros(max(n_cuts, 0))
        if n_cuts > 0:
            pi_full[A["pi_cut_id"][lo_pi:hi_pi]] = A["pi_wert"][lo_pi:hi_pi]
        cut_val = C["a"][:n_cuts] + C["lam"][:n_cuts] @ arr["y_master"] if n_cuts > 0 else np.zeros(0)
        or_s, or_t = arr["or_szenario"], arr["or_t"]
        for s in np.flatnonzero(arr["sz_done"] & (arr["such_stop"] != "")):
            rows = np.flatnonzero(or_s == s)
            rows = rows[np.argsort(or_t[rows], kind="stable")]
            if len(rows) == 0:
                continue
            q = arr["lp_value"][s]
            lp_ok = bool(arr["lp_ok"][s]) and q > 0
            lam_hat = arr["lp_slope"][s]
            d = inst_obj.d[s]
            xlo, xhi = arr["lp_x_ptr"][s], arr["lp_x_ptr"][s + 1]
            xi, xv = arr["lp_x_idx"][xlo:xhi], arr["lp_x_val"][xlo:xhi]
            load = np.bincount(xi // m, weights=xv, minlength=n)
            cap = inst_obj.u * y
            # Gedächtnis (M1 und M4): belegte Oracle-Punkte desselben Szenarios aus früheren Ankern
            mem = by_scen_pts[s]
            mem = mem[P["ord"][mem] < ord_a]
            e6, e25, e13, ties = np.nan, np.full(n, np.nan), np.full(n, np.nan), 0
            if len(mem):
                Z = P["z"][mem].astype(float)
                vals = P["cx"][mem] - Z @ lam_hat
                vmin = vals.min()
                e6 = float(vmin + lam_hat @ y)
                tie = np.unique(Z[vals - vmin <= _eps(vmin, vmin)], axis=0)
                ties = len(tie)
                e25 = y - tie.mean(axis=0)
                e13 = np.unique(Z, axis=0).mean(axis=0)
            # E21/E27: Cuts des erzeugenden Masters für Szenario s
            cs = cut_by_scen[s]
            cs = cs[cs < n_cuts]
            e21_id, e21_gap, e27, e27_ok = -1, np.nan, np.full(n, np.nan), False
            if len(cs):
                j = cs[np.argmax(cut_val[cs])]
                e21_id, e21_gap = int(j), float(arr["theta"][s] - cut_val[j])
                w = pi_full[cs]
                if w.sum() > 0:
                    e27, e27_ok = (w @ C["lam"][cs]) / w.sum(), True
            # Ziel: beste protokollierte Steigung (B2.3), erster Schritt bei Gleichstand
            h = arr["or_hoehe"][rows]
            hb = np.where(np.isfinite(h), h, -np.inf)
            b = int(np.argmax(hb))
            vals_out = {
                "bsp_anker": ai, "bsp_ord": ord_a, "bsp_k": int(A["k"][ai]), "bsp_szenario": int(s),
                "bsp_id": f"{name}|LAGRANGE|{metas[i]['anchor_id']}|s{s:03d}",
                "bsp_t_vorhersage": arr["sz_t_start"][s],
                "roh_q_lp": q, "roh_lp_ok": lp_ok, "roh_lam_hat": lam_hat, "roh_lp_achsenabschnitt": arr["lp_intercept"][s],
                "roh_alpha": arr["lp_alpha"][s], "roh_mu": arr["lp_mu"][s], "roh_rho": arr["lp_rho"][s],
                "roh_theta": arr["theta"][s], "roh_y": y, "roh_x_idx": xi, "roh_x_val": xv,
                "E01": q, "E02": inst_obj.D_max / inst_obj.u.sum(), "E03": np.array([y.sum(), n_min], float),
                "E04": n * f_ref / q if lp_ok else np.nan, "E05": arr["theta"][s] / q if lp_ok else np.nan,
                "E06": e6, "E06_maske": bool(len(mem)) and lp_ok, "E07": y,
                "E08": n * lam_hat / q if lp_ok else np.full(n, np.nan),
                "E11": (inst_obj.c @ d) / d.sum() if d.sum() > 0 else np.full(n, np.nan),
                "E12_auslastung": np.where(cap > 0, load / np.where(cap > 0, cap, 1.0), np.nan),
                "E12_maske": cap > 0, "E12_mu": arr["lp_mu"][s],
                "E13": e13, "E13_maske": bool(len(mem)),
                "E15": d / d.mean() if d.mean() > 0 else np.full(m, np.nan), "E16": arr["lp_alpha"][s],
                "E18_val": xv / np.maximum(d[xi % m], 1e-300),
                "E19_anzahl": int(np.sum((P["szenario"] == s) & (P["phase"] == "SB") & (P["quelle"] == "orakel"))),
                "E20_anzahl": int(np.sum((P["szenario"] == s) & (P["ord"] < ord_a) & (P["quelle"] == "pool"))),
                "E21_cut_id": e21_id, "E21_luecke": e21_gap, "E21_anzahl": len(cs),
                "E25": e25, "E25_maske": bool(len(mem)), "E25_gleichstand": ties,
                "E26": d.sum() / cap.sum() if cap.sum() > 0 else np.nan,
                "E27": e27, "E27_maske": e27_ok,
                "E28_anzahl": int(np.sum((P["szenario"] == s) & (P["phase"] == "LAGRANGE") & (P["ord"] < ord_a)
                                         & (P["quelle"] == "orakel"))),
                "E29": prev_label.get(int(s), np.full(n, np.nan)), "E29_maske": int(s) in prev_label,
                "E30_sa_low": arr["lp_sa_low"][s], "E30_sa_up": arr["lp_sa_up"][s],
                "E30_basis": arr["lp_copy_basis"][s], "E30_maske": bool(arr["lp_sa_ok"][s]),
                "ziel_lam": arr["or_lam"][rows[b]], "ziel_hoehe": hb[b], "ziel_t": int(or_t[rows[b]]),
                "ziel_hoehe_sb": hb[0], "ziel_hoehe_lp": arr["lp_cert"][s],
                "ziel_cut_kind": arr["cut_kind"][s], "ziel_cut_wert": arr["cut_value"][s],
                "ziel_eingefuegt": bool(arr["cut_inserted"][s]), "ziel_cut_id": int(arr["cut_id"][s]),
                "ziel_stop": arr["such_stop"][s], "ziel_updates": int(arr["such_updates"][s]),
                "ziel_milp": len(rows),
            }
            vals_out.update(_nachlauf_werte(nl, int(s), n, q, lp_ok, arr, rows, hb, b, steps50))
            for k, v in vals_out.items():
                out[k].append(v)
            prev_label[int(s)] = arr["or_lam"][rows[b]]
            for k, src in STEP_SOURCES.items():
                steps[k].append(arr[src][rows])

    N = len(out["bsp_szenario"])
    data = {}
    sparse = {}
    for key, fields in SPARSE_SETS.items():
        ptr = np.zeros(N + 1, np.int64)
        ptr[1:] = np.cumsum([len(x) for x in out[fields[0]]])
        sparse[f"{key}_ptr"] = ptr
        for fld in fields:
            sparse[fld] = cat(out.pop(fld), np.int8 if fld.endswith("_z") else
                              (np.int32 if "quelle" in fld else float), w=n if fld.endswith("_z") else None)
    data.update(sparse)
    # Instanz
    data.update(inst_f=inst_obj.f, inst_u=inst_obj.u, inst_c=inst_obj.c, inst_d=inst_obj.d, inst_p=inst_obj.p,
                inst_D_max=np.float64(inst_obj.D_max), E10=inst_obj.f == 0, E11_naechste=near5,
                E17=inst_obj.c / c_bar)
    data.update({f"anker_{k}": v for k, v in A.items()})
    data.update({f"cut_{k}": v for k, v in C.items()})
    data.update({f"pkt_{k}": v for k, v in P.items()})
    bwp = np.zeros(len(bw["ord"]) + 1, np.int64)
    bwp[1:] = np.cumsum(bw["n_sz"])
    data.update(bw_ord=np.array(bw["ord"], np.int32), bw_quelle=np.array(bw["quelle"], dtype=str),
                bw_z=np.array(bw["z"], np.int8).reshape(len(bw["ord"]), n), bw_ub=np.array(bw["ub"], float),
                bw_complete=np.array(bw["complete"], bool), bw_ptr=bwp, bw_sz=cat(bw["sz"], np.int32),
                bw_q=cat(bw["q"]), bw_status=cat(bw["status"], str))
    for k, v in out.items():
        if k in ("roh_x_idx", "roh_x_val", "E18_val"):
            continue
        data[k] = np.array(v) if N else np.zeros(0)
    if nachlauf_dir is not None:
        sptr50 = np.zeros(N + 1, np.int64)
        sptr50[1:] = np.cumsum([len(x) for x in steps50["schritt50_t"]])
        data["schritt50_ptr"] = sptr50
        for k, v in steps50.items():
            data[k] = cat(v, np.int8 if k == "schritt50_z" else None, w=n if k in ("schritt50_lam", "schritt50_z") else None)
        kf = nachlauf_dir / "n5_kandidaten.npz"
        if kf.exists():
            with np.load(kf, allow_pickle=False) as z:
                for k in ("z", "ord", "quelle", "q", "status", "ub"):
                    data[f"kand_{k}"] = z[k]
                k5 = json.loads(str(z["meta"]))
            nl_checks.update(n5_kandidaten=k5["kandidaten"], n5_hauptlauf_verglichen=k5["hauptlauf_verglichen"],
                             n5_hauptlauf_max_rel_abw=k5["hauptlauf_max_rel_abw"])
            data["E24_anzahl"] = np.array([int(np.sum(data["kand_ord"] < o)) for o in data["bsp_ord"]], np.int32) \
                if N else np.zeros(0, np.int32)
    else:
        for k in (*NL_KEYS, *sparse):
            data.pop(k, None)
    xptr = np.zeros(N + 1, np.int64)
    xptr[1:] = np.cumsum([len(x) for x in out["roh_x_idx"]])
    data.update(roh_x_ptr=xptr, roh_x_idx=cat(out["roh_x_idx"], np.int32), roh_x_val=cat(out["roh_x_val"]),
                E18_val=cat(out["E18_val"]))
    sptr = np.zeros(N + 1, np.int64)
    sptr[1:] = np.cumsum([len(x) for x in steps["schritt_t"]])
    data["schritt_ptr"] = sptr
    for k, v in steps.items():
        data[k] = cat(v, w=n if k in ("schritt_lam", "schritt_z") else None)

    lag = A["phase"] == "LAGRANGE"
    info = {"instanz": name, "n": n, "m": m, "S": S, "beispiele": N,
            "lagrange_anker": int(lag.sum()), "beispiele_k1": int(np.sum(data["bsp_k"] == 1)) if N else 0,
            "laeufe": [str(p) for p in chain], "status": summary["status"],
            "phasen": {ph: {**stats.get(ph, {}), "ende": summary["phases"].get(ph, {}).get("end_reason"),
                            "iterationen": summary["phases"].get(ph, {}).get("iterations")}
                       for ph in ("LP", "SB", "LAGRANGE")},
            "pruefung": checks, "model_sha256": summary.get("model_sha256"),
            "nachlauf": None if nachlauf_dir is None else {"ordner": str(nachlauf_dir), "pruefung": nl_checks},
            "daten": None if manifest is None else {k: manifest.get(k) for k in
                                                     ("model_sha256", "raw_sha256", "source_file")}}
    data["meta"] = np.array(json.dumps(info, default=str))
    return data, info


SAMPLE_KEYS = (
    "bsp_anker", "bsp_ord", "bsp_k", "bsp_szenario", "bsp_id", "bsp_t_vorhersage",
    "roh_q_lp", "roh_lp_ok", "roh_lam_hat", "roh_lp_achsenabschnitt", "roh_alpha", "roh_mu", "roh_rho",
    "roh_theta", "roh_y", "roh_x_idx", "roh_x_val",
    "E01", "E02", "E03", "E04", "E05", "E06", "E06_maske", "E07", "E08", "E11", "E12_auslastung",
    "E12_maske", "E12_mu", "E13", "E13_maske", "E15", "E16", "E18_val", "E19_anzahl", "E20_anzahl",
    "E21_cut_id", "E21_luecke", "E21_anzahl", "E25", "E25_maske", "E25_gleichstand", "E26", "E27",
    "E27_maske", "E28_anzahl", "E29", "E29_maske", "E30_sa_low", "E30_sa_up", "E30_basis", "E30_maske",
    "ziel_lam", "ziel_hoehe", "ziel_t", "ziel_hoehe_sb", "ziel_hoehe_lp", "ziel_cut_kind", "ziel_cut_wert",
    "ziel_eingefuegt", "ziel_cut_id", "ziel_stop", "ziel_updates", "ziel_milp")
STEP_SOURCES = {
    "schritt_t": "or_t", "schritt_lam": "or_lam", "schritt_L": "or_L", "schritt_U": "or_U", "schritt_z": "or_z",
    "schritt_cx": "or_cx", "schritt_hoehe": "or_hoehe", "schritt_delta": "or_delta", "schritt_eta": "prox_eta",
    "schritt_flaechen": "prox_surfaces", "schritt_status": "or_status", "schritt_q_belegt": "or_q_belegt",
    "schritt_runtime": "or_runtime", "schritt_work": "or_work", "schritt_nodes": "or_nodes",
    "schritt_qp_runtime": "prox_runtime", "schritt_qp_work": "prox_work", "schritt_t_ende": "or_elapsed"}
STEP_KEYS = tuple(STEP_SOURCES)

# [K19] Felder aus dem Nachlauf N1–N6 (nur mit --nachlauf)
SPARSE_SETS = {"E22": ("E22_z", "E22_q"), "E23": ("E23_z", "E23_q", "E23_quelle_sz", "E23_quelle_t")}
NL_KEYS = ("roh_lam_barrier", "E09", "E09_maske", "roh_n3_basis", "roh_n3_q_basis", "roh_n3_q_auf", "roh_n3_q_zu",
           "E14", "E14_maske", "E22_z", "E22_q", "E23_z", "E23_q", "E23_quelle_sz", "E23_quelle_t",
           "ziel30_lam", "ziel30_hoehe", "ziel30_t", "ziel50_lam", "ziel50_hoehe", "ziel50_t", "ziel50_stop",
           "ziel50_updates", "ziel50_milp", "ziel50_maske",
           "kosten_n1_runtime", "kosten_n1_work", "kosten_n2_lps", "kosten_n2_runtime", "kosten_n2_work",
           "kosten_n3_lps", "kosten_n3_runtime", "kosten_n3_work", "kosten_n4_lps", "kosten_n4_runtime",
           "kosten_n4_work")
STEP50_KEYS = ("schritt50_t", "schritt50_lam", "schritt50_L", "schritt50_U", "schritt50_z", "schritt50_cx",
               "schritt50_hoehe", "schritt50_status", "schritt50_q_belegt", "schritt50_runtime", "schritt50_work")


def _nachlauf_werte(nl, s: int, n: int, q: float, lp_ok: bool, arr: dict, rows, hb, b: int, steps50: dict) -> dict:
    """[K19] Merkmale E9, E14, E22, E23, Labels kappa 30/50 und Kosten eines Beispiels aus dem Nachlauf."""
    nan_n = np.full(n, np.nan)
    v = {"roh_lam_barrier": nan_n, "E09": nan_n, "E09_maske": False, "roh_n3_basis": np.full(n, -1, np.int8),
         "roh_n3_q_basis": np.nan, "roh_n3_q_auf": nan_n, "roh_n3_q_zu": nan_n, "E14": nan_n,
         "E14_maske": np.zeros(n, bool), "E22_z": np.zeros((0, n), np.int8), "E22_q": np.zeros(0),
         "E23_z": np.zeros((0, n), np.int8), "E23_q": np.zeros(0), "E23_quelle_sz": np.zeros(0, np.int32),
         "E23_quelle_t": np.zeros(0, np.int32), "ziel30_lam": nan_n, "ziel30_hoehe": np.nan, "ziel30_t": -1,
         "ziel50_lam": nan_n, "ziel50_hoehe": np.nan, "ziel50_t": -1, "ziel50_stop": "", "ziel50_updates": -1,
         "ziel50_milp": -1, "ziel50_maske": False}
    v.update({f"kosten_{p}_{k}": (-1 if k == "lps" else np.nan) for p in ("n2", "n3", "n4")
              for k in ("lps", "runtime", "work")})
    v.update(kosten_n1_runtime=np.nan, kosten_n1_work=np.nan)
    if nl is None or s not in nl[0]:
        for k in STEP50_KEYS:
            steps50[k].append(np.zeros((0, n) if k in ("schritt50_lam", "schritt50_z") else 0))
        return v
    r, a = nl[0][s], nl[1]
    if "n1_lam" in a:
        v.update(roh_lam_barrier=a["n1_lam"][r], E09_maske=bool(a["n1_ok"][r]) and lp_ok,
                 E09=n * a["n1_lam"][r] / q if lp_ok else nan_n,
                 kosten_n1_runtime=a["n1_runtime"][r], kosten_n1_work=a["n1_work"][r])
    if "n3_basis" in a:
        ok = a["n3_ok_auf"][r] & a["n3_ok_zu"][r]
        d = a["n3_q_auf"][r] - a["n3_q_zu"][r]
        v.update(roh_n3_basis=a["n3_basis"], roh_n3_q_basis=a["n3_q_basis"][r], roh_n3_q_auf=a["n3_q_auf"][r],
                 roh_n3_q_zu=a["n3_q_zu"][r], E14_maske=ok & lp_ok,
                 E14=np.where(ok, n * d / q, np.nan) if lp_ok else nan_n)
    if "n2_z" in a:
        ok = a["n2_ok"][r]
        v.update(E22_z=a["n2_z"][ok], E22_q=a["n2_q"][r][ok])
    if "n4_ptr" in a:
        lo, hi = a["n4_ptr"][r], a["n4_ptr"][r + 1]
        ok = a["n4_ok"][lo:hi]
        v.update(E23_z=a["n4_z"][lo:hi][ok], E23_q=a["n4_q"][lo:hi][ok], E23_quelle_sz=a["n4_quelle_sz"][lo:hi][ok],
                 E23_quelle_t=a["n4_quelle_t"][lo:hi][ok])
    for p in ("n2", "n3", "n4"):
        if f"{p}_lps" in a:
            v.update({f"kosten_{p}_{k}": a[f"{p}_{k}"][r] for k in ("lps", "runtime", "work")})
    lo = hi = 0
    if "n6_status" in a:
        lo, hi = a["n6_schritt_ptr"][r], a["n6_schritt_ptr"][r + 1]
        # beste Höhe über Hauptlauf-Schritte und Fortsetzung, erster Schritt bei Gleichstand
        h_new = a["n6_schritt_hoehe"][lo:hi]
        heights = np.concatenate([hb, np.where(np.isfinite(h_new), h_new, -np.inf)])
        lams = np.vstack([arr["or_lam"][rows], a["n6_schritt_lam"][lo:hi]])
        ts = np.concatenate([arr["or_t"][rows], a["n6_schritt_t"][lo:hi].astype(int)])
        for kap in (30, 50):
            sel = np.flatnonzero(ts <= kap)
            j = sel[int(np.argmax(heights[sel]))]
            v.update({f"ziel{kap}_lam": lams[j], f"ziel{kap}_hoehe": heights[j], f"ziel{kap}_t": int(ts[j])})
        st = str(a["n6_status"][r])
        v.update(ziel50_stop=str(a["n6_stop"][r]), ziel50_updates=int(a["n6_updates"][r]),
                 ziel50_milp=len(rows) + hi - lo, ziel50_maske=st in ("fortgesetzt", "unveraendert"))
    for k in STEP50_KEYS:
        src = "n6_schritt_" + k.split("_", 1)[1]
        steps50[k].append(a[src][lo:hi] if src in a else
                          np.zeros((0, n) if k in ("schritt50_lam", "schritt50_z") else 0))
    return v

# Schema: Feld -> (Ebene, Bedeutung). Ebenen: Instanz, Anker, Beispiel (N), Beispiel x Standort
# (N, n), Beispiel x Kunde (N, m), dünn (CSR über *_ptr), Ziel (nur Label/Vergleich, B3.1).
SCHEMA = {
    "inst_*": ("Instanz", "f, u, c, d, p, D_max (unveränderte Instanzdaten, Reihenfolge wie Rohdatei)"),
    "anker_*": ("Anker", "alle besuchten Anker aller Phasen: ord, phase, id, k, y, y_master, theta, binaer, "
                         "vollstaendig, Zeiten, n_cuts/LB/Ziel/Kapazitätsdual/rc des erzeugenden Masters, "
                         "Duale der Cut-Zeilen dünn (pi_ptr, pi_cut_id, pi_wert)"),
    "cut_*": ("Cut", "alle Master-Cuts in Einfügereihenfolge (id = Zeile im Master), Szenario, Art, a, lambda, "
                     "ord des einfügenden Ankers, Quelle (durchlauf/e2)"),
    "pkt_*": ("Punkt", "Oracle- und Pool-Lösungen (z, c^T x) aller SB-/Lagrange-Anker; Gedächtnisregeln im Modulkopf"),
    "bw_*": ("Bewertung", "vollständige Bewertungen binärer Vektoren (all-open, E2) mit Q_s(z) je gelöstem Szenario"),
    "bsp_*": ("Beispiel", "Kennung: Anker-Index, ord, k, Szenario, Text-ID, Vorhersagezeitpunkt (s seit Laufbeginn)"),
    "roh_*": ("Beispiel", "Rohwerte des Kopie-LPs am Vorhersagezeitpunkt: Q^LP, lambda-Dach, alpha, mu, rho, "
                          "x^LP dünn (roh_x_ptr/idx/val, idx = i*m + j), theta_s, y^k"),
    "E01": ("Beispiel", "Q_s^LP"),
    "E02": ("Beispiel", "D_max / sum_i u_i"),
    "E03": ("Beispiel x 2", "sum_i y_i^k, kleinste Zahl offener Standorte mit Kapazität >= D_max"),
    "E04": ("Beispiel", "n f / Q_s^LP, f = Median der von null verschiedenen f_i"),
    "E05": ("Beispiel", "theta_s / Q_s^LP"),
    "E06": ("Beispiel", "min_v {Q_s(z^v) - lambda-Dach^T z^v} + lambda-Dach^T y^k über das Gedächtnis "
                        "(belegte Oracle-Punkte von s aus früheren Ankern; k = 1: M1); Maske E06_maske"),
    "E07": ("Beispiel x Standort", "y_i^k"),
    "E08": ("Beispiel x Standort", "n lambda-Dach_i / Q_s^LP"),
    "E10": ("Instanz x Standort", "f_i == 0"),
    "E11": ("Beispiel x Standort", "sum_j c_ij d_j / sum_j d_j; E11_naechste (Instanz): Mittel der 5 kleinsten c_ij"),
    "E12_*": ("Beispiel x Standort", "Auslastung sum_j x_ij / (u_i y_i) (Maske y_i > 0), Kapazitätsdual mu_i"),
    "E13": ("Beispiel x Standort", "Anteil verschiedener Gedächtnismuster mit z_i = 1"),
    "E15": ("Beispiel x Kunde", "d_j / mittleres d"),
    "E16": ("Beispiel x Kunde", "Nachfragedual alpha_j"),
    "E17": ("Instanz x Standort x Kunde", "c_ij / mittleres c"),
    "E18_val": ("dünn wie roh_x", "x_ij / d_j"),
    "E19_anzahl, E20_anzahl, E28_anzahl": ("Beispiel", "Größe der Mengen M1, Pool, M4 (Punkte in pkt_*)"),
    "E21_*": ("Beispiel", "Cut des erzeugenden Masters mit größtem Wert am Masterpunkt (ID), theta_s minus dieser "
                          "Wert, Zahl der Optimalitätscuts von s"),
    "E25": ("Beispiel x Standort", "y^k - z^v* des E6 bestimmenden Musters, bei Gleichstand gemittelt über "
                                   "verschiedene Muster (E25_gleichstand)"),
    "E26": ("Beispiel", "sum_j d_j / sum_i u_i y_i^k"),
    "E27": ("Beispiel x Standort", "sum_v pi_sv lambda_sv / sum_v pi_sv über Optimalitätscuts von s; Maske Summe > 0"),
    "E29": ("Beispiel x Standort", "ziel_lam desselben Szenarios am vorigen Lagrange-Anker; Maske ab k = 2"),
    "E30_*": ("Beispiel x Standort", "SARHSLow, SARHSUp, Basisstatus der Kopiegleichungen; Maske E30_maske"),
    "ziel_*": ("Ziel", "Label lambda^P (beste protokollierte Steigung, B2.3), Höhe l^P, Schritt, SB-Höhe (t=0), "
                       "LP-Höhe, gewählter Cut, Einfügung, Suchende, Zahl der MILPs"),
    "schritt_*": ("Ziel, dünn über schritt_ptr", "alle Schritte der eigenen PROX-Suche einschließlich t = 0"),
}

SCHEMA_NL = {
    "E09": ("Beispiel x Standort", "n lambda^Barrier / Q_s^LP (N1, Barrier ohne Crossover); roh_lam_barrier roh, "
                                   "Maske E09_maske"),
    "E14": ("Beispiel x Standort", "n (Q_s(z0 mit z_i=1) - Q_s(z0 mit z_i=0)) / Q_s^LP an der Basisrundung z0 (N3); "
                                   "roh_n3_basis/q_basis/q_auf/q_zu roh, Maske E14_maske (unzulässig bei Kapazität)"),
    "E22": ("dünn über E22_ptr", "Rundungen von y^k mit Q_s(z) (N2): E22_z, E22_q"),
    "E23": ("dünn über E23_ptr", "Oracle-Punkte der fünf zuvor bearbeiteten Szenarien am selben Anker mit Q_s(z) "
                                 "(N4): E23_z, E23_q, Quelle E23_quelle_sz/_t"),
    "E24": ("Instanz kand_*", "alle E2-Kandidaten und All-open mit Q_s(z) für alle s (N5): kand_z, kand_q (C x S), "
                              "kand_ord, kand_ub; Regel: für ein Beispiel gelten kand_ord < bsp_ord; E24_anzahl"),
    "ziel30_*, ziel50_*": ("Ziel", "Label mit kappa = 30 bzw. 50 (N6): beste Höhe über die Hauptlauf-Schritte und die "
                                   "Fortsetzung; Maske ziel50_maske (nicht bei Zeitende im Hauptlauf)"),
    "schritt50_*": ("Ziel, dünn über schritt50_ptr", "Schritte t > 10 der fortgesetzten PROX-Suche (N6)"),
    "kosten_n1..n4_*": ("Beispiel", "Kosten des Merkmals beim Einsatz: LPs, Laufzeit, Work je Beispiel (Kennzahl 3)"),
}

PENDING = {
    "E09": "N1 Barrier ohne Crossover", "E14": "N3 Grenzkosten an Rundungen", "E22": "N2 Rundungen von y^k",
    "E23": "N4 Q_s(z) für Punkte anderer Szenarien (Punkte in pkt_* vorhanden)",
    "E24": "N5 vollständige Bewertung der E2-Kandidaten (Teilbewertungen in bw_*)",
}


# ---------------------------------------------------------------------------
# Ganze Suite
# ---------------------------------------------------------------------------
def build_dataset(suite_dir: Path, out_base: Path = DATASET_DIR, test: tuple = TEST_INSTANCES,
                  loader=None, nachlauf: Path | None = None) -> Path:
    from .cli import load_any

    loader = loader or load_any
    runs = suite_runs(suite_dir)
    if not runs:
        raise ValueError(f"keine Läufe in {suite_dir}")
    out_dir = out_base / f"{time.strftime('%Y%m%d-%H%M%S')}_{suite_dir.name}{'_nachlauf' if nachlauf else ''}"
    (out_dir / "train").mkdir(parents=True)
    (out_dir / "test").mkdir()
    infos = {}
    for name in sorted(runs):
        inst, manifest, _ = loader(name)
        nl = None if nachlauf is None else Path(nachlauf) / name
        data, info = build_instance(name, runs[name], inst, manifest, nl if nl is not None and nl.exists() else None)
        split = "test" if name in test else "train"
        info["split"] = split
        data["meta"] = np.array(json.dumps(info, default=str))
        with open(out_dir / split / f"{name}.npz", "wb") as fh:
            np.savez_compressed(fh, **data)
        infos[name] = info
        print(f"{name} ({split}): {info['beispiele']} Beispiele, {info['lagrange_anker']} Lagrange-Anker", flush=True)
    manifest = {"version": VERSION, "erstellt": time.strftime("%Y-%m-%dT%H:%M:%S"), "suite": str(suite_dir),
                "split": {"test": [n for n in sorted(infos) if infos[n]["split"] == "test"],
                          "train": [n for n in sorted(infos) if infos[n]["split"] == "train"]},
                "nachlauf": None if nachlauf is None else str(nachlauf),
                "instanzen": infos, "schema": {**SCHEMA, **(SCHEMA_NL if nachlauf else {})},
                "ausstehend_nachlauf": {} if nachlauf else PENDING,
                "regeln": __doc__}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False, default=str) + "\n",
                                           encoding="utf-8")
    (out_dir / "uebersicht.md").write_text(overview(infos, nachlauf is not None), encoding="utf-8")
    return out_dir


def overview(infos: dict, mit_nachlauf: bool = False) -> str:
    L = ["# Datensatz: Übersicht, Prüfungen, Deckung", "",
         "## Anker, Solves und Abbruchgründe je Phase", "",
         "| Instanz | Split | Phase | Anker (vollst.) | Szenarien | LP | FEAS | MILP | Pool-Lsg. | E2-Bew. | Ende |",
         "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for name, info in infos.items():
        for ph, st in info["phasen"].items():
            if not st.get("anker"):
                continue
            L.append(f"| {name} | {info['split']} | {ph} | {st['anker']} ({st['vollstaendig']}) | {st['szenarien']} | "
                     f"{st['lp']} | {st['feas']} | {st['milp']} | {st['pool_loesungen']} | {st['e2_bewertungen']} | "
                     f"{st['ende']} |")
    L += ["", "## Beispiele und Stichprobenprüfungen", "",
          "| Instanz | Split | Status | Lagrange-Anker | Beispiele | davon k=1 | max. rel. Abw. Cuthöhe | "
          "Master-LB aus Dualen (geprüft, max. rel. Abw.) | Pool = Incumbent (geprüft, Abw.) |",
          "|---|---|---|---:|---:|---:|---:|---|---|"]
    for name, info in infos.items():
        c = info["pruefung"]
        L.append(f"| {name} | {info['split']} | {info['status']} | {info['lagrange_anker']} | {info['beispiele']} | "
                 f"{info['beispiele_k1']} | {c['hoehe_max_abw']:.1e} | {c['lb_geprueft']}, {c['lb_max_rel_abw']:.1e} | "
                 f"{c['pool_geprueft']}, {c['pool_inkonsistent']} |")
    if mit_nachlauf:
        L += ["", "## Nachlauf N1–N6: Prüfungen", "",
              "| Instanz | N1 Wert vs. Simplex (max. rel.) | Bound-Verletzung N2/N4 (max. rel.) | "
              "Q_s(z) = c^T x belegt (geprüft, max. rel.) | N6 fortgesetzt | N6 MILPs | N6 lambda^10 nachgerechnet "
              "(max. Abw.) | N5 Kandidaten | N5 vs. Hauptlauf (verglichen, max. rel.) |",
              "|---|---:|---:|---|---:|---:|---:|---:|---|"]
        for name, info in infos.items():
            c = (info.get("nachlauf") or {}).get("pruefung") or {}
            g = lambda k, f=".1e": format(c[k], f) if k in c else "–"   # noqa: E731
            L.append(f"| {name} | {g('n1_wert_max_rel_abw')} | {g('bound_verletzung_max_rel')} | "
                     f"{g('belegt_geprueft', 'd')}, {g('belegt_max_rel_abw')} | {g('n6_fortgesetzt', 'd')} | "
                     f"{g('n6_milp', 'd')} | {g('n6_pruef_max_abw')} | {g('n5_kandidaten', 'd')} | "
                     f"{g('n5_hauptlauf_verglichen', 'd')}, {g('n5_hauptlauf_max_rel_abw')} |")
    L += ["", "## Deckungsmatrix", "", "| Kennung | Datenpfad | Status |", "|---|---|---|"]
    for k, (lvl, txt) in {**SCHEMA, **(SCHEMA_NL if mit_nachlauf else {})}.items():
        if k.startswith("E"):
            L.append(f"| {k} | Datensatz `{k}` ({lvl}) | vorhanden: {txt} |")
    if not mit_nachlauf:
        for k, why in PENDING.items():
            L.append(f"| {k} | – | ausstehend, Nachlauf {why} |")
    for k, txt in (("P1", "anker/*.npz pool_*; Datensatz pkt_* (quelle pool)"),
                   ("P2", "lp_alpha, lp_mu, lp_rho; Datensatz roh_alpha/mu/rho"),
                   ("P3", "lp_x_ptr/idx/val; Datensatz roh_x_*"),
                   ("P4", "bw_* (0000_INIT all-open, E2 je Anker); Datensatz bw_*"),
                   ("P5", "prox_eta, prox_surfaces, prox_status, prox_runtime, prox_work; Datensatz schritt_eta/…"),
                   ("P6", "lp_/feas_runtime, _work, _iterations; or_runtime/work/nodes/mip_gap; master_scalars"),
                   ("P7", "master_pi_cut_id, master_pi, master_scalars[0]; Datensatz anker_pi_*"),
                   ("P8", "master_rc_y, master_scalars; Datensatz anker_master_*"),
                   ("P9", "lp_copy_basis, lp_sa_low, lp_sa_up; Datensatz E30_*"),
                   ("P10", "lp_cert, lp_repair, lp_residual"),
                   ("P11", "elapsed an jedem Ereignis in iterations.jsonl; sz_t_start/end, or_elapsed"),
                   ("P12", "iterations.jsonl Ereignis candidate, Feld q (nur bei Baumphase)")):
        L.append(f"| {k} | {txt} | erfasst |")
    if mit_nachlauf:
        for k, txt in (("N1", "E09, roh_lam_barrier"), ("N2", "E22_*"), ("N3", "E14, roh_n3_*"), ("N4", "E23_*"),
                       ("N5", "kand_*, E24_anzahl"), ("N6", "ziel30_*, ziel50_*, schritt50_*")):
            L.append(f"| {k} | {txt}; Kosten kosten_* | erfasst (Nachlauf) |")
    else:
        for k, txt in (("N1–N5", "eigene Nachlaufrechnung auf gespeicherten y^k (LPs)"),
                       ("N6", "PROX-Labels mit kappa 30–50 (MILPs)")):
            L.append(f"| {k} | – | ausstehend: {txt} |")
    L.append("| N7 | – | ausstehend: eigener Lauf mit --parallel 1, mindestens die vier Testinstanzen |")
    return "\n".join(L) + "\n"


def load_split(dataset_dir: Path | str, split: str = "train") -> dict[str, dict]:
    """Bequemer Lader: {Instanz: {Feld: Array}} für 'train' oder 'test'."""
    out = {}
    for f in sorted((Path(dataset_dir) / split).glob("*.npz")):
        with np.load(f, allow_pickle=False) as z:
            out[f.stem] = {k: z[k] for k in z.files}
    return out

