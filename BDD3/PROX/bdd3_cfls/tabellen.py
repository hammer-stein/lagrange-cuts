"""Paper-Tabellen für CFL-S aus vorhandenen Läufen ([K15]; nur lesen).

Varianten als Präfix der Wurzelphasen (results.VARIANTS): BD = Stand am Ende der
LP-Phase, BDD1 = Ende SB-Phase, BDD3 = Ende Lagrange-Phase. Ein BDD3-Lauf liefert
alle drei; Läufe sind deterministisch, die Zwischenstände sind daher exakt die
eigenständigen BD-/BDD1-Läufe mit gleichem Wurzelbudget.

Ausgegeben werden (unser Wert, in Klammern der Paperwert):
  Tabelle 5  Wurzellücke (%) und Zeit (s), Mittel CFL-S        (Paper Tab. 1)
  Tabelle 6  Wurzellücke je Gruppe                              (Paper Tab. 1)
  Tabelle 7  UB-Lücke nach der Wurzel, Mittel CFL-S             (Paper Tab. 4)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .orakel import Orakel, orakel_gaps
from .results import VARIANTS

GROUPS = {"101–104": ("cap101", "cap102", "cap103", "cap104"),
          "111–114": ("cap111", "cap112", "cap113", "cap114"),
          "121–124": ("cap121", "cap122", "cap123", "cap124"),
          "131–134": ("cap131", "cap132", "cap133", "cap134")}

# Paperwerte (Rahmaniani et al. 2020, CFL-S), nur zum Vergleich in Klammern
PAPER_ROOT_GAP = {"BD": (22.63, 8.45, 19.23, 24.14), "BDD1": (21.38, 7.73, 18.38, 23.76),
                  "BDD3": (1.03, 1.05, 1.51, 2.32)}
PAPER_MEAN = {"BD": (18.61, 60), "BDD1": (17.81, 206), "BDD3": (1.47, 1878)}
PAPER_UB_GAP = {"BDD1": 13.00, "BDD3": 0.40}


# ---------------------------------------------------------------------------
# Wurzelergebnis je Variante: Stand am Ende ihrer letzten gelaufenen Phase.
# Fehlt eine spätere Phase, weil der Lauf vorher endete (Gap erreicht, Budget),
# hätte die eigenständige Variante an derselben Stelle geendet.
# ---------------------------------------------------------------------------
def wurzel_varianten(phases: dict, variante: str = "BDD3", orakel: Orakel | None = None) -> dict:
    out = {}
    for name, seq in VARIANTS.items():
        if len(seq) > len(VARIANTS[variante]):
            continue
        ran = [p for p in seq if p in phases and phases[p].get("end") is not None]
        if not ran:
            continue
        ph = phases[ran[-1]]
        entry = {"lb": ph["lb_end"], "ub": ph["ub_end"], "zeit_s": ph["end"],
                 "ende": ph["end_reason"], "letzte_phase": ran[-1]}
        if orakel is not None:
            g = orakel_gaps(orakel, ph["lb_end"], ph["ub_end"])
            entry.update(gap_lb_prozent=g["gap_lb_prozent"], gap_ub_prozent=g["gap_ub_prozent"])
        out[name] = entry
    return out


# ---------------------------------------------------------------------------
# Läufe einlesen und auswählen (je Instanz der neueste passende Lauf).
# ---------------------------------------------------------------------------
def lese_lauf(summary_path: Path) -> dict:
    s = json.loads(summary_path.read_text(encoding="utf-8"))
    man = summary_path.parent / "manifest.json"
    cfg = json.loads(man.read_text(encoding="utf-8")).get("config", {}) if man.exists() else {}
    return {"dir": summary_path.parent, "summary": s, "instance": s["instance"],
            "resources": s.get("resources"), "profile": s.get("profile"),
            "variante": s.get("variante", "BDD3"), "delta0": cfg.get("delta0"),
            "max_iterationen": cfg.get("max_iterationen"), "netz": cfg.get("netz"),
            "kappa": cfg.get("kappa", 10)}


def waehle(laeufe: list[dict], resources: str, varianten: tuple, profil: str | None,
           delta0: float | None) -> dict:
    """{(instanz, variante): neuester Lauf}; Ordnername beginnt mit Zeitstempel."""
    best = {}
    for r in sorted(laeufe, key=lambda r: r["dir"].name):
        if r["resources"] != resources or r["variante"] not in varianten:
            continue
        if r.get("max_iterationen") is not None:      # gekürzte Läufe ([K17]) sind keine Wurzelergebnisse
            continue
        if r.get("netz") or r.get("kappa", 10) != 10:   # Netz-Experiment ist kein Paperverfahren
            continue
        if profil is not None and r["profile"] != profil:
            continue
        if delta0 is not None and r["delta0"] is not None and abs(r["delta0"] - delta0) > 1e-15:
            continue
        best[(r["instance"], r["variante"])] = r
    return best


def _num(v):
    """Lücke als Zahl; Intervall -> Mitte; None bleibt None."""
    if isinstance(v, list):
        return float(np.mean(v))
    return None if v is None else float(v)


# ---------------------------------------------------------------------------
# Tabellen bauen (Werte) und als Markdown formatieren.
# ---------------------------------------------------------------------------
def baue_tabellen(root_runs: dict, orakel_fn) -> dict:
    """root_runs: {(inst, 'BDD3'): lauf}."""
    per_inst = {}
    for (inst, _), r in root_runs.items():
        wv = r["summary"].get("wurzel_varianten") or {}
        if not wv or "gap_lb_prozent" not in next(iter(wv.values())):
            wv = wurzel_varianten(r["summary"]["phases"], r["variante"], orakel_fn(inst))
        per_inst[inst] = wv

    def werte(var, key, insts):
        return [_num(per_inst[i][var].get(key)) for i in insts if i in per_inst and var in per_inst[i]
                and _num(per_inst[i][var].get(key)) is not None]

    groups = {}
    for g, insts in GROUPS.items():
        row = {"n": sum(i in per_inst for i in insts)}
        for var in ("BD", "BDD1", "BDD3"):
            v = werte(var, "gap_lb_prozent", insts)
            row[var] = float(np.mean(v)) if v else None
        groups[g] = row

    def mittel(var):
        vals = [groups[g][var] for g in GROUPS if groups[g][var] is not None]
        return float(np.mean(vals)) if vals else None

    alle = [i for insts in GROUPS.values() for i in insts]
    mean = {var: {"gap": mittel(var),
                  "zeit": float(np.mean(werte(var, "zeit_s", alle))) if werte(var, "zeit_s", alle) else None}
            for var in ("BD", "BDD1", "BDD3")}
    ub = {var: (float(np.mean(werte(var, "gap_ub_prozent", alle))) if werte(var, "gap_ub_prozent", alle) else None)
          for var in ("BDD1", "BDD3")}
    hinweise = []
    if any(not r["summary"].get("switches", {}).get("E2", False) for r in root_runs.values()):
        hinweise.append("Tabelle 7: mindestens ein Wurzellauf ohne E2 (Kandidatenpool); dessen UB ist "
                        "nur die all-open-Startlösung und mit Paper Tab. 4 nicht vergleichbar.")
    if any(r["summary"]["phases"].get("LAGRANGE", {}).get("end_reason") == "root_budget" for r in root_runs.values()):
        hinweise.append("BDD3: mindestens ein Lauf endete am Wurzelbudget statt durch Stagnation.")
    return {"gruppen": groups, "mittel": mean, "ub": ub, "n_instanzen": len(per_inst),
            "hinweise": hinweise}


def _f(v, digits=2):
    return "–" if v is None else f"{v:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _cell(ours, paper, digits=2):
    return f"{_f(ours, digits)} ({_f(paper, digits)})"


def formatiere(t: dict, quellen: list[str]) -> str:
    m, g = t["mittel"], t["gruppen"]
    lines = ["Werte: unser Lauf (Paperwert). Lücken zum Orakel in %, Zeiten in s.", "",
             "**Tabelle 5** – Wurzellücke und Zeit, Mittel CFL-S (Paper Tab. 1, Zeitlimit 1 h)", "",
             "| | BD % | BD s | BDD1 % | BDD1 s | BDD3 % | BDD3 s |", "|---|---|---|---|---|---|---|",
             "| CFL-S | " + " | ".join(f"{_cell(m[v]['gap'], PAPER_MEAN[v][0])} | {_cell(m[v]['zeit'], PAPER_MEAN[v][1], 0)}"
                                       for v in ("BD", "BDD1", "BDD3")) + " |", "",
             "**Tabelle 6** – CFL-S im Detail: Wurzellücke in % (Paper Tab. 1)", "",
             "| Gruppe | n | BD | BDD1 | BDD3 |", "|---|---|---|---|---|"]
    for k, name in enumerate(GROUPS):
        r = g[name]
        lines.append(f"| {name} | {r['n']}/4 | "
                     + " | ".join(_cell(r[v], PAPER_ROOT_GAP[v][k]) for v in ("BD", "BDD1", "BDD3")) + " |")
    lines += [f"| Mittel | {t['n_instanzen']}/16 | "
              + " | ".join(_cell(m[v]["gap"], PAPER_MEAN[v][0]) for v in ("BD", "BDD1", "BDD3")) + " |", "",
              "**Tabelle 7** – UB-Lücke nach dem Wurzelknoten in %, Mittel CFL-S (Paper Tab. 4)", "",
              "| | BDD1 | BDD3 |", "|---|---|---|",
              f"| CFL-S | {_cell(t['ub']['BDD1'], PAPER_UB_GAP['BDD1'])} | {_cell(t['ub']['BDD3'], PAPER_UB_GAP['BDD3'])} |", "",
              ] + ([f"Hinweis: {h}" for h in t["hinweise"]] + [""] if t["hinweise"] else []) \
        + ["Quellen:", ""] + [f"- {q}" for q in quellen]
    return "\n".join(lines) + "\n"
