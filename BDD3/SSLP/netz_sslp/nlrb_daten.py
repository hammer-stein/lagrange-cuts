"""Ridge-Pipeline, Schritt 1b: Orakel-Trainingsdaten aus NLrb-Pfaden (RIDGE_PLAN.md; SSLP, Gurobi 10, 10.12.2026).

Schritt 1 nutzt nur RLS-Pfade (`vorversuch_netz/daten_v2`). Eingesetzt wird das Modell aber in NLrb: andere Anker
(Batches zu κ = 2 Szenarien bei |S| = 50, Master nach jedem Batch mit Cut), anderer Verlauf (Familie D), anderer
Master für λ_c. Darum hier NLrb σ 0,1 (`reih_zent_b0.05_s0.1`, Nutzerentscheid 10.12.: Pfad nahe am späteren
Online-Verhalten, Label trotzdem exakt) auf gen101–gen112, wie in der Gesamtzeit Stufe 2: Wirt bis zum eigenen Ende
(kein_cut, 3.600 s Wirtsuhr ohne Orakelzeit oder 12 h Wandzeit), Orakel mit Cache.

**Mitgeschrieben wird jeder Orakelaufruf eines Szenarios** (der Wirt bleibt unverändert; ein Mantel um das Orakel
und ein Haken an `Master.werte`). Das sind genau die Stellen, an denen später das Modell vorschlägt, also auch
Szenarien, die danach nicht separiert werden. Je Zustand:
- Szenario s, Durchlauf (`runde` = Zahl der Erneuerungen aller Vorschläge, einmal je |S| bearbeitete Szenarien; das
  Gegenstück zur RLS-Runde), Iteration, Anker x̂ und θ̂_s;
- λ* = −π*/π0* und h* aus dem Orakel (dasselbe Verfahren wie die Labels: α = 10·‖c‖₁, δ = 0,001; Start am letzten
  exakten λ* von s statt an der LP-Lösung, ändert bei Entartung die Wahl unter gleich guten λ);
- Merkmale X über `ridge_merkmale.merkmale` (eigene Kopien der Szenariomodelle für das Rekurs-LP, der Wirt bleibt
  unberührt): Familie D aus den Zeilen des Masters zum Zeitpunkt des Aufrufs (λ_prev = letzter Lagrange-Cut von s,
  Mittel der Lagrange-Cuts anderer Szenarien seit dem Anker);
- inneres Modell (`n_hist`) und erzeugender Master (`n_master`, `master_wert`) wie in `daten_v2`, damit der MILP-Teil
  (λ_c, Projektionslabel; `ridge_daten` / `n_eps`) später ohne neuen Pfadlauf folgen kann.
Je Instanz eine Datei `zustaende.npz` im Format von `daten_v2` (plus `lam_stern`, `h_stern`, `X`).

Der MILP-Teil gehört nicht zu diesem Lauf; er folgt, wenn Stufe A.ZV die Zielvariable festgelegt hat.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.nlrb_daten alle [--pool-orakel 4] [--zeit 3600] [--label L] [--instanzen a,b]
  python -m netz_sslp.nlrb_daten alle --fortsetzen netz_sslp/nlrb_daten/<ordner>
  python -m netz_sslp.nlrb_daten bericht netz_sslp/nlrb_daten/<ordner>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "nlrb_daten"
ARM = "reih_zent_b0.05_s0.1"
SICHERN_ALLE = 200


class Mitschreiber:
    """Mantel um `OrakelR`: gibt die Antworten unverändert weiter und hält je Szenario den Zustand fest."""

    def __init__(self, orakel, inst):
        from sslp_wirte.modell import umgebung
        self.orakel, self.inst = orakel, inst
        self.env = umgebung(1)
        self.szen, self.szm = {}, {}
        self.z = None                     # Zustand des Wirts (über den Haken an Zustand.aufbauen)
        self.n_anker, self.master_wert = 0, float("nan")
        self.runde, self.it = 0, 0
        self.zeilen: list[dict] = []
        self.lp_zeit = 0.0

    def anker(self, ms) -> None:
        """Haken an Master.werte: Zahl der Zeilen und Zielwert, als der Master den Anker lieferte."""
        self.n_anker, self.master_wert = len(ms.cuts), float(ms.md.ObjVal)

    def __call__(self, aufgaben: list) -> dict:
        from sslp_wirte.problem import merkmale_modul, szenario
        mm = merkmale_modul(self.inst)                # SSLP: ridge_merkmale; CFL-S: cfls.merkmale (19.12.)
        lp_bei, merkmale, szenario_merkmale = mm.lp_bei, mm.merkmale, mm.szenario_merkmale
        aus = self.orakel(aufgaben)
        S, m = self.inst.S, self.inst.m
        if len(aufgaben) == S:
            self.runde += 1
        t0 = time.time()
        cuts = self.z.master.cuts
        lag = [(k, c) for k, c in enumerate(cuts) if c[1] == 1]
        for s, x, th, hist, _start in aufgaben:
            r = aus[s]
            if r["pi_exakt"] is None:
                continue
            x = np.asarray(x, float)
            prev = None
            for k, c in reversed(lag):
                if c[0] == s:
                    prev = -np.asarray(c[3], float) / c[2]
                    break
            andere = [-np.asarray(c[3], float) / c[2] for k, c in lag if k >= self.n_anker and c[0] != s]
            mit = np.mean(andere, 0) if andere else None
            sz = self.szen.get(s)
            if sz is None:
                sz = self.szen[s] = szenario(self.inst, s, self.env)
                self.szm[s] = szenario_merkmale(self.inst, s)
            lp = lp_bei(sz, x)
            X = merkmale(self.inst, s, x, float(th), self.runde, lp, prev, mit, len(andere), self.szm[s])
            self.zeilen.append(dict(s=s, runde=self.runde, x=x, theta=float(th), q_lp=lp.wert, lam_hat=lp.lam,
                                    hat_prev=prev is not None, lam_prev=prev if prev is not None else np.full(m, np.nan),
                                    n_mit=len(andere), n_hist=len(hist), n_master=self.n_anker,
                                    master_wert=self.master_wert, lam_stern=-np.asarray(r["pi_exakt"], float),
                                    h_stern=float(r["h"]), X=X.astype(np.float32)))
        self.lp_zeit += time.time() - t0
        return aus

    def speichern(self, pfad: Path, fertig: bool) -> None:
        if not self.zeilen or self.z is None:
            return
        Z = self.zeilen
        hist = self.z.historie
        hd = [h for s in range(self.inst.S) for h in hist[s]]
        hs = [s for s in range(self.inst.S) for _ in hist[s]]
        cuts = self.z.master.cuts
        arr = {k: np.array([z[k] for z in Z]) for k in Z[0]}
        tmp = pfad.with_suffix(".tmp.npz")
        np.savez_compressed(
            tmp, **arr, hist_daten=np.array(hd, float), hist_s=np.array(hs, int),
            cut_s=np.array([c[0] for c in cuts], int), cut_art=np.array([c[1] for c in cuts], int),
            cut_a=np.array([c[2] for c in cuts], float), cut_b=np.array([c[3] for c in cuts], float),
            cut_rhs=np.array([c[4] for c in cuts], float), m=self.inst.m, S=self.inst.S, fertig=fertig)
        os.replace(tmp, pfad)


def pfad_job(job: Path) -> None:
    """Ein NLrb-Lauf mit Mitschreiben (eigener Prozess)."""
    from reihung.lauf import WAND_MAX, konfig
    from reihung.orakel_r import OrakelR
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte import benders
    from sslp_wirte.problem import laden as instanz     # SSLP wie bisher, CFL-S cap… (19.12.)
    a = json.loads((job / "auftrag.json").read_text(encoding="utf-8"))
    inst = instanz(a["instanz"])
    k = konfig(ARM, a["zeit"])
    k.update(wand_max=WAND_MAX, orakel_pool=a["orakel_pool"])
    k.update(a.get("konfig", {}))           # Wirtsparameter wie RLS* des Problems (K, δ; FMCND 24.12.), sonst Standard
    if hasattr(inst, "orakel_alpha"):
        k["alpha"] = inst.orakel_alpha
    k = KonfigR(**k)
    # `orakel_ersatz` (30.12.2026, CFL-S und FMCND): dasselbe Orakel wie der Orakel-Arm im Paket C, also skalenfreie
    # λ*-Suche mit Ersatzweg α = 1 und u-Kappe (`orakel_r.suche`). Ohne den Schalter alles wie bisher (SSLP, SMRCSP, SNIP).
    orakel = OrakelR(inst.name, k.orakel_pool, k.orakel_budget, k.orakel_sigma, cache=job / "orakel_cache.jsonl",
                     ersatz=bool(a.get("orakel_ersatz", False)))
    if orakel.alt:
        print(f"Wiederanlauf: {len(orakel.alt)} Orakelaufrufe im Cache", flush=True)
    mit = Mitschreiber(orakel, inst)
    alt = benders.Zustand.aufbauen.__func__

    def aufbauen(cls, *ar, **kw):
        z = alt(cls, *ar, **kw)
        mit.z = z
        werte = z.master.werte

        def werte_mit_anker():
            mit.anker(z.master)
            return werte()
        z.master.werte = werte_mit_anker
        return z

    benders.Zustand.aufbauen = classmethod(aufbauen)
    letzte = [0]

    def orakel_mit_sichern(aufgaben):
        aus = mit(aufgaben)
        if len(mit.zeilen) - letzte[0] >= SICHERN_ALLE:
            mit.speichern(job / "zustaende.npz", False)
            letzte[0] = len(mit.zeilen)
        return aus

    t0 = time.time()
    try:
        erg = reihung_lag(inst, k, orakel_mit_sichern, ausgabe=job / "ergebnis")
    finally:
        print(f"Orakel-Cache: {orakel.treffer} Treffer, {orakel.abweichungen} Abweichungen, {orakel.neu} neu "
              f"gerechnet", flush=True)
        orakel.schliessen()
    mit.speichern(job / "zustaende.npz", True)
    info = dict(lb=erg["lb"], iterationen=erg["runden"], abbruch=erg["abbruch"], wirtszeit=erg["zeit"],
                wandzeit=time.time() - t0, zustaende=len(mit.zeilen), durchlaeufe=mit.runde,
                lp_zeit=mit.lp_zeit, treffer=orakel.treffer, abweichungen=orakel.abweichungen, neu=orakel.neu)
    (job / "fertig.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"fertig: {info}", flush=True)


# ---------------------------------------------------------------- Ablauf
def alle(instanzen: list[str] | None, zeit: float, pool: int, label: str | None, fortsetzen: Path | None) -> None:
    from netz_sslp.ridge_daten import gen_instanzen
    if fortsetzen:
        ordner = fortsetzen.resolve()
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    else:
        ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        ordner.mkdir(parents=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), arm=ARM,
                    instanzen=instanzen or gen_instanzen(), zeit=zeit, orakel_pool=pool,
                    rechner=f"{platform.node()} ({platform.platform()})", rueckgaben={})
    t0 = time.time()
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    laufend = []
    for n in meta["instanzen"]:
        job = ordner / n
        if (job / "fertig.json").exists():
            continue
        if job.exists() and (job / "stdout.log").exists():     # Wiederanlauf: alte Ausgaben beiseite, Cache bleibt
            alt = job / f"abgebrochen_{len(list(job.glob('abgebrochen_*'))) + 1}"
            alt.mkdir()
            for f in ("stdout.log", "zustaende.npz", "ergebnis"):
                if (job / f).exists():
                    shutil.move(str(job / f), str(alt / f))
        job.mkdir(exist_ok=True)
        (job / "auftrag.json").write_text(json.dumps(dict(instanz=n, zeit=meta["zeit"],
                                                          orakel_pool=meta["orakel_pool"])), encoding="utf-8")
        log = open(job / "stdout.log", "w")
        laufend.append((subprocess.Popen([sys.executable, "-m", "netz_sslp.nlrb_daten", "job", str(job)], cwd=SSLP,
                                         stdout=log, stderr=subprocess.STDOUT, env=env), n, log))
        print(f"Start {n}", flush=True)
    (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    while laufend:
        time.sleep(5)
        for p in [p for p in laufend if p[0].poll() is not None]:
            p[2].close()
            laufend.remove(p)
            meta["rueckgaben"][p[1]] = p[0].returncode
            (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
            print(f"fertig {p[1]}: Rückgabe {p[0].returncode} nach {time.time() - t0:.0f} s", flush=True)
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    bericht(ordner)
    print(f"Lauf fertig: {ordner}", flush=True)


def bericht(ordner: Path, pruef_je: int = 20) -> None:
    """Übersicht und Prüfungen: Master-Wiederaufbau an einer Stichprobe von Zuständen je Instanz (LP), Vergleich der
    gespeicherten Merkmale mit einer Neuberechnung aus den gespeicherten Daten (Familie D aus dem Cut-Protokoll)."""
    from sslp_wirte.modell import umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    env = umgebung(1)
    zl = ["# Ridge-Pipeline, Schritt 1b: Zustände aus NLrb-Pfaden", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Arm `{meta['arm']}`, Wirt bis {meta['zeit']:.0f} s "
          f"Wirtsuhr, Orakel-Pool {meta['orakel_pool']} je Instanz, Dauer {meta.get('zeit_s', float('nan')) / 3600:.1f} h. "
          "Verfahren im Kopf von `netz_sslp/nlrb_daten.py`.", "",
          "| Instanz | Rückgabe | Abbruch | Wirtszeit (s) | Wandzeit (h) | Iterationen | Durchläufe | Zustände | "
          "davon Runde ≥ 4 | h* > 0 | Master-Prüfung (max rel.) |", "|---|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|"]
    summe = 0
    for n in meta["instanzen"]:
        job = ordner / n
        f = json.loads((job / "fertig.json").read_text(encoding="utf-8")) if (job / "fertig.json").exists() else {}
        if not (job / "zustaende.npz").exists():
            zl.append(f"| {n} | {meta['rueckgaben'].get(n, '–')} | – | | | | | 0 | | | |")
            continue
        b = np.load(job / "zustaende.npz")
        k = len(b["s"])
        summe += k
        inst = instanz(n)
        mi = MasterInkr(inst, b, env)
        wahl = np.unique(np.linspace(0, k - 1, min(pruef_je, k)).round().astype(int))
        abw = 0.0
        for i in wahl:
            lb = mi.bis(int(b["n_master"][i]))
            abw = max(abw, abs(lb - float(b["master_wert"][i])) / max(abs(float(b["master_wert"][i])), 1.0))
        zl.append(f"| {n} | {meta['rueckgaben'].get(n, '–')} | {f.get('abbruch', '–')} | "
                  f"{f.get('wirtszeit', float('nan')):.0f} | {f.get('wandzeit', float('nan')) / 3600:.1f} | "
                  f"{f.get('iterationen', '–')} | {f.get('durchlaeufe', '–')} | {k} | {np.mean(b['runde'] >= 4):.2f} | "
                  f"{np.mean(b['h_stern'] > 1e-6):.2f} | {abw:.1e} |")
    zl += ["", f"Zustände insgesamt: {summe}. Master-Prüfung: Master-LP aus den ersten `n_master` Zeilen des "
           "Cut-Protokolls gegen den beim Anker gespeicherten Zielwert (Stichprobe je Instanz)."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "job", "bericht"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--instanzen", default=None)
    ap.add_argument("--zeit", type=float, default=3600.0)
    ap.add_argument("--pool-orakel", type=int, default=4)
    ap.add_argument("--label", default=None)
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(a.instanzen.split(",") if a.instanzen else None, a.zeit, a.pool_orakel, a.label, a.fortsetzen)
    elif a.modus == "job":
        pfad_job(Path(a.rest[0]))
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
