"""Paket „λ-Köpfe mit B&C-Punkten“ (16.12.2026, `netz_sslp/PLAN_BNC_PUNKTE.md`, Entscheidungen dort Abschnitt 6),
Treiber in .venv-g10. Baut auf dem T-Lauf des Nachtlaufs auf (`netz_sslp/nacht/20261216-005905_T`: Punkte, Cache,
Q1, U-B-Modelle, Leitmaß).

Schritte (jeder setzt fort, was fehlt):
1. `vorbereiten`: Laufordner `netz_sslp/nacht/<zeit>_BNC`; aus dem T-Lauf kopiert: Kernpunkte (`punkte.npz`), Skalen,
   Q1, Zeitprobe, Cache (Endstand des T-Laufs), die U-B-Modelle (Bezug, kein neues Training) und ihre Online-Dateien.
2. `punkte`: B&C-Punkte je Zustand (`hoehe.bnc_punkte_job`): R = ȳ = round(ŷ), K = 5 Kippungen von ȳ an den Anlagen
   mit ŷ_j am nächsten an 0,5 (Q_s exakt aus Q1), M = bis zu 5 Pool-Lösungen des Master-MIPs je (Instanz, Runde)
   (10 s, MIPGap 1 %; Rekurs-MILP je Punkt und Szenario). Alle exakten (s, Punkt, Q_s) kommen vor dem Training in den
   Cache (Ersatzmodell an den neuen Punkten ≤ exakt, relative Höhe ≤ 1).
3. `runden`: Zelle U-B+RKM = soft-min über Kern {ŷ, y*, ŷ_next} ∪ R ∪ K ∪ M, τ je Faltung von U-B übernommen
   (F0 0,05, F1 0,2, F2 0,05 → Zellen U-B05+RKM / U-B20+RKM / U-B05+RKM), Ebene U, 6 Runden, 5 Epochen, Nachschärfen
   je Training und Runde wie im T-Lauf (913), letzte Runde ohne. Sonst alles wie U-B (`nacht_t.runden`).
4. `bewerten`: exakt auf der Stichprobe des Nachtlaufs (zertifizierte Zustände, Runde ≥ 2) für Netz 2 überwacht,
   λ* (Normierung von G), U-B und U-B+RKM, Höhe an allen 14 Punkten und Mastergewinn.
5. `bericht`: Maße, Leitmaß des Nachtlaufs (Regel M: Ersatzmaß = Mittel aus h Anker und G/G(λ*)), **Vorfilter**:
   U-B+RKM geht online, wenn ihr Leitmaß (spät) höchstens 10 % hinter U-B liegt (relativ ≥ −0,10). Schreibt
   `ERGEBNIS.md`, `vorfilter.json` und die Online-Dateien (`online/modelle.json`, `wahl.json`, `befehl.txt`) für
   Block O: Netz 2, U-B, U-B+RKM (nur nach Vorfilter), Mischform U-B → Netz 2 (Umschaltung bei LB-Anstieg je Phase
   < 1 %, `netz13_online.NetzVorschlag`), RLS veröffentlicht (Arm `cl`).
6. `regel <O-lauf> <S-lauf> [<S-lauf Lbb>]`: Regel und Diagnose aus den dichten Ständen (`gesamtzeit/switch_staende.py`),
   schreibt `REGEL_BNC.md` und `regel_bnc.json` in den O-Lauf.

**Regel (vorab, Plan Abschnitt 4):** Ein neuer Arm (U-B+RKM, Mischform) trägt, wenn er mit seiner besten festen Regel
aus KP {0,05; 0,1; 0,15; 0,25; 0,35; 0,5} % ≤ 0,90 × Netz 2 mit dessen bester fester Regel liegt (SGM, Shift 10 s,
gen12) und auf ≥ 7/12 Instanzen schneller ist. Die Regelwahl im Nachhinein wird ausgewiesen. Zensierte Stände (B&C
nicht im Limit fertig) sind Intervalle [Wirtszeit + Limit, Kappe]: „trägt“ nur, wenn die Regel auch mit dem Arm am
oberen und Netz 2 am unteren Ende hält; hält sie nur umgekehrt, „offen“; sonst „trägt nicht“. Die Paper-Regel (C&L)
wird daneben je Arm ausgewiesen. **Diagnose:** B&C-Zeit bei gleicher Lücke (L0,75, L1; festes Limit 1.800 s) gegen U-B
und Netz 2.

Folgepaket „Positivteil“ (`PLAN_BNC_POSITIV.md`, Nutzer 16.12.): `vorbereiten --variante RKMp --punkte-von <BNC-Lauf>`
übernimmt Punkte und Cache des BNC-Laufs; Zelle U-B…+RKMp = soft-min über den Kern + 1 · Mittel des Positivteils
min(max(h̃, 0), 1) über die gültigen B&C-Punkte (`hoehe_torch.KAPPA_P`). Vorfilter gleich; O nur nach Vorfilter, mit
Netz 2, U-B und U-B+RKMp (ohne Mischform und RLS).

Aufruf (aus BDD3/SSLP):
  python -m netz_sslp.nacht_bnc vorbereiten [--t-lauf <T>] [--daten <ordner mit daten.npz>]
  python -m netz_sslp.nacht_bnc punkte <lauf> [--prozesse 56]
  python -m netz_sslp.nacht_bnc runden <lauf> --torch-python <py> [--threads 16]
  python -m netz_sslp.nacht_bnc bewerten <lauf> --torch-python <py>
  python -m netz_sslp.nacht_bnc bericht <lauf>
  python -m netz_sslp.nacht_bnc regel <O-lauf> <S-lauf> [<S-lauf Lbb>]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import shutil
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SSLP))

from netz_sslp import hoehe as H  # noqa: E402
from netz_sslp import nacht_t as NT  # noqa: E402

T_LAUF = NT.NACHT / "20261216-005905_T"
PUNKTE = "RKM"                      # Vorgabe; Folgepaket: "RKMp" (meta.json „punkte“)
ARM_UB = "U-B"
VORFILTER = -0.10
UMSCHALT = 1.0
KP_MENGE = [0.05, 0.1, 0.15, 0.25, 0.35, 0.5]
REGEL_V, REGEL_N = 0.90, 7
NETZ2 = "reih_zent_b0.05_netz_szen"
ONLINE_ARME = {"szen": "Netz 2", "szen_U-B": "U-B", "szen_U-B+RKM": "U-B+RKM", "szen_U-B+RKMp": "U-B+RKMp",
               "szen_U-B-N2": "Mischform U-B → Netz 2",
               "cl": "RLS (veröffentlicht)", "lg": "Lbb (alter O-Lauf)"}


def _meta(lauf: Path) -> dict:
    return json.loads((lauf / "meta.json").read_text(encoding="utf-8"))


def _ub(lauf: Path) -> dict[int, str]:
    """{falte: U-B-Zelle} = innere Wahl von τ im Nachtlauf."""
    return {int(f): z for f, z in _meta(lauf)["ub_falten"].items()}


def _zus(lauf: Path) -> str:
    return _meta(lauf).get("punkte", PUNKTE)


def _arm_neu(lauf: Path) -> str:
    return f"{ARM_UB}+{_zus(lauf)}"


def _neu(lauf: Path) -> dict[int, str]:
    return {f: f"{z}+{_zus(lauf)}" for f, z in _ub(lauf).items()}


# ---------------------------------------------------------------- 1. vorbereiten
def vorbereiten(t_lauf: Path, daten: Path | None, label: str, variante: str = PUNKTE,
                punkte_von: Path | None = None) -> Path:
    t_lauf = t_lauf.resolve()
    tm = json.loads((t_lauf / "meta.json").read_text(encoding="utf-8"))
    if daten is None:
        daten = Path(tm["daten"]) if Path(tm["daten"]).exists() else NT.NETZ13
    ent = json.loads((t_lauf / "entscheid.json").read_text(encoding="utf-8"))
    ub = {int(f): z for f, z in ent["sieger_falten"]["U"].items()}
    assert ent["sieger"]["U"] == "U-B" and all(z.startswith("U-B") for z in ub.values()), ent["sieger"]
    erste = json.loads((t_lauf / "runden.jsonl").read_text(encoding="utf-8").splitlines()[0])
    jetzt = dt.datetime.now().astimezone()
    lauf = NT.NACHT / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
    for o in ("cache", "scharf", "modelle", "gpunkte", "bewertung", "online"):
        (lauf / o).mkdir(parents=True, exist_ok=True)
    for f in ("punkte.npz", "sk.npy", "q1.npz", "zeitprobe.json"):
        shutil.copyfile(t_lauf / f, lauf / f)
    quelle_cache = (punkte_von.resolve() if punkte_von else t_lauf) / "cache"
    for f in quelle_cache.glob("*.npz"):                 # mit --punkte-von: Cache samt R/K/M-Zeilen des BNC-Laufs
        shutil.copyfile(f, lauf / "cache" / f.name)
    if punkte_von:
        for f in ("punkte_bnc.npz", "punkte_bnc.json"):
            shutil.copyfile(punkte_von / f, lauf / f)
    for f, z in ub.items():
        shutil.copyfile(t_lauf / "modelle" / f"{NT._kenn(z, 'szen', f)}.npz", lauf / "modelle" / f"{NT._kenn(z, 'szen', f)}.npz")
        shutil.copyfile(t_lauf / "online" / f"U-B_F{f}.npz", lauf / "online" / f"U-B_F{f}.npz")
    NT._json(lauf / "meta.json", dict(
        start=jetzt.isoformat(timespec="seconds"), daten=str(daten.resolve()), befehl=" ".join(sys.argv),
        t_lauf=t_lauf.relative_to(SSLP).as_posix(), ub_falten=ub, punkte=variante, tau=NT.TAU, kappa=NT.KAPPA,
        punkte_von=punkte_von.resolve().relative_to(SSLP).as_posix() if punkte_von else None,
        epochen=NT.EPOCHEN, nachschaerfen=int(erste["nachschaerfen_je_training"]),
        leitmass=ent["regel_m"]["leitmass"]))
    print(f"{lauf}: aus {t_lauf.name}, U-B je Faltung {ub}, Nachschärfen {erste['nachschaerfen_je_training']}", flush=True)
    return lauf


# ---------------------------------------------------------------- 2. B&C-Punkte
def punkte(lauf: Path, prozesse: int, nur: list[str] | None = None) -> None:
    """punkte_bnc.npz (N, 11 Punkte) und Cache-Zeilen; `nur` = Instanzen (Rauchtest, übrige Zustände ungültig)."""
    if (lauf / "punkte_bnc.npz").exists():
        print("punkte_bnc.npz liegt vor", flush=True)
        return
    d = NT._daten(lauf)
    namen = [str(n) for n in d["namen"]]
    with np.load(lauf / "q1.npz") as z:
        Q0, Dq = z["Q0"], z["D"]
    N, M, K = len(d["inst"]), d["U"].shape[1], len(H.BNC_ARTEN)
    jobs = []
    for ii, n in enumerate(namen):
        if nur and n not in nur:
            continue
        for r in np.unique(d["runde"][d["inst"] == ii]):
            ks = np.flatnonzero((d["inst"] == ii) & (d["runde"] == r))
            m = int(d["m"][ks[0]])
            jobs.append((n, int(r), ks, d["idx"][ks], m, Q0[ks], Dq[ks, :m]))
    jobs.sort(key=lambda j: -len(j[2]) * j[4])
    P, T = np.zeros((N, K, M), np.int8), np.zeros((N, K))
    Q, V = np.full((N, K), np.nan), np.zeros((N, K), bool)
    neu: dict[str, dict] = {}
    infos = []
    t0 = time.time()
    with ProcessPoolExecutor(prozesse) as ex:
        for r in ex.map(H.bnc_punkte_job, jobs):
            m = r["P"].shape[2]
            P[r["ks"], :, :m], T[r["ks"]], Q[r["ks"]], V[r["ks"]] = r["P"], r["T"], r["Q"], r["V"]
            e = neu.setdefault(r["name"], dict(s=[], z=[], q=[]))
            e["s"].append(r["cache_s"])
            e["z"].append(r["cache_z"])
            e["q"].append(r["cache_q"])
            infos.append(dict(name=r["name"], runde=r["runde"], zustaende=len(r["ks"]), **r["info"]))
    f = np.isfinite(Q)                                   # Prüfung: Masterschätzung nie über Q_s (gültige Zeilen)
    zu_hoch = int(np.sum((Q - T)[f] < -1e-6 * np.maximum(1.0, np.abs(Q[f]))))
    if zu_hoch:
        raise RuntimeError(f"{zu_hoch} Punkte mit θ̂_s(q) > Q_s(q): Masterzeilen oder Q1 fehlerhaft")
    zeilen = 0
    for n, e in neu.items():
        with np.load(lauf / "cache" / f"{n}.npz") as c:
            alt = {k: c[k] for k in c.files}
        c2 = H.cache_dazu(alt, np.concatenate(e["s"]), np.concatenate(e["z"]), np.concatenate(e["q"]))
        zeilen += len(c2["q"]) - len(alt["q"])
        np.savez(lauf / "cache" / f"{n}.npz", **c2)
    np.savez(lauf / "punkte_bnc.tmp.npz", P=P, T=T, Q=Q, V=V, arten=np.array(H.BNC_ARTEN))
    (lauf / "punkte_bnc.tmp.npz").replace(lauf / "punkte_bnc.npz")
    st = [i["status"] for i in infos]
    zus = dict(master_mips=len(infos), status={str(s): st.count(s) for s in sorted(set(st))},
               loesungen_mittel=float(np.mean([i["loesungen"] for i in infos])),
               mip_s_median=float(np.median([i["sekunden"] for i in infos])),
               mip_s_max=float(np.max([i["sekunden"] for i in infos])),
               rekurs_milps=int(sum(i["rekurs"] for i in infos)), neue_cache_zeilen=zeilen,
               gueltig={a: float(V[:, c].mean()) for c, a in enumerate(H.BNC_ARTEN)},
               wand=round(time.time() - t0, 1), prozesse=prozesse, nur=nur)
    NT._json(lauf / "punkte_bnc.json", dict(zusammenfassung=zus, je_runde=infos))
    print(f"B&C-Punkte: {json.dumps(zus, ensure_ascii=False)}", flush=True)


# ---------------------------------------------------------------- 3. Runden
def runden(lauf: Path, py: str, prozesse: int, threads: int, runden_n: int, epochen: int | None = None,
           scharf: int | None = None) -> None:
    if not (lauf / "punkte_bnc.npz").exists():
        sys.exit("erst `punkte`")
    n = _meta(lauf)["nachschaerfen"] if scharf is None else scharf
    aufg = [(z, f, "szen", 0) for f, z in sorted(_neu(lauf).items())]
    NT.runden(lauf, py, aufg, [(epochen, n)] * (runden_n - 1) + [(epochen, 0)], prozesse, threads)


# ---------------------------------------------------------------- 4. Bewertung
def bewerten(lauf: Path, py: str, prozesse: int, threads: int, max_zustaende: int = 0) -> None:
    d, pk = NT._daten(lauf), NT._pk(lauf)
    with np.load(lauf / "punkte_bnc.npz") as z:
        pb = {k: z[k] for k in z.files}
    namen = [str(n) for n in d["namen"]]
    k = NT.stichprobe(d)
    if max_zustaende:                                    # nur Rauchtest
        k = np.sort(np.random.default_rng(3).choice(k, min(max_zustaende, len(k)), replace=False))
    bez = NT.bezug_vorhersagen(lauf, k)
    arme = {"szen_ohne_e3": bez["szen_ohne_e3"], "lam_stern": bez["lam_stern"]}
    M = d["U"].shape[1]
    fa = d["faltung"][d["inst"][k]]
    for arm, zellen in ((ARM_UB, _ub(lauf)), (_arm_neu(lauf), _neu(lauf))):
        U = np.full((len(k), M), np.nan)
        for f, z in zellen.items():
            v = NT._vorhersage_laden(lauf, py, z, "szen", f, 0, threads)
            for a in np.flatnonzero(fa == f):
                U[a] = v[int(k[a])]
        arme[arm] = U
    namen_arme = list(arme)
    jobs = []
    for a, kk in enumerate(k):
        m = int(d["m"][kk])
        L = np.stack([NT._lam(np.nan_to_num(arme[n][a]), d["sk"][kk], m) for n in namen_arme])
        P = np.concatenate([pk["P"][kk, :, :m], pb["P"][kk, :, :m].astype(float)])
        T = np.concatenate([pk["T"][kk], pb["T"][kk]])
        jobs.append((namen[d["inst"][kk]], int(d["idx"][kk]), L, True, False, dict(P=P, T=T)))
    t0 = time.time()
    with ProcessPoolExecutor(prozesse) as ex:
        res = list(ex.map(H.bewerte_job, jobs, chunksize=2))
    A, NP = len(namen_arme), H.N_PKT + len(H.BNC_ARTEN)
    Hm, G = np.full((len(k), A, NP), np.nan), np.full((len(k), A), np.nan)
    for a, r in enumerate(res):
        Hm[a], G[a] = r["H"], r["G"]
    Dn = np.concatenate([pk["D"][k], pb["Q"][k] - pb["T"][k]], 1)
    Vn = np.concatenate([pk["V"][k], pb["V"][k]], 1) & np.isfinite(Dn)
    np.savez(lauf / "bewertung" / "exakt_bnc.npz", k=k, arme=np.array(namen_arme), H=Hm, G=G, D=Dn, V=Vn,
             runde=d["runde"][k], inst=d["inst"][k], punkte=np.array(list(H.PUNKTE) + list(H.BNC_ARTEN)))
    print(f"Bewertung: {len(k)} Zustände × {A} Arme × {NP} Punkte, {time.time() - t0:.0f} s", flush=True)


# ---------------------------------------------------------------- 5. Bericht, Vorfilter, Online-Dateien
def masse(lauf: Path) -> tuple[list, dict, dict]:
    with np.load(lauf / "bewertung" / "exakt_bnc.npz") as z:
        e = {k: z[k] for k in z.files}
    arme = [str(a) for a in e["arme"]]
    R = np.clip(H.relativ(e["H"], e["D"][:, None, :], e["V"][:, None, :]), -3, 1)       # (N, A, 14)
    i_l = arme.index("lam_stern")
    Gs = e["G"][:, i_l:i_l + 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        Grel = np.clip(np.where(Gs > 1e-9, e["G"] / Gs, np.nan), -3, 3)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)          # Mittel über leere Punktmengen → NaN
        Mm = {"h_anker": R[:, :, 0], "softmin_kern": H.softmin(R[:, :, :3], NT.TAU), "h_R": R[:, :, 3],
              "h_K": np.nanmean(R[:, :, 4:9], 2), "h_M": np.nanmean(R[:, :, 9:14], 2),
              "softmin_alle": H.softmin(R, NT.TAU), "G_rel": Grel,
              "positiv": np.nanmean(np.clip(R[:, :, 3:], 0, 1), 2)}       # Positivteil (Folgepaket), ohne Gewicht
    return arme, Mm, e


def leitmass(Mm: dict, leit: str) -> np.ndarray:
    return 0.5 * (Mm["h_anker"] + Mm["G_rel"]) if leit == "ersatz" else Mm[leit]


def bericht(lauf: Path) -> str:
    arme, Mm, e = masse(lauf)
    d = NT._daten(lauf)
    meta = _meta(lauf)
    leit = meta["leitmass"]
    L = leitmass(Mm, leit)
    spaet = e["runde"] >= 4
    alle = np.ones(len(spaet), bool)
    neu = _arm_neu(lauf)
    v = NT.vergleich(L, arme, e, d, neu, ARM_UB)
    v2 = NT.vergleich(L, arme, e, d, neu, "szen_ohne_e3")
    online = bool(v["relativ"] >= VORFILTER)
    pj = json.loads((lauf / "punkte_bnc.json").read_text(encoding="utf-8"))["zusammenfassung"] \
        if (lauf / "punkte_bnc.json").exists() else {}
    plan = "PLAN_BNC_POSITIV.md" if neu.endswith("p") else "PLAN_BNC_PUNKTE.md"
    zl = [f"# Paket BNC: λ-Köpfe mit B&C-Punkten ({neu}), offline: `{lauf.name}`", "",
          f"Plan `netz_sslp/{plan}`; Verfahren im Kopf von `netz_sslp/nacht_bnc.py`. Bezug T-Lauf "
          f"`{meta['t_lauf']}` (U-B je Faltung {meta['ub_falten']}). Exakt auf der Stichprobe des Nachtlaufs "
          "(zertifizierte Zustände, Runde ≥ 2; spät = Runde ≥ 4), Faltungsmodell der Testinstanz.", "",
          "## B&C-Punkte", "",
          f"- Master-MIPs (je Instanz und Runde): {pj.get('master_mips', '?')}, Status {pj.get('status', '?')}, "
          f"im Mittel {pj.get('loesungen_mittel', float('nan')):.2f} Lösungen, Median {pj.get('mip_s_median', float('nan')):.2f} s, "
          f"größte {pj.get('mip_s_max', float('nan')):.1f} s.",
          f"- Rekurs-MILPs {pj.get('rekurs_milps', '?')}, neue Cache-Zeilen {pj.get('neue_cache_zeilen', '?')}, "
          f"Wandzeit {pj.get('wand', '?')} s.",
          "- Anteil gültiger Punkte (Nenner > 1e-4 · |Q|): " + ", ".join(
              f"{a} {g:.2f}" for a, g in pj.get("gueltig", {}).items()), "",
          "## Maße je Arm (alle / spät)", "",
          "Relative Höhe auf [−3, 1] geklemmt; R gerundeter Anker, K Mittel der 5 Kippungen, M Mittel der Pool-Lösungen; "
          f"soft-min τ {NT.TAU}; Leitmaß {leit}" + (" = Mittel aus h Anker und G/G(λ*)" if leit == "ersatz" else "") + ".", "",
          "Positivteil = Mittel über die gültigen B&C-Punkte von min(max(h̃, 0), 1).", "",
          "| Arm | h Anker | soft-min Kern | h R | h K | h M | soft-min alle | Positivteil | G/G(λ*) | Leitmaß |",
          "|---|" + "--:|" * 9]
    for j, a in enumerate(arme):
        zl.append(f"| {a} | " + " | ".join(
            f"{NT._mittel(x[:, j], alle):.3f} / {NT._mittel(x[:, j], spaet):.3f}"
            for x in [Mm[m] for m in ("h_anker", "softmin_kern", "h_R", "h_K", "h_M", "softmin_alle", "positiv", "G_rel")]
            + [L])
                  + " |")
    zl += ["", "## Vorfilter", "",
           f"- {neu} gegen U-B, Leitmaß spät: {v['wert']:.3f} gegen {v['bezug']:.3f}, relativ {v['relativ']:+.1%}, "
           f"Faltungen besser {v['faltungen_besser']}/{v['faltungen']} ({v['n']} Zustände).",
           f"- {neu} gegen Netz 2 überwacht: relativ {v2['relativ']:+.1%}, Faltungen besser "
           f"{v2['faltungen_besser']}/{v2['faltungen']}.",
           f"- **Vorfilter (relativ ≥ {VORFILTER:+.0%} gegen U-B): {f'erfüllt, {neu} geht online' if online else f'nicht erfüllt, {neu} geht nicht online'}.**"]
    NT._json(lauf / "vorfilter.json", dict(online=online, gegen_ub=v, gegen_netz2=v2, leitmass=leit))
    o = online_dateien(lauf, online)
    zl += ["", f"Block O: `{(o / 'befehl.txt').read_text(encoding='utf-8').strip()}`"]
    text = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def online_dateien(lauf: Path, mit_neu: bool) -> Path:
    """Modelldatei für `gesamtzeit.lauf --stufe 5` (Block O) und der Befehl. Folgepaket (…p): nur nach Vorfilter, Arme
    Netz 2, U-B, neuer Arm; sonst `befehl.txt` = „kein O“."""
    rel = lauf.relative_to(SSLP).as_posix()
    neu = _arm_neu(lauf)
    folge = neu.endswith("p")
    o = lauf / "online"
    netz2 = (NT.NETZ13 / "modelle").relative_to(SSLP).as_posix() + "/szen_ohne_e3_F{f}.npz"
    ub = f"{rel}/online/U-B_F{{f}}.npz"
    modelle = {"szen": {"modell": netz2}, "szen_U-B": {"modell": ub}}
    if folge and not mit_neu:
        (o / "befehl.txt").write_text("kein O: Vorfilter nicht erfüllt (PLAN_BNC_POSITIV.md)\n", encoding="utf-8")
        return o
    if mit_neu:
        for f, z in _neu(lauf).items():
            shutil.copyfile(lauf / "modelle" / f"{NT._kenn(z, 'szen', f)}.npz", o / f"{neu}_F{f}.npz")
        modelle[f"szen_{neu}"] = {"modell": f"{rel}/online/{neu}_F{{f}}.npz"}
    if not folge:
        modelle["szen_U-B-N2"] = {"modell": ub, "modell2": netz2, "umschalt": UMSCHALT}
    NT._json(o / "modelle.json", modelle)
    NT._json(o / "wahl.json", dict(entschieden=True, quelle="Paket BNC (Plan und Vorfilter)"))
    arme = ",".join(["reih_zent_b0.05_netz_" + k for k in modelle] + ([] if folge else ["cl"]))
    befehl = (f"python -m gesamtzeit.lauf alle --stufe 5 --netz13 {o.relative_to(SSLP).as_posix()} --arme {arme} "
              f"--label {'bncp_O' if folge else 'bnc_O'} --pool-wirt {36 if folge else 60}")
    (o / "befehl.txt").write_text(befehl + "\n", encoding="utf-8")
    return o


# ---------------------------------------------------------------- 6. Regel aus den dichten Ständen
def _sgm(w) -> float:
    w = np.asarray(list(w), float)
    return float(np.exp(np.mean(np.log(w + 10.0))) - 10.0)


def intervalle(e: dict, ziel, kappe: float) -> tuple[float, float, str]:
    """(unten, oben, Art) der Gesamtzeit eines Wirtslaufs bei Regel `ziel` aus `switch_staende.ergebnisse`."""
    s = next((x for x in e["staende"] if ziel in x["ziele"]), None)
    if s is None:                                          # Stand über der Lückengrenze: nichts gerechnet
        return e["t_bez"], kappe, "fehlt"
    if s.get("T") is not None:
        return s["T"], s["T"], "ok"
    if s.get("quelle"):                                    # im O-Lauf nicht gelöst: Kappe wie Regel O
        return kappe, kappe, "Kappe"
    if s.get("optimal") is None:
        raise RuntimeError(f"Stand {s['n']} noch nicht gerechnet")
    gerechnet = s.get("rechnen", True) and s.get("zeit_bnc") is not None
    return min(kappe, s["zeit"] + (s["limit"] if gerechnet else 0.0)), kappe, "zensiert"


def regel(o_lauf: Path, s_lauf: Path, s_lg: Path | None) -> str:
    from gesamtzeit.switch_staende import ergebnisse
    D, meta = ergebnisse(s_lauf.resolve())
    namen, kappe = meta["instanzen"], meta["kappe"]
    if s_lg is not None:
        D2, m2 = ergebnisse(s_lg.resolve())
        D.update(D2)
        arme = meta["arme"] + m2["arme"]
    else:
        arme = list(meta["arme"])
    regeln = KP_MENGE + ["paper"]
    I = {(a, r): [intervalle(D[a, n], r, kappe) for n in namen] for a in arme for r in regeln}
    lo = {k: [x[0] for x in v] for k, v in I.items()}
    hi = {k: [x[1] for x in v] for k, v in I.items()}
    kand = [a for a in arme if a not in (NETZ2, "cl", "lg")]
    rname = lambda r: "Paper" if r == "paper" else f"KP {r:g} %"
    zl = [f"# Paket BNC, Block O und dichte Stände: `{o_lauf.name}`", "",
          f"Dichte Stände `{s_lauf.name}`" + (f", Lbb auf dem alten O-Lauf `{s_lg.name}`" if s_lg else "") +
          f". Gesamtzeit = Wirt + B&C, SGM Shift 10 s, Kappe {kappe:.0f} s. Zensierte Stände als Intervall "
          "[Wirt + Limit, Kappe]; „SGM“ unten / oben. Regel und Verfahren im Kopf von `netz_sslp/nacht_bnc.py`.", "",
          "## Feste Regeln je Arm (SGM in s, unten / oben; zensiert / fehlend)", "",
          "| Arm | " + " | ".join(rname(r) for r in regeln) + " |", "|---|" + "--:|" * len(regeln)]
    for a in arme:
        zellen = []
        for r in regeln:
            arten = [x[2] for x in I[a, r]]
            u, o = _sgm(lo[a, r]), _sgm(hi[a, r])
            zellen.append((f"{u:.0f}" if abs(u - o) < 0.5 else f"{u:.0f} / {o:.0f}")
                          + (f" ({arten.count('zensiert')}/{arten.count('fehlt')})" if arten.count("zensiert") or
                             arten.count("fehlt") else ""))
        zl.append(f"| {ONLINE_ARME.get(a.replace('reih_zent_b0.05_netz_', ''), a)} | " + " | ".join(zellen) + " |")
    kp = KP_MENGE
    beste = lambda a, w: min(kp, key=lambda r: _sgm(w[a, r]))
    rN_lo, rN_hi = beste(NETZ2, lo), beste(NETZ2, hi)
    erg = {}
    zl += ["", "## Regel (vorab): beste feste KP-Regel ≤ 0,90 × Netz 2 mit dessen bester, ≥ 7/12 schneller", "",
           f"Netz 2: beste Regel unten {rname(rN_lo)} ({_sgm(lo[NETZ2, rN_lo]):.0f} s), oben {rname(rN_hi)} "
           f"({_sgm(hi[NETZ2, rN_hi]):.0f} s). Die Regelwahl je Arm geschieht im Nachhinein auf denselben 12 Instanzen "
           "(Auswahl aus 6 Regeln); ein Gewinn gilt erst nach Bestätigung auf frischen Instanzen.", "",
           "| Arm | streng: Regel | / Netz 2 | schneller | günstig: Regel | / Netz 2 | schneller | Ergebnis |",
           "|---|---|--:|--:|---|--:|--:|---|"]
    for a in kand:
        rA = beste(a, hi)                                   # streng: Arm oben, Netz 2 unten
        vs = _sgm(hi[a, rA]) / _sgm(lo[NETZ2, rN_lo])
        ns = sum(x < y for x, y in zip(hi[a, rA], lo[NETZ2, rN_lo]))
        rA2 = beste(a, lo)                                  # günstig: Arm unten, Netz 2 oben
        vg = _sgm(lo[a, rA2]) / _sgm(hi[NETZ2, rN_hi])
        ng = sum(x < y for x, y in zip(lo[a, rA2], hi[NETZ2, rN_hi]))
        streng, guenstig = vs <= REGEL_V and ns >= REGEL_N, vg <= REGEL_V and ng >= REGEL_N
        urteil = "trägt" if streng else ("offen (zensiert)" if guenstig else "trägt nicht")
        if a == f"reih_zent_b0.05_netz_szen_{ARM_UB}":
            urteil = "Bezug (" + urteil + ")"
        erg[a] = dict(streng=dict(regel=rA, v=vs, schneller=ns), guenstig=dict(regel=rA2, v=vg, schneller=ng),
                      urteil=urteil)
        zl.append(f"| {ONLINE_ARME.get(a.replace('reih_zent_b0.05_netz_', ''), a)} | {rname(rA)} | {vs:.3f} | {ns}/{len(namen)} | "
                  f"{rname(rA2)} | {vg:.3f} | {ng}/{len(namen)} | {urteil} |")
    # Paper-Regel je Arm gegen Netz 2 mit Paper-Regel (beschreibend)
    zl += ["", "Paper-Regel (C&L) je Arm, beschreibend: " + ", ".join(
        f"{ONLINE_ARME.get(a.replace('reih_zent_b0.05_netz_', ''), a)} {_sgm(lo[a, 'paper']):.0f}"
        + (f"–{_sgm(hi[a, 'paper']):.0f}" if abs(_sgm(hi[a, 'paper']) - _sgm(lo[a, 'paper'])) >= 0.5 else "") + " s"
        for a in arme) + "."]
    # Diagnose: B&C bei gleicher Lücke
    diag = meta.get("diagnose", [])
    if diag:
        zl += ["", "## Diagnose: B&C bei gleicher Lücke (festes Limit "
               f"{meta.get('diagnose_limit', 0):.0f} s)", "",
               "| Stand | Arm | gelöst | SGM Wirt (s) | SGM B&C (s, ≥ bei Limit) | Median B&C / U-B | Median B&C / Netz 2 |",
               "|---|---|--:|--:|--:|--:|--:|"]
        ub = f"reih_zent_b0.05_netz_szen_{ARM_UB}"
        for g in diag:
            bnc = {}
            for a in meta.get("diagnose_arme", []):
                w, b = [], []
                for n in namen:
                    s = next((x for x in D[a, n]["staende"] if g in x["ziele"]), None)
                    if s is None:
                        w.append(np.nan); b.append((np.nan, False)); continue
                    w.append(s["zeit"])
                    zb = s.get("zeit_bnc")
                    lim = s.get("limit") or 3600.0                 # Stand aus dem O-Lauf: dessen B&C-Limit
                    b.append((zb if s.get("optimal") else lim, bool(s.get("optimal"))))
                bnc[a] = (w, b)
            for a, (w, b) in bnc.items():
                ok = [x for x, o in b if np.isfinite(x)]
                gel = sum(o for _, o in b)

                def median_zu(ref):
                    if ref not in bnc:
                        return "–"
                    q = [x / y for (x, o), (y, oy) in zip(b, bnc[ref][1]) if o and oy and y > 0]
                    return f"{np.median(q):.2f} ({len(q)})" if q else "–"
                ww = [x for x in w if np.isfinite(x)]
                zl.append(f"| {g} | {ONLINE_ARME.get(a.replace('reih_zent_b0.05_netz_', ''), a)} | {gel}/{len(namen)} | "
                          f"{format(_sgm(ww), '.0f') if ww else '–'} | "
                          f"{('≥ ' if gel < len(ok) else '') + format(_sgm(ok), '.0f') if ok else '–'} | "
                          f"{median_zu(ub)} | {median_zu(NETZ2)} |")
    # Mischform: Umschaltpunkt
    mi = f"reih_zent_b0.05_netz_szen_U-B-N2"
    if (o_lauf / mi).exists():
        zl += ["", "## Mischform: Umschaltung U-B → Netz 2", "", "| Instanz | Phase | Wirtsuhr (s) | ΔLB der Phase (%) |",
               "|---|--:|--:|--:|"]
        for n in namen:
            vj = o_lauf / mi / n / "vorschlag.json"
            u = json.loads(vj.read_text(encoding="utf-8")).get("umgeschaltet") if vj.exists() else None
            zl.append(f"| {n} | " + (f"{u['phase']} | {u['zeit']:.0f} | {u['dlb']:.3f} |" if u else "– | – | – |"))
    text = "\n".join(zl) + "\n"
    (o_lauf / "REGEL_BNC.md").write_text(text, encoding="utf-8")
    NT._json(o_lauf / "regel_bnc.json", dict(regel=erg, netz2=dict(unten=rN_lo, oben=rN_hi), s_lauf=s_lauf.name,
                                             s_lg=s_lg.name if s_lg else None))
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["vorbereiten", "punkte", "runden", "bewerten", "bericht", "regel"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("weitere", nargs="*", type=Path)
    ap.add_argument("--t-lauf", type=Path, default=T_LAUF)
    ap.add_argument("--daten", type=Path, default=None)
    ap.add_argument("--label", default=None, help="Vorgabe BNC bzw. BNCP")
    ap.add_argument("--variante", default=PUNKTE, choices=["RKM", "RKMp"])
    ap.add_argument("--punkte-von", type=Path, default=None, help="BNC-Lauf: Punkte und Cache übernehmen")
    ap.add_argument("--prozesse", type=int, default=56)
    ap.add_argument("--threads", type=int, default=16)
    ap.add_argument("--torch-python", default=None)
    ap.add_argument("--runden", type=int, default=6)
    ap.add_argument("--nur", default=None, help="nur Rauchtest: Instanzen für `punkte`")
    ap.add_argument("--epochen", type=int, default=None, help="nur Rauchtest")
    ap.add_argument("--scharf", type=int, default=None, help="nur Rauchtest: Nachschärfen je Training")
    ap.add_argument("--max-zustaende", type=int, default=0, help="nur Rauchtest")
    a = ap.parse_args()
    if a.was == "vorbereiten":
        if a.variante.endswith("p") and a.punkte_von is None:
            sys.exit("--variante RKMp braucht --punkte-von <BNC-Lauf>")
        return vorbereiten(a.t_lauf, a.daten, a.label or ("BNCP" if a.variante.endswith("p") else "BNC"), a.variante,
                           a.punkte_von)
    lauf = a.lauf.resolve()
    py = os.path.abspath(a.torch_python) if a.torch_python else None
    if a.was == "punkte":
        return punkte(lauf, a.prozesse, a.nur.split(",") if a.nur else None)
    if a.was == "runden":
        return runden(lauf, py, a.prozesse, a.threads, a.runden, a.epochen, a.scharf)
    if a.was == "bewerten":
        return bewerten(lauf, py, a.prozesse, a.threads, a.max_zustaende)
    if a.was == "regel":
        return print(regel(lauf, a.weitere[0], a.weitere[1] if len(a.weitere) > 1 else None))
    print(bericht(lauf))


if __name__ == "__main__":
    main()
