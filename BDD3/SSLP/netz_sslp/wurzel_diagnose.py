"""Wurzel-Diagnose (Nutzerauftrag 29.12.2026): Wofür verbraucht NLrb (Orakel-Arm) die Wirtszeit, verglichen mit RLS*?

Anlass: In Teil 1 von SNIP startet NLrb an der Wurzel schneller, wird dann aber von RLS* überholt. Die Wirtszeit je
NLrb-Iteration (ein Batch, κ = 5 % von S) steigt im Lauf von etwa 20 auf 50 s, bei gleich vielen Cuts je Iteration.
Teil 1 speichert nur die Phasenenden (Zeit, Cuts, LB), nicht die Aufteilung der Zeit. Hypothesen:
- H1: Nach wenigen Runden haben viele Szenarien keine Verletzung mehr, das Batch-Gerüst lohnt nicht.
- H2: Die MILPs der zentrierten Suche nahe λ′ ≈ λ* sind entartet und teuer (vgl. Befund 06.12.: ~100×).
- H3: Ein starker Cut am Anker bringt wenig Mastergewinn.

Die Diagnose rechnet die Wurzel eines Teil-1-Probe-Auftrags (`auftrag.json`, gleiche Konfiguration, gleiche Grenze)
noch einmal, diesmal mit Protokoll:
- je Iteration: Zeit, LB, Cuts, Separationen, Zahl der Szenario-MILPs (`n_unter`) und die kumulierten Uhren
  `master`, `benders`, `basis_mip`, `cut_lp`, `unter` (Szenario-MILPs), beim Orakel-Arm `reihung`, `orakel`;
- beim Orakel-Arm zusätzlich `reihung.jsonl`: je Separation Schritte, Grund, Verletzung, Cut ja/nein.
Orakel-Arm mit dem Orakel-Cache des alten Auftrags (kopiert, nie verändert): Solange der Pfad gleich ist, antwortet der
Cache, und die Wandzeit bleibt nahe der Wirtszeit. Weicht der Pfad ab, rechnet das Orakel neu (skalenfreie Suche,
bei SNIP κ = 1, also bis auf die h-Toleranz gleich).

Aufruf (WS08 aus BDD3\\SSLP):
  <G> -m netz_sslp.wurzel_diagnose alle snip <suite>\\S3_E g204_30 [--ziel <ordner>]   beide Arme parallel + Bericht
  <G> -m netz_sslp.wurzel_diagnose einzel snip <alter_auftrag> <ziel>                  ein Arm
  <G> -m netz_sslp.wurzel_diagnose bericht <ziel>                                       Bericht neu
Ergebnis: `<ziel>/<arm>/diagnose.json`, `<ziel>/BERICHT.md` und die Zeile `URTEIL WURZEL-DIAGNOSE …`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SSLP = Path(__file__).resolve().parents[1]
BDD3 = SSLP.parent
if str(SSLP) not in sys.path:
    sys.path.insert(0, str(SSLP))

UHREN = ("master", "benders", "basis_mip", "cut_lp", "unter", "reihung")


def _lesen(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _schreiben(p: Path, d: dict) -> None:
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, default=float, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def einzel(problem: str, alt: Path, ziel: Path, sigma: float | None = None) -> None:
    """Wurzel des Probe-Auftrags `alt` (Ordner mit `auftrag.json`) mit Protokoll nach `ziel`. Nichts in `alt` ändert sich.
    `sigma` (nur Orakel-Arm, σ-Test 30.12.2026): Störung des Vorschlags statt der des Auftrags; sonst alles gleich."""
    from netz_sslp.orakel_pruefung import _wirt
    from netz_sslp.paket_c import _Abfangen
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.benders import Zustand
    from sslp_wirte.cl import KonfigCL, rstr_lag
    ziel.mkdir(parents=True, exist_ok=True)
    job = _lesen(alt / "auftrag.json")
    _, w = _wirt(problem)
    ic = w.laden(job["instanz"])
    arm, limit = job["arm"], float(job["zeit"])
    t0 = time.time()
    extra: dict = {}
    if arm == "rls":
        z = w.zustand(ic)
        w.frist_setzen(z, t0 + limit)
        wurzel = rstr_lag(ic, KonfigCL(**job["konfig"]), zustand=z)
    elif arm == "orakel":
        from reihung.orakel_r import OrakelR
        k = KonfigR(**job["konfig"])
        if sigma is not None:
            k = replace(k, orakel_sigma=float(sigma))
        cache = ziel / "orakel_cache.jsonl"
        if (alt / "orakel_cache.jsonl").exists() and not cache.exists():
            shutil.copy2(alt / "orakel_cache.jsonl", cache)          # Kopie; das Original bleibt unberührt
        v = OrakelR(ic.name, k.orakel_pool, k.orakel_budget, k.orakel_sigma, cache=cache, ersatz=True)
        v.cache_marke = ""                                            # Einträge des alten Laufs gelten (gleicher Pfad)
        original = Zustand.__dict__["aufbauen"]
        try:
            with _Abfangen(w, None) as fang:
                wurzel = reihung_lag(ic, k, v, ausgabe=ziel / "wurzel")
        finally:
            Zustand.aufbauen = original
            v.ex.shutdown()
        z = fang.z
        extra = dict(cache_treffer=v.treffer, cache_abweichungen=v.abweichungen, orakel_neu=v.neu,
                     vorschlaege=v.vorschlaege)
    else:
        raise ValueError(f"Arm {arm} nicht vorgesehen")
    aus = dict(problem=problem, instanz=ic.name, arm=arm, S=int(ic.S), grenze=limit, alt=str(alt),
               sigma=None if arm != "orakel" else float(k.orakel_sigma),
               aufbauzeit=z.aufbauzeit, abbruch=wurzel["abbruch"], lp_schranke=wurzel["lp_schranke"],
               wandzeit=time.time() - t0, verlauf=wurzel["verlauf"], **extra)
    _schreiben(ziel / "diagnose.json", aus)
    print(f"fertig {problem} {ic.name} {arm}: {len(wurzel['verlauf'])} Iterationen, abbruch {wurzel['abbruch']}",
          flush=True)


def _zusammenfassung(d: dict) -> dict:
    """Aufteilung der Wirtszeit am Ende und je Viertel des Verlaufs (nach Iterationen)."""
    v = d["verlauf"]
    if not v:
        return dict(iterationen=0)
    e = v[-1]
    rest = e["zeit"] - sum(e.get(u, 0.0) for u in UHREN)
    teile = {u: e.get(u, 0.0) for u in UHREN if e.get(u, 0.0) > 0} | dict(sonst=rest)

    start = dict(zeit=0.0, n_cuts=v[0]["n_cuts"] - v[0].get("cuts", 0), n_unter=0, lb=d["lp_schranke"])

    def abschnitt(i0: int, i1: int) -> dict:
        """Iterationen i0+1 … i1 (i0 = −1: ab dem Start der Schleife)."""
        a, b = (v[i0] if i0 >= 0 else start), v[i1]
        dz, dc = b["zeit"] - a["zeit"], b["n_cuts"] - a["n_cuts"]
        du = b.get("n_unter", 0) - a.get("n_unter", 0)
        sz = sum(x["szenarien"] for x in v[i0 + 1:i1 + 1])
        uhr = {u: b.get(u, 0.0) - a.get(u, 0.0) for u in UHREN}
        return dict(zeit=dz, cuts=dc, szenarien=sz, milps=du, lb_gewinn=b["lb"] - a["lb"],
                    s_je_szenario=dz / max(sz, 1), s_je_cut=dz / max(dc, 1), milps_je_szenario=du / max(sz, 1),
                    s_je_milp=uhr["unter"] / max(du, 1), anteile={u: x / max(dz, 1e-9) for u, x in uhr.items()})
    n = len(v)
    grenzen = sorted({max(0, round(n * q) - 1) for q in (0.25, 0.5, 0.75, 1.0)})
    viertel, i0 = [], -1
    for g in grenzen:
        viertel.append(dict(bis_iteration=g, **abschnitt(i0, g)))
        i0 = g
    return dict(iterationen=n, zeit=e["zeit"], lb=e["lb"], cuts=e["n_cuts"], milps=e.get("n_unter", 0),
                anteile_gesamt={u: t / max(e["zeit"], 1e-9) for u, t in teile.items()}, viertel=viertel)


ZEITPUNKTE = (250, 500, 750, 1000, 1250, 1500)


def _lb_bei(d: dict, t: float) -> float:
    """LB zur Wirtszeit t (Aufbau + Schleife, wie `wurzel.json` in Teil 1)."""
    lb = d["lp_schranke"]
    for x in d["verlauf"]:
        if d["aufbauzeit"] + x["zeit"] > t:
            break
        lb = x["lb"]
    return lb


def _suche(ordner: Path, n_it: int) -> list[dict] | None:
    """Aus `reihung.jsonl` (Orakel-Arm) je Viertel: Anteil der Vorschläge ohne Verletzung (h_start ≤ 0), Median der
    Schritte der zentrierten Suche, Cut-Quote."""
    p = ordner / "reihung.jsonl"
    if not p.exists():
        return None
    zeilen = []
    for l in p.read_text(encoding="utf-8").splitlines():
        if l.strip():
            d = json.loads(l)
            zeilen += [(d["it"], dict(zip(d["spalten"], z))) for z in d["zeilen"]]
    aus, lo = [], 0
    for q in (0.25, 0.5, 0.75, 1.0):
        hi = round(n_it * q)
        r = [z for it, z in zeilen if lo < it <= hi]
        lo = hi
        hs = [z["h_start"] for z in r if z["h_start"] is not None]
        ms = sorted(z["milps"] for z in r)
        aus.append(dict(bis_iteration=hi, separationen=len(r), ohne_verletzung=sum(h <= 0 for h in hs) / max(len(hs), 1),
                        schritte_median=ms[len(ms) // 2] if ms else None, cut_quote=sum(z["cut"] for z in r) / max(len(r), 1)))
    return aus


def bericht(ziel: Path, dazu: list[Path] | None = None) -> dict:
    """Bericht über alle Arme in `ziel` und, mit `dazu`, in weiteren Diagnose-Ordnern (Schlüssel `<ordner>:<arm>`)."""
    erg = {}
    quellen = [(ziel, "")] + [(o, f"{o.name}:") for o in (dazu or [])]
    for ordner, vor in quellen:
        for p in sorted(ordner.glob("*/diagnose.json")):
            d = _lesen(p)
            zs = _zusammenfassung(d)
            erg[vor + p.parent.name] = dict(
                instanz=d["instanz"], arm=d["arm"], sigma=d.get("sigma"), abbruch=d["abbruch"], wandzeit=d["wandzeit"],
                aufbauzeit=d["aufbauzeit"], lp_schranke=d["lp_schranke"],
                cache=dict(treffer=d.get("cache_treffer"), abweichungen=d.get("cache_abweichungen"), neu=d.get("orakel_neu")),
                lb_bei={str(t): _lb_bei(d, t) for t in ZEITPUNKTE}, suche=_suche(p.parent, zs.get("iterationen", 0)), **zs)
    _schreiben(ziel / "bericht.json", erg)
    z = ["# Wurzel-Diagnose", "", f"Ordner `{ziel.name}`. Zeiten auf der Wirtsuhr (ohne Orakel), in s.", "",
         "## LB über der Wirtszeit (Aufbau + Schleife)", "",
         "| Arm | σ | " + " | ".join(f"LB {t} s" for t in ZEITPUNKTE) + " | LB Ende | Zeit Ende | Abbruch |",
         "|---|---|" + "---|" * len(ZEITPUNKTE) + "---|---|---|"]
    for arm, e in erg.items():
        if e.get("iterationen"):
            sg = "" if e["sigma"] is None else f"{e['sigma']:g}"
            z.append(f"| {arm} | {sg} | "
                     + " | ".join(f"{e['lb_bei'][str(t)]:.6g}" for t in ZEITPUNKTE)
                     + f" | {e['lb']:.6g} | {e['aufbauzeit'] + e['zeit']:.0f} | {e['abbruch']} |")
    z.append("")
    for arm, e in erg.items():
        if not e.get("iterationen"):
            continue
        z += [f"## {arm} ({e['instanz']}, Abbruch {e['abbruch']}, Wand {e['wandzeit']:.0f} s, Cache {e['cache']})", "",
              f"{e['iterationen']} Iterationen, Wirtszeit {e['zeit']:.0f} s, LB {e['lb']:.6g}, {e['cuts']} Cuts, "
              f"{e['milps']} Szenario-MILPs.", "",
              "Anteile gesamt: " + ", ".join(f"{u} {a:.0%}" for u, a in e["anteile_gesamt"].items()), "",
              "| bis Iteration | Zeit | Szenarien | Cuts | LB-Gewinn | s/Szenario | s/Cut | MILPs/Szenario | s/MILP | "
              "Anteil unter | Anteil master | Anteil basis_mip |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for q in e["viertel"]:
            a = q["anteile"]
            z.append(f"| {q['bis_iteration']} | {q['zeit']:.0f} | {q['szenarien']} | {q['cuts']} | {q['lb_gewinn']:.4g} "
                     f"| {q['s_je_szenario']:.3f} | {q['s_je_cut']:.3f} | {q['milps_je_szenario']:.2f} | "
                     f"{q['s_je_milp']:.3f} | {a['unter']:.0%} | {a['master']:.0%} | {a['basis_mip']:.0%} |")
        if e["suche"]:
            z += ["", "Zentrierte Suche je Viertel: " + "; ".join(
                f"bis {q['bis_iteration']}: {q['ohne_verletzung']:.0%} der Vorschläge ohne Verletzung, Schritte "
                f"{q['schritte_median']}, Cut-Quote {q['cut_quote']:.0%}" for q in e["suche"])]
        z.append("")
    (ziel / "BERICHT.md").write_text("\n".join(z), encoding="utf-8")
    kurz = ", ".join(f"{arm}: LB {e['lb']:.6g} nach {e['aufbauzeit'] + e['zeit']:.0f}s (LB@1000s {e['lb_bei']['1000']:.6g})"
                     for arm, e in erg.items() if e.get("iterationen"))
    print(f"URTEIL WURZEL-DIAGNOSE {kurz}", flush=True)
    return erg


def alle(problem: str, s3: Path, instanz: str, ziel: Path | None, arme: tuple = ("rls", "orakel"),
         sigmen: list[float] | None = None) -> Path:
    """Arme parallel; mit `sigmen` je σ ein Orakel-Arm `orakel_s<σ>` (σ-Test 30.12.2026)."""
    ziel = ziel or BDD3 / "WURZEL_DIAGNOSE" / f"{dt.datetime.now():%Y%m%d-%H%M%S}_{problem}_{instanz}"
    ziel.mkdir(parents=True, exist_ok=True)
    laeufe = [("rls", "rls", None)] if "rls" in arme else []
    if "orakel" in arme:
        laeufe += [("orakel", "orakel", None)] if not sigmen else [(f"orakel_s{s:g}", "orakel", s) for s in sigmen]

    def lauf(l: tuple) -> int:
        name, arm, sigma = l
        alt = s3 / f"{instanz}__{arm}"
        befehl = [sys.executable, "-m", "netz_sslp.wurzel_diagnose", "einzel", problem, str(alt), str(ziel / name)]
        if sigma is not None:
            befehl += ["--sigma", str(sigma)]
        with open(ziel / f"{name}.log", "a", encoding="utf-8") as log:
            return subprocess.call(befehl, cwd=SSLP, stdout=log, stderr=subprocess.STDOUT)

    with ThreadPoolExecutor(max(1, len(laeufe))) as pool:
        rc = dict(zip((l[0] for l in laeufe), pool.map(lauf, laeufe)))
    print(f"Rückgaben {rc}", flush=True)
    bericht(ziel)
    return ziel


def main() -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="befehl", required=True)
    a = sp.add_parser("alle")
    a.add_argument("problem")
    a.add_argument("s3", type=Path)
    a.add_argument("instanz")
    a.add_argument("--ziel", type=Path)
    a.add_argument("--arme", default="rls,orakel")
    a.add_argument("--sigma", help="σ-Werte des Orakel-Arms, z. B. 0,0.03 (sonst der des Auftrags)")
    e = sp.add_parser("einzel")
    e.add_argument("problem")
    e.add_argument("alt", type=Path)
    e.add_argument("ziel", type=Path)
    e.add_argument("--sigma", type=float)
    b = sp.add_parser("bericht")
    b.add_argument("ziel", type=Path)
    b.add_argument("--dazu", type=Path, nargs="*", default=[])
    x = ap.parse_args()
    if x.befehl == "alle":
        sig = None if not x.sigma else [float(s) for s in x.sigma.split(",")]
        alle(x.problem, x.s3.resolve(), x.instanz, x.ziel, tuple(x.arme.split(",")), sig)
    elif x.befehl == "einzel":
        einzel(x.problem, x.alt.resolve(), x.ziel.resolve(), x.sigma)
    else:
        bericht(x.ziel.resolve(), [o.resolve() for o in x.dazu])


if __name__ == "__main__":
    main()
