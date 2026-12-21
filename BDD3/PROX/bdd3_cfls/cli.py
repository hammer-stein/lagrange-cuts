"""Kommandozeile (S1, S4; B6.7, B7.6).

    python -m bdd3_cfls.cli env-check                 Abnahmetor Umgebung/Lizenz (B2.4)
    python -m bdd3_cfls.cli data-check                alle 16 Importe + Manifeste (B1.3/B1.4)
    python -m bdd3_cfls.cli reference [cap101 ...]    Referenzzertifikate prüfen (B6.8)
    python -m bdd3_cfls.cli run cap101 --method core --resources smoke_original
    python -m bdd3_cfls.cli run synthetic:6,8,4,0 --resources correctness
    python -m bdd3_cfls.cli suite --method core --resources smoke_original
                                                      geordnete Messfolge, je Instanz ein Prozess
    python -m bdd3_cfls.cli orakel cap111 --time-limit 3600
                                                      wahres Optimum per Gesamtmodell ([K13])
    python -m bdd3_cfls.cli vergleich [ordner ...]    Läufe gegen das Orakel (Gap LB/UB in %)
    python -m bdd3_cfls.cli tabellen [ordner ...]     Paper-Tabellen 5–7 für BD, BDD1, BDD3 ([K15])
    python -m bdd3_cfls.cli suite --instances alle --resources paper_root --parallel 4
    python -m bdd3_cfls.cli status --folgen           Live-Tabelle der neuesten Suite ([K16])
    python -m bdd3_cfls.cli run cap101 --variante BD --resources paper_root
                                                      eigenständige Variante (BD | BDD1 | BDD3)
    python -m bdd3_cfls.cli suite --instances alle --resources paper_root --variante BDD1 --parallel 4
                                                      bis Ende Phase 2, Checkpoint je Lauf ([K17])
    python -m bdd3_cfls.cli fortsetzen <checkpoint.npz | laufordner> [--max-iterationen 1]
    python -m bdd3_cfls.cli suite --fortsetzen <suite-ordner> --parallel 4
                                                      Phase 3 ab den Checkpoints einer Suite
    python -m bdd3_cfls.cli datensatz <suite-ordner>  Trainings-/Testdatensatz aus den Ankerdateien ([K18])
    python -m bdd3_cfls.cli nachlauf <suite-ordner> --parallel 4   Nachlauf N1–N6 ([K19])
    python -m bdd3_cfls.cli datensatz <suite-ordner> --nachlauf <nachlauf-ordner>

Ergebnisse landen unter BDD3/PROX/ergebnisse/<zeitstempel>_<name>/ (nie überschrieben).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

from .data import ALL_INSTANCES, BDD3_DIR, DATA_DIR, is_bodur, load_bodur, load_reference, make_synthetic
from .results import RESOURCE_PROFILES, METHOD_PROFILES, VARIANTS, WIRTE, Config, Status

RESULTS_DIR = BDD3_DIR / "ergebnisse"
SMOKE_SEQUENCE = ("cap101", "cap111", "cap121", "cap131")      # B6.7 Messfolge
STOPPING_STATUSES = {Status.LICENSE_ERROR, Status.MEMORY_LIMIT, Status.NUMERICAL_FAILURE}
# [K14] Auf der Kommandozeile ist E2 (Kandidatenpool) standardmäßig an, auch mit --method core;
# abschalten mit --no-e2. Nicht genannte Schalter folgen dem Methodenprofil.
CLI_SWITCH_DEFAULTS = {"e2": True}


def _quiet_gurobi():
    """Gurobis Lizenzbanner nicht auf die Konsole schreiben."""
    import gurobipy as gp
    gp.setParam("OutputFlag", 0)


def _write(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    return path


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


# ---------------------------------------------------------------------------
# Instanz laden: Originalname oder synthetic:n,m,S,seed
# ---------------------------------------------------------------------------
def load_any(name: str):
    if name.startswith("synthetic"):           # synthetic:n,m,S,seed oder Instanz-ID synthetic_n6_m8_S4_seed0
        n, m, S, seed = (int(v) for v in re.findall(r"\d+", name.split(":", 1)[-1]))
        return make_synthetic(n=n, m=m, S=S, seed=seed), None, None
    inst, manifest = load_bodur(name)
    return inst, manifest, load_reference(name)


# ---------------------------------------------------------------------------
# run: ein Instanzlauf mit explizitem Profil
# ---------------------------------------------------------------------------
def cmd_run(args) -> int:
    from .algorithm import BDD3Solver

    _quiet_gurobi()
    inst, manifest, ref = load_any(args.instance)
    cfg = Config.build(args.method, args.resources, root_only=args.root_only, e1=args.e1, e2=args.e2,
                       e3=args.e3, variante=args.variante, max_iterationen=args.max_iterationen,
                       komitee=tuple(str(Path(k).resolve()) for k in args.komitee) if args.komitee else None,
                       seed=args.gurobi_seed,
                       **({} if args.delta0 is None else {"delta0": args.delta0}),
                       **WIRTE[args.wirt])
    solver = BDD3Solver(inst, cfg, out_dir=args.out, data_manifest=manifest, reference=ref)
    return _report(solver, solver.run())


# ---------------------------------------------------------------------------
# fortsetzen: neuer Lauf ab einem Checkpoint [K17]; Konfiguration aus dem Checkpoint,
# wählbar sind Variante, Iterationsgrenze und für das Netz-Experiment Netz und kappa.
# ---------------------------------------------------------------------------
def cmd_fortsetzen(args) -> int:
    from .algorithm import BDD3Solver
    from .checkpoint import find_checkpoint, load_checkpoint

    _quiet_gurobi()
    if args.ab_anker:                                    # Nachlauf ab dem letzten vollständigen Lagrange-Anker
        from .checkpoint import checkpoint_aus_ankern
        path = checkpoint_aus_ankern(args.pfad)
        print(f"Checkpoint aus Ankerdateien: {path}", flush=True)
    else:
        path = find_checkpoint(args.pfad)
    if path is None:
        print(f"Kein Checkpoint in {args.pfad}")
        return 1
    ck = load_checkpoint(path)
    if ck.state["config"].get("komitee"):
        print("Komitee nur in vollen Läufen: fortgesetzten Läufen fehlt die Merkmalshistorie (merkmale.py)")
        return 1
    inst, manifest, ref = load_any(ck.state["instance"])
    extra = {k: v for k, v in (("netz", args.netz), ("kappa", args.kappa), ("start", args.start),
                               ("start_c", args.start_c), ("spann", args.spann)) if v is not None}
    if args.alle_cuts:
        extra["alle_cuts"] = True
    if args.wirt:
        extra.update(WIRTE[args.wirt])
    if args.netz_pur:
        extra["netz_pur"] = True
    if extra.get("netz"):
        extra["netz"] = str(Path(extra["netz"]).resolve())
    cfg = Config.from_dict(ck.state["config"], variante=args.variante, max_iterationen=args.max_iterationen, **extra)
    if args.sekunden is not None or args.gap is not None:      # Datenerzeugung: Budget und Ziel-Gap ändern
        rp = cfg.resources
        sek = rp.root_seconds if args.sekunden is None else args.sekunden
        cfg = dataclasses.replace(cfg, resources=dataclasses.replace(
            rp, total_seconds=max(rp.total_seconds, sek), root_seconds=sek,
            global_gap=rp.global_gap if args.gap is None else args.gap))
    solver = BDD3Solver(inst, cfg, out_dir=args.out, data_manifest=manifest, reference=ref, checkpoint=ck)
    return _report(solver, solver.run())


def _report(solver, summary) -> int:
    keys = ("instance", "status", "lb_root", "lb_global", "ub", "gap", "elapsed_seconds", "message")
    out = {k: summary.get(k) for k in keys}
    orakel = summary["orakel"]
    out["orakel"] = orakel["optimum"] if orakel["optimum"] is not None else orakel["intervall"]
    out["gap_lb_orakel_prozent"] = orakel["gap_lb_prozent"]
    out["gap_ub_orakel_prozent"] = orakel["gap_ub_prozent"]
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if solver.log.dir is not None:
        print(f"Ergebnisse: {solver.log.dir}")
    return 0 if summary["status"] not in STOPPING_STATUSES else 2


# ---------------------------------------------------------------------------
# suite: geordnete Folge, jeder Lauf als eigener Prozess (B6.7)
# ---------------------------------------------------------------------------
def _swap_usage() -> str | None:
    try:
        return subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _run_cmd(args, name: str, suite_dir: Path, checkpoint: Path | None = None) -> list[str]:
    limit = [] if args.max_iterationen is None else ["--max-iterationen", str(args.max_iterationen)]
    if checkpoint is not None:                           # [K17] Konfiguration steckt im Checkpoint
        return [sys.executable, "-m", "bdd3_cfls.cli", "fortsetzen", str(checkpoint), "--out", str(suite_dir),
                "--variante", args.variante, *limit]
    cmd = [sys.executable, "-m", "bdd3_cfls.cli", "run", name, "--method", args.method,
           "--resources", args.resources, "--out", str(suite_dir), "--variante", args.variante, *limit,
           "--wirt", args.wirt, *(["--komitee", *args.komitee] if getattr(args, "komitee", None) else []),
           "--gurobi-seed", str(getattr(args, "gurobi_seed", 0))]
    if args.root_only:
        cmd.append("--root-only")
    for flag in ("e1", "e2", "e3"):                      # Schalter unverändert an run weitergeben
        value = getattr(args, flag)
        if value is not None:
            cmd.append(f"--{flag}" if value else f"--no-{flag}")
    return cmd


def _suite_checkpoints(old_dir: Path, instances: list[str]) -> dict[str, Path | None]:
    """[K17] Je Instanz der Checkpoint der spätesten Phase im neuesten Laufordner der alten Suite."""
    from .checkpoint import find_checkpoint

    out = {}
    for name in instances:
        found = [c for d in sorted(old_dir.glob(f"*_{name}_*/")) if (c := find_checkpoint(d)) is not None]
        out[name] = found[-1] if found else None
    return out


def _finish_entry(name: str, proc, t0: float, swap_before, suite_dir: Path) -> tuple[dict, str | None]:
    log = suite_dir / f"log_{name}.txt"
    entry = {"instance": name, "returncode": proc.returncode, "wall_seconds": time.monotonic() - t0,
             "swap_before": swap_before, "swap_after": _swap_usage(),
             "log_tail": log.read_text(encoding="utf-8", errors="replace")[-2000:] if log.exists() else ""}
    runs = sorted(suite_dir.glob(f"*_{name}_*/summary.json"))
    if not runs:
        entry["status"] = "no_summary"
        return entry, f"{name}: kein Ergebnis"
    summary = json.loads(runs[-1].read_text())
    entry.update(status=summary["status"], summary=str(runs[-1]), peak_rss_mib=summary["peak_rss_mib"])
    if summary["status"] in STOPPING_STATUSES:
        return entry, f"{name}: {summary['status']} – automatische Folge zur Diagnose angehalten"
    return entry, None


def cmd_suite(args) -> int:
    """Instanzen in fester Reihenfolge, je Instanz ein Prozess; höchstens --parallel
    gleichzeitig (Standard 1 = B6.7). suite.json enthält von Beginn an den Plan und
    wird nach jedem Start/Ende aktualisiert, damit `cli status` mitlesen kann."""
    checkpoints, suffix = {}, ""
    if args.fortsetzen:                                  # [K17] Phase 3 ab den Checkpoints einer Suite
        old = json.loads((Path(args.fortsetzen) / "suite.json").read_text(encoding="utf-8"))
        instances = old["instances"] if args.instances in (None, [], ["alle"]) else args.instances
        checkpoints = _suite_checkpoints(Path(args.fortsetzen), instances)
        missing = [n for n, c in checkpoints.items() if c is None]
        if missing:
            print(f"Kein Checkpoint für {missing} in {args.fortsetzen}")
            return 1
        profile, resources = old["profile"], old["resources"]
        suffix = "_ab_" + next(iter(checkpoints.values())).stem.split("_", 1)[1]
    else:
        instances = list(ALL_INSTANCES) if args.instances == ["alle"] else (args.instances or list(SMOKE_SEQUENCE))
        profile = Config.build(args.method, args.resources, e1=args.e1, e2=args.e2, e3=args.e3,
                               variante=args.variante).method.name
        resources = args.resources
    suite_dir = Path(args.out) / f"{_stamp()}_suite_{profile}_{resources}{suffix}"
    suite_dir.mkdir(parents=True)
    report = {"method": args.method, "profile": profile, "resources": resources,
              "variante": args.variante, "parallel": args.parallel, "instances": instances,
              "max_iterationen": args.max_iterationen, "fortsetzen": args.fortsetzen,
              "gestartet": {}, "runs": [], "stopped": None, "fertig": False}
    _write(suite_dir / "suite.json", report)
    print(f"Suite: {suite_dir}", flush=True)
    queue, active = list(instances), {}
    while queue or active:
        while queue and len(active) < args.parallel and report["stopped"] is None:
            name = queue.pop(0)
            log = open(suite_dir / f"log_{name}.txt", "w", encoding="utf-8")
            proc = subprocess.Popen(_run_cmd(args, name, suite_dir, checkpoints.get(name)), cwd=BDD3_DIR, stdout=log,
                                    stderr=subprocess.STDOUT, text=True)
            active[name] = (proc, time.monotonic(), _swap_usage(), log)
            report["gestartet"][name] = time.strftime("%Y-%m-%dT%H:%M:%S")
            _write(suite_dir / "suite.json", report)
        time.sleep(1.0)
        for name in [n for n, (proc, *_rest) in active.items() if proc.poll() is not None]:
            proc, t0, swap_before, log = active.pop(name)
            log.close()
            entry, stop = _finish_entry(name, proc, t0, swap_before, suite_dir)
            report["runs"].append(entry)
            print(f"{name}: {entry['status']}", flush=True)
            if stop and report["stopped"] is None:
                report["stopped"] = stop
            _write(suite_dir / "suite.json", report)
        if report["stopped"] is not None and queue:
            report["runs"] += [{"instance": n, "status": "not_run", "reason": report["stopped"]} for n in queue]
            queue = []
    report["fertig"] = True
    _write(suite_dir / "suite.json", report)
    print(f"Suite fertig: {suite_dir}")
    return 0 if report["stopped"] is None else 2


# ---------------------------------------------------------------------------
# data-check: alle 16 Originaldateien importieren, Manifeste schreiben
# ---------------------------------------------------------------------------
def cmd_data_check(args) -> int:
    out_dir = DATA_DIR / "manifeste"
    total_negative, rows = 0, []
    for name in ALL_INSTANCES:
        inst, manifest = load_bodur(name)
        _write(out_dir / f"{name}.json", manifest)
        total_negative += manifest["negative_selected_values"]
        rows.append((name, inst.n, inst.m, inst.S, manifest["negative_selected_values"],
                     manifest["D_raw"], manifest["D_eff"]))
        print(f"{name}: n={inst.n} m={inst.m} S={inst.S} negativ={rows[-1][4]} "
              f"D_raw={inst.D_raw:.6f} D_eff={inst.D_max:.6f} model={manifest['model_sha256'][:16]}")
    print(f"negative ausgewählte Rohwerte gesamt: {total_negative}")
    print(f"D_eff > D_raw: {[r[0] for r in rows if r[6] > r[5]]}")
    print(f"Manifeste: {out_dir}")
    return 0 if total_negative == 2347 else 1


# ---------------------------------------------------------------------------
# reference: Zertifikate rational prüfen und Referenzvektor im Szenariomodell bewerten
# ---------------------------------------------------------------------------
def cmd_reference(args) -> int:
    import numpy as np

    from .models import BinaryOracle, CopyLP, FeasLP, make_env
    from .oracles import Workspace
    from .reference import evaluate_reference_solution, verify_reference_certificate
    from .results import Counters, RunLog

    _quiet_gurobi()
    names = args.instances or ["cap101", "cap102", "cap103", "cap104"]
    report, ok = {}, True
    for name in names:
        ref = load_reference(name)
        if ref.status != "certified_interval":
            report[name] = {"status": ref.status}
            continue
        rational = verify_reference_certificate(ref)
        inst, manifest = load_bodur(name)
        cfg = Config()
        env = make_env(cfg)
        ws = Workspace(inst, cfg, env, CopyLP(inst, env, cfg), FeasLP(inst, env, cfg),
                       BinaryOracle(inst, env, cfg), Counters(), RunLog(None, name),
                       manifest["model_sha256"], time_left=lambda: 600.0)
        try:
            numeric = evaluate_reference_solution(ws, ref)
        except Exception as exc:   # z. B. Lizenzgrenze
            numeric = {"ok": False, "error": repr(exc)}
        env.dispose()
        report[name] = {"rational": rational, "scenario_model": numeric}
        ok &= rational["ok"] and numeric["ok"]
        print(f"{name}: rational={rational['ok']} szenariomodell={numeric.get('ok')} "
              f"wert={numeric.get('value')}")
    path = _write(Path(args.out) / f"{_stamp()}_referenzpruefung.json", report)
    print(f"Bericht: {path}")
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# orakel: wahres Optimum per Gesamtmodell bestimmen und speichern ([K13]).
# Gegenprobe: Lösungsvektor unabhängig mit den Szenario-LPs bewerten.
# ---------------------------------------------------------------------------
def cmd_orakel(args) -> int:
    import numpy as np

    from .models import CopyLP, FeasLP, make_env
    from .oracles import evaluate_candidate
    from .orakel import load_orakel, solve_extensive_form, store_orakel
    from .results import Counters, eps_val

    _quiet_gurobi()
    ok = True
    for name in args.instances:
        inst, manifest = load_bodur(name)
        before = load_orakel(inst)
        log = Path(args.out) / f"{_stamp()}_orakel_{name}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        orakel, info = solve_extensive_form(inst, args.time_limit, args.threads, str(log))
        if orakel.y is not None:
            cfg = Config()
            env = make_env(cfg)
            try:
                ev = evaluate_candidate(inst, CopyLP(inst, env, cfg), FeasLP(inst, env, cfg),
                                        np.asarray(orakel.y, float), lambda: 600.0, Counters(),
                                        manifest["model_sha256"])
            finally:
                env.dispose()
            info["gegenprobe_szenariomodell"] = ev.ub
            # optimal: Wert muss übereinstimmen; nur Schranken: Incumbent-Transport kann
            # suboptimal sein, die LP-Bewertung darf also besser sein (und wird neue Obergrenze)
            tol = eps_val(ev.ub, orakel.upper) if ev.complete else 0.0
            if orakel.status == "solver_optimal":
                info["gegenprobe_ok"] = bool(ev.complete and abs(ev.ub - orakel.upper) <= tol)
            else:
                info["gegenprobe_ok"] = bool(ev.complete and ev.ub <= orakel.upper + tol)
                if info["gegenprobe_ok"]:
                    orakel = dataclasses.replace(orakel, upper=min(orakel.upper, ev.ub))
            ok &= info["gegenprobe_ok"]
        stored = orakel.lower is not None and orakel.lower > 0 and info.get("gegenprobe_ok", False) \
            and store_orakel(orakel, manifest["model_sha256"], info)
        line = (f"{name}: {orakel.status} intervall=[{orakel.lower}, {orakel.upper}] "
                f"zeit={info['runtime']:.0f}s gegenprobe={info.get('gegenprobe_ok')} gespeichert={stored}")
        if before.status == "zertifiziert":
            line += f" | Zertifikat [{before.lower}, {before.upper}]"
        print(line, flush=True)
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# vergleich: vorhandene Läufe gegen das Orakel stellen (nur lesen).
# ---------------------------------------------------------------------------
def cmd_vergleich(args) -> int:
    from .orakel import load_orakel, orakel_gaps, unknown

    paths = [Path(p) for p in args.pfade] or [RESULTS_DIR]
    files = sorted({f for p in paths for f in ([p] if p.is_file() else p.rglob("summary.json"))})
    cache = {}
    print(f"{'Lauf':58} {'LB':>12} {'UB':>12} {'Orakel':>12} {'Gap LB %':>9} {'Gap UB %':>9}")
    for f in files:
        s = json.loads(f.read_text(encoding="utf-8"))
        name = s["instance"]
        if name not in cache:
            cache[name] = load_orakel(load_bodur(name)[0]) if is_bodur(name) else unknown(name)
        g = orakel_gaps(cache[name], s.get("lb_global"), s.get("ub"))
        opt = g["optimum"] if g["optimum"] is not None else (g["intervall"] or "unbekannt")

        def fmt(v, w=12):
            return f"{v:>{w},.0f}" if isinstance(v, float) else f"{str(v):>{w}}"
        print(f"{f.parent.name[:58]:58} {fmt(s.get('lb_global'))} {fmt(s.get('ub'))} "
              f"{fmt(opt) if not isinstance(opt, list) else 'Intervall':>12} "
              f"{str(g['gap_lb_prozent'] if g['gap_lb_prozent'] is not None else '–'):>9} "
              f"{str(g['gap_ub_prozent'] if g['gap_ub_prozent'] is not None else '–'):>9}")
    return 0


# ---------------------------------------------------------------------------
# tabellen: Paper-Tabellen 5–7 (BD, BDD1, BDD3; CFL-S) aus vorhandenen Läufen [K15].
# Wurzelwerte aus BDD3-Läufen mit --wurzel-ressourcen (Standard paper_root).
# ---------------------------------------------------------------------------
def cmd_tabellen(args) -> int:
    from .orakel import load_orakel, unknown
    from .tabellen import baue_tabellen, formatiere, lese_lauf, waehle

    paths = [Path(p) for p in args.pfade] or [RESULTS_DIR]
    files = sorted({f for p in paths for f in ([p] if p.is_file() else p.rglob("summary.json"))})
    laeufe = [r for r in (lese_lauf(f) for f in files) if r["instance"] in ALL_INSTANCES]
    delta0 = None if args.alle_delta else Config().delta0
    root = waehle(laeufe, args.wurzel_ressourcen, ("BDD3",), args.profil, delta0)
    cache = {}

    def orakel(name):
        if name not in cache:
            cache[name] = load_orakel(load_bodur(name)[0]) if is_bodur(name) else unknown(name)
        return cache[name]

    tab = baue_tabellen(root, orakel)
    quellen = [f"{k[0]} {k[1]} ({r['resources']}): {r['dir'].name} – Profil {r['profile']}, δ₀ {r['delta0']}"
               for k, r in sorted(root.items())]
    text = formatiere(tab, quellen or ["keine passenden Läufe"])
    print(text)
    path = Path(args.out) / f"{_stamp()}_tabellen.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"Gespeichert: {path}")
    return 0


# ---------------------------------------------------------------------------
# status: Live-Tabelle einer Suite [K16]; mit --folgen alle N s neu zeichnen,
# bis die Suite fertig ist. Schreibt zusätzlich <suite>/status.md.
# ---------------------------------------------------------------------------
def cmd_status(args) -> int:
    from .orakel import load_orakel, unknown
    from .status import baue_status, formatiere_status, neueste_suite

    suite_dir = Path(args.suite) if args.suite else neueste_suite(RESULTS_DIR)
    if suite_dir is None or not (suite_dir / "suite.json").exists():
        print("Keine Suite gefunden (Ordner mit suite.json).")
        return 1
    cache = {}

    def orakel(name):
        if name not in cache:
            cache[name] = load_orakel(load_bodur(name)[0]) if is_bodur(name) else unknown(name)
        return cache[name]

    while True:
        st = baue_status(suite_dir, orakel)
        text = formatiere_status(st)
        (suite_dir / "status.md").write_text(text, encoding="utf-8")
        if args.folgen:
            print("\033[2J\033[H", end="")            # Terminal leeren, Cursor nach oben
        print(text, flush=True)
        if not args.folgen or st["suite"].get("fertig"):
            return 0
        try:
            time.sleep(args.folgen)
        except KeyboardInterrupt:
            return 0


# ---------------------------------------------------------------------------
# datensatz: train/test-Dateien für das Netz aus den Ankerdateien einer Suite [K18]
# ---------------------------------------------------------------------------
def cmd_datensatz(args) -> int:
    from .datensatz import build_dataset

    out = build_dataset(Path(args.suite), Path(args.out), tuple(args.test),
                        nachlauf=Path(args.nachlauf) if args.nachlauf else None)
    print(f"Datensatz: {out}")
    return 0


def cmd_nachlauf(args) -> int:
    from .nachlauf import run_suite

    suite = Path(args.suite)
    out = Path(args.fortsetzen) if args.fortsetzen else Path(args.out) / f"{_stamp()}_nachlauf_{suite.name}"
    print(f"Nachlauf: {out}", flush=True)
    rep = run_suite(suite, out, None if args.instances in (None, ["alle"]) else args.instances,
                    tuple(args.teile.split(",")), args.kappa, args.parallel)
    bad = [n for n, r in rep["instanzen"].items() if r["status"] != "fertig"]
    print(f"Nachlauf fertig: {out}" + (f" – Fehler bei {bad}" if bad else ""))
    return 1 if bad else 0


# ---------------------------------------------------------------------------
# env-check: erstes Abnahmetor aus B2.4
# ---------------------------------------------------------------------------
def environment_check() -> dict:
    import gurobipy as gp
    import numpy as np
    from gurobipy import GRB

    from .models import BinaryOracle, CopyLP, make_env
    from .oracles import solve_copy_lp, solve_oracle
    from .results import Counters

    _quiet_gurobi()
    rep = {"python": sys.version.split()[0], "machine": platform.machine(),
           "gurobipy": ".".join(map(str, gp.gurobi.version())), "numpy": np.__version__,
           "expected": {"python": "3.12", "gurobipy": "13.0.1", "machine": "arm64"}}
    rep["versions_ok"] = (rep["python"].startswith("3.12") and rep["gurobipy"] == "13.0.1"
                          and rep["machine"] == "arm64")

    def attempt(name, fn):
        try:
            rep[name] = {"ok": True, **fn()}
        except gp.GurobiError as exc:
            rep[name] = {"ok": False, "errno": exc.errno, "error": str(exc)}

    def small_lp():
        m = gp.Model(); m.Params.OutputFlag = 0
        x = m.addVar(); y = m.addVar()
        c1 = m.addConstr(x + y >= 2); c2 = m.addConstr(x - y == 0)
        m.setObjective(x + 2 * y); m.optimize()
        return {"objective": m.ObjVal, "pi": [c1.Pi, c2.Pi], "pi_ok": abs(c1.Pi - 1.5) < 1e-9}

    def small_milp():
        m = gp.Model(); m.Params.OutputFlag = 0
        z = m.addVars(3, vtype=GRB.BINARY)
        m.addConstr(2 * z[0] + 2 * z[1] + 2 * z[2] >= 3)
        m.setObjective(z[0] + 1.5 * z[1] + 2 * z[2]); m.optimize()
        return {"bound": m.ObjBoundC, "incumbent": m.ObjVal, "sol_count": m.SolCount}

    def free_qp():
        m = gp.Model(); m.Params.OutputFlag = 0; m.Params.Method = 2
        lam = m.addVar(lb=-GRB.INFINITY); eta = m.addVar(lb=-GRB.INFINITY)
        m.addConstr(eta <= 1 - lam); m.addConstr(eta <= 1 + 2 * lam)
        m.setObjective(0.5 * (lam + 3) * (lam + 3) - eta); m.optimize()
        return {"status": m.Status, "lambda": lam.X, "eta": eta.X}

    def original_size():
        # Originales 50x50-Szenario (cap111, Szenario 0) als Kopie-LP und Oracle mit Zeitlimit
        inst, _ = load_bodur("cap111")
        cfg = Config()
        env = make_env(cfg)
        try:
            C = Counters()
            lp = CopyLP(inst, env, cfg)
            res = solve_copy_lp(lp, 0, np.ones(inst.n), 60.0, C)
            orc = BinaryOracle(inst, env, cfg)
            ores = solve_oracle(orc, 0, res.slope, 5.0, 0.0, C)
            return {"copy_lp_status": res.status, "copy_lp_ok": res.ok,
                    "oracle_status": ores.status, "oracle_bound": ores.bound}
        finally:
            env.dispose()

    attempt("lp_with_pi", small_lp)
    attempt("binary_milp", small_milp)
    attempt("free_convex_qp", free_qp)
    attempt("original_50x50_scenario", original_size)
    rep["passed"] = rep["versions_ok"] and all(rep[k]["ok"] for k in
                                                ("lp_with_pi", "binary_milp", "free_convex_qp",
                                                 "original_50x50_scenario"))
    if not rep["original_50x50_scenario"]["ok"]:
        rep["obstacle"] = ("Gurobi-Lizenz reicht nicht für die Hauptmodellgröße (Umgebungshindernis "
                           "nach B2.4). Keine Solverumstellung und keine Modellverkleinerung.")
    return rep


def cmd_env_check(args) -> int:
    rep = environment_check()
    path = _write(Path(args.out) / f"{_stamp()}_umgebungstest.json", rep)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    print(f"Bericht: {path}")
    return 0 if rep["passed"] else 2


# ---------------------------------------------------------------------------
# Argumente
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bdd3_cfls", description="BDD3 für CFL-S")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def switches(p):
        p.add_argument("--method", default="core", choices=sorted(METHOD_PROFILES))
        p.add_argument("--resources", default="smoke_original", choices=sorted(RESOURCE_PROFILES))
        p.add_argument("--root-only", action="store_true")
        p.add_argument("--out", default=str(RESULTS_DIR))
        p.add_argument("--variante", default="BDD3", choices=sorted(VARIANTS),
                       help="Wurzelphasen: BD = LP, BDD1 = LP+SB, BDD3 = LP+SB+Lagrange [K15]")
        p.add_argument("--max-iterationen", type=int, default=None, metavar="N",
                       help="höchstens N Iterationen je Wurzelphase (z. B. 1 für den ersten Lagrange-Anker) [K17]")
        p.add_argument("--wirt", default="pur", choices=sorted(WIRTE),
                       help="BDD3-Wirt (Ablaufplan, Grundansatz 2): pur, warmstart (vorige Steigung), allecuts")
        p.add_argument("--gurobi-seed", type=int, default=0, help="Gurobi-Seed (P3.1: 0, 1, 2)")
        p.add_argument("--delta0", type=float, default=None,
                       help="PROX-Gewicht δ_t = δ₀/(t+1); Standard 1e-3 [K12], Paper 1e-2 (nur run)")
        p.add_argument("--komitee", nargs=3, default=None, metavar="NPZ",
                       help="P0.5: Netz-Komitee aus drei netz_numpy-Dateien (Wirt + Netz)")
        # E-Schalter: None = wie Profil; CLI_SWITCH_DEFAULTS überschreibt das Profil [K14]
        for flag in ("e1", "e2", "e3"):
            g = p.add_mutually_exclusive_group()
            g.add_argument(f"--{flag}", dest=flag, action="store_true")
            g.add_argument(f"--no-{flag}", dest=flag, action="store_false")
            p.set_defaults(**{flag: CLI_SWITCH_DEFAULTS.get(flag)})

    p = sub.add_parser("run", help="ein Instanzlauf")
    p.add_argument("instance")
    switches(p)
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("suite", help="geordnete Folge, je Instanz ein Prozess")
    p.add_argument("--instances", nargs="*", help="Instanznamen oder 'alle' (16); Standard: Messfolge B6.7")
    p.add_argument("--parallel", type=int, default=1, help="gleichzeitige Läufe (Standard 1 = B6.7)")
    p.add_argument("--fortsetzen", default=None, metavar="SUITE",
                   help="Läufe ab den Checkpoints dieser Suite fortsetzen; Profil/Ressourcen von dort [K17]")
    switches(p)
    p.set_defaults(func=cmd_suite)

    p = sub.add_parser("fortsetzen", help="Lauf ab einem Checkpoint fortsetzen (Phase 3) [K17]")
    p.add_argument("pfad", help="checkpoint_<PHASE>.npz oder Laufordner (spätester Checkpoint)")
    p.add_argument("--variante", default="BDD3", choices=sorted(VARIANTS))
    p.add_argument("--max-iterationen", type=int, default=None, metavar="N")
    p.add_argument("--netz", default=None, metavar="NPZ",
                   help="Experiment: Netz-Start in Phase 3 mit diesen Gewichten (netz_prototyp/anchor/exportieren.py)")
    p.add_argument("--kappa", type=int, default=None, help="PROX-Updates je Suche (Netz-Schritt zählt als erstes)")
    p.add_argument("--netz-pur", action="store_true", help="Experiment: nur ein MILP je Cut bei der Netz-Steigung")
    p.add_argument("--start", default=None, choices=("subgradient", "vorige", "gedaechtnis", "mittel"),
                   help="Experiment: Startregel in Phase 3 statt Netz (siehe results.Config.start)")
    p.add_argument("--spann", type=int, default=None, metavar="K",
                   help="P1.3: PROX auf den Spann von lambda_hat und den K-1 jüngsten LP-Cuts beschränken (Chen & Luedtke: K = 20)")
    p.add_argument("--wirt", default=None, choices=sorted(WIRTE),
                   help="BDD3-Wirt für Phase 3 (setzt --start vorige bzw. --alle-cuts)")
    p.add_argument("--alle-cuts", action="store_true",
                   help="P1.5: alle am Masterpunkt verletzten Suchkandidaten einfügen, nicht nur den besten")
    p.add_argument("--start-c", type=float, default=None, help="Faktor c der Startregel subgradient")
    p.add_argument("--sekunden", type=float, default=None,
                   help="Wurzelbudget in s ab Laufbeginn (zählt die Zeit vor dem Checkpoint mit)")
    p.add_argument("--gap", type=float, default=None, help="Ziel-Gap (0 = nie wegen Gap abbrechen)")
    p.add_argument("--ab-anker", action="store_true",
                   help="pfad = Laufordner: ab dem letzten vollständigen Lagrange-Anker weiterrechnen")
    p.add_argument("--out", default=str(RESULTS_DIR))
    p.set_defaults(func=cmd_fortsetzen)

    from .datensatz import DATASET_DIR, TEST_INSTANCES
    p = sub.add_parser("datensatz", help="Trainings-/Testdatensatz aus den Ankerdateien einer Suite [K18]")
    p.add_argument("suite", help="Suite-Ordner (oder Ordner mit Laufordnern)")
    p.add_argument("--test", nargs="+", default=list(TEST_INSTANCES), help="Testinstanzen (B2.2)")
    p.add_argument("--out", default=str(DATASET_DIR))
    p.add_argument("--nachlauf", help="Ordner des Nachlaufs N1–N6 [K19]")
    p.set_defaults(func=cmd_datensatz)

    p = sub.add_parser("nachlauf", help="Nachlauf N1–N6 auf den Ankerdateien einer Suite [K19]")
    p.add_argument("suite", help="Suite-Ordner")
    p.add_argument("--instances", nargs="+", default=None)
    p.add_argument("--teile", default="N1,N2,N3,N4,N5,N6")
    p.add_argument("--kappa", type=int, default=50)
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument("--fortsetzen", help="vorhandenen Nachlauf-Ordner ergänzen (fertige Dateien überspringen)")
    p.add_argument("--out", default=str(RESULTS_DIR))
    p.set_defaults(func=cmd_nachlauf)

    p = sub.add_parser("data-check", help="alle 16 Originalinstanzen prüfen")
    p.set_defaults(func=cmd_data_check)

    p = sub.add_parser("reference", help="Referenzzertifikate prüfen")
    p.add_argument("instances", nargs="*")
    p.add_argument("--out", default=str(RESULTS_DIR))
    p.set_defaults(func=cmd_reference)

    p = sub.add_parser("orakel", help="wahres Optimum per Gesamtmodell bestimmen und speichern")
    p.add_argument("instances", nargs="+")
    p.add_argument("--time-limit", type=float, default=3600.0)
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--out", default=str(RESULTS_DIR))
    p.set_defaults(func=cmd_orakel)

    p = sub.add_parser("tabellen", help="Paper-Tabellen 5–7 für BD, BDD1, BDD3 (CFL-S)")
    p.add_argument("pfade", nargs="*", help="Ergebnisordner oder summary.json; Standard: alle")
    p.add_argument("--wurzel-ressourcen", default="paper_root", choices=sorted(RESOURCE_PROFILES))
    p.add_argument("--profil", default=None, help="nur Läufe mit diesem Profilnamen, z. B. core+E2")
    p.add_argument("--alle-delta", action="store_true", help="auch Läufe mit anderem δ₀ als dem aktuellen")
    p.add_argument("--out", default=str(RESULTS_DIR))
    p.set_defaults(func=cmd_tabellen)

    p = sub.add_parser("status", help="Live-Tabelle einer Suite (fertig, aktiv, ausstehend)")
    p.add_argument("suite", nargs="?", help="Suite-Ordner; Standard: neueste Suite")
    p.add_argument("--folgen", type=float, nargs="?", const=15.0, default=None, metavar="SEK",
                   help="alle SEK Sekunden neu anzeigen (Standard 15), bis die Suite fertig ist")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("vergleich", help="Läufe gegen das Orakel stellen (nur lesen)")
    p.add_argument("pfade", nargs="*", help="Ergebnisordner oder summary.json; Standard: alle")
    p.set_defaults(func=cmd_vergleich)

    p = sub.add_parser("env-check", help="Abnahmetor Umgebung und Lizenz")
    p.add_argument("--out", default=str(RESULTS_DIR))
    p.set_defaults(func=cmd_env_check)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
