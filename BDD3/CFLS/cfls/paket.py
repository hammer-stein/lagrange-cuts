"""CFL-S-Paket für die WS08: Replikation BDD3 (Rahmaniani et al. 2020) und RLS (Chen & Luedtke 2022).

Ablauf (today/plan-cfls-replikation.md, Abschnitte 4–5):
  Stufe A  Wurzel (Tab. 1 und 4): BDD3 in den Konfigurationen K1, K2, K3 auf allen 16 Bodur-Instanzen, Seeds 0–2,
           `paper_root` (1 h). Danach wählt die vorab festgelegte Regel (`regel`) die Konfiguration K*.
  Stufe B  Gesamtlauf (Tab. 2): BDD3 mit K* (`paper_full`: 10 h, Wurzel <= 5 h, Ziel 1 %) und RLS (LBC-Einstellung,
           dann B&C bis 1 %, 10 h), alle 16 Instanzen, Seeds 0–2.
Je Instanz laufen alle Arme gleichzeitig (gleiche Last). Jeder Auftrag im eigenen Ordner (cfls.auftrag).

  python -m cfls.paket anlegen [--label cfls] [--saaten 0 1 2] [--instanzen alle]
  python -m cfls.paket starten ergebnisse/<suite> [--parallel 48] [--fortsetzen]
  python -m cfls.paket auswerten ergebnisse/<suite>
  python -m cfls.paket rauch [--instanz cap101] [--zeit 600]      # kurzer Rauchtest auf einer echten Instanz
Pausieren: den Steuerprozess beenden; laufende Aufträge laufen zu Ende. `--fortsetzen` überspringt fertige Aufträge.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import platform
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CFLS = Path(__file__).resolve().parents[1]
ERGEBNISSE = CFLS / "ergebnisse"
INSTANZEN = [f"cap{g}{k}" for g in (10, 11, 12, 13) for k in (1, 2, 3, 4)]
GRUPPEN = {"101–104": INSTANZEN[0:4], "111–114": INSTANZEN[4:8], "121–124": INSTANZEN[8:12], "131–134": INSTANZEN[12:16]}
ZEIT_B = 36000.0

# Rahmaniani et al., OR 68(3) 2020, CFL-S, Gruppenmittel
PAPER_T1 = {  # Wurzel-LB-Lücke in % und Zeit in s: BD, BDD1, BDD3
    "101–104": dict(BD=22.63, BDD1=21.38, BDD3=1.03, t_BDD3=696.72),
    "111–114": dict(BD=8.45, BDD1=7.73, BDD3=1.05, t_BDD3=1582.18),
    "121–124": dict(BD=19.23, BDD1=18.38, BDD3=1.51, t_BDD3=3003.90),
    "131–134": dict(BD=24.14, BDD1=23.76, BDD3=2.32, t_BDD3=2229.10),
}
PAPER_T4 = {"101–104": 0.07, "111–114": 0.06, "121–124": 0.08, "131–134": 1.41}       # Wurzel-UB-Lücke BDD3 in %
PAPER_T2 = {  # BDD3 Gesamtlauf: Zeit s, Lücke %, gelöst; BD: gelöst
    "101–104": dict(t=1100.41, luecke=0.75, geloest="4/4", BD="0/4"),
    "111–114": dict(t=2489.96, luecke=0.94, geloest="4/4", BD="0/4"),
    "121–124": dict(t=4278.08, luecke=1.04, geloest="4/4", BD="0/4"),
    "131–134": dict(t=18803.08, luecke=1.10, geloest="3/4", BD="0/4"),
}


# ---------------------------------------------------------------- Anlegen
def _job(ordner: Path, auftrag: dict) -> Path:
    ordner.mkdir(parents=True, exist_ok=True)
    if not (ordner / "auftrag.json").exists():
        (ordner / "auftrag.json").write_text(json.dumps(auftrag, indent=1), encoding="utf-8")
    return ordner


def _n(i: str) -> str:
    """Ordnername einer Instanz (synthetic:5,6,3,0 → synthetic_5_6_3_0; Windows verbietet ':')."""
    return i.replace(":", "_").replace(",", "_")


def jobs_a(suite: Path, meta: dict) -> list[Path]:
    konfigs = meta.get("konfigs") or ["K1", "K2", "K3"]
    extra = {"gurobi_major": int(meta["gurobi_major"])} if meta.get("gurobi_major") is not None else {}
    return [_job(suite / "A" / f"{_n(i)}__bdd3_{k}__s{s}",
                 dict(verfahren="bdd3", instanz=i, seed=s, konfig=k, ressourcen="paper_root", **extra))
            for s in meta["saaten"] for i in meta["instanzen"] for k in konfigs]


def jobs_b(suite: Path, meta: dict, wahl: str) -> list[Path]:
    """S1b (Tab. 2): BDD3 K* mit `paper_full` (10 h, Wurzel <= 5 h, Ziel 1 %), nur die erste Saat der Suite. RLS gehört
    nicht hierher (Eichung S2, 10-h-Läufe im Hauptlauf S4; Plan §8.2)."""
    s = meta["saaten"][0]
    extra = {"gurobi_major": int(meta["gurobi_major"])} if meta.get("gurobi_major") is not None else {}
    return [_job(suite / "B" / f"{_n(i)}__bdd3_{wahl}__s{s}",
                 dict(verfahren="bdd3", instanz=i, seed=s, konfig=wahl, ressourcen="paper_full", **extra))
            for i in meta["instanzen"]]


def anlegen(a) -> Path:
    import gurobipy
    import numpy
    jetzt = dt.datetime.now().astimezone()
    suite = ERGEBNISSE / f"{jetzt:%Y%m%d-%H%M%S}_{a.label}"
    meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv),
                instanzen=INSTANZEN if a.instanzen == ["alle"] else a.instanzen, saaten=a.saaten,
                konfigs=a.konfigs, gurobi_major=a.gurobi_major, zeit_b=a.zeit_b,
                python=platform.python_version(), numpy=numpy.__version__,
                gurobi=".".join(map(str, gurobipy.gurobi.version())),
                rechner=dict(system=platform.platform(), cpu=platform.machine(), kerne=os.cpu_count()))
    suite.mkdir(parents=True)
    (suite / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    n = len(jobs_a(suite, meta))
    print(f"Suite {suite.relative_to(CFLS)}: Stufe A mit {n} Aufträgen angelegt; Stufe B folgt nach der Regel.")
    return suite


# ---------------------------------------------------------------- Ausführen
def urteil(suite: Path, stufe: str, text: str) -> str:
    """Maschinenlesbare Zeile „URTEIL <Stufe>: …“ (gemeinsamer Teil): ausgeben und an URTEIL.txt anhängen."""
    zeile = f"URTEIL {stufe}: {text}"
    with open(suite / "URTEIL.txt", "a", encoding="utf-8") as fh:
        fh.write(f"{dt.datetime.now().astimezone().isoformat(timespec='seconds')} {zeile}\n")
    print(zeile, flush=True)
    return zeile


def fertig(job: Path) -> bool:
    try:
        return json.loads((job / "status.json").read_text())["ok"] and (job / "ergebnis.json").exists()
    except Exception:
        return False


def ausfuehren(jobs: list[Path], parallel: int, log: Path) -> dict:
    env = dict(os.environ, PYTHONUTF8="1")

    def eins(job: Path) -> int:
        with open(job / "stdout.log", "w", encoding="utf-8") as fh:
            r = subprocess.run([sys.executable, "-m", "cfls.auftrag", str(job)], cwd=CFLS, stdout=fh,
                               stderr=subprocess.STDOUT, env=env)
        zeile = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {job.parent.name}/{job.name}: Rückgabe {r.returncode}"
        print(zeile, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(zeile + "\n")
        return r.returncode

    offen = [j for j in jobs if not fertig(j)]
    print(f"{len(jobs) - len(offen)} fertig, {len(offen)} offen, {parallel} parallel", flush=True)
    with ThreadPoolExecutor(max_workers=parallel) as ex:
        codes = list(ex.map(eins, offen))
    return {j.name: c for j, c in zip(offen, codes)}


def starten(a) -> None:
    suite = Path(a.suite).resolve()
    meta = json.loads((suite / "meta.json").read_text(encoding="utf-8"))
    log = suite / "lauf.log"
    if a.nur_b:
        if not a.wahl:
            sys.exit("--nur-b benötigt --wahl (z. B. --wahl K3)")
        jb = jobs_b(suite, meta, a.wahl)
        if not a.fortsetzen and any(fertig(j) for j in jb):
            sys.exit("Suite enthält fertige B-Aufträge: mit --fortsetzen starten")
        print(f"S1b (Gesamtlauf BDD3 {a.wahl}, Tab. 2, ohne Stufe A)", flush=True)
        ausfuehren(jb, a.parallel, log)
        bericht(suite)
        if not all(fertig(j) for j in jb):
            urteil(suite, "S1b", "halt unvollständige Tab.-2-Aufträge")
            return
        eb = lesen(suite / "B")
        n_gel = sum(1 for e in eb if e.get("geloest"))
        urteil(suite, "S1b", f"K*={a.wahl} tab2={n_gel}/{len(jb)}"
               + ("" if n_gel >= len(jb) - 2 else " (unter Ziel 14/16, kein Halt)"))
        print(f"fertig: {suite / 'ERGEBNIS.md'}", flush=True)
        return
    ja = jobs_a(suite, meta)
    if not a.fortsetzen and any(fertig(j) for j in ja + list((suite / "B").glob("*"))):
        sys.exit("Suite enthält fertige Aufträge: mit --fortsetzen starten")
    print("Stufe A (Wurzel, Tab. 1/4)", flush=True)
    ausfuehren(ja, a.parallel, log)
    r = regel(lesen(suite / "A"))
    if a.wahl:                                   # nur Rauchtest (synthetische Instanzen ohne Gruppen)
        r.update(wahl=a.wahl, begruendung="erzwungen (Rauchtest)")
    (suite / "wahl.json").write_text(json.dumps(r, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    bericht(suite)
    if a.nur_a:
        n_ok = sum(1 for j in ja if fertig(j))
        urteil(suite, "S1a", f"fertig {n_ok}/{len(ja)} (nur Stufe A, ERGEBNIS.md)")
        return
    if r["wahl"] is None:
        urteil(suite, "S1", "halt keine gültige Konfiguration (wahl.json, ERGEBNIS.md)")
        return
    print(f"Regel: K* = {r['wahl']} ({r['begruendung']})", flush=True)
    print("S1b (Gesamtlauf BDD3 K*, Tab. 2)", flush=True)
    jb = jobs_b(suite, meta, r["wahl"])
    ausfuehren(jb, a.parallel, log)
    bericht(suite)
    if not all(fertig(j) for j in jb):
        urteil(suite, "S1", "halt unvollständige Tab.-2-Aufträge")
        return
    eb = lesen(suite / "B")
    n_gel = sum(1 for e in eb if e.get("geloest"))
    urteil(suite, "S1", f"K*={r['wahl']} d={r['d'].get(r['wahl'], float('nan')):.3f} tab2={n_gel}/{len(jb)}"
           + ("" if n_gel >= len(jb) - 2 else " (unter Ziel 14/16, kein Halt)"))
    print(f"fertig: {suite / 'ERGEBNIS.md'}", flush=True)


def rauch(a) -> None:
    """Rauchtest auf einer echten Instanz mit kurzen Grenzen: BDD3 K2 (`smoke_original`: 600 s, Wurzel 300 s, mit
    Baum) und RLS (a.zeit s mit B&C), gleichzeitig. Prüft Daten, Orakel, beide Wirte und den Baum."""
    import gurobipy
    jetzt = dt.datetime.now().astimezone()
    suite = ERGEBNISSE / f"{jetzt:%Y%m%d-%H%M%S}_rauch_{_n(a.instanz)}"
    suite.mkdir(parents=True)
    meta = dict(start=jetzt.isoformat(timespec="seconds"), instanzen=[a.instanz], saaten=[0], zeit_b=a.zeit,
                gurobi=".".join(map(str, gurobipy.gurobi.version())), python=platform.python_version(),
                rechner=dict(system=platform.platform(), cpu=platform.machine(), kerne=os.cpu_count()))
    (suite / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    jobs = [_job(suite / "A" / f"{_n(a.instanz)}__bdd3_K2__s0",
                 dict(verfahren="bdd3", instanz=a.instanz, seed=0, konfig="K2", ressourcen="smoke_original")),
            _job(suite / "B" / f"{_n(a.instanz)}__rls__s0",
                 dict(verfahren="rls", instanz=a.instanz, seed=0, zeit=a.zeit, ziel=0.01))]
    codes = ausfuehren(jobs, 2, suite / "lauf.log")
    for j in jobs:
        if fertig(j):
            e = json.loads((j / "ergebnis.json").read_text(encoding="utf-8"))
            w = e.get("wurzel") or {}
            wl = w.get("BDD3", {}).get("gap_lb_prozent") if e["verfahren"] == "bdd3" else w.get("gap_lb_prozent")
            print(f"{j.parent.name}/{j.name}: Status {e['status']}, Zeit {e['zeit']:.0f} s, Wurzel-LB-Lücke {wl}, "
                  f"End-LB-Lücke {e['gap_lb_orakel']}, End-UB-Lücke {e['gap_ub_orakel']}")
        else:
            print(f"{j.parent.name}/{j.name}: FEHLER (status.json, stdout.log)")
    print("Rückgaben:", codes)


# ---------------------------------------------------------------- Auswerten
def lesen(ordner: Path) -> list[dict]:
    out = []
    for job in sorted(ordner.glob("*")):
        if fertig(job):
            e = json.loads((job / "ergebnis.json").read_text(encoding="utf-8"))
            e["_job"] = job.name
            out.append(e)
    return out


def _median_je_instanz(erg: list[dict], wert) -> dict[str, float]:
    je: dict[str, list[float]] = {}
    for e in erg:
        v = wert(e)
        if v is not None:
            je.setdefault(e["instanz"], []).append(float(v))
    return {i: statistics.median(v) for i, v in je.items()}


def _gruppenmittel(je: dict[str, float], teilmenge: bool = False) -> dict[str, float | None]:
    out = {}
    for g, inst in GRUPPEN.items():
        vals = [je[i] for i in inst if i in je]
        ok = bool(vals) if teilmenge else (len(vals) == len(inst))
        out[g] = statistics.mean(vals) if ok else None
    return out


def _wv(e, variante, feld):
    return (e.get("wurzel") or {}).get(variante, {}).get(feld)


def regel(erg_a: list[dict]) -> dict:
    """Vorab festgelegte Regel (Plan, Abschnitt 4), auf allen 16 Instanzen und den Seeds der Suite.

    L_K(i) = Median über die Seeds der BDD3-Wurzellücke zum Orakel; je Gruppe Mittel über die 4 Instanzen.
    d(K) = Σ_Gruppen |ln(L_K / L_Paper)| mit L_Paper aus Tab. 1.
    Gültig ist K, wenn (a) BDD3 bei allen 16 Instanzen unter BDD1 liegt (Mediane) und (b) die mittlere Wurzel-UB-
    Lücke jeder Gruppe höchstens 1,5 % beträgt (Tab. 4: höchstens 1,41 %).
    Wahl: K2 (wörtlich), wenn gültig und d(K2) <= 1,1 · min d der gültigen. Sonst die gültige mit kleinstem d; liegen
    K1 und K3 vorn und innerhalb von 10 %, gewinnt K3 (nur eine Abweichung vom Paper). Keine gültige: Halt."""
    d, gueltig, info = {}, {}, {}
    for k in ("K1", "K2", "K3"):
        ek = [e for e in erg_a if e.get("konfig") == k]
        lb3 = _median_je_instanz(ek, lambda e: _wv(e, "BDD3", "gap_lb_prozent"))
        lb1 = _median_je_instanz(ek, lambda e: _wv(e, "BDD1", "gap_lb_prozent"))
        ub3 = _median_je_instanz(ek, lambda e: _wv(e, "BDD3", "gap_ub_prozent"))
        g3, gub = _gruppenmittel(lb3), _gruppenmittel(ub3)
        vollstaendig = all(v is not None for v in g3.values()) and all(v is not None for v in gub.values())
        if not vollstaendig:
            info[k] = dict(vollstaendig=False)
            continue
        d[k] = sum(abs(math.log(max(g3[g], 1e-6) / PAPER_T1[g]["BDD3"])) for g in GRUPPEN)
        a_ok = all(lb3[i] < lb1[i] for i in lb3 if i in lb1)
        b_ok = all(gub[g] <= 1.5 for g in GRUPPEN)
        gueltig[k] = a_ok and b_ok
        info[k] = dict(vollstaendig=True, d=d[k], a_bdd3_unter_bdd1=a_ok, b_ub_hoechstens_1_5=b_ok,
                       gruppen_lb=g3, gruppen_ub=gub)
    kand = sorted((k for k in d if gueltig[k]), key=lambda k: d[k])
    if not kand:
        return dict(wahl=None, begruendung="keine gültige Konfiguration", d=d, info=info)
    best = d[kand[0]]
    if "K2" in kand and d["K2"] <= 1.1 * best:
        wahl, grund = "K2", f"wörtlich, d(K2) = {d['K2']:.3f} <= 1,1 · {best:.3f}"
    elif kand[0] in ("K1", "K3") and {"K1", "K3"} <= set(kand) and max(d["K1"], d["K3"]) <= 1.1 * best:
        wahl, grund = "K3", f"K1 und K3 innerhalb 10 % (d = {d['K1']:.3f} / {d['K3']:.3f}), K3 weicht weniger ab"
    else:
        wahl, grund = kand[0], f"kleinstes d = {best:.3f}"
    return dict(wahl=wahl, begruendung=grund, d=d, info=info)


def _f(v, nk=2):
    return "–" if v is None else f"{v:,.{nk}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _sgm(werte: list[float], shift: float = 10.0) -> float:
    return math.exp(statistics.mean(math.log(v + shift) for v in werte)) - shift


def bericht(suite: Path) -> None:
    meta = json.loads((suite / "meta.json").read_text(encoding="utf-8"))
    ea = lesen(suite / "A") if (suite / "A").exists() else []
    eb = lesen(suite / "B") if (suite / "B").exists() else []
    teil = set(meta.get("instanzen") or INSTANZEN) != set(INSTANZEN)
    z = [f"# CFL-S-Paket {suite.name}", "",
         f"Gurobi {meta['gurobi']}, Python {meta['python']}, Rechner {meta['rechner']['system']} "
         f"({meta['rechner']['kerne']} logische Kerne). Seeds {meta['saaten']}. Lücken zum Orakel in %, Zeiten in s. "
         "In Klammern Rahmaniani et al. (2020).", "",
         f"## Stufe A: Wurzel (Tab. 1 und 4), {len(ea)} fertige Aufträge", "",
         "Je Instanz Median über die Seeds, je Gruppe Mittel über "
         + ("vorhandene Instanzen (Teilmenge)." if teil else "4 Instanzen."), ""]
    for k in ("K1", "K2", "K3"):
        ek = [e for e in ea if e.get("konfig") == k]
        if not ek:
            continue
        z += [f"### {k} (δ₀ {ek[0].get('delta0')}, Profil {ek[0].get('profil')})", "",
              "| Gruppe | n | BD | BDD1 | BDD3 | Zeit BDD3 | UB BDD3 | Ende BDD3 |", "|---|---|---|---|---|---|---|---|"]
        spalten = {v: _gruppenmittel(_median_je_instanz(ek, lambda e, v=v: _wv(e, v, "gap_lb_prozent")), teilmenge=teil)
                   for v in ("BD", "BDD1", "BDD3")}
        zt = _gruppenmittel(_median_je_instanz(ek, lambda e: _wv(e, "BDD3", "zeit_s")), teilmenge=teil)
        ub = _gruppenmittel(_median_je_instanz(ek, lambda e: _wv(e, "BDD3", "gap_ub_prozent")), teilmenge=teil)
        for g in GRUPPEN:
            vorh = sorted({e["instanz"] for e in ek if e["instanz"] in GRUPPEN[g]})
            enden = [_wv(e, "BDD3", "ende") for e in ek if e["instanz"] in GRUPPEN[g]]
            ende = ", ".join(f"{x} {enden.count(x)}" for x in sorted(set(enden), key=str))
            p = PAPER_T1[g]
            z.append(f"| {g} | {len(vorh)}/4 | {_f(spalten['BD'][g])} ({_f(p['BD'])}) | "
                     f"{_f(spalten['BDD1'][g])} ({_f(p['BDD1'])}) | {_f(spalten['BDD3'][g])} ({_f(p['BDD3'])}) | "
                     f"{_f(zt[g], 0)} ({_f(p['t_BDD3'], 0)}) | {_f(ub[g])} ({_f(PAPER_T4[g])}) | {ende} |")
        z.append("")
        if teil:
            z += ["| Instanz | BD | BDD1 | BDD3 LB | Zeit | UB BDD3 | Ende |", "|---|---|---|---|---|---|---|"]
            for i in meta["instanzen"]:
                ei = [e for e in ek if e["instanz"] == i]
                if not ei:
                    continue
                med = lambda fn: statistics.median(v for v in (fn(e) for e in ei) if v is not None) if any(fn(e) is not None for e in ei) else None
                enden = [_wv(e, "BDD3", "ende") for e in ei]
                ende = ", ".join(f"{x} {enden.count(x)}" for x in sorted(set(enden), key=str))
                z.append(f"| {i} | {_f(med(lambda e: _wv(e, 'BD', 'gap_lb_prozent')))} | "
                         f"{_f(med(lambda e: _wv(e, 'BDD1', 'gap_lb_prozent')))} | "
                         f"{_f(med(lambda e: _wv(e, 'BDD3', 'gap_lb_prozent')))} | "
                         f"{_f(med(lambda e: _wv(e, 'BDD3', 'zeit_s')), 0)} | "
                         f"{_f(med(lambda e: _wv(e, 'BDD3', 'gap_ub_prozent')))} | {ende} |")
            z.append("")
    if (suite / "wahl.json").exists():
        r = json.loads((suite / "wahl.json").read_text(encoding="utf-8"))
        z += ["### Regel", "", f"- d(K): " + ", ".join(f"{k} {_f(v, 3)}" for k, v in r["d"].items()),
              *[f"- {k}: " + ("unvollständig" if not v.get("vollstaendig") else
                              f"(a) BDD3 < BDD1 überall: {'ja' if v['a_bdd3_unter_bdd1'] else 'nein'}, "
                              f"(b) UB ≤ 1,5 %: {'ja' if v['b_ub_hoechstens_1_5'] else 'nein'}")
                for k, v in r["info"].items()],
              f"- **Wahl: {r['wahl']}** ({r['begruendung']})", ""]
    if eb:
        z += [f"## Stufe B: Gesamtlauf (Tab. 2), {len(eb)} fertige Aufträge", "",
              "Zeit = Mittel über gelöste Läufe (Ziel 1 %); Lücke = Mittel der Endlücke (UB − LB)/UB über alle Läufe; "
              "gelöst je Seed.", "",
              "| Gruppe | BDD3 Zeit | BDD3 Lücke | BDD3 gelöst | RLS Zeit | RLS Lücke | RLS gelöst | RLS Wurzel-LB |",
              "|---|---|---|---|---|---|---|---|"]
        for g, inst in GRUPPEN.items():
            zeile = [g]
            for v in ("bdd3", "rls"):
                ev = [e for e in eb if e["verfahren"] == v and e["instanz"] in inst]
                gel = [e for e in ev if e.get("geloest")]
                je_seed = "/".join(str(sum(1 for e in ev if e["seed"] == s and e.get("geloest")))
                                   for s in meta["saaten"])
                luecken = [100 * e["luecke"] for e in ev if e.get("luecke") is not None]
                p = PAPER_T2[g] if v == "bdd3" else None
                zeile += [f"{_f(statistics.mean(e['zeit'] for e in gel) if gel else None, 0)}"
                          + (f" ({_f(p['t'], 0)})" if p else ""),
                          f"{_f(statistics.mean(luecken) if luecken else None)}" + (f" ({_f(p['luecke'])})" if p else ""),
                          f"{je_seed} von 4" + (f" ({p['geloest']})" if p else "")]
            wl = [e["wurzel"].get("gap_lb_prozent") for e in eb if e["verfahren"] == "rls" and e["instanz"] in inst]
            wl = [w for w in wl if w is not None]
            zeile.append(_f(statistics.mean(wl) if wl else None))
            z.append("| " + " | ".join(zeile) + " |")
        z += ["", "### Einzelinstanzen (Stufe B)", "",
              "| Instanz | Verfahren | Konfig | Status | Zeit (s) | Endlücke % | LB-Orakel % | UB-Orakel % | gelöst |",
              "|---|---|---|---|---|---|---|---|---|"]
        for e in sorted(eb, key=lambda x: (x["instanz"], x["verfahren"], x["seed"])):
            l_pct = 100 * e["luecke"] if e.get("luecke") is not None else None
            z.append(f"| {e['instanz']} | {e['verfahren']} | {e.get('konfig', '–')} | {e.get('status', '–')} | "
                     f"{_f(e.get('zeit'), 0)} | {_f(l_pct)} | {_f(e.get('gap_lb_orakel'))} | "
                     f"{_f(e.get('gap_ub_orakel'))} | {'ja' if e.get('geloest') else 'nein'} |")
        z += ["", "### RLS gegen BDD3 (Gesamtzeit, ungelöst = 36.000 s)", "",
              "| Seed | Paare | SGM RLS / BDD3 (Shift 10 s) | RLS schneller |", "|---|---|---|---|"]
        for s in meta["saaten"]:
            paare = []
            for i in meta["instanzen"]:
                a = [e for e in eb if e["verfahren"] == "bdd3" and e["instanz"] == i and e["seed"] == s]
                b = [e for e in eb if e["verfahren"] == "rls" and e["instanz"] == i and e["seed"] == s]
                if a and b:
                    t = lambda e: e["zeit"] if e.get("geloest") else meta["zeit_b"]
                    paare.append((t(a[0]), t(b[0])))
            if paare:
                q = _sgm([b for _, b in paare]) / _sgm([a for a, _ in paare])
                z.append(f"| {s} | {len(paare)} | {_f(q, 3)} | {sum(1 for a, b in paare if b < a)}/{len(paare)} |")
        z.append("")
    (suite / "ERGEBNIS.md").write_text("\n".join(z) + "\n", encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("anlegen")
    q.add_argument("--label", default="cfls")
    q.add_argument("--saaten", type=int, nargs="+", default=[0, 1, 2])
    q.add_argument("--instanzen", nargs="+", default=["alle"])
    q.add_argument("--konfigs", nargs="+", choices=["K1", "K2", "K3"], default=["K1", "K2", "K3"])
    q.add_argument("--gurobi-major", type=int, default=None, help="erwartete Gurobi-Hauptversion (Standard: 10.0.3)")
    q.add_argument("--zeit-b", type=float, default=ZEIT_B)
    q = sub.add_parser("starten")
    q.add_argument("suite")
    q.add_argument("--parallel", type=int, default=48)
    q.add_argument("--fortsetzen", action="store_true")
    q.add_argument("--nur-a", action="store_true", help="nur Stufe A rechnen, dann HALT (Diagnose/Vergleich)")
    q.add_argument("--nur-b", action="store_true", help="nur Stufe B (Tab. 2) mit --wahl K* rechnen, ohne Stufe A")
    q.add_argument("--wahl", choices=["K1", "K2", "K3"], default=None, help="Konfiguration K* festlegen")
    q = sub.add_parser("auswerten")
    q.add_argument("suite")
    q = sub.add_parser("rauch")
    q.add_argument("--instanz", default="cap101")
    q.add_argument("--zeit", type=float, default=600.0)
    a = p.parse_args()
    if a.cmd == "anlegen":
        anlegen(a)
    elif a.cmd == "rauch":
        rauch(a)
    elif a.cmd == "starten":
        starten(a)
    else:
        suite = Path(a.suite).resolve()
        if (suite / "A").exists() and not (suite / "wahl.json").exists():
            r = regel(lesen(suite / "A"))
            print(json.dumps({k: r[k] for k in ("wahl", "begruendung", "d")}, ensure_ascii=False, default=float))
        bericht(suite)
        print(suite / "ERGEBNIS.md")


if __name__ == "__main__":
    main()
