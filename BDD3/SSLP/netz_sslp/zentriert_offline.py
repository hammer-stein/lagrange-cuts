"""Offline-Filter zentrierte Suche (Stufe 1, Beschluss 02.12.2026): Welche zentrierte Variante (Z1–Z3,
`netz_sslp/zentriert.py`) geht in den Online-Lauf (Stufe 2)?

Daten wie die Spann-Tests v2: dieselbe Stichprobe (Seed 0, 25 Separationen je Instanz, 20 Instanzen ohne die 4
Testinstanzen) aus `vorversuch_netz/daten_v2` mit den Orakel-Labels λ* (`orakel_labels/voll_ac10_d0.001`). Je
Separation (Anker x̂, θ̂_s, inneres Modell und RstrMIP-Basis K = 10 wie im Wirt erfasst) laufen mit frischer Kopie der
Historie:
- B10: RLS-Separation ohne Vorschlag (Bezug, unabhängig von σ);
- je σ ∈ {0; 0,1; 0,3; 0,5} mit λ' = λ* gestört wie im Online-Test (`orakel_online.stoeren`, slog-Raum, z ~ N(0, 1)
  je Standort, gleiche z in allen Armen einer Separation):
  - Start: bisheriger Ansatz, erstes MILP bei λ', λ' als 11. Richtung (`_separation(..., start=λ')`);
  - Z1, Z2, Z3: zentrierte Suche um λ'.
Alle mit KonfigCL(early=True) (δ = 0,5, α = 1), Restbudget 600 s je Aufruf.

Maße je Arm: q = h(Cut)/h(λ*) mit der rohen Verletzung des Cuts, den der Arm einfügen würde (0 ohne Cut), Zahl der
Szenario-MILPs, Grund, Zeit, MILP-Zeit; Z2/Z3 zusätzlich die Zahl der Umzentrierungen; je σ h(λ')/h(λ*).

Vorab-Regel (vom Nutzer am 02.12.2026 festgelegt): Eine Z-Variante kommt online, wenn
  (a) bei σ = 0,1 in Runde ≥ 4 gepaart Median(q_Z − q_Start) ≥ 0 und Median(MILPs_Z − MILPs_Start) ≤ 0, und
  (b) bei σ = 0 über alle Separationen gepaart Median(q_Z − 0,95·q_Start) ≥ 0 und Median(MILPs_Z − MILPs_Start) ≤ 0.
Bestehen mehrere, die einfachste (Z1 < Z2 < Z3); besteht keine, kein Online-Lauf. σ = 0,3 und 0,5 nur beschreibend.
Nachtrag 02.12.2026 nach Sichtung der Ergebnisse (Entscheidung des Nutzers, nachträgliche Präzisierung): Vergleiche
mit Gleitkomma-Toleranz TOL = 1e-9 (≥ 0 heißt ≥ −TOL). Betrifft nur Z3 (a): Median Δq = −5,6·10⁻¹⁷, der Median fällt
in den Block identischer Cuts. Ergebnis damit: Z3 besteht, Z1 und Z2 nicht.

Aufruf (aus BDD3/SSLP, Gurobi 10.0.3, .venv-g10):
  python -m netz_sslp.zentriert_offline alle    [--parallel 20] [--je-instanz 25] [--instanzen a b]
  python -m netz_sslp.zentriert_offline bericht
Ausgabe: netz_sslp/orakel_labels/zentriert/voll_ac10_d0.001/<instanz>.npz und BERICHT.md.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import warnings
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from sslp_wirte.cl import KonfigCL, _separation
from sslp_wirte.modell import Szenario, umgebung
from vorversuch_netz.erfassung import DATEN_V2, instanz

from .orakel_online import huber_mittel, stoeren
from .spann_tests import LABELS, SSLP, labels_laden
from .zentriert import VARIANTEN, zentrierte_separation

ZIEL = SSLP / "netz_sslp" / "orakel_labels" / "zentriert"
SIGMAS = (0.0, 0.1, 0.3, 0.5)
ARTEN = ("Start",) + VARIANTEN
ARME = ["B10"] + [f"{a}_s{s:g}" for s in SIGMAS for a in ARTEN]
LIMIT = 600.0
TOL = 1e-9                                   # Gleitkomma-Toleranz der Regel (Nachtrag 02.12.2026, siehe Kopf)
GRUENDE = ["delta", "gleich", "ub_klein", "zeit"]


def _h(e: dict, x: np.ndarray, th: float) -> float | None:
    return float((e["L"] - np.asarray(e["pi"]) @ x) / e["pi0"] - th) if e["cut"] else None


def beispiel(inst, b, i: int, lam_s: np.ndarray, h_s: float, env, name: str, idx: int) -> dict:
    m, s = inst.m, int(b["s"][i])
    x, th = np.asarray(b["x"][i], float), float(b["theta"][i])
    liste = b["steig_daten"][b["steig_s"] == s][: int(b["n_steig"][i])]
    hist = [list(map(float, r)) for r in b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]]
    basis = [np.asarray(liste[int(t)], float) for t in b["basis_idx"][i, : int(b["n_basis"][i])]]
    z = SimpleNamespace(inst=inst, env=env, szen={s: Szenario(inst, s, env)}, n_unter=0)
    k = KonfigCL(early=True)
    zn = np.random.default_rng([zlib.crc32(name.encode()), idx]).standard_normal(m)
    A = len(ARME)
    q, n, t, tm = (np.full(A, np.nan) for _ in range(4))
    grund, umz = np.full(A, -1), np.full(A, -1)
    q_vor, hub = np.full(len(SIGMAS), np.nan), np.full(len(SIGMAS), np.nan)

    def lauf(a: int, f) -> dict:
        t_auf = time.time()
        zt = dict(cut_lp=0.0, unter=0.0)
        e = f([list(r) for r in hist], lambda: max(LIMIT - (time.time() - t_auf), 0.0), zt)
        t[a], tm[a], n[a] = time.time() - t_auf, zt["unter"], e["schritte"]
        h = e["h"] if "h" in e and e["cut"] else _h(e, x, th)
        q[a] = (h / h_s) if (e["cut"] and h is not None) else 0.0
        grund[a] = GRUENDE.index(e["grund"]) if e["grund"] in GRUENDE else -1
        umz[a] = e.get("n_umz", -1)
        return e

    lauf(0, lambda hi, rest, zt: _separation(z, s, basis, hi, x.tolist(), th, k, rest, zt))
    for j, sig in enumerate(SIGMAS):
        lam1 = stoeren(lam_s, sig, th, zn) if sig > 0 else np.asarray(lam_s, float)
        hub[j] = huber_mittel(sig * zn)
        for art in ARTEN:
            a = ARME.index(f"{art}_s{sig:g}")
            if art == "Start":
                lauf(a, lambda hi, rest, zt: _separation(z, s, basis + [lam1], hi, x.tolist(), th, k, rest, zt,
                                                          start=lam1))
            else:
                e = lauf(a, lambda hi, rest, zt, art=art: zentrierte_separation(z, s, basis, lam1, hi, x.tolist(),
                                                                                 th, k, rest, zt, art))
                if art == "Z1" and e["h_start"] is not None:
                    q_vor[j] = e["h_start"] / h_s
    return dict(q=q, n=n, t=t, tm=tm, grund=grund, umz=umz, q_vor=q_vor, huber=hub, runde=int(b["runde"][i]), m=m)


def einheit(name: str, labels: Path, aus: Path, je: int, seed: int) -> None:
    idx, lam, h = labels_laden(labels)[name]
    rng = np.random.default_rng([seed, int.from_bytes(name.encode(), "little") % 2**32])   # wie spann_tests
    wahl = np.sort(rng.choice(len(idx), size=min(je, len(idx)), replace=False))
    b = np.load(DATEN_V2 / f"{name}.npz")
    inst, env = instanz(name), umgebung(1)
    zeilen = [beispiel(inst, b, int(idx[w]), lam[w], float(h[w]), env, name, int(idx[w])) for w in wahl]
    tmp = aus.with_name(aus.stem + ".tmp.npz")
    np.savez_compressed(tmp, idx=idx[wahl], h_stern=h[wahl], arme=np.array(ARME), sigmas=np.array(SIGMAS),
                        **{k: np.array([r[k] for r in zeilen]) for k in zeilen[0]})
    os.replace(tmp, aus)


# ---------- Bericht ----------

def _m(v, n=2) -> str:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return f"{np.median(v):.{n}f}" if len(v) else "–"


def regel(A: dict) -> tuple[list[str], str | None]:
    """Vorab-Regel; gibt Zeilen und den Sieger (oder None) zurück."""
    i = {a: j for j, a in enumerate(A["arme"].tolist())}
    spaet = A["runde"] >= 4
    zeilen, sieger = [], None
    for zv in VARIANTEN:
        a1, s1 = i[f"{zv}_s0.1"], i["Start_s0.1"]
        dq_a = np.median(A["q"][spaet, a1] - A["q"][spaet, s1])
        dn_a = np.median(A["n"][spaet, a1] - A["n"][spaet, s1])
        a0, s0 = i[f"{zv}_s0"], i["Start_s0"]
        dq_b = np.median(A["q"][:, a0] - 0.95 * A["q"][:, s0])
        dn_b = np.median(A["n"][:, a0] - A["n"][:, s0])
        ok_a, ok_b = dq_a >= -TOL and dn_a <= TOL, dq_b >= -TOL and dn_b <= TOL
        if ok_a and ok_b and sieger is None:
            sieger = zv
        zeilen.append(f"| {zv} | {dq_a:+.3f} | {dn_a:+.1f} | {'ja' if ok_a else 'nein'} | {dq_b:+.3f} | {dn_b:+.1f} | "
                      f"{'ja' if ok_b else 'nein'} | {'**besteht**' if ok_a and ok_b else 'besteht nicht'} |")
    return zeilen, sieger


def bericht(ordner: Path) -> str:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    fs = sorted(f for f in ordner.glob("*.npz") if not f.name.endswith(".tmp.npz"))
    if not fs:
        return f"keine Ergebnisse in {ordner}"
    r = [np.load(f) for f in fs]
    A = {k: np.concatenate([x[k] for x in r]) for k in r[0].files if k not in ("arme", "sigmas")}
    A["arme"] = r[0]["arme"]
    arme = A["arme"].tolist()
    i = {a: j for j, a in enumerate(arme)}
    n = len(A["idx"])
    z = [f"# Offline-Filter zentrierte Suche: {ordner.name} ({n} Separationen, {len(fs)} Instanzen)", "",
         "q = h(Cut)/h(λ*) roh (0 ohne Cut); MILPs je Separation; gepaart = Median der Differenz je Separation. "
         f"Restbudget {LIMIT:.0f} s je Aufruf; ausgelaufen: "
         f"{np.mean(A['grund'] == GRUENDE.index('zeit')):.3f} der Aufrufe.", ""]
    zeilen, sieger = regel(A)
    z += ["## Vorab-Regel", "",
          "(a) σ = 0,1, Runde ≥ 4: Median(q_Z − q_Start) ≥ 0 und Median(MILPs_Z − MILPs_Start) ≤ 0; "
          "(b) σ = 0, alle: Median(q_Z − 0,95·q_Start) ≥ 0 und Median(MILPs_Z − MILPs_Start) ≤ 0. "
          f"Gleitkomma-Toleranz {TOL:g} (Nachtrag 02.12.2026 nach Sichtung, Entscheidung des Nutzers).", "",
          "| Variante | (a) Δq | (a) ΔMILPs | (a) | (b) Δq | (b) ΔMILPs | (b) | Regel |",
          "|---|--:|--:|---|--:|--:|---|---|"] + zeilen
    z += ["", f"**Ergebnis: {'Sieger ' + sieger + ' (einfachste bestehende Variante) → Online-Lauf' if sieger else 'keine Variante besteht → kein Online-Lauf'}.**", ""]

    gruppen = [("alle", np.ones(n, bool)), ("Runde 1–3", A["runde"] <= 3), ("Runde ≥ 4", A["runde"] >= 4)]
    for gname, g in gruppen:
        if not g.any():
            continue
        z += [f"## {gname} (n = {g.sum()})", "",
              "| σ | h(λ')/h* | Arm | q Median | q ≥ 0,9 | q ≤ 0 | MILPs Mittel / Median | Δq zu Start | ΔMILPs zu Start | "
              "Umzentrierungen Mittel | Zeit Mittel (s) |", "|---|--:|---|--:|--:|--:|---|--:|--:|--:|--:|"]
        b0 = i["B10"]
        z.append(f"| – | – | B10 | {_m(A['q'][g, b0])} | {np.mean(A['q'][g, b0] >= .9):.2f} | "
                 f"{np.mean(A['q'][g, b0] <= 0):.2f} | {np.mean(A['n'][g, b0]):.1f} / {np.median(A['n'][g, b0]):.0f} | "
                 f"– | – | – | {np.mean(A['t'][g, b0]):.1f} |")
        for j, sig in enumerate(SIGMAS):
            st = i[f"Start_s{sig:g}"]
            for art in ARTEN:
                a = i[f"{art}_s{sig:g}"]
                dq = "–" if art == "Start" else f"{np.median(A['q'][g, a] - A['q'][g, st]):+.3f}"
                dn = "–" if art == "Start" else f"{np.median(A['n'][g, a] - A['n'][g, st]):+.1f}"
                um = f"{np.mean(A['umz'][g, a]):.2f}" if art in ("Z2", "Z3") else "–"
                z.append(f"| {sig:g} | {_m(A['q_vor'][g, j]) if art == 'Start' else ''} | {art} | {_m(A['q'][g, a])} | "
                         f"{np.mean(A['q'][g, a] >= .9):.2f} | {np.mean(A['q'][g, a] <= 0):.2f} | "
                         f"{np.mean(A['n'][g, a]):.1f} / {np.median(A['n'][g, a]):.0f} | {dq} | {dn} | {um} | "
                         f"{np.mean(A['t'][g, a]):.1f} |")
        z.append("")
    z += [f"Huber der Störung im Mittel: " + ", ".join(f"σ = {s:g}: {np.mean(A['huber'][:, j]):.3f}"
                                                       for j, s in enumerate(SIGMAS))]
    return "\n".join(z)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht", "einheit"])
    ap.add_argument("--labels", type=Path, default=LABELS)
    ap.add_argument("--je-instanz", type=int, default=25)
    ap.add_argument("--instanzen", nargs="+", default=None, help="Standard: alle mit Labels (20)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--ziel", type=Path, default=ZIEL)
    ap.add_argument("--name", help=argparse.SUPPRESS)
    ap.add_argument("--aus", type=Path, help=argparse.SUPPRESS)
    a = ap.parse_args()
    a.labels = a.labels.resolve()
    ordner = a.ziel / a.labels.name
    if a.was == "einheit":
        einheit(a.name, a.labels, a.aus, a.je_instanz, a.seed)
        return
    if a.was == "alle":
        namen = a.instanzen or sorted(labels_laden(a.labels))
        ordner.mkdir(parents=True, exist_ok=True)
        arbeit = [nm for nm in namen if not (ordner / f"{nm}.npz").exists()]
        print(f"{time.strftime('%H:%M:%S')} {ordner}: {len(arbeit)} Instanzen offen, je {a.je_instanz} Separationen, "
              f"{len(ARME)} Arme", flush=True)

        def eins(nm):
            t = time.time()
            r = subprocess.run([sys.executable, "-m", "netz_sslp.zentriert_offline", "einheit", "--name", nm,
                                "--labels", str(a.labels), "--aus", str(ordner / f"{nm}.npz"),
                                "--je-instanz", str(a.je_instanz), "--seed", str(a.seed)],
                               cwd=SSLP, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               env=os.environ | {"PYTHONUTF8": "1"})
            fehler = "" if r.returncode == 0 else " FEHLER\n" + r.stderr[-3000:]
            print(f"{time.strftime('%H:%M:%S')} {nm}: {time.time() - t:.0f} s{fehler}", flush=True)
        with ThreadPoolExecutor(a.parallel) as ex:
            list(ex.map(eins, arbeit))
    text = bericht(ordner)
    if any(ordner.glob("*.npz")):
        (ordner / "BERICHT.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
