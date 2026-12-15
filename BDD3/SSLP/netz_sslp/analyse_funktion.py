"""Reproduzierbare SSLP-Funktionsanalyse. Aufruf aus BDD3/SSLP mit .venv-g10.

Ergebnisse werden atomar je Zustand geschrieben. Ein erneut gestarteter Modus
ergänzt die fehlenden Zustände. Für einen geänderten Umfang einen neuen Ordner
verwenden. Der Modus bericht kann auch mit dem Plot-Python laufen.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
import json
import os
from pathlib import Path
import shutil
import time

# Je Prozess läuft ein Solver-Thread. Auch BLAS soll keinen zweiten Pool öffnen.
for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(variable, "1")

import numpy as np

from netz_sslp.ridge_merkmale import islog, skala, slog

SSLP = Path(__file__).resolve().parents[1]
NETZ = SSLP / "netz_sslp"
DATEN = NETZ / "nlrb_daten/20261210-120044"
MODELLE = NETZ / "netz13/20261213-150129_netz13"
FREIGABE = SSLP / "gesamtzeit/laeufe/20261213-184607_freigabe_netz13"
RAUCH = SSLP / "gesamtzeit/laeufe/20261213-143714_rauch_freigabe"
STANDARD_AUS = NETZ / "analyse_funktion"
NETZE = ("k37", "gnn", "gnn_ohne_e3", "szen", "szen_ohne_e3", "szen0", "unroll", "kern")
MODI = ("orakel", "boxen_oben", "modelle", "boxen_exakt", "ystern", "rauschen",
        "schnitt2d", "treppe", "glatt", "online", "bericht")
VERSION = 1


def npz(pfad):
    with np.load(pfad, allow_pickle=False) as d:
        return dict(d)


def speichern(pfad, **daten):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **daten)
    os.replace(tmp, pfad)


def json_schreiben(pfad, daten):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(daten, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, pfad)


def jsonl(pfad):
    if pfad.is_file():
        for zeile in pfad.read_text(encoding="utf-8").splitlines():
            if zeile.strip():
                yield json.loads(zeile)


@lru_cache(maxsize=2)
def zustaende(name):
    return npz(DATEN / name / "zustaende.npz")


def rundengruppe(runde):
    return np.digitize(runde, [2, 4])


def gruppe_wahl(zustaende_, grenze, seed=1214):
    """Feste geschichtete Stichprobe mit möglichst gleicher Besetzung je vorhandener Schicht."""
    if grenze is None or grenze >= len(zustaende_):
        return sorted(zustaende_)
    schichten = {}
    for name, i in zustaende_:
        gruppe = int(rundengruppe(zustaende(name)["runde"][i]))
        schichten.setdefault((name, gruppe), []).append((name, i))
    rng = np.random.default_rng(seed)
    gruppen = [list(rng.permutation(len(v))) for v in schichten.values()]
    wahl = []
    while len(wahl) < grenze:
        for v, g in zip(schichten.values(), gruppen):
            if g:
                wahl.append(v[g.pop()])
            if len(wahl) == grenze:
                break
    return sorted(wahl)


@lru_cache(maxsize=1)
def umgebung():
    import gurobipy as gp
    from sslp_wirte.modell import umgebung as gurobi_umgebung
    if gp.gurobi.version()[0] != 10:
        raise RuntimeError(f"SSLP benötigt Gurobi 10, gefunden: {gp.gurobi.version()}")
    return gurobi_umgebung(1)


@lru_cache(maxsize=4)
def instanz(name):
    from sslp_wirte.daten import laden
    return laden(name)


def situation(name, i):
    b = zustaende(name)
    return int(b["s"][i]), b["x"][i], float(b["theta"][i]), b["lam_stern"][i]


def rohdatei(aus, modus, name, i):
    return aus / modus / "teile" / name / f"{i:05d}.npz"


def vorher(aus, modus, name, i):
    pfad = rohdatei(aus, modus, name, i)
    if not pfad.is_file():
        raise FileNotFoundError(f"{pfad}: zuerst {modus} ausführen")
    return npz(pfad)


@lru_cache(maxsize=2)
def historie(name):
    b = zustaende(name)
    return {s: b["hist_daten"][b["hist_s"] == s] for s in range(int(b["S"]))}


@lru_cache(maxsize=2)
def cache_eintraege(name):
    cache = {int(z["aufruf"]): z["ergebnisse"] for z in jsonl(DATEN / name / "orakel_cache.jsonl")}
    b = zustaende(name)
    return cache, json.loads((DATEN / name / "auftrag.json").read_text(encoding="utf-8")), b["runde"]


class Mitschrift:
    """Erfasst alle verwendeten MILP-Punkte ohne Änderung des Produktionsorakels."""

    def __init__(self, sz):
        self.sz = sz
        self.zeilen = []

    def lagrange(self, *args):
        e = self.sz.lagrange(*args)
        self.zeilen.extend([np.r_[e.x, e.yobj], *(np.r_[x, q] for x, q in e.pool)])
        return e


def orakel_replay(name, i, sz, start=None, historischer_start=True):
    from mittel_cuts.orakel import ALPHA_C, DELTA
    from netz_sslp.orakel_labels import iterlag_separation
    from reihung.lauf import konfig
    from reihung.wirt import KonfigR
    from netz_sslp.nlrb_daten import ARM

    s, x, th, _ = situation(name, i)
    b = zustaende(name)
    hist = historie(name)[s][:int(b["n_hist"][i])]
    cache, auftrag, runden = cache_eintraege(name)
    runde = int(runden[i])
    if historischer_start:
        for r in range(runde - 1, 0, -1):
            vor = cache.get(r, {}).get(str(s), {}).get("pi_exakt")
            if vor is not None:
                start = vor
                break
    budget = KonfigR(**konfig(ARM, auftrag["zeit"])).orakel_budget
    alpha = ALPHA_C * float(np.abs(instanz(name).c).sum())
    t0 = time.perf_counter()
    mit = Mitschrift(sz)
    e = iterlag_separation(umgebung(), mit, len(x), hist, x, th, alpha, DELTA,
                           1e-6 / max(alpha, 1.0), lambda: max(budget - (time.perf_counter() - t0), 0.0),
                           start=start)
    pi0 = e["pi0"]
    ok = pi0 > 1e-12 and e["L"] is not None
    h = (e["L"] - e["pi"] @ x) / pi0 - th if ok else np.nan
    lam = -e["pi"] / pi0 if ok else np.full(len(x), np.nan)
    return lam, float(h), np.asarray(mit.zeilen).reshape(-1, len(x) + 1), e["grund"]


def szenario(inst, s, exakt=True):
    from sslp_wirte.modell import Szenario
    from netz_sslp.analyse_funktion_dual import genau
    sz = Szenario(inst, s, umgebung())
    return genau(sz) if exakt else sz


def szenario_schliessen(sz):
    for md in (sz.lagr, sz.lp, sz.rc):
        md.dispose()


def orakel(aus, name, i, a):
    from netz_sslp.analyse_funktion_dual import Schnitte, genau
    s, x, th, cache_lam = situation(name, i)
    b = zustaende(name)
    hist = historie(name)[s][:int(b["n_hist"][i])]
    sz = szenario(instanz(name), s, exakt=False)
    try:
        # Der Produktionsaufruf verwendet pro Zustand ein frisches Modell.
        lam, h, punkte, grund = orakel_replay(name, i, sz)
        schnitte = Schnitte(x, th, np.vstack((hist, punkte)))
        genau(sz)
        h_lo, h_hi, lam_opt = schnitte.optimum(umgebung(), sz, cache_lam, a.milp_limit)
        cache_lo, cache_hi, _ = schnitte.pruefe(sz, cache_lam, a.milp_limit)
        return dict(h_lo=h_lo, h_hi=h_hi, lam_opt=lam_opt, zeilen=schnitte.zeilen(),
                    replay_zeilen=punkte, replay_lam=lam, replay_h=h, replay_grund=grund,
                    cache_lam=cache_lam, cache_h=float(b["h_stern"][i]), cache_lo=cache_lo, cache_hi=cache_hi)
    finally:
        szenario_schliessen(sz)


def boxen_oben(aus, name, i, a):
    from netz_sslp.analyse_funktion_dual import EPS, Schnitte, toleranz
    s, x, th, _ = situation(name, i)
    v = vorher(aus, "orakel", name, i)
    h = float(v["h_lo"])
    schnitte = Schnitte(x, th, v["zeilen"])
    lam = v["lam_opt"]
    # WS08-Korrektur 2: Historische Rekurswerte stammen aus Solves mit den damaligen
    # Toleranzen (z. B. −634,0000016 statt −634). Jede Ebene, die bei der zertifizierten
    # Lösung unter h − tol liegt, wird wie in L1 (Fix 7513321) exakt nachgerechnet.
    grenze = h - toleranz(h)
    verdaechtig = [z for z, q in schnitte.werte.items()
                   if q - schnitte.theta + (schnitte.x - np.asarray(z, float)) @ lam < grenze]
    if verdaechtig:
        from netz_sslp.analyse_funktion_dual import genau
        sz = szenario(instanz(name), s, exakt=False)
        try:
            genau(sz)
            for z in verdaechtig:
                schnitte.werte[z] = sz.rekurs_exakt(np.asarray(z, float), a.milp_limit)
        finally:
            szenario_schliessen(sz)
        print(f"boxen_oben {name}/{i}: {len(verdaechtig)} Rekurswerte exakt nachgerechnet", flush=True)
    box = schnitte.boxen(umgebung(), h, EPS)
    # Zertifizierte Lösung des unnormierten Problems muss in der äußeren Box liegen.
    if np.any(lam < box[0, :, 0] - toleranz(h)) or np.any(lam > box[0, :, 1] + toleranz(h)):
        raise RuntimeError("Zertifizierte Lösung liegt außerhalb der äußeren Box")
    cache_lam = v["cache_lam"]
    return dict(box=box, eps=EPS, box_u=slog(box * skala(len(x), th)), x=x, theta=th, s=s,
                runde=zustaende(name)["runde"][i], h_lo=h, h_hi=v["h_hi"], lam_opt=lam, cache_lam=cache_lam,
                cache_h=v["cache_h"], cache_lo=v["cache_lo"], cache_hi=v["cache_hi"], replay_h=v["replay_h"],
                replay_abstand_u=np.sqrt(np.mean((slog(v["replay_lam"] * skala(len(x), th))
                                                 - slog(cache_lam * skala(len(x), th))) ** 2)),
                replay_grund=v["replay_grund"], replay_milp_punkte=len(v["replay_zeilen"]))


@lru_cache(maxsize=2)
def modell_instanz(aus, name):
    return npz(aus / "modelle" / f"{name}.npz")


def vorhersagen(aus, name, i):
    m = modell_instanz(aus, name)
    k = int(np.searchsorted(m["idx"], i))
    if k == len(m["idx"]) or m["idx"][k] != i:
        raise RuntimeError(f"Keine Vorhersage für {name}/{i}")
    return m["modelle"], m["P"][k]


def boxen_exakt(aus, name, i, a):
    from netz_sslp.analyse_funktion_dual import EPS, EPS_EXAKT, Schnitte, niveau, toleranz
    s, x, th, _ = situation(name, i)
    v = vorher(aus, "orakel", name, i)
    outer = vorher(aus, "boxen_oben", name, i)["box"][[EPS.index(e) for e in EPS_EXAKT]]
    h_lo, h_hi = float(v["h_lo"]), float(v["h_hi"])
    schnitte = Schnitte(x, th, v["zeilen"])
    sz = szenario(instanz(name), s)
    try:
        box = schnitte.boxen(umgebung(), h_lo, EPS_EXAKT, sz=sz, zeitlimit=a.milp_limit)
        tol = toleranz(h_hi)
        # WS08-Korrektur 3: Die Höhentoleranz tol wird je Koordinate in λ umgerechnet.
        # Eine Verschiebung δ von λ_j ändert eine Ebene um δ·|x_j − z_j| ≥ δ·min(x_j, 1 − x_j).
        # Bei fast binärem Anker (z. B. x_j = 6,7e-9) ist λ_j darum nur auf tol/min(x_j, 1 − x_j)
        # bestimmt; kleinere Abweichungen sind LP-Rauschen ohne Höhenwirkung über tol.
        rand = np.minimum(schnitte.x, 1 - schnitte.x)
        tol_lam = np.where(rand > 0, tol / np.where(rand > 0, rand, 1.0), tol)
        if np.any(box[..., 0] < outer[..., 0] - tol_lam) or np.any(box[..., 1] > outer[..., 1] + tol_lam):
            raise RuntimeError("Separierte Box liegt außerhalb der oberen Box")
        if np.any(box[..., 0] < outer[..., 0] - tol) or np.any(box[..., 1] > outer[..., 1] + tol):
            print(f"boxen_exakt {name}/{i}: Abweichung zur oberen Box nur innerhalb der in λ umgerechneten "
                  f"Höhentoleranz", flush=True)
        modelle, u = vorhersagen(aus, name, i)
        hoehen = np.asarray([schnitte.pruefe(sz, islog(p) / skala(len(x), th), a.milp_limit)[:2] for p in u])
        lo, hi = hoehen.T
        treffer = np.stack([
            np.where(lo >= niveau(h_hi, eps) - tol, 1, np.where(hi < niveau(h_lo, eps) - tol, 0, -1))
            for eps in EPS_EXAKT
        ])
        box_u = slog(box * skala(len(x), th))
        in_box = np.all((u[None] >= box_u[:, None, :, 0] - 1e-8)
                        & (u[None] <= box_u[:, None, :, 1] + 1e-8), axis=2)
        return dict(box=box, box_u=box_u, outer=outer, eps=EPS_EXAKT, in_box=in_box,
                    h_lo=h_lo, h_hi=h_hi, hoehen=hoehen, treffer=treffer, modelle=modelle,
                    runde=zustaende(name)["runde"][i], verlust_lo=np.maximum(0, h_lo - hi),
                    verlust_hi=np.maximum(0, h_hi - lo))
    finally:
        szenario_schliessen(sz)


@lru_cache(maxsize=64)
def optimum_erste_stufe(lauf, name):
    punkte = {}
    for pfad in sorted(lauf.glob(f"*/{name}/bnc.jsonl")):
        for zeile in jsonl(pfad):
            if not zeile.get("optimal") or zeile.get("bnc_x") is None:
                continue
            x = tuple(zeile["bnc_x"])
            luecke = abs(float(zeile["bnc_wert"]) - float(zeile["bnc_schranke"]))
            punkte[x] = min(luecke, punkte.get(x, np.inf))
    if len(punkte) != 1:
        raise RuntimeError(f"{name}: {len(punkte)} verschiedene optimale B&C-Punkte in {lauf}")
    x, mip_luecke = next(iter(punkte.items()))
    return np.asarray(x, float), mip_luecke


def ystern(aus, name, s, a):
    from netz_sslp.analyse_funktion_dual import EPS_EXAKT, Schnitte, toleranz
    inst = instanz(name)
    x, mip_luecke = optimum_erste_stufe(a.optima_lauf, name)
    if not np.all(np.isin(x, (0, 1))) or x.shape != (inst.m,):
        raise RuntimeError(f"{name}: kein binärer B&C-Punkt")
    sz = szenario(inst, s)
    try:
        q = sz.rekurs_exakt(x, a.milp_limit)
        # Am binären Anker ist das konvexe Hüllenextremum Q_s(x).
        seed = np.vstack((historie(name)[s], np.r_[x, q]))
        schnitte = Schnitte(x, 0.0, seed)
        # Die Steigung des Integer-L-shaped-Cuts trägt Q_s(x) am binären
        # Anker: jede andere Kopie erhält mindestens den Aufschlag q − LB_s.
        start = (2 * x - 1) * max(0.0, q - inst.szenario_untergrenze(s))
        h_lo, h_hi, lam_opt = schnitte.optimum(umgebung(), sz, start, a.milp_limit)
        if not h_lo - toleranz(q) <= q <= h_hi + toleranz(q):
            raise RuntimeError("Höhenzertifikat bei y* stimmt nicht mit Q_s(y*) überein")
        box = schnitte.boxen(umgebung(), q, EPS_EXAKT, sz=sz, zeitlimit=a.milp_limit)
        return dict(x=x, h=q, box=box, box_u=slog(box * inst.m), eps=EPS_EXAKT, mip_luecke=mip_luecke,
                    lam_opt=lam_opt)
    finally:
        szenario_schliessen(sz)


def rauschen(aus, name, i, a):
    from netz_sslp.analyse_funktion_dual import Schnitte, genau
    s, x, th, alt = situation(name, i)
    varianten, alte_hoehen, gruende = [], [], []
    for start in (None, np.zeros(len(x))):
        sz = szenario(instanz(name), s, exakt=False)
        try:
            lam, h, _, grund = orakel_replay(name, i, sz, start=start, historischer_start=False)
        finally:
            szenario_schliessen(sz)
        varianten.append(lam)
        alte_hoehen.append(h)
        gruende.append(grund)

    v = vorher(aus, "orakel", name, i)
    schnitte = Schnitte(x, th, v["zeilen"])
    sz = genau(szenario(instanz(name), s, exakt=False))
    try:
        hoehen = [schnitte.pruefe(sz, lam, a.milp_limit)[:2] if np.all(np.isfinite(lam)) else [np.nan] * 2
                  for lam in varianten]
    finally:
        szenario_schliessen(sz)
    u = slog(np.asarray([alt, *varianten]) * skala(len(x), th))
    return dict(u=u, replay_h=alte_hoehen, hoehen=hoehen, grund=gruende, h_lo=v["h_lo"], h_hi=v["h_hi"],
                runde=zustaende(name)["runde"][i])


def anlagen(x, anzahl):
    """Gleichmäßig ausgewählte Anlagen nach Ankerwert."""
    return np.argsort(x, kind="stable")[np.linspace(0, len(x) - 1, min(anzahl, len(x))).round().astype(int)]


def schnitt2d(aus, name, i, a):
    from itertools import combinations
    from netz_sslp.analyse_funktion_dual import EPS, Schnitte, niveau
    s, x, th, alt = situation(name, i)
    v = vorher(aus, "orakel", name, i)
    modelle, u = vorhersagen(aus, name, i)
    fix = v["lam_opt"]
    sk = skala(len(x), th)
    p = np.vstack((fix, alt, islog(u) / sk))
    sch = Schnitte(x, th, v["zeilen"])
    sz = szenario(instanz(name), s)
    try:
        paare = list(combinations(anlagen(x, 3), 2))[:1 if a.rauch else 3]
        daten = dict(paare=paare, modelle=["Optimum", "Cache", *modelle], punkte=p, eps=EPS,
                     runde=zustaende(name)["runde"][i], fix=fix)
        for nr, (j, k) in enumerate(paare):
            d = p[:, [j, k]]
            lo, hi = d.min(axis=0), d.max(axis=0)
            rand = 0.2 * np.maximum(hi - lo, 1 / sk)
            (lj, lk), (hj, hk) = lo - rand, hi + rand
            rechteck = np.array([[lj, lk], [hj, lk], [hj, hk], [lj, hk]])
            rest = fix.copy()
            rest[[j, k]] = 0
            daten[f"fenster_{nr}"] = rechteck
            for b, eps in enumerate(EPS):
                daten[f"polygon_{nr}_{b}"] = sch.ausschnitt(sz, rest, j, k, rechteck,
                                                          niveau(float(v["h_lo"]), eps), a.milp_limit)
        return daten
    finally:
        szenario_schliessen(sz)


def treppe(aus, name, i, a):
    from netz_sslp.analyse_funktion_dual import Schnitte
    s, x, th, _ = situation(name, i)
    v = vorher(aus, "orakel", name, i)
    j_liste = anlagen(x, 1 if a.rauch else 5)
    punkte = np.linspace(0, 1, 5 if a.rauch else 41)
    box = np.empty((len(j_liste), len(punkte), 2))
    hoehen = np.empty((len(j_liste), len(punkte), 2))
    sz = szenario(instanz(name), s)
    try:
        for k, j in enumerate(j_liste):
            zeilen, start = v["zeilen"], v["lam_opt"]
            for t, wert in enumerate(punkte):
                anker = x.copy()
                anker[j] = wert
                sch = Schnitte(anker, th, zeilen)
                lo, hi, start = sch.optimum(umgebung(), sz, start, a.milp_limit)
                box[k, t] = sch.boxen(umgebung(), lo, (0.0,), sz=sz, zeitlimit=a.milp_limit, koordinaten=[j])[0, 0]
                hoehen[k, t] = lo, hi
                zeilen = sch.zeilen()
        return dict(box=box, box_u=slog(box * skala(len(x), th)), j=j_liste, punkte=punkte, hoehen=hoehen)
    finally:
        szenario_schliessen(sz)


def glatt(aus, name, i, a):
    from netz_sslp.analyse_funktion_dual import Schnitte
    s, x, th, _ = situation(name, i)
    v = vorher(aus, "orakel", name, i)
    inst = instanz(name)
    rng = np.random.default_rng(14012 + i)
    box, hoehen, varianten = [], [], []
    sz = szenario(inst, s)
    try:
        sch = Schnitte(x, th, v["zeilen"])
        h = float(v["h_lo"])
        basis = sch.boxen(umgebung(), h, (0.0,), sz=sz, zeitlimit=a.milp_limit)[0]
    finally:
        szenario_schliessen(sz)
    n = 2 if a.rauch else 10
    for art, daten in (("q", inst.q), ("c", inst.c)):
        for _ in range(n):
            gestr = replace(inst, **{art: daten * (1 + rng.uniform(-0.01, 0.01, size=daten.shape))})
            sz = szenario(gestr, s)
            try:
                # Änderungen an q machen alte Rekurswerte ungültig. c steht
                # bei festen x in der unnormierten Szenariofunktion nicht.
                zeilen = v["zeilen"] if art == "c" else np.empty((0, len(x) + 1))
                sch = Schnitte(x, th, zeilen)
                lo, hi, _ = sch.optimum(umgebung(), sz, v["lam_opt"], a.milp_limit)
                hoehen.append((lo, hi))
                box.append(sch.boxen(umgebung(), lo, (0.0,), sz=sz, zeitlimit=a.milp_limit)[0])
                varianten.append(art)
            finally:
                szenario_schliessen(sz)
    box = np.asarray(box)
    sk = skala(len(x), th)
    return dict(box=box, box_u=slog(box * sk), basis_u=slog(basis * sk), hoehen=hoehen, varianten=varianten)


def ridge_vorhersage(w, F):
    from netz_sslp.ridge import form
    return np.clip(form(F, "quad") @ w["a"] + w["b"], -w["u_max"], w["u_max"])


def zwischen_job(job):
    from netz_sslp.netz13_np import hrel_skaliert
    from netz_sslp.netz13_online import Zwischen
    name, s, x, theta, sk, start = job
    zw = Zwischen(instanz(name), s, umgebung())
    try:
        z, wert = zw.auswerten(islog(start) / sk)
        return z, hrel_skaliert(wert, islog(start) / sk, x, theta)
    finally:
        zw.md.dispose()


def modelle(a, wahl):
    from netz_sslp import netz13, netz13_np as N
    aus = a.aus / "modelle"
    if (aus / "fertig.json").is_file():
        return
    arbeit = aus / "arbeitsdaten"
    arbeit.mkdir(parents=True, exist_ok=True)
    datenpfad = a.modellordner / "daten.npz"
    if not datenpfad.is_file():
        datenpfad = arbeit / "daten.npz"
        if not datenpfad.is_file():
            netz13.daten(arbeit, None)
    d = npz(datenpfad)
    m, falten, namen, grp = (d[k] for k in ("m", "faltung", "namen", "grp"))
    name_id = {n: i for i, n in enumerate(namen)}
    index = {(namen[ii], int(idx)): k for k, (ii, idx) in enumerate(zip(d["inst"], d["idx"]))}
    wahl_ids = set(wahl)
    if wahl_ids - index.keys():
        raise RuntimeError(f"Zustände ohne Modellmerkmale: {sorted(wahl_ids - index.keys())[:5]}")
    ids = np.asarray([index[paar] for paar in sorted(wahl_ids)])
    if not all((a.modellordner / "modelle" / f"kern_F{f}.npz").is_file() for f in netz13.FALTEN):
        if not (arbeit / "daten.npz").is_file():
            tmp = arbeit / "daten.tmp.npz"
            shutil.copyfile(datenpfad, tmp)
            os.replace(tmp, arbeit / "daten.npz")
        for ordner in ("modelle", "vorhersagen"):
            (arbeit / ordner).mkdir(exist_ok=True)
        if not (arbeit / "modelle/kern_F2.npz").is_file():
            netz13._ridge(arbeit, "kern", N.spalten(False, 31), "U", True)
        kern = arbeit
    else:
        kern = a.modellordner
    p = np.full((len(ids), len(NETZE), d["U"].shape[1]), np.nan)
    f_mask = falten[d["inst"][ids]]
    pruefung = {}
    for f in np.unique(f_mask):
        sel = np.flatnonzero(f_mask == f)
        test = ids[sel]
        wurzel = a.modellordner / "modelle"
        w = {netz: N.laden(wurzel / f"{netz}_F{f}.npz") for netz in NETZE if netz not in ("k37", "kern")}
        ridge_k37 = npz(wurzel / f"k37_F{f}.npz")
        ridge_kern = npz(kern / "modelle" / f"kern_F{f}.npz")
        x_start = {}
        for pos, k in zip(sel, test):
            mm = int(m[k])
            F = d["F"][k, :mm].astype(float)
            x_start[k] = ridge_vorhersage(ridge_k37, F)
            p[pos, 0, :mm] = x_start[k]
            p[pos, -1, :mm] = ridge_vorhersage(ridge_kern, F[:, N.spalten(False, 31)])
            ii, ss = int(d["inst"][k]), int(d["s"][k])
            nk = int(d["n_kunden"][ii])
            E = d["E"][ii, :nk, :mm].astype(float)
            C = d["C"][ii, ss, :nk].astype(float)
            for netz in ("gnn", "gnn_ohne_e3"):
                W = w[netz]
                p[pos, NETZE.index(netz), :mm] = N.gnn(W, F[:, W["meta_spalten"].astype(int)], E, C)

        gruppen = {int(g): np.flatnonzero(grp == g) for g in np.unique(grp[test])}
        pos_je_k = dict(zip(test, sel))
        for ks in gruppen.values():
            mm = int(m[ks[0]])
            for netz in ("szen", "szen_ohne_e3", "szen0"):
                W = w[netz]
                # Volle Attention-Gruppen auch bei kleiner Zustandsauswahl.
                F = d["F"][ks, :mm][:, :, W["meta_spalten"].astype(int)].astype(float)
                for k, u in zip(ks, N.szen(W, F, attention=netz != "szen0")):
                    if k in pos_je_k:
                        p[pos_je_k[k], NETZE.index(netz), :mm] = u

        pfad = a.modellordner / f"unroll_F{f}.npz"
        if pfad.is_file():
            ref = npz(pfad)
            zwischen = [(ref["z"][k, :m[k]], ref["hrel"][k]) for k in test]
        else:
            print(f"L4 F{f}: {len(test)} Zwischenrelaxationen neu rechnen", flush=True)
            jobs = [(namen[d["inst"][k]], int(d["s"][k]), d["x"][k, :m[k]], d["theta"][k], d["sk"][k], x_start[k])
                    for k in test]
            if a.prozesse == 1:
                zwischen = list(map(zwischen_job, jobs))
            else:
                with ProcessPoolExecutor(max_workers=a.prozesse) as pool:
                    zwischen = list(pool.map(zwischen_job, jobs, chunksize=4))
        W = w["unroll"]
        for pos, k, (z, hrel) in zip(sel, test, zwischen):
            mm = int(m[k])
            F = d["F"][k, :mm][:, W["meta_spalten"].astype(int)].astype(float)
            p[pos, NETZE.index("unroll"), :mm] = N.unroll(W, F, x_start[k], d["x"][k, :mm], z, hrel)

        maske = np.arange(p.shape[2])[None, :] < m[test, None]
        for j, netz in enumerate(NETZE):
            pred = p[sel, j]
            target = d["U"][test]
            if not np.all(np.isfinite(pred[maske])):
                raise RuntimeError(f"L4 F{f} {netz}: nicht endliche Vorhersage")
            rel = (kern if netz == "kern" else a.modellordner) / "vorhersagen" / f"{netz}_F{f}.npz"
            if not rel.is_file():
                if a.referenz_pflicht:
                    raise FileNotFoundError(f"L4: ungerundete Referenz fehlt: {rel}")
                pruefung[f"{netz}_F{f}"] = None
                continue
            referenz = npz(rel)["P"][test]
            if referenz.shape != pred.shape or not np.all(np.isfinite(referenz[maske])):
                raise RuntimeError(f"L4 F{f} {netz}: ungültige Referenz")
            fehler = float(np.max(np.abs(pred[maske] - referenz[maske])))
            sigmadiff = {}
            for rg, lo, hi in netz13.RUNDEN:
                dabei = maske & ((d["runde"][test] >= lo) & (d["runde"][test] <= hi))[:, None]
                if np.any(dabei):
                    sigmadiff[rg] = float(abs(np.sqrt(np.mean((pred[dabei] - target[dabei]) ** 2))
                                              - np.sqrt(np.mean((referenz[dabei] - target[dabei]) ** 2))))
            if fehler > 1e-4 or max(sigmadiff.values(), default=0) > 1e-4:
                raise RuntimeError(f"L4 F{f} {netz}: maximale Abweichung {fehler:g}; σ {sigmadiff}")
            pruefung[f"{netz}_F{f}"] = dict(max_abs=fehler, sigma_abw=sigmadiff)

    for name in sorted({p[0] for p in wahl}):
        sel = d["inst"][ids] == name_id[name]
        k = ids[sel]
        mm = int(m[k[0]])
        # E3 speichert den LP-Randwert in slog, separat für Setzen auf 0 und 1.
        richtung = (d["x"][k, :mm] < 0.5).astype(int)
        e3 = np.take_along_axis(d["F"][k, :mm, 26:28], richtung[..., None], axis=2)[..., 0]
        delta = islog(e3) / d["sk"][k, None]
        speichern(aus / f"{name}.npz", idx=d["idx"][k], modelle=NETZE, P=p[sel, :, :mm], U=d["U"][k, :mm],
                  runde=d["runde"][k], sk=d["sk"][k], delta_lp=delta)
    json_schreiben(aus / "fertig.json", dict(zustaende=len(ids), referenz=pruefung))


def online(a, namen):
    aus = a.aus / "online"
    if (aus / "fertig.json").is_file():
        return
    arme = sorted({p.parent.parent.name for p in a.online_lauf.glob("*/*/cuts.npz")})
    if not arme:
        raise FileNotFoundError(f"L10: keine cuts.npz in {a.online_lauf}")
    for name in namen:
        inst = instanz(name)
        y = [vorher(a.aus, "ystern", name, s) for s in range(inst.S)]
        x, box = y[0]["x"], np.stack([v["box_u"] for v in y])
        h = np.array([v["h"] for v in y])
        jobs = sorted(a.online_lauf.glob(f"*/{name}/cuts.npz"))
        if not jobs:
            raise FileNotFoundError(f"L10: keine cuts.npz für {name}")
        for pfad in jobs:
            arm = pfad.parent.parent.name
            z = npz(pfad)
            staende = list(jsonl(pfad.parent / "bnc.jsonl"))
            kp = [v for v in staende if any(isinstance(g, (int, float)) and abs(g - 0.5) < 1e-12
                                           for g in v.get("ziele", []))]
            if len(kp) > 1:
                raise RuntimeError(f"L10: mehrdeutiger KP-Stand für {arm}/{name}")
            stand = kp[0] if kp else {}
            n = int(stand.get("n", 0))
            if n > len(z["s"]):
                raise RuntimeError(f"L10: ungültiger KP-Stand für {arm}/{name}")
            ok = z["a"] > 1e-12
            s, art, a_theta, b, rhs = (z[k][ok] for k in ("s", "art", "a", "b", "rhs"))
            am_kp = np.flatnonzero(ok) < n
            wert = (rhs - b @ x) / a_theta
            gap = h[s] - wert
            if np.any(gap < -np.maximum(1e-5, np.abs(h[s]) * 1e-7)):
                raise RuntimeError(f"L10: gespeicherter Cut oberhalb Q_s(y*) für {arm}/{name}")
            u = slog((-b / a_theta[:, None]) * inst.m)
            box_s = box[s, 1]
            abstand = np.maximum(np.maximum(box_s[..., 0] - u, u - box_s[..., 1]), 0)
            stuetze = np.full(inst.S, -np.inf)
            np.maximum.at(stuetze, s[am_kp], wert[am_kp])
            vor = pfad.parent / "vorschlag.json"
            v = json.loads(vor.read_text(encoding="utf-8")) if vor.is_file() else {}
            vzeit = v.get("zeit_vorschlag", np.nan)
            vzahl = v.get("vorschlaege", 0)
            speichern(aus / f"{arm}__{name}.npz", s=s, art=art, gap=gap, rel_gap=gap / np.maximum(np.abs(h[s]), 1),
                      abstand_box_u=np.sqrt(np.mean(abstand ** 2, axis=1)), am_kp=am_kp, kp_n=n,
                      kp_gesamtgap=float(inst.p @ (h - stuetze)) if n else np.nan,
                      zeit_bnc=stand.get("zeit_bnc", np.nan), optimal_bnc=stand.get("optimal", False),
                      sek_vorschlag=vzeit / vzahl if vzahl else np.nan, inst=name, arm=arm)
    json_schreiben(aus / "fertig.json", dict(namen=namen, arme=arme))


def job_einzeln(job):
    modus, name, i, a = job
    ziel = rohdatei(a.aus, modus, name, i)
    t0 = time.perf_counter()
    try:
        ergebnis = globals()[modus](a.aus, name, i, a)
        speichern(ziel, **ergebnis, sekunden=time.perf_counter() - t0)
    except Exception as e:
        raise RuntimeError(f"{modus} {name}/{i}: {e}") from e
    return name, i


def sammeln(aus, modus, wahl):
    if modus not in ("boxen_oben", "boxen_exakt", "ystern", "rauschen"):
        return
    for name in sorted({p[0] for p in wahl}):
        ids = sorted(i for n, i in wahl if n == name)
        ziel = aus / modus / f"{name}.npz"
        if ziel.is_file():
            continue
        stuecke = [vorher(aus, modus, name, i) for i in ids]
        speichern(ziel, idx=ids, **{k: np.stack([z[k] for z in stuecke]) for k in stuecke[0]})


def aufgaben(a, modus, alle, namen):
    if modus == "ystern":
        return [(n, s) for n in namen for s in range(instanz(n).S)]
    limit = {"boxen_exakt": 1000, "rauschen": 1000, "schnitt2d": 4, "treppe": 3, "glatt": 3}.get(modus)
    if a.rauch:
        limit = {"boxen_exakt": 6, "rauschen": 6, "schnitt2d": 1, "treppe": 1, "glatt": 1}.get(modus, limit)
    return gruppe_wahl(alle, limit)


def arbeite(a, modus, alle, namen):
    t0 = time.perf_counter()
    print(f"{modus}: beginnt", flush=True)
    if modus == "modelle":
        modelle(a, alle)
    elif modus == "online":
        online(a, namen)
    elif modus == "bericht":
        from netz_sslp.analyse_funktion_bilder import bericht
        bericht(a.aus)
    else:
        wahl = aufgaben(a, modus, alle, namen)
        offen = [(modus, n, i, a) for n, i in wahl if not rohdatei(a.aus, modus, n, i).is_file()]
        print(f"{modus}: {len(offen)} offen, {len(wahl) - len(offen)} fertig", flush=True)
        if offen:
            if a.prozesse == 1:
                for k, _ in enumerate(map(job_einzeln, offen), 1):
                    if k % 20 == 0:
                        print(f"{modus}: {k}/{len(offen)} neu", flush=True)
            else:
                with ProcessPoolExecutor(max_workers=min(a.prozesse, len(offen))) as pool:
                    for k, _ in enumerate(pool.map(job_einzeln, offen, chunksize=2), 1):
                        if k % 20 == 0:
                            print(f"{modus}: {k}/{len(offen)} neu", flush=True)
        sammeln(a.aus, modus, wahl)
    if modus != "bericht":
        elapsed = time.perf_counter() - t0
        pfad = a.aus / modus / "fortschritt.jsonl"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        with pfad.open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict(modus=modus, sekunden=elapsed, zeit=time.strftime("%Y-%m-%dT%H:%M:%S%z"))) + "\n")
        print(f"{modus}: fertig in {elapsed:.1f} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modus", choices=("alle", *MODI))
    parser.add_argument("--inst", nargs="+", help="Instanznamen oder eindeutige Präfixe")
    parser.add_argument("--max-zustaende", type=int, help="Obergrenze insgesamt, geschichtet")
    parser.add_argument("--prozesse", type=int, default=1)
    parser.add_argument("--aus", type=Path, default=STANDARD_AUS)
    parser.add_argument("--modellordner", type=Path, default=MODELLE)
    parser.add_argument("--online-lauf", type=Path)
    parser.add_argument("--optima-lauf", type=Path, default=FREIGABE)
    parser.add_argument("--referenz-pflicht", action="store_true", help="L4 ohne ungerundete Vergleichswerte abbrechen")
    parser.add_argument("--milp-limit", type=float, default=120.0, help="Zeitlimit pro Prüf-MILP, in Sekunden")
    parser.add_argument("--rauch", action="store_true", help="kleinere L3/L6–L9; Online-Cuts vom Mac-Rauchtest")
    parser.add_argument("--ohne-bericht", action="store_true", help="bei alle den Bericht mit separatem Plot-Python bauen")
    a = parser.parse_args()
    a.aus, a.modellordner, a.optima_lauf = (p.resolve() for p in (a.aus, a.modellordner, a.optima_lauf))
    a.online_lauf = (a.online_lauf or (RAUCH if a.rauch else FREIGABE)).resolve()
    if a.modus == "bericht":
        arbeite(a, "bericht", [], [])
        return
    if not 1 <= a.prozesse <= 60 or a.milp_limit <= 0 or (a.max_zustaende is not None and a.max_zustaende < 1):
        parser.error("Benötigt 1–60 Prozesse, positives MILP-Limit und positive Zustandszahl")
    if a.rauch and a.max_zustaende is None:
        a.max_zustaende = 50
    if a.rauch and a.inst is None:
        a.inst = ["gen101"]
    alle_namen = sorted(p.parent.name for p in DATEN.glob("*/zustaende.npz"))
    namen = set()
    for prefix in a.inst or alle_namen:
        treffer = [n for n in alle_namen if n.startswith(prefix)]
        if len(treffer) != 1:
            parser.error(f"Instanz {prefix!r}: Treffer {treffer}")
        namen.add(treffer[0])
    if not namen:
        parser.error(f"Keine Zustände in {DATEN}")
    namen = sorted(namen)
    alle = gruppe_wahl([(n, i) for n in namen for i in range(len(zustaende(n)["s"]))], a.max_zustaende)

    meta = dict(version=VERSION, instanzen=namen, max_zustaende=a.max_zustaende, zustaende=len(alle), rauch=a.rauch,
                modellordner=str(a.modellordner), online_lauf=str(a.online_lauf), optima_lauf=str(a.optima_lauf),
                milp_limit=a.milp_limit, referenz_pflicht=a.referenz_pflicht)
    pfad = a.aus / "meta.json"
    if pfad.is_file() and json.loads(pfad.read_text(encoding="utf-8")) != meta:
        parser.error(f"{a.aus} gehört zu anderen Einstellungen. Für diese Kombination einen neuen Ordner verwenden.")
    if not pfad.is_file():
        json_schreiben(pfad, meta)
    modi = MODI if a.modus == "alle" else (a.modus,)
    for modus in modi:
        if modus != "bericht" or not a.ohne_bericht:
            arbeite(a, modus, alle, namen)


if __name__ == "__main__":
    main()
