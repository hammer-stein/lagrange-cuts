"""SMRCSP als Problemklasse im Originalcode von Chen & Luedtke (`master.StochIPinst`).

Aufbau wie `sslpMaster.SSLPinst` und `snipMaster.SNIPinst`; der Originalcode bleibt unverändert, diese Klasse liefert
nur die problemabhängigen Teile:
- erste Stufe = (x_jt, z_tk), Nfv = |x| + |z|; x zuerst, dann z (Reihenfolge wie Variablenliste);
- `scensub[s]`: Kopie der ersten Stufe mit ihren Nebenbedingungen (Zuordnung, Kapazität in 1..T0) und Rekurs von s,
  Kopplung über x in den Kapazitätszeilen t ∈ T0+1..T+T0 (Lagrange-Unterproblem);
- `scenrc[s]`: Rekurs bei festem x, x geht in die rechte Seite (exaktes Q_s und Benders-LP);
- `BendersBnC`: wie SSLP (Integer-L-Shaped + Benders im Lazy-Callback), mit Q_s-Untergrenze aus der Instanz;
  L-Shaped-Cut nur über x (Q_s hängt nicht von z ab). Zusätzlich Knotenzahl in der Ergebniszeile.

Daten in float64 (nicht float32 wie im SSLP-Leser); damit rechnet das Original auch unter NumPy 2 in float64
(vgl. [K3] in BDD3/SSLP/README.md).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[2] / "SSLP" / "daten" / "chen_luedtke"
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))

import numpy as np  # noqa: E402
from gurobipy import GRB, Model, quicksum  # noqa: E402

import master  # noqa: E402  (Originalcode C&L)

from .daten import Instanz  # noqa: E402


class _ZeitlimitOhneLoesung(Exception):
    """Szenario-Unterproblem endete am Zeitlimit ohne zulässige Lösung (SolCount == 0)."""


class SMRCSPinst(master.StochIPinst):
    def __init__(self, pfad: str | Path):
        self.inst = Instanz.laden(Path(pfad))
        self.name = self.inst.name
        self.instance = self.inst.name
        self.PrimalMaster = Model("Master")
        self.theta = {}
        self.x = {}
        self.cutlist = {}
        self.coeflist = {}
        self.thetaCutList = {}
        self.Ncuts = 0
        self.Nsubs = 0
        self.scensub = {}
        self.scenrc = {}

    # ---------------------------------------------------------------------------------------------------------------
    def readData(self):
        I = self.inst
        self.xidx = I.x_index()
        self.zidx = I.z_index()
        self.yidx = I.y_index()
        self.uidx = I.u_index()
        self.nx = len(self.xidx)
        self.Nfv = self.nx + len(self.zidx)
        self.Nscen = I.N
        self.cVec = np.array([I.kosten_x(j, t) for (j, t) in self.xidx] + [float(I.b[k]) for (t, k) in self.zidx])
        self.pVec = np.full(self.Nscen, 1.0 / self.Nscen)
        self.rcCost = np.array([I.kosten_y(b, t) for (b, t) in self.yidx] + [float(I.b[k]) for (t, k) in self.uidx])
        self.xpos = {jt: i for i, jt in enumerate(self.xidx)}
        self.zpos = {tk: self.nx + i for i, tk in enumerate(self.zidx)}
        # Kapazitätszeilen der zweiten Stufe: (t, k) -> {Index i in x: Koeffizient r_jk}
        self.koppel = {}
        for t in range(I.T0 + 1, I.T + I.T0 + 1):
            for k in range(I.K):
                d = {}
                for j in range(I.nJ):
                    for tau in I.S(j, t):
                        d[self.xpos[(j, tau)]] = d.get(self.xpos[(j, tau)], 0.0) + float(I.r[j][k])
                self.koppel[t, k] = d
        for s in range(self.Nscen):
            self.cutlist[s] = []
            self.coeflist[s] = []
            self.thetaCutList[s] = []
        self.Initialize()

    def _erste_stufe(self, m, xv):
        """Nebenbedingungen der ersten Stufe auf den Variablen xv (Liste der Länge Nfv)."""
        I = self.inst
        for j in range(I.nJ):
            m.addConstr(quicksum(xv[self.xpos[(j, t)]] for t in I.fenster(j)) == 1)
        for t in range(1, I.T0 + 1):
            for k in range(I.K):
                m.addConstr(quicksum(float(I.r[j][k]) * xv[self.xpos[(j, tau)]] for j in range(I.nJ) for tau in I.S(j, t))
                            - I.M * xv[self.zpos[(t, k)]] <= float(I.R[k]))

    def _rekurs(self, m, s, xv=None):
        """Variablen und Zeilen der zweiten Stufe von Szenario s; xv=None: x in der rechten Seite (Name cap_t_k)."""
        I = self.inst
        y = [m.addVar(vtype=GRB.BINARY, obj=self.rcCost[i], name=f"y{i}") for i in range(len(self.yidx))]
        u = [m.addVar(vtype=GRB.BINARY, obj=self.rcCost[len(self.yidx) + i], name=f"u{i}") for i in range(len(self.uidx))]
        ypos = {bt: i for i, bt in enumerate(self.yidx)}
        upos = {tk: i for i, tk in enumerate(self.uidx)}
        for b in range(I.nB):
            m.addConstr(quicksum(y[ypos[(b, t)]] for t in I.fensterB(b)) == float(I.a[s][b]))
        for t in range(I.T0 + 1, I.T + I.T0 + 1):
            for k in range(I.K):
                last = quicksum(float(I.rB[b][k]) * y[ypos[(b, tau)]] for b in range(I.nB) for tau in I.SB(b, t))
                if xv is None:
                    m.addConstr(last - I.M * u[upos[(t, k)]] <= float(I.R[k]), name=f"cap_{t}_{k}")
                else:
                    m.addConstr(last - I.M * u[upos[(t, k)]]
                                + quicksum(c * xv[i] for i, c in self.koppel[t, k].items()) <= float(I.R[k]))
        return y + u

    def Initialize(self):
        t0 = time.time()
        for s in range(self.Nscen):
            m = Model()
            m.setParam("OutputFlag", False)
            m.modelSense = GRB.MINIMIZE
            xs = [m.addVar(vtype=GRB.BINARY, obj=self.cVec[i], name=f"x{i}") for i in range(self.Nfv)]
            self._erste_stufe(m, xs)
            self.__dict__.setdefault("_rvars", {})[s] = self._rekurs(m, s, xv=xs)
            m.update()
            self.scensub[s] = m
        print("Build scenario subproblems: " + str(time.time() - t0))
        t0 = time.time()
        for s in range(self.Nscen):
            m = Model()
            m.setParam("OutputFlag", False)
            m.modelSense = GRB.MINIMIZE
            self._rekurs(m, s, xv=None)
            m.update()
            self.scenrc[s] = m
        print("Build recourse subproblems: " + str(time.time() - t0))

    def FreeMemory(self):
        for s in range(self.Nscen):
            del self.scensub[s]
            del self.scenrc[s]
        del self.PrimalMaster

    # ---------------------------------------------------------------------------------------------------------------
    def BuildPrimal(self):
        for s in range(self.Nscen):
            self.theta[s] = self.PrimalMaster.addVar(lb=-GRB.INFINITY)
        for i in range(self.Nfv):
            self.x[i] = self.PrimalMaster.addVar(lb=0.0, ub=1.0)
        self._erste_stufe(self.PrimalMaster, [self.x[i] for i in range(self.Nfv)])
        self.PrimalMaster.setObjective(quicksum(self.pVec[s] * self.theta[s] for s in range(self.Nscen))
                                       + quicksum(self.cVec[j] * self.x[j] for j in range(self.Nfv)))
        self.PrimalMaster.setParam("OutputFlag", False)
        self.PrimalMaster.modelSense = GRB.MINIMIZE
        self.PrimalMaster.update()
        self.addBenders(init=True)

    def _rhs_setzen(self, m, x_input):
        I = self.inst
        for t in range(I.T0 + 1, I.T + I.T0 + 1):
            for k in range(I.K):
                m.getConstrByName(f"cap_{t}_{k}").RHS = float(I.R[k]) - sum(c * x_input[i] for i, c in self.koppel[t, k].items())

    def SolveBendersSub(self, scen_id, x_input):
        sub = self.scenrc[scen_id].relax()
        self._rhs_setzen(sub, x_input)
        sub.update()
        sub.optimize()
        I = self.inst
        subg = {i: 0.0 for i in range(self.Nfv)}
        for t in range(I.T0 + 1, I.T + I.T0 + 1):
            for k in range(I.K):
                pi = sub.getConstrByName(f"cap_{t}_{k}").pi
                for i, c in self.koppel[t, k].items():
                    subg[i] -= c * pi        # rechte Seite R - Σ c x  =>  dQ/dx_i = -c·π
        const = sub.objval - sum(subg[j] * x_input[j] for j in range(self.Nfv))
        return sub.objval, const, subg

    def SolveScenSub(self, scen_id, objCoef, regCoefy, tlimit, MIPgap="nan"):
        m = self.scensub[scen_id]
        m.params.TimeLimit = max(float(tlimit), 0.0)
        if MIPgap != "nan":
            m.params.MIPGap = MIPgap
        for j in range(self.Nfv):
            m.getVarByName("x" + str(j)).obj = objCoef[j]
        rv = self._rvars[scen_id]
        for i, v in enumerate(rv):
            v.obj = regCoefy * self.rcCost[i]
        m.update()
        m.optimize()
        if m.status != 2:
            print("IP Status: " + str(m.status))
        if m.SolCount == 0:
            if m.status == GRB.TIME_LIMIT:
                raise _ZeitlimitOhneLoesung(f"scensub[{scen_id}] am Zeitlimit ({tlimit:.2f} s) ohne Lösung")
            raise RuntimeError(f"scensub[{scen_id}] ohne Lösung (Status {m.status})")
        ObjReturn = m.objval
        BestBound = m.ObjBound
        x_value = {j: m.getVarByName("x" + str(j)).x for j in range(self.Nfv)}
        yObjV = float(sum(self.rcCost[i] * v.x for i, v in enumerate(rv)))
        self.Nsubs += 1
        SubOpt = []
        for k in range(m.SolCount - 1):
            m.setParam("SolutionNumber", k + 1)
            Xn = m.Xn
            soln = {j: Xn[j] for j in range(self.Nfv)}
            soln[self.Nfv] = float(sum(self.rcCost[i] * Xn[self.Nfv + i] for i in range(len(rv))))
            SubOpt.append(soln)
        if regCoefy < 1e-4:
            yObjV = self.SolveRecourse(scen_id, x_value)
            ObjReturn = sum(objCoef[j] * x_value[j] for j in range(self.Nfv)) + regCoefy * yObjV
        return (ObjReturn, x_value, yObjV, SubOpt, BestBound)

    def SolveRecourse(self, scen_id, x_input):
        m = self.scenrc[scen_id]
        self._rhs_setzen(m, x_input)
        m.update()
        m.optimize()
        if m.status != 2:
            print("IP Status: " + str(m.status))
        return m.objval

    # ---------------------------------------------------------------------------------------------------------------
    def BendersBnC(self, timeLimit=60 * 60, tol=1e-6, cutTime=0, methodName="BnC"):
        t0 = time.time()
        stat = {"tBenders": 0.0, "tRecourse": 0.0, "MIPSOLcount": 0}
        ScenLB = {s: self.inst.rekurs_untergrenze(s) for s in range(self.Nscen)}
        for i in range(self.Nfv):
            self.x[i].vtype = GRB.BINARY
        self.PrimalMaster.setParam("OutputFlag", True)
        self.PrimalMaster.Params.LogFile = "Results/" + str(self.name) + "_" + methodName + ".log"
        self.PrimalMaster.update()

        def cb(model, where):
            if where == GRB.Callback.MIPSOL:
                stat["MIPSOLcount"] += 1
                x_value = {}
                J1, J0 = [], []
                for i in range(self.Nfv):
                    x_value[i] = 1.0 if model.cbGetSolution(self.x[i]) > 0.5 else 0.0
                    if i < self.nx:
                        (J1 if x_value[i] > 0.5 else J0).append(i)
                theta_value = {s: model.cbGetSolution(self.theta[s]) for s in range(self.Nscen)}
                for s in range(self.Nscen):
                    ts = time.time()
                    ObjV = self.SolveRecourse(scen_id=s, x_input=x_value)
                    stat["tRecourse"] += time.time() - ts
                    if theta_value[s] < ObjV - tol * (abs(theta_value[s]) + 1):
                        model.cbLazy(self.theta[s] >= ObjV - (ObjV - ScenLB[s]) * (quicksum((1 - self.x[j]) for j in J1)
                                                                                   + quicksum(self.x[j] for j in J0)))
                    ts = time.time()
                    ObjV, const, subg = self.SolveBendersSub(scen_id=s, x_input=x_value)
                    stat["tBenders"] += time.time() - ts
                    if theta_value[s] < ObjV - tol * (abs(theta_value[s]) + 1):
                        model.cbLazy(self.theta[s] >= const + quicksum(subg[i] * self.x[i] for i in range(self.Nfv)))

        self.PrimalMaster.Params.Heuristics = 0.0
        self.PrimalMaster.Params.lazyConstraints = 1
        self.PrimalMaster.Params.timeLimit = max(timeLimit - (time.time() - t0), 1.0)
        print("Time_Limit: " + str(timeLimit - (time.time() - t0)))
        self.PrimalMaster.optimize(cb)
        obj = self.PrimalMaster.objval if self.PrimalMaster.SolCount > 0 else float("inf")
        print("Optimal Value: " + str(obj) + ", time: " + str(time.time() - t0))
        wrtStr = ("ObjVal: " + str(obj) + "\tObjBnd: " + str(self.PrimalMaster.ObjBound) + "\tBnCTime: " + str(time.time() - t0)
                  + "\tNo. of MIP solns: " + str(stat["MIPSOLcount"]) + "\tBendersTime: " + str(stat["tBenders"])
                  + "\tRecourseTime: " + str(stat["tRecourse"]) + "\tTotalTime: " + str(cutTime + time.time() - t0)
                  + "\tNodes: " + str(self.PrimalMaster.NodeCount) + "\n")
        with open("Results/" + str(self.name) + "_" + methodName + ".txt", "a") as f:
            f.write(wrtStr)


def lauf(pfad, method, BendersMethod="level", pi0Coefficient=1.0, tolerance=1e-6, gapTolCoef=5e-1, maxNum=10,
         newn=True, mip=True, pplus=False, LevelParam=0.01, ifBnC=False, tTotalLimit=60 * 60, earlyTmn=False):
    """Wie runTest.RunSslp, für SMRCSP (method 1 = Benders, 4 = RstrMIP; ifBnC: danach Branch-and-Cut)."""
    ss = SMRCSPinst(pfad)
    ss.readData()
    ss.BuildPrimal()
    t0 = time.time()
    if method == 1:
        ss.addBenders(method=BendersMethod, timeLimit=tTotalLimit, store=True, ifBnC=ifBnC)
    elif method == 4:
        try:
            ss.IterRstrLag(BDmethod=BendersMethod, pi0Coef=pi0Coefficient, tol=tolerance, gapTol=gapTolCoef,
                           timeLimit=tTotalLimit, maxNcuts=maxNum, newn=newn, mip=mip, poolplus=pplus,
                           LevelParam=LevelParam, earlyTmn=earlyTmn)
        except _ZeitlimitOhneLoesung as exc:
            # Alle bis hierher dem PrimalMaster hinzugefügten Cuts sind gültige Zertifikate; Restbudget ist aufgebraucht.
            print(f"IterRstrLag am Zeitlimit beendet ({exc}); weiter mit aktuellem Master.")
        except UnboundLocalError as exc:
            # Bekannter Log-Fehler im unveränderten C&L-Original (master.py:777), falls ScenSet in Runde 1 leer ist.
            if "MaxSize" not in str(exc):
                raise
            print("IterRstrLag: ScenSet in Runde 1 leer (C&L-Logzeile MaxSize übersprungen).")
    else:
        raise ValueError(method)
    if ifBnC:
        tCut = time.time() - t0
        ss.BendersBnC(timeLimit=tTotalLimit - tCut, cutTime=tCut, methodName="BendersBnC" if method == 1 else "BnC")
    ss.FreeMemory()
