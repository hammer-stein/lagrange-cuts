"""Wirt L&G: Lagrange-Cuts im Batch nach Luo & Gao (arXiv 2401.15901v1, Alg. 3.1), auf dem gemeinsamen Kern.

Separationskern wie C&L (RstrMIP, K = 10, δ = 0,5, α = 1: `cl._basis_mip` und `cl._separation` unverändert). Neu
gegenüber C&L ist nur die Schleife:
- Szenarien in τ = ⌈|S|/κ⌉ feste Batches der Größe κ = ⌊β·|S|⌋ (β = 5 %), der Reihe nach (L&G Abschn. 5.1).
- Nach jedem Batch: Ist die Summe Σ p_s·(Q̄_s(π_s,1) − π_sᵀx̂ − θ̂_s) über die in dieser Iteration gelösten
  Szenarien größer als ε, wird der Master neu gelöst (Stoppkriterium, Def. 3.2); die nächste Iteration beginnt beim
  folgenden Batch (Abschn. 5.1: „begin the next iteration from batch t + 1“).
- Ende, wenn ein voller Durchlauf aller Batches am selben x̂ das Kriterium nicht auslöst, oder am Zeitlimit.

Mittel-Cuts (L&G Def. 4.3, Schalter `mittel`): Löst das Kriterium aus, bekommt jedes in dieser Iteration nicht
bearbeitete Szenario einen Cut mit der mittleren Steigung π̄ = Mittel der π_s/π0_s der gelösten Szenarien, π0 = 1;
der Achsenabschnitt ist die duale Schranke (ObjBound) des Szenario-MILP bei (π̄, 1), der Cut also gültig.

Festlegungen, wo das Paper schweigt ([L1]–[L5], Begründung in `mittel_cuts/PROTOKOLL.md`):
- [L1] ε = 0: Master neu, sobald die gelösten Szenarien zusammen eine positive Verletzung haben. Gezählt werden
  nur Cuts, die C&L annehmen (normierte Verletzung ≥ tol·(|θ̂_s|+1)); kleinere gelten als 0.
- [L2] Bearbeiten eines Szenarios wie in einer C&L-Runde: Auswahl-MIP, Separation nur bei vorhergesagter Verletzung.
- [L3] Benders-Nachziehen (Level-Phase) einmal je τ bearbeitete Batches, also einmal je Durchlauf über alle Szenarien
  wie bei C&L einmal je Runde; außerdem vor dem Ende.
- [L4] Kein Frühabbruch (L&G Abschn. 5.2: eine Stunde je Lauf).
- [L5] Mittel-Cuts: alle unbearbeiteten Szenarien, eingefügt nur bei Verletzung ≥ tol·(|θ̂_s|+1); die Lösungen der
  MILPs gehen ins innere Modell des Szenarios (wie bei jeder Separation), π̄ nicht in die Benders-Liste.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .benders import Zustand
from .cl import KonfigCL, _basis_mip, _schreiben, _separation
from .daten import Instanz


@dataclass
class KonfigLG(KonfigCL):
    beta: float = 0.05           # Batchgröße κ = ⌊β·|S|⌋ (L&G: RstrMIP-Lbb(5 %))
    eps: float = 0.0             # Schwelle ε des Stoppkriteriums [L1]
    mittel: bool = False         # Mittel-Cuts für unbearbeitete Szenarien (Def. 4.3)

    def name(self) -> str:
        return f"LG_b{self.beta:g}_e{self.eps:g}" + ("_mittel" if self.mittel else "") + "_" + super().name()


def batches(S: int, beta: float) -> list[list[int]]:
    kappa = max(1, math.floor(beta * S + 1e-9))
    return [list(range(i, min(i + kappa, S))) for i in range(0, S, kappa)]


def lg_lag(inst: Instanz, konfig: KonfigLG, ausgabe: Path | None = None, zustand: Zustand | None = None) -> dict:
    """Wurzel nach L&G; Rückgabe und Ausgabe im Format von `cl.rstr_lag` (eine Verlaufszeile je Iteration).
    Mit `ausgabe` zusätzlich `mittel.jsonl` (eine Zeile je Iteration mit Mittel-Cuts)."""
    k = konfig
    z = zustand or Zustand.aufbauen(inst, threads=k.threads, f32=k.f32)
    ms, m, S = z.master, inst.m, inst.S
    t0 = time.time()
    zeiten = dict(master=0.0, benders=0.0, cut_lp=0.0, basis_mip=0.0, unter=0.0, basis_limit=0, mittel=0.0)
    zaehler = dict(n_mittel=0, n_mittel_cuts=0, n_sep=0)
    protokoll = None
    if ausgabe is not None:
        ausgabe.parent.mkdir(parents=True, exist_ok=True)
        protokoll = ausgabe.parent / "mittel.jsonl"
        protokoll.unlink(missing_ok=True)

    def uhr() -> float:
        return time.time() - t0

    def zeit_rest() -> float:
        return max(k.zeitlimit - uhr(), 0.0)

    def benders() -> None:
        tb = time.time()
        z.benders_level(tol=k.benders_tol)
        zeiten["benders"] += time.time() - tb

    benders()
    lp_schranke = ms.md.ObjVal
    schranken, schranken_zeit = [lp_schranke], [uhr()]
    verlauf = []

    # inneres Modell mit voller Information (π = c, π0 = 1), wie C&L
    historie: list[list[list[float]]] = [[] for _ in range(S)]
    for s, sz in enumerate(z.szen):
        tu = time.time()
        e = sz.lagrange(inst.c, 1.0, zeit_rest())
        zeiten["unter"] += time.time() - tu
        z.n_unter += 1
        historie[s].append(list(map(float, e.x)) + [e.yobj])
        for xp, yp in e.pool:
            historie[s].append(list(map(float, xp)) + [yp])

    P = batches(S, k.beta)
    tau = len(P)
    t_next, seit_benders, it, abbruch = 0, 0, 0, None
    while abbruch is None:
        if uhr() >= k.zeitlimit:
            abbruch = "zeit"
            break
        it += 1
        tm = time.time()
        ms.md.optimize()
        zeiten["master"] += time.time() - tm
        x, theta = ms.werte()
        xl, thl = x.tolist(), theta.tolist()

        bearbeitet, geloest, summe, verl_direkt = [], {}, 0.0, 0.0
        basisgroessen, stopp, n_batches = [], False, 0
        for j in range(tau):
            if uhr() > k.zeitlimit:
                break
            b = P[(t_next + j) % tau]
            n_batches += 1
            for s in b:
                if uhr() > k.zeitlimit:
                    break
                bearbeitet.append(s)
                liste = z.steigungen[s]
                n_basis = min(k.K, len(liste))
                tb = time.time()
                wert, gewaehlt, am_limit = _basis_mip(z.env, liste, n_basis, historie[s], xl, thl[s], k.alpha, m,
                                                      k.basis_zeit)
                zeiten["basis_mip"] += time.time() - tb
                zeiten["basis_limit"] += am_limit
                if wert <= k.tol * (abs(thl[s]) + 1):
                    continue
                richtungen = [liste[t].copy() for t in gewaehlt]
                basisgroessen.append(len(richtungen))
                zaehler["n_sep"] += 1
                erg = _separation(z, s, richtungen, historie[s], xl, thl[s], k, zeit_rest, zeiten)
                if erg["cut"]:
                    ms.lagrange_cut(s, erg["pi"], erg["pi0"], erg["L"])
                    z.n_cuts += 1
                    v = erg["verletzung"] / erg["pi0"]          # Q̄_s(π_s,1) − π_sᵀx̂ − θ̂_s mit π_s = π/π0
                    geloest[s] = np.asarray(erg["pi"], dtype=float) / erg["pi0"]
                    summe += float(inst.p[s]) * v
                    verl_direkt += v
            seit_benders += 1
            if summe > k.eps:
                stopp = True
                t_next = (t_next + j + 1) % tau
                break

        n_mittel_it = n_mittel_cuts_it = 0
        verl_mittel = 0.0
        if stopp and k.mittel and geloest:
            pibar = np.mean(np.stack(list(geloest.values())), axis=0)
            fertig = set(bearbeitet)
            zeilen = []
            for s in range(S):
                if s in fertig:
                    continue
                if uhr() > k.zeitlimit:
                    break
                H = np.asarray(historie[s], dtype=float)
                vorhersage = float(np.min(H[:, :m] @ pibar + H[:, m]) - pibar @ x - theta[s])  # obere Schranke
                tu = time.time()
                e = z.szen[s].lagrange(pibar, 1.0, zeit_rest())
                dt_milp = time.time() - tu
                zeiten["unter"] += dt_milp
                zeiten["mittel"] += dt_milp
                z.n_unter += 1
                n_mittel_it += 1
                historie[s].append(list(map(float, e.x)) + [e.yobj])
                for xp, yp in e.pool:
                    historie[s].append(list(map(float, xp)) + [yp])
                v = float(e.schranke - pibar @ x - theta[s])
                drin = v >= k.tol * (abs(thl[s]) + 1)
                if drin:
                    ms.lagrange_cut(s, pibar, 1.0, e.schranke)
                    z.n_cuts += 1
                    n_mittel_cuts_it += 1
                    verl_mittel += v
                zeilen.append([s, round(vorhersage, 6), round(v, 6), round(dt_milp, 4), int(drin)])
            zaehler["n_mittel"] += n_mittel_it
            zaehler["n_mittel_cuts"] += n_mittel_cuts_it
            if protokoll is not None:
                with open(protokoll, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(dict(it=it, n_geloest=len(geloest), norm_pibar=float(np.abs(pibar).sum()),
                                             spalten=["s", "vorhersage", "verletzung", "milp_zeit", "eingefuegt"],
                                             zeilen=zeilen)) + "\n")

        if not stopp and uhr() <= k.zeitlimit:
            abbruch = "kein_cut"                 # voller Durchlauf am selben x̂ ohne Auslösen des Kriteriums
        if (seit_benders >= tau or abbruch is not None) and uhr() < k.zeitlimit:
            benders()
            seit_benders = 0
        tm = time.time()
        ms.md.optimize()
        zeiten["master"] += time.time() - tm
        lb = ms.md.ObjVal
        schranken.append(lb)
        schranken_zeit.append(uhr())
        verlauf.append(dict(runde=it, zeit=uhr(), lb=lb, cuts=len(geloest), szenarien=len(bearbeitet),
                            batches=n_batches, basis_mittel=(sum(basisgroessen) / len(basisgroessen))
                            if basisgroessen else 0, n_cuts=z.n_cuts, n_unter=z.n_unter, mittel_milps=n_mittel_it,
                            mittel_cuts=n_mittel_cuts_it, verl_direkt=verl_direkt, verl_mittel=verl_mittel,
                            **zaehler, **dict(zeiten)))
        if abbruch is None and uhr() >= k.zeitlimit:
            abbruch = "zeit"

    ergebnis = dict(instanz=inst.name, wirt="L&G", verfahren=k.name(), konfig=asdict(k), lp_schranke=lp_schranke,
                    lb=verlauf[-1]["lb"] if verlauf else lp_schranke, zeit=uhr(), aufbauzeit=z.aufbauzeit,
                    runden=it, abbruch=abbruch, batches=dict(kappa=len(P[0]), tau=tau), verlauf=verlauf,
                    schranken=schranken, schranken_zeit=schranken_zeit)
    if ausgabe is not None:
        _schreiben(ausgabe, ergebnis)
    return ergebnis
