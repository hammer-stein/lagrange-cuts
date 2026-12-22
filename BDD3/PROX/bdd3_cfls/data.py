"""Datenadapter, Instance, Manifest und Dateninvarianten (S1; B1.2–B1.4).

Ablauf für Originaldaten:
    Rohdatei lesen -> sieben JSON-Arrays strikt parsen -> Struktur von T/W/H prüfen
    -> Modellarrays f, u, c, r_raw, d = max(r_raw, 0), p = 1/250 bilden
    -> Invarianten prüfen -> unveränderliches `Instance`-Objekt + Manifest.

Die Rohdateien werden nie verändert. Die einzige Transformation ist die in B1.4
festgelegte positive Teilfunktion d = max(r, 0) und D_max = D_eff.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path

import numpy as np

PACKAGE_DIR = Path(__file__).resolve().parent
BDD3_DIR = PACKAGE_DIR.parent          # Verfahrensordner BDD3/PROX (daten/, ergebnisse/, datensatz/)
DATA_DIR = BDD3_DIR / "daten"
RAW_DIR = DATA_DIR / "bodur_original"
AUDIT_FILE = DATA_DIR / "datenaudit.json"
REFERENCE_FILE = DATA_DIR / "rationale_zertifikate.json"
SPEC_FILE = BDD3_DIR.parents[1] / "bdd3-cfls-spezifikation.md"

ARCHIVE_SHA256 = "122c06d84086ff726290fb4729e44e00ffce020a47e4701e1f473b9ef1a4e1f4"
ALL_INSTANCES = tuple(f"cap{g}{k}" for g in (10, 11, 12, 13) for k in (1, 2, 3, 4))
N_SCENARIOS = 250
POOL_SCENARIOS = 5000
N_BLOCKS = POOL_SCENARIOS // N_SCENARIOS          # 20 Blöcke zu 250 Archivzeilen
_BLOCK_NAME = re.compile(r"^(cap\d{3})(?:-b(\d+))?$")


def split_block(name: str) -> tuple[str, int]:
    """Instanzname mit Szenarioblock: 'cap101' -> ('cap101', 1), 'cap101-b3' -> ('cap101', 3).
    Block k (1-basiert) sind die Archivzeilen (k-1)*250 .. k*250-1; Block 1 ist die bisherige Instanz."""
    m = _BLOCK_NAME.match(name)
    if m is None or m.group(1) not in ALL_INSTANCES:
        raise DataError(f"unbekannte Instanz: {name}")
    block = int(m.group(2) or 1)
    if not 1 <= block <= N_BLOCKS or m.group(2) == "1":
        raise DataError(f"{name}: Block muss 2..{N_BLOCKS} sein (Block 1 heißt ohne Zusatz)")
    return m.group(1), block


def is_bodur(name: str) -> bool:
    """Originalinstanz, auch mit Szenarioblock (cap101, cap101-b2, ...)."""
    try:
        split_block(name)
        return True
    except DataError:
        return False
METHOD_SOURCE = "CIRRELT-2019-27 (Autorenpreprint, Juli 2019)"


class DataError(ValueError):
    """Datensatz verletzt Format oder Invarianten; nicht freigegeben."""


# ---------------------------------------------------------------------------
# Instance (B1.3): unveränderliche Modellarrays in fester Reihenfolge.
# c[i, j]: Standort vor Kunde.  d[s, j]: Szenario vor Kunde.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Instance:
    instance_id: str
    facility_ids: tuple
    customer_ids: tuple
    scenario_ids: tuple
    f: np.ndarray
    u: np.ndarray
    c: np.ndarray
    r_raw: np.ndarray
    d: np.ndarray
    p: np.ndarray
    D_raw: float
    D_max: float
    provenance: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.f)

    @property
    def m(self) -> int:
        return self.c.shape[1]

    @property
    def S(self) -> int:
        return len(self.p)

    @property
    def is_diagnostic(self) -> bool:
        return bool(self.provenance.get("diagnostic"))

    def model_hash(self) -> str:
        return model_fingerprint(self)


def _frozen(a, dtype=np.float64) -> np.ndarray:
    a = np.array(a, dtype=dtype, order="C", copy=True)
    a.flags.writeable = False
    return a


def make_instance(instance_id: str, f, u, c, r_raw, p=None, provenance: dict | None = None,
                  D_max: float | None = None) -> Instance:
    """Instance aus Arrays bilden (auch für synthetische Prüfbeispiele).

    d = max(r_raw, 0) und D_max = D_eff werden immer hier berechnet. Ein
    abweichendes D_max ist nur für ausdrücklich diagnostische Kopien erlaubt
    (siehe `diagnostic_without_total_capacity`).
    """
    f, u, c, r_raw = _frozen(f), _frozen(u), _frozen(c), _frozen(r_raw)
    if r_raw.ndim != 2 or c.ndim != 2:
        raise DataError("c und r_raw müssen zweidimensional sein")
    S = r_raw.shape[0]
    p = _frozen(np.full(S, 1.0 / S) if p is None else p)
    d = _frozen(np.maximum(r_raw, 0.0))
    D_eff = float(d.sum(axis=1).max())
    D_raw = float(r_raw.sum(axis=1).max())
    inst = Instance(
        instance_id=instance_id,
        facility_ids=tuple(range(len(f))),
        customer_ids=tuple(range(c.shape[1] if c.ndim == 2 else 0)),
        scenario_ids=tuple(range(S)),
        f=f, u=u, c=c, r_raw=r_raw, d=d, p=p,
        D_raw=D_raw,
        D_max=D_eff if D_max is None else float(D_max),
        provenance=dict(provenance or {}),
    )
    validate_instance(inst)
    return inst


def diagnostic_without_total_capacity(inst: Instance) -> Instance:
    """Nur für den isolierten FEAS-Test (Abschnitt 10.1): Gesamtkapazitätszeile
    neutralisiert (D_max = 0). Nie für Benchmarkläufe."""
    prov = dict(inst.provenance, diagnostic="no_total_capacity_row")
    return replace(inst, D_max=0.0, provenance=prov)


# ---------------------------------------------------------------------------
# Invarianten (B1.2) für die Modellarrays nach der Abbildung aus B1.4.
# ---------------------------------------------------------------------------
def validate_instance(inst: Instance) -> None:
    n, S = len(inst.f), len(inst.p)
    if n == 0 or inst.c.ndim != 2 or inst.c.shape[0] != n or inst.c.shape[1] == 0 or S == 0:
        raise DataError("Dimensionen nicht positiv oder inkonsistent")
    m = inst.c.shape[1]
    if inst.u.shape != (n,) or inst.r_raw.shape != (S, m) or inst.d.shape != (S, m):
        raise DataError("Arrayformen passen nicht zu n, m, S")
    for name in ("f", "u", "c", "r_raw", "d", "p"):
        if not np.all(np.isfinite(getattr(inst, name))):
            raise DataError(f"nichtendliche Werte in {name}")
    if len(set(inst.facility_ids)) != n or len(set(inst.customer_ids)) != m \
            or len(set(inst.scenario_ids)) != S:
        raise DataError("IDs nicht eindeutig")
    if np.any(inst.p <= 0) or abs(float(inst.p.sum()) - 1.0) > 1e-12:
        raise DataError("Wahrscheinlichkeiten müssen positiv sein und sich zu 1 summieren")
    if np.any(inst.d < 0) or np.any(inst.u < 0) or np.any(inst.f < 0) or np.any(inst.c < 0):
        raise DataError("negative Modellwerte in d, u, f oder c")
    if not np.array_equal(inst.d, np.maximum(inst.r_raw, 0.0)):
        raise DataError("d ist nicht die positive Teilfunktion von r_raw")
    D_eff = float(inst.d.sum(axis=1).max())
    if not inst.is_diagnostic and inst.D_max != D_eff:
        raise DataError("D_max muss D_eff entsprechen (B1.4)")
    if float(inst.u.sum()) < inst.D_max:
        # B2.3/B6.7: selbst all-open reicht nicht -> unzulässige Eingabe
        raise DataError("infeasible_data: Gesamtkapazität kleiner als D_max")


# ---------------------------------------------------------------------------
# Fingerabdruck (B1.4): IDs, Formen, Arrays (Float64, Little-Endian, C-Reihenfolge)
# und D_max; Metadaten separat eindeutig kodiert.
# ---------------------------------------------------------------------------
def model_fingerprint(inst: Instance) -> str:
    h = hashlib.sha256()
    meta = {
        "instance_id": inst.instance_id,
        "facility_ids": list(inst.facility_ids),
        "customer_ids": list(inst.customer_ids),
        "scenario_ids": list(inst.scenario_ids),
        "shapes": {k: list(getattr(inst, k).shape) for k in ("f", "u", "c", "d", "p")},
        "order": ["f", "u", "c", "d", "p", "D_max"],
        "demand_transform": "positive_part",
        "capacity_rhs": "effective_max" if not inst.is_diagnostic else inst.provenance["diagnostic"],
    }
    blob = json.dumps(meta, sort_keys=True, separators=(",", ":")).encode()
    h.update(len(blob).to_bytes(8, "little"))
    h.update(blob)
    for name in ("f", "u", "c", "d", "p"):
        h.update(np.ascontiguousarray(getattr(inst, name), dtype="<f8").tobytes())
    h.update(np.asarray([inst.D_max], dtype="<f8").tobytes())
    return h.hexdigest()


def array_sha256(a) -> str:
    """Wie im Datenaudit: SHA-256 der Float64-Little-Endian-Bytes."""
    return hashlib.sha256(np.ascontiguousarray(a, dtype="<f8").tobytes()).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# Bodur-Autorenformat (B1.3 Punkt 2): genau sieben JSON-Arrays
# f[n], c[n*m], T[m+n,n], W[m+n,n*m], H[5000,m+n], z-Obergrenzen[n], A[1,n].
# ---------------------------------------------------------------------------
def parse_seven_arrays(text: str, parse_float=float) -> list:
    """Strikter Parser: kein eval, keine Tokenreparatur, nur Leerraum dazwischen."""
    dec = json.JSONDecoder(parse_float=parse_float)
    pos, out = 0, []
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos == len(text):
            break
        if len(out) == 7:
            raise DataError("nach sieben Blöcken folgt weiterer Inhalt")
        try:
            value, pos = dec.raw_decode(text, pos)
        except json.JSONDecodeError as exc:
            raise DataError(f"ungültiger JSON-Block {len(out) + 1}: {exc}") from exc
        if not isinstance(value, list):
            raise DataError(f"Block {len(out) + 1} ist kein Array")
        out.append(value)
    if len(out) != 7:
        raise DataError(f"erwartet sieben Blöcke, gefunden {len(out)}")
    return out


def _check_bodur_structure(f, c, T, W, H, upper, A):
    n = len(f)
    if n == 0 or c.size % n:
        raise DataError("Länge von c ist kein Vielfaches von n")
    m = c.size // n
    if T.shape != (m + n, n) or W.shape != (m + n, n * m) or H.shape != (POOL_SCENARIOS, m + n):
        raise DataError(f"Blockformen unerwartet: T{T.shape} W{W.shape} H{H.shape}")
    if A.shape != (1, n) or upper.shape != (n,):
        raise DataError("A oder z-Obergrenzen haben falsche Form")
    u = A[0]
    T_exp = np.vstack([np.zeros((m, n)), np.diag(u)])
    W_exp = np.vstack([np.tile(np.eye(m), (1, n)), -np.kron(np.eye(n), np.ones((1, m)))])
    if not np.array_equal(T, T_exp):
        raise DataError("T entspricht nicht [0; diag(u)]")
    if not np.array_equal(W, W_exp):
        raise DataError("W entspricht nicht der Nachfrage-/Kapazitätsstruktur")
    if not np.all(upper == 1):
        raise DataError("obere z-Bounds sind nicht 1")
    if not np.all(H[:, m:] == 0):
        raise DataError("letzte n Komponenten von H sind nicht null")
    for name, arr in (("f", f), ("c", c), ("H", H), ("A", A)):
        if not np.all(np.isfinite(arr)):
            raise DataError(f"nichtendliche Werte in {name}")
    return n, m, u


def load_audit(path: Path = AUDIT_FILE) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {rec["instance"]: rec for rec in data["records"]}


def load_bodur(instance_id: str, raw_dir: Path = RAW_DIR, audit_file: Path | None = AUDIT_FILE,
               n_scenarios: int | None = None) -> tuple[Instance, dict]:
    """Originalinstanz laden, prüfen und mit Manifest zurückgeben.
    `instance_id` darf einen Szenarioblock tragen (cap101-b2, siehe split_block)."""
    base, block = split_block(instance_id)
    if n_scenarios is None:     # Miniaturlauf der Pipeline (P0.5 Schritt 9): BDD3_SZENARIEN = kleine Blockgröße
        n_scenarios = int(os.environ.get("BDD3_SZENARIEN", N_SCENARIOS))
    path = Path(raw_dir) / f"{base}.dat"
    raw_bytes = path.read_bytes()
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    audit = load_audit(audit_file)[base] if audit_file else None
    if audit and audit["raw_sha256"] != raw_sha:
        raise DataError(f"{instance_id}: Rohdatei-SHA-256 weicht vom Datenaudit ab")

    blocks = parse_seven_arrays(raw_bytes.decode("utf-8"))
    f, c, T, W, H, upper, A = (np.asarray(b, dtype=np.float64) for b in blocks)
    n, m, u = _check_bodur_structure(f, c, T, W, H, upper, A)

    # Block k der 5000 Szenariozeilen (Block 1 = erste 250), Nachfrageteil H[:, :m] (B1.4).
    lo, hi = (block - 1) * n_scenarios, block * n_scenarios
    if hi > H.shape[0]:
        raise DataError(f"{instance_id}: Archiv hat nur {H.shape[0]} Szenariozeilen")
    r_raw = H[lo:hi, :m]
    prov = {
        "source_archive_sha256": ARCHIVE_SHA256,
        "raw_file": path.name,
        "raw_sha256": raw_sha,
        "format": "bodur_stochipcuts_7_arrays",
    }
    if block > 1:
        prov["scenario_block"] = block
        prov["scenario_rows"] = f"{lo}..{hi - 1}"
    inst = make_instance(instance_id, f, u, c.reshape(n, m), r_raw,
                         p=np.full(n_scenarios, 1.0 / n_scenarios), provenance=prov)

    neg = int(np.sum(inst.r_raw < 0))
    if audit:
        checks = {"n": audit["n"] == n, "m": audit["m"] == m,
                  "cost_f64_sha256": audit["cost_f64_sha256"] == array_sha256(c)}
        if block == 1 and n_scenarios == N_SCENARIOS:     # das Audit beschreibt die ersten 250 Zeilen
            checks.update({
                "negative_count_first250": audit["negative_count_first250"] == neg,
                "dmax_raw": audit["dmax_raw"] == inst.D_raw,
                "dmax_positive_part": audit["dmax_positive_part"] == inst.D_max,
                "demand_raw_f64_sha256": audit["demand_raw_f64_sha256"] == array_sha256(inst.r_raw),
            })
        failed = [k for k, ok in checks.items() if not ok]
        if failed:
            raise DataError(f"{instance_id}: Abweichung vom Datenaudit in {failed}")
    manifest = build_manifest(inst, n_negative=neg)
    return inst, manifest


def build_manifest(inst: Instance, n_negative: int | None = None) -> dict:
    """Manifestvertrag aus B1.4 (Rohdatei- und Modellhash sind getrennte Felder)."""
    prov = inst.provenance
    return {
        "instance_id": inst.instance_id,
        "source_archive_sha256": prov.get("source_archive_sha256"),
        "raw_sha256": prov.get("raw_sha256"),
        "format": prov.get("format", "synthetic"),
        "scenario_indices": prov.get("scenario_rows", f"0..{inst.S - 1}"),
        "probability": f"1/{inst.S}" if np.all(inst.p == 1.0 / inst.S) else "explicit",
        "demand_transform": "positive_part",
        "capacity_rhs": "effective_max" if not inst.is_diagnostic else prov["diagnostic"],
        "n": inst.n, "m": inst.m, "S": inst.S,
        "D_raw": inst.D_raw,
        "D_eff": float(inst.d.sum(axis=1).max()),
        "D_max": inst.D_max,
        "negative_selected_values": int(np.sum(inst.r_raw < 0)) if n_negative is None else n_negative,
        "data_source_status": "author_archive_verified" if prov.get("raw_sha256") else "synthetic",
        "bdd_run_identity": "unconfirmed",
        "method_source": METHOD_SOURCE,
        "spec_sha256": (hashlib.sha256(SPEC_FILE.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                        if SPEC_FILE.exists() else None),
        "model_sha256": model_fingerprint(inst),
    }


# ---------------------------------------------------------------------------
# Referenzwerte (B6.8). Nur `raw_equivalent_positive_part`; abs-Einträge abgewiesen.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Reference:
    instance_id: str
    status: str               # certified_interval | unknown
    lower: Fraction | None
    upper: Fraction | None
    y: tuple | None = None
    assignment: tuple | None = None
    dual_alpha: tuple | None = None
    source: str = ""


def load_reference(instance_id: str, path: Path = REFERENCE_FILE) -> Reference:
    entries = json.loads(Path(path).read_text(encoding="utf-8"))
    for e in entries:
        if e["instance"] == instance_id and e["mode"] == "raw_equivalent_positive_part":
            return Reference(
                instance_id=instance_id, status="certified_interval",
                lower=Fraction(e["rational_lower"]), upper=Fraction(e["rational_upper"]),
                y=tuple(e["y"]), assignment=tuple(e["customer_assignment_zero_based"]),
                dual_alpha=tuple(Fraction(a) for a in e["dual_alpha"]),
                source=f"{Path(path).name} ({e['source']})",
            )
    return Reference(instance_id=instance_id, status="unknown", lower=None, upper=None,
                     source="keine Referenz für positive Teilfunktion")


# ---------------------------------------------------------------------------
# Synthetische Kleinstinstanzen: ausschließlich Korrektheitsprüfung (B1.2).
# ---------------------------------------------------------------------------
def make_synthetic(n: int = 5, m: int = 6, S: int = 3, seed: int = 0,
                   capacity_slack: float = 1.3, negative_share: float = 0.1) -> Instance:
    """Kleines CFL-S mit gemischten Kapazitäten und einigen negativen Roh-RHS."""
    rng = np.random.default_rng(seed)
    fac = rng.uniform(0, 100, size=(n, 2))
    cus = rng.uniform(0, 100, size=(m, 2))
    c = np.round(np.linalg.norm(fac[:, None, :] - cus[None, :, :], axis=2) / 10, 3)
    r = np.round(rng.uniform(5, 30, size=(S, m)), 2)
    r[rng.random((S, m)) < negative_share] *= -1.0
    D = np.maximum(r, 0).sum(axis=1).max()
    u = np.round(rng.uniform(0.6, 1.4, size=n) * capacity_slack * D / max(1, n // 2), 1)
    f = np.round(rng.uniform(80, 200, size=n), 1)
    if u.sum() < D:
        u *= 1.05 * D / u.sum()
    return make_instance(f"synthetic_n{n}_m{m}_S{S}_seed{seed}", f, u, c, r,
                         provenance={"format": "synthetic", "seed": seed})
