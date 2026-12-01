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
    if arm == "cl":
        return dict(early=True, zeitlimit=zeit)
    return dict(zeitlimit=zeit, beta=0.05, eps=0.0, mittel=(arm == "lg_mittel"))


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
        erg = lg_lag(inst, KonfigLG(**a["konfig"]), ausgabe=ordner / "ergebnis")
    print(f"fertig: LB {erg['lb']}, Iterationen/Runden {erg['runden']}, Abbruch {erg['abbruch']}, "
          f"Zeit {erg['zeit']:.0f} s, Wandzeit {time.time() - t0:.0f} s", flush=True)


def alle(instanzen: list[str], arme: list[str], zeit: float, label: str) -> Path:
    import gurobipy
    from sslp_wirte.cl import KonfigCL
    from sslp_wirte.lg import KonfigLG
    jetzt = dt.datetime.now().astimezone()
    lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
    jobs = []
    for name in instanzen:
        for arm in arme:
            job = lauf / arm / name
            job.mkdir(parents=True)
            (job / "auftrag.json").write_text(json.dumps({"instanz": name, "arm": arm, "konfig": konfig(arm, zeit)},
                                                         indent=1), encoding="utf-8")
            jobs.append(job)
    meta = {"start": jetzt.isoformat(timespec="seconds"), "befehl": " ".join(sys.argv), "instanzen": instanzen,
            "arme": arme, "zeitlimit": zeit,
            "verfahren": {a: (KonfigCL(**konfig(a, zeit)).name() if a == "cl" else KonfigLG(**konfig(a, zeit)).name())
                          for a in arme},
            "python": platform.python_version(), "numpy": np.__version__,
            "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
            "rechner": {"system": platform.platform(), "cpu": platform.processor() or platform.machine(),
                        "kerne_logisch": os.cpu_count()}}
    (lauf / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Lauf: {lauf} ({len(jobs)} Läufe gleichzeitig)", flush=True)

    def ausfuehren(job: Path) -> int:
        with open(job / "stdout.log", "w", encoding="utf-8") as log:
            r = subprocess.run([sys.executable, "-m", "mittel_cuts.baseline", "_einzel", str(job)], cwd=SSLP,
                               stdout=log, stderr=subprocess.STDOUT, env=os.environ | {"PYTHONUTF8": "1"})
        print(f"[{dt.datetime.now():%H:%M:%S}] {job.parent.name}/{job.name}: Rückgabe {r.returncode}", flush=True)
        return r.returncode

    with ThreadPoolExecutor(len(jobs)) as ex:
        codes = list(ex.map(ausfuehren, jobs))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    meta["rueckgaben"] = {f"{j.parent.name}/{j.name}": c for j, c in zip(jobs, codes)}
    (lauf / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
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
                 n_cuts_direkt=sum(w["cuts"] for w in v),
                 verl_direkt=sum(w["verl_direkt"] for w in v), verl_mittel=sum(w["verl_mittel"] for w in v))
        p = lauf / arm / name / "mittel.jsonl"
        if p.exists():
            zeilen = [r for l in p.read_text(encoding="utf-8").splitlines() for r in json.loads(l)["zeilen"]]
            k["mittel_zeilen"] = np.asarray(zeilen, dtype=float).reshape(-1, 5)
    return k


def bericht(laeufe: list[Path]) -> str:
    """Bericht über einen oder mehrere Läufe (Wellen). Je Instanz liefen alle Arme gleichzeitig im selben Lauf;
    zwischen den Wellen kann die Last verschieden sein, Vergleiche bleiben je Instanz gepaart."""
    from sslp_wirte.auswertung import PAPER, lesen
    metas = [json.loads((l / "meta.json").read_text(encoding="utf-8")) for l in laeufe]
    meta = metas[0]
    arme, T = meta["arme"], meta["zeitlimit"]
    assert all(m["arme"] == arme and m["zeitlimit"] == T for m in metas), "Wellen mit verschiedenen Armen/Limits"
    ort = {n: l for l, m in zip(laeufe, metas) for n in m["instanzen"]}
    namen = list(ort)
    d = {n: {a: kennzahlen(ort[n], a, n, lesen(PAPER / f"{n}_BnC.txt")[1], T) for a in arme} for n in namen}
    gruppen = [("alle", namen), ("|S| = 50", [n for n in namen if n.endswith("_50")]),
               ("|S| = 200", [n for n in namen if n.endswith("_200")])]
    gruppen = [(g, ns) for g, ns in gruppen if ns]

    md = ["# Baselines Szenarienmittel-Cuts: Ergebnis", "",
          f"Lauf `{' + '.join(l.name for l in laeufe)}`, Rechner {meta['rechner']['system']}, Gurobi {meta['gurobi']}, Zeitlimit {T:.0f} s, "
          f"{len(namen)} Instanzen × {len(arme)} Arme in {len(laeufe)} Welle(n), je Instanz alle Arme gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). "
          f"Hauptgröße: Zeit bis {SCHWELLE:g} % Lücke, nicht erreicht = {T:.0f} s, verschobenes geometrisches Mittel "
          f"(SGM, Shift {SHIFT:g} s). Regeln aus `PROTOKOLL.md`.", "",
          "Verfahren: " + "; ".join(f"{a} = `{meta['verfahren'][a]}`" for a in arme), ""]

    # Vorab-Regeln
    def regel(a: str, b: str, ns: list[str]) -> tuple[float, float, int, str]:
        q = sgm([d[n][a]["t1_wert"] for n in ns]) / sgm([d[n][b]["t1_wert"] for n in ns])
        einzel = [(d[n][a]["t1_wert"] + SHIFT) / (d[n][b]["t1_wert"] + SHIFT) for n in ns]
        return q, max(einzel), sum(e > 1.25 for e in einzel), ", ".join(f"{e:.2f}" for e in einzel)

    md += ["## Vorab-Regeln", ""]
    if "lg_mittel" in arme and "lg" in arme:
        q, mx, n_ueber, _ = regel("lg_mittel", "lg", namen)
        offen = [n for n in namen if d[n]["lg"]["t1"] is None and d[n]["lg_mittel"]["t1"] is None]
        lq = [d[n]["lg_mittel"]["luecke_ende"] / d[n]["lg"]["luecke_ende"] for n in offen
              if d[n]["lg"]["luecke_ende"] > 0]
        ok_a = q <= 1.10 and n_ueber == 0
        ok_b = all(x <= 1.25 for x in lq)
        md += [f"- **R1 (Hauptregel) lg_mittel nicht schlechter als lg:** (a) SGM-Verhältnis {q:.3f} (Grenze 1,10), "
               f"schlechtestes Einzelverhältnis {mx:.2f} (Grenze 1,25, {n_ueber} darüber) → "
               f"{'erfüllt' if ok_a else 'nicht erfüllt'}; (b) {len(offen)} Instanzen, auf denen keiner der beiden "
               f"Arme 1 % erreicht, Endlücke lg_mittel/lg höchstens 1,25: "
               f"{', '.join(f'{x:.2f}' for x in lq) or '–'} → {'erfüllt' if ok_b else 'nicht erfüllt'}. "
               f"**R1 {'erfüllt' if ok_a and ok_b else 'nicht erfüllt'}.**"]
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

    if "lg_mittel" in arme:
        md += ["", "## Mittel-Cuts (lg_mittel)", "",
               "Je Instanz: MILPs der Mittel-Phase / aller MILPs, Anteil der Mittel-MILP-Zeit an der MILP-Zeit, "
               "Anteil verletzter Mittel-Cuts (L&G Tab. 2: 70 % bei β = 5 %), mittlere Verletzung eines eingefügten "
               "Mittel-Cuts relativ zur mittleren Verletzung eines direkt separierten Cuts (nur Anhaltspunkt: "
               "andere Szenarien, L&G Tab. 3 vergleicht am selben Szenario), Rangkorrelation (Spearman) zwischen "
               "vorhergesagter (inneres Modell) und echter Verletzung (Vorbereitung für Modifikation 3).", "",
               "| Instanz | Mittel-MILPs / alle | Zeitanteil | verletzt | Verletzung Mittel/direkt | "
               "Spearman Vorhersage | s je Mittel-MILP / je MILP sonst |", "|---|--:|--:|--:|--:|--:|--:|"]
        for n in namen:
            k = d[n]["lg_mittel"]
            Z = k.get("mittel_zeilen")
            if Z is None or not len(Z):
                md.append(f"| {n} | – | – | – | – | – | – |")
                continue
            rho = _spearman(Z[:, 1], Z[:, 2])
            vm = k["verl_mittel"] / k["n_mittel_cuts"] if k["n_mittel_cuts"] else float("nan")
            vd = k["verl_direkt"] / k["n_cuts_direkt"] if k["n_cuts_direkt"] else float("nan")
            sonst = (k["zeiten"]["unter"] - k["zeiten"]["mittel"]) / max(k["milps"] - k["n_mittel"], 1)
            md.append(f"| {n} | {k['n_mittel']} / {k['milps']} | {k['zeiten']['mittel'] / k['zeiten']['unter']:.0%} | "
                      f"{Z[:, 4].mean():.0%} | {_f(vm / vd)} | {_f(rho)} | "
                      f"{Z[:, 3].mean():.3f} / {sonst:.3f} |")
    text = "\n".join(md) + "\n"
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
    ap.add_argument("--arme", default=",".join(ARME))
    ap.add_argument("--label", default="baseline")
    a = ap.parse_args()
    if a.was == "alle":
        inst = a.instanzen.split(",") if a.instanzen else WELLEN[a.welle]
        print(alle(inst, a.arme.split(","), a.zeit, a.label))
    else:
        print(bericht(a.lauf))


if __name__ == "__main__":
    main()
