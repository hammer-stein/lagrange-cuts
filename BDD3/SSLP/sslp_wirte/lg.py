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

Modifikationen der λ̄-Phase (Schritt 3, Protokoll): `sicher` (kein MILP, wenn die Vorhersage aus dem inneren Modell,
eine obere Schranke der Verletzung, unter der Annahmeschwelle liegt; verlustfrei), `mittel_zeit` (M1, Zeitlimit je
λ̄-MILP, Achsenabschnitt = ObjBound), `mittel_anteil` mit `mittel_auswahl` „zufall“ (M2) oder „vorhersage“ (M3),
`beta` (M4).

Startpunkt der λ̄-MILPs (Folgelauf nach Schritt 3, `mittel_modell`): „gemeinsam“ (S0, bisher) löst λ̄-MILP und
Separation von s im selben Gurobi-Modell, jedes startet also von der letzten Lösung dieses Modells, egal wofür.
„getrennt“ (S1) gibt den λ̄-MILPs je Szenario ein eigenes Modell (Kopie): Die Separation startet wie bei Lbb nur von
eigenen Lösungen, das λ̄-MILP von s von seiner Lösung zum letzten λ̄. „start“ (S2) wie S1, dazu als MIP-Start der Punkt
p* = argmin_p (λ̄ᵀx_p + y_p) des inneren Modells von s, also der Punkt, der die Vorhersage liefert. Startpunkte bleiben
szenarioeigen; der Achsenabschnitt bleibt die ObjBound, die Gültigkeit also unverändert.

Orakel (Schritt 4, `orakel`): Auswahl der Szenarien wie ohne Orakel (Vorhersage mit λ̄, sichere Regel, Top-k). Für
die ausgewählten Szenarien rechnet `orakel` (aufrufbar, z. B. `mittel_cuts.orakel.Orakel`) λ* bei angehaltener Uhr;
das Cut-MILP läuft dann bei λ* statt λ̄ mit laufender Uhr (Achsenabschnitt = ObjBound, gültig). Liefert das Orakel
kein λ*, bleibt λ̄. Die Orakelzeit steht in `zeiten["orakel"]` und zählt weder zum Zeitlimit noch zu den
Zeitstempeln.

Orakel für alle (Schritt 4b, `orakel_auswahl = "alle"`): λ* für **jedes** unbearbeitete Szenario (Uhr steht), dann
Vorhersage, sichere Regel und Top-k mit der Steigung des Orakels statt λ̄, also so, wie das Verfahren später mit
der Steigung eines Netzes auswählt. Das Orakel kann λ* gestört liefern (`orakel_sigma`, Störung im Orakel).
"""
from __future__ import annotations

import json
import math
import time
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .benders import Zustand
from .cl import KonfigCL, _basis_mip, _schreiben, _separation
from .daten import Instanz
from .paper_stopp import PaperStopp


@dataclass
class KonfigLG(KonfigCL):
    beta: float = 0.05           # Batchgröße κ = ⌊β·|S|⌋ (L&G: RstrMIP-Lbb(5 %))
    eps: float = 0.0             # Schwelle ε des Stoppkriteriums [L1]
    mittel: bool = False         # Mittel-Cuts für unbearbeitete Szenarien (Def. 4.3)
    # Modifikationen der λ̄-Phase (Schritt 3, Protokoll): nur wirksam mit mittel=True
    sicher: bool = False         # M3 sicher: kein MILP, wenn die Vorhersage (obere Schranke) ≤ tol·(|θ̂_s|+1)
    mittel_zeit: float | None = None   # M1: Zeitlimit je λ̄-MILP in s (Achsenabschnitt = ObjBound, bleibt gültig)
    mittel_anteil: float = 1.0   # M2/M3: Anteil der Kandidaten (nach der sicheren Regel), der ein MILP bekommt
    mittel_auswahl: str = "zufall"     # "zufall" (M2) oder "vorhersage" (M3 Top-k)
    seed: int = 0                # Zufallsauswahl M2: Generator aus (seed, Instanzname, Iteration)
    mittel_modell: str = "gemeinsam"   # Startpunkt der λ̄-MILPs: "gemeinsam" (S0), "getrennt" (S1), "start" (S2)
    orakel: bool = False         # Schritt 4: Steigung λ* aus dem Orakel statt λ̄ (Uhr steht während der Suche)
    paper_stopp: bool = False    # Wirt endet am Paper-Stand (`paper_stopp.PaperStopp`, |S|=200-Lauf 18.12.)
    orakel_pool: int = 8         # Prozesse für das Orakel (nur Ausführung, nicht Verfahren)
    orakel_budget: float = 120.0       # Zeitbudget je λ*-Suche in s (wie die Orakel-Labels)
    orakel_auswahl: str = "lambda_bar"  # "lambda_bar" (Schritt 4) oder "alle" (Schritt 4b: λ* für alle, Auswahl nach ĥ(λ*))
    orakel_sigma: float = 0.0    # Störung von λ* im slog-Maß (Schritt 4b; die Störung rechnet das Orakel selbst)
    laufend: bool = False        # laufende Dokumentation: verlauf.jsonl je Iteration und Ausgabe (README-Regel 04.12.)

    def name(self) -> str:
        n = f"LG_b{self.beta:g}_e{self.eps:g}" + ("_mittel" if self.mittel else "")
        if self.mittel:
            n += ("_sicher" if self.sicher else "") + (f"_t{self.mittel_zeit:g}" if self.mittel_zeit else "")
            if self.mittel_anteil < 1:
                n += f"_{'z' if self.mittel_auswahl == 'zufall' else 'v'}{self.mittel_anteil:g}"
            n += {"gemeinsam": "", "getrennt": "_g", "start": "_gs"}[self.mittel_modell]
            if self.orakel:
                n += "_orakel" + ("_alle" if self.orakel_auswahl == "alle" else "")
                n += f"_s{self.orakel_sigma:g}" if self.orakel_sigma else ""
        return n + "_" + super().name()


def batches(S: int, beta: float) -> list[list[int]]:
    kappa = max(1, math.floor(beta * S + 1e-9))
    return [list(range(i, min(i + kappa, S))) for i in range(0, S, kappa)]


def _orakel_fragen(orakel, szen: list[int], x, theta, historie, pibar, zeiten: dict, zaehler: dict,
                   zeilen: list) -> dict:
    """λ* für die Szenarien `szen` bei angehaltener Uhr (parallel im Orakel); zählt und protokolliert."""
    to = time.time()
    aus = orakel([(s, x.copy(), float(theta[s]), [list(h) for h in historie[s]], pibar.copy()) for s in szen])
    zeiten["orakel"] += time.time() - to
    for s in szen:
        r = aus[s]
        neu = r["pi"] is not None
        zaehler["n_orakel" if neu else "n_orakel_ohne"] += 1
        zeilen.append([s, int(neu), None if r["h"] is None else round(float(r["h"]), 6), r["milps"],
                       round(r["zeit"], 3), r["grund"]])
    return aus


def lg_lag(inst: Instanz, konfig: KonfigLG, ausgabe: Path | None = None, zustand: Zustand | None = None,
           orakel=None) -> dict:
    """Wurzel nach L&G; Rückgabe und Ausgabe im Format von `cl.rstr_lag` (eine Verlaufszeile je Iteration).
    Mit `ausgabe` zusätzlich `mittel.jsonl` (eine Zeile je Iteration mit Mittel-Cuts). `orakel`: nur mit
    `konfig.orakel`, aufrufbar mit [(s, x̂, θ̂_s, inneres Modell, λ̄)] → {s: {"pi": λ* oder None, …}}."""
    k = konfig
    assert (orakel is not None) == bool(k.orakel and k.mittel), "Orakel genau dann übergeben, wenn konfig.orakel"
    z = zustand or Zustand.aufbauen(inst, threads=k.threads, f32=k.f32)
    ms, m, S = z.master, inst.m, inst.S
    t0 = time.time()
    zeiten = dict(master=0.0, benders=0.0, cut_lp=0.0, basis_mip=0.0, unter=0.0, basis_limit=0, mittel=0.0,
                  orakel=0.0)
    zaehler = dict(n_mittel=0, n_mittel_cuts=0, n_sep=0, n_mittel_sicher_aus=0, n_mittel_auswahl_aus=0,
                   n_mittel_ohne_loesung=0, n_mittel_start=0, n_mittel_start_fehlt=0, n_orakel=0, n_orakel_ohne=0)
    assert k.mittel_modell in ("gemeinsam", "getrennt", "start"), k.mittel_modell
    getrennt = k.mittel and k.mittel_modell != "gemeinsam"
    zweit: list = [None] * S             # λ̄-Modelle je Szenario (S1/S2), bei Bedarf kopiert
    if k.mittel and k.mittel_modell == "start":
        for sz in z.szen:
            sz.speicher = {}
    protokoll = None
    if ausgabe is not None:
        ausgabe.parent.mkdir(parents=True, exist_ok=True)
        protokoll = ausgabe.parent / "mittel.jsonl"
        protokoll.unlink(missing_ok=True)
    datei_verlauf = ausgabe.parent / "verlauf.jsonl" if (k.laufend and ausgabe is not None) else None
    if datei_verlauf is not None:
        datei_verlauf.unlink(missing_ok=True)

    def uhr() -> float:                  # Wirtsuhr: ohne die Zeit des Orakels
        return time.time() - t0 - zeiten["orakel"]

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
    pstopp = PaperStopp(S, lp_schranke) if (k.paper_stopp or k.nachlauf is not None) else None
    regel_zeit = None

    # inneres Modell mit voller Information (π = c, π0 = 1), wie C&L
    historie: list[list[list[float]]] = [[] for _ in range(S)]
    z.historie = historie                # nur zum Lesen nach dem Lauf (Stillstandsprüfung), ändert nichts am Verfahren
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
            offen = [s for s in range(S) if s not in fertig]
            steigung = {s: pibar for s in offen}
            orakel_zeilen = []
            alle = orakel is not None and k.orakel_auswahl == "alle"
            if alle and offen and uhr() <= k.zeitlimit:
                aus = _orakel_fragen(orakel, offen, x, theta, historie, pibar, zeiten, zaehler, orakel_zeilen)
                for s in offen:
                    if aus[s]["pi"] is not None:
                        steigung[s] = np.asarray(aus[s]["pi"], dtype=float)
            # Kandidaten mit Vorhersage aus dem inneren Modell (obere Schranke der Verletzung, ohne MILP); im Modus
            # „alle“ für die Steigung des Orakels (sonst λ̄), wie später für die Steigung eines Netzes
            kand = []
            for s in offen:
                lam = steigung[s]
                H = np.asarray(historie[s], dtype=float)
                werte = H[:, :m] @ lam + H[:, m]
                p_stern = int(np.argmin(werte))
                kand.append((s, float(werte[p_stern]) - lam @ x - theta[s], H[p_stern]))
            n_unbearb = len(kand)
            if k.sicher:                     # verlustfrei: echte Verletzung ≤ Vorhersage ≤ Annahmeschwelle
                kand = [t for t in kand if t[1] > k.tol * (abs(thl[t[0]]) + 1)]
            n_nach_sicher = len(kand)
            if k.mittel_anteil < 1 and kand:
                n_wahl = math.ceil(k.mittel_anteil * len(kand))
                if k.mittel_auswahl == "vorhersage":
                    kand = sorted(kand, key=lambda t: -t[1])[:n_wahl]
                else:
                    rng = np.random.default_rng([k.seed, zlib.crc32(inst.name.encode()), it])
                    kand = [kand[i] for i in sorted(rng.choice(len(kand), size=n_wahl, replace=False))]
            zaehler["n_mittel_sicher_aus"] += n_unbearb - n_nach_sicher
            zaehler["n_mittel_auswahl_aus"] += n_nach_sicher - len(kand)
            if orakel is not None and not alle and kand and uhr() <= k.zeitlimit:
                # Schritt 4: Auswahl nach λ̄, λ* nur für die ausgewählten Szenarien
                aus = _orakel_fragen(orakel, [s for s, _, _ in kand], x, theta, historie, pibar, zeiten, zaehler,
                                     orakel_zeilen)
                for s, _, _ in kand:
                    if aus[s]["pi"] is not None:
                        steigung[s] = np.asarray(aus[s]["pi"], dtype=float)
            for s, vorhersage, punkt in kand:
                if uhr() > k.zeitlimit:
                    break
                tu = time.time()
                modell = z.szen[s]
                if getrennt:
                    if zweit[s] is None:
                        zweit[s] = z.szen[s].zweitmodell()
                    modell = zweit[s]
                    if k.mittel_modell == "start":
                        voll = z.szen[s].speicher.get(z.szen[s].schluessel(punkt[:m], punkt[m]))
                        zaehler["n_mittel_start" if voll is not None else "n_mittel_start_fehlt"] += 1
                        modell.start_setzen(voll)
                limit = zeit_rest() if k.mittel_zeit is None else min(k.mittel_zeit, zeit_rest())
                try:
                    e = modell.lagrange(steigung[s], 1.0, limit)
                except RuntimeError:         # nur mit kurzem Limit denkbar: keine Lösung in der Zeit → kein Cut
                    e = None
                dt_milp = time.time() - tu
                zeiten["unter"] += dt_milp
                zeiten["mittel"] += dt_milp
                z.n_unter += 1
                n_mittel_it += 1
                if e is None:
                    zaehler["n_mittel_ohne_loesung"] += 1
                    zeilen.append([s, round(vorhersage, 6), None, round(dt_milp, 4), 0])
                    continue
                historie[s].append(list(map(float, e.x)) + [e.yobj])
                for xp, yp in e.pool:
                    historie[s].append(list(map(float, xp)) + [yp])
                v = float(e.schranke - steigung[s] @ x - theta[s])
                drin = v >= k.tol * (abs(thl[s]) + 1)
                if drin:
                    ms.lagrange_cut(s, steigung[s], 1.0, e.schranke)
                    z.n_cuts += 1
                    n_mittel_cuts_it += 1
                    verl_mittel += v
                zeilen.append([s, round(vorhersage, 6), round(v, 6), round(dt_milp, 4), int(drin)])
            zaehler["n_mittel"] += n_mittel_it
            zaehler["n_mittel_cuts"] += n_mittel_cuts_it
            if protokoll is not None:
                with open(protokoll, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(dict(it=it, n_geloest=len(geloest), norm_pibar=float(np.abs(pibar).sum()),
                                             n_unbearbeitet=n_unbearb, n_nach_sicher=n_nach_sicher,
                                             spalten=["s", "vorhersage", "verletzung", "milp_zeit", "eingefuegt"],
                                             zeilen=zeilen, **(dict(orakel_spalten=[
                                                 "s", "lambda_stern", "h_stern", "milps", "zeit", "grund"],
                                                 orakel=orakel_zeilen) if orakel is not None else {}))) + "\n")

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
        if datei_verlauf is not None:
            with open(datei_verlauf, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(verlauf[-1]) + "\n")
            print(f"Iteration {it}: Zeit {verlauf[-1]['zeit']:.0f} s, LB {lb}", flush=True)
        if pstopp is not None and pstopp.schritt(len(bearbeitet), lb) and abbruch is None:
            if k.paper_stopp:
                abbruch = "paper"
            else:                                # Nachlauf: Restbudget nach der Paper-Regel statt Stopp
                regel_zeit = uhr()
                k.zeitlimit = min(k.zeitlimit, regel_zeit + k.nachlauf)
        if abbruch is None and uhr() >= k.zeitlimit:
            abbruch = "zeit"

    ergebnis = dict(instanz=inst.name, wirt="L&G", verfahren=k.name(), konfig=asdict(k), lp_schranke=lp_schranke,
                    lb=verlauf[-1]["lb"] if verlauf else lp_schranke, zeit=uhr(), wandzeit=time.time() - t0,
                    aufbauzeit=z.aufbauzeit,
                    runden=it, abbruch=abbruch, batches=dict(kappa=len(P[0]), tau=tau), verlauf=verlauf,
                    schranken=schranken, schranken_zeit=schranken_zeit, regel_zeit=regel_zeit)
    if ausgabe is not None:
        _schreiben(ausgabe, ergebnis)
    return ergebnis
