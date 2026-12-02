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

Gestörtes Orakel (`--sigma`, Beschluss 01.12.2026): Wie genau muss der Vorschlag sein? Je σ > 0 ein weiterer Arm
`orakel_s<σ>`, der statt λ* den Vorschlag λ' mit slog(λ'·sk) = slog(λ*·sk) + σ·z nimmt (je Standort, z ~ N(0, 1),
sk = m / max(|θ̂_s|, 1), slog(v) = sign(v)·log(1 + |v|): dasselbe Maß wie der Trainingsverlust, Huber im Mittel
0,03 / 0,12 / 0,43 / 0,78 bei σ = 0,25 / 0,5 / 1 / 1,5). z hängt nur von (Instanz, Runde, Szenario) ab, also gleiche
Zufallszahlen in allen Armen. Alles andere wie beim Orakel-Arm.

Nur Richtung (`--art richtung`, Beschluss 01.12.2026): Arme `richtung` bzw. `richtung_s<σ>` wie oben, aber
`KonfigCL.vorschlag_modus = "richtung"`: λ' kommt nur als (K+1)-te Richtung in den Spann, das erste MILP läuft wie bei C&L
am ersten LP-Punkt. Frage: Ist ein schlechter Vorschlag dann unschädlich, und wie viel vom Orakelgewinn bleibt ohne
Start? Protokoll zusätzlich: `gewicht_zusatz` = |β_(K+1)|·‖λ'‖₁ / Σ_b |β_b|·‖d_b‖₁ des eingefügten Cuts (Anteil
von λ' an der Steigung; die Richtungen haben verschiedene Längen, darum mit ‖d_b‖₁ gewichtet).

Zentrierte Suche (`--art zentriert`, Stufe 2, Beschluss 02.12.2026): Arme `zentriert` bzw. `zentriert_s<σ>` mit
`KonfigCL.vorschlag_modus = "zentriert"`: Separation Z3 um λ' (`sslp_wirte/zentriert.py`; Sieger des Offline-Filters
Stufe 1). Mehrere Arten in einem Lauf: `--art start,zentriert` (gepaart, gleiche Last und gleiche Zufallszahlen).
Vorab-Regel Stufe 2 (Nutzer, 02.12.2026), im Bericht ausgewertet, wenn orakel- und zentriert-Arme vorhanden sind:
- Robustheit (Hauptkriterium): zentriert_s0.1 besteht die Gewinnregel gegen cl (≥ 3/4 früher bei 1 %, SGM −25 %)
  und hat ein kleineres SGM der Zeit bis 1 % als orakel_s0.1.
- Nichtunterlegenheit: SGM(zentriert) ≤ 1,10 · SGM(orakel) bei exaktem λ* (σ = 0).
- Beide erfüllt → die zentrierte Suche ersetzt den bisherigen Ansatz. Lauf mit σ ∈ {0; 0,1; 0,3}; σ = 0,3 nur
  beschreibend.

Gemeinsamer Pool (`--gemeinsam`, 02.12.2026; Vorschlag der WS08 in `orakel_online/.../NOTIZ_POOL.md`): Statt eines
festen Pools je Orakel-Arm führt der Startprozess `alle` einen Pool mit `--pool` Prozessen für alle Arme (Dienst über
`multiprocessing.managers`, nur 127.0.0.1, zufälliger Schlüssel je Lauf). Freie Prozesse gehen an die Arme, die noch
rechnen. Dazu ein Zwischenspeicher: Aufgaben mit bitgleicher Eingabe (Instanz, Szenario, x̂, θ̂_s, Historie), etwa
Runde 1 aller Orakel-Arme einer Instanz, werden nur einmal gerechnet; das Ergebnis ist dasselbe (Gurobi 1 Thread,
deterministisch). Die Wirtszeit ändert sich dadurch nicht (Uhr ohne Orakelzeit), nur die Wandzeit. Ohne
`--gemeinsam` unverändert (Pool je Arm).

Aufruf (aus BDD3/SSLP, Umgebung .venv-g10):
  python -m netz_sslp.orakel_online alle [--pool 12] [--zeit 3600] [--instanzen a,b] [--label orakel] [--sigma 0]
                                         [--art start,richtung,zentriert] [--gemeinsam]
    --sigma: Liste der Orakel-Arme, z. B. 0,0.25,0.5,1 (0 = exaktes λ*, Arm „orakel“, „richtung“ bzw. „zentriert“)
    --art: Komma-Liste; je Art und σ ein Arm
  python -m netz_sslp.orakel_online bericht <ordner der Suiten>   (auf dem Mac; braucht die C&L-Ergebnisdateien)
Ausgabe: netz_sslp/orakel_online/<zeit>_<label>/<arm>/<instanz>/ (ergebnis.json/.txt, stdout.log, orakel.jsonl).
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
import hashlib
import secrets
import threading
import zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing.managers import BaseManager
from pathlib import Path

import numpy as np

from sslp_wirte.cl import KonfigCL, rstr_lag

from .instanzen import TEST

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "orakel_online"
ARME = ("cl", "orakel")                                 # Standard (Lauf 30.11.2026)


ARTEN = {"start": "orakel", "richtung": "richtung", "zentriert": "zentriert"}       # Art → Armname


def arm_name(sigma: float, art: str = "start") -> str:
    basis = ARTEN[art]
    return basis if sigma == 0 else f"{basis}_s{sigma:g}"


def stoeren(g: np.ndarray, sigma: float, theta_s: float, z: np.ndarray) -> np.ndarray:
    """slog(g'·sk) = slog(g·sk) + σ·z (Code-Vorzeichen g = −λ; slog ist ungerade, das Vorzeichen spielt keine Rolle)."""
    sk = len(g) / max(abs(float(theta_s)), 1.0)
    u = np.sign(g * sk) * np.log1p(np.abs(g * sk)) + sigma * z
    return np.sign(u) * np.expm1(np.abs(u)) / sk


def huber_mittel(d: np.ndarray) -> float:
    a = np.abs(d)
    return float(np.mean(np.where(a < 1, 0.5 * a ** 2, a - 0.5)))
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
    def __init__(self, name: str, pool: ProcessPoolExecutor, protokoll: Path, sigma: float = 0.0, start: bool = True):
        self.name, self.pool, self.protokoll, self.sigma, self.start = name, pool, protokoll, sigma, start
        self.futures, self.aktuell, self.runde = {}, {}, 0

    def runde_start(self, ktx, auswahl) -> None:
        x = np.asarray(ktx.x, float)
        self.runde = ktx.runde
        self.futures = {s: self.pool.submit(_lambda_stern, self.name, s, x, float(ktx.theta[s]),
                                            [list(h) for h in ktx.historie[s]]) for s in auswahl}

    def vorschlag(self, s: int, ktx, richtungen):
        r = self.futures.pop(s).result()
        self.aktuell[s] = r
        g = r["g"]
        if g is None or not np.all(np.isfinite(g)) or np.abs(g).max() == 0:
            return None
        if self.sigma > 0:
            z = np.random.default_rng([zlib.crc32(self.name.encode()), self.runde, s]).standard_normal(len(g))
            r["huber"] = huber_mittel(self.sigma * z)
            g = stoeren(g, self.sigma, float(ktx.theta[s]), z)
        return g

    def beobachter(self, ev: dict) -> None:
        r = self.aktuell.pop(ev["s"], {})
        x, th = np.asarray(ev["x"], float), float(ev["theta_s"])
        zeile = dict(runde=ev["runde"], s=ev["s"], zusatz=bool(ev["zusatz"]), cut=bool(ev["cut"]),
                     milps=int(ev["schritte"]), grund=ev["grund"], milp_zeit=float(ev["milp_zeit"]),
                     h_stern=r.get("h"), orakel_milps=r.get("milps"), orakel_zeit=r.get("zeit"),
                     orakel_grund=r.get("grund"), orakel_cut=r.get("cut"), huber=r.get("huber"),
                     zwischenspeicher=r.get("zwischenspeicher"))
        if ev["cut"]:
            zeile["h_cut"] = float((ev["L"] - np.asarray(ev["pi"]) @ x) / ev["pi0"] - th)
        if ev.get("n_umz") is not None:
            zeile["n_umz"] = int(ev["n_umz"])
        if ev["zusatz"] and ev["cut"] and ev.get("beta") is not None:
            b = np.abs(np.asarray(ev["beta"], float)) * np.array([np.abs(np.asarray(r, float)).sum() for r in ev["basis"]])
            zeile["gewicht_zusatz"] = float(b[-1] / b.sum()) if b.sum() > 0 else None
        if self.start and ev["zusatz"] and ev["protokoll"]:
            sch, pi_s, pi0_s = ev["protokoll"][0]
            zeile["h_start"] = float((sch - np.asarray(pi_s) @ x) / pi0_s - th)
            zeile["start_behalten"] = bool(ev["cut"]) and bool(np.allclose(ev["pi"], pi_s, rtol=0, atol=1e-12)
                                                               and abs(ev["pi0"] - pi0_s) < 1e-12)
        with open(self.protokoll, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(zeile) + "\n")


# ---------- Gemeinsamer Pool (Dienst im Startprozess, Zugriff aus den Einzelläufen) ----------

class _Dienst:
    """λ*-Aufgaben aller Arme in einem Prozess-Pool, mit Zwischenspeicher für bitgleiche Eingaben."""

    def __init__(self, n: int):
        self.pool = ProcessPoolExecutor(n)
        self.lock = threading.Lock()
        self.cache: dict[str, object] = {}
        self.aufgaben = self.treffer = 0

    def rechne(self, name: str, s: int, x, th: float, hist: list) -> dict:
        h = np.asarray(hist, float) if len(hist) else np.zeros((0, 0))
        key = hashlib.sha256(b"|".join([name.encode(), str(int(s)).encode(), np.asarray(x, float).tobytes(),
                                        np.float64(th).tobytes(), str(h.shape).encode(), h.tobytes()])).hexdigest()
        with self.lock:
            self.aufgaben += 1
            f = self.cache.get(key)
            treffer = f is not None
            if treffer:
                self.treffer += 1
            else:
                f = self.cache[key] = self.pool.submit(_lambda_stern, name, s, x, th, hist)
        return dict(f.result(), zwischenspeicher=treffer)

    def stand(self) -> dict:
        with self.lock:
            return dict(aufgaben=self.aufgaben, treffer=self.treffer)


class _DienstManager(BaseManager):
    pass


class _FernPool:
    """Wie ein Executor für OrakelHook: `submit(fn, *args)` reicht die Aufgabe an den gemeinsamen Dienst."""

    def __init__(self, adresse: str, schluessel: str):
        host, port = adresse.rsplit(":", 1)
        _DienstManager.register("dienst")
        self.m = _DienstManager(address=(host, int(port)), authkey=bytes.fromhex(schluessel))
        self.m.connect()
        self.d = self.m.dienst()
        self.threads = ThreadPoolExecutor(64)     # je Thread eine eigene Verbindung (BaseProxy)

    def submit(self, fn, *args):
        return self.threads.submit(self.d.rechne, *args)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.threads.shutdown(wait=False, cancel_futures=True)


# ---------- Einzellauf und Start ----------

def einzellauf(ordner: Path) -> None:
    from vorversuch_netz.erfassung import instanz
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    inst = instanz(a["instanz"])
    k = KonfigCL(**a["konfig"])
    t0 = time.time()
    if a["arm"] != "cl":
        (ordner / "orakel.jsonl").unlink(missing_ok=True)
        dienst = os.environ.get("ORAKEL_DIENST")
        with (_FernPool(dienst, os.environ["ORAKEL_SCHLUESSEL"]) if dienst else ProcessPoolExecutor(a["pool"])) as pool:
            hook = OrakelHook(a["instanz"], pool, ordner / "orakel.jsonl", a.get("sigma", 0.0),
                              k.vorschlag_modus in ("start", "zentriert"))     # erstes MILP bei λ'
            erg = rstr_lag(inst, k, ausgabe=ordner / "ergebnis", vorschlag=hook.vorschlag,
                           beobachter=hook.beobachter, runde_start=hook.runde_start)
    else:
        erg = rstr_lag(inst, k, ausgabe=ordner / "ergebnis")
    print(f"fertig: LB {erg['lb']}, Runden {erg['runden']}, Abbruch {erg['abbruch']}, Wirtszeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)


def alle(instanzen: list[str], zeit: float, pool: int, label: str, sigmas: list[float],
         arten: tuple[str, ...] = ("start",), gemeinsam: bool = False) -> Path:
    import gurobipy
    jetzt = dt.datetime.now().astimezone()
    lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
    arme = {"cl": None, **{arm_name(s, art): s for art in arten for s in sigmas}}
    art_von = {arm_name(s, art): art for art in arten for s in sigmas}
    jobs = []
    for arm, sigma in arme.items():
        for name in instanzen:                     # alle Läufe gleichzeitig: gleiche Last für alle Arme
            job = lauf / arm / name
            job.mkdir(parents=True)
            konfig = dict(early=True, zeitlimit=zeit, uhr_ohne_vorschlag=(sigma is not None))
            if sigma is not None:
                konfig["vorschlag_modus"] = art_von[arm]
            (job / "auftrag.json").write_text(json.dumps({"instanz": name, "arm": arm, "konfig": konfig,
                                                          "pool": pool, "sigma": sigma}, indent=1), encoding="utf-8")
            jobs.append(job)
    meta = {"start": jetzt.isoformat(timespec="seconds"), "befehl": " ".join(sys.argv), "instanzen": instanzen,
            "arme": arme, "arten": list(arten), "pool": pool, "pool_gemeinsam": gemeinsam, "zeitlimit": zeit, "orakel": dict(alpha_c=ALPHA_C, delta=DELTA, budget=BUDGET),
            "verfahren": KonfigCL(early=True, zeitlimit=zeit).name(), "python": platform.python_version(),
            "numpy": np.__version__, "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
            "rechner": {"system": platform.platform(), "cpu": platform.processor() or platform.machine(),
                        "kerne": os.cpu_count()}}
    (lauf / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Lauf: {lauf}", flush=True)
    env = os.environ | {"PYTHONUTF8": "1"}
    dienst = None
    if gemeinsam:
        dienst = _Dienst(pool)
        schluessel = secrets.token_hex(16)
        _DienstManager.register("dienst", callable=lambda: dienst)
        server = _DienstManager(address=("127.0.0.1", 0), authkey=bytes.fromhex(schluessel)).get_server()
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env |= {"ORAKEL_DIENST": f"127.0.0.1:{server.address[1]}", "ORAKEL_SCHLUESSEL": schluessel}
        print(f"gemeinsamer Pool: {pool} Prozesse, Dienst {env['ORAKEL_DIENST']}", flush=True)

    def ausfuehren(job: Path) -> int:
        with open(job / "stdout.log", "w", encoding="utf-8") as log:
            r = subprocess.run([sys.executable, "-m", "netz_sslp.orakel_online", "_einzel", str(job)], cwd=SSLP,
                               stdout=log, stderr=subprocess.STDOUT, env=env)
        print(f"[{dt.datetime.now():%H:%M:%S}] {job.parent.name}/{job.name}: Rückgabe {r.returncode}", flush=True)
        return r.returncode

    with ThreadPoolExecutor(len(jobs)) as ex:
        codes = list(ex.map(ausfuehren, jobs))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    meta["rueckgaben"] = {f"{j.parent.name}/{j.name}": c for j, c in zip(jobs, codes)}
    if dienst is not None:
        meta["zwischenspeicher"] = dienst.stand()
        dienst.pool.shutdown(wait=False, cancel_futures=True)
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
    """Bericht für beliebig viele Arme; Vorab-Regel je Orakel-Arm gegen „cl“ desselben Laufs."""
    from sslp_wirte.auswertung import PAPER, kennzahlen, lesen, sgm
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    arme = list(meta.get("arme", {a: None for a in ARME}))
    orakel = [a for a in arme if a != "cl"]
    namen = meta["instanzen"]
    d = {}                                          # d[name][arm] = Kennzahlen
    for name in namen:
        _, z = lesen(PAPER / f"{name}_BnC.txt")
        d[name] = {}
        for arm in arme:
            e = json.loads((lauf / arm / name / "ergebnis.json").read_text(encoding="utf-8"))
            v = e["verlauf"]
            k = kennzahlen(lesen(lauf / arm / name / "ergebnis.txt")[0], z)
            sep = sum(r["szenarien"] for r in v)
            n_unter = v[-1]["n_unter"] if v else 0
            luecke = lambda w: 100 * (z - w["lb"]) / abs(z)
            p = lauf / arm / name / "orakel.jsonl"
            prot = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
            k.update(abbruch=e["abbruch"], mps=(n_unter / sep) if sep else None,
                     spm=(v[-1]["unter"] / n_unter) if n_unter else None, netz=v[-1].get("netz", 0.0) if v else 0.0,
                     milps_1pz=next((w["n_unter"] for w in v if luecke(w) <= 1.0), None),
                     nach={r: luecke(v[r - 1]) if len(v) >= r else None for r in (1, 3, 5, 10, 15)}, prot=prot)
            d[name][arm] = k
    t1 = lambda name, arm: d[name][arm]["zeit_1pz"] or 3600.0

    md = ["# Orakel-Online-Test: Ergebnis", "",
          f"Lauf `{lauf.name}`, Rechner {meta['rechner']['system']}, Gurobi {meta['gurobi']}, Pool {meta['pool']}. "
          "Uhr in den Orakel-Armen ohne Orakelzeit. Lücke in % zu z* (C&L `_BnC.txt`), Zeiten in Wirtszeit.", "",
          "Arme: cl = C&L-Nachbau; orakel = λ* als Start und 11. Richtung; richtung = λ* nur als 11. Richtung (erstes "
          "MILP wie C&L); zentriert = zentrierte Suche Z3 um λ*; Suffix _s<σ> = λ* gestört mit σ im slog-Raum (Huber im Mittel ≈ 0,005 / 0,03 / 0,12 / 0,43 "
          "bei σ = 0,1 / 0,25 / 0,5 / 1).", ""]

    md += ["## Zusammenfassung je Arm", "",
           "Vorab-Regel je Orakel-Arm gegen cl: Gewinn, wenn auf mindestens 3 der 4 Instanzen 1 % früher und das "
           "verschobene geometrische Mittel der Zeit bis 1 % (Shift 10 s, nicht erreicht = 3.600 s) um mindestens "
           "25 % sinkt.", "",
           "| Arm | Zeit bis 1 % (SGM, s) | früher als cl | Senkung | Regel | 1 % erreicht | mittlere Endlücke | "
           "s je MILP (Mittel) | MILPs bis 1 % zu cl (geom.) | Huber der Störung | Startcut behalten (Runde ≥ 2) | "
           "h_start/h* (Runde ≥ 2, Median) | Gewicht λ' im Cut (Runde ≥ 2, Median) | Orakelzeit (Wand, s) |",
           "|---|--:|--:|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    t_cl = sgm([t1(n, "cl") for n in namen])
    for arm in arme:
        t = sgm([t1(n, arm) for n in namen])
        prot = [r for n in namen for r in d[n][arm]["prot"]]
        spaet = [r for r in prot if r["runde"] >= 2 and r["zusatz"]]
        sb = [r["start_behalten"] for r in spaet if "start_behalten" in r]
        hs = _med([r["h_start"] / r["h_stern"] for r in spaet if r.get("h_start") is not None and r.get("h_stern")])
        hu = [r["huber"] for r in prot if r.get("huber") is not None]
        gw = _med([r.get("gewicht_zusatz") for r in spaet])
        m1 = [(d[n][arm]["milps_1pz"], d[n]["cl"]["milps_1pz"]) for n in namen]
        mq = (math.exp(statistics.fmean(math.log(a / b) for a, b in m1)) if all(a and b for a, b in m1) else None)
        if arm == "cl":
            frueher, senkung, regel = "–", "–", "–"
        else:
            f_n = sum(t1(n, arm) < t1(n, "cl") for n in namen)
            s = 1 - t / t_cl
            frueher, senkung = f"{f_n}/{len(namen)}", f"{100 * s:.0f} %"
            regel = "**Gewinn**" if f_n >= 3 and s >= 0.25 else "kein Gewinn"
        md.append(f"| {arm} | {t:.0f} | {frueher} | {senkung} | {regel} | "
                  f"{sum(d[n][arm]['zeit_1pz'] is not None for n in namen)}/{len(namen)} | "
                  f"{statistics.fmean(d[n][arm]['luecke_ende'] for n in namen):.2f} % | "
                  f"{_f(statistics.fmean(d[n][arm]['spm'] or 0 for n in namen), 3)} | {_f(mq)} | "
                  f"{_f(statistics.fmean(hu) if hu else None)} | {_f(sum(sb) / len(sb) if sb else None)} | "
                  f"{_f(hs)} | {_f(gw)} | {sum(d[n][arm]['netz'] for n in namen):.0f} |")

    if all(a in arme for a in ("orakel", "zentriert", "orakel_s0.1", "zentriert_s0.1")):
        sg = lambda arm: sgm([t1(nm, arm) for nm in namen])
        f_n = sum(t1(nm, "zentriert_s0.1") < t1(nm, "cl") for nm in namen)
        senk = 1 - sg("zentriert_s0.1") / t_cl
        rob = f_n >= 3 and senk >= 0.25 and sg("zentriert_s0.1") < sg("orakel_s0.1")
        nicht = sg("zentriert") <= 1.10 * sg("orakel")
        umz = {arm: statistics.fmean(r["n_umz"] for nm in namen for r in d[nm][arm]["prot"] if "n_umz" in r)
               for arm in arme if arm.startswith("zentriert") and any("n_umz" in r for nm in namen
                                                                     for r in d[nm][arm]["prot"])}
        md += ["", "## Vorab-Regel Stufe 2 (zentrierte Suche gegen bisherigen Ansatz)", "",
               "| Kriterium | Wert | erfüllt |", "|---|---|---|",
               f"| Robustheit: zentriert_s0.1 gegen cl (≥ 3/4 früher, SGM −25 %) | {f_n}/{len(namen)} früher, "
               f"{100 * senk:.0f} % | {'ja' if f_n >= 3 and senk >= 0.25 else 'nein'} |",
               f"| Robustheit: SGM zentriert_s0.1 < orakel_s0.1 | {sg('zentriert_s0.1'):.0f} gegen "
               f"{sg('orakel_s0.1'):.0f} s | {'ja' if sg('zentriert_s0.1') < sg('orakel_s0.1') else 'nein'} |",
               f"| Nichtunterlegenheit: SGM zentriert ≤ 1,10 · orakel (σ = 0) | {sg('zentriert'):.0f} gegen "
               f"{sg('orakel'):.0f} s ({sg('zentriert') / sg('orakel'):.2f}) | {'ja' if nicht else 'nein'} |", "",
               f"**Ergebnis: {'die zentrierte Suche ersetzt den bisherigen Ansatz' if rob and nicht else 'kein Ersatz des bisherigen Ansatzes'}.**",
               "", "Umzentrierungen je Separation (Mittel): " + ", ".join(f"{a}: {v:.2f}" for a, v in umz.items())]

    def tabelle(titel: str, wert) -> None:
        nonlocal md
        md += ["", f"## {titel}", "", "| Instanz | " + " | ".join(arme) + " |", "|---|" + "--:|" * len(arme)]
        for n in namen:
            md.append(f"| {n} | " + " | ".join(wert(d[n][a]) for a in arme) + " |")

    tabelle("Zeit bis 1 % (s, Wirtszeit)", lambda k: _f(k["zeit_1pz"], 0))
    tabelle("Wirts-MILPs bis 1 % (uhrunabhängig)", lambda k: str(k["milps_1pz"]) if k["milps_1pz"] else "–")
    tabelle("Lücke nach Runde 3 / 5 / 10 (%, uhrunabhängig)",
            lambda k: " / ".join(_f(k["nach"][r], 1) for r in (3, 5, 10)))
    tabelle("Runden bis Abbruch / Endlücke (%)", lambda k: f"{k['runden']} / {_f(k['luecke_ende'])}")
    tabelle("MILPs je Separation / s je MILP", lambda k: f"{_f(k['mps'])} / {_f(k['spm'], 3)}")
    md += ["", "Kontrolle der Last: „s je MILP“ von cl sollte nahe am Lauf vom 30.11. liegen (0,19–0,29 s); MILPs bei "
           "λ* sind in sich teurer (Lauf 30.11.: 0,32–0,64 s)."]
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
    ap.add_argument("--pool", type=int, default=12, help="Prozesse je Orakel-Arm für λ* (mit --gemeinsam: insgesamt)")
    ap.add_argument("--gemeinsam", action="store_true", help="ein Pool für alle Arme, mit Zwischenspeicher")
    ap.add_argument("--instanzen", default=",".join(TEST))
    ap.add_argument("--label", default="orakel")
    ap.add_argument("--sigma", default="0", help="Orakel-Arme: Störung σ, Komma-Liste (0 = exaktes λ*)")
    ap.add_argument("--art", default="start",
                    help="Komma-Liste aus start (λ' als erster MILP-Punkt und Richtung), richtung (nur (K+1)-te "
                         "Richtung), zentriert (zentrierte Suche Z3)")
    a = ap.parse_args()
    if a.was == "alle":
        print(alle(a.instanzen.split(","), a.zeit, a.pool, a.label, [float(s) for s in a.sigma.split(",")],
                   tuple(a.art.split(",")), a.gemeinsam))
    else:
        print(bericht(a.lauf))


if __name__ == "__main__":
    main()
