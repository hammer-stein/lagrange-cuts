"""Orakel-Prüfung (Nutzerauftrag 28.12.2026): Liefert die λ*-Suche des Orakels auf jedem Problem wirklich ein λ, das
mindestens so gut ist wie das beste bekannte?

Anlass: Auf CFL-S (cap104-b3) liefert `reihung.orakel_r.suche` an der LP-Wurzel Verletzungen von −4·10⁶ bis
−3·10⁷ oder ≈ 0, wo schon die Benders-Steigung 5–8·10⁵ gibt; im NLrb-Lauf mit σ = 0 hatten > 95 % der Antworten
h < 0 (Diagnose `CFLS/diagnose_wurzel.py`). Verdacht: α = 10·‖c‖₁ macht π0 ≈ 1/(‖λ‖₁ + α) so klein (CFL-S ~5·10⁻⁸),
dass Such-LP und Projektions-QP es nicht mehr auflösen.

Prüfung je Problem auf 2 Probe-Instanzen, je 2 Wurzelstände (A: LP mit den Startcuts des Wirts, B: nach RLS*-Runden
bis `--runden-zeit`), je 10 Szenarien (gleichmäßig verteilt):
- Bezug: λ_B (Benders-Steigung bei x̂) und λ_k (Steigung des bei x̂ bindenden Cuts von s). Für beide wird L(λ) exakt
  gerechnet (Szenario-MILP, ObjBound), h(λ) = L(λ) − λᵀx̂ − θ̂_s. Mathematisch gilt h(λ_k) ≥ 0 (der Achsenabschnitt des
  Cuts ist eine untere Schranke von L(λ_k) und θ̂_s ist sein Wert bei x̂), also max_λ h ≥ 0.
- Orakel wie im Lauf (`suche`, Budget 120 s, Ersatz an): einmal ab der LP-Lösung (`start = None`), einmal ab λ_k
  (wie der Cache-Start des Laufs).
- Maß: das, was das Orakel maximiert, n(λ) = h(λ)/(‖λ‖₁ + α). „ok“ heißt n(λ*) ≥ 0,99·max(n(λ_B), n(λ_k)).
  „falsch“ heißt h(λ*) < 0 (unmöglich für ein echtes λ*), „kein“ heißt kein λ*.

Aufruf (WS08 aus BDD3\\SSLP, Gurobi 10): `<G> -m netz_sslp.orakel_pruefung alle [--parallel 8]` → BDD3/ORAKEL_PRUEFUNG/
<zeit>/ mit je Auftrag `<problem>__<instanz>.json`, `bericht.json`, `BERICHT.md` und der Zeile
`URTEIL ORAKEL-PRUEFUNG …`. Einzeln: `einzel <problem> <instanz> <ordner>`, Bericht neu: `bericht <ordner>`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
BDD3 = SSLP.parent
for _p in (SSLP,):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

# Problem → (Ordner, Modul, Wirt-Fabrik, 2 Probe-Instanzen: leicht, schwer)
PROBLEME = {
    "fmcnd": ("FMCND", "fmcnd.paket_c", "wirt", ["r04.5-c0.2-s16", "r07.7-c0.2-s16"]),
    "smrcsp": ("SMRCSP", "smrcsp.teil1", "SMRWirt", None),
    "cfls": ("CFLS", "cfls.paket_c", "wirt", ["cap104-b3", "cap121-b3"]),
    "snip": ("SNIP", "snip_wirt.paket_c", "SWirt", None),
}
ZAHL_SZEN, BUDGET, SCHLUPF = 10, 120.0, 0.99
ZIEL = BDD3 / "ORAKEL_PRUEFUNG"


def _wirt(problem: str):
    ordner, modul, fabrik, _ = PROBLEME[problem]
    pfad = BDD3 / ordner
    if str(pfad) not in sys.path:
        sys.path.insert(0, str(pfad))
    import importlib
    m = importlib.import_module(modul)
    return m, getattr(m, fabrik)()


def instanzen(problem: str) -> list[str]:
    _, _, _, inst = PROBLEME[problem]
    if inst is not None:
        return inst
    _, w = _wirt(problem)
    p = list(w.POTENZIAL)
    return [p[0], p[-1]] if problem == "snip" else [p[0], p[4]]     # SMRCSP: s2004 (leicht), s2001 (schwer)


def _alpha(ic) -> float:
    from mittel_cuts.orakel import ALPHA_C
    a = getattr(ic, "orakel_alpha", None)
    return float(a) if a is not None else ALPHA_C * float(np.abs(ic.c).sum())


def urteil(d: dict | None, h_ref: float, n_ref: float, theta: float) -> str:
    """ok / schwach / falsch / kein / ohne (Bezug und Orakel ohne Verletzung: nicht bewertbar).
    Toleranzen wie die Gurobi-MIP-Lücke (1e-4·(|θ̂|+1)), damit ObjBound-Rauschen nicht als Fehler zählt."""
    tol = 1e-4 * (abs(theta) + 1.0)
    if d is None:
        return "kein"
    if d.get("h") is None:
        return "ohne" if h_ref <= tol else "kein"
    if d["h"] < -tol:
        return "falsch"
    if h_ref <= tol and d["h"] <= tol:
        return "ohne"
    return "ok" if d["n"] >= SCHLUPF * n_ref - 1e-15 else "schwach"


def _bindend(master, s: int, x: np.ndarray):
    """Steigung λ (Code-Vorzeichen, Cut θ ≥ L − λᵀx) des bei x̂ höchsten Optimalitäts-Cuts von s; None ohne Cut."""
    best, lam = -np.inf, None
    for s_k, art, a, b, rhs in master.cuts:
        if s_k != s or a <= 1e-12:
            continue
        b = np.asarray(b, float)
        wert = (rhs - b @ x) / a
        if wert > best:
            best, lam = wert, b / a
    return lam, best


def _stand(w, ic, z, name: str, alpha: float, aus: list) -> None:
    from reihung.orakel_r import suche
    from sslp_wirte.modell import umgebung
    env = umgebung(1)
    _, x, th = z.master.loesen()
    S = ic.S
    for s in sorted({int(round(i * S / ZAHL_SZEN)) for i in range(ZAHL_SZEN)} - {S}):
        sz = z.szen[s]
        zeile = dict(stand=name, s=s, theta=float(th[s]))
        try:
            hist, ref = [], {}
            kand = {}
            try:
                _, _, g = sz.benders(x)
                kand["benders"] = -np.asarray(g, float)
            except RuntimeError as f:                       # x̂ für s unzulässig (FMCND): kein Benders-Bezug
                zeile["benders_fehler"] = str(f)[:120]
            lk, wk = _bindend(z.master, s, x)
            if lk is not None:
                kand["bindend"] = lk
                zeile["wert_bindend"] = float(wk)
            for k, lam in kand.items():
                try:
                    e = sz.lagrange(lam, 1.0, BUDGET)
                except RuntimeError as f:                   # z. B. FMCND: Zeitlimit ohne Lösung
                    zeile[f"{k}_fehler"] = str(f)[:120]
                    continue
                h = float(e.schranke - lam @ x - th[s])
                ref[k] = dict(h=h, n=h / (float(np.abs(lam).sum()) + alpha), norm=float(np.abs(lam).sum()))
                hist.append(list(map(float, e.x)) + [float(e.yobj)])
                hist += [list(map(float, xp)) + [float(yp)] for xp, yp in e.pool]
            zeile["bezug"] = ref
            n_ref = max([r["n"] for r in ref.values()] or [0.0])
            h_ref = max([r["h"] for r in ref.values()] or [0.0])
            for art, start in (("lp", None), ("cache", kand.get("bindend"))):
                if art == "cache" and start is None:
                    continue
                t = time.time()
                r = suche(ic, env, s, x, float(th[s]), [list(h) for h in hist], start, BUDGET, ersatz=True)
                lam = r["pi_exakt"]
                d = dict(grund=r["grund"], milps=r["milps"], zeit=time.time() - t)
                if lam is None:
                    d.update(h=None, n=None)
                else:
                    lam = np.asarray(lam, float)
                    n = float(r["h"]) / (float(np.abs(lam).sum()) + alpha)
                    d.update(h=float(r["h"]), n=n, norm=float(np.abs(lam).sum()),
                             pi0=1.0 / (float(np.abs(lam).sum()) + alpha))
                d["urteil"] = urteil(d, h_ref, n_ref, float(th[s]))
                zeile[art] = d
        except Exception as f:                              # eine Zeile, nicht die ganze Prüfung
            zeile["fehler"] = f"{type(f).__name__}: {f}"[:300]
            zeile["spur"] = traceback.format_exc()[-1500:]
        aus.append(zeile)
        print(json.dumps({k: v for k, v in zeile.items() if k != "spur"}, default=float)[:400], flush=True)


def einzel(problem: str, n: str, ordner: Path, runden_zeit: float) -> None:
    from sslp_wirte.cl import KonfigCL, rstr_lag
    t0 = time.time()
    _, w = _wirt(problem)
    ic = w.laden(n)
    alpha = _alpha(ic)
    z = w.zustand(ic)
    aus: list = []
    _stand(w, ic, z, "A", alpha, aus)
    k = w.rls_konfig(runden_zeit, True)                      # ohne Frühabbruch, nur bis zur Zeit
    k["zeitlimit"] = runden_zeit
    w.frist_setzen(z, time.time() + runden_zeit + 60.0)
    try:
        r = rstr_lag(ic, KonfigCL(**k), zustand=z)
    except RuntimeError as f:                                # FMCND `OrakelZeitlimit`: Master hat nur gültige Cuts
        if type(f).__name__ != "OrakelZeitlimit":
            raise
        r = dict(runden=None, lb=None, abbruch=f"OrakelZeitlimit: {f}"[:200])
    w.frist_setzen(z, None)
    _stand(w, ic, z, "B", alpha, aus)
    datei = ordner / f"{problem}__{n}.json"
    datei.write_text(json.dumps(dict(problem=problem, instanz=n, alpha=alpha, S=ic.S, m=ic.m,
                                     runden=r.get("runden"), lb_B=r.get("lb"), zeilen=aus, wand=time.time() - t0),
                                default=float, indent=1), encoding="utf-8")


def bericht(ordner: Path) -> dict:
    erg = {}
    for f in sorted(ordner.glob("*__*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        p = erg.setdefault(d["problem"], dict(instanzen=[], zaehler={}, pi0=[], fehler=0))
        p["instanzen"].append(d["instanz"])
        for z in d["zeilen"]:
            if "fehler" in z:
                p["fehler"] += 1
            ref = z.get("bezug", {}).values()
            h_ref = max([r["h"] for r in ref] or [0.0])
            n_ref = max([r["n"] for r in ref] or [0.0])
            for art in ("lp", "cache"):
                if art in z:
                    z[art]["urteil"] = urteil(z[art], h_ref, n_ref, z["theta"])      # Regel der aktuellen Fassung
                    key = f"{art}_{z[art]['urteil']}"
                    p["zaehler"][key] = p["zaehler"].get(key, 0) + 1
                    if z[art].get("pi0") is not None:
                        p["pi0"].append(z[art]["pi0"])
    zeilen = ["# Orakel-Prüfung", "", f"Ordner `{ordner.name}`. Maß n(λ) = h(λ)/(‖λ‖₁ + α); ok = n(λ*) ≥ 0,99·Bezug, "
              "falsch = h(λ*) < 0, ohne = keine Verletzung möglich (nicht bewertet).", "",
              "| Problem | Instanzen | LP-Start ok/schwach/falsch/kein/ohne | Cache-Start ok/schwach/falsch/kein/ohne | "
              "π0 Median | Fehler | Urteil |", "|---|---|---|---|---|---|---|"]
    urteile = []
    for p, d in erg.items():
        c = d["zaehler"]
        q = lambda a: "/".join(str(c.get(f"{a}_{u}", 0)) for u in ("ok", "schwach", "falsch", "kein", "ohne"))
        n_lp = sum(c.get(f"lp_{u}", 0) for u in ("ok", "schwach", "falsch", "kein"))
        gut = c.get("lp_ok", 0) / n_lp if n_lp else 0.0
        d["anteil_ok_lp"] = gut
        d["urteil"] = "tauglich" if gut >= 0.9 else "untauglich"
        d["pi0_median"] = float(np.median(d["pi0"])) if d["pi0"] else None
        urteile.append(f"{p}={d['urteil']}({gut:.2f})")
        pm = "–" if d["pi0_median"] is None else f"{d['pi0_median']:.1e}"
        zeilen.append(f"| {p} | {', '.join(d['instanzen'])} | {q('lp')} | {q('cache')} | {pm} | {d['fehler']} | "
                      f"{d['urteil']} |")
        del d["pi0"]
    (ordner / "bericht.json").write_text(json.dumps(erg, indent=1), encoding="utf-8")
    (ordner / "BERICHT.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("URTEIL ORAKEL-PRUEFUNG " + " ".join(urteile), flush=True)
    return erg


def alle(probleme: list[str], parallel: int, runden_zeit: float) -> Path:
    ordner = ZIEL / f"{dt.datetime.now():%Y%m%d-%H%M%S}"
    ordner.mkdir(parents=True)
    auftraege = [(p, n) for p in probleme for n in instanzen(p)]
    (ordner / "auftraege.json").write_text(json.dumps(auftraege), encoding="utf-8")

    def lauf(a):
        p, n = a
        with open(ordner / f"{p}__{n}.log", "w", encoding="utf-8") as log:
            return subprocess.run([sys.executable, "-m", "netz_sslp.orakel_pruefung", "einzel", p, n, str(ordner),
                                   "--runden-zeit", str(runden_zeit)], cwd=SSLP, stdout=log,
                                  stderr=subprocess.STDOUT).returncode

    with ThreadPoolExecutor(parallel) as ex:
        rc = list(ex.map(lauf, auftraege))
    print("Rückgaben", dict(zip([f"{p}:{n}" for p, n in auftraege], rc)), flush=True)
    bericht(ordner)
    return ordner


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stufe", choices=("alle", "einzel", "bericht"))
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--probleme", nargs="*", default=list(PROBLEME))
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--runden-zeit", type=float, default=600.0)
    a = ap.parse_args()
    if a.stufe == "alle":
        alle(a.probleme, a.parallel, a.runden_zeit)
    elif a.stufe == "einzel":
        einzel(a.rest[0], a.rest[1], Path(a.rest[2]), a.runden_zeit)
    else:
        bericht(Path(a.rest[0]))


if __name__ == "__main__":
    main()
