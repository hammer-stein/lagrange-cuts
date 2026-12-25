"""Zentrierte Separation (Beschluss 02.12.2026): Such-LP um einen Vorschlag λ' statt im Spann um den Ursprung.

Liegt in `sslp_wirte`, weil der Wirt (`cl.rstr_lag`, `KonfigCL.vorschlag_modus = "zentriert"`) sie aufruft;
`netz_sslp/zentriert.py` reicht sie für den Offline-Filter weiter. Stufe 1 (Offline-Filter, 02.12.2026): Z3 besteht.

Vergleich zu RLS (`sslp_wirte.cl._separation`): Dort ist π = Σ_b β_b d_b mit Σ|β| + α·π0 ≤ 1, also λ = −π/π0 eine
beliebige Linearkombination der Basis, und die Normierung bestraft den Abstand zum Ursprung. Hier ist das Zentrum c
(im Code-Vorzeichen g = −λ wie die Benders-Steigungen) fest im LP:

    π = −π0·c + Σ_b β_b d̃_b,   Σ_b |β_b| + α·π0 ≤ 1,   d̃_b = d_b · ‖λ'‖₁ / ‖d_b‖₁.

Mit w = β/π0 maximiert das LP ĥ(λ)/(‖w‖₁ + α) über λ = c + Σ w_b d̃_b (ĥ: Schnittebenenmodell der Historie). Die
Normierung wirkt als L1-Abstandsstrafe zum Zentrum; weil die Richtungen auf ‖λ'‖₁ skaliert sind, misst ‖w‖₁ den
Abstand relativ zur Größe des Vorschlags (obere Schranke für ‖λ − c‖₁/‖λ'‖₁), und α = 1 hat dieselbe Bedeutung wie
bei RLS (λ = λ' kostet dort 1). Keine weiteren Parameter.

Varianten:
- Z1: Zentrum fest λ'.
- Z2: Zentrum = bisher bester ausgewerteter Punkt (größte rohe Verletzung h), zu Beginn λ'; schlechtere LP-Punkte
  verschieben das Zentrum nicht (Regel „ernsthafter Schritt“ ohne Parameter).
- Z3: wie Z2, zusätzlich λ' selbst als Richtung (Anteil von λ' kann schrumpfen; der Suchraum ist dann der Spann von
  Basis und λ' wie beim Start-Ansatz, nur um das Zentrum statt um den Ursprung normiert).

Ablauf wie `_separation`: erstes MILP am Zentrum (β = 0, π0 = 1/α), danach Schnittebenen-LP, δ-Test ub − lb < δ·ub
mit lb = bester Wert im LP-Maß (Z1: bester ausgewerteter Punkt; Z2/Z3: das Zentrum, h(c)/α). Eingefügt würde der
ausgewertete Punkt mit der größten rohen Verletzung, wenn die Annahmeregel von `_separation` gilt.
"""
from __future__ import annotations

import time

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from typing import TYPE_CHECKING

if TYPE_CHECKING:                                # kein Laufzeit-Import: cl.py importiert dieses Modul
    from .cl import KonfigCL

VARIANTEN = ("Z1", "Z2", "Z3")


def zentrierte_separation(z, s: int, basis, vorschlag: np.ndarray, historie: list, xl, theta_s: float, k: KonfigCL,
                          zeit_rest, zeiten: dict, variante: str, null_ersatzskala: bool = False) -> dict:
    """Wie `_separation`, aber zentriert (siehe Modulkopf). `historie` wird wie dort ergänzt (Kopie übergeben).

    `null_ersatzskala` (Weiche, 23.12.2026, Standard aus; aus ist bitgleich zum Stand davor): Bei λ' = 0 (‖λ'‖₁ ≤ 1e-12)
    fielen alle Richtungen d̃ = d·S/‖d‖₁ auf 0 und die Suche fände nur den flachen Cut; mit Weiche werden sie dann mit
    S_ref = Mittel der ‖d_b‖₁ der Basis skaliert."""
    assert variante in VARIANTEN
    umz = variante in ("Z2", "Z3")
    m = z.inst.m
    lam1 = np.asarray(vorschlag, float)
    S = float(np.abs(lam1).sum())
    if null_ersatzskala and S <= 1e-12:
        groessen = [float(np.abs(d).sum()) for d in basis if np.abs(d).sum() > 0]
        if groessen:
            S = sum(groessen) / len(groessen)
    richt = [np.asarray(d, float) * S / float(np.abs(d).sum()) for d in basis if np.abs(d).sum() > 0]
    if variante == "Z3":
        richt.append(lam1.copy())
    B = len(richt)
    md = gp.Model(env=z.env)
    beta = [md.addVar(lb=-GRB.INFINITY) for _ in range(B)]
    betrag = [md.addVar(lb=0.0) for _ in range(B)]
    pi0 = md.addVar(lb=0.0)
    lpi = md.addVar(lb=-GRB.INFINITY)
    pi = [md.addVar(lb=-GRB.INFINITY) for _ in range(m)]
    c = lam1.copy()
    zeilen = []
    for i in range(m):        # π_i + c_i·π0 − Σ d̃_b,i β_b = 0
        zeilen.append(md.addLConstr(gp.LinExpr([1.0, float(c[i])] + [-float(d[i]) for d in richt],
                                               [pi[i], pi0] + beta), GRB.EQUAL, 0.0))
    for b in range(B):
        md.addConstr(beta[b] <= betrag[b])
        md.addConstr(-beta[b] <= betrag[b])
    md.addConstr(gp.quicksum(betrag) + k.alpha * pi0 <= 1)
    md.setObjective(-gp.quicksum(float(xl[i]) * pi[i] for i in range(m)) + lpi - pi0 * theta_s)
    md.ModelSense = GRB.MAXIMIZE
    for coef in historie:
        md.addConstr(lpi <= gp.quicksum(float(coef[i]) * pi[i] for i in range(m)) + float(coef[m]) * pi0)
    md.Params.OutputFlag = 0

    pi0_hat = 1.0 / k.alpha
    pi_hat = list(-pi0_hat * c)
    h_c = h_erst = None                          # rohe Verletzung am Zentrum bzw. bei λ'
    best = None                                  # (h, π, π0, L) des besten ausgewerteten Punkts
    lb_z1 = -float("inf")
    protokoll = []               # je MILP (Schranke, π, π0); nur für Beobachter, ändert den Ablauf nicht
    lb, ub, schritte, milp_zeit, n_umz, lpi_alt = -float("inf"), float("inf"), 0, 0.0, 0, float("inf")
    sz = z.szen[s]
    grund = "zeit"
    xa = np.asarray(xl, float)
    while zeit_rest() > 0:
        schritte += 1
        if ub < k.tol * (abs(theta_s) + 1):
            grund = "ub_klein"
            break
        tu = time.time()
        try:
            e = sz.lagrange(np.asarray(pi_hat), pi0_hat, zeit_rest())
        except RuntimeError:                      # Wirtsuhr fast abgelaufen, MILP ohne Lösung (Nachtlauf 2, 16.12.):
            if zeit_rest() > 1.0:                 # wie Zeitende behandeln statt abstürzen; sonst Fehler wie bisher
                raise
            zeiten["unter"] += time.time() - tu
            grund = "zeit"
            break
        zeiten["unter"] += time.time() - tu
        milp_zeit += time.time() - tu
        z.n_unter += 1
        protokoll.append((e.schranke, list(pi_hat), pi0_hat))
        for xp, yp in e.pool:
            md.addConstr(lpi <= gp.quicksum(float(xp[i]) * pi[i] for i in range(m)) + yp * pi0)
            historie.append(list(map(float, xp)) + [yp])
        md.addConstr(lpi <= gp.quicksum(float(e.x[i]) * pi[i] for i in range(m)) + e.yobj * pi0)
        historie.append(list(map(float, e.x)) + [e.yobj])
        luecke = e.schranke - pi0_hat * theta_s - float(np.dot(pi_hat, xa))     # π0·h, LP-Maß
        h = luecke / pi0_hat if pi0_hat > 1e-12 else -float("inf")
        if h_c is None:
            h_c = h_erst = h                      # erster Punkt ist das Zentrum λ'
        if best is None or h > best[0]:
            best = (h, list(pi_hat), pi0_hat, e.schranke)
        lb_z1 = max(lb_z1, luecke)
        if umz and h > h_c and schritte > 1:      # ernsthafter Schritt: Zentrum auf den besseren Punkt
            c = -np.asarray(pi_hat) / pi0_hat
            h_c = h
            n_umz += 1
            for i in range(m):
                md.chgCoeff(zeilen[i], pi0, float(c[i]))
        lb = (h_c / k.alpha) if umz else lb_z1
        md.update()
        tl = time.time()
        md.optimize()
        if md.Status != GRB.OPTIMAL and hasattr(z.inst, "roh"):
            md.Params.NumericFocus = 3
            md.Params.DualReductions = 0
            md.Params.Method = 1
            md.reset()
            md.optimize()
        if md.Status != GRB.OPTIMAL:
            # FMCND (24.12.2026): Liegt x̂ außerhalb der konvexen Hülle der zulässigen ganzzahligen Punkte von s, ist das
            # Lagrange-Dual unbeschränkt; das Orakel liefert dann ‖λ*‖ bis 1e11 und das LP wird unbeschränkt. Statt
            # abzustürzen endet die Suche (`lp_status`); der beste Punkt bisher bleibt ein gültiger Cut (L = MILP-
            # Schranke). Vorher Absturz, daher ohne diesen Fall bitgleich.
            if not hasattr(z.inst, "roh"):
                status = md.Status
                md.dispose()
                raise RuntimeError(f"Zentriertes LP s={s}: Status {status}, |lambda|_1={S:.6g}, Schritt {schritte}")
            zeiten["cut_lp"] = zeiten.get("cut_lp", 0.0) + time.time() - tl
            grund = "lp_status"
            break
        zeiten["cut_lp"] = zeiten.get("cut_lp", 0.0) + time.time() - tl
        ub = md.ObjVal
        if ub - lb < k.delta * ub or ub - lb < 1e-6 or schritte > 1000:
            grund = "delta"
            break
        pi_alt, pi0_alt = pi_hat, pi0_hat
        pi_hat = md.getAttr("X", pi)
        pi0_hat = pi0.X
        if (max(abs(pi_hat[i] - pi_alt[i]) for i in range(m)) < 1e-10 and abs(pi0_hat - pi0_alt) < 1e-10
                and abs(lpi.X - lpi_alt) < 1e-10):
            grund = "gleich"
            break
        lpi_alt = lpi.X
    md.dispose()
    ok = best is not None and best[2] > 1e-6 and best[0] * best[2] >= k.tol * (abs(theta_s) + 1) \
        and grund in ("delta", "gleich", "lp_status")
    return dict(cut=bool(ok), h=best[0] if best else None, pi=np.asarray(best[1]) if best else None,
                pi0=best[2] if best else None, L=best[3] if best else None, schritte=schritte, grund=grund,
                milp_zeit=milp_zeit, n_umz=n_umz, h_start=h_erst, protokoll=protokoll,
                verletzung=(best[0] * best[2]) if best else -float("inf"), ub=ub, beta=None)
