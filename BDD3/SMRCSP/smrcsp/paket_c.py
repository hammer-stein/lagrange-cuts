"""Paket C für SMRCSP (Teil 2 von `PAKET_PLAN.md` §3: S3 Eichung NLrb, S4 Hauptlauf vorbereitet → HALT), 22.12.2026.

Klasse aus S1G (10/20/10/100, K = 3 aus S1a), RLS* = lbc aus S2 (RstrMIP, K = 10, δ = 0,5, α = 1, Frühabbruch).
Mengen strikt getrennt: L = 1001–1012 (Lernen; Prüfmenge des ersten Durchgangs 1009–1012), E = 2001–2012
(Entwicklung, Freigabe), T = 3001–3024 (frischer Test, erst im Hauptlauf). Zeitlimit 3600 s wie S2, Ziel 0,01 %.

Stufen (aus BDD3/SMRCSP, Python aus ../SSLP/.venv-g10):
  python -m smrcsp.training <suite> --torch-python <py> [--parallel P]   S3a/b: Lernpfade, y*, Netze Saat 1–3
  python -m smrcsp.paket_c s3 <suite> --modelle <suite>/modelle.json      S3c: Freigabe NLrb (Saat 1) gegen RLS* auf E
  python -m smrcsp.paket_c s4 <suite>                                     S4: Konfiguration einfrieren, Rauchtest, HALT
  python -m smrcsp.paket_c haupt <suite>                                  Hauptlauf, nur auf Wort des Nutzers
Rauchtest aller Stufen auf dem Mac: Umgebung SMRCSP_RAUCH=1 (Kleinstklasse, kurze Zeiten; auf der WS08 nie setzen).

Freigabe (vorab, `PAKET_PLAN.md` §3 S3.6, wie die Netzfreigabe auf SSLP und CFL-S): Paper-Regel, NLrb Saat 1 (= „NLrb“,
Netz C1) gegen RLS*: SGM(NLrb)/SGM(RLS*) ≤ 0,90 und auf mindestens 7 von 12 Instanzen schneller; B&C-Werte aller
gelösten Arme gleich (1e-4 relativ). Sonst HALT mit Bericht.
Hauptlauf: Arme RLS* und NLrb Saaten 1–3, Paper-Regel (Haupt) und Orakel-Wechsel aus demselben Lauf (Wurzel bis zum
eigenen Ende, B&C an allen Phasenenden mit Kappe), Auswertung wie SSLP (SGM Shift 10 s, Siege, Vorzeichentest).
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
FREI_Q, FREI_SIEGE = 0.90, (1 if RAUCH else 7)
SAATEN = ("1", "2", "3")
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
def konfiguration(arm: str, zeit: float, orakel: bool) -> dict:
    """RLS*: lbc mit Frühabbruch (Paper-Regel) bzw. bis zum eigenen Ende (Orakel-Wechsel). NLrb: Bauform C wie SSLP
    (`reih_zent_b0.05`, α = 1 wie RLS*), Netz auf der Wirtsuhr, Paper-Stopp bzw. bis zum eigenen Ende."""
    from reihung.lauf import konfig
    from reihung.wirt import KonfigR
    from sslp_wirte.cl import KonfigCL
    if arm == "rls":
        return asdict(KonfigCL(K=10, delta=0.5, alpha=1.0, zeitlimit=zeit, mip=True, newn=True, early=not orakel,
                               threads=1))
    kw = konfig("reih_zent_b0.05_s0", zeit)
    kw.update(vorschlag_uhr=True, paper_stopp=not orakel, threads=1, wand_max=zeit)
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


def einzel(ordner: Path) -> None:
    """Ein Arm auf einer Instanz: Wurzel, Cut-Protokoll, B&C am Paper-Stand (und mit orakel an allen Phasenenden)."""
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
            wurzel = reihung_lag(ic, KonfigR(**job["konfig"]), vorschlag)
        finally:
            Zustand.aufbauen = original
            if hasattr(vorschlag, "ex"):
                vorschlag.ex.shutdown()
        z, art = vorschlag.z, "nlrb"
    wirt.cuts_speichern(z, ordner / "cuts.npz")
    cuts = list(z.master.cuts)
    lp_cuts = next((k for k, c in enumerate(cuts) if c[1] == 1), len(cuts))
    verlauf = wurzel["verlauf"]
    ende = len(verlauf) - 1
    idx = paper_index(wurzel, art, ic.S)
    paper = ende if idx is None or not job["orakel"] else idx
    kandidaten = {paper}
    if job["orakel"]:
        kandidaten.update(q["i"] for q in phasen(wurzel, art, ic.S))
        kandidaten.update((-1, ende))
    ergebnisse, kappe = {}, limit
    for i in [paper, *sorted(kandidaten - {paper})]:
        t = (z.aufbauzeit + wurzel["schranken_zeit"][0]) if i < 0 else z.aufbauzeit + verlauf[i]["zeit"]
        n = lp_cuts if i < 0 else verlauf[i]["n_cuts"]
        if t >= kappe:
            continue
        b = baum(ic, cuts, n, kappe - t, ordner / f"baum_{i}.log")
        gesamt = t + b["zeit"]
        if b["optimal"]:
            kappe = min(kappe, gesamt)
        ergebnisse[i] = dict(gesamt=gesamt, wurzel=t, n_cuts=n, lb_wurzel=(wurzel["lp_schranke"] if i < 0
                                                                          else verlauf[i]["lb"]), **b)
    schreiben(ordner / "ergebnis.json", dict(
        instanz=ic.name, arm=arm, paper=paper, kandidaten=ergebnisse, zeitlimit=limit, abbruch=wurzel["abbruch"],
        lp_schranke=wurzel["lp_schranke"], wandzeit=time.time() - t0,
        vorschlaege=None if vorschlag is None else int(vorschlag.vorschlaege),
        vorschlag_zeit=None if vorschlag is None else float(vorschlag.zeit)))


def messen(ordner: Path, inst: list[str], arme: tuple, modelle: dict, parallel: int, limit: float, orakel: bool,
           konfigs: dict | None = None) -> dict:
    """Aufträge (Instanz × Arm) verschränkt anlegen und ausführen; vorhandene Ergebnisse bleiben (fortsetzbar)."""
    jobs = []
    for n in inst:
        for arm in arme:
            ziel = ordner / f"{n}__{arm}"
            ziel.mkdir(parents=True, exist_ok=True)
            auftrag = dict(instanz=n, arm=arm, modell=modelle.get(arm), zeit=limit, orakel=orakel,
                           konfig=konfigs[arm] if konfigs else konfiguration(arm, limit, orakel))
            pfad = ziel / "auftrag.json"
            if pfad.exists() and lesen(pfad) != json.loads(json.dumps(auftrag, default=float)):
                raise RuntimeError(f"Auftrag weicht ab: {ziel}")
            schreiben(pfad, auftrag)
            jobs.append(ziel)

    def ausfuehren(job: Path) -> None:
        if (job / "ergebnis.json").exists():
            return
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1")
        with (job / "stdout.log").open("a", encoding="utf-8") as log:
            subprocess.run([sys.executable, "-m", "smrcsp.paket_c", "job", str(job)], cwd=WURZEL, stdout=log,
                           stderr=subprocess.STDOUT, check=True, env=env)

    with ThreadPoolExecutor(max(1, parallel)) as pool:
        list(pool.map(ausfuehren, jobs))
    return {(n, arm): lesen(ordner / f"{n}__{arm}" / "ergebnis.json") for n in inst for arm in arme}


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
def s3(suite: Path, modelle: dict, parallel: int) -> dict:
    inst = namen("E")
    arme = ("rls", "1")
    erg = messen(suite / "S3_E", inst, arme, modelle, parallel, ZEIT, False)
    falsch = werte_gleich(erg, inst, arme)
    st = statistik(erg, inst, arme, "paper")["1"]
    frei = not falsch and st["faktor"] <= FREI_Q and st["siege"] >= FREI_SIEGE
    schreiben(suite / "s3.json", dict(frei=frei, statistik=st, werte_ungleich=falsch, modelle=modelle,
                                      hashes={s: sha(p) for s, p in modelle.items()},
                                      regel=f"Paper-Regel, NLrb Saat 1: Faktor <= {FREI_Q} und Siege >= "
                                            f"{FREI_SIEGE}/{len(inst)}, B&C-Werte gleich"))
    print(f"URTEIL S3 {'frei' if frei else 'halt'} faktor={st['faktor']:.3f} siege={st['siege']}/{len(inst)} "
          f"p={st['p']:.3f} werte_ungleich={len(falsch)}", flush=True)
    return st


def s4(suite: Path, parallel: int) -> None:
    s3j = lesen(suite / "s3.json")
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
                gurobi_seed=0, regeln=["paper", "orakel"], konfigs={a: konfiguration(a, ZEIT, True) for a in ARME},
                code={f: sha(WURZEL / "smrcsp" / f) for f in ("wirt.py", "merkmale.py", "paket_c.py")}, git=git,
                wechsel=dict(nlrb="Paper-Regel", rls="Frühabbruch (C&L)", orakel="bester Phasenstand"))
    pfad = suite / "HAUPTLAUF_KONFIG.json"
    schreiben(pfad, konf)
    rauch = messen(suite / "S4_rauch", namen("E")[:1], ARME, modelle, parallel, RAUCHZEIT, True)
    if any(not e["kandidaten"] for e in rauch.values()) or any(
            not e["vorschlaege"] for (_, arm), e in rauch.items() if arm != "rls"):
        raise RuntimeError("Rauchtest ohne Baumstand oder ohne Netzvorschläge")
    (suite / "hauptlauf.sha256").write_text(sha(pfad) + "\n", encoding="utf-8")
    print(f"URTEIL S4 bereit {sha(pfad)[:16]} HALT (Hauptlauf erst auf Wort des Nutzers)", flush=True)


def haupt(suite: Path, parallel: int) -> None:
    pfad = suite / "HAUPTLAUF_KONFIG.json"
    if sha(pfad) != (suite / "hauptlauf.sha256").read_text().strip():
        raise RuntimeError("Hash des Hauptlaufs weicht ab")
    k = lesen(pfad)
    if any(sha(p) != k["hashes"][s] for s, p in k["modelle"].items()):
        raise RuntimeError("Modellhash weicht ab")
    if any(fingerabdruck(n) != h for n, h in k["daten"].items()):
        raise RuntimeError("Instanzhash weicht ab")
    arme = tuple(k["arme"])
    erg = messen(suite / "H", k["instanzen"], arme, k["modelle"], parallel, k["zeit"], True, k["konfigs"])
    bericht = {}
    for regel in k["regeln"]:
        st = statistik(erg, k["instanzen"], arme, regel)
        bericht[regel] = dict(saaten=st, schlechteste_saat=max(st, key=lambda a: st[a]["faktor"]))
    bericht["werte_ungleich"] = werte_gleich(erg, k["instanzen"], arme)
    schreiben(suite / "bericht.json", bericht)
    print("URTEIL Hauptlauf ausgewertet", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stufe", choices=("job", "s3", "s4", "haupt"))
    ap.add_argument("suite", type=Path)
    ap.add_argument("--modelle", type=Path)
    ap.add_argument("--parallel", type=int, default=12)
    a = ap.parse_args()
    suite = a.suite.resolve()
    try:
        if a.stufe == "job":
            einzel(suite)
        elif a.stufe == "s3":
            m = lesen(a.modelle or suite / "modelle.json")
            if RAUCH:                                   # Rauchtraining hat nur Saat 1
                m = {s: m.get(s, m["1"]) for s in SAATEN}
            modelle = {s: str(Path(m[s]["modell"] if isinstance(m[s], dict) else m[s]).resolve()) for s in SAATEN}
            s3(suite, modelle, a.parallel)
        else:
            {"s4": s4, "haupt": haupt}[a.stufe](suite, a.parallel)
    except Exception:
        print(f"URTEIL {a.stufe.upper()} halt", flush=True)
        raise


if __name__ == "__main__":
    main()
