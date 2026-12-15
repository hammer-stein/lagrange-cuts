"""Schranken und Schnittebenen für die unnormierte Lagrange-Cuthöhe in SSLP."""
from __future__ import annotations

import gurobipy as gp
import numpy as np
from gurobipy import GRB

EPS = (0.0, 0.001, 0.01, 0.05)
EPS_EXAKT = (0.0, 0.01)
MAX_SCHRITTE = 1000


def toleranz(h: float) -> float:
    return max(1e-6, 1e-8 * abs(h))


def niveau(h: float, eps: float) -> float:
    return h - eps * max(abs(h), 1.0)


class WiderspruechlicheHoehenschranken(RuntimeError):
    def __init__(self, unten, oben, punkt):
        super().__init__(f"Widersprüchliche Höhenschranken {unten} und {oben}")
        self.unten = unten
        self.punkt = punkt


class Hoehenschrittlimit(RuntimeError):
    def __init__(self, unten, oben, punkt, stabil):
        super().__init__(f"Höhenzertifikat: Schrittlimit erreicht bei [{unten}, {oben}]")
        self.punkt = punkt
        self.stabil = stabil


class Schnitte:
    """Q-Werte zulässiger Kopien z geben obere Ebenen t ≤ Q(z) − θ + (x−z)ᵀλ.

    Je binärer Kopie genügt der kleinste bekannte Rekurswert. Alle Ebenen bleiben
    gültig, auch wenn der Rekurswert nur von einer zulässigen Lösung stammt.
    """

    def __init__(self, x, theta: float, zeilen):
        self.x, self.theta = np.asarray(x, float), theta
        if not np.all(np.isfinite(self.x)) or np.any((self.x < -1e-8) | (self.x > 1 + 1e-8)):
            raise ValueError(f"Anker außerhalb des Würfels: {self.x}")
        self.x = np.clip(self.x, 0, 1)
        rand = np.abs(self.x - np.rint(self.x)) <= 1e-9
        self.x[rand] = np.rint(self.x[rand])
        self.werte = {}
        for z, q in zip(zeilen[:, :-1], zeilen[:, -1]):
            self.dazu(z, q)

    def dazu(self, z, q: float) -> bool:
        kopie = tuple(int(v) for v in np.rint(z))
        if q >= self.werte.get(kopie, np.inf):
            return False
        self.werte[kopie] = float(q)
        return True

    def zeilen(self) -> np.ndarray:
        return np.asarray([(*z, q) for z, q in self.werte.items()]).reshape(-1, len(self.x) + 1)

    def ebene(self, z, q, lam, anker=None):
        anker = self.x if anker is None else anker
        return q - self.theta + gp.LinExpr((anker - z).tolist(), lam)

    def lp(self, env, anker=None):
        md = gp.Model(env=env)
        md.Params.FeasibilityTol = 1e-9
        md.Params.OptimalityTol = 1e-9
        md.Params.DualReductions = 0
        md.Params.InfUnbdInfo = 1
        md.Params.Method = 1
        lam = md.addVars(len(self.x), lb=-GRB.INFINITY).values()
        lam = list(lam)
        t = md.addVar(lb=-GRB.INFINITY)
        for z, q in self.werte.items():
            md.addConstr(t <= self.ebene(z, q, lam, anker))
        return md, lam, t

    def pruefe(self, sz, lam: np.ndarray, zeitlimit: float):
        e = sz.lagrange(-lam, 1.0, zeitlimit)
        shift = float(lam @ self.x) - self.theta
        return float(e.schranke + shift), float(e.wert + shift), e

    def trenne(self, md, lam, t, e, anker=None) -> bool:
        neu = False
        for z, q in [(e.x, e.yobj), *e.pool]:
            if self.dazu(z, q):
                md.addConstr(t <= self.ebene(np.rint(z), q, lam, anker))
                neu = True
        return neu

    def strahl_schnitt(self, md, lam, t, sz, anker=None, feste=None) -> bool:
        """Die Kopie, die den Rezessionsstrahl am stärksten verletzt, ist komponentenweise bekannt."""
        d = np.asarray(md.getAttr("UnbdRay", lam), float)
        z = (d > 0).astype(float)
        if feste is not None:
            z[feste] = self.x[feste]
        # Jede binäre Kopie ist dank Überlauf zulässig. Eine genaue Rekurslösung
        # liefert eine engere Ebene als eine beliebige zulässige Zuordnung.
        q = sz.rekurs_exakt(z)
        if not self.dazu(z, q):
            return False
        md.addConstr(t <= self.ebene(z, q, lam, anker))
        return True

    def optimum(self, env, sz, start, zeitlimit: float):
        """Beidseitiges Zertifikat für h*; λ erreicht die untere Schranke."""
        try:
            return self._optimum_mit_ersatz_lp(env, sz, start, zeitlimit)
        except Hoehenschrittlimit as fehler:
            feste = (self.x == 0) | (self.x == 1)
            if feste.any():
                print(f"{fehler}. Höhenproblem auf der Ankerfläche neu lösen "
                      f"({np.count_nonzero(~feste)} freie Koordinaten).", flush=True)
                return self._optimum_auf_flaeche(env, sz, fehler.punkt, zeitlimit, feste)
            if fehler.stabil:
                raise
            print(f"{fehler}. Höhen-LP mit ganzzahligen Ebenenkoeffizienten neu lösen.", flush=True)
            return self._optimum(env, sz, fehler.punkt, zeitlimit, stabil=True)

    def _optimum_mit_ersatz_lp(self, env, sz, start, zeitlimit):
        try:
            return self._optimum(env, sz, start, zeitlimit)
        except WiderspruechlicheHoehenschranken as fehler:
            print(f"{fehler}. Höhen-LP mit ganzzahligen Ebenenkoeffizienten neu lösen.", flush=True)
            # Historische Rekurswerte stammen aus Solves mit den damaligen
            # Toleranzen. Prüfe jede Ebene, die den MILP-Zeugen unterschreitet.
            grenze = fehler.unten - toleranz(fehler.unten)
            for z, q in self.werte.items():
                if q - self.theta + (self.x - z) @ fehler.punkt < grenze:
                    self.werte[z] = sz.rekurs_exakt(np.asarray(z, float), zeitlimit)
            return self._optimum(env, sz, fehler.punkt, zeitlimit, stabil=True)

    def _optimum_auf_flaeche(self, env, sz, start, zeitlimit, feste):
        # Jede konvexe Darstellung von x verwendet an Randkoordinaten nur
        # Kopien mit z_j = x_j. Die optimale Höhe auf dieser Fläche bleibt h*.
        zeilen = self.zeilen()
        kopien = zeilen[:, :-1]
        auf_flaeche = np.all(kopien[:, feste] == self.x[feste], axis=1)
        schnitte = Schnitte(self.x, self.theta, zeilen[auf_flaeche])
        punkt = start.copy()
        punkt[feste] = 0.0
        variablen = [sz.lx[j] for j in np.flatnonzero(feste)]
        lb = sz.lagr.getAttr("LB", variablen)
        ub = sz.lagr.getAttr("UB", variablen)
        werte = self.x[feste].tolist()
        try:
            sz.lagr.setAttr("LB", variablen, werte)
            sz.lagr.setAttr("UB", variablen, werte)
            unten, oben, punkt = schnitte._optimum(env, sz, punkt, zeitlimit, stabil=True, feste=feste)
        finally:
            sz.lagr.setAttr("LB", variablen, lb)
            sz.lagr.setAttr("UB", variablen, ub)

        # Für Kopien außerhalb der Fläche zahlt jede abweichende Koordinate
        # mindestens den Aufschlag. Q_s und der freie lineare Term sind nach unten
        # beschränkt. So gilt die gefundene Höhe auch am vollen Szenario.
        frei = punkt[~feste]
        x_frei = self.x[~feste]
        linear_min = np.minimum(frei * x_frei, frei * (x_frei - 1)).sum()
        q_min = sz.inst.szenario_untergrenze(sz.s)
        aufschlag = max(0.0, unten + self.theta - q_min - linear_min) + 1.0
        punkt[feste] = aufschlag * (2 * self.x[feste] - 1)
        unten, _, e = self.pruefe(sz, punkt, zeitlimit)
        tol = toleranz(oben)
        if oben < unten - tol:
            raise WiderspruechlicheHoehenschranken(unten, oben, punkt)
        if oben - unten > tol:
            raise RuntimeError(f"Höhenzertifikat nach Prüfung im vollen Modell offen bei [{unten}, {oben}]")
        for z, q in schnitte.werte.items():
            self.dazu(z, q)
        for z, q in [(e.x, e.yobj), *e.pool]:
            self.dazu(z, q)
        return unten, max(unten, oben), punkt

    def _optimum(self, env, sz, start, zeitlimit, *, stabil=False, feste=None):
        best, _, e = self.pruefe(sz, start, zeitlimit)
        punkt = np.asarray(start, float).copy()
        # t bezeichnet die Höhe an der gerundeten Ecke. Der Korrekturterm
        # in der Zielfunktion verlegt die Auswertung zurück an den echten Anker.
        anker = np.rint(self.x) if stabil else self.x
        md, lam, t = self.lp(env, anker)
        try:
            if feste is not None:
                for j in np.flatnonzero(feste):
                    lam[j].LB = lam[j].UB = 0.0
            if stabil:
                md.Params.Method = 0
                md.Params.NumericFocus = 3
                md.Params.Quad = 1
                md.Params.Presolve = 0
            self.trenne(md, lam, t, e, anker)
            md.setObjective(t + gp.LinExpr((self.x - anker).tolist(), lam), GRB.MAXIMIZE)
            oben = float("inf")
            for _ in range(MAX_SCHRITTE):
                md.optimize()
                if md.Status == GRB.UNBOUNDED:
                    if not self.strahl_schnitt(md, lam, t, sz, anker, feste):
                        raise RuntimeError("Unbeschränkter Höhen-LP ohne neuen Schnitt")
                    continue
                if md.Status != GRB.OPTIMAL:
                    raise RuntimeError(f"Höhen-LP: Gurobi-Status {md.Status}")
                oben = float(md.ObjVal)
                tol = toleranz(oben)
                if oben < best - tol:
                    raise WiderspruechlicheHoehenschranken(best, oben, punkt)
                if oben - best <= tol:
                    return best, max(best, oben), punkt
                p = np.asarray(md.getAttr("X", lam))
                lo, _, e = self.pruefe(sz, p, zeitlimit)
                if lo > best:
                    best, punkt = lo, p
                if oben < best - tol:
                    raise WiderspruechlicheHoehenschranken(best, oben, punkt)
                if oben - best <= tol:
                    return best, max(best, oben), punkt
                if not self.trenne(md, lam, t, e, anker):
                    raise RuntimeError(f"Höhenzertifikat stagniert bei [{best}, {oben}]")
            raise Hoehenschrittlimit(best, oben, punkt, stabil)
        finally:
            md.dispose()

    def boxen(self, env, h, epsilons, *, sz=None, zeitlimit=120.0, koordinaten=None):
        """Koordinatenprojektionen, bei gegebenem Szenario mit separierten Endpunkten."""
        js = list(range(len(self.x))) if koordinaten is None else list(koordinaten)
        niveaus = [niveau(h, eps) - toleranz(h) for eps in epsilons]
        if sz is not None and np.all(np.isin(self.x, (0, 1))):
            return self.binaere_box(sz, js, niveaus, zeitlimit)
        box = np.empty((len(epsilons), len(js), 2))
        md, lam, t = self.lp(env)
        try:
            for a, (eps, schwelle) in enumerate(zip(epsilons, niveaus)):
                # Die Schranke h kann bis auf wenige Rundungsstellen auf
                # der Flächenoberkante liegen. Der LP-Rand bekommt dieselbe
                # Höhentoleranz wie das Zertifikat, auch für ε=0.
                t.LB = schwelle
                for k, j in enumerate(js):
                    for seite, richtung in enumerate((-1, 1)):
                        # Der Normalenkegel des Würfels gibt echte unbeschränkte Strahlen.
                        if (richtung < 0 and self.x[j] == 0) or (richtung > 0 and self.x[j] == 1):
                            box[a, k, seite] = richtung * np.inf
                            continue
                        md.setObjective(richtung * lam[j], GRB.MAXIMIZE)
                        try:
                            box[a, k, seite] = self.endpunkt(md, lam, t, sz, j, richtung, zeitlimit)
                        except RuntimeError as err:
                            raise RuntimeError(f"ε={eps:g}, Anlage {j+1}, Richtung {richtung}: {err}") from err
        finally:
            md.dispose()
        return box

    def binaere_box(self, sz, js, niveaus, zeitlimit):
        """Nur die Kopie mit allein umgelegter Anlage j begrenzt λ_j.

        Alle anderen Kopien lassen sich durch große Aufschläge in den
        übrigen Koordinaten vom Niveau fernhalten.
        """
        differenz = np.empty((len(niveaus), len(js)))
        for k, j in enumerate(js):
            nachbar = self.x.copy()
            nachbar[j] = 1 - nachbar[j]
            q = sz.rekurs_exakt(nachbar, zeitlimit)
            differenz[:, k] = q - self.theta - np.asarray(niveaus)
        offen = self.x[js] == 1
        return np.stack((np.where(offen, -differenz, -np.inf),
                         np.where(offen, np.inf, differenz)), axis=-1)

    def endpunkt(self, md, lam, t, sz, j, richtung, zeitlimit):
        neuversuche = 0
        for _ in range(MAX_SCHRITTE):
            md.optimize()
            if md.Status in (GRB.INFEASIBLE, GRB.INF_OR_UNBD) and neuversuche < 2:
                # WS08-Korrektur 1: Bei einem dünnen Zulässigkeitsband (Niveau knapp
                # unter h*) kann der Dual-Simplex fälschlich Unzulässigkeit melden.
                # Stufe 1: Warmstart verwerfen. Stufe 2: zusätzlich Primal-Simplex
                # mit NumericFocus 3 (gilt dann für den Rest dieses Box-Modells).
                # Bleibt das LP unzulässig, bricht der Lauf wie bisher ab.
                if neuversuche == 1:
                    md.Params.Method = 0
                    md.Params.NumericFocus = 3
                md.reset()
                neuversuche += 1
                continue
            if md.Status == GRB.UNBOUNDED:
                if sz is None:
                    return richtung * np.inf
                if not self.strahl_schnitt(md, lam, t, sz):
                    raise RuntimeError("Unbeschränkte Boxrichtung ohne neuen Schnitt")
                continue
            if md.Status != GRB.OPTIMAL:
                raise RuntimeError(f"Box-LP: Gurobi-Status {md.Status}")
            if sz is None:
                return lam[j].X
            p = np.asarray(md.getAttr("X", lam))
            lo, hi, e = self.pruefe(sz, p, zeitlimit)
            if lo >= t.LB - toleranz(t.LB):
                return p[j]
            if hi >= t.LB - toleranz(t.LB) or not self.trenne(md, lam, t, e):
                raise RuntimeError(f"Box-Endpunkt unzertifiziert: [{lo}, {hi}], Niveau {t.LB}")
        raise RuntimeError("Box-Endpunkt: Schrittlimit erreicht")

    def ausschnitt(self, sz, fix, j, k, fenster, schwelle, zeitlimit):
        """Schneide das sichtbare Rechteck bis alle verbleibenden Ecken zulässig sind."""
        polygon = np.asarray(fenster, float)
        for z, q in self.werte.items():
            d = self.x - z
            polygon = abschnitt(polygon, d[[j, k]], q - self.theta + d @ fix - schwelle)
        for _ in range(MAX_SCHRITTE):
            for ecke in polygon:
                p = fix.copy()
                p[[j, k]] = ecke
                lo, hi, e = self.pruefe(sz, p, zeitlimit)
                if lo >= schwelle - toleranz(schwelle):
                    continue
                if hi >= schwelle - toleranz(schwelle):
                    raise RuntimeError(f"2D-Ecke unzertifiziert: [{lo}, {hi}], Niveau {schwelle}")
                self.dazu(e.x, e.yobj)
                d = self.x - np.rint(e.x)
                polygon = abschnitt(polygon, d[[j, k]], e.yobj - self.theta + d @ fix - schwelle)
                break
            else:
                return polygon
        raise RuntimeError("2D-Ausschnitt: Schrittlimit erreicht")


def abschnitt(polygon, normal, offset):
    """Schnitt mit normal @ p + offset ≥ 0, auch bei leerem oder entartetem Polygon."""
    if len(polygon) == 0:
        return polygon
    d = polygon @ normal + offset
    neu = []
    for i, b in enumerate(polygon):
        a, da, db = polygon[i - 1], d[i - 1], d[i]
        if (da < 0) != (db < 0):
            neu.append((da * b - db * a) / (da - db))
        if db >= 0:
            neu.append(b)
    return np.asarray(neu).reshape(-1, 2)


def genau(sz):
    for md in (sz.lagr, sz.rc):
        md.Params.MIPGap = 0
        md.Params.MIPGapAbs = 1e-7
        md.Params.FeasibilityTol = 1e-9
        md.Params.IntFeasTol = 1e-9
    return sz
