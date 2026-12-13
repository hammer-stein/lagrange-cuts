"""Netzverfahren 1–3 online in NLrb (NETZ13_LUECKEN.md): Vorschlag wie `ridge_online.RidgeVorschlag` (gleiche
Schnittstelle, gleiche Merkmale, Zeit auf der Wirtsuhr), aber mit den Netzen aus `netz13_np` (numpy, ohne torch).

- gnn / szen: Merkmale je Szenario (Kern A–D, E3 nur wenn das Modell sie nutzt, E7), dann das Netz; szen sagt alle
  Szenarien eines Aufrufs gemeinsam vorher (bei der Erneuerung aller Vorschläge sind das alle |S| Szenarien am
  selben Anker).
- unroll: Start u₀ = K37-Vorhersage (Ridge der Faltung), Zwischenrelaxation bei λ₀ (`Zwischen`), ein gelernter Schritt.
Ausgabe wie Ridge auf ±u_max gekappt (u_max = größter |u| der Lernmenge).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from netz_sslp import netz13_np as N
from netz_sslp.ridge_online import RidgeVorschlag

SSLP = Path(__file__).resolve().parents[1]


class Zwischen:
    """Lagrange-Unterproblem von Szenario s mit ganzzahligen Kopien z und stetigen Zuordnungen y:
    L_rel(λ) = min_{z ∈ {0,1}^m, y ∈ [0,1]} Q-Teil(y) − λᵀz ≤ L(λ). Liefert z(λ) und L_rel(λ)."""

    def __init__(self, inst, s: int, env):
        import gurobipy as gp
        from gurobipy import GRB
        from sslp_wirte.modell import _rekursteil
        md = gp.Model(env=env)
        md.ModelSense = GRB.MINIMIZE
        md.Params.TimeLimit = 60.0
        self.lx = [md.addVar(vtype=GRB.BINARY) for _ in range(inst.m)]
        _rekursteil(md, inst, inst.h[:, s], GRB.CONTINUOUS, self.lx)
        md.update()
        self.md = md

    def auswerten(self, lam: np.ndarray) -> tuple[np.ndarray, float]:
        self.md.setAttr("Obj", self.lx, [-float(v) for v in lam])
        self.md.optimize()
        if self.md.SolCount == 0:
            raise RuntimeError(f"Zwischenrelaxation ohne Lösung (Status {self.md.Status})")
        return np.round(np.asarray(self.md.getAttr("X", self.lx), float)), float(self.md.ObjVal)


class NetzVorschlag(RidgeVorschlag):
    def __init__(self, inst, art: str, modell: Path, start: Path | None = None):
        from sslp_wirte.modell import umgebung
        assert art in ("gnn", "szen", "unroll")
        self.art = art
        self.W = N.laden(modell)
        sp = list(self.W["meta_spalten"])
        self.mit_e3, self.mit_e7 = 26 in sp, True
        self.u_max = float(self.W["meta_umax"])
        if art == "unroll":                                  # Start: Ridge K37 (braucht E3 ohnehin)
            M = np.load(start)
            self.a, self.b, self.u0_max = np.asarray(M["a"], float), float(M["b"]), float(M["u_max"])
            assert self.mit_e3
        self.inst, self.env = inst, umgebung(1)
        self.kanten = N.kanten(inst)
        self.szen, self.szm, self.zw = {}, {}, {}
        self.z = None
        self.n_anker, self.master_wert = 0, float("nan")
        self.runde, self.lb = 0, {}
        self.aufrufe = self.vorschlaege = self.gekappt = 0
        self.zeit = 0.0

    def __call__(self, aufgaben: list) -> dict:
        from netz_sslp.ridge import form
        from netz_sslp.ridge_merkmale import islog, skala
        t0 = time.time()
        self.aufrufe += 1
        if len(aufgaben) == self.inst.S:
            self.runde += 1
            self.lb[self.runde] = self.master_wert
        if self.runde == 0:
            self.runde, self.lb[1] = 1, self.master_wert
        lag = [(k, c) for k, c in enumerate(self.z.master.cuts) if c[1] == 1]
        ss, xs, sks, Fs = [], [], [], []
        for s, x, th, _hist, _start in aufgaben:
            x = np.asarray(x, float)
            ss.append(s)
            xs.append(x)
            sks.append(skala(self.inst.m, float(th)))
            Fs.append((self.merkmale(s, x, float(th), lag), float(th)))
        if self.art == "szen":
            U = N.szen(self.W, np.stack([F for F, _ in Fs]), attention=True)
        else:
            U = []
            for s, x, sk, (F, th) in zip(ss, xs, sks, Fs):
                if self.art == "gnn":
                    U.append(N.gnn(self.W, F, self.kanten, N.kunden(self.inst, s)))
                else:
                    u0 = np.clip(form(F, "quad") @ self.a + self.b, -self.u0_max, self.u0_max)
                    lam0 = islog(u0) / sk
                    zw = self.zw.get(s)
                    if zw is None:
                        zw = self.zw[s] = Zwischen(self.inst, s, self.env)
                    z, wert = zw.auswerten(lam0)
                    U.append(N.unroll(self.W, F, u0, x, z, N.hrel_skaliert(wert, lam0, x, th)))
        aus = {}
        for s, u, sk in zip(ss, U, sks):
            u = np.asarray(u, float)
            self.gekappt += int(np.any(np.abs(u) > self.u_max))
            lam = islog(np.clip(u, -self.u_max, self.u_max)) / sk
            self.vorschlaege += 1
            aus[s] = dict(s=s, pi=-lam, pi_exakt=-lam, h=None, milps=0, zeit=0.0, grund=self.art)
        self.zeit += time.time() - t0
        return aus


def lauf_nlrb(ordner: Path, a: dict) -> dict:
    """Ein NLrb-Lauf mit Netz-Vorschlag (für `gesamtzeit.lauf`, Arm `reih_zent_b0.05_netz_<art>`)."""
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.daten import laden
    inst = laden(a["instanz"])
    k = KonfigR(**a["konfig"])
    assert k.vorschlag_uhr and k.orakel_sigma == 0.0
    v = NetzVorschlag(inst, a["netz_art"], SSLP / a["modell"], SSLP / a["start_modell"] if a.get("start_modell") else None)
    v.einhaengen()
    t0 = time.time()
    erg = reihung_lag(inst, k, v, ausgabe=ordner / "ergebnis")
    info = dict(aufrufe=v.aufrufe, vorschlaege=v.vorschlaege, gekappt=v.gekappt, zeit_vorschlag=v.zeit,
                durchlaeufe=v.runde)
    (ordner / "vorschlag.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"Netz-Vorschlag ({a['netz_art']}): {v.vorschlaege} Vorschläge in {v.aufrufe} Aufrufen, {v.zeit:.1f} s "
          f"(auf der Wirtsuhr), gekappt {v.gekappt}", flush=True)
    print(f"fertig: LB {erg['lb']}, Iterationen {erg['runden']}, Abbruch {erg['abbruch']}, Zeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)
    return erg
