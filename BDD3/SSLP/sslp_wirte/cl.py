"""Wirt Chen & Luedtke (2022): eingeschränkte Separation von Lagrange-Cuts (Rstr1, Rstr2, RstrMIP).

Nachbau von `master.IterRstrLag` (Commit f68d740) in eigener Form; Ablauf, Parameter, Reihenfolge der Variablen
und Zeilen und die Gleitkommarechnung folgen dem Original, damit die Bahnen vergleichbar sind ([K4] im README).

Ablauf (Notation C&L):
1. Benders-LP-Phase (Level-Methode, benders.py). Danach je Szenario ein Lagrange-Unterproblem bei voller
   Information (π = c, π0 = 1); Lösungen und Lösungspool bilden das innere Modell (CutHistory) von Q*_s.
2. Äußere Runde: Master-LP lösen → (x̂, θ̂). Je Szenario:
   a. Basis wählen: RstrMIP (mip): ein MILP wählt höchstens K Benders-Steigungen so, dass die beste Kombination
      gegen das innere Modell die größte vorhergesagte Verletzung hat; Szenarien mit Vorhersage <= tol fallen
      weg. Rstr (mip=False): die letzten K Steigungen.
   b. Schnittebenen-Separation im Spann: LP max_{β, π0, L} L − π^T x̂ − π0 θ̂ mit π = Σ β_k g_k, L <= π^T x̄ + π0 ȳ
      für alle (x̄, ȳ) im inneren Modell, Normierung Σ|β_k| + α π0 <= 1 (newn) bzw. Σ|π_i| + α π0 <= 1.
      Abwechselnd mit dem Szenario-MILP bei (π̂, π̂0): dessen Schranke ist der Achsenabschnitt, neue Lösungen
      verfeinern das innere Modell. Ende bei UB − LB < δ·UB, UB − LB < 1e-6 oder nach 1000 Schritten.
   c. Bester Kandidat als Cut π0 θ_s + π^T x >= L, wenn π0 > 1e-6 und Verletzung >= tol·(|θ̂_s|+1).
3. Wieder Benders-LP-Phase, dann nächste Runde. Ende ohne neuen Cut, nach Zeitlimit oder (earlyTmn) wenn die
   letzten 5 Einträge der Schrankenliste weniger als 1 % der bisher geschlossenen Lücke bringen.

Erweiterungspunkte für das Netz (S4), im C&L-Lauf ungenutzt:
- `zusatzrichtung(s, kontext) -> np.ndarray | None`: zusätzliche Richtung im Spann, fest als (K+1)-te Basis.
- `beobachter(ereignis: dict)`: Datenerfassung je Separation.
- `vorschlag(s, kontext, richtungen) -> np.ndarray | None`: Netzvorschlag (Steigung im Code-Vorzeichen g = −λ); das
  erste Szenario-MILP läuft dort, und er kommt als (K+1)-te Richtung in den Spann (netz_sslp, NETZENTWURF.md).
- `runde_start(kontext, auswahl)`: einmal je Runde nach der Basiswahl, vor der ersten Separation (Orakel-Arm rechnet
  dort λ* für alle Szenarien der Auswahl parallel vor). Zeit zählt wie `vorschlag` als „netz“.
- `KonfigCL.uhr_ohne_vorschlag`: Zeitlimit und alle Zeitstempel ohne die „netz“-Zeit (Obergrenzentest mit Orakel,
  dessen Rechenzeit nicht zum Verfahren gehört). Standard aus: Uhr wie bisher.
- `KonfigCL.vorschlag_modus`: wie der Vorschlag wirkt (nicht C&L). "start" (Standard, wie oben): erstes MILP beim
  Vorschlag, dazu (K+1)-te Richtung; "richtung": nur (K+1)-te Richtung, erstes MILP wie C&L am ersten LP-Punkt (Arm
  „nur Richtung“, 01.12.2026); "zentriert": zentrierte Suche Z3 um den Vorschlag (`sslp_wirte/zentriert.py`,
  Stufe 2, 02.12.2026).
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .benders import Zustand
from .daten import Instanz
from .zentriert import zentrierte_separation


@dataclass
class KonfigCL:
    K: int = 10                  # maxNcuts
    delta: float = 0.5           # gapTol δ
    alpha: float = 1.0           # pi0Coef α (RunSslp: pi0Coefficient = 1.0)
    tol: float = 1e-6            # RunSslp: tolerance = 1e-6
    benders_tol: float = 1e-4    # addBenders-Standard
    zeitlimit: float = 3600.0    # tTotalLimit der Wurzel
    mip: bool = True             # RstrMIP
    newn: bool = True            # Normierung auf β (Rstr2/RstrMIP) statt auf π (Rstr1)
    early: bool = False          # earlyTmn (LBC)
    threads: int = 1
    f32: bool = False            # Rechnung wie Original unter NumPy 2, nur zur Prüfung ([K3])
    basis_zeit: float | None = None  # Zeitlimit je Auswahl-MIP in s; None = wie Original (kein Limit), [K5]
    uhr_ohne_vorschlag: bool = False  # Uhr ohne die Zeit von `vorschlag`/`runde_start` (Orakel-Arm); nicht C&L
    vorschlag_modus: str = "start"    # "start" | "richtung" | "zentriert" (siehe Modulkopf); nicht C&L
    # Orakel |S|=200 (19.12.): nach der Wechselregel (RLS: Frühabbruch-Kriterium, sonst Paper-Regel) noch so viele s
    # weiter, dann Ende (Wirtslimit wird min(Wirtslimit, Uhr + nachlauf)); None = aus. Nicht C&L.
    nachlauf: float | None = None

    def name(self) -> str:
        art = "RstrMIP" if self.mip else ("Rstr2" if self.newn else "Rstr1")
        return (f"{art}_K{self.K}_d{self.delta}" + ("_early" if self.early else "")
                + (f"_bz{self.basis_zeit:g}" if self.basis_zeit is not None else ""))


def _qsum(koef, variablen) -> gp.LinExpr:
    return gp.LinExpr([float(k) for k in koef], list(variablen))


class _Kontext:
    """Was ein Beobachter bzw. die Zusatzrichtung je Szenario sieht."""

    def __init__(self, zustand: Zustand, runde: int, x: np.ndarray, theta: np.ndarray, historie: list):
        self.zustand, self.runde, self.x, self.theta, self.historie = zustand, runde, x, theta, historie


def rstr_lag(inst: Instanz, konfig: KonfigCL, ausgabe: Path | None = None,
             zusatzrichtung: Callable | None = None, beobachter: Callable | None = None,
             zustand: Zustand | None = None, vorschlag: Callable | None = None,
             runde_start: Callable | None = None) -> dict:
    """Wurzel nach C&L; gibt Verlauf und Kennzahlen zurück und schreibt optional `ausgabe` (JSON + C&L-Text).
    `zustand`: vorab gebauter Zustand (Tests prüfen danach die Zeilen des Masters)."""
    k = konfig
    z = zustand or Zustand.aufbauen(inst, threads=k.threads, f32=k.f32)
    ms, m = z.master, inst.m
    t0 = time.time()
    zeiten = dict(master=0.0, benders=0.0, cut_lp=0.0, basis_mip=0.0, unter=0.0, basis_limit=0)

    def uhr() -> float:
        if k.uhr_ohne_vorschlag:
            return time.time() - t0 - zeiten.get("netz", 0.0)
        return time.time() - t0

    def zeit_rest() -> float:
        return max(k.zeitlimit - uhr(), 0.0)

    tb = time.time()
    z.benders_level(tol=k.benders_tol)
    zeiten["benders"] += time.time() - tb
    lp_schranke = ms.md.ObjVal
    schranken, schranken_zeit = [lp_schranke], [uhr()]
    verlauf = []

    # 1. inneres Modell mit voller Information (π = c, π0 = 1)
    historie: list[list[list[float]]] = [[] for _ in range(inst.S)]
    for s, sz in enumerate(z.szen):
        tu = time.time()
        e = sz.lagrange(inst.c, 1.0, zeit_rest())
        zeiten["unter"] += time.time() - tu
        z.n_unter += 1
        historie[s].append(list(map(float, e.x)) + [e.yobj])
        for xp, yp in e.pool:
            historie[s].append(list(map(float, xp)) + [yp])

    neuer_cut, stopp, runde, regel_zeit = True, False, 0, None
    while neuer_cut and uhr() < k.zeitlimit and not stopp:
        runde += 1
        tm = time.time()
        ms.md.optimize()
        zeiten["master"] += time.time() - tm
        schranken.append(ms.md.ObjVal)
        schranken_zeit.append(uhr())
        n_master, master_wert = len(ms.cuts), ms.md.ObjVal     # erzeugender Master des Ankers (nur Beobachter)
        neuer_cut = False
        x, theta = ms.werte()
        xl, thl = x.tolist(), theta.tolist()
        ktx = _Kontext(z, runde, x, theta, historie)

        # 2a. Basis wählen
        basis: dict[int, list[np.ndarray]] = {}
        basis_idx: dict[int, list[int]] = {}        # Indizes in z.steigungen[s] (nur Beobachter)
        vorhersage: dict[int, float] = {}
        auswahl: list[int] = []
        for s in range(inst.S):
            liste = z.steigungen[s]
            n_basis = min(k.K, len(liste))
            if not k.mip:
                basis_idx[s] = [len(liste) - i - 1 for i in range(n_basis)]
                basis[s] = [liste[-i - 1].copy() for i in range(n_basis)]
                continue
            tb = time.time()
            wert, gewaehlt, am_limit = _basis_mip(z.env, liste, n_basis, historie[s], xl, thl[s], k.alpha, m,
                                                  k.basis_zeit)
            zeiten["basis_mip"] += time.time() - tb
            zeiten["basis_limit"] += am_limit
            vorhersage[s] = wert
            basis_idx[s] = [int(t) for t in gewaehlt]
            basis[s] = [liste[t].copy() for t in gewaehlt]
            if wert > k.tol * (abs(thl[s]) + 1):
                auswahl.append(s)
        if not k.mip:
            auswahl = list(range(inst.S))
        if runde_start is not None:
            tv = time.time()
            runde_start(ktx, auswahl)
            zeiten["netz"] = zeiten.get("netz", 0.0) + time.time() - tv
        groesse = (sum(len(basis[s]) for s in auswahl) / len(auswahl)) if auswahl else 0

        # 2b/2c. Separation im Spann
        geloest, cuts_runde = 0, 0
        for s in auswahl:
            if uhr() > k.zeitlimit:
                break
            geloest += 1
            richtungen = list(basis[s])
            extra = zusatzrichtung(s, ktx) if zusatzrichtung is not None else None
            start = None
            if vorschlag is not None:
                tv = time.time()
                extra = vorschlag(s, ktx, richtungen)
                zeiten["netz"] = zeiten.get("netz", 0.0) + time.time() - tv
                start = (np.asarray(extra, dtype=float) if extra is not None and k.vorschlag_modus == "start"
                         else None)
            zentriert = extra is not None and k.vorschlag_modus == "zentriert"
            if extra is not None and not zentriert:
                richtungen.append(np.asarray(extra, dtype=float))
            n_hist, n_steig = len(historie[s]), len(z.steigungen[s])   # Zustand vor der Separation (nur Beobachter)
            if zentriert:
                erg = zentrierte_separation(z, s, richtungen, np.asarray(extra, dtype=float), historie[s], xl,
                                            thl[s], k, zeit_rest, zeiten, "Z3")
            else:
                erg = _separation(z, s, richtungen, historie[s], xl, thl[s], k, zeit_rest, zeiten, start=start)
            if erg["cut"]:
                ms.lagrange_cut(s, erg["pi"], erg["pi0"], erg["L"])
                z.n_cuts += 1
                cuts_runde += 1
                neuer_cut = True
            if beobachter is not None:
                beobachter(dict(art="separation", runde=runde, s=s, x=x, theta_s=thl[s], basis=richtungen,
                                zusatz=extra is not None, vorhersage=vorhersage.get(s), n_master=n_master,
                                master_wert=master_wert, n_hist=n_hist, n_steig=n_steig,
                                basis_idx=basis_idx.get(s, []), historie_s=historie[s],
                                steigungen_s=z.steigungen[s], **erg))

        # 3. Benders nachziehen, Master, Abbruch
        if uhr() < k.zeitlimit:
            tb = time.time()
            z.benders_level(tol=k.benders_tol)
            zeiten["benders"] += time.time() - tb
        tm = time.time()
        ms.md.optimize()
        zeiten["master"] += time.time() - tm
        lb = ms.md.ObjVal
        schranken.append(lb)
        schranken_zeit.append(uhr())
        if k.early and len(schranken) >= 6 and schranken[-1] - schranken[-6] < 0.01 * (schranken[-1] - schranken[0]):
            stopp = True
        if (k.nachlauf is not None and regel_zeit is None and len(schranken) >= 6
                and schranken[-1] - schranken[-6] < 0.01 * (schranken[-1] - schranken[0])):
            regel_zeit = uhr()                   # Frühabbruch-Kriterium erreicht: Restbudget statt Stopp
            k.zeitlimit = min(k.zeitlimit, regel_zeit + k.nachlauf)
        verlauf.append(dict(runde=runde, zeit=uhr(), lb=lb, cuts=cuts_runde, szenarien=geloest,
                            basis_mittel=groesse, n_cuts=z.n_cuts, n_unter=z.n_unter, **dict(zeiten)))

    ergebnis = dict(instanz=inst.name, wirt="C&L", verfahren=k.name(), konfig=asdict(k), lp_schranke=lp_schranke,
                    lb=verlauf[-1]["lb"] if verlauf else lp_schranke, zeit=uhr(),
                    aufbauzeit=z.aufbauzeit, runden=runde, abbruch=_abbruch(neuer_cut, stopp, uhr(), k),
                    verlauf=verlauf, schranken=schranken, schranken_zeit=schranken_zeit, regel_zeit=regel_zeit)
    if ausgabe is not None:
        _schreiben(ausgabe, ergebnis)
    return ergebnis


def _abbruch(neuer_cut: bool, stopp: bool, verstrichen: float, k: KonfigCL) -> str:
    if verstrichen >= k.zeitlimit:
        return "zeit"
    if stopp:
        return "frueh"
    return "kein_cut" if not neuer_cut else "zeit"


def _basis_mip(env, liste, n_basis, historie, xl, theta_s, alpha, m,
               zeit: float | None = None) -> tuple[float, list[int], bool]:
    """RstrMIP-Auswahl (C&L `scenmaxhat`): höchstens n_basis Steigungen mit größter vorhergesagter Verletzung.

    Mit `zeit` endet das MIP nach `zeit` s mit der besten gefundenen Auswahl ([K5]); die Gültigkeit der Cuts hängt
    nicht davon ab, weil der Achsenabschnitt danach exakt aus dem Szenario-MILP kommt. Rückgabe: vorhergesagte
    Verletzung, gewählte Indizes, ob das Limit gegriffen hat."""
    md = gp.Model(env=env)
    L = len(liste)
    pi0 = md.addVar(lb=0.0)
    lpi = md.addVar(lb=-GRB.INFINITY)
    lam, betrag, wahl = [], [], []
    for t in range(L):
        lam.append(md.addVar(lb=-GRB.INFINITY))
        betrag.append(md.addVar(lb=0.0))
        wahl.append(md.addVar(vtype=GRB.BINARY))
        md.addConstr(lam[t] <= betrag[t])
        md.addConstr(-lam[t] <= betrag[t])
        md.addConstr(betrag[t] <= wahl[t])
    pi = []
    for i in range(m):
        pi.append(md.addVar(lb=-GRB.INFINITY))
        md.addConstr(pi[i] == _qsum([liste[t][i] for t in range(L)], lam))
    md.addConstr(gp.quicksum(wahl) <= n_basis)
    md.addConstr(gp.quicksum(betrag) + alpha * pi0 <= 1)
    for coef in historie:
        md.addConstr(lpi <= _qsum(coef[:m], pi) + coef[m] * pi0)
    md.setObjective(-_qsum(xl, pi) + lpi - pi0 * theta_s)
    md.ModelSense = GRB.MAXIMIZE
    if zeit is not None:
        md.Params.TimeLimit = zeit
    md.update()
    md.optimize()
    am_limit = md.Status == GRB.TIME_LIMIT
    if md.SolCount == 0:                         # nur mit Limit denkbar: Szenario in dieser Runde auslassen
        md.dispose()
        return -float("inf"), [], am_limit
    gewaehlt = [t for t in range(L) if wahl[t].X > 0.5]
    wert = md.ObjVal
    md.dispose()
    return wert, gewaehlt, am_limit


def _separation(z: Zustand, s: int, richtungen, historie, xl, theta_s, k: KonfigCL, zeit_rest, zeiten,
                start: np.ndarray | None = None) -> dict:
    """Schnittebenen-Separation im Spann der Richtungen (C&L `scenmax` mit Szenario-MILP).

    `start` (λ, Einheiten der Benders-Steigungen; nicht C&L): Das erste Szenario-MILP läuft bei π = −π0·λ statt beim
    ersten LP-Punkt, π0 so, dass der Punkt auf dem Rand der Normierung liegt. Der Aufrufer hängt λ als letzte Richtung
    an `richtungen` an (dann β_letzte = −π0, übrige 0). Ohne `start` unverändert."""
    m, B = z.inst.m, len(richtungen)
    md = gp.Model(env=z.env)
    beta = [md.addVar(lb=-GRB.INFINITY) for _ in range(B)]
    pi0 = md.addVar(lb=0.0)
    lpi = md.addVar(lb=-GRB.INFINITY)
    pi = []
    for i in range(m):
        pi.append(md.addVar(lb=-GRB.INFINITY))
        md.addConstr(pi[i] == _qsum([richtungen[b][i] for b in range(B)], beta))
    if k.newn:
        betrag = []
        for b in range(B):
            betrag.append(md.addVar(lb=0.0))
            md.addConstr(beta[b] <= betrag[b])
            md.addConstr(-beta[b] <= betrag[b])
        md.addConstr(gp.quicksum(betrag) + k.alpha * pi0 <= 1)
    else:
        betrag = []
        for i in range(m):
            betrag.append(md.addVar(lb=0.0))
            md.addConstr(pi[i] <= betrag[i])
            md.addConstr(-pi[i] <= betrag[i])
        md.addConstr(gp.quicksum(betrag) + k.alpha * pi0 <= 1)
    md.setObjective(-_qsum(xl, pi) + lpi - pi0 * theta_s)
    md.ModelSense = GRB.MAXIMIZE
    for coef in historie:
        md.addConstr(lpi <= _qsum(coef[:m], pi) + coef[m] * pi0)
    md.update()
    tl = time.time()
    md.optimize()
    zeiten["cut_lp"] += time.time() - tl

    pi_hat = md.getAttr("X", pi)
    pi0_hat = pi0.X
    beta_hat = md.getAttr("X", beta)     # Gewichte im Spann zu π̂ (nur Ausgabe, ändert den Ablauf nicht)
    if start is not None:
        lam = np.asarray(start, dtype=float)
        c = 1.0 / ((1.0 if k.newn else float(np.abs(lam).sum())) + k.alpha)
        pi_hat, pi0_hat = list(-c * lam), c
        beta_hat = [0.0] * (B - 1) + [-c]
    pi_best, pi0_best, l_best, beta_best = list(pi_hat), pi0_hat, None, list(beta_hat)
    lpi_alt, lb, ub, schritte, milp_zeit = float("inf"), -float("inf"), float("inf"), 0, 0.0
    protokoll = []               # je Schritt (Schranke, π̂, π̂0); nur für Beobachter, ändert den Ablauf nicht
    sz = z.szen[s]
    grund = "zeit"
    while zeit_rest() > 0:
        schritte += 1
        if ub < k.tol * (abs(theta_s) + 1):
            grund = "ub_klein"
            break
        tu = time.time()
        try:
            e = sz.lagrange(np.asarray(pi_hat), pi0_hat, zeit_rest())
        except RuntimeError:                      # wie `zentriert` (Nachtlauf 2): Wirtsuhr fast abgelaufen, MILP ohne
            if zeit_rest() > 1.0:                 # Lösung → Zeitende statt Absturz (FMCND-Hauptlauf bis zum eigenen
                raise                             # Ende, 24.12.); sonst Fehler wie bisher. Ohne Ausnahme bitgleich.
            zeiten["unter"] += time.time() - tu
            grund = "zeit"
            break
        zeiten["unter"] += time.time() - tu
        milp_zeit += time.time() - tu
        z.n_unter += 1
        protokoll.append((e.schranke, list(pi_hat), pi0_hat))
        for xp, yp in e.pool:
            md.addConstr(lpi <= _qsum(xp, pi) + yp * pi0)
        md.addConstr(lpi <= _qsum(e.x, pi) + e.yobj * pi0)
        historie.append(list(map(float, e.x)) + [e.yobj])
        for xp, yp in e.pool:
            historie.append(list(map(float, xp)) + [yp])
        luecke = e.schranke - pi0_hat * theta_s - sum(pi_hat[i] * xl[i] for i in range(m))
        if luecke > lb:
            lb, pi_best, pi0_best, l_best, beta_best = luecke, list(pi_hat), pi0_hat, e.schranke, list(beta_hat)
        md.update()
        tl = time.time()
        md.optimize()
        zeiten["cut_lp"] += time.time() - tl
        ub = md.ObjVal
        if ub - lb < k.delta * ub or ub - lb < 1e-6 or schritte > 1000:
            grund = "delta"
            break
        pi_alt, pi0_alt = pi_hat, pi0_hat
        pi_hat = md.getAttr("X", pi)
        pi0_hat = pi0.X
        beta_hat = md.getAttr("X", beta)
        if (max(abs(pi_hat[i] - pi_alt[i]) for i in range(m)) < 1e-10 and abs(pi0_hat - pi0_alt) < 1e-10
                and abs(lpi.X - lpi_alt) < 1e-10):
            grund = "gleich"
            break
        lpi_alt = lpi.X
    md.dispose()
    cut = l_best is not None and pi0_best > 1e-6 and lb >= k.tol * (abs(theta_s) + 1) and grund in ("delta", "gleich")
    return dict(cut=cut, pi=np.asarray(pi_best), pi0=pi0_best, L=l_best, verletzung=lb, ub=ub, schritte=schritte,
                grund=grund, milp_zeit=milp_zeit, protokoll=protokoll, beta=np.asarray(beta_best))


def _schreiben(ausgabe: Path, ergebnis: dict) -> None:
    """JSON mit allem und Text im C&L-Format (Kopfzeile, je Runde: Runde, Zeit, LB), lesbar für vergleich.py."""
    ausgabe.parent.mkdir(parents=True, exist_ok=True)
    ausgabe.with_suffix(".json").write_text(json.dumps(ergebnis, indent=1, default=float))
    k = ergebnis["konfig"]
    kopf = (f"BendersMethod=level\tmaxNcuts={k['K']}\ttol={k['tol']}\tgapTol={k['delta']}\tpi0Coef={k['alpha']}"
            f"\ttimeLimit={k['zeitlimit']}\tmip={k['mip']}\tnewn={k['newn']}\tbasisZeit={k.get('basis_zeit')}"
            f"\tnachbau=sslp_wirte\n")
    zeilen = [f"{v['runde']}\t{v['zeit']}\t{v['lb']}\t{v['master']}\t{v['cut_lp']}\tNone\t{v['basis_mip']}\t{v['unter']}"
              f"\t{v['basis_mittel']}\t{v['szenarien']}\t{v['n_cuts']}\t{v['n_unter']}\n" for v in ergebnis["verlauf"]]
    ausgabe.with_suffix(".txt").write_text(kopf + "".join(zeilen))
