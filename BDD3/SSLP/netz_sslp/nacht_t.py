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
ZELLEN = ["SU-A", "SU-B", "SU-C", "U-A", "U-B", "U-C"]
FALTEN = (0, 1, 2)
TAU, KAPPA = 0.1, 0.5
EPOCHEN = {"SU": 2, "U": 5}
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


def n_scharf(lauf: Path, prozesse: int, budget_s: float, runden: int) -> int:
    """Regel (Auftrag): Nachschärfen je Training und Runde so, dass alle Runden zusammen ≤ budget_s Wandzeit MILP
    brauchen, mit dem Mittel der Zeitprobe; zwischen 200 und 1.500."""
    zp = json.loads((lauf / "zeitprobe.json").read_text(encoding="utf-8"))
    jobs = len(ZELLEN) * len(FALTEN) * runden
    n = int(budget_s * prozesse / max(zp["mittel"], 1e-3) / jobs)
    return int(np.clip(n, 200, 1500))


# ---------------------------------------------------------------- 3. Runden
def _torch(py: str, lauf: Path, zelle: str, f: int, runde: int, threads: int, nsch: int, netz: str = "szen",
           saat: int = 0, epochen: int | None = None) -> int:
    ebene = zelle.split("-")[0]
    start = NETZ13 / "modelle" / f"szen_ohne_e3_F{f}.npz" if netz == "szen" else NETZ13 / "modelle" / f"gnn_ohne_e3_F{f}.npz"
    cmd = [py, "-m", "netz_sslp.hoehe_torch", str(lauf), zelle, str(f), "--runde", str(runde), "--epochen",
           str(epochen or EPOCHEN[ebene]), "--netz", netz, "--threads", str(threads), "--tau", str(TAU), "--kappa",
           str(KAPPA), "--scharf", str(nsch), "--saat", str(saat), "--start", str(start)]
    kenn = f"{zelle}_{netz}_F{f}" + (f"_s{saat}" if saat else "")
    with open(lauf / "modelle" / f"{kenn}.log", "a", encoding="utf-8") as log:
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
        c_ziel = kenn.split("_")[0].endswith("-C")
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


def runden(lauf: Path, py: str, zellen: list[str], runden_n: int, prozesse: int, threads: int, budget_s: float,
           netz: str = "szen") -> None:
    nsch = n_scharf(lauf, prozesse, budget_s, runden_n)
    stand = lauf / "runden.jsonl"
    fertig = {json.loads(z)["runde"] for z in stand.read_text(encoding="utf-8").splitlines() if z.strip()} \
        if stand.exists() else set()
    parallel = max(1, prozesse // threads)
    for r in range(1, runden_n + 1):
        if r in fertig:
            continue
        t0 = time.time()
        aufgaben = [(z, f) for z in zellen for f in FALTEN]
        with ThreadPoolExecutor(parallel) as ex:
            rc = list(ex.map(lambda zf: _torch(py, lauf, zf[0], zf[1], r, threads, nsch if r < runden_n else 0, netz),
                             aufgaben))
        if any(rc):
            raise RuntimeError(f"Runde {r}: torch-Rückgaben {rc}")
        t1 = time.time()
        dateien = [p for p in (lauf / "scharf").glob(f"*_r{r}.npz") if np.load(p)["k"].size]
        info = _scharf_auswerten(lauf, dateien, prozesse) if dateien else dict(milps=0)
        info.update(runde=r, nachschaerfen_je_training=nsch, torch_s=round(t1 - t0, 1),
                    ende=dt.datetime.now().astimezone().isoformat(timespec="seconds"))
        with open(stand, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(info) + "\n")
        print(f"Runde {r}: {json.dumps(info)}", flush=True)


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
    out = {a: np.full((len(k), M), np.nan) for a in BEZUG}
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
        Ws = W["szen_ohne_e3"]
        for g in np.unique(grp[sel]):
            ks = np.flatnonzero(grp == g)
            m = int(d["m"][ks[0]])
            for kk, u in zip(ks, N.szen(Ws, F[ks, :m][:, :, Ws["meta_spalten"].astype(int)].astype(float), True)):
                if int(kk) in pos:
                    out["szen_ohne_e3"][pos[int(kk)], :m] = u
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


def bewerten(lauf: Path, py: str, prozesse: int, threads: int, zellen: list[str], netz: str = "szen",
             max_zustaende: int = 0) -> None:
    d, pk = _daten(lauf), _pk(lauf)
    namen = [str(n) for n in d["namen"]]
    k = stichprobe(d)
    if max_zustaende:                                # nur Rauchtest
        k = np.sort(np.random.default_rng(3).choice(k, min(max_zustaende, len(k)), replace=False))
    arme = bezug_vorhersagen(lauf, k)
    pos = {int(kk): a for a, kk in enumerate(k)}
    for z in zellen:
        U = np.full((len(k), d["U"].shape[1]), np.nan)
        for f in FALTEN:
            kenn = f"{z}_{netz}_F{f}"
            ziel = lauf / "bewertung" / f"vorhersage_{kenn}.npz"
            if not ziel.exists():
                rc = subprocess.call([py, "-m", "netz_sslp.hoehe_torch", str(lauf), z, str(f), "--netz", netz,
                                      "--threads", str(threads), "--vorhersage", str(ziel)], cwd=SSLP)
                if rc:
                    raise RuntimeError(f"Vorhersage {kenn}: Rückgabe {rc}")
            with np.load(ziel) as v:
                for kk, u in zip(v["k"], v["u"]):
                    if int(kk) in pos:
                        U[pos[int(kk)]] = u
        arme[f"{z}" if netz == "szen" else f"{z}_{netz}"] = U
    streu = None
    ens = sorted((lauf / "modelle").glob(f"*_{netz}_F0_s*.npz"))
    if ens:                                          # T6: Saaten des SU-Siegers, Mittel als Arm „Ensemble“
        z = ens[0].name.split("_")[0]
        Us = []
        for saat in [0] + [int(p.stem.rsplit("_s", 1)[1]) for p in ens]:
            U = np.full((len(k), d["U"].shape[1]), np.nan)
            for f in FALTEN:
                kenn = f"{z}_{netz}_F{f}" + (f"_s{saat}" if saat else "")
                ziel = lauf / "bewertung" / f"vorhersage_{kenn}.npz"
                if not ziel.exists():
                    rc = subprocess.call([py, "-m", "netz_sslp.hoehe_torch", str(lauf), z, str(f), "--netz", netz,
                                          "--threads", str(threads), "--saat", str(saat), "--vorhersage", str(ziel)],
                                         cwd=SSLP)
                    if rc:
                        raise RuntimeError(f"Vorhersage {kenn}: Rückgabe {rc}")
                with np.load(ziel) as v:
                    for kk, u in zip(v["k"], v["u"]):
                        if int(kk) in pos:
                            U[pos[int(kk)]] = u
            Us.append(U)
        Us = np.stack(Us)
        arme["ensemble"] = Us.mean(0)
        streu = np.nanmean(Us.std(0), axis=1)        # Streuung je Zustand (Mittel über die Anlagen)
    namen_arme = list(arme)
    jobs = []
    for a, kk in enumerate(k):
        m = int(d["m"][kk])
        L = np.stack([_lam(arme[n][a], d["sk"][kk], m) for n in namen_arme])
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
    np.savez(lauf / "bewertung" / f"exakt_{netz}.npz", k=k, arme=np.array(namen_arme), H=Hm, G=G, TR=TR,
             D=pk["D"][k], V=pk["V"][k], runde=d["runde"][k], inst=d["inst"][k],
             streu=streu if streu is not None else np.full(len(k), np.nan))
    print(f"Bewertung: {len(k)} Zustände × {A} Arme, {time.time() - t0:.0f} s", flush=True)


# ---------------------------------------------------------------- 5. Bericht mit Regeln M und T
def masse(lauf: Path, netz: str = "szen") -> tuple[dict, dict]:
    """Je Arm (Mittel über die Zustände) und je Arm und Instanz: Maße. Größer = besser."""
    with np.load(lauf / "bewertung" / f"exakt_{netz}.npz") as z:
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
    spaet = e["runde"] >= 4
    gesamt = {a: {m: {"alle": float(np.nanmean(v[:, j])), "spaet": float(np.nanmean(v[spaet, j]))}
                  for m, v in M.items()} for j, a in enumerate(arme)}
    je_inst = {a: {m: {int(ii): float(np.nanmean(v[e["inst"] == ii, j])) for ii in np.unique(e["inst"])}
                   for m, v in M.items()} for j, a in enumerate(arme)}
    return gesamt, je_inst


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


def regel_m(je_inst: dict, namen: list[str]) -> dict:
    """Je Maß: mittlere Rangkorrelation innerhalb der Instanzen über die 4 Online-Arme zwischen Maß und Zeit
    (erwartet negativ: besseres Maß, kürzere Zeit). Leitmaß = Maß mit dem kleinsten ρ zur Gesamtzeit ohne
    Vorschlagszeit, wenn ρ ≤ −0,7; sonst Ersatzregel (mittlerer Rang aus h_anker und G_rel)."""
    on = online_je_instanz()
    arme = list(ONLINE)
    erg = {}
    for mass in next(iter(je_inst.values())):
        z = {}
        for groesse in ("T_ohne", "wirt_ohne", "bnc"):
            rs = []
            for ii, n in enumerate(namen):
                x = [je_inst[a][mass].get(ii, np.nan) for a in arme]
                y = [on[a][n][groesse] for a in arme]
                if np.all(np.isfinite(x)) and len(set(np.round(x, 9))) > 1:
                    rs.append(_spearman(x, y))
            z[groesse] = float(np.nanmean(rs)) if rs else float("nan")
        erg[mass] = z
    kand = {m: v["T_ohne"] for m, v in erg.items() if m not in ("treffer_0",)}
    best = min(kand, key=lambda m: kand[m] if np.isfinite(kand[m]) else 9)
    leit = best if kand[best] <= -0.7 else "ersatz"
    return dict(korrelationen=erg, leitmass=leit, bestes=best, rho=kand[best])


def leitwert(gesamt: dict, arm: str, leit: str, teil: str = "spaet") -> float:
    if leit == "ersatz":
        return 0.5 * (gesamt[arm]["h_anker"][teil] + gesamt[arm]["G_rel"][teil])
    return gesamt[arm][leit][teil]


def bericht(lauf: Path, netz: str = "szen") -> str:
    gesamt, je_inst = masse(lauf, netz)
    d = _daten(lauf)
    namen = [str(n) for n in d["namen"]]
    rm = regel_m(je_inst, namen)
    leit = rm["leitmass"]
    zellen = [a for a in gesamt if a.split("_")[0] in ZELLEN or a in ZELLEN]
    bez = "szen_ohne_e3"
    w_bez = leitwert(gesamt, bez, leit)
    # Regel T: je Ebene beste Zelle; Gleichstand (2 %) → einfacheres Ziel (A vor B vor C)
    sieger = {}
    for ebene in ("SU", "U"):
        z = sorted([c for c in zellen if c.startswith(ebene + "-")], key=lambda c: c.split("-")[1])
        if not z:
            continue
        best = max(z, key=lambda c: leitwert(gesamt, c, leit))
        bw = leitwert(gesamt, best, leit)
        for c in z:                                      # einfachstes innerhalb von 2 %
            if leitwert(gesamt, c, leit) >= bw - 0.02 * abs(bw):
                best = c
                break
        sieger[ebene] = best
    # trägt offline: ≥ 10 % besser als Netz 2 überwacht, in allen drei Faltungen gleiche Richtung
    with np.load(lauf / "bewertung" / f"exakt_{netz}.npz") as z:
        fa = d["faltung"][z["inst"]]
    traegt = {}
    for ebene, c in sieger.items():
        gw = leitwert(gesamt, c, leit)
        rel = (gw - w_bez) / max(abs(w_bez), 1e-9)
        richt = []
        for f in FALTEN:
            ii = [i for i in range(len(namen)) if d["faltung"][i] == f]
            def fw(a):
                if leit == "ersatz":
                    return np.nanmean([0.5 * (je_inst[a]["h_anker"][i] + je_inst[a]["G_rel"][i]) for i in ii if i in je_inst[a]["h_anker"]])
                return np.nanmean([je_inst[a][leit][i] for i in ii if i in je_inst[a][leit]])
            richt.append(fw(c) > fw(bez))
        traegt[ebene] = dict(zelle=c, wert=gw, bezug=w_bez, relativ=rel, faltungen_besser=int(sum(richt)),
                             traegt=bool(rel >= 0.10 and all(richt)))
    zl = [f"# Nachtlauf Block T und M: `{lauf.name}`", "",
          "Exakte Bewertung außerhalb der Stichprobe auf den zertifizierten Zuständen der Funktionsanalyse mit Runde ≥ 2 "
          "(Spalten „spät“: Runde ≥ 4). Maße größer = besser: relative Höhe (auf [−3, 1] geklemmt) an Anker, y*, ŷ_next, "
          f"soft-min (τ {TAU}), Mastergewinn relativ zu λ*, Treffer der 1-%-Nahoptimalmenge. Verfahren: `netz_sslp/hoehe.py`, "
          "`hoehe_torch.py`, `nacht_t.py`.", "", "## Maße je Arm (alle / spät)", "",
          "| Arm | h Anker | h y* | h ŷ_next | soft-min | G/G(λ*) | Treffer 1 % | Treffer 0 |", "|---|" + "--:|" * 7]
    for a, v in gesamt.items():
        zl.append(f"| {a} | " + " | ".join(f"{v[m]['alle']:.3f} / {v[m]['spaet']:.3f}" for m in
                                           ("h_anker", "h_ystern", "h_naechster", "softmin", "G_rel", "treffer_1",
                                            "treffer_0")) + " |")
    zl += ["", "## Block M: welches Maß sagt online voraus?", "",
           "Mittlere Rangkorrelation innerhalb der 12 Instanzen über die Online-Arme des Freigabelaufs (Netz 2, K37, "
           "GNN + E3, Orakel σ 0,1) zwischen Maß und Zeit; negativ = besseres Maß, kürzere Zeit.", "",
           "| Maß | Gesamtzeit ohne Vorschlag | Wirt ohne Vorschlag | B&C |", "|---|--:|--:|--:|"]
    for m, v in rm["korrelationen"].items():
        zl.append(f"| {m} | {v['T_ohne']:.2f} | {v['wirt_ohne']:.2f} | {v['bnc']:.2f} |")
    zl += ["", f"**Regel M:** bestes Maß {rm['bestes']} (ρ {rm['rho']:.2f}); Leitmaß: **{leit}**"
               + (" (Ersatzregel: mittlerer Wert aus h Anker und G/G(λ*), kein Maß mit ρ ≤ −0,7)" if leit == "ersatz" else ""),
           "", "## Regel T", "", "| Ebene | Siegerzelle | Leitmaß spät | Netz 2 überwacht | relativ | Faltungen besser | trägt offline |",
           "|---|---|--:|--:|--:|--:|---|"]
    for e, t in traegt.items():
        zl.append(f"| {e} | {t['zelle']} | {t['wert']:.3f} | {t['bezug']:.3f} | {t['relativ']:+.1%} | "
                  f"{t['faltungen_besser']}/3 | {'ja' if t['traegt'] else 'nein'} |")
    _json(lauf / "entscheid.json", dict(regel_m=rm, sieger=sieger, traegt=traegt))
    kal = kalibrierung(lauf, netz) if "ensemble" in gesamt else None
    if kal:
        zl += ["", "## T6: Ensemble und Kalibrierung (5 Saaten des SU-Siegers)", "",
               f"- Rangkorrelation Streuung ↔ Höhenverlust am Anker: ρ = {kal['rho']:.2f} ({kal['n']} Zustände), "
               f"{'kalibriert' if kal['kalibriert'] else 'nicht kalibriert'} (Schwelle ρ ≥ 0,3).",
               f"- Gating (nur Streuung ≤ Median): h Anker {kal['h_anker_alle']:.3f} → {kal['h_anker_unter_median']:.3f}, "
               f"Treffer 1 % {kal['treffer1_alle']:.3f} → {kal['treffer1_unter_median']:.3f}.",
               f"- Ensemble-Mittel h Anker {kal['ensemble_h_anker']:.3f} (Zeile „ensemble“ oben)."]
        e2 = json.loads((lauf / "entscheid.json").read_text(encoding="utf-8"))
        e2["kalibrierung"] = kal
        _json(lauf / "entscheid.json", e2)
    text = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


# ---------------------------------------------------------------- T6 Ensemble
def ensemble(lauf: Path, py: str, prozesse: int, threads: int, saaten: int = 5, netz: str = "szen") -> None:
    """4 weitere Saaten des SU-Siegers (Saat 0 = Sieger selbst), ohne Nachschärfen auf dem fertigen Cache, gleiche
    Epochenzahl wie der Sieger insgesamt."""
    ent = json.loads((lauf / "entscheid.json").read_text(encoding="utf-8"))
    z = ent["sieger"]["SU"]
    r = sum(1 for _ in open(lauf / "runden.jsonl", encoding="utf-8"))
    ep = r * EPOCHEN[z.split("-")[0]]
    aufg = [(s, f) for s in range(1, saaten) for f in FALTEN]
    with ThreadPoolExecutor(max(1, prozesse // threads)) as ex:
        rc = list(ex.map(lambda sf: _torch(py, lauf, z, sf[1], 1, threads, 0, netz, saat=sf[0], epochen=ep), aufg))
    if any(rc):
        raise RuntimeError(f"Ensemble: Rückgaben {rc}")
    print(f"Ensemble {z}: {saaten - 1} Saaten × 3 Faltungen, je {ep} Epochen", flush=True)


def kalibrierung(lauf: Path, netz: str = "szen") -> dict | None:
    """Rangkorrelation Streuung ↔ Höhenverlust (1 − h̃ am Anker) des Siegers; Gating: Maße bei Streuung unter dem Median."""
    with np.load(lauf / "bewertung" / f"exakt_{netz}.npz") as z:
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


# ---------------------------------------------------------------- Block O
def o_vorbereiten(lauf: Path) -> Path:
    """Modelldatei für `gesamtzeit.lauf --stufe 5`: Netz 2 überwacht, Sieger SU und U (Faltungsmodelle), dazu Lbb."""
    ent = json.loads((lauf / "entscheid.json").read_text(encoding="utf-8"))
    rel = lauf.relative_to(SSLP).as_posix()
    modelle = {"szen": {"modell": (NETZ13 / "modelle").relative_to(SSLP).as_posix() + "/szen_ohne_e3_F{f}.npz"}}
    for ebene in ("SU", "U"):
        z = ent["sieger"].get(ebene)
        if z:
            modelle[f"szen_{z}"] = {"modell": f"{rel}/modelle/{z}_szen_F{{f}}.npz"}
    o = lauf / "online"
    o.mkdir(exist_ok=True)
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
    ap.add_argument("was", choices=["vorbereiten", "zeitprobe", "runden", "bewerten", "bericht", "ensemble",
                                    "o_vorbereiten", "o_bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--daten", type=Path, default=NETZ13)
    ap.add_argument("--label", default="T")
    ap.add_argument("--prozesse", type=int, default=56)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--torch-python", default=None)
    ap.add_argument("--zellen", default=",".join(ZELLEN))
    ap.add_argument("--runden", type=int, default=4)
    ap.add_argument("--budget", type=float, default=3600.0, help="Wandzeit für alle Nachschärf-MILPs (s)")
    ap.add_argument("--netz", default="szen")
    ap.add_argument("--max-zustaende", type=int, default=0, help="nur Rauchtest: Stichprobe verkleinern")
    ap.add_argument("--saaten", type=int, default=5, help="T6: Saaten einschließlich des Siegers")
    a = ap.parse_args()
    zellen = a.zellen.split(",")
    if a.was == "vorbereiten":
        return vorbereiten(a.daten, a.label, a.prozesse)
    lauf = a.lauf.resolve()
    py = os.path.abspath(a.torch_python) if a.torch_python else None
    if a.was == "zeitprobe":
        return zeitprobe(lauf, a.prozesse)
    if a.was == "runden":
        return runden(lauf, py, zellen, a.runden, a.prozesse, a.threads, a.budget, a.netz)
    if a.was == "bewerten":
        return bewerten(lauf, py, a.prozesse, a.threads, zellen, a.netz, a.max_zustaende)
    if a.was == "ensemble":
        return ensemble(lauf, py, a.prozesse, a.threads, a.saaten, a.netz)
    if a.was == "o_vorbereiten":
        return o_vorbereiten(lauf)
    if a.was == "o_bericht":
        return print(o_bericht(lauf))
    print(bericht(lauf, a.netz))


if __name__ == "__main__":
    main()
