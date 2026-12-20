"""Konfiguration, numerische Regeln, Deadlines, Status und Ergebnisausgabe (S6, S7).

Dieses Modul enthält keine Optimierung. Alle anderen Module beziehen ihre
Toleranzen, Profile und Protokollierung von hier, damit jede Zahl genau einmal
festgelegt ist (Spezifikation B6.4, B6.5, B6.7, B7.5).
"""
from __future__ import annotations

import json
import math
import os
try:                       # Unix; unter Windows (WS08) fehlt das Modul
    import resource
except ImportError:
    resource = None
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

INF = math.inf

# ---------------------------------------------------------------------------
# Numerische Regeln (B6.5). Beträge in Zielfunktionseinheiten.
# ---------------------------------------------------------------------------
FEASIBILITY_TOL = 1e-8
OPTIMALITY_TOL = 1e-8
INT_FEAS_TOL = 1e-8


def eps_cut(a: float, b: float) -> float:
    """Separationstoleranz: Cut wird eingefügt, wenn a - b > eps_cut(a, b)."""
    return 1e-6 + 1e-9 * max(1.0, abs(a), abs(b))


def eps_val(a: float, b: float) -> float:
    """Primal-duale Wertkonsistenz und LB<=UB-Prüfung."""
    return 1e-7 + 1e-9 * max(1.0, abs(a), abs(b))


def lb_improved(old: float, new: float) -> bool:
    """Äußere Verbesserung der Master-Schranke (Stagnationszähler, B4.5)."""
    if not math.isfinite(old):
        return math.isfinite(new)
    return new - old > 1e-7 + 1e-8 * max(1.0, abs(old))


def inner_improved(old: float, new: float, gamma: float = 1e-3) -> bool:
    """Innere Cut-Anhebung zwischen aufeinanderfolgenden l_t (B5.4/B6.5)."""
    return new - old > 1e-7 + gamma * max(1.0, abs(old))


def global_gap(lb: float, ub: float) -> float:
    """Globale Gap nach B6.5; unendlich ohne endliche Schranken.

    Eine Verletzung LB > UB jenseits eps_val ist ein Korrektheitsfehler und
    wird nicht durch abs() versteckt.
    """
    if not (math.isfinite(lb) and math.isfinite(ub)):
        return INF
    if lb > ub + eps_val(lb, ub):
        raise BoundError(f"LB {lb!r} > UB {ub!r} jenseits der Toleranz")
    return max(0.0, ub - lb) / max(1.0, abs(ub))


def gap_reached(lb: float, ub: float, target: float) -> bool:
    """[K] Ziel-Gap erreicht. Die absolute Zusatztoleranz eps_cut deckt die
    Separationstoleranz der theta-Werte ab; sonst wäre Ziel 0 (Profil
    `correctness`) numerisch unerreichbar."""
    g = global_gap(lb, ub)
    if not math.isfinite(g):
        return False
    return g <= target or max(0.0, ub - lb) <= eps_cut(lb, ub)


class BoundError(RuntimeError):
    """Globale LB liegt über einer geprüften UB (Korrektheitsfehler, B6.3)."""


# ---------------------------------------------------------------------------
# Ausgänge eines Laufs (B6.4). `license_error` und `infeasible_data` sind
# zusätzliche, ausdrücklich unterscheidbare Umgebungs-/Datenausgänge (B2.4, B6.7).
# ---------------------------------------------------------------------------
class Status:
    INFEASIBLE = "infeasible"
    INFEASIBLE_DATA = "infeasible_data"
    UNBOUNDED = "unbounded"
    TIME_LIMIT = "time_limit"
    MEMORY_LIMIT = "memory_limit"
    NUMERICAL_FAILURE = "numerical_failure"
    LICENSE_ERROR = "license_error"
    COMPLETED_ROOT = "completed_root"
    GAP_REACHED = "gap_reached"


class RunAbort(Exception):
    """Kontrollierter Abbruch mit einem Status aus `Status`."""

    def __init__(self, status: str, message: str):
        super().__init__(message)
        self.status = status


# ---------------------------------------------------------------------------
# Profile (B6.7, B7.5). Methoden- und Ressourcenprofil sind getrennte Felder.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class MethodProfile:
    name: str
    e1_fixing: bool
    e2_pool: bool
    e3_inner_gap: bool


METHOD_PROFILES = {
    "core": MethodProfile("core", False, False, False),
    "bdd3_extensions": MethodProfile("bdd3_extensions", True, True, True),
}


@dataclass(frozen=True)
class ResourceProfile:
    name: str
    total_seconds: float
    root_seconds: float
    global_gap: float
    root_only: bool


RESOURCE_PROFILES = {
    "smoke_original": ResourceProfile("smoke_original", 600.0, 300.0, 0.01, False),
    "paper_root": ResourceProfile("paper_root", 3600.0, 3600.0, 0.01, True),
    "root_2h": ResourceProfile("root_2h", 7200.0, 7200.0, 0.01, True),       # Kontrolle: Zeit als Engpass?
    "paper_full": ResourceProfile("paper_full", 36000.0, 18000.0, 0.01, False),
    "correctness": ResourceProfile("correctness", 60.0, 60.0, 0.0, False),
    # Datenregel (Ablaufplan, Feste Regeln; P0.5 Konvention 8): Bahnen ohne Zeitlimit bis 1-%-Lücke oder Stagnation,
    # Sicherheitsgrenze 6 h (wird sie erreicht, steht end_reason "root_budget" im Ergebnis und wird berichtet)
    "daten": ResourceProfile("daten", 21600.0, 21600.0, 0.01, True),
}

# Wirte in BDD3 (Ablaufplan, Grundansatz 2): je Wirt die Abweichung der Konfiguration von PROX pur.
WIRTE = {
    "pur": {},                          # Originalverfahren, lambda_ref = lambda_hat
    "warmstart": {"start": "vorige"},   # lambda_ref = Steigung des zuletzt gewählten Cuts des Szenarios
    "allecuts": {"alle_cuts": True},    # alle am Masterpunkt verletzten Suchcuts einfügen
}


# Paper-Varianten als Präfix der Wurzelphasen [K15]: BD = LP-Cuts, BDD1 = + SB-Cuts,
# BDD3 = + Lagrange-Cuts. Läufe sind deterministisch, ein BDD3-Lauf enthält daher
# BD und BDD1 exakt als Zwischenstände.
VARIANTS = {"BD": ("LP",), "BDD1": ("LP", "SB"), "BDD3": ("LP", "SB", "LAGRANGE")}


@dataclass(frozen=True)
class Config:
    """Vollständige Laufkonfiguration. Paperparameter nach Abschnitt 8.1."""

    method: MethodProfile = METHOD_PROFILES["core"]
    resources: ResourceProfile = RESOURCE_PROFILES["correctness"]
    root_only: bool = False
    variante: str = "BDD3"          # welche Wurzelphasen laufen (VARIANTS) [K15]
    # S5: Multiplikatorsuche
    kappa: int = 10                 # höchstens zehn PROX-Updates nach dem SB-Start
    gamma: float = 1e-3             # 0,1 % innere Mindestanhebung
    delta0: float = 1e-3            # delta_t = delta0 / (t + 1); Paper 1e-2, hier an Kostenskala angepasst [K12]
    # S4: äußere Phasen
    stagnation: int = 3
    max_iterationen: int | None = None   # höchstens so viele Iterationen je Wurzelphase (None = unbegrenzt) [K17]
    # S7: Erweiterungen
    e1_eps: float = 0.01
    e1_upsilon: float = 100.0
    e2_tau: int = 3
    e3_mip_gap: float = 0.005
    # Solverumgebung (B6.5, B6.7)
    threads: int = 1
    seed: int = 0
    soft_mem_gb: float = 2.0
    # Gurobi-Protokoll der Szenario-Solves (sehr groß; Solve-Resultate stehen
    # ohnehin in iterations.jsonl). Masterprotokoll wird immer geschrieben.
    sub_solver_log: bool = False
    # [K18] Ankerdateien anker/*.npz (Netzdaten, ~50 MB je Wurzelstunde); aus im CFL-S-Paket (BDD3/CFLS), Lauf bitgleich
    erfassung: bool = True
    # Experiment Netz-Start: Pfad zu modell_numpy.npz (netz_prototyp/anchor/exportieren.py); None = Kern
    netz: str | None = None
    # P0.5 Schritt 7: Komitee aus drei Netzdateien (netz_numpy); Mittel der lambda als erster Schritt der Suche
    komitee: tuple | None = None
    netz_pur: bool = False          # nur ein MILP je Cut bei lambda_NN, ohne SB-Solve und PROX
    # Experiment Startregel in Phase 3 statt Netz (erster Schritt nach dem SB-Solve, danach PROX wie beim Netz):
    #   "subgradient"  lambda^1 = lambda_hat + m * Q/n * start_c * (y - z_SB)   (m = gebrochene Koordinaten)
    #   "vorige"       lambda^1 = Steigung des am vorigen Lagrange-Anker für dieses Szenario gewählten Cuts
    #   "gedaechtnis"  lambda^1 = Steigung des am Anker höchsten bisherigen Cuts des Szenarios (alle Mastercuts
    #                  des Szenarios und der zuletzt gewählte Cut; Bewertung ohne MILP) (Ablaufplan P1.2)
    #   "mittel"       lambda^1 = Mittel der an diesem Anker schon gewählten Steigungen der vorher bearbeiteten
    #                  Szenarien, angelehnt an Luo & Gao 2024; erstes Szenario wie PROX pur (P1.4)
    start: str | None = None
    start_c: float = 0.0
    # P1.3: PROX-Suche auf den Spann von lambda_hat und den spann-1 jüngsten klassischen (LP-)Cuts des Szenarios
    # beschränkt, angelehnt an Chen & Luedtke 2022 (Rstr1, K = 20); 0 = aus
    spann: int = 0
    # P1.5: alle am Masterpunkt verletzten Kandidaten der Suche einfügen, nicht nur den besten
    alle_cuts: bool = False

    def __post_init__(self):
        if self.variante not in VARIANTS:
            raise ValueError(f"unbekannte Variante {self.variante!r}, erlaubt: {sorted(VARIANTS)}")

    @property
    def is_root_only(self) -> bool:
        return self.root_only or self.resources.root_only

    def describe(self) -> dict:
        d = asdict(self)
        d["root_only_effective"] = self.is_root_only
        return d

    @staticmethod
    def build(method: str = "core", resources: str = "correctness", root_only: bool = False,
              e1: bool | None = None, e2: bool | None = None, e3: bool | None = None,
              **overrides) -> "Config":
        """Profil wählen und einzelne Schalter gezielt überschreiben."""
        mp = METHOD_PROFILES[method]
        if e1 is not None or e2 is not None or e3 is not None:
            new = (mp.e1_fixing if e1 is None else e1, mp.e2_pool if e2 is None else e2,
                   mp.e3_inner_gap if e3 is None else e3)
            old = (mp.e1_fixing, mp.e2_pool, mp.e3_inner_gap)
            # abweichende Schalter im Namen sichtbar machen, z. B. "core+E2" oder "bdd3_extensions-E1"
            tag = "".join(f"{'+' if v else '-'}E{k + 1}" for k, (v, o) in enumerate(zip(new, old)) if v != o)
            mp = MethodProfile(name=mp.name + tag, e1_fixing=new[0], e2_pool=new[1], e3_inner_gap=new[2])
        rp = overrides.pop("resource_profile", None) or RESOURCE_PROFILES[resources]
        return Config(method=mp, resources=rp, root_only=root_only, **overrides)

    @staticmethod
    def from_dict(d: dict, **overrides) -> "Config":
        """Umkehrung von `describe` (Checkpoint [K17]); `overrides` ersetzt einzelne Felder."""
        d = {k: v for k, v in d.items() if k in Config.__dataclass_fields__}
        d["method"], d["resources"] = MethodProfile(**d["method"]), ResourceProfile(**d["resources"])
        if d.get("komitee") is not None:
            d["komitee"] = tuple(d["komitee"])
        return Config(**{**d, **overrides})


# ---------------------------------------------------------------------------
# Deadlines (B6.4): monotone Gesamtdeadline plus Wurzeldeadline.
# ---------------------------------------------------------------------------
class Deadline:
    def __init__(self, total_seconds: float, root_seconds: float, elapsed: float = 0.0):
        # elapsed: bereits verbrauchte Zeit eines fortgesetzten Laufs [K17]
        self.start = time.monotonic() - elapsed
        self.total_end = self.start + total_seconds
        self.root_end = self.start + min(root_seconds, total_seconds)

    def elapsed(self) -> float:
        return time.monotonic() - self.start

    def remaining(self, root: bool = False) -> float:
        end = self.root_end if root else self.total_end
        return max(0.0, end - time.monotonic())

    def expired(self, root: bool = False) -> bool:
        return self.remaining(root) <= 0.0


# ---------------------------------------------------------------------------
# Zähler und Messwerte (Abschnitt 8.3).
# ---------------------------------------------------------------------------
@dataclass
class Counters:
    lp_solves: int = 0
    feas_solves: int = 0
    milp_solves: int = 0
    prox_solves: int = 0
    master_solves: int = 0
    cuts: dict = field(default_factory=lambda: {"LP": 0, "FEAS": 0, "SB": 0, "LAGRANGE": 0})
    lazy_cuts: int = 0
    candidates_checked: int = 0
    e1_fixed_components: int = 0
    e2_pool_vectors: int = 0
    e2_evaluations: int = 0
    e2_ub_improvements: int = 0


def peak_rss_mib() -> float:
    """Prozessspeicherspitze; macOS liefert ru_maxrss in Bytes, Linux in KiB; Windows: PeakWorkingSetSize."""
    if resource is None:
        return _peak_rss_windows()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    factor = 1.0 if os.uname().sysname == "Darwin" else 1024.0
    return rss * factor / 2**20


def _peak_rss_windows() -> float:
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    try:
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        h = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return pmc.PeakWorkingSetSize / 2**20
    except Exception:
        pass
    return 0.0                 # unbekannt (summary.json verbietet NaN)


def finite_or_none(v: float | None):
    """JSON kennt kein Unendlich: nichtendliche Werte als None (= fehlend)."""
    if v is None or not math.isfinite(v):
        return None
    return float(v)


# ---------------------------------------------------------------------------
# Ergebnisdateien (B6.4): manifest.json, iterations.jsonl, summary.json.
# ---------------------------------------------------------------------------
class RunLog:
    """Schreibt einen Lauf in ein neues, eindeutiges Verzeichnis."""

    def __init__(self, base_dir: Path | str | None, run_name: str):
        self.dir = None
        self.clock = None     # [K18] P11: Callable der verstrichenen Laufzeit, gesetzt vom Solver
        if base_dir is None:  # Tests ohne Dateiausgabe
            self._events: list[dict] = []
            return
        stamp = time.strftime("%Y%m%d-%H%M%S")
        base = Path(base_dir)
        base.mkdir(parents=True, exist_ok=True)
        for k in range(1000):
            cand = base / f"{stamp}_{run_name}" if k == 0 else base / f"{stamp}_{run_name}_{k}"
            try:
                cand.mkdir()
                self.dir = cand
                break
            except FileExistsError:
                continue
        assert self.dir is not None
        self._events = []
        self._jsonl = open(self.dir / "iterations.jsonl", "a", encoding="utf-8")

    @property
    def events(self) -> list[dict]:
        return self._events

    def solver_log(self, name: str) -> str:
        return "" if self.dir is None else str(self.dir / f"gurobi_{name}.log")

    def event(self, event_type: str, /, **data) -> None:
        rec = {"event": event_type, **data}
        if self.clock is not None and "elapsed" not in rec:     # [K18] Zeitstempel an jedem Ereignis
            rec["elapsed"] = self.clock()
        if self.dir is None:      # nur ohne Datei im Speicher halten (Tests); sonst wächst der Lauf
            self._events.append(rec)
        else:
            self._jsonl.write(json.dumps(_clean(rec), default=_json_default, allow_nan=False) + "\n")
            self._jsonl.flush()

    def write_json(self, name: str, data: dict) -> None:
        """Atomares Ersetzen: erst temporär schreiben, dann umbenennen."""
        if self.dir is None:
            return
        tmp = self.dir / (name + ".tmp")
        tmp.write_text(json.dumps(_clean(data), indent=2, default=_json_default, allow_nan=False) + "\n",
                       encoding="utf-8")
        os.replace(tmp, self.dir / name)

    def close(self) -> None:
        if self.dir is not None:
            self._jsonl.close()


def _json_default(o):
    import numpy as np

    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return _clean(o.item())
    return str(o)


def _clean(o):
    """Nichtendliche Zahlen rekursiv durch None ersetzen (gültiges JSON)."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o
