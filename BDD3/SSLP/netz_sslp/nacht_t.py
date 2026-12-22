"""Nachtlauf Blöcke T und M (15.12.2026, `netz_sslp/NACHTLAUF_PLAN.md`), Treiber in .venv-g10.

Schritte (jeder setzt fort, was fehlt):
1. `vorbereiten`: Laufordner `netz_sslp/nacht/<zeit>_T`; Punkte je Zustand (`hoehe.punkte_job`), Skalen sk und
   Cache der MILP-Lösungen je Instanz (`hoehe.cache_start`).
2. `zeitprobe`: exaktes MILP am Label λ* für je 30 späte Zustände je Instanzgröße. Daraus die Zahl der
   nachgeschärften Zustände je Training und Runde (Regel im Auftrag).
3. `runden`: R Runden. Je Runde trainieren alle Zellen × Faltungen parallel in torch (`hoehe_torch.py`, E Epochen auf
   dem Ersatzmodell); dann rechnet ein Prozesspool das exakte MILP an ihren Vorschlägen für die Nachschärf-Teilmenge,
   legt die Lösungen in den Cache und (Ziel C) Masterpunkt und Dual je Zustand ab.
4. `bewerten`: Vorhersagen außerhalb der Stichprobe (Testinstanzen je Faltung) auf den zertifizierten Zuständen der
   Funktionsanalyse (Runde ≥ 2), für die Zellen und die Bezugsarme (Netz 2 überwacht, K37, GNN + E3, Kern-Ridge, λ*,
   λ* gestört mit σ 0,1 / 0,3); exakte Höhe an Anker, y*, ŷ_next, soft-min, Mastergewinn G, Treffer.
5. `bericht`: Tabellen, Block M (Rangkorrelation zu den Online-Zeiten des Freigabelaufs je Instanz) und die Regeln M und
   T; schreibt `ERGEBNIS.md` und `entscheid.json` (Leitmaß, Sieger je Ebene, trägt offline ja/nein).

Aufruf (aus BDD3/SSLP):
  python -m netz_sslp.nacht_t vorbereiten --daten <ordner mit daten.npz> [--label T]
  python -m netz_sslp.nacht_t zeitprobe <lauf>
  python -m netz_sslp.nacht_t runden <lauf> --torch-python <py> [--zellen SU-A,SU-B,SU-C,U-A,U-B,U-C] [--runden 4]
  python -m netz_sslp.nacht_t bewerten <lauf> --torch-python <py>
  python -m netz_sslp.nacht_t bericht <lauf>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SSLP))

from netz_sslp import hoehe as H  # noqa: E402

NACHT = SSLP / "netz_sslp" / "nacht"
NETZ13 = SSLP / "netz_sslp/netz13/20261213-150129_netz13"
FREIGABE = SSLP / "gesamtzeit/laeufe/20261213-184607_freigabe_netz13"
# Zellen: <Ebene>-<Ziel><Parameter>; B: τ = Zahl/100 (innere Wahl zwischen 0,05 und 0,2), C: κ = Zahl/10
ZELLEN = ["SU-A", "SU-B05", "SU-B20", "SU-C03", "SU-C10", "U-A", "U-B05", "U-B20", "U-C03", "U-C10",
          "SPU-B05", "SPU-B20"]
EBENEN = ("SU", "U", "SPU")
ZIELE_T = ("A", "B", "C03", "C10")              # Reihenfolge = Einfachheit (Gleichstand → früheres)
FALTEN = (0, 1, 2)
TAU, KAPPA = 0.1, 0.5
EPOCHEN = {"SU": 2, "U": 5, "SPU": 2}
ZELLE = re.compile(r"^(SU|U|SPU)-([ABC])(\d\d)?([hm]*)(?:\+([RKM]+)(p?))?$")   # „+RKM“: Paket BNC (nacht_bnc.py)


def _teile(zelle: str) -> tuple[str, str, str, str]:
    """(Ebene, Ziel, Zahl, Zusätze) wie `hoehe_torch.zelle_teile` (ohne torch)."""
    g = ZELLE.match(zelle)
    if not g:
        raise ValueError(f"Zellname {zelle}")
    return g.group(1), g.group(2), g.group(3) or "", g.group(4)
BEZUG = ["szen_ohne_e3", "k37", "gnn", "kern", "lam_stern", "sigma0.1", "sigma0.3"]
ONLINE = {"szen_ohne_e3": "reih_zent_b0.05_netz_szen", "k37": "reih_zent_b0.05_ridge_k37",
          "gnn": "reih_zent_b0.05_netz_gnn", "sigma0.1": "reih_zent_b0.05_s0.1"}


def _json(p: Path, d) -> None:
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, default=float, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def _meta(lauf: Path) -> dict:
    return json.loads((lauf / "meta.json").read_text(encoding="utf-8"))


def _daten(lauf: Path) -> dict:
    with np.load(Path(_meta(lauf)["daten"]) / "daten.npz") as z:
        return {k: z[k] for k in ("inst", "idx", "s", "runde", "sk", "theta", "U", "m", "grp", "faltung", "namen",
                                  "x")}


def _pool(n: int) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(max_workers=n)


# ---------------------------------------------------------------- 1. vorbereiten
def vorbereiten(daten: Path, label: str, prozesse: int) -> Path:
    jetzt = dt.datetime.now().astimezone()
    lauf = NACHT / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
    for o in ("cache", "scharf", "modelle", "gpunkte", "bewertung"):
        (lauf / o).mkdir(parents=True, exist_ok=True)
    _json(lauf / "meta.json", dict(start=jetzt.isoformat(timespec="seconds"), daten=str(daten.resolve()),
                                   befehl=" ".join(sys.argv), zellen=ZELLEN, tau=TAU, kappa=KAPPA, epochen=EPOCHEN))
    d = _daten(lauf)
    namen = [str(n) for n in d["namen"]]
    np.save(lauf / "sk.npy", d["sk"])
    M = d["U"].shape[1]
    jobs = [(namen[ii], [int(i) for i in d["idx"][d["inst"] == ii]]) for ii in range(len(namen))]
    with _pool(prozesse) as ex:
        res = list(ex.map(H.punkte_job, jobs))
    N = len(d["inst"])
    P, T, D, V = np.zeros((N, H.N_PKT, M)), np.zeros((N, H.N_PKT)), np.full((N, H.N_PKT), np.nan), np.zeros((N, H.N_PKT), bool)
    for ii, r in enumerate(res):
        k = np.flatnonzero(d["inst"] == ii)
        assert np.array_equal(d["idx"][k], r["idx"])
        P[k, :, :r["P"].shape[2]], T[k], D[k], V[k] = r["P"], r["T"], r["D"], r["V"]
    np.savez(lauf / "punkte.npz", P=P, T=T, D=D, V=V)
    for n in namen:
        np.savez(lauf / "cache" / f"{n}.npz", **H.cache_start(n))
    print(f"{lauf}: {N} Zustände, gültig je Punkt {V.mean(0).round(3).tolist()}", flush=True)
    return lauf


# ---------------------------------------------------------------- 2. Zeitprobe
def _lam(u: np.ndarray, sk: float, m: int) -> np.ndarray:
    u = np.clip(u[:m], -8, 8)
    return np.sign(u) * np.expm1(np.abs(u)) / sk


def _pk(lauf: Path) -> dict:
    with np.load(lauf / "punkte.npz") as z:
        return {k: z[k] for k in z.files}


def zeitprobe(lauf: Path, prozesse: int, je: int = 30) -> dict:
    d, pk = _daten(lauf), _pk(lauf)
    namen = [str(n) for n in d["namen"]]
    rng = np.random.default_rng(7)
    jobs = []
    for ii, n in enumerate(namen):
        k = np.flatnonzero((d["inst"] == ii) & (d["runde"] >= 4) & pk["V"][:, 0])
        for kk in rng.choice(k, min(je // 3 + 1, len(k)), replace=False):
            m = int(d["m"][kk])
            jobs.append((n, int(d["idx"][kk]), _lam(d["U"][kk], d["sk"][kk], m)[None], False, False,
                         dict(P=pk["P"][kk, :, :m], T=pk["T"][kk])))
    t0 = time.time()
    with _pool(prozesse) as ex:
        res = list(ex.map(H.bewerte_job, jobs))
    sek = {}
    for r in res:
        sek.setdefault(r["name"].split("_")[1], []).append(float(r["sekunden"][0]))
    aus = dict(median_je_m={m: float(np.median(v)) for m, v in sek.items()},
               mittel=float(np.mean([s for v in sek.values() for s in v])), n=len(res),
               wand=round(time.time() - t0, 1), prozesse=prozesse)
    _json(lauf / "zeitprobe.json", aus)
    print(json.dumps(aus), flush=True)
    return aus


# ---------------------------------------------------------------- 3. Runden
def _start(lauf: Path, zelle: str, f: int, netz: str) -> Path:
    st = _meta(lauf).get("start")                 # Nachtlauf 2: Startmodelle je Durchgang (Faltung −1 / −2) aus meta
    if isinstance(st, dict):
        return SSLP / st[str(f)]
    ebene = _teile(zelle)[0]
    if ebene == "SPU":
        return lauf / "sstrich" / "modelle" / f"szen_ohne_e3_F{f}.npz"
    return NETZ13 / "modelle" / (f"szen_ohne_e3_F{f}.npz" if netz == "szen" else f"gnn_ohne_e3_F{f}.npz")


def _kenn(zelle: str, netz: str, f: int, saat: int = 0) -> str:
    return f"{zelle}_{netz}_F{f}" + (f"_s{saat}" if saat else "")


def _torch(py: str, lauf: Path, zelle: str, f: int, runde: int, threads: int, nsch: int, netz: str = "szen",
           saat: int = 0, epochen: int | None = None) -> int:
    ebene = _teile(zelle)[0]
    cmd = [py, "-m", "netz_sslp.hoehe_torch", str(lauf), zelle, str(f), "--runde", str(runde), "--epochen",
           str(EPOCHEN[ebene] if epochen is None else epochen), "--netz", netz, "--threads", str(threads), "--tau",
           str(TAU), "--kappa", str(KAPPA), "--scharf", str(nsch), "--saat", str(saat)]
    if not _meta(lauf).get("zufallsstart_ohne_startdatei"):
        cmd += ["--start", str(_start(lauf, zelle, f, netz))]
    with open(lauf / "modelle" / f"{_kenn(zelle, netz, f, saat)}.log", "a", encoding="utf-8") as log:
        return subprocess.call(cmd, cwd=SSLP, stdout=log, stderr=subprocess.STDOUT,
                               env=dict(os.environ, PYTHONUNBUFFERED="1"))


def _scharf_auswerten(lauf: Path, dateien: list[Path], prozesse: int) -> dict:
    """Exakte MILPs an den Vorschlägen; neue Lösungen in den Cache, Masterpunkte für Ziel C."""
    d, pk = _daten(lauf), _pk(lauf)
    namen = [str(n) for n in d["namen"]]
    jobs, herkunft = [], []
    for f in dateien:
        z = np.load(f)
        kenn = f.name.rsplit("_r", 1)[0]
        c_ziel = _teile(kenn.split("_")[0])[1] == "C"
        for k, u in zip(z["k"], z["u"]):
            m = int(d["m"][k])
            jobs.append((namen[d["inst"][k]], int(d["idx"][k]), _lam(u, d["sk"][k], m)[None], c_ziel, True,
                         dict(P=pk["P"][k, :, :m], T=pk["T"][k])))
            herkunft.append((kenn, int(k)))
    t0 = time.time()
    with _pool(prozesse) as ex:
        res = list(ex.map(H.bewerte_job, jobs, chunksize=4))
    neu = {}
    gp: dict[str, dict] = {}
    M = d["U"].shape[1]
    sek = []
    for (kenn, k), r in zip(herkunft, res):
        n = r["name"]
        e = neu.setdefault(n, dict(s=[], z=[], q=[]))
        zz = np.r_[r["z"], r["pool_z"]] if len(r["pool_q"]) else r["z"]
        qq = np.r_[r["qz"], r["pool_q"]]
        e["s"] += [r["s"]] * len(qq)
        e["z"] += list(zz)
        e["q"] += list(qq)
        sek += list(r["sekunden"])
        if "G" in r:
            g = gp.setdefault(kenn, dict(k=[], y=[], theta=[], w=[]))
            y = np.zeros(M)
            y[:len(r["y_neu"][0])] = r["y_neu"][0]
            g["k"].append(k)
            g["y"].append(y)
            g["theta"].append(r["theta_neu"][0])
            g["w"].append(min(1.0, max(0.0, r["mu"][0] / max(r["p_s"], 1e-12))))
    zeilen_neu = 0
    for n, e in neu.items():
        with np.load(lauf / "cache" / f"{n}.npz") as c:
            alt = {k: c[k] for k in c.files}
        m = alt["z"].shape[1]
        c2 = H.cache_dazu(alt, np.asarray(e["s"]), np.asarray(e["z"])[:, :m], np.asarray(e["q"]))
        zeilen_neu += len(c2["q"]) - len(alt["q"])
        np.savez(lauf / "cache" / f"{n}.npz", **c2)
    N = len(d["inst"])
    for kenn, g in gp.items():
        p = lauf / "gpunkte" / f"{kenn}.npz"
        if p.exists():
            with np.load(p) as z:
                Y, Th, W = z["y"].copy(), z["theta"].copy(), z["w"].copy()
        else:
            Y, Th, W = np.zeros((N, M), np.float32), np.zeros(N, np.float32), np.zeros(N, np.float32)
        Y[g["k"]], Th[g["k"]], W[g["k"]] = np.asarray(g["y"]), np.asarray(g["theta"]), np.asarray(g["w"])
        np.savez(p, y=Y, theta=Th, w=W)
    return dict(milps=len(jobs), neue_zeilen=zeilen_neu, wand=round(time.time() - t0, 1),
                median_s=float(np.median(sek)) if sek else 0.0)


def runden(lauf: Path, py: str, aufgaben: list[tuple], plan: list[tuple], prozesse: int, threads: int,
           stand_name: str = "runden.jsonl") -> None:
    """aufgaben = [(zelle, falte, netz, saat)]; plan = [(epochen oder None, nachschärfen)] je Runde.
    Je Runde alle Trainings parallel (torch), dann die exakten MILPs an ihren Vorschlägen (Cache, Masterpunkte)."""
    stand = lauf / stand_name
    fertig = {json.loads(z)["runde"] for z in stand.read_text(encoding="utf-8").splitlines() if z.strip()} \
        if stand.exists() else set()
    parallel = max(1, prozesse // threads)
    marke = stand_name.split(".")[0]
    for r, (ep, nsch) in enumerate(plan, start=1):
        if r in fertig:
            continue
        t0 = time.time()
        rr = r if marke == "runden" else 100 * (1 + sum(map(ord, marke)) % 90) + r      # eigene Rundennummer je Folge
        with ThreadPoolExecutor(parallel) as ex:
            rc = list(ex.map(lambda a: _torch(py, lauf, a[0], a[1], rr, threads, nsch, a[2], a[3], ep), aufgaben))
        if any(rc):
            raise RuntimeError(f"{stand_name} Runde {r}: torch-Rückgaben {rc}")
        t1 = time.time()
        kenne = {_kenn(z, n, f, s) for z, f, n, s in aufgaben}
        dateien = [p for p in (lauf / "scharf").glob(f"*_r{rr}.npz")
                   if p.name.rsplit("_r", 1)[0] in kenne and np.load(p)["k"].size]
        info = _scharf_auswerten(lauf, dateien, prozesse) if dateien else dict(milps=0)
        info.update(runde=r, epochen=ep, nachschaerfen_je_training=nsch, trainings=len(aufgaben),
                    torch_s=round(t1 - t0, 1), ende=dt.datetime.now().astimezone().isoformat(timespec="seconds"))
        with open(stand, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(info) + "\n")
        print(f"{stand_name} Runde {r}: {json.dumps(info)}", flush=True)


def plan_haupt(lauf: Path, prozesse: int, budget_s: float, runden_n: int, n_trainings: int) -> list[tuple]:
    zp = json.loads((lauf / "zeitprobe.json").read_text(encoding="utf-8"))
    n = int(np.clip(budget_s * prozesse / max(zp["mittel"], 1e-3) / (n_trainings * max(runden_n - 1, 1)), 200, 1500))
    return [(None, n)] * (runden_n - 1) + [(None, 0)]


# ---------------------------------------------------------------- 4. Bewertung
def stichprobe(d: dict) -> np.ndarray:
    """Zertifizierte Zustände der Funktionsanalyse mit Runde ≥ 2 (Index in daten.npz)."""
    namen = [str(n) for n in d["namen"]]
    k = []
    for ii, n in enumerate(namen):
        z = set(H.zertifikate(n))
        sel = np.flatnonzero((d["inst"] == ii) & (d["runde"] >= 2))
        k += [kk for kk in sel if int(d["idx"][kk]) in z]
    return np.asarray(sorted(k))


def bezug_vorhersagen(lauf: Path, k: np.ndarray) -> dict:
    """u-Vorhersagen der Bezugsarme außerhalb der Stichprobe (Faltungsmodell der Testinstanz), wie im Wirt."""
    from netz_sslp import netz13_np as N
    from netz_sslp.analyse_funktion import ridge_vorhersage
    from netz_sslp.orakel_online import stoeren
    with np.load(Path(_meta(lauf)["daten"]) / "daten.npz") as z:
        F, E, C, nk, grp = z["F"], z["E"], z["C"], z["n_kunden"], z["grp"]
    d = _daten(lauf)
    M = d["U"].shape[1]
    sstr = lauf / "sstrich" / "modelle"
    bezug = BEZUG + (["sstrich"] if (sstr / "szen_ohne_e3_F2.npz").exists() else [])
    out = {a: np.full((len(k), M), np.nan) for a in bezug}
    pos = {int(kk): a for a, kk in enumerate(k)}
    fa = d["faltung"][d["inst"][k]]
    for f in FALTEN:
        sel = k[fa == f]
        if not len(sel):
            continue
        W = {n: N.laden(NETZ13 / "modelle" / f"{n}_F{f}.npz") for n in ("gnn", "szen_ohne_e3")}
        rk37 = H.npz(NETZ13 / "modelle" / f"k37_F{f}.npz")
        rkern = H.npz(NETZ13 / "modelle" / f"kern_F{f}.npz")
        for kk in sel:
            m, ii, s = int(d["m"][kk]), int(d["inst"][kk]), int(d["s"][kk])
            Fk = F[kk, :m].astype(float)
            a = pos[int(kk)]
            out["k37"][a, :m] = ridge_vorhersage(rk37, Fk)
            out["kern"][a, :m] = ridge_vorhersage(rkern, Fk[:, N.spalten(False, 31)])
            Wg = W["gnn"]
            out["gnn"][a, :m] = N.gnn(Wg, Fk[:, Wg["meta_spalten"].astype(int)], E[ii, :nk[ii], :m].astype(float),
                                      C[ii, s, :nk[ii]].astype(float))
        szen_arme = {"szen_ohne_e3": W["szen_ohne_e3"]}
        if "sstrich" in out:
            szen_arme["sstrich"] = N.laden(sstr / f"szen_ohne_e3_F{f}.npz")
        for name, Ws in szen_arme.items():
            for g in np.unique(grp[sel]):
                ks = np.flatnonzero(grp == g)
                m = int(d["m"][ks[0]])
                for kk, u in zip(ks, N.szen(Ws, F[ks, :m][:, :, Ws["meta_spalten"].astype(int)].astype(float), True)):
                    if int(kk) in pos:
                        out[name][pos[int(kk)], :m] = np.clip(u, -float(Ws["meta_umax"]), float(Ws["meta_umax"]))
    for a, kk in enumerate(k):
        m, th = int(d["m"][kk]), float(d["theta"][kk])
        out["lam_stern"][a, :m] = d["U"][kk, :m]
        lam = np.sign(d["U"][kk, :m]) * np.expm1(np.abs(d["U"][kk, :m])) / d["sk"][kk]
        z = np.random.default_rng(int(d["idx"][kk]) * 7919 + int(d["inst"][kk])).standard_normal(m)
        for sig in (0.1, 0.3):
            g = stoeren(-lam, sig, th, z)
            sk = m / max(abs(th), 1.0)
            out[f"sigma{sig}"][a, :m] = np.sign(-g * sk) * np.log1p(np.abs(g * sk))
    return out


def _vorhersage_laden(lauf: Path, py: str, zelle: str, netz: str, f: int, saat: int, threads: int) -> dict:
    """{Zustand: u} der Testinstanzen der Faltung f (Vorhersage einmal rechnen, dann aus der Datei)."""
    kenn = _kenn(zelle, netz, f, saat)
    ziel = lauf / "bewertung" / f"vorhersage_{kenn}.npz"
    if not ziel.exists():
        rc = subprocess.call([py, "-m", "netz_sslp.hoehe_torch", str(lauf), zelle, str(f), "--netz", netz, "--threads",
                              str(threads), "--saat", str(saat), "--vorhersage", str(ziel)], cwd=SSLP)
        if rc:
            raise RuntimeError(f"Vorhersage {kenn}: Rückgabe {rc}")
    with np.load(ziel) as v:
        return {int(kk): u for kk, u in zip(v["k"], v["u"])}


def modelle_vorhanden(lauf: Path) -> dict:
    """{(zelle, netz, saat): [falten]} aller trainierten Modelle."""
    aus: dict[tuple, list] = {}
    for q in (lauf / "modelle").glob("*.npz"):
        teile = q.stem.split("_")
        if len(teile) < 3 or not ZELLE.match(teile[0]):
            continue
        saat = int(teile[3][1:]) if len(teile) > 3 else 0
        aus.setdefault((teile[0], teile[1], saat), []).append(int(teile[2][1:]))
    return aus


def innere_wahl(lauf: Path, ebene: str, zus: str = "", netz: str = "szen") -> dict:
    """τ je Faltung: die B-Zelle (B05 oder B20) mit dem besseren gemeinsamen Prüfmaß (soft-min τ 0,1 auf den inneren
    Prüfinstanzen, letzte Runde). {falte: zelle}."""
    aus = {}
    for f in FALTEN:
        best, bw = None, -np.inf
        for zahl in ("05", "20"):
            z = f"{ebene}-B{zahl}{zus}"
            q = lauf / "modelle" / f"{_kenn(z, netz, f)}.jsonl"
            if not q.exists():
                continue
            w = json.loads(q.read_text(encoding="utf-8").strip().splitlines()[-1])["pruef_gemein"]
            if w > bw:
                best, bw = z, w
        if best:
            aus[f] = best
    return aus


def bewerten(lauf: Path, py: str, prozesse: int, threads: int, max_zustaende: int = 0) -> None:
    """Alle vorhandenen Modelle und die Bezugsarme exakt auf der Stichprobe. Zusammengesetzte Arme: „<Ebene>-B…“ mit
    innerer Wahl von τ je Faltung; „ensemble“ = Mittel der Saaten des SU-Siegers. Arme mit nur einem Teil der Faltungen
    (T4 GNN: F0) bekommen in den übrigen Zuständen NaN und werden im Bericht nur auf ihren Faltungen verglichen."""
    d, pk = _daten(lauf), _pk(lauf)
    namen = [str(n) for n in d["namen"]]
    k = stichprobe(d)
    if max_zustaende:                                # nur Rauchtest
        k = np.sort(np.random.default_rng(3).choice(k, min(max_zustaende, len(k)), replace=False))
    arme = bezug_vorhersagen(lauf, k)
    M = d["U"].shape[1]
    fa = d["faltung"][d["inst"][k]]
    vorh = modelle_vorhanden(lauf)

    def arm_aus(teile: dict) -> np.ndarray:          # teile = {falte: (zelle, netz, saat)}
        U = np.full((len(k), M), np.nan)
        for f, (z, n, s) in teile.items():
            v = _vorhersage_laden(lauf, py, z, n, f, s, threads)
            for a in np.flatnonzero(fa == f):
                U[a] = v[int(k[a])]
        return U

    for (z, n, s), fs in sorted(vorh.items()):
        if s == 0:
            arme[z if n == "szen" else f"{z}_{n}"] = arm_aus({f: (z, n, 0) for f in fs})
    for ebene in EBENEN:                             # innere Wahl von τ
        for zus in ("", "h", "m"):
            w = innere_wahl(lauf, ebene, zus)
            if len(w) == len(FALTEN):
                arme[f"{ebene}-B{zus}"] = arm_aus({f: (z, "szen", 0) for f, z in w.items()})
    streu = np.full(len(k), np.nan)
    ens = [(z, n, s) for (z, n, s) in vorh if s > 0]
    if ens:                                          # T6: Saaten 1..4 je Faltung, Saat 0 = Sieger
        je_f = json.loads((lauf / "entscheid.json").read_text(encoding="utf-8"))["sieger_falten"]["SU"]
        saaten = sorted({s for _, _, s in ens})
        Us = [arm_aus({int(f): (z, "szen", s) for f, z in je_f.items()}) for s in [0] + saaten]
        Us = np.stack(Us)
        arme["ensemble"] = Us.mean(0)
        streu = np.nanmean(Us.std(0), axis=1)
    namen_arme = list(arme)
    jobs = []
    for a, kk in enumerate(k):
        m = int(d["m"][kk])
        L = np.stack([_lam(np.nan_to_num(arme[n][a]), d["sk"][kk], m) for n in namen_arme])
        jobs.append((namen[d["inst"][kk]], int(d["idx"][kk]), L, True, False, dict(P=pk["P"][kk, :, :m], T=pk["T"][kk])))
    t0 = time.time()
    with _pool(prozesse) as ex:
        res = list(ex.map(H.bewerte_job, jobs, chunksize=2))
    A = len(namen_arme)
    Hm, G = np.full((len(k), A, H.N_PKT), np.nan), np.full((len(k), A), np.nan)
    TR = np.full((len(k), A, 2), np.nan)
    for a, (kk, r) in enumerate(zip(k, res)):
        Hm[a], G[a] = r["H"], r["G"]
        t = H.treffer(r["name"], r["i"], r["H"][:, 0])
        if t is not None:
            TR[a] = t
    fehlt = np.stack([np.isnan(arme[n][:, 0]) for n in namen_arme], 1)     # Arm ohne Modell für diese Faltung
    Hm[fehlt], G[fehlt], TR[fehlt] = np.nan, np.nan, np.nan
    np.savez(lauf / "bewertung" / "exakt_szen.npz", k=k, arme=np.array(namen_arme), H=Hm, G=G, TR=TR,
             D=pk["D"][k], V=pk["V"][k], runde=d["runde"][k], inst=d["inst"][k], streu=streu)
    print(f"Bewertung: {len(k)} Zustände × {A} Arme, {time.time() - t0:.0f} s", flush=True)


# ---------------------------------------------------------------- 5. Bericht mit Regeln M und T
def masse(lauf: Path) -> tuple[list, dict, dict]:
    """Arme, Maße je Zustand und Arm (N, A; größer = besser) und Zusatzdaten (Runde, Instanz)."""
    with np.load(lauf / "bewertung" / "exakt_szen.npz") as z:
        e = {k: z[k] for k in z.files}
    arme = [str(a) for a in e["arme"]]
    R = H.relativ(e["H"], e["D"][:, None, :], e["V"][:, None, :])        # (N, A, 3)
    Rk = np.clip(R, -3, 1)
    i_l = arme.index("lam_stern")
    Gs = e["G"][:, i_l:i_l + 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        Grel = np.where(Gs > 1e-9, e["G"] / Gs, np.nan)
    M = {"h_anker": Rk[:, :, 0], "h_ystern": Rk[:, :, 1], "h_naechster": Rk[:, :, 2],
         "softmin": H.softmin(Rk, TAU), "G_rel": np.clip(Grel, -3, 3), "treffer_1": e["TR"][:, :, 1],
         "treffer_0": e["TR"][:, :, 0]}
    return arme, M, e


def _mittel(v, maske) -> float:
    with np.errstate(all="ignore"):
        x = v[maske]
        return float(np.nanmean(x)) if np.isfinite(x).any() else float("nan")


def je_instanz(arme, M, e) -> dict:
    return {a: {m: {int(ii): _mittel(v[:, j], e["inst"] == ii) for ii in np.unique(e["inst"])} for m, v in M.items()}
            for j, a in enumerate(arme)}


def online_je_instanz() -> dict:
    """Freigabelauf (gen12, KP 0,5 %): je Arm und Instanz Gesamtzeit, Wirt ohne Vorschlagszeit, B&C."""
    from gesamtzeit.lauf import gesamtzeit, laden_lauf
    dd, meta = laden_lauf(FREIGABE)
    kappe = meta["zeitlimit"] + meta["bnc_limit"]
    aus = {}
    for kurz, arm in ONLINE.items():
        for ii, n in enumerate(meta["instanzen"]):
            T, _ = gesamtzeit(dd[arm, n], 0.5, kappe)
            st = next(s for s in dd[arm, n]["staende"] if 0.5 in s["ziele"])
            V = [json.loads(z) for z in open(FREIGABE / arm / n / "verlauf.jsonl", encoding="utf-8")]
            v0 = max((r for r in V if r["zeit"] <= st["zeit"] + 1e-6), key=lambda r: r["zeit"])
            aus.setdefault(kurz, {})[n] = dict(T=T, wirt_ohne=st["zeit"] - v0.get("vorschlag", 0.0),
                                               bnc=st.get("zeit_bnc") or kappe, T_ohne=T - v0.get("vorschlag", 0.0))
    return aus


def _raenge(a) -> np.ndarray:
    a = np.asarray(a, float)
    o = np.argsort(a, kind="mergesort")
    r = np.empty(len(a))
    r[o] = np.arange(len(a))
    for v in np.unique(a):                            # Bindungen: mittlerer Rang
        k = a == v
        r[k] = r[k].mean()
    return r


def _spearman(a, b) -> float:
    """Rangkorrelation (ohne scipy, .venv-g10 hat keins)."""
    ra, rb = _raenge(a), _raenge(b)
    if ra.std() == 0 or rb.std() == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def regel_m(ji: dict, namen: list[str]) -> dict:
    """Je Maß: mittlere Rangkorrelation innerhalb der Instanzen über die 4 Online-Arme des Freigabelaufs zwischen Maß
    und Zeit (negativ = besseres Maß, kürzere Zeit). Leitmaß = Maß mit dem kleinsten ρ zur Gesamtzeit ohne
    Vorschlagszeit, wenn ρ ≤ −0,7; sonst Ersatzregel (Mittel aus h_anker und G_rel; Plan: „mittlerer Rang aus Höhe an ŷ
    und ΣG“). Nur der Freigabelauf hat Online-Zeiten auf gen12 für Arme mit Offline-Zuständen; die Stufen 2/3 liefen auf
    anderen Instanzen und lassen sich nicht zuordnen."""
    on = online_je_instanz()
    arme = list(ONLINE)
    erg = {}
    for mass in next(iter(ji.values())):
        z = {}
        for groesse in ("T_ohne", "wirt_ohne", "bnc"):
            rs = []
            for ii, n in enumerate(namen):
                x = [ji[a][mass].get(ii, np.nan) for a in arme]
                y = [on[a][n][groesse] for a in arme]
                if np.all(np.isfinite(x)) and len(set(np.round(x, 9))) > 1:
                    rs.append(_spearman(x, y))
            z[groesse] = float(np.nanmean(rs)) if rs else float("nan")
        erg[mass] = z
    kand = {m: v["T_ohne"] for m, v in erg.items() if m != "treffer_0"}
    best = min(kand, key=lambda m: kand[m] if np.isfinite(kand[m]) else 9)
    leit = best if kand[best] <= -0.7 else "ersatz"
    return dict(korrelationen=erg, leitmass=leit, bestes=best, rho=kand[best])


def leit_je_zustand(M: dict, leit: str) -> np.ndarray:
    return 0.5 * (M["h_anker"] + M["G_rel"]) if leit == "ersatz" else M[leit]


def vergleich(L: np.ndarray, arme: list, e: dict, d: dict, a: str, b: str, spaet: bool = True) -> dict:
    """Leitmaß von Arm a gegen b auf den Zuständen, die beide haben (spät: Runde ≥ 4); relativ und je Faltung."""
    ja, jb = arme.index(a), arme.index(b)
    ok = np.isfinite(L[:, ja]) & np.isfinite(L[:, jb]) & ((e["runde"] >= 4) if spaet else True)
    wa, wb = _mittel(L[:, ja], ok), _mittel(L[:, jb], ok)
    fa = d["faltung"][e["inst"]]
    besser = [(_mittel(L[:, ja], ok & (fa == f)) > _mittel(L[:, jb], ok & (fa == f))) for f in FALTEN
              if (ok & (fa == f)).any()]
    rel = (wa - wb) / max(abs(wb), 1e-9)
    return dict(a=a, b=b, wert=wa, bezug=wb, relativ=rel, faltungen_besser=int(sum(besser)), faltungen=len(besser),
                n=int(ok.sum()))


def sieger_bestimmen(L, arme, e, d) -> tuple[dict, dict]:
    """Regel T: je Ebene unter A, B (innere Wahl τ), C03, C10 das beste Leitmaß; innerhalb 2 % das einfachere."""
    sieger, je_falte = {}, {}
    spaet = e["runde"] >= 4
    for ebene in EBENEN:
        kand = [f"{ebene}-{z}" for z in ZIELE_T if f"{ebene}-{z}" in arme]
        if not kand:
            continue
        w = {c: _mittel(L[:, arme.index(c)], spaet) for c in kand}
        bw = max(w.values())
        sieger[ebene] = next(c for c in kand if w[c] >= bw - 0.02 * abs(bw))
    return sieger, je_falte


def sieger_falten(lauf: Path, zelle: str) -> dict:
    """{falte: echte Zelle}: bei „<Ebene>-B…“ die innere Wahl von τ, sonst die Zelle selbst."""
    ebene, ziel, zahl, zus = _teile(zelle)
    if ziel == "B" and not zahl:
        return {f: z for f, z in innere_wahl(lauf, ebene, zus).items()}
    return {f: zelle for f in FALTEN}


def bericht(lauf: Path) -> str:
    arme, M, e = masse(lauf)
    d = _daten(lauf)
    namen = [str(n) for n in d["namen"]]
    ji = je_instanz(arme, M, e)
    rm = regel_m(ji, namen)
    leit = rm["leitmass"]
    L = leit_je_zustand(M, leit)
    bez = "szen_ohne_e3"
    sieger, _ = sieger_bestimmen(L, arme, e, d)
    traegt = {}
    for ebene, c in sieger.items():
        v = vergleich(L, arme, e, d, c, bez)
        v["traegt"] = bool(v["relativ"] >= 0.10 and v["faltungen_besser"] == v["faltungen"] == 3)
        traegt[ebene] = v
    beste_ebene = max(traegt, key=lambda x: traegt[x]["wert"]) if traegt else None
    ent = dict(regel_m=rm, sieger=sieger, traegt=traegt, beste_ebene=beste_ebene,
               sieger_falten={eb: sieger_falten(lauf, c) for eb, c in sieger.items()},
               tau_wahl={eb: innere_wahl(lauf, eb) for eb in EBENEN})
    spaet = e["runde"] >= 4
    zl = [f"# Nachtlauf Blöcke M und T: `{lauf.name}`", "",
          "Exakte Bewertung außerhalb der Stichprobe (Faltungsmodell der Testinstanz) auf den zertifizierten Zuständen der "
          "Funktionsanalyse mit Runde ≥ 2 (Wert „spät“: Runde ≥ 4). Maße größer = besser: relative Höhe (auf [−3, 1] "
          f"geklemmt) an Anker, y*, ŷ_next, soft-min (τ {TAU}), Mastergewinn relativ zu λ*, Treffer der 1-%-Nahoptimalmenge. "
          "Verfahren in den Köpfen von `netz_sslp/hoehe.py`, `hoehe_torch.py`, `nacht_t.py`.", "",
          "## Maße je Arm (alle / spät)", "",
          "| Arm | Zustände | h Anker | h y* | h ŷ_next | soft-min | G/G(λ*) | Treffer 1 % | Treffer 0 |",
          "|---|--:|" + "--:|" * 7]
    for j, a in enumerate(arme):
        n = int(np.isfinite(M["h_anker"][:, j]).sum() + np.isnan(M["h_anker"][:, j]).sum() * 0)
        n = int(np.isfinite(e["H"][:, j, 0]).sum())
        zl.append(f"| {a} | {n} | " + " | ".join(
            f"{_mittel(M[m][:, j], np.ones(len(spaet), bool)):.3f} / {_mittel(M[m][:, j], spaet):.3f}"
            for m in ("h_anker", "h_ystern", "h_naechster", "softmin", "G_rel", "treffer_1", "treffer_0")) + " |")
    zl += ["", "## Block M: welches Maß sagt online voraus?", "",
           "Mittlere Rangkorrelation innerhalb der 12 Instanzen über die Online-Arme des Freigabelaufs (Netz 2, K37, "
           "GNN + E3, Orakel σ 0,1) zwischen Maß und Zeit; negativ = besseres Maß, kürzere Zeit. q nach Z3 entfällt "
           "(in Schritt 0 als Freigabemaß widerlegt).", "",
           "| Maß | Gesamtzeit ohne Vorschlag | Wirt ohne Vorschlag | B&C |", "|---|--:|--:|--:|"]
    for m, v in rm["korrelationen"].items():
        zl.append(f"| {m} | {v['T_ohne']:.2f} | {v['wirt_ohne']:.2f} | {v['bnc']:.2f} |")
    zl += ["", f"**Regel M:** bestes Maß {rm['bestes']} (ρ {rm['rho']:.2f}); Leitmaß: **{leit}**"
               + (" (Ersatzregel: Mittel aus h Anker und G/G(λ*); kein Maß sagt voraus, ρ > −0,7)" if leit == "ersatz" else ""),
           "", "## Regel T (je Ebene beste Zelle; trägt offline: ≥ 10 % besser als Netz 2 überwacht, alle 3 Faltungen)", "",
           f"Innere Wahl von τ je Faltung: {json.dumps(ent['tau_wahl'], ensure_ascii=False)}", "",
           "| Ebene | Siegerzelle | Leitmaß spät | Netz 2 überwacht | relativ | Faltungen besser | trägt offline |",
           "|---|---|--:|--:|--:|--:|---|"]
    for eb, v in traegt.items():
        zl.append(f"| {eb} | {v['a']} | {v['wert']:.3f} | {v['bezug']:.3f} | {v['relativ']:+.1%} | "
                  f"{v['faltungen_besser']}/{v['faltungen']} | {'ja' if v['traegt'] else 'nein'} |")
    # Zusätze, soweit vorhanden
    zus = []
    if "sstrich" in arme:
        v = vergleich(L, arme, e, d, "sstrich", bez)
        zus.append(("Entrauschtes Label S′ (überwacht)", "S′ allein gegen Netz 2 überwacht", v, 0.10))
    for eb, c in sieger.items():
        cm = c + "m"
        if cm in arme:
            v = vergleich(L, arme, e, d, cm, c)
            zus.append((f"T3 Ersatzmodell gegen MILP ({eb})", f"{cm} gegen {c}", v, 0.05))
    if beste_ebene:
        c = sieger[beste_ebene]
        if c + "h" in arme:
            v = vergleich(L, arme, e, d, c + "h", c)
            v["t5_ausgeloest"] = bool(v["relativ"] >= 0.03)
            ent["t5_ausgeloest"] = v["t5_ausgeloest"]
            zus.append(("Typ 4a Verlauf als Eingabe", f"{c}h gegen {c} (T5/GRU ausgelöst ab +3 %)", v, 0.03))
    gnn_arme = [a for a in arme if a.endswith("_gnn") and "SU" in sieger and a.startswith(sieger["SU"].split("_")[0])]
    for ga in gnn_arme:
        v = vergleich(L, arme, e, d, ga, sieger["SU"])
        zus.append(("T4 GNN unter dem Siegerziel (nur F0)", f"{ga} gegen {sieger['SU']}", v, 0.10))
    if zus:
        zl += ["", "## Zusätze", "", "| Frage | Vergleich | Leitmaß spät | Bezug | relativ | Faltungen besser | Schwelle | Ergebnis |",
               "|---|---|--:|--:|--:|--:|--:|---|"]
        for frage, text, v, schw in zus:
            erg = "trägt" if v["relativ"] >= schw and v["faltungen_besser"] == v["faltungen"] else (
                "trägt nicht" if v["relativ"] < 0 or v["faltungen_besser"] == 0 else "offen")
            zl.append(f"| {frage} | {text} | {v['wert']:.3f} | {v['bezug']:.3f} | {v['relativ']:+.1%} | "
                      f"{v['faltungen_besser']}/{v['faltungen']} | {schw:.0%} | {erg} |")
        ent["zusaetze"] = [dict(frage=f, vergleich=t, **v) for f, t, v, _ in zus]
    _json(lauf / "entscheid.json", ent)
    kal = kalibrierung(lauf) if "ensemble" in arme else None
    if kal:
        zl += ["", "## T6: Ensemble und Kalibrierung (5 Saaten des SU-Siegers)", "",
               f"- Rangkorrelation Streuung ↔ Höhenverlust am Anker: ρ = {kal['rho']:.2f} ({kal['n']} Zustände), "
               f"{'kalibriert' if kal['kalibriert'] else 'nicht kalibriert'} (Schwelle ρ ≥ 0,3).",
               f"- Gating (nur Streuung ≤ Median): h Anker {kal['h_anker_alle']:.3f} → {kal['h_anker_unter_median']:.3f}, "
               f"Treffer 1 % {kal['treffer1_alle']:.3f} → {kal['treffer1_unter_median']:.3f}.",
               f"- Ensemble-Mittel h Anker {kal['ensemble_h_anker']:.3f} (Zeile „ensemble“ oben).",
               "- MC-Dropout entfällt: Netz 2 hat kein Dropout."]
        ent["kalibrierung"] = kal
        _json(lauf / "entscheid.json", ent)
    text = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def kalibrierung(lauf: Path) -> dict | None:
    """Rangkorrelation Streuung ↔ Höhenverlust (1 − h̃ am Anker) des SU-Siegers; Gating bei Streuung unter dem Median."""
    with np.load(lauf / "bewertung" / "exakt_szen.npz") as z:
        e = {k: z[k] for k in z.files}
    if not np.isfinite(e["streu"]).any():
        return None
    arme = [str(a) for a in e["arme"]]
    ent = json.loads((lauf / "entscheid.json").read_text(encoding="utf-8"))
    j = arme.index(ent["sieger"]["SU"])
    je = arme.index("ensemble")
    R = np.clip(H.relativ(e["H"], e["D"][:, None, :], e["V"][:, None, :]), -3, 1)
    ok = np.isfinite(R[:, j, 0]) & np.isfinite(e["streu"])
    rho = _spearman(e["streu"][ok], 1 - R[ok, j, 0])
    unten = ok & (e["streu"] <= np.nanmedian(e["streu"][ok]))
    return dict(rho=rho, kalibriert=bool(rho >= 0.3), n=int(ok.sum()),
                h_anker_alle=float(np.nanmean(R[ok, j, 0])), h_anker_unter_median=float(np.nanmean(R[unten, j, 0])),
                treffer1_alle=float(np.nanmean(e["TR"][ok, j, 1])), treffer1_unter_median=float(np.nanmean(e["TR"][unten, j, 1])),
                ensemble_h_anker=float(np.nanmean(R[ok, je, 0])))


# ---------------------------------------------------------------- S′ und Verlaufsdaten (vor den Runden)
def _sstrich_job(job: tuple) -> tuple[np.ndarray, np.ndarray, int]:
    """Je Zustand der Instanz: λ kleinster Norm (‖λ·sk‖²) mit Ersatzhöhe ≥ 0,99 · h* (QP über den Cache des
    Szenarios). Nur Zustände mit gültigem Anker; sonst bleibt λ*."""
    import gurobipy as gp
    from gurobipy import GRB
    name, ks, idx, x, theta, sk, U, gueltig = job
    b = H.zustaende(name)
    c = H.cache_start(name)
    env = H.umgebung()
    out, geaendert = U.copy(), 0
    for a, (i, xx, th, s_k, ok) in enumerate(zip(idx, x, theta, sk, gueltig)):
        if not ok:
            continue
        s, hs = int(b["s"][i]), float(b["h_stern"][i])
        m = len(xx)
        z = c["s"] == s
        Z, Q = c["z"][z].astype(float), c["q"][z]
        md = gp.Model(env=env)                         # ohne Matrix-API (.venv-g10 hat kein scipy)
        md.Params.OutputFlag = 0
        lam = [md.addVar(lb=-GRB.INFINITY) for _ in range(m)]
        tt = md.addVar(lb=-GRB.INFINITY)
        for zr, qr in zip(Z, Q):
            md.addLConstr(gp.LinExpr([1.0] + list(zr[:m]), [tt] + lam), GRB.LESS_EQUAL, float(qr))
        md.addLConstr(gp.LinExpr([1.0] + list(xx), [tt] + lam), GRB.GREATER_EQUAL, th + 0.99 * hs)
        qe = gp.QuadExpr()
        for v_ in lam:
            qe.add(v_ * v_, s_k * s_k)
        md.setObjective(qe, GRB.MINIMIZE)
        md.optimize()
        if md.Status == GRB.OPTIMAL:
            v = np.asarray([v_.X for v_ in lam]) * s_k
            out[a, :m] = np.sign(v) * np.log1p(np.abs(v))
            geaendert += 1
    return ks, out, geaendert


def sstrich(lauf: Path, py: str, prozesse: int, threads: int, epochen: int | None = None) -> None:
    """S′: entrauschtes Label je Zustand, dann Netz 2 überwacht darauf (`netz13_torch`, je Faltung)."""
    o = lauf / "sstrich"
    o.mkdir(exist_ok=True)
    quelle = Path(_meta(lauf)["daten"]) / "daten.npz"
    if not (o / "daten.npz").exists():
        with np.load(quelle) as z:
            Z = {k: z[k] for k in z.files}
        pk = _pk(lauf)
        namen = [str(n) for n in Z["namen"]]
        jobs = []
        for ii, n in enumerate(namen):
            ks = np.flatnonzero(Z["inst"] == ii)
            jobs.append((n, ks, Z["idx"][ks], [Z["x"][k, :int(Z["m"][k])].astype(float) for k in ks], Z["theta"][ks],
                         Z["sk"][ks], Z["U"][ks].copy(), pk["V"][ks, 0]))
        U2 = Z["U"].copy()
        n_neu = 0
        with _pool(min(prozesse, len(jobs))) as ex:
            for ks, U, g in ex.map(_sstrich_job, jobs):
                U2[ks] = U
                n_neu += g
        Z["U"] = U2.astype(Z["U"].dtype)
        np.savez(o / "daten.tmp.npz", **Z)
        (o / "daten.tmp.npz").replace(o / "daten.npz")
        _json(o / "sstrich.json", dict(zustaende=len(U2), neu=n_neu,
                                       abstand_u=float(np.mean(np.abs(U2 - np.load(quelle)["U"])[
                                           np.arange(U2.shape[1])[None] < Z["m"][:, None]]))))
        print(f"S′: {n_neu} von {len(U2)} Labels ersetzt", flush=True)
    aufg = [f for f in FALTEN if not (o / "modelle" / f"szen_ohne_e3_F{f}.npz").exists()]
    cmd = lambda f: [py, "-m", "netz_sslp.netz13_torch", str(o), "szen", str(f), "--ohne-e3", "--threads",
                     str(max(1, prozesse // 3))] + (["--epochen", str(epochen)] if epochen else [])
    with ThreadPoolExecutor(3) as ex:
        rc = list(ex.map(lambda f: subprocess.call(cmd(f), cwd=SSLP, stdout=open(o / f"training_F{f}.log", "a"),
                                                   stderr=subprocess.STDOUT), aufg))
    if any(rc):
        raise RuntimeError(f"S′-Training: Rückgaben {rc}")


def daten_h(lauf: Path) -> None:
    """Typ 4a: daten.npz mit 4 zusätzlichen Spalten hinten (F 31 → 35): λ des vorletzten Lagrange-Cuts desselben
    Szenarios (je Anlage, slog(λ·sk); 0 wenn keiner), Anzeiger „vorhanden“, LB-Anstieg der vorletzten und
    drittletzten Runde (relativ, slog; wie E7)."""
    from netz_sslp.ridge_merkmale import slog
    o = lauf / "daten_h"
    if (o / "daten.npz").exists():
        return
    o.mkdir(exist_ok=True)
    with np.load(Path(_meta(lauf)["daten"]) / "daten.npz") as z:
        Z = {k: z[k] for k in z.files}
    N, Mx, _ = Z["F"].shape
    neu = np.zeros((N, Mx, 4), Z["F"].dtype)
    for ii, n in enumerate(str(x) for x in Z["namen"]):
        b = H.zustaende(n)
        lb = {}
        for r, w in zip(b["runde"], b["master_wert"]):
            lb.setdefault(int(r), float(w))
        for k in np.flatnonzero(Z["inst"] == ii):
            i, m = int(Z["idx"][k]), int(Z["m"][k])
            s, nm, sk = int(b["s"][i]), int(b["n_master"][i]), float(Z["sk"][k])
            j = [c for c in range(nm) if b["cut_s"][c] == s and b["cut_art"][c] == 1]
            if len(j) >= 2:
                lam = -b["cut_b"][j[-2]][:m] / b["cut_a"][j[-2]]
                neu[k, :m, 0] = slog(lam * sk)
                neu[k, :m, 1] = 1.0
            r = int(b["runde"][i])
            for spalte, (r1, r0) in ((2, (r - 1, r - 2)), (3, (r - 2, r - 3))):
                if r1 in lb and r0 in lb:
                    neu[k, :m, spalte] = slog((lb[r1] - lb[r0]) / max(abs(lb[r1]), 1.0))
    Z["F"] = np.concatenate([Z["F"], neu], 2)
    np.savez(o / "daten.tmp.npz", **Z)
    (o / "daten.tmp.npz").replace(o / "daten.npz")
    print(f"daten_h: F {Z['F'].shape}", flush=True)


# ---------------------------------------------------------------- Zusätze nach Regel T
def zusatz(lauf: Path, py: str, prozesse: int, threads: int, budget_s: float, runden_n: int, saaten: int = 5,
           teile: str = "T6,4a,T4,T3") -> None:
    """Nach `bericht` (entscheid.json): T6 (Saaten 1..4 des SU-Siegers), Typ 4a (beste Zelle mit Verlauf, frisch wie
    der Sieger), T4 (SU-Sieger als GNN, nur F0) gemeinsam im Hauptplan; danach T3 (Sieger SU und U, Kopie des Modells,
    dann 2 Epochen mit exaktem MILP an allen Lernzuständen vor jeder Epoche)."""
    ent = json.loads((lauf / "entscheid.json").read_text(encoding="utf-8"))
    sf = {eb: {int(f): z for f, z in v.items()} for eb, v in ent["sieger_falten"].items()}
    teile = teile.split(",")
    aufg = []
    if "T6" in teile and "SU" in sf:
        aufg += [(z, f, "szen", s) for s in range(1, saaten) for f, z in sf["SU"].items()]
    if "4a" in teile and ent.get("beste_ebene"):
        daten_h(lauf)
        aufg += [(z + "h", f, "szen", 0) for f, z in sf[ent["beste_ebene"]].items()]
    if "T4" in teile and "SU" in sf:
        aufg += [(sf["SU"][0], 0, "gnn", 0)]
    if aufg:
        runden(lauf, py, aufg, plan_haupt(lauf, prozesse, budget_s, runden_n, len(aufg)), prozesse, threads,
               "zusatz.jsonl")
    if "T3" in teile:
        aufg3 = []
        for eb in ("SU", "U"):
            for f, z in sf.get(eb, {}).items():
                q = lauf / "modelle" / f"{_kenn(z + 'm', 'szen', f)}.npz"
                if not q.exists():
                    shutil.copyfile(lauf / "modelle" / f"{_kenn(z, 'szen', f)}.npz", q)
                    g = lauf / "gpunkte" / f"{_kenn(z, 'szen', f)}.npz"
                    if g.exists():
                        shutil.copyfile(g, lauf / "gpunkte" / f"{_kenn(z + 'm', 'szen', f)}.npz")
                aufg3.append((z + "m", f, "szen", 0))
        alle = 10 ** 6                                # alle gültigen Lernzustände
        runden(lauf, py, aufg3, [(0, alle), (1, alle), (1, 0)], prozesse, threads, "t3.jsonl")


# ---------------------------------------------------------------- Block O
def o_vorbereiten(lauf: Path) -> Path:
    """Modelldatei für `gesamtzeit.lauf --stufe 5`: Netz 2 überwacht, Sieger je Ebene (SU, U, SPU; Faltungsmodelle,
    nach Regel T, auch wenn sie offline nicht tragen), dazu Lbb."""
    ent = json.loads((lauf / "entscheid.json").read_text(encoding="utf-8"))
    rel = lauf.relative_to(SSLP).as_posix()
    modelle = {"szen": {"modell": (NETZ13 / "modelle").relative_to(SSLP).as_posix() + "/szen_ohne_e3_F{f}.npz"}}
    o = lauf / "online"
    o.mkdir(exist_ok=True)
    for ebene in EBENEN:                              # Sieger je Ebene; bei B mit innerer Wahl je Faltung kopiert
        z = ent["sieger"].get(ebene)
        if not z:
            continue
        for f, zf in ent["sieger_falten"][ebene].items():
            shutil.copyfile(lauf / "modelle" / f"{_kenn(zf, 'szen', int(f))}.npz", o / f"{z}_F{f}.npz")
        modelle[f"szen_{z}"] = {"modell": f"{rel}/online/{z}_F{{f}}.npz"}
    _json(o / "modelle.json", modelle)
    _json(o / "wahl.json", dict(entschieden=True, quelle="Nachtlauf Regel T (entscheid.json)"))
    arme = ",".join(["reih_zent_b0.05_netz_" + k for k in modelle] + ["lg"])
    befehl = (f"python -m gesamtzeit.lauf alle --stufe 5 --netz13 {o.relative_to(SSLP).as_posix()} --arme {arme} "
              f"--label nacht_O --pool-wirt 48")
    (o / "befehl.txt").write_text(befehl + "\n", encoding="utf-8")
    print(befehl)
    return o


def o_bericht(glauf: Path) -> str:
    """Regel O: Arm / Netz 2 überwacht ≤ 0,90 (SGM, Shift 10 s) in der Gesamtzeit bei KP 0,5 % und ≥ 7/12 schneller."""
    from gesamtzeit.lauf import SHIFT, _sgm, gesamtzeit, laden_lauf
    dd, meta = laden_lauf(glauf)
    kappe = meta["zeitlimit"] + meta["bnc_limit"]
    namen = meta["instanzen"]
    bez = "reih_zent_b0.05_netz_szen"
    T = {a: [gesamtzeit(dd[a, n], 0.5, kappe)[0] for n in namen] for a in meta["arme"]}
    zl = [f"# Block O: `{glauf.name}`", "", f"Gesamtzeit bei KP 0,5 %, SGM mit Shift {SHIFT:g} s, Kappe {kappe:g} s.", "",
          "| Arm | SGM (s) | / Netz 2 überwacht | schneller als Netz 2 | trägt online |", "|---|--:|--:|--:|---|"]
    erg = {}
    for a in meta["arme"]:
        r = [(x + SHIFT) / (y + SHIFT) for x, y in zip(T[a], T[bez])]
        v = float(np.exp(np.mean(np.log(r))))
        sn = sum(x < y for x, y in zip(T[a], T[bez]))
        traegt = a != bez and a != "lg" and v <= 0.90 and sn >= 7
        erg[a] = dict(sgm=_sgm(T[a]), v=v, schneller=sn, traegt=traegt, T=dict(zip(namen, T[a])))
        zl.append(f"| {a} | {erg[a]['sgm']:.0f} | {v:.3f} | {sn}/{len(namen)} | "
                  f"{'–' if a in (bez, 'lg') else ('ja' if traegt else 'nein')} |")
    zl += ["", "| Instanz | " + " | ".join(meta["arme"]) + " |", "|---|" + "--:|" * len(meta["arme"])]
    for i, n in enumerate(namen):
        zl.append(f"| {n} | " + " | ".join(f"{T[a][i]:.0f}" for a in meta["arme"]) + " |")
    text = "\n".join(zl) + "\n"
    (glauf / "REGEL_O.md").write_text(text, encoding="utf-8")
    _json(glauf / "regel_o.json", erg)
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["vorbereiten", "zeitprobe", "sstrich", "runden", "bewerten", "bericht", "zusatz",
                                    "o_vorbereiten", "o_bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--daten", type=Path, default=NETZ13)
    ap.add_argument("--label", default="T")
    ap.add_argument("--prozesse", type=int, default=56)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--torch-python", default=None)
    ap.add_argument("--zellen", default=",".join(ZELLEN))
    ap.add_argument("--runden", type=int, default=6)
    ap.add_argument("--budget", type=float, default=3600.0, help="Wandzeit für alle Nachschärf-MILPs eines Plans (s)")
    ap.add_argument("--max-zustaende", type=int, default=0, help="nur Rauchtest: Stichprobe verkleinern")
    ap.add_argument("--saaten", type=int, default=5, help="T6: Saaten einschließlich des Siegers")
    ap.add_argument("--teile", default="T6,4a,T4,T3", help="zusatz: welche Teile")
    ap.add_argument("--epochen", type=int, default=None, help="nur Rauchtest: Epochen des S′-Trainings begrenzen")
    a = ap.parse_args()
    if a.was == "vorbereiten":
        return vorbereiten(a.daten, a.label, a.prozesse)
    lauf = a.lauf.resolve()
    py = os.path.abspath(a.torch_python) if a.torch_python else None
    if a.was == "zeitprobe":
        return zeitprobe(lauf, a.prozesse)
    if a.was == "sstrich":
        return sstrich(lauf, py, a.prozesse, a.threads, a.epochen)
    if a.was == "runden":
        zellen = a.zellen.split(",")
        aufg = [(z, f, "szen", 0) for z in zellen for f in FALTEN]
        return runden(lauf, py, aufg, plan_haupt(lauf, a.prozesse, a.budget, a.runden, len(aufg)), a.prozesse,
                      a.threads)
    if a.was == "bewerten":
        return bewerten(lauf, py, a.prozesse, a.threads, a.max_zustaende)
    if a.was == "zusatz":
        return zusatz(lauf, py, a.prozesse, a.threads, a.budget, a.runden, a.saaten, a.teile)
    if a.was == "o_vorbereiten":
        return o_vorbereiten(lauf)
    if a.was == "o_bericht":
        return print(o_bericht(lauf))
    print(bericht(lauf))


if __name__ == "__main__":
    main()
