"""Stillstandsprüfung nach Schritt 4 (Auswertung Orakel-PoC, 03.12.2026): Liegt der frühe Stillstand („kein_cut“
knapp über 1 %) an der Auswahl, oder gibt es dort keine verletzten Lagrange-Cuts mehr?

1. Einen Arm (`lg` oder `lg_sicher_v0.5_b0.2_o`) wie im Orakel-PoC bis zum Ende rechnen.
2. Endet er mit „kein_cut“: am letzten Masterpunkt (x̂, θ̂) λ* für **alle** Szenarien suchen (Orakel wie Schritt 4,
   ganzer Raum, Uhr steht) und zählen, wie viele Cuts verletzt sind (Annahmeschwelle wie im Wirt: tol·(|θ̂_s|+1)).
3. Fortsetzung: je Runde λ* für alle Szenarien, Cut-MILP bei λ* (Achsenabschnitt ObjBound, gültig), verletzte Cuts in
   den Master, Master neu. Ende, wenn kein λ*-Cut mehr verletzt ist (dann ist die Lagrange-Schranke bis auf die
   Toleranzen erreicht), nach `--runden` Runden oder nach `--wand` Sekunden Wandzeit.

Aufruf aus BDD3/SSLP: .venv-g10/bin/python -m mittel_cuts.stillstand <instanz> --arm lg [--pool 3] [--label …]
Ausgabe: mittel_cuts/laeufe/<zeit>_<label>/ (ergebnis des Arms, stillstand.jsonl, zusammenfassung.json)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from pathlib import Path

import numpy as np

from mittel_cuts.baseline import AUS, konfig


def main() -> None:
    from mittel_cuts.orakel import Orakel
    from sslp_wirte.auswertung import PAPER, lesen
    from sslp_wirte.benders import Zustand
    from sslp_wirte.daten import laden
    from sslp_wirte.lg import KonfigLG, lg_lag

    ap = argparse.ArgumentParser()
    ap.add_argument("instanz")
    ap.add_argument("--arm", default="lg_sicher_v0.5_b0.2_o")
    ap.add_argument("--zeit", type=float, default=3600.0)
    ap.add_argument("--pool", type=int, default=3)
    ap.add_argument("--budget", type=float, default=120.0)
    ap.add_argument("--runden", type=int, default=40)
    ap.add_argument("--wand", type=float, default=3 * 3600.0)
    ap.add_argument("--label", default="stillstand")
    a = ap.parse_args()

    ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}_{a.label}"
    ordner.mkdir(parents=True)
    inst = laden(a.instanz)
    zstern = lesen(PAPER / f"{inst.name}_BnC.txt")[1]
    luecke = lambda lb: 100 * (zstern - lb) / abs(zstern)
    k = KonfigLG(**{**konfig(a.arm, a.zeit), "orakel_pool": a.pool})
    orakel = Orakel(inst.name, a.pool, a.budget)
    log = ordner / "stillstand.jsonl"

    def schreiben(**d) -> None:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(d) + "\n")
        print(json.dumps({x: v for x, v in d.items() if x != "szenarien"}), flush=True)

    try:
        # 1. Arm bis zum Ende
        z = Zustand.aufbauen(inst, threads=k.threads, f32=k.f32)
        t0 = time.time()
        erg = lg_lag(inst, k, ausgabe=ordner / a.arm / "ergebnis", zustand=z,
                     orakel=orakel if k.orakel else None)
        zus = dict(instanz=inst.name, arm=a.arm, verfahren=k.name(), z_stern=zstern, abbruch=erg["abbruch"],
                   zeit_arm=erg["zeit"], wand_arm=time.time() - t0, lb_arm=erg["lb"], luecke_arm=luecke(erg["lb"]))
        schreiben(phase="arm", **zus)
        if erg["abbruch"] != "kein_cut":
            (ordner / "zusammenfassung.json").write_text(json.dumps(zus, indent=1), encoding="utf-8")
            return

        # 2./3. λ* für alle Szenarien am Stillstand, dann Fortsetzung mit λ*-Cuts
        ms, S, hist = z.master, inst.S, z.historie
        tol = k.tol
        ms.md.optimize()
        t_start, uhr_fort = time.time(), 0.0
        for r in range(1, a.runden + 1):
            x, theta = ms.werte()
            lb = ms.md.ObjVal
            to = time.time()
            aus = orakel([(s, x.copy(), float(theta[s]), [list(h) for h in hist[s]], np.zeros(inst.m))
                          for s in range(S)])
            t_orakel = time.time() - to
            schwelle = {s: tol * (abs(float(theta[s])) + 1) for s in range(S)}
            kand = [s for s in range(S) if aus[s]["pi"] is not None and aus[s]["h"] > schwelle[s]]
            tu = time.time()
            n_cuts, verl, zeilen = 0, 0.0, []
            for s in range(S):
                o = aus[s]
                zeile = dict(s=s, h_stern=o["h"], schwelle=schwelle[s], milps=o["milps"], grund=o["grund"],
                             zeit=round(o["zeit"], 2))
                if s in kand:
                    pi = np.asarray(o["pi"], float)
                    e = z.szen[s].lagrange(pi, 1.0, 600.0)
                    hist[s].append(list(map(float, e.x)) + [e.yobj])
                    for xp, yp in e.pool:
                        hist[s].append(list(map(float, xp)) + [yp])
                    v = float(e.schranke - pi @ x - theta[s])
                    zeile["v"] = v
                    if v >= schwelle[s]:
                        ms.lagrange_cut(s, pi, 1.0, e.schranke)
                        n_cuts += 1
                        verl += float(inst.p[s]) * v
                zeilen.append(zeile)
            ms.md.optimize()
            uhr_fort += time.time() - tu
            lb_neu = ms.md.ObjVal
            schreiben(phase="fortsetzung", runde=r, lb_vorher=lb, luecke_vorher=luecke(lb), n_verletzt_orakel=len(kand),
                      n_cuts=n_cuts, verl_gewichtet=verl, lb=lb_neu, luecke=luecke(lb_neu), zeit_orakel=t_orakel,
                      uhr_fortsetzung=uhr_fort, szenarien=zeilen)
            if n_cuts == 0 or time.time() - t_start > a.wand:
                break
        zus.update(runden_fort=r, lb_fort=lb_neu, luecke_fort=luecke(lb_neu), uhr_fortsetzung=uhr_fort,
                   wand_fortsetzung=time.time() - t_start, ende_fort="kein_lambda_stern_cut" if n_cuts == 0 else "grenze")
        (ordner / "zusammenfassung.json").write_text(json.dumps(zus, indent=1), encoding="utf-8")
        schreiben(phase="ende", **zus)
    finally:
        orakel.schliessen()


if __name__ == "__main__":
    main()
