"""WS08-Einstiege für Freigabe und Hauptlauf auf SNIP."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from snip_wirt import generator, wirt

SAATEN = ("1", "2", "3")
ARME = ("rls", *SAATEN)
ZEIT = 7200
RAUCHZEIT = 300


def lesen(pfad):
    return json.loads(pfad.read_text(encoding="utf-8"))


def schreiben(pfad, wert):
    tmp = pfad.with_suffix(".tmp")
    tmp.write_text(json.dumps(wert, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(pfad)


def sha(pfad):
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def instanz(name):
    from sslp_wirte.problem import laden

    return laden(name)


def baum(inst, cuts, anzahl, budget, log):
    from sslp_wirte.modell import umgebung
    from types import SimpleNamespace

    env = umgebung(1)
    master = wirt.Master(inst, env)
    for s, a, b, rhs in cuts[:anzahl]:
        master.cut_einfuegen(s, a, b, rhs)
    lp = wirt.RekursLP(inst, env)
    zustand = SimpleNamespace(inst=inst, master=master, szen=[SimpleNamespace(rlp=lp)] * inst.S)
    return wirt.branch_and_cut(zustand, budget, log=str(log))


def konfiguration(arm, zeit, orakel):
    from reihung.wirt import KonfigR

    if arm == "rls":
        return asdict(wirt.konfig_rls(zeit=zeit, early=not orakel))
    return asdict(KonfigR(alpha=0.1, zeitlimit=zeit, vorschlag_uhr=True, paper_stopp=not orakel))



def einzel(ordner):
    from gesamtzeit.lauf import paper_index, phasen
    from netz_sslp.netz13_online import NetzVorschlag
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.benders import Zustand
    from sslp_wirte.cl import KonfigCL, rstr_lag

    job = lesen(ordner / "auftrag.json")
    inst = instanz(job["instanz"])
    arm, limit = job["arm"], job["zeit"]
    if arm == "rls":
        z = wirt.zustand(inst)
        wurzel = rstr_lag(inst, KonfigCL(**job["konfig"]), zustand=z)
        art = "cl"
    else:
        vorschlag = NetzVorschlag(inst, "szen0", Path(job["modell"]))
        original = Zustand.__dict__["aufbauen"]
        vorschlag.einhaengen()
        try:
            k = KonfigR(**job["konfig"])
            wurzel = reihung_lag(inst, k, vorschlag)
        finally:
            Zustand.aufbauen = original
        z, art = vorschlag.z, "nlrb"
    wirt.cuts_speichern(z, ordner / "cuts.npz")
    verlauf = wurzel["verlauf"]
    idx = paper_index(wurzel, art, inst.S)
    ende = len(verlauf) - 1
    paper = ende if idx is None else idx
    kandidaten = {paper}
    if job["orakel"]:
        kandidaten.update(q["i"] for q in phasen(wurzel, art, inst.S))
        kandidaten.update((-1, ende))
    ergebnisse = {}
    kappe = limit
    for i in [paper, *sorted(kandidaten - {paper})]:
        t = wurzel["schranken_zeit"][0] if i < 0 else verlauf[i]["zeit"]
        schnitte = z.lp_cuts if i < 0 else verlauf[i]["n_cuts"]
        if t >= kappe:
            continue
        b = baum(inst, z.master.cuts, schnitte, kappe - t, ordner / f"baum_{i}.log")
        gesamt = t + b["zeit"]
        if b["optimal"]:
            kappe = min(kappe, gesamt)
        ergebnisse[i] = dict(gesamt=gesamt, wurzel=t, **b)
    schreiben(ordner / "ergebnis.json", dict(paper=paper, kandidaten=ergebnisse, zeitlimit=limit,
                                             vorschlaege=None if arm == "rls" else vorschlag.vorschlaege))


def zeit(ergebnis, regel):
    werte = ergebnis["kandidaten"]
    if regel == "paper":
        werte = [werte.get(str(ergebnis["paper"]))]
    else:
        werte = werte.values()
    return min([ergebnis["zeitlimit"]] + [e["gesamt"] for e in werte if e and e["optimal"]])


def messen(ordner, namen, modelle, parallel, limit, orakel, konfigs=None):
    jobs = []
    for name in namen:
        for arm in ARME:
            ziel = ordner / f"{name}__{arm}"
            ziel.mkdir(parents=True, exist_ok=True)
            auftrag = dict(instanz=name, arm=arm, modell=modelle.get(arm), zeit=limit, orakel=orakel,
                           konfig=konfigs[arm] if konfigs else konfiguration(arm, limit, orakel))
            pfad = ziel / "auftrag.json"
            if pfad.exists() and lesen(pfad) != auftrag:
                raise RuntimeError(f"Auftrag weicht ab: {ziel}")
            schreiben(pfad, auftrag)
            jobs.append(ziel)

    def ausfuehren(job):
        if not (job / "ergebnis.json").exists():
            with (job / "stdout.log").open("a", encoding="utf-8") as log:
                subprocess.run([sys.executable, "-m", "snip_wirt.paket", "job", str(job)],
                               cwd=wirt.SNIP, stdout=log, stderr=subprocess.STDOUT, check=True)

    with ThreadPoolExecutor(parallel) as pool:
        list(pool.map(ausfuehren, jobs))
    return {(name, arm): lesen(ordner / f"{name}__{arm}" / "ergebnis.json") for name in namen for arm in ARME}


def statistik(erg, namen, regel):
    def sgm(x):
        return math.exp(sum(math.log(t + 10) for t in x) / len(x)) - 10

    bezug = [zeit(erg[n, "rls"], regel) for n in namen]
    aus = {}
    for arm in SAATEN:
        aktuell = [zeit(erg[n, arm], regel) for n in namen]
        siege = sum(a < b for a, b in zip(aktuell, bezug))
        niederlagen = sum(a > b for a, b in zip(aktuell, bezug))
        n = siege + niederlagen
        p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(siege, niederlagen) + 1)) / 2**n)
        aus[arm] = dict(sgm=sgm(aktuell), sgm_rls=sgm(bezug), faktor=sgm(aktuell) / sgm(bezug),
                        siege=siege, niederlagen=niederlagen, p=p)
    return aus


def s3(suite, modelle, parallel):
    namen = generator.instanzen("pruefen")
    erg = messen(suite / "S3_dev", namen, modelle, parallel, ZEIT, False)
    stat = statistik(erg, namen, "paper")
    for n in namen:
        werte = [e["wert"] for arm in ARME for k, e in erg[n, arm]["kandidaten"].items()
                 if k == str(erg[n, arm]["paper"]) and e["optimal"]]
        if werte and max(werte) - min(werte) > 1e-4 * max(map(abs, werte)):
            raise RuntimeError(f"B&C-Zielwerte unterscheiden sich für {n}")
    frei = all(e["faktor"] <= 0.95 and e["siege"] >= 3 for e in stat.values())
    schreiben(suite / "s3.json", dict(frei=frei, statistik=stat, modelle=modelle,
                                     hashes={s: sha(p) for s, p in modelle.items()}))
    print(f"URTEIL S3 {'frei' if frei else 'halt'}")


def s4(suite, parallel):
    s3j = lesen(suite / "s3.json")
    if not s3j["frei"]:
        raise RuntimeError("Entwicklungsfreigabe fehlt")
    modelle = s3j["modelle"]
    if any(sha(p) != s3j["hashes"][s] for s, p in modelle.items()):
        raise RuntimeError("Modell seit S3 verändert")
    namen = wirt.FOKUS + generator.instanzen("test")
    konf = dict(instanzen=namen, modelle=modelle, hashes=s3j["hashes"], arme=ARME, zeit=ZEIT,
                daten={n: instanz(n).fingerabdruck() for n in namen}, threads=1,
                regeln=["paper", "orakel"], konfigs={arm: konfiguration(arm, ZEIT, True) for arm in ARME})
    pfad = suite / "hauptlauf.json"
    if (suite / "hauptlauf.sha256").exists():
        raise RuntimeError("S4 ist bereits eingefroren")
    schreiben(pfad, konf)
    rauch = messen(suite / "S4_rauch", generator.instanzen("pruefen")[:1], modelle, parallel, RAUCHZEIT, True)
    if any(not e["kandidaten"] for e in rauch.values()) or any(
        not e["vorschlaege"] for (_, arm), e in rauch.items() if arm != "rls"
    ):
        raise RuntimeError("Rauchtest hat keinen Baumstand oder keine Netzvorschläge")
    (suite / "hauptlauf.sha256").write_text(sha(pfad) + "\n", encoding="utf-8")
    print("URTEIL S4 bereit HALT")


def haupt(suite, parallel):
    pfad = suite / "hauptlauf.json"
    if sha(pfad) != (suite / "hauptlauf.sha256").read_text().strip():
        raise RuntimeError("Hash des Hauptlaufs weicht ab")
    k = lesen(pfad)
    if any(sha(p) != k["hashes"][s] for s, p in k["modelle"].items()):
        raise RuntimeError("Modellhash weicht ab")
    if any(instanz(n).fingerabdruck() != h for n, h in k["daten"].items()):
        raise RuntimeError("Instanzhash weicht ab")
    erg = messen(suite / "H", k["instanzen"], k["modelle"], parallel, k["zeit"], True, k["konfigs"])
    bericht = {}
    for gruppe in ("paper", "orakel"):
        bericht[gruppe] = {}
        for label, namen in (("paperinstanzen", wirt.FOKUS), ("frisch", generator.instanzen("test"))):
            st = statistik(erg, namen, gruppe)
            bericht[gruppe][label] = dict(saaten=st, schlechteste_saat=max(st, key=lambda a: st[a]["faktor"]))
    schreiben(suite / "bericht.json", bericht)
    print("URTEIL Hauptlauf ausgewertet")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stufe", choices=("job", "s3", "s4", "haupt"))
    parser.add_argument("suite", type=Path)
    parser.add_argument("--modelle", type=Path)
    parser.add_argument("--parallel", type=int, default=4)
    a = parser.parse_args()
    suite = a.suite.resolve()
    try:
        if a.stufe == "s3":
            modelle = {s: str(Path(p).resolve()) for s, p in lesen(a.modelle).items()}
            if set(modelle) != set(SAATEN):
                raise ValueError("Es werden genau die Saaten 1–3 benötigt")
            s3(suite, modelle, a.parallel)
        elif a.stufe == "job":
            einzel(suite)
        else:
            {"s4": s4, "haupt": haupt}[a.stufe](suite, a.parallel)
    except Exception:
        print(f"URTEIL {a.stufe} halt", flush=True)
        raise


if __name__ == "__main__":
    main()
