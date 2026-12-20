"""Live-Status einer Suite ([K16]; nur lesen).

Liest `suite.json` (Plan, gestartete und fertige Instanzen) und die summary.json
der Einzelläufe, die jeder Lauf nach jeder äußeren Iteration atomar schreibt.
Eine Zeile je geplanter Instanz:
    fertig      Endwerte BD, BDD1, BDD3 und UB-Lücke zum Orakel
    aktiv       Phase/Iteration und Live-Werte (mit * markiert: Phase läuft noch)
    startet     Prozess gestartet, noch keine erste Iteration geschrieben
    ausstehend  noch nicht gestartet
Live-Werte sind die zuletzt gesicherte Schranke, also bis zu einer Iteration alt.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from .orakel import Orakel, orakel_gaps
from .results import VARIANTS
from .tabellen import PAPER_MEAN, _f, _num

STALE_SECONDS = 1800        # kein neuer Stand seit 30 min -> Lauf als "steht?" markieren
PHASE_NAMES = {"INITIALIZE": "Start", "ROOT_LP": "LP", "ROOT_SB": "SB", "ROOT_LAGRANGE": "Lagrange",
               "TREE": "Baum", "FINISHED": "fertig"}


def neueste_suite(results_dir: Path) -> Path | None:
    suites = sorted(p for p in results_dir.glob("*_suite_*") if (p / "suite.json").exists())
    return suites[-1] if suites else None


# ---------------------------------------------------------------------------
# Zeile je Instanz aus suite.json und dem neuesten Laufordner der Instanz.
# ---------------------------------------------------------------------------
def instanz_zeile(name: str, suite: dict, suite_dir: Path, orakel: Orakel | None, now: float) -> dict:
    row = {"instanz": name, "zustand": "ausstehend", "phase": "", "zeit": None,
           "BD": None, "BDD1": None, "BDD3": None, "UB": None, "live": set(), "ende": ""}
    runs = sorted(suite_dir.glob(f"*_{name}_*/summary.json"))
    if not runs:
        if name in suite.get("gestartet", {}):
            row["zustand"] = "startet"
        done = [r for r in suite.get("runs", []) if r["instance"] == name]
        if done:                                          # nicht gelaufen oder ohne Ergebnis
            row["zustand"], row["ende"] = "fertig", done[-1]["status"]
        return row
    path = runs[-1]
    s = json.loads(path.read_text(encoding="utf-8"))
    phases, finished = s.get("phases", {}), s.get("state") == "FINISHED"
    row["zustand"] = "fertig" if finished else "aktiv"
    if not finished and now - path.stat().st_mtime > STALE_SECONDS:
        row["zustand"] = "steht?"
    start = (path.parent / "manifest.json").stat().st_mtime if (path.parent / "manifest.json").exists() else None
    row["zeit"] = s.get("elapsed_seconds") if finished or start is None else now - start
    row["ende"] = s.get("status", "") if finished else ""
    cur = PHASE_NAMES.get(s.get("state", ""), s.get("state", ""))
    phase_key = {"LP": "LP", "SB": "SB", "Lagrange": "LAGRANGE"}.get(cur)
    if not finished:
        it = phases.get(phase_key, {}).get("iterations") if phase_key else None
        row["phase"] = f"{cur} ({it})" if it else cur
    # Werte je Variante: abgeschlossene Phase -> Endwert; laufende Phase -> Live-Wert (*)
    wv = s.get("wurzel_varianten") or {}
    for var, seq in VARIANTS.items():
        last = seq[-1]
        completed = last in phases and phases[last].get("end") is not None
        if (finished or completed) and var in wv:
            row[var] = _num(wv[var].get("gap_lb_prozent"))
        elif not finished and phase_key == last and orakel is not None:
            row[var] = _num(orakel_gaps(orakel, s.get("lb_root"), None)["gap_lb_prozent"])
            row["live"].add(var)
    if orakel is not None:
        ub = s.get("ub_root") if s.get("ub_root") is not None else s.get("ub")
        row["UB"] = _num(orakel_gaps(orakel, None, ub)["gap_ub_prozent"])
        if not finished:
            row["live"].add("UB")
    return row


def baue_status(suite_dir: Path, orakel_fn, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    suite = json.loads((suite_dir / "suite.json").read_text(encoding="utf-8"))
    rows = [instanz_zeile(n, suite, suite_dir, orakel_fn(n), now) for n in suite["instances"]]
    return {"suite": suite, "dir": suite_dir, "rows": rows}


# ---------------------------------------------------------------------------
# Ausgabe als Markdown-Tabelle (Terminal und Datei).
# ---------------------------------------------------------------------------
MARK = {"fertig": "✔ fertig", "aktiv": "▶ aktiv", "startet": "▶ startet", "ausstehend": "· ausstehend",
        "steht?": "⚠ steht?"}


def formatiere_status(st: dict) -> str:
    suite, rows = st["suite"], st["rows"]
    count = {z: sum(r["zustand"] == z for r in rows) for z in MARK}
    head = (f"Suite {st['dir'].name} · Profil {suite.get('profile', suite.get('method'))} · "
            f"{suite['resources']} · parallel {suite.get('parallel', 1)} · Stand {time.strftime('%H:%M:%S')}")
    lines = [head, f"fertig {count['fertig']}/{len(rows)} · aktiv {count['aktiv'] + count['startet']} · "
                   f"ausstehend {count['ausstehend']}" + (f" · steht? {count['steht?']}" if count["steht?"] else ""),
             "", "Lücken zum Orakel in % (* = Live-Wert, Phase läuft noch)", "",
             "| Instanz | Zustand | Phase (Iter.) | Zeit s | BD | BDD1 | BDD3 | UB | Ende |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        def v(key):
            return "" if r[key] is None else _f(r[key]) + (" *" if key in r["live"] else "")
        lines.append(f"| {r['instanz']} | {MARK[r['zustand']]} | {r['phase']} | "
                     f"{'' if r['zeit'] is None else _f(r['zeit'], 0)} | {v('BD')} | {v('BDD1')} | {v('BDD3')} | "
                     f"{v('UB')} | {r['ende']} |")
    done = [r for r in rows if r["zustand"] == "fertig" and r["BDD3"] is not None]
    if done:
        mean = {k: float(np.mean([r[k] for r in done if r[k] is not None])) for k in ("BD", "BDD1", "BDD3")}
        lines += ["", f"Mittel der {len(done)} fertigen Instanzen: "
                      + " · ".join(f"{k} {_f(mean[k])} % (Paper {_f(PAPER_MEAN[k][0])})" for k in ("BD", "BDD1", "BDD3"))]
    if suite.get("stopped"):
        lines += ["", f"Angehalten: {suite['stopped']}"]
    if suite.get("fertig"):
        lines += ["", f"Suite abgeschlossen. Tabellen: python -m bdd3_cfls.cli tabellen {st['dir']}"]
    return "\n".join(lines) + "\n"
