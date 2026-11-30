"""Orakel-Online-Test (Beschluss 30.11.2026): Trägt die Mechanik des Netzentwurfs, wenn der Vorschlag perfekt ist?

Zwei Arme je Testinstanz, sonst alles gleich (C&L-Nachbau RstrMIP, K = 10, δ = 0,5, α = 1, earlyTmn, Gurobi 10.0.3,
float64, 1 Thread, Zeitlimit 3.600 s):
- **cl:** C&L-Nachbau ohne Vorschlag.
- **orakel:** derselbe Wirt mit λ_NN := λ* (NETZENTWURF.md): erstes Szenario-MILP bei λ*, danach λ* als (K+1)-te
  Richtung im Such-LP. λ* wird online je Separation neu gerechnet, genau wie die Orakel-Labels
  (`orakel_labels.iterlag_separation`: ganzer Raum wie C&L `IterativeLag`, α = 10·‖c‖₁, δ = 0,001, Budget 120 s),
  am Zustand der Separation (Anker x̂, θ̂_s, inneres Modell von s).
  - Parallel je Runde: Der Anker ist in einer Runde fest, das innere Modell von s ändert nur die Separation von s
    selbst. Darum rechnet ein Prozess-Pool zu Beginn der Runde λ* für alle Szenarien der Auswahl (gleiches Ergebnis
    wie direkt vor jeder Separation).
  - Uhr ohne Orakelzeit (`KonfigCL.uhr_ohne_vorschlag`): Zeitlimit und Zeitstempel zählen nur den Wirt; das erste
    MILP bei λ* zählt zum Wirt (das Netz bräuchte es auch).
  - Protokoll je Separation (`orakel.jsonl`): h(λ*), MILPs/Zeit/Grund des Orakels, MILPs des Wirts, ob der Wirt den
    Startcut bei λ* behält und wie hoch der eingefügte Cut roh liegt (der Wirt wählt nach normierter Verletzung mit
    α = 1 und kann den rohen, stärkeren λ*-Cut verwerfen).

Aufruf (aus BDD3/SSLP, Umgebung .venv-g10):
  python -m netz_sslp.orakel_online alle [--pool 12] [--zeit 3600] [--instanzen a,b] [--label orakel]
  python -m netz_sslp.orakel_online bericht <ordner der Suiten>   (auf dem Mac; braucht die C&L-Ergebnisdateien)
Ausgabe: netz_sslp/orakel_online/<zeit>_<label>/{cl,orakel}/<instanz>/ (ergebnis.json/.txt, stdout.log, orakel.jsonl).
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
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np

from sslp_wirte.cl import KonfigCL, rstr_lag

from .instanzen import TEST

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "orakel_online"
ARME = ("cl", "orakel")
ALPHA_C, DELTA, BUDGET = 10.0, 0.001, 120.0           # wie die Orakel-Labels (voll_ac10_d0.001)


# ---------- Orakel im Pool-Prozess ----------

_ENV, _INST = None, {}


def _lambda_stern(name: str, s: int, x: np.ndarray, th: float, hist: list) -> dict:
    """λ* für Szenario s am Anker (x, th) mit innerem Modell hist; Rückgabe im Code-Vorzeichen g = −λ."""
    global _ENV
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from .orakel_labels import iterlag_separation
    if _ENV is None:
        _ENV = umgebung(1)
    if name not in _INST:
        _INST[name] = instanz(name)
    inst = _INST[name]
    alpha = ALPHA_C * float(np.abs(inst.c).sum())
    t0 = time.time()
    e = iterlag_separation(_ENV, Szenario(inst, s, _ENV), inst.m, hist, x, th, alpha, DELTA,
                           1e-6 / max(alpha, 1.0), lambda: max(BUDGET - (time.time() - t0), 0.0))
    pi, pi0 = np.asarray(e["pi"], float), float(e["pi0"])
    ok = e["L"] is not None and pi0 > 1e-12
    return dict(s=s, g=(-pi / pi0) if ok else None, h=((e["L"] - pi @ x) / pi0 - th) if ok else None,
                milps=len(e["protokoll"]), zeit=time.time() - t0, grund=e["grund"], cut=bool(e["cut"]))


class OrakelHook:
    def __init__(self, name: str, pool: ProcessPoolExecutor, protokoll: Path):
        self.name, self.pool, self.protokoll = name, pool, protokoll
        self.futures, self.aktuell = {}, {}

    def runde_start(self, ktx, auswahl) -> None:
        x = np.asarray(ktx.x, float)
        self.futures = {s: self.pool.submit(_lambda_stern, self.name, s, x, float(ktx.theta[s]),
                                            [list(h) for h in ktx.historie[s]]) for s in auswahl}

    def vorschlag(self, s: int, ktx, richtungen):
        r = self.futures.pop(s).result()
        self.aktuell[s] = r
        g = r["g"]
        return g if g is not None and np.all(np.isfinite(g)) and np.abs(g).max() > 0 else None

    def beobachter(self, ev: dict) -> None:
        r = self.aktuell.pop(ev["s"], {})
        x, th = np.asarray(ev["x"], float), float(ev["theta_s"])
        zeile = dict(runde=ev["runde"], s=ev["s"], zusatz=bool(ev["zusatz"]), cut=bool(ev["cut"]),
                     milps=int(ev["schritte"]), grund=ev["grund"], milp_zeit=float(ev["milp_zeit"]),
                     h_stern=r.get("h"), orakel_milps=r.get("milps"), orakel_zeit=r.get("zeit"),
                     orakel_grund=r.get("grund"), orakel_cut=r.get("cut"))
        if ev["cut"]:
            zeile["h_cut"] = float((ev["L"] - np.asarray(ev["pi"]) @ x) / ev["pi0"] - th)
        if ev["zusatz"] and ev["protokoll"]:
            sch, pi_s, pi0_s = ev["protokoll"][0]
            zeile["h_start"] = float((sch - np.asarray(pi_s) @ x) / pi0_s - th)
            zeile["start_behalten"] = bool(ev["cut"]) and bool(np.allclose(ev["pi"], pi_s, rtol=0, atol=1e-12)
                                                               and abs(ev["pi0"] - pi0_s) < 1e-12)
        with open(self.protokoll, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(zeile) + "\n")


# ---------- Einzellauf und Start ----------

def einzellauf(ordner: Path) -> None:
    from vorversuch_netz.erfassung import instanz
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    inst = instanz(a["instanz"])
    k = KonfigCL(**a["konfig"])
    t0 = time.time()
    if a["arm"] == "orakel":
        (ordner / "orakel.jsonl").unlink(missing_ok=True)
        with ProcessPoolExecutor(a["pool"]) as pool:
            hook = OrakelHook(a["instanz"], pool, ordner / "orakel.jsonl")
            erg = rstr_lag(inst, k, ausgabe=ordner / "ergebnis", vorschlag=hook.vorschlag,
                           beobachter=hook.beobachter, runde_start=hook.runde_start)
    else:
        erg = rstr_lag(inst, k, ausgabe=ordner / "ergebnis")
    print(f"fertig: LB {erg['lb']}, Runden {erg['runden']}, Abbruch {erg['abbruch']}, Wirtszeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)


def alle(instanzen: list[str], zeit: float, pool: int, label: str) -> Path:
    import gurobipy
    jetzt = dt.datetime.now().astimezone()
    lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
    jobs = []
    for arm in ARME:
        for name in instanzen:                     # alle 8 Läufe gleichzeitig: gleiche Last für beide Arme
            job = lauf / arm / name
            job.mkdir(parents=True)
            konfig = dict(early=True, zeitlimit=zeit, uhr_ohne_vorschlag=(arm == "orakel"))
            (job / "auftrag.json").write_text(json.dumps({"instanz": name, "arm": arm, "konfig": konfig,
                                                          "pool": pool}, indent=1), encoding="utf-8")
            jobs.append(job)
    meta = {"start": jetzt.isoformat(timespec="seconds"), "befehl": " ".join(sys.argv), "instanzen": instanzen,
            "pool": pool, "zeitlimit": zeit, "orakel": dict(alpha_c=ALPHA_C, delta=DELTA, budget=BUDGET),
            "verfahren": KonfigCL(early=True, zeitlimit=zeit).name(), "python": platform.python_version(),
            "numpy": np.__version__, "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
            "rechner": {"system": platform.platform(), "cpu": platform.processor() or platform.machine(),
                        "kerne": os.cpu_count()}}
    (lauf / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Lauf: {lauf}", flush=True)

    def ausfuehren(job: Path) -> int:
        with open(job / "stdout.log", "w", encoding="utf-8") as log:
            r = subprocess.run([sys.executable, "-m", "netz_sslp.orakel_online", "_einzel", str(job)], cwd=SSLP,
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


# ---------- Bericht (Vorab-Regel) ----------

def _f(x, n=2):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{n}f}"


def _med(v):
    v = [w for w in v if w is not None and math.isfinite(w)]
    return statistics.median(v) if v else None


def bericht(lauf: Path) -> str:
    from sslp_wirte.auswertung import PAPER, kennzahlen, lesen, sgm
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    md = [f"# Orakel-Online-Test: Ergebnis", "", f"Lauf `{lauf.name}`, Rechner {meta['rechner']['system']}, "
          f"Gurobi {meta['gurobi']}, Pool {meta['pool']}. Uhr im Orakel-Arm ohne Orakelzeit.", "",
          "Lücke in % zu z* (C&L `_BnC.txt`), Zeiten in Wirtszeit. Je Zelle: C&L / Orakel.", "",
          "| Instanz | Lücke 600 s | Lücke 1800 s | Lücke Ende | Zeit bis 1 % (s) | Runden | MILPs je Separation | "
          "s je MILP | Abbruch |", "|---|---|---|---|---|---|---|---|---|"]
    d, frueher = {}, 0
    for name in meta["instanzen"]:
        _, z = lesen(PAPER / f"{name}_BnC.txt")
        k = {}
        for arm in ARME:
            e = json.loads((lauf / arm / name / "ergebnis.json").read_text(encoding="utf-8"))
            v = e["verlauf"]
            k[arm] = kennzahlen(lesen(lauf / arm / name / "ergebnis.txt")[0], z)
            sep = sum(r["szenarien"] for r in v)
            n_unter = v[-1]["n_unter"] if v else 0
            k[arm].update(abbruch=e["abbruch"], mps=(n_unter / sep) if sep else None,
                          spm=(v[-1]["unter"] / n_unter) if n_unter else None, netz=v[-1].get("netz", 0.0) if v else 0.0)
        c, o = k["cl"], k["orakel"]
        d[name] = k
        md.append(f"| {name} | {_f(c['luecke_600'])} / {_f(o['luecke_600'])} | {_f(c['luecke_1800'])} / "
                  f"{_f(o['luecke_1800'])} | {_f(c['luecke_ende'])} / {_f(o['luecke_ende'])} | "
                  f"{_f(c['zeit_1pz'], 0)} / {_f(o['zeit_1pz'], 0)} | {c['runden']} / {o['runden']} | "
                  f"{_f(c['mps'])} / {_f(o['mps'])} | {_f(c['spm'], 3)} / {_f(o['spm'], 3)} | "
                  f"{c['abbruch']} / {o['abbruch']} |")
        frueher += (o["zeit_1pz"] or 3600.0) < (c["zeit_1pz"] or 3600.0)
    t = {arm: sgm([d[n][arm]["zeit_1pz"] or 3600.0 for n in d]) for arm in ARME}
    senkung = 1 - t["orakel"] / t["cl"]
    md += ["", "| Arm | Zeit bis 1 %: verschobenes geom. Mittel (Shift 10 s, nicht erreicht = 3.600 s) | 1 % erreicht | "
           "mittlere Endlücke | Orakelzeit (Wand, s, Summe) |", "|---|--:|--:|--:|--:|"]
    for arm in ARME:
        md.append(f"| {arm} | {t[arm]:.0f} | {sum(d[n][arm]['zeit_1pz'] is not None for n in d)}/{len(d)} | "
                  f"{statistics.fmean(d[n][arm]['luecke_ende'] for n in d):.2f} % | "
                  f"{sum(d[n][arm]['netz'] for n in d):.0f} |")
    potential = frueher >= 3 and senkung >= 0.25
    md += ["", f"**Vorab-Regel:** Potential, wenn der Orakel-Arm auf mindestens 3 der 4 Instanzen 1 % früher erreicht "
           f"und das verschobene geometrische Mittel um mindestens 25 % sinkt. Hier: {frueher}/{len(d)} früher, "
           f"Senkung {100 * senkung:.0f} % → **{'Potential' if potential else 'kein Potential'}**.", "",
           "Kontrolle der Last: „s je MILP“ sollte in beiden Armen gleich sein; sonst verzerrt der Orakel-Pool die "
           "Wirtszeit, und die uhrunabhängigen Maße unten zählen mehr."]

    # Uhrunabhängig: Lücke nach Runde r und Wirts-MILPs bis 1 %
    md += ["", "## Uhrunabhängig: Lücke nach Runde und MILPs bis 1 %", "", "Je Zelle C&L / Orakel.", "",
           "| Instanz | Lücke nach Runde 1 | 3 | 5 | 10 | 15 | Wirts-MILPs bis 1 % |", "|---|---|---|---|---|---|---|"]
    for name in d:
        _, z = lesen(PAPER / f"{name}_BnC.txt")
        v = {arm: json.loads((lauf / arm / name / "ergebnis.json").read_text(encoding="utf-8"))["verlauf"]
             for arm in ARME}
        nach = lambda arm, r: _f(100 * (z - v[arm][r - 1]["lb"]) / abs(z)) if len(v[arm]) >= r else "–"
        bis = lambda arm: next((str(w["n_unter"]) for w in v[arm] if 100 * (z - w["lb"]) / abs(z) <= 1.0), "–")
        md.append(f"| {name} | " + " | ".join(f"{nach('cl', r)} / {nach('orakel', r)}" for r in (1, 3, 5, 10, 15))
                  + f" | {bis('cl')} / {bis('orakel')} |")

    md += ["", "## Orakel-Protokoll je Separation (Orakel-Arm)", "",
           "h_start = roher Wert des Startcuts bei λ*, h_cut = roher Wert des eingefügten Cuts, beide relativ zu h(λ*).",
           "", "| Instanz | Runden | Separationen | mit λ* | Orakel-Grund (delta/gleich/zeit/sonst) | h_start/h* Median | "
           "h_cut/h* Median | Startcut behalten | Cut eingefügt | MILPs Wirt je Sep. |",
           "|---|---|--:|--:|---|--:|--:|--:|--:|--:|"]
    for name in d:
        p = lauf / "orakel" / name / "orakel.jsonl"
        alle_z = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
        for gname, sel in (("alle", lambda r: True), ("1", lambda r: r["runde"] == 1),
                           ("2–3", lambda r: 2 <= r["runde"] <= 3), ("≥ 4", lambda r: r["runde"] >= 4)):
            z = [r for r in alle_z if sel(r)]
            if not z:
                continue
            mit = [r for r in z if r["zusatz"]]
            gr = [r.get("orakel_grund") for r in z]
            q = lambda key: _med([r[key] / r["h_stern"] for r in mit
                                  if r.get(key) is not None and r.get("h_stern") and r["h_stern"] > 0])
            sb = [r["start_behalten"] for r in mit if "start_behalten" in r]
            md.append(f"| {name} | {gname} | {len(z)} | {len(mit)} | {gr.count('delta')}/{gr.count('gleich')}/"
                      f"{gr.count('zeit')}/{len(gr) - gr.count('delta') - gr.count('gleich') - gr.count('zeit')} | "
                      f"{_f(q('h_start'))} | {_f(q('h_cut'))} | {_f(sum(sb) / len(sb) if sb else None)} | "
                      f"{_f(sum(r['cut'] for r in z) / len(z))} | {_f(statistics.fmean(r['milps'] for r in z))} |")
    text = "\n".join(md) + "\n"
    (lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def main() -> None:
    if len(sys.argv) > 2 and sys.argv[1] == "_einzel":
        return einzellauf(Path(sys.argv[2]))
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--zeit", type=float, default=3600.0)
    ap.add_argument("--pool", type=int, default=12, help="Prozesse je Orakel-Arm für λ*")
    ap.add_argument("--instanzen", default=",".join(TEST))
    ap.add_argument("--label", default="orakel")
    a = ap.parse_args()
    if a.was == "alle":
        print(alle(a.instanzen.split(","), a.zeit, a.pool, a.label))
    else:
        print(bericht(a.lauf))


if __name__ == "__main__":
    main()
