"""Wirt von NLrb, Neural Lagrangian cuts by ranked batch (Beschluss 03.12.2026, Protokoll `reihung/PROTOKOLL.md`).

Gerüst wie Lbb (`sslp_wirte.lg`, Luo & Gao Alg. 3.1, Festlegungen [L1]–[L4]): Batches der Größe κ = ⌊β·|S|⌋, Master
neu, sobald die in dieser Iteration gelösten Szenarien zusammen eine positive Verletzung haben (ε = 0), Benders-
Nachziehen einmal je τ = ⌈|S|/κ⌉ bearbeitete Batches, kein Frühabbruch, Ende nach einem vollen Durchlauf ohne Cut
am selben x̂ oder am Zeitlimit. Separationskern wie RLS (RstrMIP-Basis K = 10, δ = 0,5, α = 1).

Neu (je Iteration, Anker x̂, θ̂ aus dem Master):
1. **Vorschlag** λ'_s für jedes Szenario (später Netz, hier Orakel λ*, gestört mit σ).
2. **Reihung** nach der Vorhersage ĥ_s = min_p(λ'_sᵀx_p + y_p) − λ'_sᵀx̂ − θ̂_s aus dem inneren Modell von s (obere
   Schranke der Verletzung bei λ'_s, kein MILP). Die Batches sind die Abschnitte der Reihung, oberster zuerst.
3. Je Szenario des Batches: RstrMIP wählt die Basis (nur noch dafür, kein Ausschluss), dann **zentrierte Suche Z3**
   um λ'_s (`sslp_wirte.zentriert`). Der Cut ist der beste ausgewertete Punkt, Achsenabschnitt ObjBound (gültig).
4. Bringt ein Batch keinen Cut, folgt der nächste Batch der Reihung am selben x̂.

Orakel statt Netz (nur Prüfung, nicht Verfahren): Die Uhr steht während der Suchen. Ein frisches λ* bekommt jedes
Szenario, bevor es separiert wird. Für die Reihung wird λ* aller Szenarien erneuert, sobald seit der letzten
Erneuerung |S| Szenarien bearbeitet wurden (einmal je Durchlauf; anfangs sofort); dazwischen reiht das zuletzt
gerechnete λ'. Ein Netz schlüge jede Iteration frisch vor; die Reihung ist hier also eher schlechter als mit Netz.

Vorschlag ohne Orakel (Schalter `vorschlag_uhr`, 10.12.2026): `orakel` darf auch ein Modell sein (Ridge,
`netz_sslp.ridge_online.RidgeVorschlag`); dann zählt seine Zeit auf der Wirtsuhr (`zeiten["vorschlag"]`).

Ablationen (Schalter): `reihung = False` (A1) nimmt die festen Lbb-Batches reihum statt der Reihung, die Suche bleibt
Z3 um λ'; `suche = "rls"` (A2) reiht wie oben, separiert aber wie Lbb (RstrMIP mit Ausschluss bei Vorhersage ≤ tol,
RLS-Suche ohne Vorschlag). Beides aus ist Lbb selbst.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from sslp_wirte.benders import Zustand
from sslp_wirte.cl import KonfigCL, _basis_mip, _schreiben, _separation
from sslp_wirte.daten import Instanz
from sslp_wirte.paper_stopp import PaperStopp
from sslp_wirte.zentriert import zentrierte_separation


@dataclass
class KonfigR(KonfigCL):
    beta: float = 0.05           # Batchgröße κ = ⌊β·|S|⌋ (Lbb: 5 %)
    eps: float = 0.0             # Schwelle ε des Stoppkriteriums ([L1] wie Lbb)
    reihung: bool = True         # False: Lbb-Batches reihum (Ablation A1)
    suche: str = "zentriert"     # "zentriert" (Z3 um λ') oder "rls" (Ablation A2: Lbb-Separation ohne Vorschlag)
    orakel_pool: int = 4         # Prozesse für das Orakel (nur Ausführung)
    orakel_budget: float = 120.0  # Zeitbudget je λ*-Suche in s
    orakel_sigma: float = 0.0    # Störung von λ* im slog-Maß
    orakel_start: str = "cache"  # "cache": Suche ab dem letzten exakten λ* von s; "lp": wie C&L IterativeLag
    vorschlag_uhr: bool = False  # True: Zeit des Vorschlags zählt auf der Wirtsuhr (Ridge/Netz statt Orakel, 10.12.)
    # Ende nur zur Ausführung mit Orakel (Nutzerentscheid 03.12.2026, Protokoll „Ende der neuen Arme“): Lücke zu z*
    # in % erreicht (Prüfung nach jeder Iteration) oder Wandzeit in s überschritten; None = aus
    z_stern: float | None = None
    ziel_luecke: float | None = None
    wand_max: float | None = None
    paper_stopp: bool = False    # Wirt endet am Paper-Stand (`sslp_wirte.paper_stopp`, |S|=200-Lauf 18.12.)

    def name(self) -> str:
        return (f"R_{'reih' if self.reihung else 'zykl'}_{self.suche}_b{self.beta:g}_e{self.eps:g}"
                f"_s{self.orakel_sigma:g}_{self.orakel_start}_" + super().name())


def reihung_lag(inst: Instanz, konfig: KonfigR, orakel, ausgabe: Path | None = None,
                null_ersatzskala: bool = False) -> dict:
    """Wurzel nach dem Reihungsverfahren; Rückgabe und Ausgabe im Format von `lg.lg_lag` (eine Verlaufszeile je
    Iteration). Mit `ausgabe` zusätzlich `reihung.jsonl` (je Iteration: Separationen und Orakelsuchen).
    `null_ersatzskala`: Weiche der zentrierten Suche bei λ' = 0 (`sslp_wirte.zentriert`, Standard aus). Bewusst kein
    Feld von `KonfigR`: ein neues Feld änderte `asdict` und damit gespeicherte Aufträge laufender Pakete."""
    k = konfig
    assert k.suche in ("zentriert", "rls") and k.orakel_start in ("cache", "lp")
    assert k.reihung or k.suche == "zentriert", "reihum + RLS ist Lbb selbst (Arm lg)"
    z = Zustand.aufbauen(inst, threads=k.threads, f32=k.f32)
    ms, m, S = z.master, inst.m, inst.S
    t0 = time.time()
    zeiten = dict(master=0.0, benders=0.0, cut_lp=0.0, basis_mip=0.0, unter=0.0, basis_limit=0, mittel=0.0,
                  orakel=0.0, reihung=0.0, vorschlag=0.0)
    zaehler = dict(n_sep=0, n_orakel=0, n_orakel_ohne=0, n_auffrischung=0, n_ohne_vorschlag=0, n_rstr_aus=0)
    protokoll = None
    if ausgabe is not None:
        ausgabe.parent.mkdir(parents=True, exist_ok=True)
        protokoll = ausgabe.parent / "reihung.jsonl"
        protokoll.unlink(missing_ok=True)
        (ausgabe.parent / "verlauf.jsonl").unlink(missing_ok=True)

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
    pstopp = PaperStopp(S, lp_schranke) if (k.paper_stopp or k.nachlauf is not None) else None
    regel_zeit = None
    verlauf = []

    # inneres Modell mit voller Information (π = c, π0 = 1), wie C&L und Lbb
    historie: list[list[list[float]]] = [[] for _ in range(S)]
    z.historie = historie
    for s, sz in enumerate(z.szen):
        tu = time.time()
        e = sz.lagrange(inst.c, 1.0, zeit_rest())
        zeiten["unter"] += time.time() - tu
        z.n_unter += 1
        historie[s].append(list(map(float, e.x)) + [e.yobj])
        for xp, yp in e.pool:
            historie[s].append(list(map(float, xp)) + [yp])

    kappa = max(1, math.floor(k.beta * S + 1e-9))
    tau = math.ceil(S / kappa)
    feste = [list(range(i, min(i + kappa, S))) for i in range(0, S, kappa)]     # Lbb-Batches (A1)
    vorschlag: dict[int, np.ndarray | None] = {}     # λ'_s (gestört), zuletzt gerechnet
    exakt: dict[int, np.ndarray] = {}                # exaktes λ*_s, nur Start der nächsten Suche
    seit_auffr = S                                   # erzwingt die Erneuerung in Iteration 1
    t_next, seit_benders, it, abbruch = 0, 0, 0, None

    def vorhersage(s: int, lam, x, theta) -> float:
        if lam is None:
            return -float("inf")
        H = np.asarray(historie[s], dtype=float)
        return float(np.min(H[:, :m] @ lam + H[:, m]) - lam @ x - theta[s])

    def fragen(szen: list[int], x, theta, zeilen: list) -> None:
        to = time.time()
        aus = orakel([(s, x.copy(), float(theta[s]), [list(h) for h in historie[s]],
                       exakt.get(s) if k.orakel_start == "cache" else None) for s in szen])
        zeiten["vorschlag" if k.vorschlag_uhr else "orakel"] += time.time() - to
        for s in szen:
            r = aus[s]
            if r["pi"] is not None:
                vorschlag[s] = np.asarray(r["pi"], dtype=float)
                exakt[s] = np.asarray(r["pi_exakt"], dtype=float)
                zaehler["n_orakel"] += 1
            else:                                    # kein λ*: alter Vorschlag bleibt (falls vorhanden)
                zaehler["n_orakel_ohne"] += 1
            zeilen.append([s, int(r["pi"] is not None), None if r["h"] is None else round(float(r["h"]), 6),
                           r["milps"], round(r["zeit"], 3), r["grund"]])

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
        orakel_zeilen, sep_zeilen = [], []
        frisch: set[int] = set()                     # Szenarien mit λ' an diesem x̂
        auffr = False

        if k.reihung and seit_auffr >= S:
            fragen(list(range(S)), x, theta, orakel_zeilen)
            frisch = set(range(S))
            seit_auffr, auffr = 0, True
            zaehler["n_auffrischung"] += 1
        if k.reihung:
            tr = time.time()
            reih = {s: vorhersage(s, vorschlag.get(s), x, theta) for s in range(S)}
            folge = sorted(range(S), key=lambda s: (-reih[s], s))
            zeiten["reihung"] += time.time() - tr
            plan = [folge[i:i + kappa] for i in range(0, S, kappa)]
        else:
            reih = {}
            plan = [feste[(t_next + j) % tau] for j in range(tau)]

        bearbeitet, geloest, summe, basisgroessen, stopp, n_batches = [], 0, 0.0, [], False, 0
        for j, b in enumerate(plan):
            if uhr() > k.zeitlimit:
                break
            n_batches += 1
            if k.suche == "zentriert":
                fehlt = [s for s in b if s not in frisch]
                if fehlt:
                    fragen(fehlt, x, theta, orakel_zeilen)
                    frisch.update(fehlt)
            for s in b:
                if uhr() > k.zeitlimit:
                    break
                bearbeitet.append(s)
                seit_auffr += 1
                liste = z.steigungen[s]
                tb = time.time()
                wert, gewaehlt, am_limit = _basis_mip(z.env, liste, min(k.K, len(liste)), historie[s], xl, thl[s],
                                                      k.alpha, m, k.basis_zeit)
                zeiten["basis_mip"] += time.time() - tb
                zeiten["basis_limit"] += am_limit
                richtungen = [liste[t].copy() for t in gewaehlt]
                lam = vorschlag.get(s)
                vh = vorhersage(s, lam, x, theta) if k.suche == "zentriert" else None
                if k.suche == "rls" or lam is None:
                    if lam is None and k.suche == "zentriert":
                        zaehler["n_ohne_vorschlag"] += 1
                    if wert <= k.tol * (abs(thl[s]) + 1):        # Lbb [L2]: Separation nur bei Vorhersage > tol
                        zaehler["n_rstr_aus"] += 1
                        sep_zeilen.append([s, j, round(reih.get(s, float("nan")), 6), None, round(wert, 6), 0, "rstr",
                                           None, None, 0])
                        continue
                    erg = _separation(z, s, richtungen, historie[s], xl, thl[s], k, zeit_rest, zeiten)
                    h_start = None
                else:
                    erg = zentrierte_separation(z, s, richtungen, -lam, historie[s], xl, thl[s], k, zeit_rest, zeiten,
                                                "Z3", null_ersatzskala=null_ersatzskala)
                    h_start = erg["h_start"]
                basisgroessen.append(len(richtungen))
                zaehler["n_sep"] += 1
                v = None
                if erg["cut"]:
                    ms.lagrange_cut(s, erg["pi"], erg["pi0"], erg["L"])
                    z.n_cuts += 1
                    geloest += 1
                    v = erg["verletzung"] / erg["pi0"]          # Verletzung des Cuts bei π0 = 1
                    summe += float(inst.p[s]) * v
                r = reih.get(s)
                sep_zeilen.append([s, j, None if r is None or not math.isfinite(r) else round(r, 6),
                                   None if vh is None or not math.isfinite(vh) else round(vh, 6), round(wert, 6),
                                   erg["schritte"], erg["grund"], None if h_start is None else round(h_start, 6),
                                   None if v is None else round(v, 6), int(bool(erg["cut"]))])
            seit_benders += 1
            if summe > k.eps:
                stopp = True
                if not k.reihung:
                    t_next = (t_next + j + 1) % tau
                break

        if not stopp and uhr() <= k.zeitlimit:
            abbruch = "kein_cut"                 # voller Durchlauf am selben x̂ ohne Cut
        if (seit_benders >= tau or abbruch is not None) and uhr() < k.zeitlimit:
            benders()
            seit_benders = 0
        tm = time.time()
        ms.md.optimize()
        zeiten["master"] += time.time() - tm
        lb = ms.md.ObjVal
        schranken.append(lb)
        schranken_zeit.append(uhr())
        verlauf.append(dict(runde=it, zeit=uhr(), lb=lb, cuts=geloest, szenarien=len(bearbeitet), batches=n_batches,
                            basis_mittel=(sum(basisgroessen) / len(basisgroessen)) if basisgroessen else 0,
                            n_cuts=z.n_cuts, n_unter=z.n_unter, auffrischung=int(auffr), **zaehler, **dict(zeiten)))
        haken = getattr(orakel, "iteration", None)       # Paket BNC: Mischform-Vorschlag zählt Phasen mit (sonst keiner)
        if haken is not None:
            haken(verlauf[-1], lp_schranke)
        if protokoll is not None:
            # laufende Dokumentation (Regel 04.12.2026): Schranke, Uhren und Zähler je Iteration sofort auf die Platte
            with open(ausgabe.parent / "verlauf.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(verlauf[-1], wand=time.time() - t0), default=float) + "\n")
                fh.flush()
            with open(protokoll, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(
                    it=it, auffrischung=int(auffr),
                    spalten=["s", "batch", "h_reihung", "h_frisch", "h_rstrmip", "milps", "grund", "h_start",
                             "verletzung", "cut"], zeilen=sep_zeilen,
                    orakel_spalten=["s", "lambda_stern", "h_stern", "milps", "zeit", "grund"],
                    orakel=orakel_zeilen)) + "\n")
        if pstopp is not None and pstopp.schritt(len(bearbeitet), lb) and abbruch is None:
            if k.paper_stopp:
                abbruch = "paper"
            else:                                # Nachlauf: Restbudget nach der Paper-Regel statt Stopp
                regel_zeit = uhr()
                k.zeitlimit = min(k.zeitlimit, regel_zeit + k.nachlauf)
        if abbruch is None and uhr() >= k.zeitlimit:
            abbruch = "zeit"
        if abbruch is None and k.ziel_luecke is not None and k.z_stern is not None \
                and 100 * (k.z_stern - lb) / abs(k.z_stern) <= k.ziel_luecke:
            abbruch = "ziel"
        if abbruch is None and k.wand_max is not None and time.time() - t0 >= k.wand_max:
            abbruch = "wand"

    ergebnis = dict(instanz=inst.name, wirt="Reihung", verfahren=k.name(), konfig=asdict(k), lp_schranke=lp_schranke,
                    lb=verlauf[-1]["lb"] if verlauf else lp_schranke, zeit=uhr(), wandzeit=time.time() - t0,
                    aufbauzeit=z.aufbauzeit, runden=it, abbruch=abbruch, batches=dict(kappa=kappa, tau=tau),
                    verlauf=verlauf, schranken=schranken, schranken_zeit=schranken_zeit, regel_zeit=regel_zeit)
    if ausgabe is not None:
        _schreiben(ausgabe, ergebnis)
    return ergebnis
