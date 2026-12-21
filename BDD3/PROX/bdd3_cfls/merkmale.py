"""Allgemeines Merkmalsrezept (Ablaufplan BDD3/Netz/MD/ablaufplan-paper.md, Grundansatz 6; P0.5 Schritt 2).

Eine Merkmalsfunktion für Training und Einsatz: Der Datensatz-Bau liest den Zustand aus den Ankerdateien eines Laufs
(`zustaende_aus_lauf`), der Solver schneidet denselben Zustand im Lauf mit (`Verlauf`, `zustand_online`). Beide
rufen `gruppen` bzw. `eingaben` auf; der Test `test_15_merkmale.py` prüft, dass beide Wege gleich sind.

Vorhersagezeitpunkt: in Phase 3 (Lagrange) nach dem SB-Solve bei lambda_hat am aktuellen Anker, vor dem ersten
Schritt der Suche (dort, wo Startregel bzw. Netz lambda^1 setzen). Bekannt sind dann das Kopie-LP am Anker, der
SB-Punkt z_SB, der erzeugende Master und alles von früheren Ankern.

Konventionen (Grundansatz 6): nur Größen ohne zusätzlichen Solve; alles mit Einheit eines Multiplikators oder von
Kosten wird durch Q_s^LP / n geteilt; je Variable der ersten Stufe ein Token, globale Größen werden an jedes Token
angehängt. Gruppe F (lambda_ref, lambda_hat, Anker y^k) ist immer dabei; alle übrigen Spalten sind einzeln
Kandidaten für die Variablenauswahl P1.1. Die Gruppen gliedern das Rezept nur (Spaltennamen „Gruppe:Name“, Bericht).
y^k gehört fest zu F: Das Netz korrigiert nur die gebrochenen Koordinaten, sieht aber alle Variablen; welche
Variablen ganzzahlig sind, prägt die Lage, in der die gebrochenen korrigiert werden (P0.5 Konvention 12).

Die Kopplungsstruktur ist je Problemklasse eine eigene Klasse (`KopplungCFL`); SNIP und SSLP folgen in P6.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

GRUPPEN = ("F", "K", "A", "T", "Q", "L", "M", "H", "G")   # Gliederung des Rezepts (Spaltennamen, Bericht)
# Spaltennamen je Gruppe: (je Token, global)
SPALTEN = {
    "F": (("lam_ref", "lam_hat", "y_anker"), ()),
    "K": (("kosten",), ()),
    "A": (("y_master", "schranke_unten", "schranke_oben"), ()),
    "T": (("kopplung",), ()),
    "Q": (("kosten2_mittel", "kosten2_min"), ()),
    "L": (("auslastung", "kopplungsdual"), ()),
    "M": (("master_steigung", "master_rc"), ("theta_rel", "master_cuts_da")),
    "H": (("vorige_cut", "vorige_prox", "z_anteil", "sb_abstand"), ("vorige_cut_da", "vorige_prox_da", "log_punkte")),
    "G": ((), ("log_q", "szenariolast", "offen_anteil", "log_anker", "log_n")),
}
EPS_Q = 1e-9


@dataclass
class Zustand:
    """Alles, was zum Vorhersagezeitpunkt für Szenario s am Lagrange-Anker k bekannt ist."""
    s: int
    k: int                          # Nummer des Lagrange-Ankers (1, 2, ...)
    y: np.ndarray                   # Anker y^k (nach Einrasten)
    y_master: np.ndarray            # roher Masterpunkt
    theta_s: float                  # theta_s des erzeugenden Masters
    lam_hat: np.ndarray             # LP-Dual der Kopie
    lam_ref: np.ndarray             # Vermutung des Wirts
    q_lp: float                     # Q_s^LP am Anker
    last: np.ndarray                # Kopplungslast je Variable im Kopie-LP (CFL: sum_j x_ij)
    mu: np.ndarray                  # Dual der Kopplungszeile je Variable (CFL: Kapazitätsdual)
    z_sb: np.ndarray                # SB-Punkt am aktuellen Anker (Oracle bei lambda_hat)
    master_steigung: np.ndarray | None   # mit Master-Dualen gewichtete Steigung der Cuts des Szenarios
    rc_y: np.ndarray | None         # reduzierte Kosten von y im Master
    vorige_cut: np.ndarray | None   # Steigung des zuletzt gewählten Cuts des Szenarios (früherer Anker)
    vorige_prox: np.ndarray | None  # letztes lambda der Suche am vorigen Lagrange-Anker
    z_summe: np.ndarray             # Summe früherer Oracle-Punkte des Szenarios
    z_anzahl: int


# ---------------------------------------------------------------------------
# Kopplungsstruktur je Problemklasse
# ---------------------------------------------------------------------------
class KopplungCFL:
    """CFL-S: y_i koppelt über die Kapazitätszeile sum_j x_ij <= u_i y_i; Zweitstufenvariablen der Kopplungszeile
    von i sind x_ij mit Kosten c_ij, gewichtet mit der Nachfrage d_j (rechte Seite ihrer Bedarfszeile)."""

    def __init__(self, inst):
        self.inst = inst
        self.kosten1 = np.asarray(inst.f, float)
        self.cbar = float(np.mean(inst.c))

    def kopplung(self, s: int) -> np.ndarray:
        d = self.inst.d[s]
        return self.inst.u / max(float(d.sum()), EPS_Q)

    def kosten2(self, s: int) -> tuple[np.ndarray, np.ndarray]:
        c, d = self.inst.c, self.inst.d[s]
        pos = d > 0
        mittel = (c @ d) / max(float(d.sum()), EPS_Q)
        minimum = c[:, pos].min(axis=1) if pos.any() else np.zeros(self.inst.n)
        return mittel / self.cbar, minimum / self.cbar

    def lp_zustand(self, y: np.ndarray, last: np.ndarray, mu: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        cap = self.inst.u * y
        ausl = np.where(cap > 0, last / np.where(cap > 0, cap, 1.0), 0.0)
        return ausl, mu * self.inst.u        # Dual mal Kapazität: Kosteneinheit, wird mit n/Q normiert

    def szenariolast(self, s: int, y: np.ndarray) -> float:
        cap = float(self.inst.u @ y)
        return float(self.inst.d[s].sum()) / cap if cap > 0 else 1e3

    @staticmethod
    def last_aus_x(n: int, m: int, x_idx: np.ndarray, x_val: np.ndarray) -> np.ndarray:
        return np.bincount(np.asarray(x_idx) // m, weights=np.asarray(x_val, float), minlength=n)


def kopplung_fuer(inst):
    return KopplungCFL(inst)


# ---------------------------------------------------------------------------
# Merkmale
# ---------------------------------------------------------------------------
def gruppen(inst, z: Zustand, kopplung=None) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Je Gruppe (Token-Merkmale n x k, globale Merkmale g)."""
    kp = kopplung or kopplung_fuer(inst)
    n = inst.n
    sk = n / max(z.q_lp, EPS_Q)                       # Normierung: geteilt durch Q_s^LP / n
    null = np.zeros(n)
    m2, mmin = kp.kosten2(z.s)
    ausl, kdual = kp.lp_zustand(z.y, z.last, z.mu)
    ms = null if z.master_steigung is None else z.master_steigung * sk
    rc = null if z.rc_y is None else np.nan_to_num(z.rc_y) * sk
    vc = null if z.vorige_cut is None else (z.vorige_cut - z.lam_hat) * sk
    vp = null if z.vorige_prox is None else (z.vorige_prox - z.lam_hat) * sk
    za = z.z_summe / z.z_anzahl if z.z_anzahl > 0 else null
    out = {
        "F": (np.stack([z.lam_ref * sk, z.lam_hat * sk, z.y], 1), np.zeros(0)),
        "K": (kp.kosten1[:, None] * sk, np.zeros(0)),
        "A": (np.stack([z.y_master, null, null + 1.0], 1), np.zeros(0)),
        "T": (kp.kopplung(z.s)[:, None], np.zeros(0)),
        "Q": (np.stack([m2, mmin], 1), np.zeros(0)),
        "L": (np.stack([ausl, kdual * sk], 1), np.zeros(0)),
        "M": (np.stack([ms, rc], 1), np.array([z.theta_s / max(z.q_lp, EPS_Q), float(z.master_steigung is not None)])),
        "H": (np.stack([vc, vp, za, z.y - z.z_sb], 1),
              np.array([float(z.vorige_cut is not None), float(z.vorige_prox is not None), np.log1p(z.z_anzahl)])),
        "G": (np.zeros((n, 0)), np.array([np.log10(max(z.q_lp, EPS_Q)), kp.szenariolast(z.s, z.y),
                                          float(z.y.sum()) / n, np.log1p(z.k), np.log10(n)])),
    }
    for g, (tok, glob) in out.items():
        assert tok.shape == (n, len(SPALTEN[g][0])) and glob.shape == (len(SPALTEN[g][1]),), g
    return out


def eingaben(inst, z: Zustand, kopplung=None) -> tuple[np.ndarray, np.ndarray]:
    """Alle Merkmale in fester Reihenfolge (Spalten wie `spalten()`) -> (Token n x d, global g)."""
    gr = gruppen(inst, z, kopplung)
    return (np.concatenate([gr[g][0] for g in GRUPPEN], axis=1), np.concatenate([gr[g][1] for g in GRUPPEN]))


def spalten() -> tuple[list[str], list[str]]:
    """Namen aller Token- und globalen Spalten, „Gruppe:Name“, in der Reihenfolge von `eingaben`."""
    return ([f"{g}:{c}" for g in GRUPPEN for c in SPALTEN[g][0]], [f"{g}:{c}" for g in GRUPPEN for c in SPALTEN[g][1]])


def kandidaten() -> list[str]:
    """Kandidaten der Variablenauswahl P1.1: alle Spalten außer Gruppe F (die ist immer Eingabe)."""
    ts, gs = spalten()
    return [c for c in ts + gs if not c.startswith("F:")]


def lam_ref_fuer(start: str | None, lam_hat: np.ndarray, vorige_lagrange: np.ndarray | None) -> np.ndarray:
    """Vermutung des Wirts (Grundansatz 2): Warmstart = Steigung des am vorigen Lagrange-Anker gewählten Cuts,
    sonst (PROX pur, Alle Cuts, Warmstart ohne vorigen Cut) lambda_hat."""
    if start == "vorige" and vorige_lagrange is not None:
        return np.asarray(vorige_lagrange, float).copy()
    return np.asarray(lam_hat, float).copy()


def anker_nummer(anchor_id: str) -> int:
    return int(str(anchor_id).rsplit("-", 1)[-1])


# ---------------------------------------------------------------------------
# Online: Verlauf im Solver
# ---------------------------------------------------------------------------
@dataclass
class Verlauf:
    """Was der Solver für die Merkmale mitführt (in Workspace.verlauf). `mitschnitt` = Liste: jeder Zustand zum
    Vorhersagezeitpunkt wird als (anchor_id, s, Zustand) angehängt (Tests, Datensatzprüfung)."""
    cut: dict = field(default_factory=dict)            # s -> Steigung des zuletzt gewählten Cuts (alle Phasen)
    lagrange_cut: dict = field(default_factory=dict)   # s -> Steigung des am vorigen Lagrange-Anker gewählten Cuts
    prox: dict = field(default_factory=dict)           # s -> letztes lambda der Suche am vorigen Lagrange-Anker
    z_summe: dict = field(default_factory=dict)
    z_anzahl: dict = field(default_factory=dict)
    master: dict = field(default_factory=dict)         # erzeugender Master des laufenden Ankers
    mitschnitt: list | None = None

    def anker(self, y_raw, theta_raw, mres, n_cuts: int) -> None:
        self.master = {"y_master": np.asarray(y_raw, float), "theta": np.asarray(theta_raw, float),
                       "pi": None if mres is None or mres.pi_rows is None else np.asarray(mres.pi_rows, float),
                       "rc_y": None if mres is None or mres.rc_y is None else np.asarray(mres.rc_y, float),
                       "n_cuts": int(n_cuts)}

    def szenario_ende(self, s: int, phase: str, best, oracle_results) -> None:
        if best is not None:
            self.cut[s] = np.asarray(best.slope, float).copy()
            if phase == "LAGRANGE":
                self.lagrange_cut[s] = self.cut[s]
        if phase == "LAGRANGE" and oracle_results:
            self.prox[s] = np.asarray(oracle_results[-1].lam, float).copy()
        for r in oracle_results or ():
            if r.point_ok and r.z is not None:
                self.z_summe[s] = self.z_summe.get(s, 0.0) + np.asarray(r.z, float)
                self.z_anzahl[s] = self.z_anzahl.get(s, 0) + 1


def master_steigung(s: int, pi: np.ndarray | None, n_cuts: int, cuts) -> np.ndarray | None:
    """Mit den Master-Dualen gewichtete Steigung der Cuts des Szenarios (nur Cuts des erzeugenden Masters)."""
    if pi is None:
        return None
    zaehler, nenner = 0.0, 0.0
    for v in range(min(n_cuts, len(pi))):
        c = cuts[v]
        if pi[v] > 0 and c.scenario == s and not c.is_feasibility:
            zaehler = zaehler + pi[v] * np.asarray(c.slope, float)
            nenner += pi[v]
    return zaehler / nenner if nenner > 0 else None


def zustand_online(ws, s: int, anchor: np.ndarray, anchor_id: str, lp, z_sb) -> Zustand:
    inst, v = ws.inst, ws.verlauf
    det = lp.detail
    last = KopplungCFL.last_aus_x(inst.n, inst.m, det["x_idx"], det["x_val"])
    ma = v.master
    return Zustand(
        s=s, k=anker_nummer(anchor_id), y=np.asarray(anchor, float), y_master=ma["y_master"],
        theta_s=float(ma["theta"][s]), lam_hat=np.asarray(lp.slope, float),
        lam_ref=lam_ref_fuer(ws.cfg.start, lp.slope, v.lagrange_cut.get(s)), q_lp=float(lp.primal_value),
        last=last, mu=np.asarray(lp.mu, float), z_sb=np.asarray(z_sb, float),
        master_steigung=master_steigung(s, ma["pi"], ma["n_cuts"], ws.cuts()),
        rc_y=ma["rc_y"], vorige_cut=v.cut.get(s), vorige_prox=v.prox.get(s),
        z_summe=v.z_summe.get(s, np.zeros(inst.n)), z_anzahl=v.z_anzahl.get(s, 0))


# ---------------------------------------------------------------------------
# Offline: derselbe Zustand aus den Ankerdateien eines Laufs
# ---------------------------------------------------------------------------
@dataclass
class _Cut:
    scenario: int
    slope: np.ndarray
    is_feasibility: bool


def zustaende_aus_lauf(run_dir: Path | str, inst, start: str | None = None) -> list[tuple[str, int, Zustand]]:
    """Alle Zustände zum Vorhersagezeitpunkt aus <run_dir>/anker/*.npz, in Laufreihenfolge. Nur volle Läufe
    (nicht fortgesetzte): der Verlauf beginnt beim ersten Anker. `start` = Startregel des Wirts (λ_ref)."""
    from .erfassung import lade_anker

    v = Verlauf()
    cuts: dict[int, _Cut] = {}
    out = []
    for path in sorted((Path(run_dir) / "anker").glob("*.npz")):
        meta, a = lade_anker(path)
        phase = meta["phase"]
        if phase in ("LP", "SB", "LAGRANGE"):
            ma = meta.get("master") or {}
            pi = None
            if "master_pi" in a:
                pi = np.zeros(ma["n_pi_rows"])
                pi[a["master_pi_cut_id"]] = a["master_pi"]
            rc = a.get("master_rc_y")
            v.master = {"y_master": a["y_master"], "theta": a["theta"], "pi": pi,
                        "rc_y": None if rc is None or np.all(np.isnan(rc)) else rc,
                        "n_cuts": int(ma.get("n_cuts", 0))}
            schnitt = [_Cut(-1, np.zeros(inst.n), True)] * (max(cuts) + 1 if cuts else 0)
            for cid, c in cuts.items():
                schnitt[cid] = c
            szen = a["or_szenario"] if "or_szenario" in a else np.zeros(0, int)
            if phase == "LAGRANGE":
                for s in np.flatnonzero(a["sz_done"]):
                    r0 = np.flatnonzero((szen == s) & (a["or_t"] == 0))
                    if len(r0) != 1 or not a["or_point_ok"][r0[0]] or np.isnan(a["or_L"][r0[0]]):
                        continue                                   # Suche ohne Startpunkt: keine Vorhersage
                    lo, hi = a["lp_x_ptr"][s], a["lp_x_ptr"][s + 1]
                    out.append((meta["anchor_id"], int(s), Zustand(
                        s=int(s), k=anker_nummer(meta["anchor_id"]), y=a["y"], y_master=a["y_master"],
                        theta_s=float(a["theta"][s]), lam_hat=a["lp_slope"][s],
                        lam_ref=lam_ref_fuer(start, a["lp_slope"][s], v.lagrange_cut.get(int(s))),
                        q_lp=float(a["lp_value"][s]),
                        last=KopplungCFL.last_aus_x(inst.n, inst.m, a["lp_x_idx"][lo:hi], a["lp_x_val"][lo:hi]),
                        mu=a["lp_mu"][s], z_sb=a["or_z"][r0[0]].astype(float),
                        master_steigung=master_steigung(int(s), pi, v.master["n_cuts"], schnitt),
                        rc_y=v.master["rc_y"], vorige_cut=v.cut.get(int(s)), vorige_prox=v.prox.get(int(s)),
                        z_summe=v.z_summe.get(int(s), np.zeros(inst.n)), z_anzahl=v.z_anzahl.get(int(s), 0))))
            # Verlauf nach dem Anker fortschreiben (wie Verlauf.szenario_ende im Solver)
            for s in np.flatnonzero(a["sz_done"]):
                best = None if a["cut_kind"][s] == "" else _Cut(int(s), a["cut_slope"][s], False)
                rows = np.flatnonzero(szen == s)
                res = [_Orakel(a["or_lam"][r], a["or_z"][r].astype(float), bool(a["or_point_ok"][r]) and
                               a["or_z"][r].min() >= 0) for r in rows[np.argsort(a["or_t"][rows], kind="stable")]]
                v.szenario_ende(int(s), phase, best, res)
        if "neu_cut_id" in a:
            for cid, sc, kind, sl in zip(a["neu_cut_id"], a["neu_cut_szenario"], a["neu_cut_kind"], a["neu_cut_slope"]):
                cuts[int(cid)] = _Cut(int(sc), sl, str(kind) == "FEAS")
    return out


@dataclass
class _Orakel:
    lam: np.ndarray
    z: np.ndarray
    point_ok: bool
