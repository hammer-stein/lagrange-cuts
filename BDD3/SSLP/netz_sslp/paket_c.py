"""Problemneutraler Treiber für Paket C (S3 Freigabe NLrb → S4 Einfrieren + Rauchtest → Hauptlauf), 24.12.2026.

Verallgemeinert den SMRCSP-Treiber `BDD3/SMRCSP/smrcsp/paket_c.py` (22./23.12.) hinter einem Wirts-Adapter (`Wirt`,
je Problem eine Unterklasse, erste Nutzerin FMCND). SMRCSP behält für S3–Hauptlauf seine eigene Kopie (abgeschlossen
mit Befund 24.12.), seine Orakelprobe (Teil 1, 26.12.) läuft hier (`smrcsp.teil1`); die Regeln gelten unverändert:

- Arme: `rls` (RLS* = C&L RstrMIP mit der Eichung aus Paket B), `1`–`3` (NLrb Bauform C, Netz der Saat auf der
  Wirtsuhr), dazu je Problem weitere fest eingestellte Arme (FMCND: `bdd3`). Neu: `orakel` (NLrb mit λ* aus dem Orakel,
  Störung σ 0,1, Orakelzeit nicht auf der Wirtsuhr) für die Potenzialprobe.
- S3 (Freigabe): Paper-Regel, NLrb Saat 1 gegen RLS* auf E: SGM-Faktor ≤ FREI_Q, Siege ≥ FREI_SIEGE, Schranken aller
  gelösten Arme verträglich. Sonst HALT.
- S4: Hauptlauf-Konfiguration einfrieren (SHA-256), Rauchtest im Hauptlauf-Modus auf der ersten E-Instanz.
- Hauptlauf: alle Arme verschränkt, nur Paper-Regel. Orakel-Wechsel vorbereitet (Variante a): Die Wurzel läuft bis zum
  eigenen Ende, der Paper-Stand wird nachträglich bestimmt (`gesamtzeit.lauf.paper_index`, liest nur), B&C nur dort;
  je Auftrag bleiben `cuts.npz` und `wurzel.json` (alle Phasenenden) liegen; `orakel` rechnet die übrigen Stände später
  (nur auf Wort des Nutzers).
- Rückfall nach `URTEIL S3 halt`: `probe --variante <v>` auf den schwächsten E-Instanzen, `kette --variante <v>`.

Potenzialprobe (FMCND 24.12., Nutzerentscheid): `orakel` gegen RLS* auf wenigen vorab festgelegten E-Instanzen (seit
27.12.: 6), Paper-Regel und Orakel-Wechsel, RLS*-Aufträge wie S3 (sie zählen dort mit). Seit 26.12. Teil 1 von Paket C
(`teil1`, Halt, kein Tor; Teil 2 nur auf Wort des Nutzers). Laufzeit seit 27.12. (Nutzerauftrag): je Instanz als Kette
RLS* → Orakel bis KAPPE_PAPER × RLS*-Zeit → Orakel-Wechsel bis KAPPE_WECHSEL × Bestzeit des anderen Arms (darüber
zensiert), ORAKEL_POOL Orakel-Prozesse, WECHSEL_POOL Stände gleichzeitig; die Lerndaten laufen nebenbei und werden am
Ende der Probe angehalten (`daten.pause`), Teil 2 setzt sie fort.

Jeder Auftrag ist ein eigener Prozess (`python -m <Wirt.MODUL> job <ordner>`); alle Stufen sind fortsetzbar.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SSLP = Path(__file__).resolve().parents[1]
if str(SSLP) not in sys.path:
    sys.path.insert(0, str(SSLP))

SAATEN = ("1", "2", "3")
SHIFT = 10.0
TOL = 1e-6
# Varianten der NLrb-Wurzel (Schlüsselwörter für `reihung_lag`, im Kern Standard aus; "" = eingefrorene Bauform C).
VARIANTEN = {"": {}, "ersatz": dict(null_ersatzskala=True)}


def lesen(pfad: Path):
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def schreiben(pfad: Path, wert) -> None:
    tmp = Path(pfad).with_suffix(".tmp")
    tmp.write_text(json.dumps(wert, indent=1, default=float), encoding="utf-8")
    tmp.replace(pfad)


def mitschreiben(ordner: dict, ziel: Path) -> dict | None:
    """Zeit bis 1 % Lücke als zweites Maß (Nutzerentscheid 30.12.2026), nur Auskunft, kein Tor."""
    from netz_sslp import eins_prozent as e
    return e.mitschreiben(ordner, ziel)


def sha(pfad) -> str:
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


class Wirt:
    """Adapter je Problem. Pflicht: MODUL, WURZEL, E, HAUPT, ZEIT, ZEIT_HAUPT, laden, rls_konfig, nlrb_konfig, baum,
    cuts_speichern, fingerabdruck. Die übrigen Haken haben Standardwerte."""
    MODUL: str                      # python -m MODUL job <ordner>
    WURZEL: Path                    # Arbeitsordner der Auftragsprozesse
    RAUCH: bool = False
    E: list[str]                    # Entwicklung (S3, Probe, Potenzial, S4-Rauch)
    HAUPT: dict[str, list[str]]     # Testmengen des Hauptlaufs, z. B. {"P": [...], "T": [...]}
    ARME_HAUPT: tuple = ("rls", *SAATEN)
    ZEIT: float                     # Zeitgrenze S3/Probe/Potenzial (wie S2)
    ZEIT_HAUPT: float
    RAUCHZEIT: float = 300.0
    FREI_Q, FREI_SIEGE = 0.90, 7
    # Nutzerentscheid 30.12.2026 (CFL-S Teil 2): S3 nach dem Orakel-Wechsel, ohne Schwelle zum Bestehen; Halt nur bei
    # „klar schlecht“ = Faktor über S3_SCHLECHT (oder unverträglichen Schranken). None: alte Freigabe (FREI_Q, Paper).
    S3_SCHLECHT: float | None = None
    PROBE_N = 4
    POTENZIAL: list[str] = []
    POT_Q = 0.90
    SIGMA_ORAKEL = 0.1
    # Laufzeit der Probe (Nutzerauftrag 27.12.2026, „auf das Nötigste“; FMCND lief vorher ohne diese Hebel):
    ORAKEL_POOL = 8             # Hebel 2: Orakel-Prozesse je Orakel-Auftrag (Orakelzeit nicht auf der Wirtsuhr)
    ORAKEL_WAND = 12 * 3600.0
    KAPPE_PAPER: float | None = 2.0     # Hebel 1: Orakel-Arm bis KAPPE_PAPER × RLS*-Zeit (Paper-Regel), dann zensiert
    KAPPE_WECHSEL: float | None = 3.0   # Hebel 3: B&C eines Arms im Orakel-Wechsel bis KAPPE_WECHSEL × andere Bestzeit
    WECHSEL_POOL = 4            # Hebel 3: B&C-Stände eines Auftrags gleichzeitig (Minimum unabhängig davon)

    # ---- Haken je Problem
    def laden(self, name: str):
        raise NotImplementedError

    def rls_konfig(self, zeit: float, voll: bool) -> dict:
        """asdict(KonfigCL) von RLS* (voll: ohne Frühabbruch, die Paper-Regel wird nachträglich angewandt)."""
        raise NotImplementedError

    def nlrb_konfig(self, zeit: float, voll: bool, sigma: float | None = None) -> dict:
        """asdict(KonfigR) der Bauform C; sigma = None: Netz auf der Wirtsuhr, sonst Orakel mit Störung sigma."""
        raise NotImplementedError

    def zustand(self, ic):
        from sslp_wirte.benders import Zustand
        return Zustand.aufbauen(ic, threads=1)

    def frist_setzen(self, z, frist: float | None) -> None:
        """Wandfrist für Wirte, deren Benders-Level sie liest (FMCND); Standard: nichts."""

    def cuts_speichern(self, z, datei: Path) -> None:
        raise NotImplementedError

    def baum(self, ic, cuts: list, anzahl: int, budget: float, log: Path, lb: float) -> dict:
        """B&C auf dem Master aus den ersten `anzahl` Zeilen: dict(optimal, zeit, wert (UB), schranke (LB), …)."""
        raise NotImplementedError

    def fingerabdruck(self, name: str) -> str:
        raise NotImplementedError

    def anderer_arm(self, job: dict, ordner: Path) -> dict | None:
        """Ergebnis eines problemeigenen Arms (z. B. BDD3) im gemeinsamen Format, sonst None."""
        return None

    def anderer_auftrag(self, arm: str, n: str, zeit: float) -> dict:
        raise ValueError(f"unbekannter Arm {arm}")

    def code(self) -> dict:
        """Hashes des problemeigenen Codes für das Einfrieren."""
        return {}

    def modelle_lesen(self, suite: Path) -> dict:
        m = lesen(suite / "modelle.json")
        if self.RAUCH:                                     # Rauchtraining hat nur Saat 1
            m = {s: m.get(s, m["1"]) for s in SAATEN}
        return {s: str(Path(m[s]["modell"] if isinstance(m[s], dict) else m[s]).resolve()) for s in SAATEN}


# ---------------------------------------------------------------------------------------------------- ein Auftrag
def cuts_laden(datei: Path) -> list:
    """Masterzeilen (s, art, a, b, rhs). `art` (0 Benders, 1 Lagrange, 2 Zulässigkeit) ist nur Auskunft, der B&C
    braucht sie nicht. Dateien ohne `art` (BDD3-Arm bis 27.12.2026): 2 für Zulässigkeit (a = 0), sonst −1 (unbekannt)."""
    import numpy as np
    with np.load(datei) as d:
        art = d["art"] if "art" in d.files else np.where(np.asarray(d["a"]) == 0, 2, -1)
        return [(int(d["s"][k]), int(art[k]), float(d["a"][k]), d["b"][k].copy(), float(d["rhs"][k]))
                for k in range(len(d["s"]))]


def kandidat(w: Wirt, ic, cuts: list, st: dict, kappe: float, ordner: Path, i) -> dict | None:
    """B&C an Stand i (Eintrag aus `wurzel.json`) mit Budget Kappe − Wurzeluhr; None, wenn der Stand nicht gewinnen kann."""
    if st["zeit"] >= kappe:
        return None
    b = w.baum(ic, cuts, st["n_cuts"], kappe - st["zeit"], ordner / f"baum_{i}.log", st["lb"])
    return dict(gesamt=st["zeit"] + b["zeit"], wurzel=st["zeit"], n_cuts=st["n_cuts"], lb_wurzel=st["lb"], **b)


class _Abfangen:
    """Hängt sich in `benders.Zustand.aufbauen`: merkt den Zustand und setzt die Wandfrist (über einem schon
    eingehängten Vorschlag, z. B. `NetzVorschlag.einhaengen`)."""

    def __init__(self, w: Wirt, frist: float | None):
        from sslp_wirte.benders import Zustand
        self.w, self.frist, self.z = w, frist, None
        self.original = Zustand.__dict__["aufbauen"]

    def __enter__(self):
        from sslp_wirte.benders import Zustand
        vorher = Zustand.aufbauen.__func__
        selbst = self

        def aufbauen(cls, *ar, **kw):
            z = vorher(cls, *ar, **kw)
            selbst.w.frist_setzen(z, selbst.frist)
            selbst.z = z
            return z
        Zustand.aufbauen = classmethod(aufbauen)
        return self

    def __exit__(self, *_):
        from sslp_wirte.benders import Zustand
        Zustand.aufbauen = self.original


def einzel(w: Wirt, ordner: Path) -> None:
    """Ein Arm auf einer Instanz: Wurzel, Cut-Protokoll, Stände für den Orakel-Wechsel, B&C am Paper-Stand."""
    from gesamtzeit.lauf import paper_index, phasen
    job = lesen(ordner / "auftrag.json")
    t0 = time.time()
    anders = w.anderer_arm(job, ordner)
    if anders is not None:
        schreiben(ordner / "ergebnis.json", dict(anders, wandzeit=time.time() - t0))
        return
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.cl import KonfigCL, rstr_lag
    ic = w.laden(job["instanz"])
    arm, limit = job["arm"], float(job["zeit"])
    vorschlag = None
    if arm == "rls":
        z = w.zustand(ic)
        w.frist_setzen(z, t0 + limit)
        wurzel = rstr_lag(ic, KonfigCL(**job["konfig"]), zustand=z)
        art = "cl"
    else:
        k = KonfigR(**job["konfig"])
        if arm == "orakel":
            from reihung.orakel_r import OrakelR
            vorschlag = OrakelR(ic.name, k.orakel_pool, k.orakel_budget, k.orakel_sigma,
                                cache=ordner / "orakel_cache.jsonl", ersatz=True)   # λ* ≤ u-Kappe (25.12.)
            frist = None                                  # Wirtsuhr ohne Orakel: keine Wandfrist
        else:
            from netz_sslp.netz13_online import NetzVorschlag
            vorschlag = NetzVorschlag(ic, "szen0", Path(job["modell"]), None, None, None)
            frist = t0 + limit
        from sslp_wirte.benders import Zustand
        original = Zustand.__dict__["aufbauen"]
        try:
            if arm != "orakel":
                vorschlag.einhaengen()
            with _Abfangen(w, frist) as fang:
                wurzel = reihung_lag(ic, k, vorschlag, **VARIANTEN[job.get("variante", "")])
        finally:
            Zustand.aufbauen = original
            if hasattr(vorschlag, "ex"):
                vorschlag.ex.shutdown()
        z, art = fang.z, "nlrb"
    if z.n_cuts != len(z.master.cuts):
        raise RuntimeError(f"Zählung der Masterzeilen weicht ab: n_cuts {z.n_cuts}, Zeilen {len(z.master.cuts)}")
    w.cuts_speichern(z, ordner / "cuts.npz")
    cuts = cuts_laden(ordner / "cuts.npz")                    # B&C aus dem Protokoll, wie später der Orakel-Schritt
    lp_cuts = next((k for k, c in enumerate(cuts) if c[1] == 1), len(cuts))
    verlauf = wurzel["verlauf"]
    ende = len(verlauf) - 1
    idx = paper_index(wurzel, art, ic.S) if verlauf else None
    paper = ende if idx is None or not job["voll"] else idx
    stand = {-1: dict(zeit=z.aufbauzeit + wurzel["schranken_zeit"][0], n_cuts=lp_cuts, lb=wurzel["lp_schranke"])}
    for i in sorted({q["i"] for q in phasen(wurzel, art, ic.S)} | {paper, ende} - {-1}):
        stand[i] = dict(zeit=z.aufbauzeit + verlauf[i]["zeit"], n_cuts=verlauf[i]["n_cuts"], lb=verlauf[i]["lb"])
    schreiben(ordner / "wurzel.json", dict(art=art, paper=paper, ende=ende, abbruch=wurzel["abbruch"],
                                           aufbauzeit=z.aufbauzeit, n_cuts=len(cuts),
                                           staende={str(i): s for i, s in stand.items()}))
    kp = kandidat(w, ic, cuts, stand[paper], limit, ordner, paper)
    schreiben(ordner / "ergebnis.json", dict(
        instanz=ic.name, arm=arm, paper=paper, kandidaten={} if kp is None else {str(paper): kp}, zeitlimit=limit,
        abbruch=wurzel["abbruch"], lp_schranke=wurzel["lp_schranke"], wandzeit=time.time() - t0,
        vorschlaege=None if vorschlag is None else int(getattr(vorschlag, "vorschlaege", 0)),
        vorschlag_zeit=None if vorschlag is None else float(getattr(vorschlag, "zeit", 0.0)),
        orakel_zeit=wurzel["wandzeit"] - wurzel["zeit"] if arm == "orakel" else None))   # Wand − Wirtsuhr


def orakel_einzel(w: Wirt, ordner: Path) -> None:
    """Orakel-Wechsel ab dem gespeicherten Stand eines Auftrags: B&C an allen übrigen Phasenenden (und LP-Stand,
    Ende), Kappe = beste optimale Gesamtzeit bisher, beginnend mit dem Paper-Stand. Reihenfolge absteigend (26.12.2026):
    Späte Stände mit hoher LB lösen schnell und setzen die Kappe früh. Seit 27.12.2026 rechnen bis zu WECHSEL_POOL
    Stände gleichzeitig (je ein Prozess `stand_job`); jeder Stand bekommt die Kappe bei seinem Start. Das Minimum hängt
    weder von Reihenfolge noch Gleichzeitigkeit ab: Ein Stand, der gewinnen kann, liegt stets unter der Kappe und löst
    in seinem Budget. Optional `wechsel.json` (Probe, Hebel 3): zusätzliche Kappe; was darüber liegt, gilt als zensiert
    (`kappe` in `orakel.json`, `zeit` zählt höchstens bis dorthin)."""
    import threading
    e, wz = lesen(ordner / "ergebnis.json"), lesen(ordner / "wurzel.json")
    if not (ordner / "cuts.npz").exists():
        raise RuntimeError(f"cuts.npz fehlt: {ordner}")
    extra = lesen(ordner / "wechsel.json")["kappe"] if (ordner / "wechsel.json").exists() else None
    pk = e["kandidaten"].get(str(e["paper"]))
    kappe = [min(float(e["zeitlimit"]), pk["gesamt"] if pk and pk["optimal"] else math.inf,
                 math.inf if extra is None else float(extra))]
    sperre, aus = threading.Lock(), {}
    im_prozess = w.WECHSEL_POOL <= 1                  # nacheinander im eigenen Prozess (wie bis 26.12.)
    if im_prozess:
        ic, cuts = w.laden(e["instanz"]), cuts_laden(ordner / "cuts.npz")
        if len(cuts) != wz["n_cuts"]:
            raise RuntimeError(f"cuts.npz passt nicht zu wurzel.json: {ordner}")

    def eins(i: int) -> None:
        st = wz["staende"][str(i)]
        with sperre:
            kp = kappe[0]
        if st["zeit"] >= kp:
            return
        if im_prozess:
            k = kandidat(w, ic, cuts, st, kp, ordner, i)
            if k is not None:
                aus[str(i)] = k
                if k["optimal"]:
                    kappe[0] = min(kappe[0], k["gesamt"])
            return
        datei = ordner / f"stand_{i}.json"
        schreiben(datei, dict(instanz=e["instanz"], n_cuts=wz["n_cuts"], i=i, stand=st, kappe=kp))
        with (ordner / f"stand_{i}.log").open("a", encoding="utf-8") as log:
            r = subprocess.run([sys.executable, "-m", w.MODUL, "stand_job", str(datei)], cwd=w.WURZEL, stdout=log,
                               stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1"))
        if r.returncode:
            raise subprocess.CalledProcessError(r.returncode, f"{w.MODUL} stand_job {datei}")
        k = lesen(ordner / f"stand_{i}_ergebnis.json")["k"]
        if k is not None:
            with sperre:
                aus[str(i)] = k
                if k["optimal"]:
                    kappe[0] = min(kappe[0], k["gesamt"])

    staende = sorted((int(j) for j in wz["staende"] if int(j) != e["paper"]), reverse=True)
    with ThreadPoolExecutor(max(1, w.WECHSEL_POOL)) as pool:
        list(pool.map(eins, staende))
    schreiben(ordner / "orakel.json", dict(instanz=e["instanz"], arm=e["arm"], kappe=extra,
                                           kandidaten={i: aus[i] for i in sorted(aus, key=int)}))


def stand_einzel(w: Wirt, datei: Path) -> None:
    """Ein Stand des Orakel-Wechsels (Prozess von `orakel_einzel`): B&C mit Budget Kappe − Wurzeluhr."""
    a = lesen(datei)
    ordner = datei.parent
    cuts = cuts_laden(ordner / "cuts.npz")
    if len(cuts) != a["n_cuts"]:
        raise RuntimeError(f"cuts.npz passt nicht zu wurzel.json: {ordner}")
    k = kandidat(w, w.laden(a["instanz"]), cuts, a["stand"], float(a["kappe"]), ordner, a["i"])
    schreiben(ordner / f"stand_{a['i']}_ergebnis.json", dict(k=k))


# ---------------------------------------------------------------------------------------------------- Aufträge
def job_ordner(ordner: Path, n: str, arm: str, variante: str = "") -> Path:
    return ordner / (f"{n}__{arm}" + (f"_{variante}" if variante and arm in SAATEN else ""))


def auftrag(w: Wirt, n: str, arm: str, modelle: dict, limit: float, voll: bool, variante: str = "",
            wurzel: float | None = None) -> dict:
    """Auftrag eines Arms; `wurzel` (nur S4-Rauchtest): Grenze der Wurzel unter der Auftragsgrenze, damit auch auf
    Problemen mit langer Wurzel (SNIP) ein B&C am Paper-Stand gerechnet und geprüft wird (25.12.2026)."""
    tw = limit if wurzel is None else wurzel
    if arm == "rls":
        k = w.rls_konfig(tw, voll)
    elif arm == "orakel":
        k = w.nlrb_konfig(tw, voll, sigma=w.SIGMA_ORAKEL)
    elif arm in SAATEN:
        k = w.nlrb_konfig(tw, voll)
    else:
        return dict(instanz=n, arm=arm, zeit=limit, voll=voll, **w.anderer_auftrag(arm, n, limit))
    a = dict(instanz=n, arm=arm, modell=modelle.get(arm), zeit=limit, voll=voll, konfig=k)
    if variante and arm in SAATEN:
        a["variante"] = variante
    return a


def messen(w: Wirt, ordner: Path, inst: list[str], arme: tuple, modelle: dict, parallel: int, limit: float,
           voll: bool, auftraege: dict | None = None, variante: str = "", wurzel: float | None = None) -> dict:
    """Aufträge (Instanz × Arm) verschränkt anlegen und ausführen; vorhandene Ergebnisse bleiben (fortsetzbar)."""
    if variante not in VARIANTEN:
        raise ValueError(f"unbekannte Variante {variante!r}")
    jobs = []
    for n in inst:
        for arm in arme:
            ziel = job_ordner(ordner, n, arm, variante)
            ziel.mkdir(parents=True, exist_ok=True)
            a = (auftraege[n][arm] if auftraege else auftrag(w, n, arm, modelle, limit, voll, variante, wurzel))
            pfad = ziel / "auftrag.json"
            if pfad.exists() and lesen(pfad) != json.loads(json.dumps(a, default=float)):
                raise RuntimeError(f"Auftrag weicht ab: {ziel}")
            schreiben(pfad, a)
            jobs.append(ziel)
    ausfuehren(w, jobs, "job", "ergebnis.json", parallel)
    return {(n, arm): lesen(job_ordner(ordner, n, arm, variante) / "ergebnis.json") for n in inst for arm in arme}


def ausfuehren(w: Wirt, jobs: list[Path], stufe: str, fertig: str, parallel: int) -> None:
    """Je Auftrag ein Prozess (`<MODUL> <stufe> <ordner>`), höchstens `parallel` gleichzeitig; fertige übersprungen."""
    def eins(job: Path) -> None:
        if (job / fertig).exists():
            return
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1")
        for versuch in (1, 2):                   # ein zweiter Versuch bei Absturz (z. B. Lizenz-Token, Netz)
            with (job / ("stdout.log" if stufe == "job" else f"{stufe}.log")).open("a", encoding="utf-8") as log:
                if versuch == 2:
                    log.write("\n=== zweiter Versuch nach Absturz ===\n")
                    log.flush()
                r = subprocess.run([sys.executable, "-m", w.MODUL, stufe, str(job)], cwd=w.WURZEL, stdout=log,
                                   stderr=subprocess.STDOUT, env=env)
            if r.returncode == 0:
                return
        raise subprocess.CalledProcessError(r.returncode, f"{w.MODUL} {stufe} {job}")

    with ThreadPoolExecutor(max(1, parallel)) as pool:
        list(pool.map(eins, jobs))


# ---------------------------------------------------------------------------------------------------- Auswertung
def zeit(e: dict, regel: str) -> float:
    """Gesamtzeit nach der Regel, höchstens Zeitgrenze des Auftrags und (Orakel-Wechsel) dessen Kappe."""
    werte = [e["kandidaten"].get(str(e["paper"]))] if regel == "paper" else list(e["kandidaten"].values())
    grenze = float(e["zeitlimit"])
    if regel != "paper" and e.get("wechsel_kappe") is not None:
        grenze = min(grenze, float(e["wechsel_kappe"]))
    return min([grenze] + [k["gesamt"] for k in werte if k and k["optimal"]])


def sgm(x) -> float:
    return math.exp(sum(math.log(t + SHIFT) for t in x) / len(x)) - SHIFT


def vergleich(erg: dict, inst: list[str], arm: str, bezug: str, regel: str) -> dict:
    t = [zeit(erg[n, arm], regel) for n in inst]
    b = [zeit(erg[n, bezug], regel) for n in inst]
    siege, nied = sum(x < y for x, y in zip(t, b)), sum(x > y for x, y in zip(t, b))
    m = siege + nied
    p = min(1.0, 2 * sum(math.comb(m, i) for i in range(min(siege, nied) + 1)) / 2 ** m) if m else 1.0
    return dict(sgm=sgm(t), sgm_bezug=sgm(b), faktor=sgm(t) / sgm(b), siege=siege, niederlagen=nied, n=len(inst),
                p=p, geloest=sum(_geloest(erg[n, arm], regel) for n in inst),
                geloest_bezug=sum(_geloest(erg[n, bezug], regel) for n in inst))


def _geloest(e: dict, regel: str) -> bool:
    """Gelöst unter der Regel innerhalb der Grenze (eine zensierte Zeit zählt nicht als gelöst)."""
    return any(k and k["optimal"] and k["gesamt"] <= zeit(e, regel) for k in
               ([e["kandidaten"].get(str(e["paper"]))] if regel == "paper" else e["kandidaten"].values()))



def unvertraeglich(erg: dict, inst: list[str], arme: tuple) -> list[str]:
    """Instanzen, auf denen die Schranken der gelösten Kandidaten sich widersprechen: max LB > min UB."""
    falsch = []
    for n in inst:
        ks = [k for arm in arme for k in erg[n, arm]["kandidaten"].values() if k["optimal"]]
        if ks:
            lb, ub = max(k["schranke"] for k in ks), min(k["wert"] for k in ks)
            if lb > ub + TOL * max(1.0, abs(ub)):
                falsch.append(n)
    return falsch


# ---------------------------------------------------------------------------------------------------- Stufen
def s3_datei(suite: Path, variante: str) -> Path:
    return suite / (f"s3_{variante}.json" if variante else "s3.json")


def _ein_auftrag(w: Wirt, ziel: Path, a: dict) -> dict:
    """Einen Auftrag anlegen (gleicher Auftrag oder Fehler) und rechnen; fertige werden übersprungen."""
    ziel.mkdir(parents=True, exist_ok=True)
    pfad = ziel / "auftrag.json"
    if pfad.exists() and lesen(pfad) != json.loads(json.dumps(a, default=float)):
        raise RuntimeError(f"Auftrag weicht ab: {ziel}")
    schreiben(pfad, a)
    ausfuehren(w, [ziel], "job", "ergebnis.json", 1)
    return lesen(ziel / "ergebnis.json")


def _wechsel(w: Wirt, ziel: Path, kappe: float | None) -> dict:
    """Orakel-Wechsel eines Probe-Auftrags (mit Kappe, Hebel 3), Ergebnis mit allen Kandidaten."""
    if kappe is not None:
        if (ziel / "wechsel.json").exists() and lesen(ziel / "wechsel.json")["kappe"] != kappe:
            raise RuntimeError(f"Wechsel-Kappe weicht ab: {ziel}")
        schreiben(ziel / "wechsel.json", dict(kappe=kappe))
    ausfuehren(w, [ziel], "orakel_job", "orakel.json", 1)
    e, o = lesen(ziel / "ergebnis.json"), lesen(ziel / "orakel.json")
    return dict(e, kandidaten={**e["kandidaten"], **o["kandidaten"]}, wechsel_kappe=o.get("kappe"))


def probe_instanz(w: Wirt, suite: Path, n: str, wechsel: bool) -> None:
    """Potenzialprobe einer Instanz als Kette (27.12.2026): RLS* (Paper-Regel) → NLrb mit Orakel bis
    KAPPE_PAPER × RLS*-Zeit (Hebel 1; Verluste darüber zählen als KAPPE_PAPER×) → mit `wechsel` direkt danach der
    Orakel-Wechsel, erst des Orakel-Arms (Kappe KAPPE_WECHSEL × RLS*-Paper-Zeit), dann von RLS* (Kappe
    KAPPE_WECHSEL × beste Orakel-Zeit; Hebel 3)."""
    o = suite / "S3_E"
    er = _ein_auftrag(w, job_ordner(o, n, "rls"), auftrag(w, n, "rls", {}, w.ZEIT, False))
    t_rls = zeit(er, "paper")
    lim = w.ZEIT if w.KAPPE_PAPER is None else min(w.ZEIT, w.KAPPE_PAPER * t_rls)
    _ein_auftrag(w, job_ordner(o, n, "orakel"), auftrag(w, n, "orakel", {}, lim, False))
    wurzel_bericht(w, suite)
    if not wechsel:
        return
    q = w.KAPPE_WECHSEL
    eo = _wechsel(w, job_ordner(o, n, "orakel"), None if q is None else q * t_rls)
    _wechsel(w, job_ordner(o, n, "rls"), None if q is None else q * zeit(eo, "orakel"))


_BERICHT_SPERRE = threading.Lock()


def wurzel_bericht(w: Wirt, suite: Path) -> dict | None:
    """Zwischenbericht nach den Wurzeln (Nutzerauftrag 28.12.2026): Sobald beide Arme aller Probe-Instanzen ihre Wurzel
    samt B&C am Paper-Stand haben, einmal `wurzeln.json` schreiben und die Zeile `ZWISCHENBERICHT WURZELN` ausgeben.
    Der Orakel-Wechsel läuft danach weiter; der Bericht erlaubt dem Nutzer, früh abzubrechen (CFL-S: bleibt die
    Orakel-Wurzel unter RLS* stehen, kann der Wechsel kaum gewinnen). Lücke je Stand zur besten bekannten oberen
    Schranke der Probe (gelöste B&C beider Arme, sonst None). Nur Lesen, kein Eingriff in die Rechnung."""
    with _BERICHT_SPERRE:
        ziel = suite / "wurzeln.json"
        if ziel.exists():
            return None
        o, arme, aus = suite / "S3_E", ("rls", "orakel"), {}
        for n in w.POTENZIAL:
            if not all((job_ordner(o, n, a) / "ergebnis.json").exists() for a in arme):
                return None
        for n in w.POTENZIAL:
            erg = {a: lesen(job_ordner(o, n, a) / "ergebnis.json") for a in arme}
            ubs = [k["wert"] for e in erg.values() for k in e["kandidaten"].values()
                   if k.get("optimal") and k.get("wert") is not None and math.isfinite(k["wert"])]
            ub = min(ubs) if ubs else None
            eintrag = {}
            for a in arme:
                wz = lesen(job_ordner(o, n, a) / "wurzel.json")
                st = [dict(stand=int(i), **s) for i, s in sorted(wz["staende"].items(), key=lambda q: int(q[0]))]
                for s in st:
                    s["luecke_pct"] = None if ub is None else 100 * (ub - s["lb"]) / abs(ub)
                eintrag[a] = dict(paper=zeit(erg[a], "paper"), geloest=_geloest(erg[a], "paper"),
                                  abbruch=erg[a]["abbruch"], grenze=float(erg[a]["zeitlimit"]),
                                  wand=erg[a].get("wandzeit"), orakel_zeit=erg[a].get("orakel_zeit"),
                                  ende=st[-1], staende=st)
            aus[n] = dict(ub=ub, **eintrag)
        schreiben(ziel, dict(zeit=time.strftime("%Y-%m-%dT%H:%M:%S"), zensur=_zensur(w), instanzen=aus))
        zeilen = []
        for n, v in aus.items():
            lr, lo = v["rls"]["ende"]["luecke_pct"], v["orakel"]["ende"]["luecke_pct"]
            f = lambda x: "?" if x is None else f"{x:.2f}%"
            zeilen.append(f"{n}: RLS* {v['rls']['paper']:.0f}s Lücke {f(lr)}, Orakel {v['orakel']['paper']:.0f}s "
                          f"Lücke {f(lo)}")
        print("ZWISCHENBERICHT WURZELN fertig: " + "; ".join(zeilen), flush=True)
        return aus


def _probe_rechnen(w: Wirt, suite: Path, parallel: int, wechsel: bool) -> None:
    with ThreadPoolExecutor(max(1, parallel)) as pool:
        list(pool.map(lambda n: probe_instanz(w, suite, n, wechsel), w.POTENZIAL))


def _zensur(w: Wirt) -> str:
    if w.KAPPE_PAPER is None:
        return "ohne Kappen"
    return (f"Orakel-Arm bis {w.KAPPE_PAPER:g}× RLS*-Zeit (Paper), Orakel-Wechsel je Arm bis "
            f"{w.KAPPE_WECHSEL:g}× Bestzeit des anderen; darüber zensiert")


def potenzial(w: Wirt, suite: Path, parallel: int) -> dict:
    """NLrb mit λ* (Orakel, σ) gegen RLS* auf w.POTENZIAL, Paper-Regel, Aufträge in S3_E (RLS* zählt in S3 mit)."""
    inst, arme = list(w.POTENZIAL), ("rls", "orakel")
    _probe_rechnen(w, suite, parallel, False)
    erg = {(n, a): lesen(job_ordner(suite / "S3_E", n, a) / "ergebnis.json") for n in inst for a in arme}
    st = vergleich(erg, inst, "orakel", "rls", "paper")
    falsch = unvertraeglich(erg, inst, arme)
    frei = not falsch and st["faktor"] <= w.POT_Q
    aus = dict(frei=frei, statistik=st, unvertraeglich=falsch, sigma=w.SIGMA_ORAKEL, zensur=_zensur(w),
               instanzen={n: dict(rls=zeit(erg[n, "rls"], "paper"), orakel=zeit(erg[n, "orakel"], "paper"),
                                  grenze_orakel=float(erg[n, "orakel"]["zeitlimit"]),
                                  zensiert=not _geloest(erg[n, "orakel"], "paper")
                                  and float(erg[n, "orakel"]["zeitlimit"]) < w.ZEIT,
                                  abbruch_orakel=erg[n, "orakel"]["abbruch"],
                                  orakel_zeit=erg[n, "orakel"].get("orakel_zeit"),
                                  wand_orakel=erg[n, "orakel"].get("wandzeit")) for n in inst},
               regel=f"Paper-Regel, NLrb mit Orakel (sigma {w.SIGMA_ORAKEL}) gegen RLS*: SGM-Faktor <= {w.POT_Q}, "
                     "Schranken verträglich")
    schreiben(suite / "potenzial.json", aus)
    print(f"URTEIL Potenzial {'frei' if frei else 'halt'} faktor={st['faktor']:.3f} siege={st['siege']}/{len(inst)} "
          f"unvertraeglich={len(falsch)}", flush=True)
    mitschreiben({(n, a): job_ordner(suite / "S3_E", n, a) for n in inst for a in arme}, suite / "eins_prozent.json")
    return aus


def potenzial_orakel(w: Wirt, suite: Path, parallel: int) -> dict:
    """Potenzialprobe mit dem Orakel-Wechsel (Nutzerauftrag 26.12.2026, FMCND): B&C an allen gespeicherten Ständen
    der Probe-Aufträge (RLS* und NLrb mit Orakel, `orakel_einzel`), je Arm die beste gelöste Gesamtzeit. Zeigt, was
    NLrb mit dem richtigen Stoppzeitpunkt leistet; die Paper-Regel lief auf FMCND weit in den teuren Nachlauf. Rechnet
    fehlende Probe-Schritte je Instanz als Kette (`probe_instanz`), schreibt auch `potenzial.json`. Nur Auswertung,
    kein Tor (`frei` zur Information mit derselben Schwelle POT_Q)."""
    inst, arme = list(w.POTENZIAL), ("rls", "orakel")
    _probe_rechnen(w, suite, parallel, True)
    potenzial(w, suite, parallel)                     # nur Auswertung, alles gerechnet
    erg = {}
    for n in inst:
        for a in arme:
            o = job_ordner(suite / "S3_E", n, a)
            e, oj = lesen(o / "ergebnis.json"), lesen(o / "orakel.json")
            erg[n, a] = dict(e, kandidaten={**e["kandidaten"], **oj["kandidaten"]}, wechsel_kappe=oj.get("kappe"))
    st = vergleich(erg, inst, "orakel", "rls", "orakel")
    falsch = unvertraeglich(erg, inst, arme)

    def bester(e):
        ks = [(k["gesamt"], i, k) for i, k in e["kandidaten"].items() if k["optimal"]]
        if not ks:
            return None
        g, i, k = min(ks)
        return dict(stand=int(i), gesamt=g, wurzel=k["wurzel"], baum=k["zeit"], lb_wurzel=k["lb_wurzel"])

    aus = dict(frei=not falsch and st["faktor"] <= w.POT_Q, statistik=st, unvertraeglich=falsch, zensur=_zensur(w),
               paper=lesen(suite / "potenzial.json")["statistik"],
               instanzen={n: {a: dict(paper=zeit(erg[n, a], "paper"), orakel=zeit(erg[n, a], "orakel"),
                                      kappe=erg[n, a]["wechsel_kappe"], bester=bester(erg[n, a]),
                                      zensiert=not _geloest(erg[n, a], "orakel")
                                      and zeit(erg[n, a], "orakel") < float(erg[n, a]["zeitlimit"])) for a in arme}
                          for n in inst},
               regel=f"Orakel-Wechsel (bester gelöster Stand je Arm), NLrb mit Orakel (sigma {w.SIGMA_ORAKEL}) gegen "
                     f"RLS*: SGM-Faktor <= {w.POT_Q} zur Information")
    schreiben(suite / "potenzial_orakel.json", aus)
    print(f"URTEIL Potenzial-Orakel {'frei' if aus['frei'] else 'halt'} faktor={st['faktor']:.3f} "
          f"siege={st['siege']}/{len(inst)} p={st['p']:.3f} unvertraeglich={len(falsch)}", flush=True)
    return aus


def _s3_wechsel(w: Wirt, suite: Path, inst: list[str], arme: tuple, variante: str, parallel: int) -> dict:
    """Orakel-Wechsel beider S3-Arme ab ihren gespeicherten Ständen, ohne Zusatzkappe (nichts zensiert). Startet erst,
    wenn alle S3-Aufträge fertig sind; je Auftrag laufen WECHSEL_POOL B&C, zusammen höchstens `parallel` Prozesse."""
    ordner = {(n, a): job_ordner(suite / "S3_E", n, a, variante) for n in inst for a in arme}
    ausfuehren(w, list(ordner.values()), "orakel_job", "orakel.json", max(1, parallel // max(1, w.WECHSEL_POOL)))
    erg = {}
    for key, o in ordner.items():
        e = lesen(o / "ergebnis.json")
        erg[key] = dict(e, kandidaten={**e["kandidaten"], **lesen(o / "orakel.json")["kandidaten"]})
    return erg


def s3(w: Wirt, suite: Path, modelle: dict, parallel: int, variante: str = "") -> dict:
    inst, arme = list(w.E), ("rls", "1")
    erg = messen(w, suite / "S3_E", inst, arme, modelle, parallel, w.ZEIT, False, variante=variante)
    falsch = unvertraeglich(erg, inst, arme)
    st = vergleich(erg, inst, "1", "rls", "paper")
    frei = not falsch and st["faktor"] <= w.FREI_Q and st["siege"] >= w.FREI_SIEGE
    mehr = {}
    if w.S3_SCHLECHT is not None:
        print(f"S3 Paper-Regel (Auskunft): faktor={st['faktor']:.3f} siege={st['siege']}/{len(inst)}", flush=True)
        eo = _s3_wechsel(w, suite, inst, arme, variante, parallel)
        so = vergleich(eo, inst, "1", "rls", "orakel")
        falsch = unvertraeglich(eo, inst, arme)
        frei = not falsch and so["faktor"] <= w.S3_SCHLECHT
        mehr = dict(statistik_orakel=so, schlecht_ab=w.S3_SCHLECHT,
                    verhaeltnis_orakel={n: zeit(eo[n, "1"], "orakel") / zeit(eo[n, "rls"], "orakel") for n in inst})
    schreiben(s3_datei(suite, variante), dict(
        frei=frei, variante=variante, statistik=st, unvertraeglich=falsch, modelle=modelle,
        hashes={s: sha(p) for s, p in modelle.items()},
        verhaeltnis={n: zeit(erg[n, "1"], "paper") / zeit(erg[n, "rls"], "paper") for n in inst},
        regel=(f"Paper-Regel, NLrb Saat 1: Faktor <= {w.FREI_Q} und Siege >= {w.FREI_SIEGE}/{len(inst)}, "
               "Schranken verträglich") if w.S3_SCHLECHT is None else
              f"Orakel-Wechsel, NLrb Saat 1: weiter, außer Faktor > {w.S3_SCHLECHT} oder Schranken unverträglich; "
              "Paper-Regel nur Auskunft", **mehr))
    if mehr:
        st = mehr["statistik_orakel"]
    print(f"URTEIL S3 {'frei' if frei else 'halt'}{' variante=' + variante if variante else ''} "
          f"{'Orakel-Wechsel ' if mehr else ''}faktor={st['faktor']:.3f} siege={st['siege']}/{len(inst)} p={st['p']:.3f} unvertraeglich={len(falsch)}",
          flush=True)
    mitschreiben({(n, a): job_ordner(suite / "S3_E", n, a, variante) for n in inst for a in arme},
                 suite / (f"eins_prozent_s3_{variante}.json" if variante else "eins_prozent_s3.json"))
    return st


def probe(w: Wirt, suite: Path, parallel: int, variante: str) -> None:
    """Rückfall nach `URTEIL S3 halt`: Variante auf den PROBE_N E-Instanzen mit dem schlechtesten Verhältnis in S3."""
    if not variante:
        raise ValueError("probe braucht --variante")
    s = lesen(suite / "s3.json")
    v = s["verhaeltnis"]
    inst = sorted(v, key=lambda n: -v[n])[:w.PROBE_N]
    alt = messen(w, suite / "S3_E", inst, ("rls", "1"), s["modelle"], parallel, w.ZEIT, False)
    neu = messen(w, suite / "S3_E", inst, ("rls", "1"), s["modelle"], parallel, w.ZEIT, False, variante=variante)
    zeilen = {n: dict(rls=zeit(alt[n, "rls"], "paper"), nlrb=zeit(alt[n, "1"], "paper"),
                      variante=zeit(neu[n, "1"], "paper")) for n in inst}
    q_alt = sgm([z["nlrb"] for z in zeilen.values()]) / sgm([z["rls"] for z in zeilen.values()])
    q_neu = sgm([z["variante"] for z in zeilen.values()]) / sgm([z["rls"] for z in zeilen.values()])
    falsch = unvertraeglich(neu, inst, ("rls", "1"))
    schreiben(suite / f"probe_{variante}.json", dict(variante=variante, instanzen=zeilen, faktor_nlrb=q_alt,
                                                    faktor_variante=q_neu, unvertraeglich=falsch))
    print(f"URTEIL probe {variante} auf {len(inst)} schwächsten E: faktor NLrb {q_alt:.3f} -> Variante {q_neu:.3f} "
          f"(Freigabe-Schwelle {w.FREI_Q}) unvertraeglich={len(falsch)}", flush=True)


def s4(w: Wirt, suite: Path, parallel: int, variante: str = "", extra: dict | None = None) -> None:
    """Konfiguration des Hauptlaufs einfrieren und im Hauptlauf-Modus auf der ersten E-Instanz rauchtesten."""
    s3j = lesen(s3_datei(suite, variante))
    if not s3j["frei"]:
        raise RuntimeError("Freigabe S3 fehlt")
    modelle = s3j["modelle"]
    if any(sha(p) != s3j["hashes"][s] for s, p in modelle.items()):
        raise RuntimeError("Modell seit S3 verändert")
    if (suite / "hauptlauf.sha256").exists():
        raise RuntimeError("S4 ist bereits eingefroren")
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=w.WURZEL, capture_output=True, text=True).stdout.strip()
    inst = [n for menge in w.HAUPT.values() for n in menge]
    arme = tuple(w.ARME_HAUPT)
    konf = dict(mengen=w.HAUPT, daten={n: w.fingerabdruck(n) for n in inst}, modelle=modelle, hashes=s3j["hashes"],
                arme=list(arme), zeit=w.ZEIT_HAUPT, regeln=["paper"],
                auftraege={n: {a: auftrag(w, n, a, modelle, w.ZEIT_HAUPT, True, variante) for a in arme}
                           for n in inst},
                orakel="vorbereitet, nicht gerechnet: Wurzel bis zum eigenen Ende, cuts.npz + wurzel.json je Auftrag",
                variante=variante, varianten_kw=VARIANTEN[variante], git=git, code=w.code(),
                kern={f: sha(SSLP / f) for f in ("sslp_wirte/zentriert.py", "sslp_wirte/cl.py", "reihung/wirt.py",
                                                 "netz_sslp/paket_c.py")},
                **(extra or {}))
    schreiben(suite / "HAUPTLAUF_KONFIG.json", konf)
    e1 = w.E[:1]
    rauch = messen(w, suite / "S4_rauch", e1, arme, modelle, parallel, w.RAUCHZEIT, True, variante=variante,
                   wurzel=w.RAUCHZEIT / 2)
    for (n, arm), e in rauch.items():
        ordner = job_ordner(suite / "S4_rauch", n, arm, variante)
        if not e["kandidaten"] or (arm in SAATEN and not e["vorschlaege"]):
            raise RuntimeError(f"Rauchtest ohne Baumstand oder ohne Netzvorschläge: {ordner}")
        if (ordner / "wurzel.json").exists():
            wz = lesen(ordner / "wurzel.json")
            if len(cuts_laden(ordner / "cuts.npz")) != wz["n_cuts"] or str(e["paper"]) not in wz["staende"]:
                raise RuntimeError(f"Stand für den Orakel-Wechsel unvollständig: {ordner}")
    (suite / "hauptlauf.sha256").write_text(sha(suite / "HAUPTLAUF_KONFIG.json") + "\n", encoding="utf-8")
    print(f"URTEIL S4 bereit {sha(suite / 'HAUPTLAUF_KONFIG.json')[:16]}", flush=True)


def pruefen(w: Wirt, suite: Path) -> dict:
    pfad = suite / "HAUPTLAUF_KONFIG.json"
    if sha(pfad) != (suite / "hauptlauf.sha256").read_text().strip():
        raise RuntimeError("Hash des Hauptlaufs weicht ab")
    k = lesen(pfad)
    if any(sha(p) != k["hashes"][s] for s, p in k["modelle"].items()):
        raise RuntimeError("Modellhash weicht ab")
    if any(w.fingerabdruck(n) != h for n, h in k["daten"].items()):
        raise RuntimeError("Instanzhash weicht ab")
    return k


def bericht(erg: dict, k: dict, regel: str, bezuege: tuple) -> dict:
    arme = tuple(k["arme"])
    aus = dict(regel=regel, mengen={})
    for menge, inst in k["mengen"].items():
        v = {f"{s}/{b}": vergleich(erg, inst, s, b, regel) for s in SAATEN for b in bezuege if b in arme}
        schlecht = {b: max(SAATEN, key=lambda s: v[f"{s}/{b}"]["faktor"]) for b in bezuege if b in arme}
        aus["mengen"][menge] = dict(vergleiche=v, schlechteste_saat=schlecht,
                                    unvertraeglich=unvertraeglich(erg, inst, arme))
    return aus


def _zeile(b: dict) -> str:
    teile = []
    for menge, m in b["mengen"].items():
        for bez, s in m["schlechteste_saat"].items():
            v = m["vergleiche"][f"{s}/{bez}"]
            teile.append(f"{menge} gegen {bez} (Saat {s}): faktor={v['faktor']:.3f} siege={v['siege']}/{v['n']} "
                         f"p={v['p']:.3f}")
        teile.append(f"{menge} unvertraeglich={len(m['unvertraeglich'])}")
    return "; ".join(teile)


def haupt(w: Wirt, suite: Path, parallel: int, bezuege: tuple = ("rls",)) -> None:
    """Hauptlauf auf allen Testmengen, nur Paper-Regel; Stände für den Orakel-Wechsel bleiben je Auftrag liegen."""
    k = pruefen(w, suite)
    inst = [n for menge in k["mengen"].values() for n in menge]
    erg = messen(w, suite / "H", inst, tuple(k["arme"]), k["modelle"], parallel, k["zeit"], True,
                 auftraege=k["auftraege"], variante=k["variante"])
    b = bericht(erg, k, "paper", bezuege)
    schreiben(suite / "bericht.json", b)
    for menge, namen in k["mengen"].items():
        ordner = {(n, a): job_ordner(suite / "H", n, a, k["variante"]) for n in namen for a in k["arme"]}
        mitschreiben(ordner, suite / f"eins_prozent_{menge}.json")
    print(f"URTEIL Hauptlauf ausgewertet paper: {_zeile(b)} (Orakel-Wechsel vorbereitet: orakel, nur auf Wort des "
          "Nutzers)", flush=True)


def orakel(w: Wirt, suite: Path, parallel: int, bezuege: tuple = ("rls",)) -> None:
    """Orakel-Wechsel nach dem Hauptlauf ab den gespeicherten Ständen (nur auf Wort des Nutzers; nur Arme mit Wurzel-
    ständen dieses Treibers, problemeigene Arme behalten ihr Ergebnis)."""
    k = pruefen(w, suite)
    if not (suite / "bericht.json").exists():
        raise RuntimeError("Hauptlauf nicht abgeschlossen (bericht.json fehlt)")
    if any(m["unvertraeglich"] for m in lesen(suite / "bericht.json")["mengen"].values()):
        raise RuntimeError("Schranken im Hauptlauf unverträglich, kein Orakel-Wechsel")
    inst = [n for menge in k["mengen"].values() for n in menge]
    arme = tuple(k["arme"])
    ordner = {(n, a): job_ordner(suite / "H", n, a, k["variante"]) for n in inst for a in arme}
    mit = [o for (n, a), o in ordner.items() if a == "rls" or a in SAATEN]
    ausfuehren(w, mit, "orakel_job", "orakel.json", parallel)
    erg = {}
    for key, o in ordner.items():
        e = lesen(o / "ergebnis.json")
        q = lesen(o / "orakel.json")["kandidaten"] if (o / "orakel.json").exists() else {}
        erg[key] = dict(e, kandidaten={**e["kandidaten"], **q})
    b = bericht(erg, k, "orakel", bezuege)
    schreiben(suite / "bericht_orakel.json", b)
    print(f"URTEIL Orakel ausgewertet: {_zeile(b)}", flush=True)


def kette(w: Wirt, suite: Path, modelle: dict, parallel: int, variante: str = "", bezuege: tuple = ("rls",),
          extra: dict | None = None) -> None:
    """S3 → (frei) S4 → Hauptlauf ohne Halt; fortsetzbar (S4 wird bei gültigem Einfrieren übersprungen)."""
    s3(w, suite, modelle, parallel, variante)
    if not lesen(s3_datei(suite, variante))["frei"]:
        raise RuntimeError("S3 nicht frei")
    if not (suite / "hauptlauf.sha256").exists():
        s4(w, suite, min(parallel, len(w.ARME_HAUPT)), variante, extra)
    elif lesen(suite / "HAUPTLAUF_KONFIG.json")["variante"] != variante:
        raise RuntimeError("Hauptlauf ist mit einer anderen Variante eingefroren")
    haupt(w, suite, parallel, bezuege)


def eins_prozent(suite: Path) -> None:
    """Nur Auswertung fertiger Aufträge in S3_E: Zeit bis 1 % Lücke (30.12.2026)."""
    from netz_sslp.eins_prozent import ordner_finden
    ordner = ordner_finden(suite / "S3_E")
    if not ordner or mitschreiben(ordner, suite / "eins_prozent.json") is None:
        raise RuntimeError(f"Zeit bis 1 % nicht berechnet: {suite / 'S3_E'}")


# ---------------------------------------------------------------------------------------------------- Teil 1 / Teil 2
def _daten_starten(w: Wirt, suite: Path, parallel: int):
    """Lerndatenaufnahme als eigener Prozessbaum (`<MODUL> daten <suite>`), anhaltbar über die Pausenmarke."""
    marke = suite / "daten.pause"
    if marke.exists():                                # alte Marke beiseite (nichts löschen)
        marke.rename(suite / f"daten.pause.{time.strftime('%Y%m%d-%H%M%S')}")
    kw = (dict(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt"
          else dict(start_new_session=True))
    log = (suite / "konsole_daten.log").open("a", encoding="utf-8")
    env = dict(os.environ, NLRB_DATEN_PAUSE=str(marke), PYTHONUNBUFFERED="1", PYTHONUTF8="1")
    return subprocess.Popen([sys.executable, "-m", w.MODUL, "daten", str(suite), "--parallel", str(parallel)],
                            cwd=w.WURZEL, stdout=log, stderr=subprocess.STDOUT, env=env, **kw), log


def _daten_anhalten(proz, suite: Path) -> dict:
    """Pause nach der Probe: Marke setzen (kein neuer Lernpfad, kein leer.json), dann den Prozessbaum beenden."""
    p, log = proz
    if p.poll() is None:
        schreiben(suite / "daten.pause", dict(zeit=time.strftime("%Y-%m-%dT%H:%M:%S"), grund="Teil 1 zu Ende"))
        time.sleep(2)
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
        else:
            import signal
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        p.wait()
        zustand = "pausiert"
    else:
        zustand = "fertig" if p.returncode == 0 else "fehler"
    log.close()
    return dict(zustand=zustand, rueckgabe=p.returncode, log=str(suite / "konsole_daten.log"))


def teil1(w: Wirt, suite: Path, daten_parallel: int | None) -> dict:
    """Teil 1 (Nutzerentscheid 26.12.2026: Paket C immer zweigeteilt): Potenzialprobe auf POTENZIAL, je Instanz als
    Kette mit Paper-Regel und Orakel-Wechsel (`probe_instanz`). Daneben läuft mit `daten_parallel` die
    Lerndatenaufnahme (problemeigen, `<MODUL> daten`); sie wird am Ende der Probe angehalten (27.12.2026: die
    Orakel-Läufe aller Probleme laufen bündig nacheinander) und in Teil 2 fortgesetzt. Ergebnis `teil1.json`, dann
    **Halt**: Der Nutzer entscheidet über Teil 2."""
    o = suite / "S3_E"
    probe_fertig = all((job_ordner(o, n, a) / "orakel.json").exists() for n in w.POTENZIAL for a in ("rls", "orakel"))
    proz = _daten_starten(w, suite, daten_parallel) if daten_parallel and not probe_fertig else None
    try:
        po = potenzial_orakel(w, suite, len(w.POTENZIAL))
    finally:
        daten = _daten_anhalten(proz, suite) if proz else dict(zustand="nicht gestartet")
    pp = lesen(suite / "potenzial.json")
    aus = dict(lerndaten=daten, potenzial_paper=pp["statistik"], potenzial_orakel=po["statistik"],
               zensur=po["zensur"], instanzen={n: dict(po["instanzen"][n], wand_orakel=pp["instanzen"][n]["wand_orakel"])
                                               for n in w.POTENZIAL}, zeit=w.ZEIT,
               hinweis="Teil 1 abgeschlossen; Teil 2 (Lerndaten fertig, Training, S3, S4, Hauptlauf) nur auf Wort des "
                       "Nutzers")
    schreiben(suite / "teil1.json", aus)
    sp, so = aus["potenzial_paper"], aus["potenzial_orakel"]
    print(f"URTEIL TEIL1 fertig: Lerndaten {daten['zustand']}, Potenzial Paper faktor={sp['faktor']:.3f} "
          f"siege={sp['siege']}/{sp['n']}, Orakel-Wechsel faktor={so['faktor']:.3f} siege={so['siege']}/{so['n']} "
          f"p={so['p']:.3f}", flush=True)
    return aus


def teil2(w: Wirt, suite: Path, parallel: int, training, bezuege: tuple = ("rls",)) -> None:
    """Teil 2 (nur auf Wort des Nutzers, nach `teil1.json`): `training()` bringt die in Teil 1 angehaltene
    Lerndatenaufnahme zu Ende (fertige Lernpfade werden übersprungen) und trainiert die Netze, dann S3 → S4 →
    Hauptlauf wie `kette`."""
    if not (suite / "teil1.json").exists():
        raise RuntimeError("Teil 1 nicht abgeschlossen (teil1.json fehlt)")
    if not (suite / "modelle.json").exists():
        training()
    kette(w, suite, w.modelle_lesen(suite), parallel, bezuege=bezuege)
