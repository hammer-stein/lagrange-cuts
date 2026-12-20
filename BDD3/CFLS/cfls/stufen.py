"""Stufen S0, S2, S3 (Freigabe), S4 und Hauptlauf des CFL-S-Gesamtpakets (Plan `today/plan-cfls-replikation.md` §8).
S1 (Replikation BDD3) steht in `cfls.paket` (`anlegen`, `starten`). Alle Regeln, Maße und Schwellen sind vorab
festgelegt; die Konstanten unten sind die einzige Stelle, an der sie stehen.

  python -m cfls.stufen s0 <suite> --frei-gb <GB> [--orakel-threads 16]
  python -m cfls.stufen s2 <suite> [--parallel P]
  python -m cfls.stufen s3 <suite> --modelle <modelle.json> [--parallel P]
  python -m cfls.stufen s4 <suite> --modelle <modelle.json>          # friert ein, Rauchtest, dann HALT
  python -m cfls.stufen hauptlauf <suite> [--parallel P] [--fortsetzen]   # nur auf Wort des Nutzers
  python -m cfls.stufen bericht <suite>                               # HAUPTLAUF.md (S2, S3, S4, Hauptlauf)

modelle.json (aus S3c): {"1": {"netz_art": "szen0", "modell": "<Pfad relativ zu BDD3/CFLS>"}, "2": …, "3": …}
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
from pathlib import Path

import numpy as np

from cfls import wirt  # noqa: F401  (setzt die Pfade zu BDD3/SSLP und BDD3/PROX)
from cfls.paket import CFLS, INSTANZEN, _f, _job, _n, _sgm, ausfuehren, fertig, lesen, urteil

PROX = CFLS.parent / "PROX"

# ---- Mengen (Plan §8.1): Block 1 = Paper, 2 = Lernen, 3 = Entwicklung, 4 = Test (frisch)
MENGEN = {"P": list(INSTANZEN), "L": [f"{i}-b2" for i in INSTANZEN], "E": [f"{i}-b3" for i in INSTANZEN],
          "T": [f"{i}-b4" for i in INSTANZEN]}
RAUCH_S0, RAUCH_S4 = "cap134-b3", "cap111-b3"      # beide aus E; auf T rechnet vor S4 niemand
# ---- S0
P_MAX, SPEICHER_ANTEIL, WACHSTUM = 60, 0.7, 2.0
ZEIT_PROBE = 600.0
# ---- S2 (Kandidaten nur aus C&L: R1 = LBC wie SSLP, R2 = K 20 wie SNIP)
R_KAND = {"R1": dict(K=10, delta=0.5), "R2": dict(K=20, delta=0.5)}
ZEIT_EICH, R2_FAKTOR, UB_TOL = 7200.0, 0.95, 0.01
# ---- S3 Freigabe (wie SSLP: ≤ 0,90 und Mehrheit, hier ≥ 9/16)
FREI_Q, FREI_SIEGE = 0.90, 9
# ---- S4 / Hauptlauf (Paper Tab. 2: 10 h, Ziel 1 %)
ZEIT_HAUPT, ZIEL, SAATEN_NETZ, ZEIT_RAUCH = 36000.0, 0.01, ("1", "2", "3"), 600.0

# ---- nur Rauchtest auf dem Mac (synthetische Instanzen, kurze Zeiten); auf der WS08 nie setzen
if os.environ.get("CFLS_RAUCH_MENGEN"):
    MENGEN = json.loads(os.environ["CFLS_RAUCH_MENGEN"])
    RAUCH_S0 = RAUCH_S4 = MENGEN["E"][0]
    ZEIT_PROBE = ZEIT_EICH = ZEIT_HAUPT = ZEIT_RAUCH = float(os.environ.get("CFLS_RAUCH_ZEIT", "60"))


def _lade(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _schreibe(p: Path, d: dict) -> None:
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _zeit(e: dict, kappe: float) -> float:
    return float(e["zeit"]) if e.get("geloest") else kappe


def _kern_auftrag(verfahren: str, instanz: str, zeit: float, **kw) -> dict:
    return dict(verfahren=verfahren, instanz=instanz, seed=0, zeit=zeit, ziel=ZIEL, **kw)


# ---------------------------------------------------------------- S0
def s0(a) -> None:
    suite = Path(a.suite).resolve()
    from bdd3_cfls.data import load_bodur
    from bdd3_cfls.orakel import load_orakel
    n_daten, fehlt = 0, []
    for menge, namen in MENGEN.items():
        for name in namen:
            inst, _ = load_bodur(name)                  # prüft SHA-256 der Rohdatei
            n_daten += 1
            if menge in ("P", "E", "T") and load_orakel(inst).value is None:
                fehlt.append(name)
    print(f"S0: {n_daten} Instanzen geladen (SHA geprüft), Orakel fehlt für {len(fehlt)}", flush=True)
    if fehlt:                                           # sequentiell: orakel.json wird je Instanz neu geschrieben
        r = subprocess.run([sys.executable, "-m", "bdd3_cfls.cli", "orakel", *fehlt, "--time-limit", "3600",
                            "--threads", str(a.orakel_threads), "--out", str(suite / "S0" / "orakel")], cwd=PROX)
        if r.returncode != 0:
            urteil(suite, "S0", f"halt Orakel-Rechnung Rückgabe {r.returncode}")
            return
        noch = [n for n in fehlt if load_orakel(load_bodur(n)[0]).value is None]
        if noch:
            urteil(suite, "S0", f"halt Orakel ohne Optimum: {','.join(noch)}")
            return
    jobs = [_job(suite / "S0" / f"{_n(RAUCH_S0)}__bdd3_K2", dict(verfahren="bdd3", instanz=RAUCH_S0, seed=0, konfig="K2",
                                                                 ressourcen="smoke_original", arm="bdd3")),
            _job(suite / "S0" / f"{_n(RAUCH_S0)}__rls", _kern_auftrag("rls", RAUCH_S0, ZEIT_PROBE, arm="rls", K=10)),
            _job(suite / "S0" / f"{_n(RAUCH_S0)}__nlrb_orakel",
                 _kern_auftrag("nlrb", RAUCH_S0, ZEIT_PROBE, arm="nlrb_orakel", modell=None))]
    codes = ausfuehren(jobs, 3, suite / "lauf.log")
    if any(c != 0 for c in codes.values()) or not all(fertig(j) for j in jobs):
        urteil(suite, "S0", f"halt Speicherprobe: Rückgaben {codes}")
        return
    spitzen = {j.name: float(_lade(j / "ergebnis.json").get("peak_rss_mib") or 0.0) for j in jobs}
    spitze_gb = max(spitzen.values()) / 1024.0
    P = max(1, min(P_MAX, math.floor(SPEICHER_ANTEIL * a.frei_gb / (WACHSTUM * max(spitze_gb, 0.25)))))
    _schreibe(suite / "s0.json", dict(n_daten=n_daten, orakel_neu=fehlt, spitzen_mib=spitzen, frei_gb=a.frei_gb,
                                      parallel=P))
    urteil(suite, "S0", f"ok P={P} spitze={spitze_gb:.2f}GB")


# ---------------------------------------------------------------- S2
def s2(a) -> None:
    suite = Path(a.suite).resolve()
    jobs = [_job(suite / "S2" / f"{_n(i)}__{r}", _kern_auftrag("rls", i, ZEIT_EICH, arm=r, **kw))
            for i in MENGEN["E"] for r, kw in R_KAND.items()]          # je Instanz beide Kandidaten nebeneinander
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    erg = lesen(suite / "S2")
    if len(erg) < len(jobs):
        urteil(suite, "S2", f"halt {len(jobs) - len(erg)} Aufträge ohne Ergebnis")
        return
    falsch = [e["_job"] for e in erg if e.get("geloest") and e.get("optimum")
              and abs(e["ub"] - e["optimum"]) > UB_TOL * abs(e["optimum"])]
    if falsch:
        urteil(suite, "S2", f"halt UB weicht vom Orakel ab: {','.join(falsch)}")
        return
    sgm = {r: _sgm([_zeit(e, ZEIT_EICH) for e in erg if e["arm"] == r]) for r in R_KAND}
    wahl = "R2" if sgm["R2"] <= R2_FAKTOR * sgm["R1"] else "R1"
    _schreibe(suite / "s2.json", dict(wahl=wahl, kandidat=R_KAND[wahl], sgm=sgm,
                                      geloest={r: sum(1 for e in erg if e["arm"] == r and e.get("geloest")) for r in R_KAND},
                                      regel=f"R2 nur, wenn SGM(R2) <= {R2_FAKTOR} · SGM(R1)"))
    urteil(suite, "S2", f"RLS={wahl} sgm_R1={sgm['R1']:.1f} sgm_R2={sgm['R2']:.1f}")


# ---------------------------------------------------------------- S3 Freigabe
def _modelle(pfad: str) -> dict:
    m = _lade(Path(pfad).resolve())
    assert set(m) >= set(SAATEN_NETZ), f"modelle.json braucht die Saaten {SAATEN_NETZ}"
    for k in SAATEN_NETZ:
        assert (CFLS / m[k]["modell"]).exists(), f"Modell fehlt: {m[k]['modell']}"
    return m


def s3(a) -> None:
    suite = Path(a.suite).resolve()
    rls = _lade(suite / "s2.json")
    m = _modelle(a.modelle)
    jobs = []
    for i in MENGEN["E"]:
        jobs.append(_job(suite / "S3" / f"{_n(i)}__nlrb1", _kern_auftrag("nlrb", i, ZEIT_EICH, arm="nlrb1", modell=m["1"])))
        jobs.append(_job(suite / "S3" / f"{_n(i)}__rls", _kern_auftrag("rls", i, ZEIT_EICH, arm="rls", **rls["kandidat"])))
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    erg = lesen(suite / "S3")
    t = {(e["instanz"], e["arm"]): _zeit(e, ZEIT_EICH) for e in erg}
    paare = [(t[(i, "nlrb1")], t[(i, "rls")]) for i in MENGEN["E"] if (i, "nlrb1") in t and (i, "rls") in t]
    if len(paare) < len(MENGEN["E"]):
        urteil(suite, "S3", f"halt nur {len(paare)}/{len(MENGEN['E'])} Paare")
        return
    q = _sgm([x for x, _ in paare]) / _sgm([y for _, y in paare])
    siege = sum(1 for x, y in paare if x < y)
    frei = q <= FREI_Q and siege >= FREI_SIEGE
    _schreibe(suite / "s3.json", dict(frei=frei, q=q, siege=siege, n=len(paare), modelle={k: dict(m[k], sha256=_sha(CFLS / m[k]["modell"])) for k in SAATEN_NETZ},
                                      regel=f"q <= {FREI_Q} und Siege >= {FREI_SIEGE}/16"))
    urteil(suite, "S3", (f"frei q={q:.3f} siege={siege}/{len(paare)}" if frei
                         else f"halt q={q:.3f} siege={siege}/{len(paare)} (Schwelle {FREI_Q}, {FREI_SIEGE})"))


# ---------------------------------------------------------------- S4 und Hauptlauf
def _arme(konf: dict) -> list[tuple[str, dict]]:
    arme = [(f"nlrb{k}", dict(verfahren="nlrb", modell=konf["modelle"][k])) for k in SAATEN_NETZ]
    arme.append(("rls", dict(verfahren="rls", **konf["rls"])))
    arme.append(("bdd3", dict(verfahren="bdd3", konfig=konf["bdd3_konfig"], ressourcen="paper_full")))
    return arme


def _auftrag_arm(arm: dict, instanz: str, zeit: float, rauch: bool) -> dict:
    a = dict(arm, instanz=instanz, seed=0)
    if a["verfahren"] == "bdd3":
        a["ressourcen"] = "smoke_original" if rauch else "paper_full"
        if rauch:
            a["budget_rauch"] = zeit
    else:
        a.update(zeit=zeit, ziel=ZIEL)
    return a


def s4(a) -> None:
    suite = Path(a.suite).resolve()
    s3j = _lade(suite / "s3.json")
    if not s3j["frei"]:
        urteil(suite, "S4", "halt NLrb nicht freigegeben (s3.json)")
        return
    m = _modelle(a.modelle)
    if any(_sha(CFLS / m[k]["modell"]) != s3j["modelle"][k]["sha256"] for k in SAATEN_NETZ):
        raise SystemExit("Die Modelle weichen von der S3-Freigabe ab")
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=CFLS, capture_output=True, text=True).stdout.strip()
    konf = dict(bdd3_konfig=_lade(suite / "wahl.json")["wahl"], rls=_lade(suite / "s2.json")["kandidat"],
                modelle={k: dict(m[k], sha256=_sha(CFLS / m[k]["modell"])) for k in SAATEN_NETZ},
                merkmale_sha256=_sha(CFLS / "cfls" / "merkmale.py"), instanzen=dict(P=MENGEN["P"], T=MENGEN["T"]),
                zeit=ZEIT_HAUPT, ziel=ZIEL, gurobi_seed=0, git=git,
                arme=["nlrb1", "nlrb2", "nlrb3", "rls", "bdd3"],
                wechsel=dict(nlrb="Paper-Regel", rls="Frühabbruch (C&L)", bdd3="eigener Phasenwechsel (Rahmaniani)"))
    _schreibe(suite / "hauptlauf.json", konf)
    h = _sha(suite / "hauptlauf.json")
    (suite / "hauptlauf.sha256").write_text(h + "\n", encoding="utf-8")
    jobs = [_job(suite / "S4_rauch" / f"{_n(RAUCH_S4)}__{name}", dict(_auftrag_arm(arm, RAUCH_S4, ZEIT_RAUCH, True),
                                                                      arm=name))
            for name, arm in _arme(konf)]
    codes = ausfuehren(jobs, min(len(jobs), a.parallel), suite / "lauf.log")
    gueltig = {"gap_reached", "time_limit", "gurobi_9", "gurobi_11"}
    if (any(c != 0 for c in codes.values()) or not all(fertig(j) for j in jobs)
            or any(_lade(j / "ergebnis.json")["status"] not in gueltig for j in jobs)):
        urteil(suite, "S4", f"halt Rauchtest: Rückgaben {codes}")
        return
    replay = []
    for arm in ("nlrb1", "rls"):
        name = f"{_n(RAUCH_S4)}__{arm}"
        replay.append(_job(suite / "S4_wechsel" / name, dict(
            verfahren="wechsel", instanz=RAUCH_S4, arm=arm, seed=0, zeit=ZEIT_RAUCH,
            ziel=ZIEL, quelle=str(suite / "S4_rauch" / name))))
    ausfuehren(replay, min(len(replay), a.parallel), suite / "lauf.log")
    if not all(fertig(j) for j in replay):
        urteil(suite, "S4", "halt Rauchtest Orakel-Wechsel")
        return
    _schreibe(suite / "s4_freigabe.json", dict(sha256=h))
    urteil(suite, "S4", f"bereit {h[:16]} (HALT: Hauptlauf erst auf Wort des Nutzers)")


def hauptlauf(a) -> None:
    suite = Path(a.suite).resolve()
    h = (suite / "hauptlauf.sha256").read_text(encoding="utf-8").strip()
    if _lade(suite / "s4_freigabe.json")["sha256"] != h or _sha(suite / "hauptlauf.json") != h:
        sys.exit("hauptlauf.json weicht vom eingefrorenen Hash ab: Halt")
    konf = _lade(suite / "hauptlauf.json")
    if _sha(CFLS / "cfls" / "merkmale.py") != konf["merkmale_sha256"]:
        raise SystemExit("Merkmalsrezept weicht vom eingefrorenen Hash ab")
    for k, mm in konf["modelle"].items():
        if _sha(CFLS / mm["modell"]) != mm["sha256"]:
            sys.exit(f"Modell der Saat {k} weicht vom eingefrorenen Hash ab: Halt")
    jobs = [_job(suite / "H" / f"{_n(i)}__{name}", dict(_auftrag_arm(arm, i, konf["zeit"], False), arm=name))
            for i in konf["instanzen"]["P"] + konf["instanzen"]["T"] for name, arm in _arme(konf)]   # verschränkt
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    bericht(a)


def wechsel(a) -> None:
    suite = Path(a.suite).resolve()
    konf = _lade(suite / "hauptlauf.json")
    h = _sha(suite / "hauptlauf.json")
    if _lade(suite / "s4_freigabe.json")["sha256"] != h:
        raise SystemExit("Orakel-Wechsel braucht eine gültige S4-Freigabe")
    jobs = []
    for i in konf["instanzen"]["P"] + konf["instanzen"]["T"]:
        for arm in ("nlrb1", "rls"):
            name = f"{_n(i)}__{arm}"
            quelle = suite / "H" / name
            if not fertig(quelle):
                raise SystemExit(f"Hauptlauf unvollständig: {name}")
            jobs.append(_job(suite / "O" / name, dict(verfahren="wechsel", instanz=i, arm=arm,
                             seed=konf["gurobi_seed"], zeit=konf["zeit"], ziel=konf["ziel"], quelle=str(quelle))))
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    if not all(fertig(j) for j in jobs):
        urteil(suite, "Orakel", "halt unvollständige Aufträge")
        return
    ergebnisse = {(e["instanz"], e["arm"]): e for e in lesen(suite / "O")}
    bericht_o = {}
    for menge, namen in konf["instanzen"].items():
        x, y = [[_zeit(ergebnisse[i, arm], konf["zeit"]) for i in namen] for arm in ("nlrb1", "rls")]
        bericht_o[menge] = vergleich(x, y)
    _schreibe(suite / "orakel_wechsel.json", bericht_o)
    urteil(suite, "Orakel", "ok orakel_wechsel.json")


# ---------------------------------------------------------------- Statistik und Bericht
def wilcoxon_p(d) -> float:
    """Exakter Wilcoxon-Vorzeichen-Rang-Test, zweiseitig (wie `netz_sslp.nacht2.wilcoxon_p`), n <= 20."""
    d = np.asarray([v for v in d if abs(v) > 1e-12], float)
    n = len(d)
    if n == 0:
        return 1.0
    if n > 20:
        raise ValueError("exakter Test nur bis n = 20")
    a = np.abs(d)
    r = np.empty(n)
    o = np.argsort(a)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(a[o[j + 1]] - a[o[i]]) < 1e-12:
            j += 1
        r[o[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    w = r[d > 0].sum()
    alle = ((np.arange(2 ** n)[:, None] >> np.arange(n)[None, :]) & 1) @ r
    mitte = r.sum() / 2
    return float(min(1.0, np.mean(np.abs(alle - mitte) >= abs(w - mitte) - 1e-9)))


def vorzeichen_p(siege: int, n: int) -> float:
    """Exakter zweiseitiger Vorzeichentest (Bindungen vorher entfernt)."""
    if n == 0:
        return 1.0
    k = min(siege, n - siege)
    return float(min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / 2 ** n))


def vergleich(x: list[float], y: list[float]) -> dict:
    """x gegen y (Zeiten je Instanz, gepaart): SGM-Verhältnis, Siege, Vorzeichen- und Wilcoxon-p."""
    d = [math.log(u + 10.0) - math.log(v + 10.0) for u, v in zip(x, y)]
    siege = sum(1 for u, v in zip(x, y) if u < v)
    gleich = sum(1 for u, v in zip(x, y) if u == v)
    return dict(q=_sgm(x) / _sgm(y), siege=siege, n=len(x), gleich=gleich,
                p_vorzeichen=vorzeichen_p(siege, len(x) - gleich), p_wilcoxon=wilcoxon_p(d))


def bericht(a) -> None:
    suite = Path(a.suite).resolve()
    z = [f"# CFL-S-Gesamtpaket {suite.name}: S2–S4 und Hauptlauf", ""]
    if (suite / "URTEIL.txt").exists():
        z += ["## Urteile", "", "```", *(suite / "URTEIL.txt").read_text(encoding="utf-8").splitlines(), "```", ""]
    for name, datei in (("S2 Eichung RLS", "s2.json"), ("S3 Freigabe NLrb", "s3.json")):
        if (suite / datei).exists():
            z += [f"## {name}", "", "```json", (suite / datei).read_text(encoding="utf-8"), "```", ""]
    if (suite / "H").exists():
        konf = _lade(suite / "hauptlauf.json")
        erg = lesen(suite / "H")
        kappe = konf["zeit"]
        t = {(e["instanz"], e["arm"]): _zeit(e, kappe) for e in erg}
        z += [f"## Hauptlauf ({len(erg)} fertige Aufträge, ungelöst = {kappe:.0f} s, Shift 10 s)", ""]
        for menge in ("P", "T"):
            inst = [i for i in konf["instanzen"][menge] if all((i, arm) in t for arm in konf["arme"])]
            if not inst:
                continue
            z += [f"### Menge {menge} ({len(inst)} vollständige Instanzen)", "",
                  "| NLrb | gegen | SGM-Verhältnis | Siege | p Vorzeichen | p Wilcoxon |", "|---|---|---|---|---|---|"]
            for bezug in ("bdd3", "rls"):
                y = [t[(i, bezug)] for i in inst]
                zeilen = {}
                for k in SAATEN_NETZ:
                    zeilen[f"Saat {k}"] = vergleich([t[(i, f'nlrb{k}')] for i in inst], y)
                gm = [math.exp(statistics.mean(math.log(t[(i, f'nlrb{k}')] + 10.0) for k in SAATEN_NETZ)) - 10.0
                      for i in inst]
                zeilen["gemittelt"] = vergleich(gm, y)
                schlecht = max(SAATEN_NETZ, key=lambda k: zeilen[f"Saat {k}"]["q"])
                for kz, v in zeilen.items():
                    mark = " (schlechteste)" if kz == f"Saat {schlecht}" else ""
                    z.append(f"| {kz}{mark} | {bezug.upper()} | {_f(v['q'], 3)} | {v['siege']}/{v['n']} | "
                             f"{_f(v['p_vorzeichen'], 3)} | {_f(v['p_wilcoxon'], 3)} |")
            gel = {arm: sum(1 for i in inst if t[(i, arm)] < kappe) for arm in konf["arme"]}
            z += ["", "Gelöst: " + ", ".join(f"{arm} {n}/{len(inst)}" for arm, n in gel.items()), ""]
        # Kerneichung (Plan §8.3 Punkt 4): Zeit bis zur LP-Schranke, BDD3 (Phase BD) gegen Kern (RLS)
        r = []
        for e in erg:
            if e["arm"] != "bdd3":
                continue
            k = next((f for f in erg if f["instanz"] == e["instanz"] and f["arm"] == "rls"), None)
            bd = (e.get("wurzel") or {}).get("BD") or {}
            if k and bd.get("zeit_s") and k["wurzel"].get("lp_zeit"):
                r.append(bd["zeit_s"] / k["wurzel"]["lp_zeit"])
        if r:
            z += [f"Kerneichung (Zeit bis LP-Schranke, BDD3-Phase BD / Kern): Median {_f(statistics.median(r), 2)} "
                  f"über {len(r)} Instanzen" + (" (über 1,5: Einschränkung im Bericht nennen)"
                                                 if statistics.median(r) > 1.5 or statistics.median(r) < 1 / 1.5 else ""),
                  ""]
    (suite / "HAUPTLAUF.md").write_text("\n".join(z) + "\n", encoding="utf-8")
    print(suite / "HAUPTLAUF.md")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("s0")
    q.add_argument("suite")
    q.add_argument("--frei-gb", type=float, required=True)
    q.add_argument("--orakel-threads", type=int, default=16)
    for name in ("s2", "s3", "hauptlauf", "wechsel"):
        q = sub.add_parser(name)
        q.add_argument("suite")
        q.add_argument("--parallel", type=int, default=48)
        if name == "s3":
            q.add_argument("--modelle", required=True)
        if name == "hauptlauf":
            q.add_argument("--fortsetzen", action="store_true")
    q = sub.add_parser("s4")
    q.add_argument("suite")
    q.add_argument("--parallel", type=int, default=5)
    q.add_argument("--modelle", required=True)
    q = sub.add_parser("bericht")
    q.add_argument("suite")
    a = p.parse_args()
    dict(s0=s0, s2=s2, s3=s3, s4=s4, hauptlauf=hauptlauf, wechsel=wechsel, bericht=bericht)[a.cmd](a)


if __name__ == "__main__":
    main()
