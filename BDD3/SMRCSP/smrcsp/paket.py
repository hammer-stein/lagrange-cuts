"""WS08-Gesamtpaket SMRCSP, Teil 1: Stufen S0, S1a, S1b, S1G, S2 (Plan und Regeln: PAKET_PLAN.md, Auftrag AUFTRAG_PAKET.md).

Jede Stufe legt ihre Aufträge in ergebnisse/paket/<stufe>/ an (wie smrcsp.lauf: je Auftrag ein Ordner mit auftrag.json,
gurobi.env Threads 1), führt sie aus (fertige werden übersprungen, also jederzeit fortsetzbar), wertet nach der vorab
festgelegten Regel aus und schreibt ERGEBNIS_<STUFE>.md, urteil.json und eine Zeile „URTEIL <STUFE> …“. Der Stand aller
Stufen steht in ergebnisse/paket/STAND.json und STAND.md; jede Entscheidung des Treibers mit Begründung in PROTOKOLL.md.

Aufruf aus BDD3/SMRCSP (Umgebung BDD3/SSLP/.venv-g10, PYTHONUTF8=1):
  python -m smrcsp.paket alle [--parallel P]        S0 → S1a → S1b → S1G → S2, hält an jedem Halt und nach S2
  python -m smrcsp.paket <stufe> [--parallel P]     eine Stufe (s0, s1a, s1b, s1g, s2), setzt Vorstufen voraus
  python -m smrcsp.paket auswerten <stufe>          nur die Auswertung (z. B. nach einem Abbruch)
  python -m smrcsp.paket stand                      STAND.md neu schreiben und ausgeben
  --rauch: Kleinform aller Stufen (wenige Saaten, kurze Grenzen) in ergebnisse/paket_rauch/ (Mac-Rauchtest)

Aufträge laufen saat-weise verschränkt (Ordnername s<saat>__<instanz>__<verfahren>): alle Klassen und Arme der Saat 1,
dann Saat 2 usw. Endet das Budget einer Stufe, fehlen also die hohen Saaten gleichmäßig, nicht ganze Klassen oder Arme.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

WURZEL = Path(__file__).resolve().parents[1]
SHIFT = 10.0
GAP = 1e-4                     # 0,01 % wie Deng & Xie und Gurobi-Standard
ARME_DX = ("L", "B", "SB", "R")

# Deng & Xie, Tab. 2 (arXiv 2411.01229 v2): Optimum (ub) und je Arm (Zeit s, Knoten, Lücke %); 3600 = Zeitgrenze
TAB2 = {
    (5, 5, 10, 10): (243.1, {"L": (5.7, 1570, 0), "B": (7.0, 1794, 0), "R": (3.7, 428, 0), "SB": (8.4, 422, 0)}),
    (5, 5, 10, 100): (256.1, {"L": (47.7, 1574, 0), "B": (56.3, 1717, 0), "R": (30.7, 392, 0), "SB": (70.3, 390, 0)}),
    (5, 10, 10, 10): (135.6, {"L": (36.8, 1215, 0), "B": (38.7, 1349, 0), "R": (0.4, 1, 0), "SB": (2.2, 23, 0)}),
    (5, 10, 10, 100): (139.9, {"L": (321.3, 1248, 0), "B": (332.1, 1337, 0), "R": (3.7, 1, 0), "SB": (16.6, 11, 0)}),
    (7, 5, 10, 10): (288.1, {"L": (859.0, 181689, 0), "B": (1064.5, 186444, 0), "R": (542.1, 51487, 0),
                             "SB": (1281.0, 45846, 0)}),
    (7, 5, 10, 100): (285.0, {"L": (3600, 96382, 118.9), "B": (3600, 78561, 127.4), "R": (3099.8, 35840, 0),
                              "SB": (3600, 11761, 2.7)}),
    (7, 10, 10, 10): (143.1, {"L": (3600, 30361, 24.0), "B": (3600, 30260, 22.1), "R": (48.1, 737, 0),
                              "SB": (40.5, 276, 0)}),
    (7, 10, 10, 100): (157.2, {"L": (3600, 1936, 40.0), "B": (3600, 2336, 39.4), "R": (240.6, 293, 0),
                               "SB": (644.1, 224, 0)}),
}
KLASSEN = list(TAB2)
KLASSEN_N10 = [kl for kl in KLASSEN if kl[3] == 10]
K_WERTE = (1, 2, 3, 4, 5)
G_KLASSEN = [(10, 10, 10, 100), (10, 20, 10, 100), (10, 20, 20, 100), (15, 20, 20, 200)]   # S1G, aufsteigend
RLS_KANDIDATEN = ["lbc", "lbc-K5-d0.5", "lbc-K20-d0.5", "lbc-K10-d0.2"]                   # S2, lbc = C&L-Standard
STUFEN = ["s0", "s1a", "s1b", "s1g", "s2"]


@dataclass
class Konf:
    """Saaten, Grenzen und Budgets je Stufe (voll bzw. Rauchtest)."""
    basis: Path
    s1_saaten: list = field(default_factory=lambda: list(range(1, 21)))
    s1a_zeit: float = 600.0
    s1b_zeit: float = 3600.0
    s1g_saaten: list = field(default_factory=lambda: list(range(1, 11)))
    s1g_zeit: float = 3600.0
    s2_saaten: list = field(default_factory=lambda: list(range(2001, 2013)))
    s2_zusatz: list = field(default_factory=lambda: list(range(2013, 2025)))
    s2_zeit: float = 3600.0
    budget_h: dict = field(default_factory=lambda: {"s1a": 2.0, "s1b": 12.0, "s1g": 8.0, "s2": 6.0})
    klassen: list = field(default_factory=lambda: list(KLASSEN))
    g_klassen: list = field(default_factory=lambda: list(G_KLASSEN))
    k_werte: tuple = K_WERTE
    probe_klasse: tuple = (15, 20, 20, 200)
    probe_zeit: float = 300.0
    rauch: bool = False
    ohne_gate: bool = False      # nur Rauchtest: S2 auch nach halt_ef/halt_bbc in S1G (prüft den Code von S2)


def konfiguration(rauch: bool) -> Konf:
    if not rauch:
        return Konf(basis=WURZEL / "ergebnisse" / "paket")
    return Konf(basis=WURZEL / "ergebnisse" / "paket_rauch", s1_saaten=[1, 2], s1a_zeit=30.0, s1b_zeit=60.0,
                s1g_saaten=[1], s1g_zeit=120.0, s2_saaten=[2001, 2002], s2_zusatz=[2003], s2_zeit=120.0,
                budget_h={"s1a": 0.25, "s1b": 0.5, "s1g": 0.5, "s2": 0.5},
                klassen=[(5, 5, 10, 10), (5, 10, 10, 10), (5, 5, 10, 100), (7, 10, 10, 10)],
                g_klassen=[(10, 10, 10, 100), (10, 20, 10, 100)], k_werte=(1, 3), probe_klasse=(10, 10, 10, 100),
                probe_zeit=60.0, rauch=True)


# ---------------------------------------------------------------------------------------------------------------------
# Werkzeuge
def sgm(werte) -> float:
    w = np.asarray(list(werte), float)
    return float(np.exp(np.mean(np.log(w + SHIFT))) - SHIFT) if len(w) else float("nan")


def jetzt() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def klname(kl) -> str:
    return "/".join(map(str, kl))


def geloest(e: dict | None, zeit: float) -> bool:
    """Optimal: Status 2 (EF, dx) bzw. Lücke ≤ 0,01 % (C&L-Arme ohne Status) und innerhalb der Zeitgrenze."""
    if not e or "ObjVal" not in e:
        return False
    if "status" in e:
        return int(e["status"]) == 2
    ub, lb = float(e["ObjVal"]), float(e["ObjBnd"])
    return (ub - lb) <= GAP * max(abs(lb), 1e-9) + 1e-9 and float(e["TotalTime"]) < zeit + 60


def zeit_von(e: dict | None, zeit: float) -> float:
    """Zeit eines Auftrags für das SGM: TotalTime, nicht gelöst oder fehlend = Zeitgrenze (zensiert)."""
    if not geloest(e, zeit):
        return float(zeit)
    return min(float(e["TotalTime"]), float(zeit))


def luecke(e: dict | None) -> float:
    if not e or "ObjVal" not in e or not math.isfinite(float(e["ObjVal"])):
        return float("inf")
    ub, lb = float(e["ObjVal"]), float(e["ObjBnd"])
    return 100 * (ub - lb) / max(abs(lb), 1e-9)


class Suite:
    """Aufträge einer Stufe: anlegen (idempotent), ausführen (fortsetzbar), laden."""

    def __init__(self, ordner: Path):
        self.ordner = ordner
        (ordner / "instanzen").mkdir(parents=True, exist_ok=True)
        (ordner / "jobs").mkdir(exist_ok=True)

    def instanz(self, kl, saat: int, K: int):
        from smrcsp.daten import erzeugen
        inst = erzeugen(*kl, saat=saat, K=K)
        pfad = self.ordner / "instanzen" / f"{inst.name}.json"
        if not pfad.exists():
            inst.speichern(pfad)
        return inst, pfad

    def auftrag(self, saat: int, name: str, pfad: Path, verfahren: str, zeit: float) -> None:
        job = self.ordner / "jobs" / f"s{saat:04d}__{name}__{verfahren}"
        if (job / "auftrag.json").exists():
            return
        (job / "Results").mkdir(parents=True, exist_ok=True)
        (job / "gurobi.env").write_text("Threads 1\n")
        (job / "auftrag.json").write_text(json.dumps({"instanz": str(pfad.resolve()), "verfahren": verfahren,
                                                      "zeit": zeit, "threads": 1}))

    def ausfuehren(self, parallel: int, budget_h: float | None) -> None:
        from smrcsp.lauf import ausfuehren
        frist = None if budget_h is None else time.time() + 3600 * budget_h
        ausfuehren(self.ordner, parallel, fortsetzen=True, frist=frist)

    def laden(self) -> dict:
        """(instanzname, verfahren) → ergebnis.json (nur fertige Aufträge)."""
        erg = {}
        for job in sorted((self.ordner / "jobs").iterdir()):
            _, name, v = job.name.split("__")
            e = job / "ergebnis.json"
            st = job / "status.json"
            if e.exists() and st.exists() and json.loads(st.read_text()).get("ok"):
                erg[name, v] = json.loads(e.read_text())
        return erg

    def zaehlen(self) -> tuple[int, int, int]:
        jobs = list((self.ordner / "jobs").iterdir())
        fertig = sum((j / "ergebnis.json").exists() for j in jobs)
        fehler = sum((j / "status.json").exists() and not json.loads((j / "status.json").read_text()).get("ok")
                     for j in jobs)
        return len(jobs), fertig, fehler


def iname(kl, K: int, saat: int) -> str:
    return f"smrcsp_{kl[0]}_{kl[1]}_{kl[2]}_{kl[3]}_k{K}_s{saat}"


# ---------------------------------------------------------------------------------------------------------------------
# Stand und Protokoll
def stand_laden(k: Konf) -> dict:
    p = k.basis / "STAND.json"
    return json.loads(p.read_text()) if p.exists() else {}


def stand_setzen(k: Konf, stufe: str, urteil: dict) -> None:
    st = stand_laden(k)
    st[stufe] = urteil
    k.basis.mkdir(parents=True, exist_ok=True)
    (k.basis / "STAND.json").write_text(json.dumps(st, indent=1, default=str))
    stand_md(k)


def protokoll(k: Konf, stufe: str, text: str) -> None:
    k.basis.mkdir(parents=True, exist_ok=True)
    with open(k.basis / "PROTOKOLL.md", "a", encoding="utf-8") as fh:
        fh.write(f"\n## {jetzt()} – {stufe.upper()} (Treiber)\n\n{text.strip()}\n")


def stand_md(k: Konf) -> str:
    st = stand_laden(k)
    z = [f"# Stand WS08-Paket SMRCSP, Teil 1 ({jetzt()})", "", "| Stufe | Urteil | Kurz |", "|---|---|---|"]
    for s in STUFEN:
        u = st.get(s)
        z.append(f"| {s.upper()} | {u['urteil'] if u else 'offen'} | {u.get('kurz', '') if u else ''} |")
    nxt = naechste(st)
    z += ["", f"Nächster Schritt: {nxt}"]
    text = "\n".join(z) + "\n"
    (k.basis / "STAND.md").write_text(text, encoding="utf-8")
    return text


def naechste(st: dict) -> str:
    for s in STUFEN:
        u = st.get(s)
        if u is None:
            return f"Stufe {s.upper()} rechnen"
        if u["urteil"].startswith("halt"):
            return f"HALT nach {s.upper()}: {u.get('kurz', '')} – Bericht an den Nutzer, nicht weiterrechnen"
    return "HALT: Teil 1 fertig. Bericht an den Nutzer; Teil 2 (S3, S4) kommt per Pull."


def urteil_ausgeben(stufe: str, u: dict) -> None:
    teile = " ".join(f"{a}={b}" for a, b in u.get("zeile", {}).items())
    print(f"URTEIL {stufe.upper()} {u['urteil']} {teile}".strip(), flush=True)


# ---------------------------------------------------------------------------------------------------------------------
# S0 Bestand
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _freier_speicher_mb() -> float | None:
    try:
        if sys.platform == "win32":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return None
            return m.ullAvailPhys / 2**20
        if sys.platform == "darwin":
            gesamt = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
            return 0.5 * gesamt / 2**20             # Mac: halber Arbeitsspeicher als vorsichtige Annahme
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_AVPHYS_PAGES") / 2**20
    except Exception:
        return None


def s0(k: Konf, parallel_max: int, **_) -> dict:
    """Bestand: Code-Hashes, Umgebung, Tests, Speicher je Auftrag → Parallelzahl."""
    import gurobipy
    aus = k.basis / "s0"
    aus.mkdir(parents=True, exist_ok=True)
    befund, halt = {}, []
    # Code und Umgebung
    dateien = sorted(list((WURZEL / "smrcsp").glob("*.py")) + list((WURZEL / "tests").glob("*.py")))
    cl = WURZEL.parent / "SSLP" / "daten" / "chen_luedtke" / "master.py"
    befund["code_sha256"] = {str(p.relative_to(WURZEL.parent)): _sha(p) for p in dateien}
    befund["cl_master_sha256"] = _sha(cl) if cl.exists() else None
    if not cl.exists():
        halt.append("C&L-Originalcode master.py fehlt (BDD3/SSLP/daten/chen_luedtke), RLS und BBC laufen nicht")
    try:
        befund["commit"] = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                                          cwd=WURZEL).stdout.strip()
    except Exception:
        befund["commit"] = None
    gv = ".".join(map(str, gurobipy.gurobi.version()))
    befund.update(python=sys.version.split()[0], numpy=np.__version__, gurobi=gv, plattform=platform.platform(),
                  kerne=os.cpu_count())
    if not gv.startswith("10.0"):
        halt.append(f"Gurobi {gv} statt 10.0.x")
    # Tests
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=WURZEL,
                       capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    (aus / "pytest.txt").write_text(t.stdout + t.stderr, encoding="utf-8")
    letzte = (t.stdout.strip().splitlines() or [""])[-1]
    befund["pytest"] = letzte
    if t.returncode != 0:
        halt.append(f"pytest rot: {letzte}")
    # Speicher: Probeaufträge auf der größten Klasse von S1G (EF und RLS), kurze Grenze
    sp = Suite(aus / "probe")
    for saat in (1, 2):
        inst, pfad = sp.instanz(k.probe_klasse, saat, 3)
        for v in ("ef", "lbc"):
            sp.auftrag(saat, inst.name, pfad, v, k.probe_zeit)
    if not halt:
        sp.ausfuehren(min(4, parallel_max), None)
    spitzen = []
    for job in (sp.ordner / "jobs").iterdir():
        st = job / "status.json"
        if st.exists():
            m = json.loads(st.read_text()).get("speicher_mb")
            if m:
                spitzen.append(m)
    frei = _freier_speicher_mb()
    spitze = max(spitzen) if spitzen else None
    if spitze and frei:
        P = int(max(1, min(parallel_max, math.floor(0.8 * frei / spitze))))
    else:
        P = min(parallel_max, max(1, (os.cpu_count() or 2) // 2))
    befund.update(speicher_spitze_mb=spitze, speicher_frei_mb=frei, parallel=P)
    (aus / "bestand.json").write_text(json.dumps(befund, indent=1))
    if len(spitzen) != 4 or sp.zaehlen()[1:] != (4, 0) or not frei:
        halt.append("Speichermessung unvollständig oder Probeauftrag fehlgeschlagen")
    urteil = "halt" if halt else "ok"
    u = dict(urteil=urteil, kurz=("; ".join(halt) if halt else f"P = {P}, Gurobi {gv}, {letzte}"),
             zeile=dict(P=P), parallel=P, zeit=jetzt())
    protokoll(k, "s0", f"Bestand geprüft. Gurobi {gv}, Python {befund['python']}, Kerne {befund['kerne']}.\n"
              f"pytest: {letzte}. Spitzenspeicher je Auftrag {spitze} MB, frei {frei} MB → Parallelzahl P = {P} "
              f"(Regel: min({parallel_max}, ⌊0,8 · frei / Spitze⌋)).\n" + ("HALT: " + "; ".join(halt) if halt else ""))
    return u


# ---------------------------------------------------------------------------------------------------------------------
# S1a K-Wahl
def s1a_anlegen(k: Konf) -> Suite:
    su = Suite(k.basis / "s1a")
    for saat in k.s1_saaten:
        for kl in [c for c in k.klassen if c[3] == 10]:
            for K in k.k_werte:
                inst, pfad = su.instanz(kl, saat, K)
                su.auftrag(saat, inst.name, pfad, "ef", k.s1a_zeit)
    return su


def s1a_auswerten(k: Konf) -> dict:
    su = Suite(k.basis / "s1a")
    E = su.laden()
    kls = [c for c in k.klassen if c[3] == 10]
    d, zeilen, quote = {}, [], {}
    for K in k.k_werte:
        summe, ok, meds = 0.0, True, []
        for kl in kls:
            alle = [E.get((iname(kl, K, s), "ef")) for s in k.s1_saaten]
            w = [float(e["ObjVal"]) for e in alle if geloest(e, k.s1a_zeit)]
            q = len(w) / len(alle)
            quote[K, kl] = q
            if q < 0.8 or not w:
                ok = False
                meds.append(float("nan"))
                continue
            m = float(np.median(w))
            meds.append(m)
            summe += abs(math.log(m / TAB2[kl][0]))
        d[K] = summe if ok else float("inf")
        zeilen.append((K, meds, d[K]))
    best = min(d, key=d.get)
    K3 = d.get(3, float("inf"))
    K_wahl = best if (math.isfinite(d[best]) and d[best] < 0.9 * K3) else 3
    if not math.isfinite(d.get(K_wahl, float("inf"))) and math.isfinite(d[best]):
        K_wahl = best                                # K = 3 nicht auswertbar (< 80 % gelöst): bestes auswertbares K
    out = ["# S1a: Wahl von K aus den Optima der erweiterten Form", "",
           f"Klassen mit N = 10, Saaten {k.s1_saaten[0]}–{k.s1_saaten[-1]}, EF {k.s1a_zeit:.0f} s. d(K) = Σ |log(Median / "
           "Tab. 2)|; nur K mit ≥ 80 % gelösten Instanzen je Klasse. Regel: K = 3 bleibt, solange das beste K d nicht "
           "um mehr als 10 % senkt.", "",
           "| K | " + " | ".join(klname(kl) for kl in kls) + " | d(K) |", "|---|" + "---|" * (len(kls) + 1)]
    for K, meds, dk in zeilen:
        out.append(f"| {K} | " + " | ".join(f"{m:.1f} ({100 * quote[K, kl]:.0f} %)" for m, kl in zip(meds, kls))
                   + f" | {dk:.3f} |")
    out.append("| Tab. 2 | " + " | ".join(f"{TAB2[kl][0]}" for kl in kls) + " | |")
    # Perzentil der Tab.-2-Werte (beschreibend)
    out += ["", "Perzentil des Tab.-2-Werts in unserer Verteilung (Anteil der Saaten mit Optimum ≤ Tab. 2):", "",
            "| K | " + " | ".join(klname(kl) for kl in kls) + " |", "|---|" + "---|" * len(kls)]
    for K in k.k_werte:
        z = []
        for kl in kls:
            w = [float(e["ObjVal"]) for s in k.s1_saaten if geloest(e := E.get((iname(kl, K, s), "ef")), k.s1a_zeit)]
            z.append(f"{100 * np.mean(np.asarray(w) <= TAB2[kl][0]):.0f} %" if w else "–")
        out.append(f"| {K} | " + " | ".join(z) + " |")
    out += ["", f"- bestes K = {best} (d = {d[best]:.3f}), K = 3: d = {K3:.3f} → **K = {K_wahl}**"]
    text = "\n".join(out) + "\n"
    (su.ordner / "ERGEBNIS_S1A.md").write_text(text, encoding="utf-8")
    u = dict(urteil="ok" if math.isfinite(d[best]) else "halt_daten", K=K_wahl if math.isfinite(d[best]) else None, d={str(a): b for a, b in d.items()}, kurz=f"K = {K_wahl}", zeile=dict(K=K_wahl),
             zeit=jetzt())
    (su.ordner / "urteil.json").write_text(json.dumps(u, indent=1, default=str))
    protokoll(k, "s1a", f"K nach der Regel gewählt: bestes K = {best} (d = {d[best]:.3f}), K = 3 (d = {K3:.3f}) → K = "
              f"{K_wahl}. Begründung: Regel aus PAKET_PLAN.md S1a, unverändert angewendet.")
    return u


# ---------------------------------------------------------------------------------------------------------------------
# S1b Arme auf Tab. 2
VERF_S1B = ([f"dx-{a}-muster" for a in ("L", "B", "SB", "R")] + [f"dx-{a}-stern" for a in ("L", "B", "SB")]
            + ["lbc", "bbc", "ef"])


def s1b_anlegen(k: Konf, K: int) -> Suite:
    su = Suite(k.basis / "s1b")
    for saat in k.s1_saaten:
        for kl in k.klassen:
            inst, pfad = su.instanz(kl, saat, K)
            for v in VERF_S1B:
                su.auftrag(saat, inst.name, pfad, v, k.s1b_zeit)
    return su


def _optimum(E: dict, name: str, verf: list[str], zeit: float) -> float | None:
    """Bezugsoptimum: EF bei Status 2, sonst kleinster ObjVal eines gelösten Arms."""
    e = E.get((name, "ef"))
    if geloest(e, zeit):
        return float(e["ObjVal"])
    w = [float(E[name, v]["ObjVal"]) for v in verf if geloest(E.get((name, v)), zeit)]
    return min(w) if w else None


def pruefe_optima(E: dict, namen: list[str], verf: list[str], zeit: float) -> list[str]:
    """Gültigkeit: jeder gelöste Arm trifft das Bezugsoptimum auf 0,01 % (sonst Fehler im Verfahren → Halt)."""
    fehler = []
    for n in namen:
        ref = _optimum(E, n, verf, zeit)
        if ref is None:
            continue
        for v in verf:
            e = E.get((n, v))
            if geloest(e, zeit) and abs(float(e["ObjVal"]) - ref) > GAP * max(abs(ref), 1) + 1e-6:
                fehler.append(f"{n} {v}: {float(e['ObjVal']):.4f} statt {ref:.4f}")
    return fehler


def s1b_auswerten(k: Konf, K: int) -> dict:
    su = Suite(k.basis / "s1b")
    E = su.laden()
    Z = k.s1b_zeit

    def zelle(kl, v):
        es = [E.get((iname(kl, K, s), v)) for s in k.s1_saaten]
        da = [e for e in es if e]
        if not da:
            return None
        return dict(t=sgm(zeit_von(e, Z) for e in da), kn=float(np.median([float(e.get("Nodes", 0)) for e in da])),
                    ok=sum(geloest(e, Z) for e in da), n=len(da),
                    lu=float(np.median([min(luecke(e), 1e4) for e in da])))

    namen = [iname(kl, K, s) for kl in k.klassen for s in k.s1_saaten]
    fehler = pruefe_optima(E, namen, VERF_S1B, Z)
    out = [f"# S1b: Arme auf den Klassen von Tab. 2 (K = {K})", "",
           f"Saaten {k.s1_saaten[0]}–{k.s1_saaten[-1]}, Grenze {Z:.0f} s, 1 Thread. Zelle: SGM der Zeit (Shift 10 s, "
           "nicht gelöst = Grenze) / Median Knoten / gelöst von n. Lücke = Median (UB − LB)/|LB| in %.", ""]
    kopf = "| Klasse | " + " | ".join(VERF_S1B) + " |"
    out += [kopf, "|---|" + "---|" * len(VERF_S1B)]
    C = {}
    for kl in k.klassen:
        z = []
        for v in VERF_S1B:
            c = zelle(kl, v)
            C[kl, v] = c
            z.append("–" if c is None else f"{c['t']:.1f} / {c['kn']:.0f} / {c['ok']}/{c['n']}")
        out.append(f"| {klname(kl)} | " + " | ".join(z) + " |")
    out += ["", "Deng & Xie, Tab. 2 (je eine Instanz; Zeit / Knoten / Lücke %):", "",
            "| Klasse | Optimum | L | B | SB | R |", "|---|---|---|---|---|---|"]
    for kl in k.klassen:
        opt, arme = TAB2[kl]
        out.append(f"| {klname(kl)} | {opt} | " + " | ".join(f"{arme[a][0]} / {arme[a][1]} / {arme[a][2]}"
                                                            for a in ("L", "B", "SB", "R")) + " |")
    # Regel Muster
    a_ok, a_n = 0, 0
    for kl in k.klassen:
        cr, cl, cb = C.get((kl, "dx-R-muster")), C.get((kl, "dx-L-muster")), C.get((kl, "dx-B-muster"))
        if cr and cl and cb:
            a_n += 1
            a_ok += int(cr["t"] < cl["t"] and cr["t"] < cb["t"])
    b_anteile = {}
    for kl in [c for c in k.klassen if c[1] == 10]:
        es = [E.get((iname(kl, K, s), "dx-R-muster")) for s in k.s1_saaten]
        es = [e for e in es if e]
        if es:
            b_anteile[kl] = float(np.mean([geloest(e, Z) and float(e["Nodes"]) <= 25 for e in es]))
    quot = []
    for n in namen:
        er, es_ = E.get((n, "dx-R-muster")), E.get((n, "dx-SB-muster"))
        if er and es_:
            quot.append((float(er["Nodes"]) + 1) / (float(es_["Nodes"]) + 1))
    gq = float(np.exp(np.mean(np.log(quot)))) if quot else float("nan")
    a = a_n > 0 and a_ok >= math.ceil(0.75 * a_n)          # 6 von 8 bei allen Klassen
    b = bool(b_anteile) and all(v >= 0.2 for v in b_anteile.values())
    c = 1 / 3 <= gq <= 3
    out += ["", "## Regel Muster (vorab, PAKET_PLAN.md S1)", "",
            f"- (a) R schneller als L und B: {a_ok}/{a_n} Klassen (nötig ≥ {math.ceil(0.75 * a_n)}) → "
            f"{'erfüllt' if a else 'nicht erfüllt'}",
            "- (b) Anteil der Saaten, in denen R mit ≤ 25 Knoten schließt, je Klasse mit |J_B| = 10 (nötig ≥ 20 %): "
            + ", ".join(f"{klname(kl)} {100 * v:.0f} %" for kl, v in b_anteile.items())
            + f" → {'erfüllt' if b else 'nicht erfüllt'}",
            f"- (c) geom. Mittel (Knoten R + 1)/(Knoten SB + 1): {gq:.2f} (nötig in [1/3, 3]) → "
            f"{'erfüllt' if c else 'nicht erfüllt'}",
            f"- **Muster {'getroffen' if a and b and c else 'nicht getroffen'}**"]
    # beschreibend: angeglichene Teilmenge (Optimum ≤ 15 % vom Tab.-2-Wert)
    out += ["", "## Beschreibend: angeglichene Instanzen (Optimum höchstens 15 % vom Tab.-2-Wert)", "",
            "| Klasse | Saaten | R Median Knoten | SB Median Knoten | L Median Knoten |", "|---|---|---|---|---|"]
    for kl in k.klassen:
        sel = []
        for s in k.s1_saaten:
            n = iname(kl, K, s)
            ref = _optimum(E, n, VERF_S1B, Z)
            if ref is not None and abs(ref / TAB2[kl][0] - 1) <= 0.15:
                sel.append(n)
        med = lambda v: (f"{np.median([float(E[n, v]['Nodes']) for n in sel if (n, v) in E]):.0f}"
                         if any((n, v) in E for n in sel) else "–")
        out.append(f"| {klname(kl)} | {len(sel)} | {med('dx-R-muster')} | {med('dx-SB-muster')} | "
                   f"{med('dx-L-muster')} |")
    # Kontext für das Gate auf den Größen von Deng & Xie
    out += ["", "## Kontext Gate: RLS, BBC und erweiterte Form auf den Tab.-2-Klassen", "",
            "| Klasse | RLS / BBC | RLS / EF |", "|---|---|---|"]
    for kl in k.klassen:
        r, bb, ef = C.get((kl, "lbc")), C.get((kl, "bbc")), C.get((kl, "ef"))
        if r and bb and ef:
            out.append(f"| {klname(kl)} | {(r['t'] + SHIFT) / (bb['t'] + SHIFT):.2f} | "
                       f"{(r['t'] + SHIFT) / (ef['t'] + SHIFT):.2f} |")
    if fehler:
        out += ["", "## FEHLER: gelöste Arme mit abweichendem Optimum", ""] + [f"- {f}" for f in fehler[:50]]
    text = "\n".join(out) + "\n"
    (su.ordner / "ERGEBNIS_S1B.md").write_text(text, encoding="utf-8")
    vollstaendig = all((n, v) in E for n in namen for v in VERF_S1B)
    muster = ("getroffen" if a and b and c else "nicht_getroffen") if vollstaendig else "unvollstaendig"
    if not vollstaendig:
        with (su.ordner / "ERGEBNIS_S1B.md").open("a", encoding="utf-8") as bericht:
            bericht.write("\nTeilbericht. Das Replikationsmuster bleibt wegen fehlender Aufträge offen.\n")
    urteil = "halt_fehler" if fehler else "ok"
    u = dict(urteil=urteil, muster=muster, a=a_ok, a_n=a_n, b=b_anteile and {klname(x): y for x, y in b_anteile.items()},
             c=gq, fehler=fehler[:50],
             kurz=(f"{len(fehler)} abweichende Optima" if fehler else f"Muster {muster.replace('_', ' ')}"),
             zeile=dict(K=K, muster=muster), zeit=jetzt())
    (su.ordner / "urteil.json").write_text(json.dumps(u, indent=1, default=str))
    protokoll(k, "s1b", f"Regel Muster angewendet: (a) {a_ok}/{a_n}, (b) {b_anteile and {klname(x): round(y, 2) for x, y in b_anteile.items()}}, "
              f"(c) {gq:.2f} → {muster}. Kein Halt wegen des Musters (R ist Nebenbezug, im Hauptlauf aus)."
              + (f"\nHALT: {len(fehler)} gelöste Aufträge mit abweichendem Optimum (Gültigkeit), siehe ERGEBNIS_S1B.md."
                 if fehler else ""))
    return u


# ---------------------------------------------------------------------------------------------------------------------
# S1G Größenwahl und Gate
VERF_S1G = ["lbc", "bbc", "ef", "dx-L-muster", "dx-SB-muster"]


def s1g_anlegen(k: Konf, K: int) -> Suite:
    su = Suite(k.basis / "s1g")
    for saat in k.s1g_saaten:
        for kl in k.g_klassen:
            inst, pfad = su.instanz(kl, saat, K)
            for v in VERF_S1G:
                su.auftrag(saat, inst.name, pfad, v, k.s1g_zeit)
    return su


def s1g_auswerten(k: Konf, K: int) -> dict:
    su = Suite(k.basis / "s1g")
    E = su.laden()
    Z = k.s1g_zeit
    namen = [iname(kl, K, s) for kl in k.g_klassen for s in k.s1g_saaten]
    fehler = pruefe_optima(E, namen, VERF_S1G, Z)
    out = [f"# S1G: Größenwahl und Gate G-SMRCSP (K = {K})", "",
           f"Kandidaten {', '.join(klname(kl) for kl in k.g_klassen)} (|J|/|J_B|/T/N), Saaten "
           f"{k.s1g_saaten[0]}–{k.s1g_saaten[-1]}, Grenze {Z:.0f} s.", "",
           "| Klasse | " + " | ".join(f"{v}: SGM / Median / gelöst" for v in VERF_S1G) + " |",
           "|---|" + "---|" * len(VERF_S1G)]
    med_rls, T, quote_rls = {}, {}, {}
    for kl in k.g_klassen:
        z = []
        for v in VERF_S1G:
            es = [E.get((iname(kl, K, s), v)) for s in k.s1g_saaten]
            es = [e for e in es if e]
            if len(es) != len(k.s1g_saaten):
                z.append("– (unvollständig)")
                continue
            ts = [zeit_von(e, Z) for e in es]
            T[kl, v] = sgm(ts)
            if v == "lbc":
                med_rls[kl] = float(np.median(ts))
                quote_rls[kl] = float(np.mean([geloest(e, Z) for e in es]))
            z.append(f"{sgm(ts):.1f} / {np.median(ts):.1f} / {sum(geloest(e, Z) for e in es)}/{len(es)}")
        out.append(f"| {klname(kl)} | " + " | ".join(z) + " |")
    # Band nur mit gelöstem Median: RLS löst mindestens die Hälfte der Saaten (sonst ist der Median zensiert)
    loest = [kl for kl in k.g_klassen if kl in med_rls and quote_rls[kl] >= 0.5]
    im_band = [kl for kl in loest if 300 <= med_rls[kl] <= 3000]
    if im_band:
        wahl, grund = im_band[0], "erste Klasse der Liste mit Median der RLS-Zeit in [300, 3000] s"
    elif loest:
        abst = {kl: min(abs(math.log(max(med_rls[kl], 1) / 300)), abs(math.log(max(med_rls[kl], 1) / 3000)))
                for kl in loest}
        wahl = min(abst, key=abst.get)
        grund = ("keine Klasse im Band: unter den Klassen, in denen RLS mindestens die Hälfte löst, der Median am "
                 "nächsten am Band (log-Abstand)")
    elif med_rls:
        wahl, grund = None, "RLS löst in keiner Klasse mindestens die Hälfte der Saaten"
    else:
        wahl, grund = None, "keine RLS-Ergebnisse"
    out += ["", f"- Größe: **{klname(wahl) if wahl else '–'}** ({grund})"]
    gate, q_bbc, q_ef = "halt_daten", float("nan"), float("nan")
    if wahl and (wahl, "lbc") in T and (wahl, "bbc") in T and (wahl, "ef") in T:
        q_bbc = (T[wahl, "lbc"] + SHIFT) / (T[wahl, "bbc"] + SHIFT)
        q_ef = (T[wahl, "lbc"] + SHIFT) / (T[wahl, "ef"] + SHIFT)
        if q_bbc > 0.5:
            gate = "halt_bbc"
        elif q_ef > 0.8:
            gate = "halt_ef"
        else:
            gate = "bestanden"
    out += [f"- Gate: RLS/BBC = {q_bbc:.3f} (nötig ≤ 0,5), RLS/EF = {q_ef:.3f} (nötig ≤ 0,8) → **{gate}**"]
    if fehler:
        out += ["", "## FEHLER: gelöste Arme mit abweichendem Optimum", ""] + [f"- {f}" for f in fehler[:50]]
        gate = "halt_fehler"
    text = "\n".join(out) + "\n"
    (su.ordner / "ERGEBNIS_S1G.md").write_text(text, encoding="utf-8")
    urteil = "ok" if gate == "bestanden" else gate
    u = dict(urteil=urteil, klasse=list(wahl) if wahl else None, gate=gate, rls_bbc=q_bbc, rls_ef=q_ef,
             median_rls={klname(a): b for a, b in med_rls.items()}, fehler=fehler[:50],
             kurz=f"Klasse {klname(wahl) if wahl else '–'}, Gate {gate}", zeile=dict(klasse=klname(wahl) if wahl else "-",
                                                                                     gate=gate), zeit=jetzt())
    (su.ordner / "urteil.json").write_text(json.dumps(u, indent=1, default=str))
    protokoll(k, "s1g", f"Größe nach der Regel: {klname(wahl) if wahl else '–'} ({grund}). Gate: RLS/BBC {q_bbc:.3f}, "
              f"RLS/EF {q_ef:.3f} → {gate}." + ("" if gate == "bestanden" else " HALT laut Entscheidungstabelle."))
    return u


# ---------------------------------------------------------------------------------------------------------------------
# S2 Eichung RLS
def s2_anlegen(k: Konf, kl, K: int, zusatz: bool = False) -> Suite:
    su = Suite(k.basis / "s2")
    for saat in k.s2_saaten + (k.s2_zusatz if zusatz else []):
        inst, pfad = su.instanz(kl, saat, K)
        for v in RLS_KANDIDATEN + ["ef"]:
            su.auftrag(saat, inst.name, pfad, v, k.s2_zeit)
    return su


def s2_auswerten(k: Konf, kl, K: int, zusatz: bool) -> dict:
    su = Suite(k.basis / "s2")
    E = su.laden()
    Z = k.s2_zeit
    saaten = k.s2_saaten + (k.s2_zusatz if zusatz else [])
    # nur Instanzen, auf denen alle Kandidaten fertig sind (Budgetende darf keinen Kandidaten einseitig zensieren)
    namen = [iname(kl, K, s) for s in saaten if all((iname(kl, K, s), v) in E for v in RLS_KANDIDATEN)]
    if len(namen) != len(saaten):
        return dict(urteil="halt_daten", kurz=f"S2: {len(namen)}/{len(saaten)} vollständige Paare",
                    zeile=dict(paare=f"{len(namen)}/{len(saaten)}"), zeit=jetzt())
    fehler = pruefe_optima(E, namen, RLS_KANDIDATEN + ["ef"], Z)
    zeiten = {v: [zeit_von(E.get((n, v)), Z) for n in namen] for v in RLS_KANDIDATEN}
    M = {v: sgm(t) for v, t in zeiten.items()}
    std = "lbc"
    besser = {}
    for v in RLS_KANDIDATEN[1:]:
        siege = sum(a < b for a, b in zip(zeiten[v], zeiten[std]))
        besser[v] = ((M[v] + SHIFT) / (M[std] + SHIFT), siege)
    kand = [v for v, (q, sg) in besser.items() if q < 0.9 and sg >= math.ceil(len(namen) * 8 / 12)]
    wahl = min(kand, key=lambda v: M[v]) if kand else std
    sortiert = sorted(M, key=M.get)
    knapp = len(sortiert) > 1 and (M[sortiert[1]] + SHIFT) / (M[sortiert[0]] + SHIFT) <= 1.03
    out = [f"# S2: Eichung RLS auf Entwicklungsinstanzen ({klname(kl)}, K = {K})", "",
           f"Saaten {saaten[0]}–{saaten[-1]} ({len(namen)} Instanzen), Grenze {Z:.0f} s. Maß: Gesamtzeit RLS (eigener "
           "Frühabbruch, dann B&C) bis zum Optimum, SGM mit Shift 10 s; nicht gelöst = Grenze.", "",
           "| Kandidat | SGM s | / C&L-Standard | schneller als Standard | gelöst |", "|---|---|---|---|---|"]
    for v in RLS_KANDIDATEN:
        q, sg = besser.get(v, (1.0, 0))
        out.append(f"| {v} | {M[v]:.1f} | {q:.3f} | {sg}/{len(namen)} | "
                   f"{sum(geloest(E.get((n, v)), Z) for n in namen)}/{len(namen)} |")
    out += ["", f"- Regel: Standard bleibt, solange kein Kandidat das Maß um mehr als 10 % senkt und dabei auf "
            f"mindestens 8 von 12 Instanzen schneller ist → **{wahl}**"]
    if knapp and not zusatz:
        out.append("- Die zwei besten liegen innerhalb von 3 %: Zusatzrunde mit 12 weiteren Entwicklungsinstanzen.")
    if fehler:
        out += ["", "## FEHLER: Optimum weicht von der EF bzw. dem Bestwert ab", ""] + [f"- {f}" for f in fehler[:50]]
    text = "\n".join(out) + "\n"
    (su.ordner / "ERGEBNIS_S2.md").write_text(text, encoding="utf-8")
    urteil = "halt_fehler" if fehler else ("zusatz" if knapp and not zusatz else "ok")
    u = dict(urteil=urteil, rls=wahl, sgm=M, zusatz=zusatz, fehler=fehler[:50],
             kurz=(f"{len(fehler)} abweichende Optima" if fehler else f"RLS = {wahl}"), zeile=dict(rls=wahl),
             zeit=jetzt())
    (su.ordner / "urteil.json").write_text(json.dumps(u, indent=1, default=str))
    protokoll(k, "s2", f"RLS-Kandidaten nach der Regel bewertet ({len(namen)} Instanzen): "
              + ", ".join(f"{v} {M[v]:.1f} s" for v in RLS_KANDIDATEN) + f" → {wahl}."
              + (" Zusatzrunde (zwei Kandidaten innerhalb 3 %)." if urteil == "zusatz" else "")
              + (f" HALT: {len(fehler)} abweichende Optima." if fehler else ""))
    return u


# ---------------------------------------------------------------------------------------------------------------------
# Ablauf
def _parallel(k: Konf, arg: int | None) -> int:
    if arg:
        return arg
    u = stand_laden(k).get("s0")
    return int(u["parallel"]) if u and "parallel" in u else 4


def stufe(name: str, k: Konf, parallel: int | None, nur_auswerten: bool = False) -> dict:
    st = stand_laden(k)
    vor = STUFEN[:STUFEN.index(name)]
    for v in vor:
        erlaubt = ("ok", "halt_ef", "halt_bbc") if (k.ohne_gate and k.rauch and v == "s1g") else ("ok",)
        if v not in st or st[v]["urteil"] not in erlaubt:
            raise SystemExit(f"Stufe {name.upper()} braucht {v.upper()} mit Urteil ok (Stand: "
                             f"{st.get(v, {}).get('urteil', 'offen')}).")
    P = _parallel(k, parallel)
    if name == "s0":
        u = s0(k, parallel_max=parallel or 56)
    elif name == "s1a":
        su = s1a_anlegen(k)
        if not nur_auswerten:
            su.ausfuehren(P, k.budget_h["s1a"])
        u = s1a_auswerten(k)
    elif name == "s1b":
        K = st["s1a"]["K"]
        su = s1b_anlegen(k, K)
        if not nur_auswerten:
            su.ausfuehren(P, k.budget_h["s1b"])
        u = s1b_auswerten(k, K)
    elif name == "s1g":
        K = st["s1a"]["K"]
        su = s1g_anlegen(k, K)
        if not nur_auswerten:
            su.ausfuehren(P, k.budget_h["s1g"])
        u = s1g_auswerten(k, K)
    elif name == "s2":
        K, kl = st["s1a"]["K"], tuple(st["s1g"]["klasse"])
        t0 = time.time()
        su = s2_anlegen(k, kl, K)
        if not nur_auswerten:
            su.ausfuehren(P, k.budget_h["s2"])
        u = s2_auswerten(k, kl, K, zusatz=False)
        if u["urteil"] == "zusatz":
            su = s2_anlegen(k, kl, K, zusatz=True)
            rest = k.budget_h["s2"] - (time.time() - t0) / 3600
            if not nur_auswerten and rest > 0:
                su.ausfuehren(P, rest)
            u = s2_auswerten(k, kl, K, zusatz=True)
    else:
        raise SystemExit(f"unbekannte Stufe {name}")
    n, f, fe = Suite(k.basis / name).zaehlen() if name != "s0" else (0, 0, 0)
    u["auftraege"] = dict(angelegt=n, fertig=f, fehler=fe)
    if n and fe / n > 0.02:
        u.update(urteil="halt_fehler", kurz=f"{fe}/{n} Aufträge mit Fehler", zeile=dict(fehler=fe))
    if n:
        (k.basis / name / "urteil.json").write_text(json.dumps(u, indent=1, default=str), encoding="utf-8")
    if fe:
        protokoll(k, name, f"{fe} Aufträge mit Fehler (status ok = false); siehe jobs/*/stdout.log.")
    stand_setzen(k, name, u)
    urteil_ausgeben(name, u)
    return u


def alle(k: Konf, parallel: int | None) -> None:
    for s in STUFEN:
        st = stand_laden(k)
        if s in st and (st[s]["urteil"] == "ok" or (k.ohne_gate and k.rauch and s == "s1g"
                                                  and st[s]["urteil"] in ("halt_ef", "halt_bbc"))):
            continue
        u = stufe(s, k, parallel)
        if u["urteil"] != "ok" and not (k.ohne_gate and k.rauch and s == "s1g" and u["urteil"] in ("halt_ef",
                                                                                                    "halt_bbc")):
            break
    print(stand_md(k), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("befehl", choices=["alle", "stand", "auswerten"] + STUFEN)
    ap.add_argument("stufe", nargs="?")
    ap.add_argument("--parallel", type=int)
    ap.add_argument("--rauch", action="store_true")
    ap.add_argument("--ohne-gate", action="store_true", help="nur mit --rauch: S2 auch nach einem Gate-Halt")
    a = ap.parse_args()
    k = konfiguration(a.rauch)
    k.ohne_gate = a.ohne_gate and a.rauch
    k.basis.mkdir(parents=True, exist_ok=True)
    if a.befehl == "alle":
        alle(k, a.parallel)
    elif a.befehl == "stand":
        print(stand_md(k))
    elif a.befehl == "auswerten":
        stufe(a.stufe, k, a.parallel, nur_auswerten=True)
    else:
        stufe(a.befehl, k, a.parallel)


if __name__ == "__main__":
    sys.path.insert(0, str(WURZEL))
    main()
