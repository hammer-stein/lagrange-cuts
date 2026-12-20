"""BDD3 für FMCND: Wurzelphasen LP -> SB -> LAGRANGE, E1 (Prop. 3), E2-Pool (τ = 3), Branch-and-Cut.

Paper §4–5 (Rahmaniani et al. 2020), Abläufe wie das SNIP-Paket (`../../SNIP/bdd3_snip`):
- Äußere Iteration: Master-LP, Anker y^k, alle Szenarien, je Szenario stärkster zertifizierter Cut am Anker,
  verletzte einfügen. Ist das Kopie-LP bei y^k unzulässig: nur klassischer Zulässigkeits-Cut (§6.1.1).
- Phasenende nach 3 Iterationen ohne LB-Verbesserung oder ohne verletzte Cuts.
- BD, BDD1, BDD3 sind Präfixe derselben Phasenfolge.
- LB nur aus dem dualen Zertifikat des Masters; UB nur aus vollständig bewerteten binären Vektoren.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .daten import Instanz
from .modell import Cut, Master, Szenariomodell, bester, eps_cut, eps_val, loese_lp, loese_orakel, umgebung
from .suche import lokale_suche

PHASEN = {"BD": ["LP"], "BDD1": ["LP", "SB"], "BDD3": ["LP", "SB", "LAGRANGE"]}
VARIANTE_JE_PHASE = {"LP": "BD", "SB": "BDD1", "LAGRANGE": "BDD3"}


@dataclass
class Konfig:
    variante: str = "BDD3"
    delta0: float = 1e-2
    kappa: int = 10
    gamma: float = 1e-3
    stagnation: int = 3
    mip_gap: float = 0.005
    e1: bool = True
    e1_eps: float = 1e-2
    e1_upsilon: float = 1e2
    e2: bool = True
    tau: int = 3
    zeit_wurzel: float = 3600.0
    zeit_gesamt: float = 3600.0
    ziel_gap: float = 0.01
    max_iterationen: int = 0
    seed: int = 0
    speicher_gb: float = 8.0      # Gurobi SoftMemLimit im Baum (WS08-Paket)


def gap(lb: float, ub: float) -> float:
    if not (math.isfinite(lb) and math.isfinite(ub)) or ub <= 0:
        return math.inf
    if lb > ub + eps_val(lb, ub):
        raise RuntimeError(f"LB {lb!r} > UB {ub!r}")
    return max(0.0, ub - lb) / ub


def lb_verbessert(alt: float, neu: float) -> bool:
    if not math.isfinite(alt):
        return math.isfinite(neu)
    return neu - alt > 1e-9 + 1e-8 * abs(alt)


def _json(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    raise TypeError(type(o))


class BDD3:
    def __init__(self, inst: Instanz, cfg: Konfig, ordner: Path | None = None):
        self.inst, self.cfg, self.ordner = inst, cfg, ordner
        self.f = None
        if ordner is not None:
            ordner.mkdir(parents=True, exist_ok=True)
            self.f = open(ordner / "iterationen.jsonl", "a")
        self.env = umgebung()
        self.lp = Szenariomodell(inst, self.env, "lp", cfg.seed)
        self.feas = Szenariomodell(inst, self.env, "feas", cfg.seed)
        self.orakel = Szenariomodell(inst, self.env, "orakel", cfg.seed)
        self.master = Master(inst, self.env, seed=cfg.seed)
        self.LB, self.UB, self.y_ub = -math.inf, math.inf, None
        self.pool: dict[bytes, int] = {}
        self.bewertet: set[bytes] = set()
        self.zaehler = {"lp": 0, "feas_cuts": 0, "milp": 0, "master": 0, "pool_bewertungen": 0,
                        "e1_fixiert": 0, "cert_abw_max": 0.0}
        self.varianten: dict = {}
        self.t0 = time.time()

    def ereignis(self, art: str, **d) -> None:
        if self.f is not None:
            self.f.write(json.dumps({"art": art, **d}, default=_json) + "\n")
            self.f.flush()

    def vergangen(self) -> float:
        return time.time() - self.t0

    def rest_wurzel(self) -> float:
        return min(self.cfg.zeit_wurzel, self.cfg.zeit_gesamt) - self.vergangen()

    # -- UB -----------------------------------------------------------------
    def bewerte(self, yb: np.ndarray, quelle: str) -> float | None:
        inst = self.inst
        ub = float(inst.fixkosten @ yb)
        for s in range(inst.S):
            r = loese_lp(self.lp, self.feas, s, yb, 600.0)
            self.zaehler["lp"] += 1
            if not r.zulaessig or r.wert is None:
                return None
            ub += inst.p[s] * r.wert
        self.zaehler["pool_bewertungen"] += 1
        besser = ub < self.UB
        if besser:
            self.UB, self.y_ub = ub, yb.copy()
        self.ereignis("ub", quelle=quelle, ub=ub, besser=besser, t=self.vergangen())
        return ub

    def _pool_zaehlen(self, orakel: list) -> None:
        for o in orakel:
            if o.punkt_ok:
                k = o.z.astype(np.int8).tobytes()
                self.pool[k] = self.pool.get(k, 0) + 1

    def _pool_bearbeiten(self) -> int:
        eingefuegt = 0
        for k, n in list(self.pool.items()):
            if n < self.cfg.tau or k in self.bewertet or self.rest_wurzel() <= 0:
                continue
            self.bewertet.add(k)
            yb = np.frombuffer(k, dtype=np.int8).astype(float)
            alt = self.UB
            ub = self.bewerte(yb, "pool")
            if ub is not None and ub < alt:
                for s in range(self.inst.S):
                    c = loese_lp(self.lp, self.feas, s, yb, 600.0).cut(yb)
                    if c is not None:
                        self.master.fuege_ein(c)
                        eingefuegt += 1
        return eingefuegt

    def loese_master(self) -> dict:
        m = self.master.loese(max(self.rest_wurzel(), 60.0))
        self.zaehler["master"] += 1
        if "lb" not in m:
            raise RuntimeError(f"Master nicht optimal: {m['status']}")
        if abs(m["lb"] - m["obj"]) > eps_val(m["lb"], m["obj"]) + 1e-6 * abs(m["obj"]):
            self.ereignis("master_zertifikat_abweichung", lb=m["lb"], obj=m["obj"])
        self.LB = max(self.LB, m["lb"])
        return m

    # -- eine äußere Iteration ------------------------------------------------
    def durchlauf(self, phase: str, y: np.ndarray, theta: np.ndarray, it: int) -> tuple[list[Cut], bool]:
        inst, cfg = self.inst, self.cfg
        neue, zeit_aus = [], False
        st = {"klassisch": 0, "feas": 0, "enden": {}}
        for s in range(inst.S):
            if self.rest_wurzel() <= 0:
                zeit_aus = True
                break
            lp = loese_lp(self.lp, self.feas, s, y, self.rest_wurzel())
            self.zaehler["lp"] += 1
            if lp.L is None and lp.status not in ("unzulaessig",):
                if "time_limit" in lp.status:
                    zeit_aus = True
                    break
                raise RuntimeError(f"LP Szenario {s}: {lp.status}")
            self.zaehler["cert_abw_max"] = max(self.zaehler["cert_abw_max"], lp.abweichung)
            klassisch = lp.cut(y)
            if not lp.zulaessig:
                st["feas"] += 1
                self.zaehler["feas_cuts"] += klassisch is not None
                if klassisch is not None and klassisch.wert(y) > eps_cut(klassisch.wert(y), 0.0):
                    neue.append(klassisch)
                continue
            if phase == "LP":
                best = klassisch
            elif phase == "SB":
                o = loese_orakel(self.orakel, s, lp.lam, self.rest_wurzel(), cfg.mip_gap)
                self.zaehler["milp"] += 1
                self._pool_zaehlen([o])
                best = bester([klassisch, o.cut("SB", y)])
            else:
                fix = ()
                if cfg.e1:
                    fix = tuple(int(a) for a in np.flatnonzero((y >= 1 - cfg.e1_eps) & (lp.lam >= cfg.e1_upsilon)))
                    self.zaehler["e1_fixiert"] += len(fix)
                erg = lokale_suche(self.env, self.orakel, s, y, lp.lam, klassisch, self.rest_wurzel, cfg, fix)
                self.zaehler["milp"] += len(erg.orakel)
                self._pool_zaehlen(erg.orakel)
                best = erg.best
                st["enden"][erg.ende] = st["enden"].get(erg.ende, 0) + 1
            st["klassisch"] += best is klassisch
            if best is not None:
                a, b = best.wert(y), float(theta[s])
                if a - b > eps_cut(a, b):
                    neue.append(best)
        self.ereignis("durchlauf", phase=phase, it=it, t=self.vergangen(), verletzt=len(neue), **st)
        return neue, zeit_aus

    def wurzel(self) -> str:
        cfg = self.cfg
        m = self.loese_master()
        ende = "abgeschlossen"
        for phase in PHASEN[cfg.variante]:
            stag, it, grund = 0, 0, ""
            while True:
                if math.isfinite(self.UB) and gap(self.LB, self.UB) <= cfg.ziel_gap:
                    ende = grund = "gap_erreicht"
                    break
                if self.rest_wurzel() <= 0:
                    ende = grund = "zeit"
                    break
                if cfg.max_iterationen and it >= cfg.max_iterationen:
                    grund = "max_iterationen"
                    break
                y = m["y"].copy()
                yb = np.round(y)
                if np.max(np.abs(y - yb)) <= 1e-6:
                    y = yb
                    k = yb.astype(np.int8).tobytes()
                    if k not in self.bewertet:
                        self.bewertet.add(k)
                        self.bewerte(yb, "master")
                self.ereignis("anker", phase=phase, it=it, lb=self.LB, ub=self.UB, t=self.vergangen(),
                              gebrochen=int(np.sum((y > 1e-6) & (y < 1 - 1e-6))))
                neue, zeit_aus = self.durchlauf(phase, y, m["theta"], it)
                for c in neue:
                    self.master.fuege_ein(c)
                n_pool = self._pool_bearbeiten() if cfg.e2 and phase != "LP" else 0
                it += 1
                if not neue and not n_pool:
                    ende, grund = ("zeit", "zeit") if zeit_aus else (ende, "keine_cuts")
                    break
                lb_alt = self.LB
                m = self.loese_master()
                # Iterationen mit Zulässigkeits-Cuts zählen nicht als Stagnation (sie können die LB nicht heben;
                # sonst endet BD auf r04.5 nach 5 Iterationen weit unter der LP-Schranke). Lesart, nicht im Paper.
                feas = any(c.zulaessigkeit for c in neue)
                stag = 0 if (lb_verbessert(lb_alt, self.LB) or feas) else stag + 1
                if zeit_aus:
                    ende = grund = "zeit"
                    break
                if stag >= cfg.stagnation:
                    grund = "stagnation"
                    break
            self.varianten[VARIANTE_JE_PHASE[phase]] = {"LB": self.LB, "UB": self.UB, "zeit": self.vergangen(),
                                                        "iterationen": it, "ende": ende, "grund": grund}
            self.varianten[VARIANTE_JE_PHASE[phase]]["n_cuts"] = len(self.master.cuts)
            self.ereignis("phasenende", phase=phase, lb=self.LB, ub=self.UB, t=self.vergangen(), grund=grund)
            if ende in ("zeit", "gap_erreicht"):
                break
        letzte = None
        for v in ("BD", "BDD1", "BDD3"):
            if v in self.varianten:
                letzte = self.varianten[v]
            elif letzte is not None and PHASEN[v] == PHASEN[cfg.variante][:len(PHASEN[v])]:
                self.varianten[v] = dict(letzte, uebernommen=True)
        return ende

    # -- Branch-and-Cut: Benders-Cuts an neuen Incumbents ------------------
    def baum(self) -> dict:
        inst, cfg = self.inst, self.cfg
        rest = cfg.zeit_gesamt - self.vergangen()
        if rest <= 0:
            return {"status": "keine_zeit"}
        mb = Master(inst, self.env, binaer=True, seed=cfg.seed)
        for c in self.master.cuts:
            mb.fuege_ein(c)
        md = mb.md
        md.Params.LazyConstraints = 1
        md.Params.MIPGap = cfg.ziel_gap
        md.Params.TimeLimit = rest
        md.Params.SoftMemLimit = cfg.speicher_gb
        if self.y_ub is not None:
            for v, w in zip(mb.y, self.y_ub):
                v.Start = float(w)
        ich = self
        fehlendes_zertifikat = []

        def cb(model, wo):
            if wo != GRB.Callback.MIPSOL:
                return
            y = np.round(np.asarray(model.cbGetSolution(mb.y), float))
            th = np.asarray(model.cbGetSolution(mb.theta), float)
            ub, zulaessig = float(inst.fixkosten @ y), True
            for s in range(inst.S):
                r = loese_lp(ich.lp, ich.feas, s, y, 600.0)
                c = r.cut(y)
                if c is None:
                    fehlendes_zertifikat.append(s)
                    model.terminate()
                    return
                if not r.zulaessig:
                    zulaessig = False
                    model.cbLazy(mb.ausdruck(c) >= c.L)
                    continue
                ub += inst.p[s] * r.wert
                a, b = c.wert(y), th[s]
                if a - b > eps_cut(a, b):
                    model.cbLazy(mb.ausdruck(c) >= c.L)
            if zulaessig and ub < ich.UB:
                ich.UB, ich.y_ub = ub, y.copy()

        md.optimize(cb)
        if fehlendes_zertifikat:
            md.dispose()
            raise RuntimeError(f"B&C ohne Rekurszertifikat in Szenario {fehlendes_zertifikat[0]}")
        self.LB = max(self.LB, float(md.ObjBound))
        out = {"status": md.Status, "knoten": md.NodeCount, "lb": self.LB, "ub": self.UB, "zeit": self.vergangen()}
        md.dispose()
        return out

    def laufe(self) -> dict:
        cfg, inst = self.cfg, self.inst
        self.ereignis("start", instanz=inst.name, konfig=asdict(cfg))
        self.bewerte(np.ones(inst.A), "alle_offen")
        ende = self.wurzel()
        out = {"instanz": inst.name, "konfig": asdict(cfg), "ende_wurzel": ende,
               "wurzel": {"LB": self.LB, "UB": self.UB, "zeit": self.vergangen()},
               "varianten": self.varianten, "zaehler": self.zaehler}
        if cfg.zeit_gesamt > cfg.zeit_wurzel and ende != "gap_erreicht":
            out["baum"] = self.baum()
        out["ende"] = {"LB": self.LB, "UB": self.UB, "zeit": self.vergangen(),
                       "gap": gap(self.LB, self.UB) if math.isfinite(self.UB) else None}
        if self.ordner is not None:
            (self.ordner / "zusammenfassung.json").write_text(json.dumps(out, indent=1, default=_json))
            self.f.close()
        return out
