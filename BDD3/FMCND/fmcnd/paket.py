"""FMCND-Paket für die WS08, Teil 1 (S0–S2): Replikation BDD3 (Rahmaniani et al. 2020) und Eichung RLS.

Plan, Regeln und Zielwerte: `today/plan-fmcnd-replikation.md` Abschnitt 7; Auftrag: `AUFTRAG_WS08.md`.

  S0  bestand    Daten-SHA, Umgebung; `speicher` misst je Verfahren die Spitze und leitet die Parallelzahl ab.
  S1  EF-Optima auf P und E (F-O2), Wurzel BD/BDD1/BDD3 in K1–K3 auf P mit Seeds 0–2 (Tab. 1; R2 ist darin
      enthalten), Regel wählt K*, Gate G-FMCND, dann Tab. 2 (Teilmenge r04/r05/r07, BDD3 K* und BD, 10 h, Seed 0).
  S2  RLS R1/R2 auf E (Seed 0, 2 h, Ziel 1 %), Regel wählt R*; Prüfung gegen die EF-Optima.
  Danach HALT (Ende Teil 1). S3/S4 (NLrb, Hauptlauf) folgen als Teil 2 nach dem Wort des Nutzers.

  python -m fmcnd.paket bestand
  python -m fmcnd.paket speicher [--zeit 600]
  python -m fmcnd.paket anlegen [--label fmcnd] [--saaten 0 1 2]
  python -m fmcnd.paket starten ergebnisse/<suite> [--parallel 48] [--fortsetzen]
  python -m fmcnd.paket auswerten ergebnisse/<suite>
  python -m fmcnd.paket rauch [--zeit 300]
Je Instanz laufen alle Arme gleichzeitig (verschränkt). Pausieren: Steuerprozess beenden; `--fortsetzen`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fmcnd.auftrag import KONFIG_BDD3

FMCND = Path(__file__).resolve().parents[1]
DATEN = FMCND / "daten" / "bcompose"
SHA_DATEI = FMCND / "daten" / "sha256.json"
ERGEBNISSE = FMCND / "ergebnisse"
NETZE = ["r04", "r05", "r06", "r07", "r08", "r09"]
VERH = [1, 3, 5, 7, 9]


def menge(netze, korr: str, sz: int) -> list[str]:
    return [f"{n}.{v}-c{korr}-s{sz}" for n in netze for v in VERH]


# Instanzmengen (vorab fest, Plan §7.1)
P = menge(NETZE, "0", 16)                                   # veröffentlicht (Paper): S1, S4
E = menge(["r04", "r05", "r07", "r08"], "0.2", 16)           # Entwicklung: S2, S3-Freigabe
L = menge(NETZE, "0.4", 32) + menge(NETZE, "0.6", 32)       # Lernen: nur S3 (Teil 2)
T = menge(NETZE, "0.8", 16)                                 # Test, frisch: nur S4 (Teil 2)
P_TAB2 = [i for i in P if i[:3] in ("r04", "r05", "r07")]
ZEIT_WURZEL, ZEIT_TAB2, ZEIT_TAB2_WURZEL, ZEIT_RLS = 3600.0, 36000.0, 18000.0, 7200.0
ZEIT_EF_P, ZEIT_EF_E = 14400.0, 7200.0

# Rahmaniani et al., OR 68(3) 2020, FMCND, Mittel über 5 Instanzen je Netz
PAPER_T1 = {  # Wurzel-LB-Lücke % (BD, BDD1, BDD3) und Zeit BDD3 s
    "r04": dict(BD=22.48, BDD1=19.52, BDD3=1.64, t=900.98), "r05": dict(BD=17.95, BDD1=13.17, BDD3=1.14, t=2160.62),
    "r06": dict(BD=20.96, BDD1=14.63, BDD3=9.72, t=2977.36), "r07": dict(BD=18.56, BDD1=16.50, BDD3=3.58, t=1048.47),
    "r08": dict(BD=20.57, BDD1=17.35, BDD3=7.12, t=2673.75), "r09": dict(BD=23.43, BDD1=16.99, BDD3=12.81, t=3681.55),
}
PAPER_T4 = {"r04": 0.77, "r05": 0.36, "r06": 3.61, "r07": 2.06, "r08": 2.59, "r09": 4.84}   # Wurzel-UB-Lücke BDD3 %
PAPER_T2 = {  # 10 h: Zeit s, Lücke %, gelöst (BD, BDD3)
    "r04": dict(BD=(6045.47, 1.08, 5), BDD3=(1233.76, 0.88, 5)),
    "r05": dict(BD=(21836.23, 8.40, 2), BDD3=(1994.71, 0.81, 5)),
    "r07": dict(BD=(25743.46, 6.03, 2), BDD3=(4956.88, 0.96, 5)),
}


# ---------------------------------------------------------------- S0 Bestand
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def daten_dateien() -> list[Path]:
    return sorted(DATEN.glob("*.dow")) + sorted((DATEN / "scenarios").glob("r*"))


def bestand(a) -> bool:
    """Prüft Daten (SHA-256 gegen daten/sha256.json; mit --schreiben neu anlegen), Umgebung und Ladbarkeit."""
    import gurobipy
    import numpy
    dateien = daten_dateien()
    ist = {str(p.relative_to(DATEN)).replace("\\", "/"): _sha(p) for p in dateien}
    if a.schreiben:
        SHA_DATEI.write_text(json.dumps(ist, indent=1, sort_keys=True), encoding="utf-8")
        print(f"{len(ist)} Hashes nach {SHA_DATEI.relative_to(FMCND)} geschrieben")
        return True
    soll = json.loads(SHA_DATEI.read_text(encoding="utf-8"))
    fehlt = sorted(set(soll) - set(ist))
    falsch = sorted(k for k in soll if k in ist and ist[k] != soll[k])
    from fmcnd.rls_wirt import InstanzF
    for n in P + E + L + T:
        InstanzF.laden(n)
    ok = not fehlt and not falsch and gurobipy.gurobi.version() == (10, 0, 3)
    print(f"Gurobi {gurobipy.gurobi.version()}, numpy {numpy.__version__}, Python {platform.python_version()}; "
          f"Daten {len(soll) - len(fehlt)}/{len(soll)} vorhanden, {len(falsch)} mit falschem SHA; "
          f"{len(P + E + L + T)} Instanzen ladbar")
    print("URTEIL S0-bestand:", "ok" if ok else f"halt fehlt={fehlt[:5]} falsch={falsch[:5]}")
    return ok


# ---------------------------------------------------------------- Aufträge
def _job(ordner: Path, auftrag: dict) -> Path:
    ordner.mkdir(parents=True, exist_ok=True)
    if not (ordner / "auftrag.json").exists():
        (ordner / "auftrag.json").write_text(json.dumps(auftrag, indent=1), encoding="utf-8")
    return ordner


def jobs_ef(suite: Path, meta: dict) -> list[Path]:
    return ([_job(suite / "EF" / i, dict(verfahren="ef", instanz=i, zeit=meta["zeit_ef_p"])) for i in meta["P"]]
            + [_job(suite / "EF" / i, dict(verfahren="ef", instanz=i, zeit=meta["zeit_ef_e"])) for i in meta["E"]])


def jobs_s1a(suite: Path, meta: dict) -> list[Path]:
    """Je Instanz und Seed die drei Konfigurationen nebeneinander (verschränkt)."""
    return [_job(suite / "S1a" / f"{i}__bdd3_{k}__s{s}",
                 dict(verfahren="bdd3", instanz=i, seed=s, konfig=k, variante="BDD3", zeit_wurzel=meta["zeit_wurzel"],
                      zeit_gesamt=meta["zeit_wurzel"]))
            for s in meta["saaten"] for i in meta["P"] for k in ("K1", "K2", "K3")]


def jobs_s1b(suite: Path, meta: dict, wahl: str) -> list[Path]:
    out = []
    for i in meta["P_TAB2"]:
        out.append(_job(suite / "S1b" / f"{i}__bdd3_{wahl}__s0",
                        dict(verfahren="bdd3", instanz=i, seed=0, konfig=wahl, variante="BDD3",
                             zeit_wurzel=meta["zeit_tab2_wurzel"], zeit_gesamt=meta["zeit_tab2"])))
        out.append(_job(suite / "S1b" / f"{i}__bd__s0",
                        dict(verfahren="bdd3", instanz=i, seed=0, konfig="K1", variante="BD",
                             zeit_wurzel=meta["zeit_tab2_wurzel"], zeit_gesamt=meta["zeit_tab2"])))
    return out


def jobs_s2(suite: Path, meta: dict) -> list[Path]:
    return [_job(suite / "S2" / f"{i}__rls_{r}__s0",
                 dict(verfahren="rls", instanz=i, seed=0, konfig=r, zeit=meta["zeit_rls"], ziel=0.01))
            for i in meta["E"] for r in ("R1", "R2")]


def fertig(job: Path) -> bool:
    try:
        return json.loads((job / "status.json").read_text(encoding="utf-8"))["ok"] and (job / "ergebnis.json").exists()
    except Exception:
        return False


def ausfuehren(jobs: list[Path], parallel: int, log: Path) -> dict:
    env = dict(os.environ, PYTHONUTF8="1")

    def eins(job: Path) -> int:
        with open(job / "stdout.log", "w", encoding="utf-8") as fh:
            r = subprocess.run([sys.executable, "-m", "fmcnd.auftrag", str(job)], cwd=FMCND, stdout=fh,
                               stderr=subprocess.STDOUT, env=env)
        zeile = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {job.parent.name}/{job.name}: Rückgabe {r.returncode}"
        print(zeile, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(zeile + "\n")
        return r.returncode

    offen = [j for j in jobs if not fertig(j)]
    print(f"{len(jobs) - len(offen)} fertig, {len(offen)} offen, {parallel} parallel", flush=True)
    with ThreadPoolExecutor(max_workers=max(1, parallel)) as ex:
        codes = list(ex.map(eins, offen))
    return {j.name: c for j, c in zip(offen, codes)}


# ---------------------------------------------------------------- Lesen und Regeln
def lesen(ordner: Path) -> list[dict]:
    out = []
    if not ordner.exists():
        return out
    for job in sorted(ordner.glob("*")):
        if fertig(job):
            e = json.loads((job / "ergebnis.json").read_text(encoding="utf-8"))
            e["_job"] = job.name
            out.append(e)
    return out


def optima(suite: Path) -> dict[str, dict]:
    """F-O2: EF-Wert je Instanz (Bestwert; `optimal` sagt, ob bewiesen)."""
    return {e["instanz"]: dict(wert=e["wert"], schranke=e["schranke"], optimal=e["optimal"])
            for e in lesen(suite / "EF") if e.get("wert") is not None}


def _gap(opt: dict | None, wert) -> float | None:
    if opt is None or wert is None or not math.isfinite(float(wert)):
        return None
    return 100.0 * (opt["wert"] - float(wert)) / abs(opt["wert"])


def _ubgap(opt: dict | None, wert) -> float | None:
    if opt is None or wert is None or not math.isfinite(float(wert)):
        return None
    return 100.0 * (float(wert) - opt["wert"]) / abs(opt["wert"])


def _median(je: dict[str, list[float]]) -> dict[str, float]:
    return {i: statistics.median(v) for i, v in je.items() if v}


def wurzel_tabelle(ea: list[dict], opt: dict, k: str) -> dict:
    """Je Variante BD/BDD1/BDD3: Median über Seeds je Instanz, dann Mittel je Netz. Dazu Zeit und UB von BDD3."""
    ek = [e for e in ea if e.get("konfig") == k]
    je = {v: {} for v in ("BD", "BDD1", "BDD3", "t", "UB")}
    for e in ek:
        w, o = e["wurzel"], opt.get(e["instanz"])
        for v in ("BD", "BDD1", "BDD3"):
            g = _gap(o, (w.get(v) or {}).get("LB"))
            if g is not None:
                je[v].setdefault(e["instanz"], []).append(g)
        if "BDD3" in w:
            je["t"].setdefault(e["instanz"], []).append(w["BDD3"]["zeit"])
            u = _ubgap(o, w["BDD3"].get("UB"))
            if u is not None:
                je["UB"].setdefault(e["instanz"], []).append(u)
    med = {v: _median(x) for v, x in je.items()}
    netz = {}
    for n in NETZE:
        inst = [i for i in P if i.startswith(n + ".")]
        netz[n] = {v: (statistics.mean(med[v][i] for i in inst) if all(i in med[v] for i in inst) else None)
                   for v in med}
    return dict(instanz=med, netz=netz, n=len(ek))


def regel_s1(ea: list[dict], opt: dict) -> dict:
    """Vorab festgelegt (Plan §7.2, S1).

    L_K(n) = Mittel über die 5 Instanzen des Netzes n der Mediane über die Seeds der BDD3-Wurzellücke zum EF-Wert.
    d(K) = Σ_n |ln(L_K(n) / L_Paper(n))| über r04–r09.
    Gültig: alle Netzwerte vorhanden und in jedem Netz BDD3 < BDD1 (Mittel).
    Wahl: K1 (wörtlich), wenn gültig und d(K1) <= 1,1 · min d; sonst K2, wenn gültig und d(K2) <= 1,1 · min d;
    sonst die gültige mit kleinstem d. Keine gültige: Halt.
    Gate G-FMCND (unabhängig von K, auf der Wahl): G1 BD je Netz innerhalb ±3 Prozentpunkten von Tab. 1;
    G2 Rangfolge BD > BDD1 > BDD3 in jedem Netz; G3 Mittel BDD3 <= 0,5 · Mittel BD. Verfehlt: Halt."""
    d, gueltig, info = {}, {}, {}
    for k in ("K1", "K2", "K3"):
        t = wurzel_tabelle(ea, opt, k)["netz"]
        voll = all(t[n]["BDD3"] is not None and t[n]["BDD1"] is not None for n in NETZE)
        if not voll:
            info[k] = dict(vollstaendig=False)
            continue
        d[k] = sum(abs(math.log(max(t[n]["BDD3"], 1e-3) / PAPER_T1[n]["BDD3"])) for n in NETZE)
        gueltig[k] = all(t[n]["BDD3"] < t[n]["BDD1"] for n in NETZE)
        info[k] = dict(vollstaendig=True, d=d[k], bdd3_unter_bdd1=gueltig[k],
                       bdd3=dict((n, t[n]["BDD3"]) for n in NETZE))
    kand = [k for k in ("K1", "K2", "K3") if gueltig.get(k)]
    if not kand:
        return dict(wahl=None, begruendung="keine gültige Konfiguration", d=d, info=info, gate=None)
    best = min(d[k] for k in kand)
    wahl = next((k for k in ("K1", "K2") if k in kand and d[k] <= 1.1 * best), None)
    wahl = wahl or min(kand, key=lambda k: d[k])
    grund = f"d({wahl}) = {d[wahl]:.3f}, min d = {best:.3f} (Vorrang K1, dann K2 innerhalb 10 %)"
    t = wurzel_tabelle(ea, opt, wahl)["netz"]
    g1 = {n: t[n]["BD"] - PAPER_T1[n]["BD"] for n in NETZE}
    g2 = {n: t[n]["BD"] > t[n]["BDD1"] > t[n]["BDD3"] for n in NETZE}
    m_bd, m_b3 = statistics.mean(t[n]["BD"] for n in NETZE), statistics.mean(t[n]["BDD3"] for n in NETZE)
    gate = dict(G1=all(abs(v) <= 3.0 for v in g1.values()), G1_abstand=g1, G2=all(g2.values()), G2_je_netz=g2,
                G3=m_b3 <= 0.5 * m_bd, G3_werte=(m_bd, m_b3))
    gate["bestanden"] = gate["G1"] and gate["G2"] and gate["G3"]
    return dict(wahl=wahl, begruendung=grund, d=d, info=info, gate=gate)


def _sgm(werte: list[float], shift: float = 10.0) -> float:
    return math.exp(statistics.mean(math.log(v + shift) for v in werte)) - shift


def regel_s2(es: list[dict], opt: dict, limit: float) -> dict:
    """Vorab festgelegt (Plan §7.2, S2). Maß: SGM (Shift 10 s) der Gesamtzeit auf E, ungelöst = Limit.
    R2 nur, wenn SGM(R2) <= 0,95 · SGM(R1); sonst R1 (C&L-Grundeinstellung). Prüfung: jede gelöste Instanz hat
    UB <= 1,01 · EF-Wert und UB >= EF-Schranke · (1 − 1e-6); Verletzung: Halt."""
    t = {r: {e["instanz"]: (e["zeit"] if e["geloest"] else limit) for e in es if e["konfig"] == r} for r in ("R1", "R2")}
    gem = sorted(set(t["R1"]) & set(t["R2"]))
    if not gem:
        return dict(wahl=None, begruendung="keine Ergebnisse")
    s1, s2 = _sgm([t["R1"][i] for i in gem]), _sgm([t["R2"][i] for i in gem])
    verstoss = []
    for e in es:
        o = opt.get(e["instanz"])
        if e["geloest"] and o is not None:
            if e["ub"] > 1.01 * o["wert"] + 1e-6 or e["ub"] < o["schranke"] * (1 - 1e-6) - 1e-6:
                verstoss.append((e["_job"], e["ub"], o["wert"], o["schranke"]))
    wahl = "R2" if s2 <= 0.95 * s1 else "R1"
    return dict(wahl=None if verstoss else wahl, sgm=dict(R1=s1, R2=s2), instanzen=len(gem), verstoss=verstoss,
                siege_R2=sum(t["R2"][i] < t["R1"][i] for i in gem),
                begruendung=("Prüfung verletzt" if verstoss else
                             f"SGM R2/R1 = {s2 / s1:.3f} ({'<=' if wahl == 'R2' else '>'} 0,95)"))


# ---------------------------------------------------------------- Ablauf
def anlegen(a) -> Path:
    import gurobipy
    import numpy
    jetzt = dt.datetime.now().astimezone()
    suite = ERGEBNISSE / f"{jetzt:%Y%m%d-%H%M%S}_{a.label}"
    meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv), saaten=a.saaten,
                P=a.instanzen or P, E=a.entwicklung or E,
                P_TAB2=P_TAB2 if a.instanzen is None else a.instanzen[:1],
                zeit_ef_p=a.zeit_ef, zeit_ef_e=min(a.zeit_ef, ZEIT_EF_E),
                zeit_wurzel=a.zeit_wurzel, zeit_tab2=a.zeit_tab2, zeit_tab2_wurzel=min(a.zeit_tab2 / 2, ZEIT_TAB2_WURZEL),
                zeit_rls=a.zeit_rls, python=platform.python_version(), numpy=numpy.__version__,
                gurobi=".".join(map(str, gurobipy.gurobi.version())),
                rechner=dict(system=platform.platform(), cpu=platform.machine(), kerne=os.cpu_count()))
    suite.mkdir(parents=True)
    (suite / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Suite {suite.relative_to(FMCND)} angelegt: P {len(meta['P'])}, E {len(meta['E'])}, Seeds {a.saaten}")
    return suite


def _urteil(suite: Path, zeile: str) -> None:
    print(zeile, flush=True)
    with open(suite / "URTEIL.txt", "a", encoding="utf-8") as fh:
        fh.write(zeile + "\n")


def starten(a) -> None:
    suite = Path(a.suite).resolve()
    meta = json.loads((suite / "meta.json").read_text(encoding="utf-8"))
    log = suite / "lauf.log"
    if getattr(a, "nur_s2", False):
        print("S2: RLS R1/R2 auf E (2 h, Seed 0) – nur Paket B", flush=True)
        s2 = jobs_s2(suite, meta)
        if not a.fortsetzen and any(fertig(j) for j in s2):
            sys.exit("Suite enthält fertige S2-Aufträge: mit --fortsetzen starten")
        ausfuehren(s2, a.parallel, log)
        if not all(map(fertig, s2)):
            _urteil(suite, "URTEIL S2: halt mindestens ein S2-Auftrag fehlgeschlagen")
            return
        ef_quelle = Path(a.ef_suite).resolve() if getattr(a, "ef_suite", None) else suite
        opt = optima(ef_quelle)
        r2 = regel_s2(lesen(suite / "S2"), opt, meta["zeit_rls"])
        (suite / "wahl_s2.json").write_text(json.dumps(r2, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
        bericht(suite, opt=opt)
        if r2["wahl"] is None:
            _urteil(suite, f"URTEIL S2: halt {r2['begruendung']}")
            return
        _urteil(suite, f"URTEIL S2: RLS={r2['wahl']} sgm_R1={r2['sgm']['R1']:.1f} sgm_R2={r2['sgm']['R2']:.1f}")
        print("HALT: Ende Paket B (RLS-Eichung S2). Paket C (NLrb) folgt gesondert.", flush=True)
        return

    ef, s1a = jobs_ef(suite, meta), jobs_s1a(suite, meta)
    if not a.fortsetzen and any(fertig(j) for j in ef + s1a):
        sys.exit("Suite enthält fertige Aufträge: mit --fortsetzen starten")

    print("S1: EF-Optima (P, E) und Wurzel K1–K3 (Tab. 1)", flush=True)
    ausfuehren(ef + s1a, a.parallel, log)
    if not all(map(fertig, ef + s1a)):
        _urteil(suite, "URTEIL S1: halt mindestens ein Auftrag fehlgeschlagen")
        return
    opt = optima(suite)
    r = regel_s1(lesen(suite / "S1a"), opt)
    (suite / "wahl_s1.json").write_text(json.dumps(r, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    bericht(suite)
    if r["wahl"] is None or not r["gate"]["bestanden"]:
        _urteil(suite, f"URTEIL S1: halt {'keine gültige K' if r['wahl'] is None else 'Gate G-FMCND verfehlt'}")
        return
    print(f"Regel S1: K* = {r['wahl']} ({r['begruendung']}); Gate bestanden", flush=True)

    if getattr(a, "nur_s1", False):
        print("S1b: Tab. 2 (BDD3 K* und BD, 10 h, Seed 0) – nur Paket A (ohne S2)", flush=True)
        s1b = jobs_s1b(suite, meta, r["wahl"])
        ausfuehren(s1b, a.parallel, log)
        if not all(map(fertig, s1b)):
            _urteil(suite, "URTEIL S1: halt mindestens ein S1b-Auftrag fehlgeschlagen")
            return
        eb = lesen(suite / "S1b")
        gel = sum(1 for e in eb if e["variante"] == "BDD3" and e["geloest"])
        _urteil(suite, f"URTEIL S1: K*={r['wahl']} d={r['d'][r['wahl']]:.3f} tab2={gel}/{len(meta['P_TAB2'])}")
        bericht(suite)
        print("HALT: Ende Paket A (S0–S1). Paket B (RLS-Eichung) folgt gesondert.", flush=True)
        return

    print("S1b: Tab. 2 (BDD3 K* und BD, 10 h, Seed 0) und S2: RLS R1/R2 auf E (2 h)", flush=True)
    s1b, s2 = jobs_s1b(suite, meta, r["wahl"]), jobs_s2(suite, meta)
    ausfuehren(s2 + s1b, a.parallel, log)              # S2 zuerst in der Warteschlange: kürzere Aufträge
    if not all(map(fertig, s2 + s1b)):
        _urteil(suite, "URTEIL S1/S2: halt mindestens ein Auftrag fehlgeschlagen")
        return
    eb = lesen(suite / "S1b")
    gel = sum(1 for e in eb if e["variante"] == "BDD3" and e["geloest"])
    _urteil(suite, f"URTEIL S1: K*={r['wahl']} d={r['d'][r['wahl']]:.3f} tab2={gel}/{len(meta['P_TAB2'])}")
    r2 = regel_s2(lesen(suite / "S2"), opt, meta["zeit_rls"])
    (suite / "wahl_s2.json").write_text(json.dumps(r2, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    bericht(suite)
    if r2["wahl"] is None:
        _urteil(suite, f"URTEIL S2: halt {r2['begruendung']}")
        return
    _urteil(suite, f"URTEIL S2: RLS={r2['wahl']} sgm={r2['sgm'][r2['wahl']]:.1f}")
    print("HALT: Ende Teil 1 (S0–S2). S3/S4 erst auf Wort des Nutzers.", flush=True)


def speicher(a) -> None:
    """S0-Speichermessung: je ein Auftrag BDD3 K3 (mit Baum), optional RLS R1, und EF auf der größten E-Instanz, gleichzeitig.
    Parallelzahl = min(60, ⌊0,7 · freier Speicher / (2 · größte Spitze)⌋), freier Speicher als --frei-gb."""
    jetzt = dt.datetime.now().astimezone()
    suite = ERGEBNISSE / f"{jetzt:%Y%m%d-%H%M%S}_speicher"
    i = a.instanz
    jobs = [_job(suite / f"{i}__bdd3_K3", dict(verfahren="bdd3", instanz=i, seed=0, konfig="K3", variante="BDD3",
                                               zeit_wurzel=a.zeit / 2, zeit_gesamt=a.zeit))]
    if not getattr(a, "nur_s1", False):
        jobs.append(_job(suite / f"{i}__rls_R1", dict(verfahren="rls", instanz=i, seed=0, konfig="R1", zeit=a.zeit, ziel=0.01)))
    jobs.append(_job(suite / f"{i}__ef", dict(verfahren="ef", instanz=i, zeit=a.zeit)))
    codes = ausfuehren(jobs, len(jobs), suite / "lauf.log")
    spitzen = {}
    for j in jobs:
        try:
            spitzen[j.name] = json.loads((j / "status.json").read_text(encoding="utf-8")).get("peak_rss_mib")
        except Exception:
            spitzen[j.name] = None
    groesste = max((v for v in spitzen.values() if v), default=None)
    par = None if not (groesste and a.frei_gb) else min(60, int(0.7 * a.frei_gb * 1024 / (2 * groesste)))
    (suite / "speicher.json").write_text(json.dumps(dict(spitzen_mib=spitzen, frei_gb=a.frei_gb, parallel=par,
                                                         rueckgaben=codes), indent=1), encoding="utf-8")
    print(json.dumps(dict(spitzen_mib=spitzen, parallel=par), ensure_ascii=False))
    print("URTEIL S0:", f"ok parallel={par}" if par and all(c == 0 for c in codes.values()) else "halt")


def rauch(a) -> None:
    """Kurzer Durchlauf aller Stufen auf zwei kleinen Instanzen (Zeitgrenzen `--zeit`): EF, S1a (1 Seed), Regel,
    S1b (eine Instanz), S2. Die Regeln laufen mit nur zwei Instanzen nicht vollständig; geprüft werden Ablauf,
    Aufträge und Bericht. Gate und Wahl werden für den Rauchtest übergangen (--wahl K1)."""
    import gurobipy
    import numpy
    jetzt = dt.datetime.now().astimezone()
    suite = ERGEBNISSE / f"{jetzt:%Y%m%d-%H%M%S}_rauch"
    suite.mkdir(parents=True)
    meta = dict(start=jetzt.isoformat(timespec="seconds"), saaten=[0], P=["r04.1-c0-s16"], E=["r04.3-c0.2-s16"],
                P_TAB2=["r04.1-c0-s16"], zeit_wurzel=a.zeit, zeit_tab2=a.zeit, zeit_tab2_wurzel=a.zeit / 2,
                zeit_rls=a.zeit, zeit_ef_p=a.zeit, zeit_ef_e=a.zeit, python=platform.python_version(), numpy=numpy.__version__,
                gurobi=".".join(map(str, gurobipy.gurobi.version())),
                rechner=dict(system=platform.platform(), cpu=platform.machine(), kerne=os.cpu_count()))
    (suite / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    log = suite / "lauf.log"
    codes = ausfuehren(jobs_ef(suite, meta) + jobs_s1a(suite, meta), a.parallel, log)
    jobs_b = jobs_s1b(suite, meta, "K1")
    if not getattr(a, "nur_s1", False):
        jobs_b += jobs_s2(suite, meta)
    codes.update(ausfuehren(jobs_b, a.parallel, log))
    opt = optima(suite)
    if not getattr(a, "nur_s1", False):
        r2 = regel_s2(lesen(suite / "S2"), opt, a.zeit)
        (suite / "wahl_s2.json").write_text(json.dumps(r2, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    bericht(suite)
    print("Rückgaben:", codes)
    print("Rauchtest", "ok" if all(c == 0 for c in codes.values()) else "FEHLER", "→", suite / "ERGEBNIS.md")
    if any(c != 0 for c in codes.values()):
        raise SystemExit(1)


# ---------------------------------------------------------------- Bericht
def _f(v, nk=2):
    return "–" if v is None else f"{v:,.{nk}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def bericht(suite: Path, opt: dict | None = None) -> None:
    meta = json.loads((suite / "meta.json").read_text(encoding="utf-8"))
    opt = opt if opt is not None else optima(suite)
    ea, eb, es = lesen(suite / "S1a"), lesen(suite / "S1b"), lesen(suite / "S2")
    ne = sum(1 for e in lesen(suite / "EF"))
    nopt = sum(1 for v in opt.values() if v["optimal"])
    z = [f"# FMCND-Paket {suite.name}", "",
         f"Gurobi {meta['gurobi']}, Python {meta['python']}, Rechner {meta['rechner']['system']} "
         f"({meta['rechner']['kerne']} logische Kerne). Lücken in % zum EF-Wert (F-O2), Zeiten in s. "
         "In Klammern Rahmaniani et al. (2020).", "",
         f"## EF (F-O2): {ne} fertig, {nopt} bewiesen optimal", ""]
    nicht = sorted(i for i, v in opt.items() if not v["optimal"])
    if nicht:
        z += ["Nicht bewiesen (Lücke zum EF-Wert ist dort eine Obergrenze der wahren Lücke): "
              + ", ".join(f"{i} ({_f(100 * (v['wert'] - v['schranke']) / v['wert'])} %)"
                          for i, v in ((i, opt[i]) for i in nicht)), ""]
    z += [f"## S1a: Wurzel (Tab. 1 und 4), {len(ea)} fertige Aufträge", "",
          "Je Instanz Median über die Seeds, je Netz Mittel über 5 Instanzen.", ""]
    for k in ("K1", "K2", "K3"):
        t = wurzel_tabelle(ea, opt, k)
        if not t["n"]:
            continue
        z += [f"### {k} ({', '.join(f'{a}={b}' for a, b in KONFIG_BDD3[k].items())})",
              "", "| Netz | BD | BDD1 | BDD3 | Zeit BDD3 | UB BDD3 |", "|---|---|---|---|---|---|"]
        for n in NETZE:
            w, p = t["netz"][n], PAPER_T1[n]
            if all(v is None for v in w.values()):
                continue
            z.append(f"| {n} | {_f(w['BD'])} ({_f(p['BD'])}) | {_f(w['BDD1'])} ({_f(p['BDD1'])}) | "
                     f"{_f(w['BDD3'])} ({_f(p['BDD3'])}) | {_f(w['t'], 0)} ({_f(p['t'], 0)}) | "
                     f"{_f(w['UB'])} ({_f(PAPER_T4[n])}) |")
        enden = [((e["wurzel"].get("BDD3") or {}).get("grund")) for e in ea if e.get("konfig") == k]
        z += ["", "Endgründe BDD3: " + ", ".join(f"{x} {enden.count(x)}" for x in sorted(set(enden), key=str)), ""]
        if len(meta["P"]) < 30:
            z += ["Je Instanz: " + ", ".join(f"{i} {_f(v)}" for i, v in t["instanz"]["BDD3"].items()), ""]
    if (suite / "wahl_s1.json").exists():
        r = json.loads((suite / "wahl_s1.json").read_text(encoding="utf-8"))
        z += ["### Regel S1 und Gate G-FMCND", "", "- d(K): " + ", ".join(f"{k} {_f(v, 3)}" for k, v in r["d"].items()),
              f"- **Wahl: {r['wahl']}** ({r['begruendung']})"]
        g = r.get("gate")
        if g:
            z += [f"- G1 BD ±3 pp: {'ja' if g['G1'] else 'nein'} ("
                  + ", ".join(f"{n} {_f(v)}" for n, v in g["G1_abstand"].items()) + ")",
                  f"- G2 BD > BDD1 > BDD3: {'ja' if g['G2'] else 'nein'}",
                  f"- G3 BDD3 <= ½ BD: {'ja' if g['G3'] else 'nein'} ({_f(g['G3_werte'][1])} gegen {_f(g['G3_werte'][0])})",
                  f"- **Gate: {'bestanden' if g['bestanden'] else 'verfehlt'}**"]
        z.append("")
    if eb:
        z += [f"## S1b: Tab. 2 (10 h, Seed 0), {len(eb)} fertige Aufträge", "",
              "| Netz | Verfahren | Zeit (gelöste) | Lücke | gelöst |", "|---|---|---|---|---|"]
        for n in ("r04", "r05", "r07"):
            for v in ("BD", "BDD3"):
                ev = [e for e in eb if e["instanz"].startswith(n + ".") and e["variante"] == v]
                if not ev:
                    continue
                gel = [e for e in ev if e["geloest"]]
                lu = [100 * e["luecke"] for e in ev if e.get("luecke") is not None]
                p = PAPER_T2[n][v]
                z.append(f"| {n} | {v} | {_f(statistics.mean(e['zeit'] for e in gel) if gel else None, 0)} "
                         f"({_f(p[0], 0)}) | {_f(statistics.mean(lu) if lu else None)} ({_f(p[1])}) | "
                         f"{len(gel)}/{len(ev)} ({p[2]}/5) |")
        z.append("")
    if es:
        z += [f"## S2: RLS auf E ({len(es)} fertige Aufträge, Grenze {_f(meta['zeit_rls'], 0)} s)", "",
              "| Kandidat | gelöst | SGM Gesamtzeit | Wurzel-LB-Lücke (Mittel) |", "|---|---|---|---|"]
        for r in ("R1", "R2"):
            er = [e for e in es if e["konfig"] == r]
            if not er:
                continue
            t = [e["zeit"] if e["geloest"] else meta["zeit_rls"] for e in er]
            wl = [g for g in (_gap(opt.get(e["instanz"]), e["wurzel"]["lb"]) for e in er) if g is not None]
            z.append(f"| {r} | {sum(e['geloest'] for e in er)}/{len(er)} | {_f(_sgm(t), 1)} | "
                     f"{_f(statistics.mean(wl) if wl else None)} |")
        if (suite / "wahl_s2.json").exists():
            r2 = json.loads((suite / "wahl_s2.json").read_text(encoding="utf-8"))
            z += ["", f"**Regel S2: {r2.get('wahl')}** ({r2.get('begruendung')})"]
        z += ["", "### Einzelinstanzen S2", "",
              "| Instanz | R1 Zeit (s) | R1 gel. | R1 Wurzel-LB % | R2 Zeit (s) | R2 gel. | R2 Wurzel-LB % |",
              "|---|---:|---|---:|---:|---|---:|"]
        je_r = {(e["instanz"], e["konfig"]): e for e in es}
        for i in sorted({e["instanz"] for e in es}):
            e1, e2 = je_r.get((i, "R1")), je_r.get((i, "R2"))
            z.append(
                f"| {i} | {_f(e1['zeit'], 1) if e1 else '–'} | {('ja' if e1['geloest'] else 'nein') if e1 else '–'} | "
                f"{_f(_gap(opt.get(i), e1['wurzel']['lb'])) if e1 else '–'} | "
                f"{_f(e2['zeit'], 1) if e2 else '–'} | {('ja' if e2['geloest'] else 'nein') if e2 else '–'} | "
                f"{_f(_gap(opt.get(i), e2['wurzel']['lb'])) if e2 else '–'} |"
            )
        z.append("")
    if (suite / "URTEIL.txt").exists():
        z += ["## Urteile", "", "```", (suite / "URTEIL.txt").read_text(encoding="utf-8").strip(), "```", ""]
    (suite / "ERGEBNIS.md").write_text("\n".join(z) + "\n", encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("bestand")
    q.add_argument("--schreiben", action="store_true", help="Hashes neu anlegen (nur auf dem Mac)")
    q = sub.add_parser("speicher")
    q.add_argument("--instanz", default="r08.9-c0.2-s16")
    q.add_argument("--zeit", type=float, default=600.0)
    q.add_argument("--frei-gb", type=float, default=None)
    q.add_argument("--nur-s1", action="store_true", help="Paket A: nur BDD3 K3 und EF messen (ohne RLS)")
    q = sub.add_parser("anlegen")
    q.add_argument("--label", default="fmcnd")
    q.add_argument("--saaten", type=int, nargs="+", default=[0, 1, 2])
    q.add_argument("--instanzen", nargs="+", default=None, help="nur zum Testen (Standard: P)")
    q.add_argument("--entwicklung", nargs="+", default=None, help="nur zum Testen (Standard: E)")
    q.add_argument("--zeit-wurzel", type=float, default=ZEIT_WURZEL)
    q.add_argument("--zeit-tab2", type=float, default=ZEIT_TAB2)
    q.add_argument("--zeit-rls", type=float, default=ZEIT_RLS)
    q.add_argument("--zeit-ef", type=float, default=ZEIT_EF_P)
    q = sub.add_parser("starten")
    q.add_argument("suite")
    q.add_argument("--parallel", type=int, default=48)
    q.add_argument("--fortsetzen", action="store_true")
    q.add_argument("--nur-s1", action="store_true", help="Paket A: nur S1 (EF, S1a, Gate, S1b/Tab. 2), dann HALT")
    q.add_argument("--nur-s2", action="store_true", help="Paket B: nur S2 (RLS-Eichung R1/R2 auf E), dann HALT")
    q.add_argument("--ef-suite", default=None, help="Paket A Suite-Ordner mit fertigen EF-Optima für S2-Prüfung")
    q = sub.add_parser("auswerten")
    q.add_argument("suite")
    q = sub.add_parser("rauch")
    q.add_argument("--zeit", type=float, default=300.0)
    q.add_argument("--parallel", type=int, default=4)
    q.add_argument("--nur-s1", action="store_true", help="Paket A: Rauchtest nur für EF, S1a und S1b (ohne RLS)")
    a = p.parse_args()
    if a.cmd == "bestand":
        sys.exit(0 if bestand(a) else 1)
    elif a.cmd == "speicher":
        speicher(a)
    elif a.cmd == "anlegen":
        anlegen(a)
    elif a.cmd == "rauch":
        rauch(a)
    elif a.cmd == "starten":
        starten(a)
    else:
        bericht(Path(a.suite).resolve())
        print(Path(a.suite).resolve() / "ERGEBNIS.md")


if __name__ == "__main__":
    main()
