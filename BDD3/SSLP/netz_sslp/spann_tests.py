"""Spann-Tests (Schritt 2, Beschluss 26.11.2026): Wie nah kommen Linearkombinationen der verfügbaren λ an den optimalen
Lagrange-Cut λ* (Orakel-Labels aus `orakel_labels.py`, ganzer Raum)? Ohne Netz, auf einer Stichprobe der Separationen.

Verfügbare λ je Separation (Szenario s, Anker x̂, θ̂_s, erfasster Zustand aus `vorversuch_netz/daten_v2`):
- P = λ_prev (letzte Lagrange-Steigung von s; fehlt in der ersten Runde);
- M = λ̄ = Mittel der λ^{s'} (λ_C&L der Szenarien, die in dieser Runde schon einen Cut haben; wie `satz.py`);
- die Benders-Steigungen λ_k von s bis zu diesem Zeitpunkt (L Stück), davon die erfasste RstrMIP-Basis (K = 10).
Die Vorzeichen der Richtungen sind gleichgültig, alle Koeffizienten sind frei.

Vorfilter (LP, ohne MILP): d(V) = min_c Σ_i w_i |Σ_t c_t v_t,i − λ*_i| / h(λ*), w_i = max(x̂_i, 1 − x̂_i).
Es gilt |h(λ) − h(λ*)| <= Σ_i w_i |λ_i − λ*_i|, h(λ) = Q_s(λ) − λᵀx̂ − θ̂_s; d < 1 heißt also: die Projektion ist sicher
verletzt, d = 0,1: sie erreicht mindestens 90 % von h(λ*). Gemessen werden
- einzeln (vom Nutzer verlangt): P, M, jedes λ_k der Basis (beste und Mittel), der Spann aller λ^{s'} und das beste
  einzelne λ^{s'} (Vergleich mit M);
- Basis-Kurven k = 0…10 in fünf Reihenfolgen: a) RstrMIP-Auswahl mit K = k jeweils neu gelöst (Hauptkurve; die Mengen
  liegen nicht ineinander), b) nach |β| des C&L-Cuts, c) gierig zum Orakel (je Schritt die Steigung aus allen L, die d am
  meisten senkt), d) nach Alter (neueste zuerst), z) zufällig aus den nicht gewählten Steigungen;
  jede Kurve viermal: nur Basis, P + Basis, M + Basis, P + M + Basis (k = 0: nur P, M bzw. P + M).
Vorab festgelegt: Die Basis hilft ab dem Index nicht mehr, an dem die nächste Richtung d im Median um < 0,02 senkt
oder d <= 0,1 erreicht ist.

Entscheidendes Maß (je ein Szenario-MILP, weil λ* nicht eindeutig ist): h(λ)/h(λ*) für
- die festen Vorschläge P und M (roh, Faktor 1) und λ_C&L (aus dem Lauf, ohne MILP);
- die Projektionen von λ* auf P, M, P + M und das beste einzelne λ_k;
- die Projektionen auf Basis a) mit k = 1, 2, 3, 5, 10, jeweils ohne / mit P / mit M / mit P + M.
Mit `--suche` (Standard) zusätzlich das Such-LP wie im Wirt (C&L RstrMIP-Separation, δ = 0,5, α = 1, earlyTmn) mit
genau diesen Spannen: Basis a) K = 1, 3, 5, 10 (K = 10 = Wirt), jeweils ohne und mit P + M, sowie P + M allein;
Restbudget 600 s je Aufruf. Gemessen beste Verletzung / h(λ*) (0, wenn der Wirt keinen Cut einfügen würde), Zahl der
MILPs, ob das Budget ausgelaufen ist, Zeit je Aufruf und davon MILP-Zeit.
Hinweis: Ab m Stück spannen die λ^{s'} den ganzen R^m auf; d(Spann aller λ^{s'}) ist dann 0 (nur als Obergrenze lesen).

Ausgabe je Instanz `<ziel>/<labelordner>/<instanz>.npz` (Standard `netz_sslp/orakel_labels/spann_tests`), Bericht
mit Aufschlüsselung nach Runde (1–3 / später), Zahl der λ^{s'} und Größe m. Vorhandene Einheiten werden übersprungen, geschrieben wird atomar.

Aufruf (aus BDD3/SSLP, Gurobi 10.0.3; erst nach dem Orakel-Lauf):
  python -m netz_sslp.spann_tests alle    [--labels DIR] [--je-instanz 25] [--seed 0] [--parallel 4] [--ohne-suche]
  python -m netz_sslp.spann_tests bericht [--labels DIR]
Standard für --labels: netz_sslp/orakel_labels/voll_ac10_d0.001 (Volllauf).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from sslp_wirte.cl import KonfigCL, _basis_mip, _separation
from sslp_wirte.modell import Szenario, umgebung
from vorversuch_netz.erfassung import DATEN_V2, ORDNER, instanz

SSLP = ORDNER.parent
LABELS = SSLP / "netz_sslp" / "orakel_labels" / "voll_ac10_d0.001"
ZIEL = SSLP / "netz_sslp" / "orakel_labels" / "spann_tests"     # kommt mit den Labels zurück
K_MAX = 10
K_H = [1, 2, 3, 5, 10]                       # k für h(Projektion) per MILP
KOMBI = ["B", "P+B", "M+B", "P+M+B"]         # Zusatz zur Basis
REIHEN = ["a_rstrmip", "b_beta", "c_gierig", "d_alter", "z_zufall"]
SUCHE = ["B1", "B3", "B5", "B10", "P+M+B1", "P+M+B3", "P+M+B5", "P+M+B10", "P+M"]   # Basis aus RstrMIP a) mit K = k
MILP_LIMIT = 60.0
MIP_LIMIT = 60.0                             # Auswahl-MIP je k
SUCHE_LIMIT = 600.0                          # Restbudget je Such-LP-Aufruf (_separation)


class Projektion:
    """d(V) für Teilmengen eines festen Vektorvorrats: ein LP, Teilmenge über Schranken der Koeffizienten."""

    def __init__(self, env, vorrat: np.ndarray, lam: np.ndarray, w: np.ndarray, h: float):
        # Jede Richtung auf max|·| = 1 skalieren: Spann, d und Projektion bleiben gleich (Koeffizienten frei); ohne das
        # meldet Gurobi bei Richtungen bis ~1e6 neben solchen ~1 fälschlich „unbeschränkt“ (kein ObjVal).
        skal = np.abs(vorrat).max(1, keepdims=True)
        vorrat = vorrat / np.where(skal > 0, skal, 1.0)
        self.n, self.lam, self.h = len(vorrat), lam, h
        md = self.md = gp.Model(env=env)           # ohne Matrix-API (bräuchte unter Gurobi 10 scipy)
        self.c = [md.addVar(lb=0.0, ub=0.0) for _ in range(self.n)]
        e = [md.addVar(lb=0.0, obj=float(w[i])) for i in range(len(lam))]
        for i in range(len(lam)):
            ausdruck = gp.LinExpr(vorrat[:, i].tolist(), self.c)
            md.addLConstr(e[i] >= ausdruck - float(lam[i]))
            md.addLConstr(e[i] >= float(lam[i]) - ausdruck)
        md.ModelSense = GRB.MINIMIZE
        self.vorrat = vorrat

    def __call__(self, idx) -> tuple[float, np.ndarray]:
        frei = np.zeros(self.n)
        frei[list(idx)] = GRB.INFINITY
        self.md.setAttr("LB", self.c, (-frei).tolist())
        self.md.setAttr("UB", self.c, frei.tolist())
        self.md.optimize()
        return self.md.ObjVal / self.h, self.vorrat.T @ np.array(self.md.getAttr("X", self.c))


def h_wert(sz: Szenario, lam: np.ndarray, x: np.ndarray, th: float) -> float:
    """Verletzung am Anker des Cuts θ_s >= Q*_s(−λ, 1) + λᵀx (wie erfassung.hoehe)."""
    return float(sz.lagrange(-lam, 1.0, MILP_LIMIT).schranke + lam @ x - th)


def beispiel(inst, b, i: int, lam_s: np.ndarray, h_s: float, env, rng, suche: bool) -> dict:
    m, s = inst.m, int(b["s"][i])
    x, th = b["x"][i], float(b["theta"][i])
    w = np.maximum(x, 1 - x)
    liste = b["steig_daten"][b["steig_s"] == s][: int(b["n_steig"][i])]
    hist = [list(map(float, r)) for r in b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]]
    L = len(liste)
    nb = int(b["n_basis"][i])
    basis_idx = [int(t) for t in b["basis_idx"][i, :nb]]
    andere = [b["lam_cl"][j] for j in range(i) if b["runde"][j] == b["runde"][i] and b["s"][j] != s and b["cut"][j]]
    P = b["lam_prev"][i] if b["hat_prev"][i] else None
    M = np.mean(andere, 0) if andere else None
    # Vorrat: 0..L-1 Steigungen, dann P, M, dann die λ^{s'}
    teile = [liste] + [v[None] for v in (P, M) if v is not None] + ([np.array(andere)] if andere else [])
    vorrat = np.concatenate([t.reshape(-1, m) for t in teile])
    iP = L if P is not None else None
    iM = L + (P is not None) if M is not None else None
    iS = list(range(L + (P is not None) + (M is not None), len(vorrat)))
    pr = Projektion(env, vorrat, lam_s, w, h_s)
    zusatz = {"B": [], "P+B": [iP], "M+B": [iM], "P+M+B": [iP, iM]}
    zusatz = {k: [t for t in v if t is not None] for k, v in zusatz.items()}

    t0 = time.time()
    # Reihenfolgen der Basis (Listen von Indizes in liste), je k
    mengen = {r: [[] for _ in range(K_MAX + 1)] for r in REIHEN}
    mip_limit = 0
    for k in range(1, K_MAX + 1):
        if k <= L:
            _, gew, lim = _basis_mip(env, list(liste), k, hist, x.tolist(), th, 1.0, m, MIP_LIMIT)
            mip_limit += lim
        else:
            gew = mengen["a_rstrmip"][k - 1]
        mengen["a_rstrmip"][k] = list(gew)
    gleich_wirt = sorted(mengen["a_rstrmip"][min(K_MAX, L)]) == sorted(basis_idx)
    beta = np.abs(b["beta"][i, :nb])
    nach_beta = [basis_idx[t] for t in np.argsort(-beta, kind="stable")]
    nach_alter = sorted(basis_idx, reverse=True)
    rest = [t for t in range(L) if t not in basis_idx]
    zufall = list(rng.permutation(rest))
    for k in range(1, K_MAX + 1):
        mengen["b_beta"][k] = nach_beta[:k]
        mengen["d_alter"][k] = nach_alter[:k]
        mengen["z_zufall"][k] = zufall[:k] if k <= len(zufall) else None
    t_auswahl = time.time() - t0

    # d-Kurven (k = 0: nur Zusatz)
    d = np.full((len(REIHEN), len(KOMBI), K_MAX + 1), np.nan)
    for j, kb in enumerate(KOMBI):
        d0 = pr(zusatz[kb])[0]
        d[:, j, 0] = d0
        for r, name in enumerate(REIHEN):
            if name == "c_gierig":
                gew, wert = [], d0
                for k in range(1, K_MAX + 1):
                    kand = [t for t in range(L) if t not in gew]
                    if kand:
                        werte = [pr(zusatz[kb] + gew + [t])[0] for t in kand]
                        gew.append(kand[int(np.argmin(werte))])
                        wert = min(werte)
                    d[r, j, k] = wert
                continue
            for k in range(1, K_MAX + 1):
                menge = mengen[name][k]
                if menge is not None:
                    d[r, j, k] = pr(zusatz[kb] + list(menge))[0]
    d_P = pr([iP])[0] if iP is not None else np.nan
    d_M = pr([iM])[0] if iM is not None else np.nan
    d_k = np.full(K_MAX, np.nan)
    proj_k = []
    for q, t in enumerate(basis_idx):
        d_k[q], lp = pr([t])
        proj_k.append(lp)
    d_S = pr(iS)[0] if iS else np.nan
    d_S1 = min(pr([t])[0] for t in iS) if iS else np.nan
    t_lp = time.time() - t0 - t_auswahl

    # h(λ)/h(λ*) per MILP
    sz = Szenario(inst, s, env)
    t1 = time.time()
    q = lambda lam: h_wert(sz, lam, x, th) / h_s
    q_fest = np.array([q(P) if P is not None else np.nan, q(M) if M is not None else np.nan,
                       float(b["a_cl"][i]) / h_s])                                   # P roh, M roh, λ_C&L
    q_proj = np.array([q(pr(z)[1]) if z else np.nan for z in ([iP] if iP is not None else [],
                                                              [iM] if iM is not None else [], zusatz["P+M+B"])])
    q_einzel = q(proj_k[int(np.nanargmin(d_k[:nb]))]) if nb else np.nan               # bestes einzelnes λ_k
    q_basis = np.full((len(KOMBI), len(K_H)), np.nan)
    for j, kb in enumerate(KOMBI):
        for c, k in enumerate(K_H):
            q_basis[j, c] = q(pr(zusatz[kb] + list(mengen["a_rstrmip"][k]))[1])
    t_milp = time.time() - t1

    # Such-LP wie im Wirt mit genau diesem Spann
    q_suche = np.full(len(SUCHE), np.nan)
    n_suche = np.full(len(SUCHE), -1)
    suche_abgelaufen = np.zeros(len(SUCHE), bool)           # Restbudget SUCHE_LIMIT ausgelaufen (grund "zeit")
    t_suche_je = np.full(len(SUCHE), np.nan)                # Gesamtzeit je Aufruf (s)
    t_milp_suche = np.full(len(SUCHE), np.nan)              # davon Szenario-MILPs (zeiten["unter"], s)
    t2 = time.time()
    if suche:
        z = SimpleNamespace(inst=inst, env=env, szen={s: Szenario(inst, s, env)}, n_unter=0)
        pm = [vorrat[t] for t in zusatz["P+M+B"]]
        basis_k = lambda k: [liste[t] for t in mengen["a_rstrmip"][k]]
        spanne = {**{f"B{k}": basis_k(k) for k in (1, 3, 5, 10)},
                  **{f"P+M+B{k}": pm + basis_k(k) for k in (1, 3, 5, 10)}, "P+M": pm}
        for c, name in enumerate(SUCHE):
            richt = [np.array(v, float) for v in spanne[name]]
            if not richt:
                continue
            t_auf = time.time()
            rest = lambda t_auf=t_auf: max(SUCHE_LIMIT - (time.time() - t_auf), 0.0)
            zt = dict(cut_lp=0.0, unter=0.0)
            e = _separation(z, s, richt, [list(r) for r in hist], x.tolist(), th, KonfigCL(early=True), rest, zt)
            t_suche_je[c], t_milp_suche[c] = time.time() - t_auf, zt["unter"]
            suche_abgelaufen[c] = e["grund"] == "zeit"
            n_suche[c] = e["schritte"]
            q_suche[c] = ((e["L"] - e["pi"] @ x) / e["pi0"] - th) / h_s if e["cut"] else 0.0   # ohne Cut kein Gewinn
    t_suche = time.time() - t2
    pr.md.dispose()
    return dict(d=d, d_P=d_P, d_M=d_M, d_k=d_k, d_S=d_S, d_S1=d_S1, q_fest=q_fest, q_proj=q_proj,
                q_einzel=q_einzel, q_basis=q_basis, q_suche=q_suche, n_suche=n_suche, suche_abgelaufen=suche_abgelaufen,
                t_suche_je=t_suche_je, t_milp_suche=t_milp_suche, gleich_wirt=gleich_wirt,
                mip_limit=mip_limit, n_andere=len(andere), L=L, runde=int(b["runde"][i]), m=m,
                zeit=np.array([t_auswahl, t_lp, t_milp, t_suche]))


def labels_laden(ordner: Path) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Instanz → (idx, λ*, h*) aus allen Label-Dateien eines Orakel-Ordners."""
    je: dict[str, list] = {}
    for f in sorted(ordner.glob("*.npz")):
        if f.name.endswith(".tmp.npz"):
            continue
        r = np.load(f)
        je.setdefault(f.stem.rsplit("_", 1)[0], []).append((r["idx"], r["lam"], r["h"]))
    aus = {}
    for n, teile in je.items():
        idx, lam, h = (np.concatenate([t[k] for t in teile]) for k in range(3))
        ok = np.isfinite(h) & (h > 1e-6) & np.isfinite(lam).all(1)
        aus[n] = (idx[ok], lam[ok], h[ok])
    return aus


def einheit(name: str, labels: Path, aus: Path, je: int, seed: int, suche: bool) -> None:
    idx, lam, h = labels_laden(labels)[name]
    rng = np.random.default_rng([seed, int.from_bytes(name.encode(), "little") % 2**32])
    wahl = np.sort(rng.choice(len(idx), size=min(je, len(idx)), replace=False))
    b = np.load(DATEN_V2 / f"{name}.npz")
    inst, env = instanz(name), umgebung(1)
    zeilen = [beispiel(inst, b, int(idx[w]), lam[w], float(h[w]), env, rng, suche) for w in wahl]
    tmp = aus.with_name(aus.stem + ".tmp.npz")
    np.savez_compressed(tmp, idx=idx[wahl], h_stern=h[wahl], **{k: np.array([r[k] for r in zeilen]) for k in zeilen[0]})
    os.replace(tmp, aus)


def _med(v) -> str:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return f"{np.median(v):.2f}" if len(v) else "–"


def _anteil(v, schwelle) -> str:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return f"{np.mean(v >= schwelle):.2f}" if len(v) else "–"


def bericht(ordner: Path) -> str:
    warnings.filterwarnings("ignore", category=RuntimeWarning)          # Mittel über leere Gruppen
    fs = sorted(f for f in ordner.glob("*.npz") if not f.name.endswith(".tmp.npz"))
    if not fs:
        return f"keine Ergebnisse in {ordner}"
    r = [np.load(f) for f in fs]
    A = {k: np.concatenate([x[k] for x in r]) for k in r[0].files}
    n = len(A["idx"])
    z = [f"# Spann-Tests: {ordner.name} ({n} Separationen, {len(fs)} Instanzen)", "",
         f"Zeit je Separation (s, Mittel): Auswahl-MIPs {A['zeit'][:, 0].mean():.1f}, LPs {A['zeit'][:, 1].mean():.1f}, "
         f"MILPs {A['zeit'][:, 2].mean():.1f}, Such-LP {A['zeit'][:, 3].mean():.1f}. RstrMIP K = 10 neu gelöst = Basis "
         f"des Wirts: {A['gleich_wirt'].mean():.2f}; Auswahl-MIP am Zeitlimit: {int(A['mip_limit'].sum())}.", "",
         "## Einzeln (d: Median; q = h(λ)/h(λ*): Median, Anteil ≥ 0,9 / ≥ 0,5 / ≤ 0)", "",
         "| λ | vorhanden | d | q | q ≥ 0,9 | q ≥ 0,5 | q ≤ 0 |", "|---|--:|--:|--:|--:|--:|--:|"]

    def zeile(name, d, q):
        q, d = np.asarray(q, float), np.asarray(d, float)
        ok = np.isfinite(q) | np.isfinite(d)
        nicht = f"{np.mean(q[np.isfinite(q)] <= 0):.2f}" if np.isfinite(q).any() else "–"
        z.append(f"| {name} | {ok.mean():.2f} | {_med(d)} | {_med(q)} | {_anteil(q, .9)} | {_anteil(q, .5)} | {nicht} |")
    leer = np.full(n, np.nan)
    zeile("λ_prev roh (Faktor 1)", leer, A["q_fest"][:, 0])
    zeile("λ̄ roh (Faktor 1)", leer, A["q_fest"][:, 1])
    zeile("λ_C&L (aus dem Lauf)", leer, A["q_fest"][:, 2])
    zeile("t·λ_prev (Projektion)", A["d_P"], A["q_proj"][:, 0])
    zeile("t·λ̄ (Projektion)", A["d_M"], A["q_proj"][:, 1])
    zeile("Spann λ_prev, λ̄", A["d"][:, 0, 3, 0], A["q_proj"][:, 2])
    zeile("bestes einzelnes λ_k der Basis", np.nanmin(np.where(np.isfinite(A["d_k"]), A["d_k"], np.inf), 1),
          A["q_einzel"])
    zeile("Mittel der einzelnen λ_k (nur d)", np.nanmean(A["d_k"], 1), leer)
    zeile("Spann aller λ^{s'} (nur d)", A["d_S"], leer)
    zeile("bestes einzelnes λ^{s'} (nur d)", A["d_S1"], leer)

    z += ["", "## Basis-Kurven: Median d bei k = 0…10 (k = 0: nur Zusatz; leer = Zusatz fehlt bzw. 0-Vektor)", "",
          "| Reihenfolge | Zusatz | " + " | ".join(str(k) for k in range(K_MAX + 1)) + " | hilft bis k |",
          "|---|---|" + "--:|" * (K_MAX + 2)]
    for ri, rn in enumerate(REIHEN):
        for j, kb in enumerate(KOMBI):
            med = np.array([np.nanmedian(A["d"][:, ri, j, k]) if np.isfinite(A["d"][:, ri, j, k]).any() else np.nan
                            for k in range(K_MAX + 1)])
            grenze = K_MAX
            for k in range(1, K_MAX + 1):
                if med[k - 1] <= 0.1 or med[k - 1] - med[k] < 0.02:
                    grenze = k - 1
                    break
            z.append(f"| {rn} | {kb} | " + " | ".join(f"{v:.2f}" for v in med) + f" | {grenze} |")

    z += ["", "## h(Projektion)/h(λ*) auf Basis a) (Median / Anteil ≥ 0,9)", "",
          "| Zusatz | " + " | ".join(f"k = {k}" for k in K_H) + " |", "|---|" + "--:|" * len(K_H)]
    for j, kb in enumerate(KOMBI):
        z.append(f"| {kb} | " + " | ".join(f"{_med(A['q_basis'][:, j, c])} / {_anteil(A['q_basis'][:, j, c], .9)}"
                                          for c in range(len(K_H))) + " |")

    if (A["n_suche"] >= 0).any():
        neu = "suche_abgelaufen" in A                                     # Felder ab spann_tests_v2
        z += ["", f"## Such-LP wie im Wirt (δ = 0,5, α = 1, Budget {SUCHE_LIMIT:.0f} s je Aufruf) mit genau diesem Spann "
              "(Basis: RstrMIP a) mit K = k)", "",
              "| Spann | beste Verletzung / h(λ*) Median | Anteil ≥ 0,9 | MILPs Mittel / Median | Budget ausgelaufen | "
              "Zeit Mittel / Median (s) | davon MILP Mittel (s) |", "|---|--:|--:|---|--:|---|--:|"]
        for c, name in enumerate(SUCHE if neu else ["B10", "P+M+B10", "P+M+B3", "P+M"]):    # alt: vor spann_tests_v2
            lauf = A["n_suche"][:, c] >= 0
            nn = A["n_suche"][:, c][lauf]
            if not len(nn):
                z.append(f"| {name} | – | – | – | – | – | – |")
                continue
            ab = f"{A['suche_abgelaufen'][lauf, c].mean():.2f}" if neu else "–"
            tz = (f"{A['t_suche_je'][lauf, c].mean():.1f} / {np.median(A['t_suche_je'][lauf, c]):.1f}" if neu else "–")
            tm = f"{A['t_milp_suche'][lauf, c].mean():.1f}" if neu else "–"
            z.append(f"| {name} | {_med(A['q_suche'][:, c])} | {_anteil(A['q_suche'][:, c], .9)} | "
                     f"{nn.mean():.1f} / {np.median(nn):.0f} | {ab} | {tz} | {tm} |")

    gruppen = [("Runde 1–3", A["runde"] <= 3), ("Runde ≥ 4", A["runde"] >= 4)]
    gruppen += [(f"λ^{{s'}}: {a}–{e}", (A["n_andere"] >= a) & (A["n_andere"] <= e)) for a, e in ((0, 0), (1, 9), (10, 29), (30, 99))]
    gruppen += [(f"m = {m}", A["m"] == m) for m in sorted(set(A["m"].tolist()))]
    z += ["", "## Aufschlüsselung (Median d bzw. q)", "",
          "| Gruppe | n | d λ_prev | d λ̄ | d bestes λ_k | d B10 a) | d P+M+B10 a) | q λ_prev roh | q t·λ_prev | q t·λ̄ | "
          "q P+M | q B10 a) | q P+M+B10 a) |", "|---|--:|" + "--:|" * 11]
    for name, g in gruppen:
        if not g.any():
            continue
        dk = np.nanmin(np.where(np.isfinite(A["d_k"][g]), A["d_k"][g], np.inf), 1)
        z.append(f"| {name} | {g.sum()} | {_med(A['d_P'][g])} | {_med(A['d_M'][g])} | {_med(dk)} | "
                 f"{_med(A['d'][g, 0, 0, K_MAX])} | {_med(A['d'][g, 0, 3, K_MAX])} | {_med(A['q_fest'][g, 0])} | "
                 f"{_med(A['q_proj'][g, 0])} | {_med(A['q_proj'][g, 1])} | {_med(A['q_proj'][g, 2])} | "
                 f"{_med(A['q_basis'][g, 0, -1])} | {_med(A['q_basis'][g, 3, -1])} |")
    return "\n".join(z)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht", "einheit"])
    ap.add_argument("--labels", type=Path, default=LABELS, help="Ordner der Orakel-Labels")
    ap.add_argument("--je-instanz", type=int, default=25, help="Separationen je Instanz (Stichprobe)")
    ap.add_argument("--instanzen", nargs="+", default=None, help="Standard: alle mit Labels")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--ohne-suche", action="store_true", help="ohne Such-LP (spart gut die Hälfte der MILPs)")
    ap.add_argument("--ziel", type=Path, default=ZIEL)
    ap.add_argument("--name", help=argparse.SUPPRESS)
    ap.add_argument("--aus", type=Path, help=argparse.SUPPRESS)
    a = ap.parse_args()
    a.labels = a.labels.resolve()
    ordner = a.ziel / a.labels.name
    if a.was == "bericht":
        text = bericht(ordner)
        print(text)
        if any(ordner.glob("*.npz")):
            (ordner / "BERICHT.md").write_text(text + "\n", encoding="utf-8")
        return
    if a.was == "einheit":
        einheit(a.name, a.labels, a.aus, a.je_instanz, a.seed, not a.ohne_suche)
        return
    namen = a.instanzen or sorted(labels_laden(a.labels))
    ordner.mkdir(parents=True, exist_ok=True)
    arbeit = [n for n in namen if not (ordner / f"{n}.npz").exists()]
    print(f"{time.strftime('%H:%M:%S')} {ordner}: {len(arbeit)} Instanzen offen, je {a.je_instanz} Separationen",
          flush=True)

    def eins(n):
        t = time.time()
        r = subprocess.run([sys.executable, "-m", "netz_sslp.spann_tests", "einheit", "--name", n, "--labels",
                            str(a.labels), "--aus", str(ordner / f"{n}.npz"), "--je-instanz", str(a.je_instanz),
                            "--seed", str(a.seed)] + (["--ohne-suche"] if a.ohne_suche else []),
                           cwd=SSLP, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=os.environ | {"PYTHONUTF8": "1"})
        fehler = "" if r.returncode == 0 else " FEHLER\n" + r.stderr[-2000:]
        print(f"{time.strftime('%H:%M:%S')} {n}: {time.time() - t:.0f} s{fehler}", flush=True)
    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(eins, arbeit))
    text = bericht(ordner)
    (ordner / "BERICHT.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
