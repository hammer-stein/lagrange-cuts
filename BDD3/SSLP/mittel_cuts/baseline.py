"""Baselines für Szenarienmittel-Cuts (Plan 30.11./01.12.2026, Protokoll in `PROTOKOLL.md`).

Drei Arme je Instanz, alle mit dem gemeinsamen Kern (Gurobi 10.0.3, float64, 1 Thread, Zeitlimit 3.600 s):
- **cl:** C&L-Nachbau RstrMIP (K = 10, δ = 0,5, α = 1) mit Frühabbruch earlyTmn (LBC-Wurzel).
- **lg:** Luo & Gao, Batch β = 5 %, ε = 0, sonst gleicher Separationskern (`sslp_wirte.lg`).
- **lg_mittel:** wie lg, dazu Mittel-Cuts λ̄ für die in einer Iteration unbearbeiteten Szenarien (L&G Def. 4.3).

Alle Läufe eines Aufrufs starten gleichzeitig (gleiche Last für alle Arme einer Instanz). Aufruf aus BDD3/SSLP (Umgebung .venv-g10):
  python -m mittel_cuts.baseline alle [--welle A|B|alle | --instanzen a,b] [--arme cl,lg,lg_mittel] [--zeit 3600]
                                     [--label baseline]
  python -m mittel_cuts.baseline bericht <lauf> [<lauf2> …]   (auf dem Mac; braucht die C&L-Ergebnisdateien für z*)
Ausgabe: mittel_cuts/laeufe/<zeit>_<label>/<arm>/<instanz>/ (auftrag.json, ergebnis.json/.txt, stdout.log,
bei lg_mittel mittel.jsonl).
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
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "laeufe"
ARME = ("cl", "lg", "lg_mittel")
TEST50 = ["sslp1_20_100_50", "sslp2_30_70_50", "sslp3_40_50_50", "sslp1_50_40_50"]
S200 = [f"sslp{k}_{m}_{n}_200" for (m, n) in [(20, 100), (30, 70), (40, 50), (50, 40)] for k in (1, 2, 3)]
INSTANZEN = TEST50 + S200
# Wellen (Beschluss 01.12.2026): je Instanz laufen alle Arme gleichzeitig; Welle A = die 4 Testinstanzen und ihre
# 4 _200-Schwestern (später auch die einzigen überlappungsfreien Netz-Testinstanzen), Welle B = die übrigen 8.
WELLE_A = TEST50 + [n[:-len("_50")] + "_200" for n in TEST50]
WELLE_B = [n for n in S200 if n not in WELLE_A]
WELLEN = {"A": WELLE_A, "B": WELLE_B, "alle": INSTANZEN}
SCHWELLE = 1.0          # Lücke in % für die Hauptgröße
SHIFT = 10.0            # verschobenes geometrisches Mittel


def konfig(arm: str, zeit: float) -> dict:
    """Arme: cl, lg, lg_mittel (Baselines), lg_sicher (λ̄ mit sicherer Regel) und Endungen, auch kombiniert:
    _t<s> = M1 Zeitlimit je λ̄-MILP, _b<β> = M4 Batchgröße, _z<a> = M2 Zufallsanteil, _v<a> = M3 Top-k-Anteil nach
    Vorhersage, _g / _gs = Startpunkt S1 / S2 (Folgelauf Startpunkt). lg_b<β> ohne „sicher“ = Lbb mit Batch β ohne λ̄
    (Kontrolle zu M4). Beispiel: lg_sicher_v0.5_b0.2 = M3 + M4. Endung _o = Orakel λ* statt λ̄ (Schritt 4),
    z. B. lg_sicher_v0.5_b0.2_o. Endung _oa = Orakel für alle unbearbeiteten Szenarien, Auswahl nach ĥ(λ*)
    (Schritt 4b), danach optional _s<σ> = λ* gestört, z. B. lg_sicher_v0.5_b0.2_oa_s0.1."""
    if arm == "cl":
        return dict(early=True, zeitlimit=zeit)
    k = dict(zeitlimit=zeit, beta=0.05, eps=0.0, mittel=False)
    teile = arm.split("_")
    assert teile[0] == "lg", f"unbekannter Arm {arm}"
    teile = teile[1:]
    if teile and teile[0] in ("mittel", "sicher"):
        k["mittel"] = True
        if teile.pop(0) == "sicher":
            k["sicher"] = True
    gesehen = set()
    for tk in teile:
        art = "g" if tk in ("g", "gs") else tk[0]
        if (art in gesehen or art not in "gtbzvos" or (art != "b" and not k.get("sicher"))
                or (art == "o" and tk not in ("o", "oa")) or (art == "s" and k.get("orakel_auswahl") != "alle")):
            raise ValueError(f"unbekannter Arm {arm}")
        gesehen.add(art)
        if art == "g":
            k["mittel_modell"] = "getrennt" if tk == "g" else "start"
            continue
        if art == "o":
            k["orakel"] = True
            if tk == "oa":
                k["orakel_auswahl"] = "alle"
            continue
        if art == "s":
            k["orakel_sigma"] = float(tk[1:])
            continue
        wert = float(tk[1:])
        if art == "t":
            k["mittel_zeit"] = wert
        elif art == "b":
            k["beta"] = wert
        else:
            k.update(mittel_anteil=wert, mittel_auswahl="zufall" if art == "z" else "vorhersage")
    if "z" in gesehen and "v" in gesehen:
        raise ValueError(f"unbekannter Arm {arm}")
    return k


# ---------- Einzellauf und Start ----------

def einzellauf(ordner: Path) -> None:
    from sslp_wirte.cl import KonfigCL, rstr_lag
    from sslp_wirte.daten import laden
    from sslp_wirte.lg import KonfigLG, lg_lag
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    inst = laden(a["instanz"])
    t0 = time.time()
    if a["arm"] == "cl":
        erg = rstr_lag(inst, KonfigCL(**a["konfig"]), ausgabe=ordner / "ergebnis")
    else:
        k = KonfigLG(**a["konfig"])
        orakel = None
        if k.orakel:
            from mittel_cuts.orakel import Orakel
            orakel = Orakel(inst.name, k.orakel_pool, k.orakel_budget, k.orakel_sigma,
                            cache=(ordner / "orakel_cache.jsonl") if a.get("cache") else None,
                            abbruch_nach=a.get("orakel_abbruch", 0))
            if orakel.alt:
                print(f"Wiederanlauf: {len(orakel.alt)} Orakelaufrufe im Cache", flush=True)
        try:
            erg = lg_lag(inst, k, ausgabe=ordner / "ergebnis", orakel=orakel)
        finally:
            if orakel is not None:
                print(f"Orakel-Cache: {orakel.treffer} Treffer, {orakel.abweichungen} Abweichungen, "
                      f"{orakel.neu} neu gerechnet", flush=True)
                orakel.schliessen()
    print(f"fertig: LB {erg['lb']}, Iterationen/Runden {erg['runden']}, Abbruch {erg['abbruch']}, "
          f"Zeit {erg['zeit']:.0f} s, Wandzeit {time.time() - t0:.0f} s", flush=True)


def alle(instanzen: list[str], arme: list[str], zeit: float, label: str, pool: int = 8, wiederanlauf: bool = False,
         fortsetzen: Path | None = None, orakel_abbruch: int = 0) -> Path:
    """Alle Arme × Instanzen gleichzeitig. `wiederanlauf`: Arme des L&G-Wirts dokumentieren laufend
    (`verlauf.jsonl`) und Orakel-Arme schreiben jeden Orakelaufruf sofort in `orakel_cache.jsonl`. `fortsetzen`:
    bestehender Laufordner; fertige Jobs (mit `ergebnis.json`) werden übersprungen, die übrigen rechnen von vorn mit
    den Orakelantworten aus dem Cache (gleicher Pfad, nur die Wirtszeit geht verloren). Rückgaben stehen fortlaufend in
    `meta.json`. `orakel_abbruch` (nur Rauchtest): Orakel-Arme brechen nach so vielen Orakelaufrufen ab; beim
    Fortsetzen wird der Schalter in den Aufträgen wieder auf 0 gesetzt."""
    import threading
    import gurobipy
    from sslp_wirte.cl import KonfigCL
    from sslp_wirte.lg import KonfigLG
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        alle_jobs = [lauf / arm / name for name in meta["instanzen"] for arm in meta["arme"]]
        jobs = [j for j in alle_jobs if not (j / "ergebnis.json").exists()]
        for j in jobs:
            af = json.loads((j / "auftrag.json").read_text(encoding="utf-8"))
            if af.get("orakel_abbruch"):
                af["orakel_abbruch"] = 0
                (j / "auftrag.json").write_text(json.dumps(af, indent=1), encoding="utf-8")
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
    else:
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        jobs = []
        for name in instanzen:
            for arm in arme:
                job = lauf / arm / name
                job.mkdir(parents=True)
                kf = konfig(arm, zeit)
                if kf.get("orakel"):
                    kf["orakel_pool"] = pool
                af = {"instanz": name, "arm": arm, "konfig": kf}
                if wiederanlauf and arm != "cl":
                    kf["laufend"] = True
                    if kf.get("orakel"):
                        af.update(cache=True, orakel_abbruch=orakel_abbruch)
                (job / "auftrag.json").write_text(json.dumps(af, indent=1), encoding="utf-8")
                jobs.append(job)
        meta = {"start": jetzt.isoformat(timespec="seconds"), "befehl": " ".join(sys.argv), "instanzen": instanzen,
                "arme": arme, "zeitlimit": zeit,
                "pool": pool if any(konfig(a, zeit).get("orakel") for a in arme) else None,
                "wiederanlauf": wiederanlauf,
                "verfahren": {a: (KonfigCL(**konfig(a, zeit)).name() if a == "cl" else KonfigLG(**konfig(a, zeit)).name())
                              for a in arme},
                "python": platform.python_version(), "numpy": np.__version__,
                "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
                "rechner": {"system": platform.platform(), "cpu": platform.processor() or platform.machine(),
                            "kerne_logisch": os.cpu_count()}}
    meta.setdefault("rueckgaben", {})
    sperre = threading.Lock()

    def meta_schreiben() -> None:
        tmp = lauf / "meta.json.tmp"
        tmp.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, lauf / "meta.json")

    meta_schreiben()
    print(f"Lauf: {lauf} ({len(jobs)} Läufe gleichzeitig)", flush=True)

    def ausfuehren(job: Path) -> int:
        with open(job / "stdout.log", "a" if fortsetzen is not None else "w", encoding="utf-8") as log:
            r = subprocess.run([sys.executable, "-u", "-m", "mittel_cuts.baseline", "_einzel", str(job)], cwd=SSLP,
                               stdout=log, stderr=subprocess.STDOUT,
                               env=os.environ | {"PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"})
        print(f"[{dt.datetime.now():%H:%M:%S}] {job.parent.name}/{job.name}: Rückgabe {r.returncode}", flush=True)
        with sperre:
            meta["rueckgaben"][f"{job.parent.name}/{job.name}"] = r.returncode
            meta_schreiben()
        return r.returncode

    codes = []
    if jobs:
        with ThreadPoolExecutor(len(jobs)) as ex:
            codes = list(ex.map(ausfuehren, jobs))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    meta_schreiben()
    if any(codes):
        raise SystemExit(f"Läufe mit Fehler: {[str(j) for j, c in zip(jobs, codes) if c]}")
    return lauf


# ---------- Bericht ----------

def _f(x, n=2):
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{n}f}"


def sgm(werte: list[float]) -> float:
    return math.exp(statistics.fmean(math.log(w + SHIFT) for w in werte)) - SHIFT


def kennzahlen(lauf: Path, arm: str, name: str, z: float, zeitlimit: float) -> dict:
    e = json.loads((lauf / arm / name / "ergebnis.json").read_text(encoding="utf-8"))
    v = e["verlauf"]
    luecke = lambda lb: 100 * (z - lb) / abs(z)
    erste = lambda bed: next((w for w in v if bed(w)), None)
    w1 = erste(lambda w: luecke(w["lb"]) <= SCHWELLE)
    vor = lambda t: ([w for w in v if w["zeit"] <= t] or [None])[-1]
    k = dict(e=e, z=z, runden=e["runden"], abbruch=e["abbruch"], lb_ende=e["lb"], luecke_ende=luecke(e["lb"]),
             zeit_ende=e["zeit"], t1=w1["zeit"] if w1 else None, milps_1=w1["n_unter"] if w1 else None,
             milps=v[-1]["n_unter"] if v else 0, unter=v[-1]["unter"] if v else 0.0,
             luecke_t={t: (luecke(vor(t)["lb"]) if vor(t) else None) for t in (600, 1800, 3600)},
             zeiten={x: (v[-1].get(x, 0.0) if v else 0.0) for x in ("master", "benders", "cut_lp", "basis_mip",
                                                                     "unter", "mittel")})
    k["t1_wert"] = k["t1"] if k["t1"] is not None else zeitlimit
    if arm.startswith("lg") and v:
        k.update(n_mittel=v[-1]["n_mittel"], n_mittel_cuts=v[-1]["n_mittel_cuts"], n_sep=v[-1]["n_sep"],
                 n_sicher_aus=v[-1].get("n_mittel_sicher_aus", 0), n_auswahl_aus=v[-1].get("n_mittel_auswahl_aus", 0),
                 n_ohne_loesung=v[-1].get("n_mittel_ohne_loesung", 0),
                 n_start=v[-1].get("n_mittel_start", 0), n_start_fehlt=v[-1].get("n_mittel_start_fehlt", 0),
                 n_cuts_direkt=sum(w["cuts"] for w in v),
                 verl_direkt=sum(w["verl_direkt"] for w in v), verl_mittel=sum(w["verl_mittel"] for w in v))
        p = lauf / arm / name / "mittel.jsonl"
        if p.exists():
            js = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]
            zeilen = [r for j in js for r in j["zeilen"]]
            k["mittel_zeilen"] = np.asarray(zeilen, dtype=float).reshape(-1, 5)
            if any("orakel" in j for j in js):
                k["orakel_zeilen"] = [r for j in js for r in j.get("orakel", [])]
                k["orakel_zeit"] = v[-1].get("orakel", 0.0)
                k["wandzeit"] = e.get("wandzeit")
    return k


def _lambda_bar_arm(arm: str) -> str | None:
    """Zum Orakel-Arm (_o, _oa, _oa_s<σ>) der λ̄-Arm gleicher Spezifikation, sonst None."""
    teile = arm.split("_")
    for i, tk in enumerate(teile):
        if tk in ("o", "oa"):
            return "_".join(teile[:i])
    return None


def bericht(laeufe: list[Path], ziel: Path | None = None) -> str:
    """Bericht über einen oder mehrere Läufe (Wellen). Je Instanz liefen alle Arme gleichzeitig im selben Lauf;
    zwischen den Wellen kann die Last verschieden sein, Vergleiche bleiben je Instanz gepaart."""
    from sslp_wirte.auswertung import PAPER, lesen
    metas = [json.loads((l / "meta.json").read_text(encoding="utf-8")) for l in laeufe]
    meta = metas[0]
    T = meta["zeitlimit"]
    assert all(m["zeitlimit"] == T for m in metas), "Wellen mit verschiedenen Zeitlimits"
    # Wellen mit verschiedenen Armen (verkürzter Folgeteil): Bericht über die Arme, die in allen Wellen liefen
    arme = [a for a in meta["arme"] if all(a in m["arme"] for m in metas)]
    ort = {n: l for l, m in zip(laeufe, metas) for n in m["instanzen"]}
    namen = list(ort)
    d = {n: {a: kennzahlen(ort[n], a, n, lesen(PAPER / f"{n}_BnC.txt")[1], T) for a in arme} for n in namen}
    gruppen = [("alle", namen), ("|S| = 50", [n for n in namen if n.endswith("_50")]),
               ("|S| = 200", [n for n in namen if n.endswith("_200")])]
    gruppen = [(g, ns) for g, ns in gruppen if ns]

    md = ["# Szenarienmittel-Cuts: Ergebnis", "",
          f"Lauf `{' + '.join(l.name for l in laeufe)}`, Rechner {meta['rechner']['system']}, Gurobi {meta['gurobi']}, Zeitlimit {T:.0f} s, "
          f"{len(namen)} Instanzen × {len(arme)} Arme in {len(laeufe)} Welle(n), je Instanz alle Arme gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). "
          f"Hauptgröße: Zeit bis {SCHWELLE:g} % Lücke, nicht erreicht = {T:.0f} s, verschobenes geometrisches Mittel "
          f"(SGM, Shift {SHIFT:g} s). Regeln aus `PROTOKOLL.md`.", "",
          "Verfahren: " + "; ".join(f"{a} = `{meta['verfahren'][a]}`" for a in arme), ""]
    weg = [a for m in metas for a in m["arme"] if a not in arme]
    if weg:
        md += [f"Nicht in allen Wellen gelaufen und hier weggelassen: {', '.join(dict.fromkeys(weg))} "
               f"(Bericht nur über den ersten Lauf zeigt sie).", ""]

    # Vorab-Regeln
    def regel(a: str, b: str, ns: list[str]) -> tuple[float, float, int, str]:
        q = sgm([d[n][a]["t1_wert"] for n in ns]) / sgm([d[n][b]["t1_wert"] for n in ns])
        einzel = [(d[n][a]["t1_wert"] + SHIFT) / (d[n][b]["t1_wert"] + SHIFT) for n in ns]
        return q, max(einzel), sum(e > 1.25 for e in einzel), ", ".join(f"{e:.2f}" for e in einzel)

    md += ["## Vorab-Regeln", ""]
    kontrollen = [a for a in arme if a.startswith("lg_b")]          # Lbb mit anderem Batch, ohne λ̄
    mittel_arme = [a for a in arme if a not in ("cl", "lg") and a not in kontrollen]
    if "lg" in arme and mittel_arme:
        md += ["R1 je Arm mit λ̄-Cuts gegen lg: (a) SGM-Verhältnis der Zeit bis 1 % ≤ 1,10 und kein Einzelverhältnis "
               "> 1,25; (b) auf Instanzen, auf denen keiner der beiden 1 % erreicht, Endlücke ≤ 1,25 × lg.", "",
               "| Arm | SGM-Verhältnis zu lg | schlechtestes Einzelverhältnis | Instanzen > 1,25 | (b) Endlücken-"
               "verhältnisse | R1 |", "|---|--:|--:|--:|---|---|"]
        sieger = None
        for a in mittel_arme:
            q, mx, n_ueber, _ = regel(a, "lg", namen)
            offen = [n for n in namen if d[n]["lg"]["t1"] is None and d[n][a]["t1"] is None]
            lq = [d[n][a]["luecke_ende"] / d[n]["lg"]["luecke_ende"] for n in offen if d[n]["lg"]["luecke_ende"] > 0]
            ok = q <= 1.10 and n_ueber == 0 and all(x <= 1.25 for x in lq)
            md.append(f"| {a} | {q:.3f} | {mx:.2f} | {n_ueber} | {', '.join(f'{x:.2f}' for x in lq) or '–'} | "
                      f"{'**erfüllt**' if ok else 'nicht erfüllt'} |")
            if sieger is None or q < sieger[1]:
                sieger = (a, q)
        md += ["", f"Kleinstes SGM-Verhältnis zu lg (Sieger für Schritt 4 nach Protokoll): **{sieger[0]}** "
               f"({sieger[1]:.3f})."]
    if "lg" in arme and kontrollen:
        md += ["", "**Gleiche Batchgröße** (Kontrolle zu M4): jede Kontrolle lg_b<β> gegen lg (reiner Batcheffekt) und "
               "jeder λ̄-Arm mit Batch β gegen lg_b<β> (λ̄-Beitrag bei gleichem Batch). Verhältnis < 1 = schneller.", "",
               "| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Instanzen > 1,25 | schneller / langsamer |",
               "|---|---|--:|--:|--:|--:|"]
        beta_von = lambda a: konfig(a, 1.0)["beta"]
        paare = [(c, "lg") for c in kontrollen]
        paare += [(a, c) for c in kontrollen for a in mittel_arme if beta_von(a) == beta_von(c)]
        for a, b in paare:
            q, mx, n_ueber, _ = regel(a, b, namen)
            schnell = sum(d[n][a]["t1_wert"] < d[n][b]["t1_wert"] for n in namen)
            langsam = sum(d[n][a]["t1_wert"] > d[n][b]["t1_wert"] for n in namen)
            md.append(f"| {a} | {b} | {q:.3f} | {mx:.2f} | {n_ueber} | {schnell} / {langsam} |")
    o_paare = [(a, _lambda_bar_arm(a)) for a in arme
               if _lambda_bar_arm(a) in arme and konfig(a, 1.0).get("orakel_sigma", 0.0) == 0]
    if o_paare:
        md += ["", "**Regel O1 (Schritt 4 / 4b):** Orakel-Arm gegen den λ̄-Arm gleicher Spezifikation: SGM-Verhältnis "
               "≤ 0,90 und kein Einzelverhältnis > 1,25 → Schritt 5 (Störungstest, Netz)."
               + (f" **Zwischenstand auf {len(namen)} Instanzen; O1 gilt auf allen 16.**" if len(namen) < 16 else ""),
               "",
               "| Orakel-Arm | λ̄-Arm | SGM-Verhältnis | schlechtestes Einzelverhältnis | Instanzen > 1,25 | "
               "schneller / langsamer | O1 |", "|---|---|--:|--:|--:|--:|---|"]
        for a, b in o_paare:
            q, mx, n_ueber, _ = regel(a, b, namen)
            schnell = sum(d[n][a]["t1_wert"] < d[n][b]["t1_wert"] for n in namen)
            langsam = sum(d[n][a]["t1_wert"] > d[n][b]["t1_wert"] for n in namen)
            md.append(f"| {a} | {b} | {q:.3f} | {mx:.2f} | {n_ueber} | {schnell} / {langsam} | "
                      f"{'**erfüllt**' if q <= 0.90 and n_ueber == 0 else 'nicht erfüllt'} |")
    s_arme = [a for a in arme if konfig(a, 1.0).get("orakel_sigma", 0.0) > 0 and _lambda_bar_arm(a) in arme]
    if s_arme:
        md += ["", "**Robustheit (Schritt 4b, gestörtes Orakel):** je σ-Arm gegen den λ̄-Arm und gegen das ungestörte "
               "Orakel. Regel S1: bei σ = 0,1 SGM-Verhältnis zum λ̄-Arm ≤ 0,90 und mindestens 3 von 4 Instanzen schneller; "
               "σ = 0,3 beschreibend.", "",
               "| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | schneller / langsamer | S1 |",
               "|---|---|--:|--:|--:|---|"]
        for a in s_arme:
            sig = konfig(a, 1.0)["orakel_sigma"]
            for b in [_lambda_bar_arm(a)] + [x for x in arme if x == a.rsplit("_s", 1)[0]]:
                q, mx, _, _ = regel(a, b, namen)
                schnell = sum(d[n][a]["t1_wert"] < d[n][b]["t1_wert"] for n in namen)
                langsam = sum(d[n][a]["t1_wert"] > d[n][b]["t1_wert"] for n in namen)
                urteil = "–"
                if b == _lambda_bar_arm(a) and abs(sig - 0.1) < 1e-9:
                    urteil = "**erfüllt**" if q <= 0.90 and schnell >= 3 else "nicht erfüllt"
                md.append(f"| {a} | {b} | {q:.3f} | {mx:.2f} | {schnell} / {langsam} | {urteil} |")
    if "lg" in arme and "cl" in arme:
        q, mx, _, _ = regel("lg", "cl", namen)
        md += [f"- **R0 (Kontrolle) lg schneller als cl** (Aussage von L&G): SGM-Verhältnis lg/cl {q:.3f} → "
               f"{'bestätigt' if q < 1 else 'nicht bestätigt'}."]
    md += [""]

    md += ["## Zusammenfassung je Arm", "",
           "| Arm | Gruppe | Zeit bis 1 % (SGM, s) | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s "
           "(Mittel) | MILPs bis 1 % (Median) | MILPs gesamt (Mittel) |", "|---|---|--:|--:|--:|---|--:|--:|"]
    for a in arme:
        for g, ns in gruppen:
            lt = lambda t: statistics.fmean(d[n][a]["luecke_t"][t] for n in ns if d[n][a]["luecke_t"][t] is not None)
            m1 = [d[n][a]["milps_1"] for n in ns if d[n][a]["milps_1"] is not None]
            md.append(f"| {a} | {g} | {sgm([d[n][a]['t1_wert'] for n in ns]):.0f} | "
                      f"{sum(d[n][a]['t1'] is not None for n in ns)}/{len(ns)} | "
                      f"{statistics.fmean(d[n][a]['luecke_ende'] for n in ns):.2f} % | "
                      f"{' / '.join(_f(lt(t), 1) for t in (600, 1800, 3600))} | "
                      f"{_f(statistics.median(m1) if m1 else None, 0)} | "
                      f"{statistics.fmean(d[n][a]['milps'] for n in ns):.0f} |")

    def tabelle(titel: str, wert, fuss: str = "") -> None:
        nonlocal md
        md += ["", f"## {titel}", "", "| Instanz | " + " | ".join(arme) + " |", "|---|" + "--:|" * len(arme)]
        for n in namen:
            md.append(f"| {n} | " + " | ".join(wert(d[n][a]) for a in arme) + " |")
        if fuss:
            md += ["", fuss]

    tabelle("Zeit bis 1 % (s)", lambda k: _f(k["t1"], 0))
    tabelle("MILPs bis 1 % (uhrunabhängig)", lambda k: str(k["milps_1"]) if k["milps_1"] else "–")
    tabelle("Lücke 600 / 1800 / 3600 s (%)", lambda k: " / ".join(_f(k["luecke_t"][t], 2) for t in (600, 1800, 3600)))
    tabelle("Runden bzw. Iterationen / Abbruch / Ende (s) / Endlücke (%)",
            lambda k: f"{k['runden']} / {k['abbruch']} / {k['zeit_ende']:.0f} / {_f(k['luecke_ende'])}")
    if "cl" in arme:
        md +=["", "## Zeit bis zur Endschranke von cl (Maß von L&G, Abschn. 5.3)", "",
               "| Instanz | Endschranke cl | " + " | ".join(a for a in arme if a != "cl") + " |",
               "|---|--:|" + "--:|" * (len(arme) - 1)]
        for n in namen:
            ziel = d[n]["cl"]["lb_ende"]
            zellen = []
            for a in arme:
                if a == "cl":
                    continue
                w = next((w for w in d[n][a]["e"]["verlauf"] if w["lb"] >= ziel - 1e-6 * (1 + abs(ziel))), None)
                zellen.append(_f(w["zeit"], 0) if w else "–")
            md.append(f"| {n} | {ziel:.2f} ({_f(d[n]['cl']['zeit_ende'], 0)} s) | " + " | ".join(zellen) + " |")

    md += ["", "## Zeitaufteilung (s, Summe über Instanzen)", "",
           "| Arm | Gruppe | MILP-Zeit | davon Mittel-Phase | Auswahl-MIP | Cut-LP | Benders | Master |",
           "|---|---|--:|--:|--:|--:|--:|--:|"]
    for a in arme:
        for g, ns in gruppen:
            s = lambda x: sum(d[n][a]["zeiten"][x] for n in ns)
            md.append(f"| {a} | {g} | {s('unter'):.0f} | {s('mittel'):.0f} | {s('basis_mip'):.0f} | "
                      f"{s('cut_lp'):.0f} | {s('benders'):.0f} | {s('master'):.0f} |")

    if mittel_arme:
        md += ["", "## λ̄-Phase je Arm (Summe über Instanzen)", "",
               "Unbearbeitete Szenarien = λ̄-Kandidaten; davon sicher ausgelassen (Vorhersage ≤ tol), durch Auswahl "
               "ausgelassen (M2/M3), MILP gelöst; MILP ohne Lösung (nur mit kurzem Limit); eingefügt = verletzt; "
               "Zeitanteil der λ̄-MILPs an der MILP-Zeit; echte/vorhergesagte Verletzung bei positiver Vorhersage "
               "(1 = Schranke exakt, kleiner = schwächere ObjBound, etwa unter M1).", "",
               "| Arm | Kandidaten | sicher aus | Auswahl aus | λ̄-MILPs | ohne Lösung | eingefügt | Zeitanteil | "
               "s je λ̄-MILP | echt/vorhergesagt (Median) |", "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
        for a in mittel_arme:
            ks = [d[n][a] for n in namen]
            Z = [k["mittel_zeilen"] for k in ks if k.get("mittel_zeilen") is not None and len(k["mittel_zeilen"])]
            Z = np.vstack(Z) if Z else np.zeros((0, 5))
            pos = (Z[:, 1] > 1e-6) & np.isfinite(Z[:, 2]) if len(Z) else np.zeros(0, bool)
            n_m = sum(k["n_mittel"] for k in ks)
            kand = n_m + sum(k["n_sicher_aus"] + k["n_auswahl_aus"] for k in ks)
            md.append(f"| {a} | {kand} | {sum(k['n_sicher_aus'] for k in ks)} | {sum(k['n_auswahl_aus'] for k in ks)} | "
                      f"{n_m} | {sum(k['n_ohne_loesung'] for k in ks)} | {sum(k['n_mittel_cuts'] for k in ks)} | "
                      f"{sum(k['zeiten']['mittel'] for k in ks) / max(sum(k['zeiten']['unter'] for k in ks), 1e-9):.0%} | "
                      f"{_f(Z[:, 3].mean() if len(Z) else None, 3)} | "
                      f"{_f(float(np.median(Z[pos, 2] / Z[pos, 1])) if pos.any() else None)} |")
    orakel_arme = [a for a in mittel_arme if any("orakel_zeilen" in d[n][a] for n in namen)]
    if orakel_arme:
        md += ["", "## Orakel (Schritt 4, Summe über Instanzen)", "",
               "λ*-Suchen bei angehaltener Uhr (Start bei λ̄); gefunden = λ* geliefert (sonst Cut bei λ̄); Zeit und MILPs "
               "je Suche (Median, Maximum); Gründe des Endes; Orakelzeit = Wandzeit, in der die Wirtsuhr stand.", "",
               "| Arm | Suchen | gefunden | s je Suche (Median / Max) | MILPs je Suche (Median / Max) | Gründe | "
               "Orakelzeit (h) | Wandzeit (h) |", "|---|--:|--:|--:|--:|---|--:|--:|"]
        for a in orakel_arme:
            ks = [d[n][a] for n in namen if "orakel_zeilen" in d[n][a]]
            R = [r for k in ks for r in k["orakel_zeilen"]]
            if not R:
                continue
            zt, mi = [r[4] for r in R], [r[3] for r in R]
            gruende = {}
            for r in R:
                gruende[r[5]] = gruende.get(r[5], 0) + 1
            md.append(f"| {a} | {len(R)} | {sum(r[1] for r in R)} | {np.median(zt):.1f} / {max(zt):.0f} | "
                      f"{np.median(mi):.0f} / {max(mi)} | {', '.join(f'{g} {c}' for g, c in sorted(gruende.items()))} | "
                      f"{sum(k['orakel_zeit'] for k in ks) / 3600:.2f} | "
                      f"{sum(k['wandzeit'] or 0 for k in ks) / 3600:.2f} |")
    lg_arme = [a for a in arme if a.startswith("lg")]
    if any(a.endswith(("_g", "_gs")) for a in lg_arme):
        md += ["", "## Kosten je MILP (Folgelauf Startpunkt, Summe über Instanzen)", "",
               "Separations-MILPs = alle MILPs außer den λ̄-MILPs (einschließlich des Aufbaus des inneren Modells). "
               "S0 = gemeinsames Modell, S1 (_g) = eigenes Modell für λ̄-MILPs, S2 (_gs) = dazu MIP-Start p*.", "",
               "| Arm | Separations-MILPs | s je Separations-MILP | λ̄-MILPs | s je λ̄-MILP | MIP-Start gesetzt / fehlt |",
               "|---|--:|--:|--:|--:|--:|"]
        for a in lg_arme:
            ks = [d[n][a] for n in namen]
            n_m = sum(k.get("n_mittel", 0) for k in ks)
            n_s = sum(k["milps"] for k in ks) - n_m
            t_m = sum(k["zeiten"]["mittel"] for k in ks)
            t_s = sum(k["zeiten"]["unter"] for k in ks) - t_m
            md.append(f"| {a} | {n_s} | {_f(t_s / n_s if n_s else None, 3)} | {n_m} | "
                      f"{_f(t_m / n_m if n_m else None, 3)} | {sum(k.get('n_start', 0) for k in ks)} / "
                      f"{sum(k.get('n_start_fehlt', 0) for k in ks)} |")
    text = "\n".join(md) + "\n"
    if ziel is None:
        ziel = laeufe[0] / "ERGEBNIS.md" if len(laeufe) == 1 else AUS / f"ERGEBNIS_{'+'.join(l.name for l in laeufe)}.md"
    ziel.write_text(text, encoding="utf-8")
    return text


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    if len(a) < 3:
        return float("nan")
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def main() -> None:
    if len(sys.argv) > 2 and sys.argv[1] == "_einzel":
        return einzellauf(Path(sys.argv[2]))
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht"])
    ap.add_argument("lauf", nargs="*", type=Path, help="bericht: ein oder mehrere Laufordner (Wellen)")
    ap.add_argument("--zeit", type=float, default=3600.0)
    ap.add_argument("--instanzen", default=None, help="Komma-Liste; sonst --welle")
    ap.add_argument("--welle", choices=list(WELLEN), default="alle")
    ap.add_argument("--teil", default=None, help="i/n: jede n-te Instanz ab der i-ten (1-basiert) der Auswahl")
    ap.add_argument("--arme", default=",".join(ARME))
    ap.add_argument("--label", default="baseline")
    ap.add_argument("--pool", type=int, default=8, help="Prozesse je Orakel-Arm (Endung _o/_oa)")
    a = ap.parse_args()
    if a.was == "alle":
        inst = a.instanzen.split(",") if a.instanzen else WELLEN[a.welle]
        if a.teil:
            i, n = (int(x) for x in a.teil.split("/"))
            inst = inst[i - 1::n]
        print(alle(inst, a.arme.split(","), a.zeit, a.label, a.pool))
    else:
        print(bericht(a.lauf))


if __name__ == "__main__":
    main()
