"""Paket C für SMRCSP (Teil 2 von `PAKET_PLAN.md` §3: S3 Eichung NLrb, S4, Hauptlauf als Anschluss), 22./23.12.2026.

Klasse aus S1G (10/20/10/100, K = 3 aus S1a), RLS* = lbc aus S2 (RstrMIP, K = 10, δ = 0,5, α = 1, Frühabbruch).
Mengen strikt getrennt: L = 1001–1012 (Lernen; Prüfmenge des ersten Durchgangs 1009–1012), E = 2001–2012
(Entwicklung, Freigabe), T = 3001–3024 (frischer Test, erst im Hauptlauf). Zeitlimit 3600 s wie S2, Ziel 0,01 %.

Stufen (aus BDD3/SMRCSP, Python aus ../SSLP/.venv-g10):
  python -m smrcsp.training <suite> --torch-python <py> [--parallel P]   S3a/b: Lernpfade, y*, Netze Saat 1–3
  python -m smrcsp.paket_c kette <suite>       S3c Freigabe → S4 Einfrieren + Rauchtest → Hauptlauf (ohne Halt)
  python -m smrcsp.paket_c orakel <suite>      Orakel-Wechsel ab gespeichertem Stand, nur auf Wort des Nutzers
  Rückfall nach `URTEIL S3 halt` (vorbereitet, Standard aus):
  python -m smrcsp.paket_c probe <suite> --variante ersatz    kleine Probe auf den schwächsten E-Instanzen
  python -m smrcsp.paket_c kette <suite> --variante ersatz    S3 erneut mit der Variante, bei Freigabe weiter wie oben
  (Einzelstufen s3, s4, haupt wie in `kette`; jede Stufe ist fortsetzbar, fertige Aufträge werden übersprungen.)
Rauchtest aller Stufen auf dem Mac: Umgebung SMRCSP_RAUCH=1 (Kleinstklasse, kurze Zeiten, Freigabetor nur mechanisch;
auf der WS08 nie setzen).

Freigabe (vorab, `PAKET_PLAN.md` §3 S3.6, wie die Netzfreigabe auf SSLP und CFL-S): Paper-Regel, NLrb Saat 1 (= „NLrb“,
Netz C1) gegen RLS*: SGM(NLrb)/SGM(RLS*) ≤ 0,90 und auf mindestens 7 von 12 Instanzen schneller; B&C-Werte aller
gelösten Arme gleich (1e-4 relativ). Sonst HALT mit Bericht. Nach der Freigabe folgen S4 und der Hauptlauf direkt
(Nutzerentscheid 23.12.: Zustimmung zum Hauptlauf vorab unter der Bedingung S3 frei und S4 bestanden).

Paket C rechnet keinen Orakel-Wechsel (Nutzerentscheid 23.12.). Hauptlauf: Arme RLS* und NLrb Saaten 1–3 auf T, nur
Paper-Regel, Auswertung wie SSLP (SGM Shift 10 s, Siege, Vorzeichentest). Vorbereitet ist der Orakel-Wechsel so
(Variante a): Die Wurzel läuft im Hauptlauf bis zum eigenen Ende (RLS* ohne Frühabbruch, NLrb ohne Paper-Stopp); der
Paper-Stand wird nachträglich mit derselben Regel bestimmt (`gesamtzeit.lauf.paper_index`; bis dorthin ist der Verlauf
bitgleich mit einem Lauf mit Stopp, die Regel liest nur) und nur dort ein B&C gerechnet. Je Auftrag bleiben
`cuts.npz` (alle Masterzeilen in Reihenfolge) und `wurzel.json` (alle Phasenenden mit Uhr, Zeilenzahl, LB) liegen.
`orakel` rechnet später nur noch die B&C an den übrigen Phasenenden, mit der Paper-Gesamtzeit als erster Kappe, genau
wie ein durchgehender Orakel-Lauf. Variante b (Wurzel ab dem Paper-Stand fortsetzen) scheidet aus: Der Zustand der
Wurzel (Reihungsgedächtnis, Netzvorschläge, Level-Zentrum, RstrMIP-Basis) steckt nicht in den Masterzeilen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

WURZEL = Path(__file__).resolve().parents[1]
SSLP = WURZEL.parent / "SSLP"
for _p in (SSLP, WURZEL):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

RAUCH = bool(os.environ.get("SMRCSP_RAUCH"))
KLASSE, K = ((5, 5, 10, 10), 3) if RAUCH else ((10, 20, 10, 100), 3)
MENGEN = (dict(L=[1, 2, 3], VALID=[3], E=[4, 5], T=[6]) if RAUCH else
          dict(L=list(range(1001, 1013)), VALID=list(range(1009, 1013)), E=list(range(2001, 2013)),
               T=list(range(3001, 3025))))
ZEIT = 120.0 if RAUCH else 3600.0
RAUCHZEIT = 60.0 if RAUCH else 300.0
ZIEL = 1e-4
FREI_Q, FREI_SIEGE = (math.inf, 0) if RAUCH else (0.90, 7)      # Rauch: Netz nach 1 Epoche, Tor nur mechanisch
SAATEN = ("1", "2", "3")
# Varianten der NLrb-Wurzel (Schlüsselwörter für `reihung_lag`, im Kern Standard aus; "" = eingefrorene Bauform C).
# Nur für den Rückfall nach einem gescheiterten S3; jede Variante ändert nur die Online-Suche, kein Training.
#   ersatz: Weiche der zentrierten Suche bei λ' = 0 (`sslp_wirte.zentriert`, Seitenchat 23.12.).
VARIANTEN = {"": {}, "ersatz": dict(null_ersatzskala=True)}
PROBE_N = 2 if RAUCH else 4                     # Probe: so viele E-Instanzen mit dem schlechtesten Verhältnis in S3
ARME = ("rls", *SAATEN)
SHIFT = 10.0


def name(saat: int) -> str:
    return f"smrcsp_{KLASSE[0]}_{KLASSE[1]}_{KLASSE[2]}_{KLASSE[3]}_k{K}_s{saat}"


def namen(menge: str) -> list[str]:
    return [name(s) for s in MENGEN[menge]]


def lesen(pfad: Path):
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def schreiben(pfad: Path, wert) -> None:
    tmp = Path(pfad).with_suffix(".tmp")
    tmp.write_text(json.dumps(wert, indent=1, default=float), encoding="utf-8")
    tmp.replace(pfad)


def sha(pfad) -> str:
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def fingerabdruck(n: str) -> str:
    from sslp_wirte.problem import laden
    return hashlib.sha256(json.dumps(asdict(laden(n).roh), sort_keys=True).encode()).hexdigest()


# ---------------------------------------------------------------------------------------------------- ein Auftrag
def konfiguration(arm: str, zeit: float, voll: bool) -> dict:
    """RLS*: lbc mit Frühabbruch (S3) bzw. bis zum eigenen Ende (Hauptlauf, `voll`). NLrb: Bauform C wie SSLP
    (`reih_zent_b0.05`, α = 1 wie RLS*), Netz auf der Wirtsuhr, Paper-Stopp (S3) bzw. bis zum eigenen Ende."""
    from reihung.lauf import konfig
    from reihung.wirt import KonfigR
    from sslp_wirte.cl import KonfigCL
    if arm == "rls":
        return asdict(KonfigCL(K=10, delta=0.5, alpha=1.0, zeitlimit=zeit, mip=True, newn=True, early=not voll,
                               threads=1))
    kw = konfig("reih_zent_b0.05_s0", zeit)
    kw.update(vorschlag_uhr=True, paper_stopp=not voll, threads=1, wand_max=zeit)
    return asdict(KonfigR(**kw))


def baum(ic, cuts: list, anzahl: int, budget: float, log: Path) -> dict:
    """B&C wie `wirt.branch_and_cut` auf dem Master mit den ersten `anzahl` Zeilen des Pfads."""
    from sslp_wirte.modell import umgebung
    from smrcsp import wirt
    env = umgebung(1)
    ms = ic.master_bauen(env)
    for s, _art, a, b, rhs in cuts[:anzahl]:
        ms.cut_einfuegen(int(s), float(a), b, float(rhs))
    ms.md.update()
    z = SimpleNamespace(inst=ic, master=ms, szen=[ic.szenario(s, env) for s in range(ic.S)])
    return wirt.branch_and_cut(z, budget, ziel=ZIEL, log=str(log))


def cuts_laden(datei: Path) -> list:
    import numpy as np
    d = np.load(datei)
    return [(int(d["s"][k]), int(d["art"][k]), float(d["a"][k]), d["b"][k], float(d["rhs"][k]))
            for k in range(len(d["s"]))]


def kandidat(ic, cuts: list, st: dict, kappe: float, ordner: Path, i: int) -> dict | None:
    """B&C an Stand i (Eintrag aus `wurzel.json`) mit Budget Kappe − Wurzeluhr; None, wenn der Stand nicht gewinnen kann."""
    if st["zeit"] >= kappe:
        return None
    b = baum(ic, cuts, st["n_cuts"], kappe - st["zeit"], ordner / f"baum_{i}.log")
    return dict(gesamt=st["zeit"] + b["zeit"], wurzel=st["zeit"], n_cuts=st["n_cuts"], lb_wurzel=st["lb"], **b)


def einzel(ordner: Path) -> None:
    """Ein Arm auf einer Instanz: Wurzel, Cut-Protokoll, Stände für den Orakel-Wechsel, B&C am Paper-Stand."""
    import time
    from gesamtzeit.lauf import paper_index, phasen
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.cl import KonfigCL, rstr_lag
    from sslp_wirte.problem import laden
    from smrcsp import wirt
    job = lesen(ordner / "auftrag.json")
    ic = laden(job["instanz"])
    arm, limit = job["arm"], float(job["zeit"])
    t0 = time.time()
    vorschlag = None
    if arm == "rls":
        z = wirt.zustand(ic, 1, 0)
        wurzel = rstr_lag(ic, KonfigCL(**job["konfig"]), zustand=z)
        art = "cl"
    else:
        from netz_sslp.netz13_online import NetzVorschlag
        from sslp_wirte.benders import Zustand
        vorschlag = NetzVorschlag(ic, "szen0", Path(job["modell"]), None, None, None)
        original = Zustand.__dict__["aufbauen"]
        vorschlag.einhaengen()
        try:
            wurzel = reihung_lag(ic, KonfigR(**job["konfig"]), vorschlag, **VARIANTEN[job.get("variante", "")])
        finally:
            Zustand.aufbauen = original
            if hasattr(vorschlag, "ex"):
                vorschlag.ex.shutdown()
        z, art = vorschlag.z, "nlrb"
    wirt.cuts_speichern(z, ordner / "cuts.npz")
    cuts = cuts_laden(ordner / "cuts.npz")                    # B&C aus dem Protokoll, wie später der Orakel-Schritt
    lp_cuts = next((k for k, c in enumerate(cuts) if c[1] == 1), len(cuts))
    verlauf = wurzel["verlauf"]
    ende = len(verlauf) - 1
    idx = paper_index(wurzel, art, ic.S)
    paper = ende if idx is None or not job["voll"] else idx
    stand = {-1: dict(zeit=z.aufbauzeit + wurzel["schranken_zeit"][0], n_cuts=lp_cuts, lb=wurzel["lp_schranke"])}
    for i in sorted({q["i"] for q in phasen(wurzel, art, ic.S)} | {paper, ende}):
        stand[i] = dict(zeit=z.aufbauzeit + verlauf[i]["zeit"], n_cuts=verlauf[i]["n_cuts"], lb=verlauf[i]["lb"])
    schreiben(ordner / "wurzel.json", dict(art=art, paper=paper, ende=ende, abbruch=wurzel["abbruch"],
                                           aufbauzeit=z.aufbauzeit, n_cuts=len(cuts),
                                           staende={str(i): s for i, s in stand.items()}))
    k = kandidat(ic, cuts, stand[paper], limit, ordner, paper)
    schreiben(ordner / "ergebnis.json", dict(
        instanz=ic.name, arm=arm, paper=paper, kandidaten={} if k is None else {str(paper): k}, zeitlimit=limit, abbruch=wurzel["abbruch"],
        lp_schranke=wurzel["lp_schranke"], wandzeit=time.time() - t0,
        vorschlaege=None if vorschlag is None else int(vorschlag.vorschlaege),
        vorschlag_zeit=None if vorschlag is None else float(vorschlag.zeit)))


def orakel_einzel(ordner: Path) -> None:
    """Orakel-Wechsel ab dem gespeicherten Stand eines Hauptlauf-Auftrags: B&C an allen übrigen Phasenenden (und LP-
    Stand, Ende) in aufsteigender Reihenfolge, Kappe = beste optimale Gesamtzeit bisher, beginnend mit dem Paper-Stand.
    Gleich einem durchgehenden Lauf, der zuerst den Paper-Stand und dann die übrigen Stände rechnet."""
    from sslp_wirte.problem import laden
    e, w = lesen(ordner / "ergebnis.json"), lesen(ordner / "wurzel.json")
    ic = laden(e["instanz"])
    cuts = cuts_laden(ordner / "cuts.npz")
    if len(cuts) != w["n_cuts"]:
        raise RuntimeError(f"cuts.npz passt nicht zu wurzel.json: {ordner}")
    pk = e["kandidaten"].get(str(e["paper"]))
    kappe = min(float(e["zeitlimit"]), pk["gesamt"] if pk and pk["optimal"] else math.inf)
    aus = {}
    for i in sorted(int(j) for j in w["staende"] if int(j) != e["paper"]):
        k = kandidat(ic, cuts, w["staende"][str(i)], kappe, ordner, i)
        if k is None:
            continue
        aus[str(i)] = k
        if k["optimal"]:
            kappe = min(kappe, k["gesamt"])
    schreiben(ordner / "orakel.json", dict(instanz=e["instanz"], arm=e["arm"], kandidaten=aus))


def job_ordner(ordner: Path, n: str, arm: str, variante: str = "") -> Path:
    return ordner / (f"{n}__{arm}" + (f"_{variante}" if variante and arm != "rls" else ""))


def messen(ordner: Path, inst: list[str], arme: tuple, modelle: dict, parallel: int, limit: float, voll: bool,
           konfigs: dict | None = None, variante: str = "") -> dict:
    """Aufträge (Instanz × Arm) verschränkt anlegen und ausführen; vorhandene Ergebnisse bleiben (fortsetzbar).
    Mit `variante` rechnen die NLrb-Arme in eigenen Ordnern (`<n>__<arm>_<variante>`), RLS* wird wiederverwendet."""
    if variante not in VARIANTEN:
        raise ValueError(f"unbekannte Variante {variante!r}")
    jobs = []
    for n in inst:
        for arm in arme:
            ziel = job_ordner(ordner, n, arm, variante)
            ziel.mkdir(parents=True, exist_ok=True)
            auftrag = dict(instanz=n, arm=arm, modell=modelle.get(arm), zeit=limit, voll=voll,
                           konfig=konfigs[arm] if konfigs else konfiguration(arm, limit, voll))
            if variante and arm != "rls":
                auftrag["variante"] = variante
            pfad = ziel / "auftrag.json"
            if pfad.exists() and lesen(pfad) != json.loads(json.dumps(auftrag, default=float)):
                raise RuntimeError(f"Auftrag weicht ab: {ziel}")
            schreiben(pfad, auftrag)
            jobs.append(ziel)

    ausfuehren(jobs, "job", "ergebnis.json", parallel)
    return {(n, arm): lesen(job_ordner(ordner, n, arm, variante) / "ergebnis.json") for n in inst for arm in arme}


def ausfuehren(jobs: list[Path], stufe: str, fertig: str, parallel: int) -> None:
    """Je Auftrag ein Prozess (`paket_c <stufe> <ordner>`), höchstens `parallel` gleichzeitig; fertige übersprungen."""
    def eins(job: Path) -> None:
        if (job / fertig).exists():
            return
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1")
        with (job / f"{stufe}.log" if stufe != "job" else job / "stdout.log").open("a", encoding="utf-8") as log:
            subprocess.run([sys.executable, "-m", "smrcsp.paket_c", stufe, str(job)], cwd=WURZEL, stdout=log,
                           stderr=subprocess.STDOUT, check=True, env=env)

    with ThreadPoolExecutor(max(1, parallel)) as pool:
        list(pool.map(eins, jobs))


def zeit(e: dict, regel: str) -> float:
    werte = [e["kandidaten"].get(str(e["paper"]))] if regel == "paper" else list(e["kandidaten"].values())
    return min([float(e["zeitlimit"])] + [w["gesamt"] for w in werte if w and w["optimal"]])


def sgm(x) -> float:
    return math.exp(sum(math.log(t + SHIFT) for t in x) / len(x)) - SHIFT


def statistik(erg: dict, inst: list[str], arme: tuple, regel: str) -> dict:
    bezug = [zeit(erg[n, "rls"], regel) for n in inst]
    aus = {}
    for arm in arme:
        if arm == "rls":
            continue
        t = [zeit(erg[n, arm], regel) for n in inst]
        siege, nied = sum(a < b for a, b in zip(t, bezug)), sum(a > b for a, b in zip(t, bezug))
        m = siege + nied
        p = min(1.0, 2 * sum(math.comb(m, i) for i in range(min(siege, nied) + 1)) / 2 ** m) if m else 1.0
        aus[arm] = dict(sgm=sgm(t), sgm_rls=sgm(bezug), faktor=sgm(t) / sgm(bezug), siege=siege, niederlagen=nied,
                        n=len(inst), p=p)
    return aus


def werte_gleich(erg: dict, inst: list[str], arme: tuple) -> list[str]:
    falsch = []
    for n in inst:
        w = [k["wert"] for arm in arme for k in erg[n, arm]["kandidaten"].values() if k["optimal"]]
        if w and max(w) - min(w) > ZIEL * max(map(abs, w)) + 1e-9:
            falsch.append(n)
    return falsch


# ---------------------------------------------------------------------------------------------------- Stufen
def s3_datei(suite: Path, variante: str) -> Path:
    return suite / (f"s3_{variante}.json" if variante else "s3.json")


def s3(suite: Path, modelle: dict, parallel: int, variante: str = "") -> dict:
    inst = namen("E")
    arme = ("rls", "1")
    erg = messen(suite / "S3_E", inst, arme, modelle, parallel, ZEIT, False, variante=variante)   # Paper-Stopp
    falsch = werte_gleich(erg, inst, arme)
    st = statistik(erg, inst, arme, "paper")["1"]
    frei = not falsch and st["faktor"] <= FREI_Q and st["siege"] >= FREI_SIEGE
    schreiben(s3_datei(suite, variante), dict(
        frei=frei, variante=variante, statistik=st, werte_ungleich=falsch, modelle=modelle,
        hashes={s: sha(p) for s, p in modelle.items()},
        verhaeltnis={n: zeit(erg[n, "1"], "paper") / zeit(erg[n, "rls"], "paper") for n in inst},
        regel=f"Paper-Regel, NLrb Saat 1: Faktor <= {FREI_Q} und Siege >= {FREI_SIEGE}/{len(inst)}, B&C-Werte gleich"))
    print(f"URTEIL S3 {'frei' if frei else 'halt'}{' variante=' + variante if variante else ''} "
          f"faktor={st['faktor']:.3f} siege={st['siege']}/{len(inst)} p={st['p']:.3f} werte_ungleich={len(falsch)}",
          flush=True)
    return st


def probe(suite: Path, parallel: int, variante: str) -> None:
    """Rückfall nach `URTEIL S3 halt`: Variante im kleinen Rahmen auf den PROBE_N E-Instanzen mit dem schlechtesten
    Verhältnis NLrb/RLS* in S3, gleiche Zeitgrenze wie S3. Die Aufträge liegen in S3_E und zählen bei einem erneuten
    S3 mit derselben Variante mit (kein doppeltes Rechnen); RLS* wird aus S3 übernommen."""
    if not variante:
        raise ValueError("probe braucht --variante")
    s = lesen(suite / "s3.json")
    v = s["verhaeltnis"]
    inst = sorted(v, key=lambda n: -v[n])[:PROBE_N]
    alt = messen(suite / "S3_E", inst, ("rls", "1"), s["modelle"], parallel, ZEIT, False)      # fertig aus S3
    neu = messen(suite / "S3_E", inst, ("rls", "1"), s["modelle"], parallel, ZEIT, False, variante=variante)
    zeilen = {n: dict(rls=zeit(alt[n, "rls"], "paper"), nlrb=zeit(alt[n, "1"], "paper"),
                      variante=zeit(neu[n, "1"], "paper")) for n in inst}
    falsch = werte_gleich(neu, inst, ("rls", "1"))
    q_alt = sgm([z["nlrb"] for z in zeilen.values()]) / sgm([z["rls"] for z in zeilen.values()])
    q_neu = sgm([z["variante"] for z in zeilen.values()]) / sgm([z["rls"] for z in zeilen.values()])
    schreiben(suite / f"probe_{variante}.json", dict(variante=variante, instanzen=zeilen, faktor_nlrb=q_alt,
                                                    faktor_variante=q_neu, werte_ungleich=falsch))
    print(f"URTEIL probe {variante} auf {len(inst)} schwächsten E: faktor NLrb {q_alt:.3f} -> Variante {q_neu:.3f} "
          f"(Freigabe-Schwelle {FREI_Q}) werte_ungleich={len(falsch)}", flush=True)


def s4(suite: Path, parallel: int, variante: str = "") -> None:
    """Konfiguration des Hauptlaufs einfrieren und im Hauptlauf-Modus auf der ersten E-Instanz rauchtesten."""
    s3j = lesen(s3_datei(suite, variante))
    if not s3j["frei"]:
        raise RuntimeError("Freigabe S3 fehlt (s3.json)")
    modelle = s3j["modelle"]
    if any(sha(p) != s3j["hashes"][s] for s, p in modelle.items()):
        raise RuntimeError("Modell seit S3 verändert")
    if (suite / "hauptlauf.sha256").exists():
        raise RuntimeError("S4 ist bereits eingefroren")
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=WURZEL, capture_output=True, text=True).stdout.strip()
    inst = namen("T")
    konf = dict(klasse=list(KLASSE), K=K, instanzen=inst, daten={n: fingerabdruck(n) for n in inst},
                modelle=modelle, hashes=s3j["hashes"], arme=list(ARME), zeit=ZEIT, ziel=ZIEL, threads=1,
                gurobi_seed=0, regeln=["paper"], konfigs={a: konfiguration(a, ZEIT, True) for a in ARME},
                code={f: sha(WURZEL / "smrcsp" / f) for f in ("wirt.py", "merkmale.py", "paket_c.py")}, git=git,
                wechsel=dict(nlrb="Paper-Regel", rls="Frühabbruch (C&L)"),
                orakel="vorbereitet, nicht gerechnet: Wurzel bis zum eigenen Ende, cuts.npz + wurzel.json je Auftrag",
                variante=variante, varianten_kw=VARIANTEN[variante],
                kern={f: sha(SSLP / f) for f in ("sslp_wirte/zentriert.py", "reihung/wirt.py")})
    pfad = suite / "HAUPTLAUF_KONFIG.json"
    schreiben(pfad, konf)
    rauch = messen(suite / "S4_rauch", namen("E")[:1], ARME, modelle, parallel, RAUCHZEIT, True, variante=variante)
    for (n, arm), e in rauch.items():
        ordner = job_ordner(suite / "S4_rauch", n, arm, variante)
        if not e["kandidaten"] or (arm != "rls" and not e["vorschlaege"]):
            raise RuntimeError(f"Rauchtest ohne Baumstand oder ohne Netzvorschläge: {ordner}")
        w = lesen(ordner / "wurzel.json")
        if len(cuts_laden(ordner / "cuts.npz")) != w["n_cuts"] or str(e["paper"]) not in w["staende"]:
            raise RuntimeError(f"Stand für den Orakel-Wechsel unvollständig: {ordner}")
    (suite / "hauptlauf.sha256").write_text(sha(pfad) + "\n", encoding="utf-8")
    print(f"URTEIL S4 bereit {sha(pfad)[:16]}", flush=True)


def pruefen(suite: Path) -> dict:
    pfad = suite / "HAUPTLAUF_KONFIG.json"
    if sha(pfad) != (suite / "hauptlauf.sha256").read_text().strip():
        raise RuntimeError("Hash des Hauptlaufs weicht ab")
    k = lesen(pfad)
    if any(sha(p) != k["hashes"][s] for s, p in k["modelle"].items()):
        raise RuntimeError("Modellhash weicht ab")
    if any(fingerabdruck(n) != h for n, h in k["daten"].items()):
        raise RuntimeError("Instanzhash weicht ab")
    return k


def bericht(erg: dict, k: dict, regel: str) -> dict:
    arme = tuple(k["arme"])
    st = statistik(erg, k["instanzen"], arme, regel)
    return dict(regel=regel, saaten=st, schlechteste_saat=max(st, key=lambda a: st[a]["faktor"]),
                werte_ungleich=werte_gleich(erg, k["instanzen"], arme))


def haupt(suite: Path, parallel: int) -> None:
    """Hauptlauf auf T, nur Paper-Regel; Stände für den Orakel-Wechsel bleiben je Auftrag liegen."""
    k = pruefen(suite)
    erg = messen(suite / "H", k["instanzen"], tuple(k["arme"]), k["modelle"], parallel, k["zeit"], True,
                 k["konfigs"], variante=k["variante"])
    b = bericht(erg, k, "paper")
    schreiben(suite / "bericht.json", b)
    w = b["saaten"][b["schlechteste_saat"]]
    print(f"URTEIL Hauptlauf ausgewertet paper schlechteste Saat {b['schlechteste_saat']}: faktor={w['faktor']:.3f} "
          f"siege={w['siege']}/{w['n']} p={w['p']:.3f} werte_ungleich={len(b['werte_ungleich'])} "
          f"(Orakel-Wechsel vorbereitet: paket_c orakel, nur auf Wort des Nutzers)", flush=True)


def orakel(suite: Path, parallel: int) -> None:
    """Orakel-Wechsel nach dem Hauptlauf ab den gespeicherten Ständen (nur auf Wort des Nutzers)."""
    k = pruefen(suite)
    if not (suite / "bericht.json").exists():
        raise RuntimeError("Hauptlauf nicht abgeschlossen (bericht.json fehlt)")
    if lesen(suite / "bericht.json")["werte_ungleich"]:
        raise RuntimeError("B&C-Werte im Hauptlauf ungleich, kein Orakel-Wechsel")
    arme = tuple(k["arme"])
    ordner = {(n, a): job_ordner(suite / "H", n, a, k["variante"]) for n in k["instanzen"] for a in arme}
    ausfuehren(list(ordner.values()), "orakel_job", "orakel.json", parallel)
    erg = {}
    for key, o in ordner.items():
        e, q = lesen(o / "ergebnis.json"), lesen(o / "orakel.json")
        erg[key] = dict(e, kandidaten={**e["kandidaten"], **q["kandidaten"]})
    b = bericht(erg, k, "orakel")
    schreiben(suite / "bericht_orakel.json", b)
    w = b["saaten"][b["schlechteste_saat"]]
    print(f"URTEIL Orakel ausgewertet schlechteste Saat {b['schlechteste_saat']}: faktor={w['faktor']:.3f} "
          f"siege={w['siege']}/{w['n']} p={w['p']:.3f} werte_ungleich={len(b['werte_ungleich'])}", flush=True)


def modelle_lesen(suite: Path, datei: Path | None) -> dict:
    m = lesen(datei or suite / "modelle.json")
    if RAUCH:                                           # Rauchtraining hat nur Saat 1
        m = {s: m.get(s, m["1"]) for s in SAATEN}
    return {s: str(Path(m[s]["modell"] if isinstance(m[s], dict) else m[s]).resolve()) for s in SAATEN}


def kette(suite: Path, modelle: dict, parallel: int, variante: str = "") -> None:
    """S3 → (frei) S4 → Hauptlauf ohne Halt; fortsetzbar (S4 wird bei gültigem Einfrieren übersprungen)."""
    s3(suite, modelle, parallel, variante)
    if not lesen(s3_datei(suite, variante))["frei"]:
        raise RuntimeError("S3 nicht frei")
    if not (suite / "hauptlauf.sha256").exists():
        s4(suite, min(parallel, len(ARME)), variante)
    elif lesen(suite / "HAUPTLAUF_KONFIG.json")["variante"] != variante:
        raise RuntimeError("Hauptlauf ist mit einer anderen Variante eingefroren")
    haupt(suite, parallel)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stufe", choices=("job", "orakel_job", "s3", "s4", "haupt", "kette", "orakel", "probe"))
    ap.add_argument("suite", type=Path)
    ap.add_argument("--modelle", type=Path)
    ap.add_argument("--parallel", type=int, default=12)
    ap.add_argument("--variante", default="", choices=tuple(VARIANTEN))
    a = ap.parse_args()
    suite = a.suite.resolve()
    try:
        if a.stufe == "job":
            einzel(suite)
        elif a.stufe == "orakel_job":
            orakel_einzel(suite)
        elif a.stufe == "s3":
            s3(suite, modelle_lesen(suite, a.modelle), a.parallel, a.variante)
        elif a.stufe == "kette":
            kette(suite, modelle_lesen(suite, a.modelle), a.parallel, a.variante)
        elif a.stufe == "s4":
            s4(suite, a.parallel, a.variante)
        elif a.stufe == "probe":
            probe(suite, a.parallel, a.variante)
        else:
            {"haupt": haupt, "orakel": orakel}[a.stufe](suite, a.parallel)
    except Exception:
        print(f"URTEIL {a.stufe.upper()} halt", flush=True)
        raise


if __name__ == "__main__":
    main()
