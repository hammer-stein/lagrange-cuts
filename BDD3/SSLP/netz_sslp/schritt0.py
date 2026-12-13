"""Netzverfahren 1–3, Schritt 0: Eichung des Offline-Maßes auf NLrb-Zuständen (NETZ13_LUECKEN.md; SSLP, Gurobi 10,
13.12.2026).

Frage: Ordnet die Höhe nach Z3 (q = h(Cut)/h*) das Modell NLrb-K37 so ein, wie es sich online verhielt, also etwa wie
das Orakel σ 0,3? Dann ist q das Freigabemaß für die Netze. Der Mastergewinn ΣG (Stufe B, 10.12.) hatte Ridge vor
σ 0,1 gesehen, online lag es bei σ 0,3; er wird hier nur beschreibend mitgeführt.

Zustände: NLrb-Datenlauf `nlrb_daten/20261210-120044` mit Labels aus `nlrb_labels/20261210-190747`; je Instanz
JE = 42 gleichmäßig verteilte Zustände mit h* > 1e-9 und ohne Labelfehler (504 Zustände). Auf NLrb-Zuständen lief
bisher kein Stufe-B-Test.

Vorhersage K37 außerhalb der Stichprobe: Ridge quadratisch, Kern A–D + E3 + E7, Ziel λ_c, wie
`ridge_online.anpassen` (Quelle nlrb), aber je Faltung F0–F2 nur auf den 8 anderen Instanzen angepasst; α je
Faltung per innerer Kreuzvalidierung über die beiden anderen Faltungen. Vorhersage wie online (`RidgeVorschlag`):
Kappung bei u_max der Lernmenge. Dazu σ zu λ* (RMS im slog-Maß über alle Koordinaten) auf allen Zuständen.

Je Zustand wie im Wirt (`reihung/wirt.py`, Arm `reih_zent_b0.05_s0.1`): Richtungen per RstrMIP (`_basis_mip`) aus den
Benders-Steigungen von s im Master des Ankers, inneres Modell bis `n_hist`, Restbudget 600 s. Arme:
- **Z3_K37:** Z3 um die K37-Vorhersage;
- **Z3_s0.1, Z3_s0.2, Z3_s0.3, Z3_s0.5:** Z3 um λ* gestört (`orakel_online.stoeren`, gleiche Ziehung z je Zustand
  für alle σ, Saat wie `ridge_b`);
- **Lbb:** Separation ohne Vorschlag wie im Wirt (`suche = rls`, mit Lbb [L2]: keine Separation, wenn die
  RstrMIP-Vorhersage ≤ tol);
- **Z3_s0** (nur mit `--mit-s0`, Prüfung): Z3 um λ* ungestört, muss G* treffen.
Maße: q = h(Cut)/h* (0 ohne Cut), G = LB(Master + Cut) − LB(Master) (`n_eps.MasterInkr`), MILPs, Zeit.

**Vorab-Regel (Claude, 13.12.2026, vor dem Lauf):** Maßgeblich ist der Median von q in Runde ≥ 4. Das
q-äquivalente σ von K37 ist die lineare Interpolation dieses Medians über die Eichpunkte σ 0,1 / 0,2 / 0,3 / 0,5.
q gilt als Freigabemaß für die Netze, wenn dieses σ im Bereich [0,25; 0,45] liegt (online lag K37 etwa bei σ 0,3;
das Modell hat σ 0,34 zu λ*). Sonst fehlt noch ein Offline-Maß, das online vorhersagt. Beschreibend: 90-%-Cluster-
Bootstrap über Instanzen für das äquivalente σ, dasselbe für ΣG/ΣG* und q-Mittel.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.schritt0 alle [--parallel 8] [--teile 2] [--je N] [--label L] [--mit-s0]
  python -m netz_sslp.schritt0 alle --fortsetzen netz_sslp/schritt0/<ordner>
  python -m netz_sslp.schritt0 bericht netz_sslp/schritt0/<ordner>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import sys
import time
import zlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "schritt0"
DATEN = "netz_sslp/nlrb_daten/20261210-120044"
LABELS = "netz_sslp/nlrb_labels/20261210-190747"
ARM_WIRT = "reih_zent_b0.05_s0.1"
JE = 42
SIGMAS = (0.1, 0.2, 0.3, 0.5)
ARME = ["Z3_K37"] + [f"Z3_s{s:g}" for s in SIGMAS] + ["Lbb"]
ARM_S0 = "Z3_s0"
LIMIT = 600.0
BEREICH = (0.25, 0.45)
BOOT, BOOT_SEED = 2000, 20261213
RUNDEN = (("alle", 1, 10 ** 9), ("1", 1, 1), ("2–3", 2, 3), ("≥ 4", 4, 10 ** 9))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def _speichern(pfad: Path, **arr) -> None:
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez(tmp, **arr)
    tmp.replace(pfad)


def _labels(name: str) -> dict:
    from netz_sslp.nlrb_labels import laden
    return laden(SSLP / LABELS, name)


def _zustaende(name: str) -> np.lib.npyio.NpzFile:
    return np.load(SSLP / DATEN / name / "zustaende.npz")


def stichprobe(name: str, je: int) -> np.ndarray:
    """Zustandsindizes i (in zustaende.npz): je Instanz `je` gleichmäßig verteilte gültige Zustände."""
    b, T = _zustaende(name), _labels(name)
    ok = ~T["fehler"].astype(bool) & (np.asarray(b["h_stern"], float)[T["idx"]] > 1e-9)
    kand = np.asarray(T["idx"], int)[ok]
    kand.sort()
    return kand[np.unique(np.linspace(0, len(kand) - 1, je).round().astype(int))]


# ---------------------------------------------------------------- K37 außerhalb der Stichprobe
def _zeilen(name: str):
    """Je Zustand (i, X, u_c, u_stern, sk) für Kern A–D + E3 + E7 (wie ridge_online._zeilen_nlrb)."""
    from netz_sslp.nlrb_labels import E_NAMEN
    from netz_sslp.ridge_merkmale import skala, slog
    from netz_sslp.ridge_online import E3N, E7N
    sp = [E_NAMEN.index(n) for n in E3N + E7N]
    b, T = _zustaende(name), _labels(name)
    for a, i in enumerate(T["idx"]):
        if T["fehler"][a]:
            continue
        i = int(i)
        sk = skala(len(T["lam_c"][a]), float(b["theta"][i]))
        X = np.column_stack([np.asarray(b["X"][i], float), T["E"][a][:, sp].astype(float)])
        yield i, X, slog(T["lam_c"][a] * sk), slog(np.asarray(b["lam_stern"][i], float) * sk), sk


def vorhersagen(ordner: Path, instanzen: list[str], proben: dict[str, list[int]]) -> dict:
    from netz_sslp.ridge import ALPHAS, Ridge, Summen, faltung, form
    from netz_sslp.ridge_merkmale import islog
    Z = {n: list(_zeilen(n)) for n in instanzen}
    S, umax = {}, {}
    for n, zl in Z.items():
        S[n] = Summen(form(zl[0][1], "quad").shape[1])
        umax[n] = 0.0
        for _, X, u, _, _ in zl:
            S[n].dazu(form(X, "quad"), u)
            umax[n] = max(umax[n], float(np.max(np.abs(u))))
    summe = lambda ns: sum((S[n] for n in ns[1:]), S[ns[0]])
    info, aus = {}, {}
    fehler_q, n_q = {"alle": 0.0, "≥ 4": 0.0}, {"alle": 0, "≥ 4": 0}
    for f in sorted({faltung(n) for n in instanzen}):
        lern = [n for n in instanzen if faltung(n) != f]
        innen = sorted({faltung(n) for n in lern})
        se = []
        for a in ALPHAS:
            se.append(sum(Ridge(summe([n for n in lern if faltung(n) != g]), a).sse(
                summe([n for n in lern if faltung(n) == g])) for g in innen))
        alpha = ALPHAS[int(np.argmin(se))]
        r = Ridge(summe(lern), alpha)
        u_max = max(umax[n] for n in lern)
        info[f"F{f}"] = dict(alpha=alpha, lern=lern)
        for n in [n for n in instanzen if faltung(n) == f]:
            b = _zustaende(n)
            pr = set(proben[n])
            for i, X, _, us, sk in Z[n]:
                u = np.clip(form(X, "quad") @ r.a + r.b, -u_max, u_max)
                d2 = float(np.sum((u - us) ** 2))
                fehler_q["alle"] += d2
                n_q["alle"] += len(u)
                if int(b["runde"][i]) >= 4:
                    fehler_q["≥ 4"] += d2
                    n_q["≥ 4"] += len(u)
                if i in pr:
                    aus[(n, i)] = islog(u) / sk
    info["sigma_stern"] = {k: float(np.sqrt(fehler_q[k] / n_q[k])) for k in fehler_q}
    for n in instanzen:
        _speichern(ordner / "vorhersage" / f"{n}.npz", idx=np.array(proben[n]),
                   lam=np.array([aus[(n, i)] for i in proben[n]]))
    return info


# ---------------------------------------------------------------- Bewertung je Instanz und Teil
def bewerten(ordner: Path, name: str, teil: int, teile: int) -> None:
    from reihung.lauf import konfig
    from reihung.wirt import KonfigR
    from sslp_wirte.cl import _basis_mip, _separation
    from sslp_wirte.modell import Szenario, umgebung
    from sslp_wirte.zentriert import zentrierte_separation
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr
    from netz_sslp.orakel_online import stoeren
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    arme = meta["arme"]
    b, T = _zustaende(name), _labels(name)
    V = np.load(ordner / "vorhersage" / f"{name}.npz")
    alle_i = [int(i) for i in V["idx"]]
    g = np.linspace(0, len(alle_i), teile + 1).round().astype(int)
    ids = alle_i[g[teil]:g[teil + 1]]
    vor = {int(i): np.asarray(l, float) for i, l in zip(V["idx"], V["lam"])}
    gstern = {int(i): float(G) for i, G in zip(T["idx"], T["G_stern"])}
    inst, env = instanz(name), umgebung(1)
    mi = MasterInkr(inst, b, env)
    k = KonfigR(**konfig(ARM_WIRT, 3600.0))
    cs, ca, cb = np.asarray(b["cut_s"], int), np.asarray(b["cut_art"], int), np.asarray(b["cut_b"], float)
    szen = {}
    n, A = len(ids), len(arme)
    E = dict(idx=np.array(ids, int), runde=np.asarray(b["runde"], int)[ids], G_stern=np.full(n, np.nan),
             lb0=np.full(n, np.nan), lb0_gesp=np.full(n, np.nan), n_basis=np.zeros(n, int), q=np.full((n, A), np.nan),
             G=np.full((n, A), np.nan), milps=np.full((n, A), np.nan), zeit=np.full((n, A), np.nan),
             cut=np.zeros((n, A), bool))
    t_teil = time.time()
    for a, i in enumerate(ids):
        s = int(b["s"][i])
        x, th, hs = np.asarray(b["x"][i], float), float(b["theta"][i]), float(b["h_stern"][i])
        ls = np.asarray(b["lam_stern"][i], float)
        xl = x.tolist()
        hist = [list(map(float, r)) for r in b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]]
        nm = int(b["n_master"][i])
        liste = [-cb[j].copy() for j in range(nm) if cs[j] == s and ca[j] == 0]     # Benders-Steigungen g von s
        sz = szen.setdefault(s, Szenario(inst, s, env))
        z = SimpleNamespace(inst=inst, env=env, szen={s: sz}, n_unter=0)
        wert, gewaehlt, _ = _basis_mip(env, liste, min(k.K, len(liste)), [list(r) for r in hist], xl, th, k.alpha,
                                       inst.m, k.basis_zeit)
        richt = [liste[t].copy() for t in gewaehlt]
        E["n_basis"][a] = len(richt)
        E["lb0"][a], E["lb0_gesp"][a] = mi.bis(nm), float(b["master_wert"][i])
        E["G_stern"][a] = gstern[i]
        zn = np.random.default_rng([zlib.crc32(name.encode()), i]).standard_normal(inst.m)
        zentren = {"Z3_K37": vor[i], ARM_S0: ls}
        zentren.update({f"Z3_s{sg:g}": stoeren(ls, sg, th, zn) for sg in SIGMAS})
        for ja, arm in enumerate(arme):
            t0 = time.time()
            zt = dict(cut_lp=0.0, unter=0.0, basis_mip=0.0, basis_limit=0)
            rest = lambda: max(LIMIT - (time.time() - t0), 0.0)
            hk = [list(r) for r in hist]
            if arm == "Lbb":
                if wert <= k.tol * (abs(th) + 1):                   # Lbb [L2] wie im Wirt
                    e = dict(cut=False, schritte=0)
                else:
                    e = _separation(z, s, [d.copy() for d in richt], hk, xl, th, k, rest, zt)
            else:
                e = zentrierte_separation(z, s, [d.copy() for d in richt], zentren[arm], hk, xl, th, k, rest, zt,
                                          "Z3")
            E["zeit"][a, ja], E["milps"][a, ja] = time.time() - t0, e["schritte"]
            if e["cut"]:
                lam = -np.asarray(e["pi"], float) / e["pi0"]
                qc = float(e["L"]) / e["pi0"]
                E["cut"][a, ja] = True
                E["q"][a, ja] = (qc + float(lam @ x) - th) / hs
                E["G"][a, ja] = mi.gewinn(s, lam, qc)[0]
            else:
                E["q"][a, ja], E["G"][a, ja] = 0.0, 0.0
        if (a + 1) % 5 == 0 or a + 1 == n:
            print(f"{name} Teil {teil}: {a + 1}/{n}, {time.time() - t_teil:.0f} s", flush=True)
    (ordner / "bewertung").mkdir(exist_ok=True)
    _speichern(ordner / "bewertung" / f"{name}_t{teil}.npz", **E)


# ---------------------------------------------------------------- Bericht
def _aequiv(werte: dict[float, float], v: float) -> float:
    """σ, bei dem die Eichkurve (fallend in σ, linear zwischen den Punkten) den Wert v hat; außerhalb ±inf."""
    sg = sorted(werte)
    y = [werte[s] for s in sg]
    if v >= y[0]:
        return -np.inf if v > y[0] else sg[0]
    for (s0, y0), (s1, y1) in zip(zip(sg, y), zip(sg[1:], y[1:])):
        if y1 <= v <= y0:
            return s0 if y0 == y1 else s0 + (y0 - v) / (y0 - y1) * (s1 - s0)
    return np.inf


def _fmt_s(v: float) -> str:
    return f"< {SIGMAS[0]:g}" if v == -np.inf else f"> {SIGMAS[-1]:g}" if v == np.inf else f"{v:.2f}"


def bericht(ordner: Path) -> dict:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    arme = meta["arme"]
    j = {a: k for k, a in enumerate(arme)}
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    zl = ["# Netzverfahren, Schritt 0: Eichung des Offline-Maßes auf NLrb-Zuständen", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Zustände aus `{DATEN}`, Labels aus `{LABELS}`, "
          f"{meta['je']} je Instanz. Dauer {meta.get('zeit_s', float('nan')) / 60:.0f} min. Verfahren und Vorab-Regel "
          "im Kopf von `netz_sslp/schritt0.py`.", ""]
    v = meta.get("vorhersage", {})
    if v:
        zl += [f"K37 außerhalb der Stichprobe (je Faltung auf 8 Instanzen angepasst, α "
               + ", ".join(f"{k} {v[k]['alpha']:g}" for k in sorted(v) if k.startswith("F"))
               + f"): σ zu λ* alle {v['sigma_stern']['alle']:.3f}, Runde ≥ 4 {v['sigma_stern']['≥ 4']:.3f}.", ""]
    if not R:
        (ordner / "ERGEBNIS.md").write_text("\n".join(zl + ["Noch keine Bewertung."]) + "\n", encoding="utf-8")
        return {}
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    zl += [f"{len(rd)} Zustände auf {len(np.unique(inst))} Instanzen. q = h(Cut)/h* (0 ohne Cut); ΣG/ΣG*: Gewinn des "
           "eingefügten Cuts relativ zum Cut an λ*.", ""]
    for rn, lo, hi in RUNDEN:
        w = (rd >= lo) & (rd <= hi)
        if not w.any():
            continue
        zl += [f"## Runde {rn} (n = {w.sum()})", "",
               "| Arm | q Median | q Mittel | q ≥ 0,9 | ohne Cut | ΣG/ΣG* | MILPs Mittel | Zeit Mittel (s) |",
               "|---|--:|--:|--:|--:|--:|--:|--:|"]
        for arm in arme:
            q, G = A["q"][w, j[arm]], A["G"][w, j[arm]]
            zl.append(f"| {arm} | {np.median(q):.3f} | {np.mean(q):.3f} | {np.mean(q >= 0.9):.2f} | "
                      f"{np.mean(~A['cut'][w, j[arm]]):.2f} | {np.sum(G) / np.sum(Gs[w]):.3f} | "
                      f"{np.mean(A['milps'][w, j[arm]]):.2f} | {np.mean(A['zeit'][w, j[arm]]):.2f} |")
        zl.append("")
    # äquivalentes σ (Runde ≥ 4)
    w4 = rd >= 4
    masze = {"q Median": lambda q, G, Gs_: float(np.median(q)), "q Mittel": lambda q, G, Gs_: float(np.mean(q)),
             "ΣG/ΣG*": lambda q, G, Gs_: float(np.sum(G) / np.sum(Gs_))}

    def aeq(sel: np.ndarray, mass) -> float:
        kurve = {sg: mass(A["q"][sel, j[f"Z3_s{sg:g}"]], A["G"][sel, j[f"Z3_s{sg:g}"]], Gs[sel]) for sg in SIGMAS}
        return _aequiv(kurve, mass(A["q"][sel, j["Z3_K37"]], A["G"][sel, j["Z3_K37"]], Gs[sel]))

    rng = np.random.default_rng(BOOT_SEED)
    namen = np.unique(inst)
    je = {n: np.flatnonzero((inst == n) & w4) for n in namen}
    ziehungen = [np.concatenate([je[n] for n in rng.choice(namen, len(namen))]) for _ in range(BOOT)]
    zl += ["## Äquivalentes σ von K37 (Runde ≥ 4; lineare Interpolation über die Eichpunkte, 90-%-Cluster-Bootstrap "
           "über Instanzen)", "", "| Maß | " + " | ".join(f"σ {s:g}" for s in SIGMAS) + " | K37 | äquivalentes σ | 90-%-Intervall |",
           "|---|" + "--:|" * (len(SIGMAS) + 3)]
    erg = {}
    for mn, mass in masze.items():
        sel = np.flatnonzero(w4)
        werte = [mass(A["q"][sel, j[f"Z3_s{sg:g}"]], A["G"][sel, j[f"Z3_s{sg:g}"]], Gs[sel]) for sg in SIGMAS]
        k37 = mass(A["q"][sel, j["Z3_K37"]], A["G"][sel, j["Z3_K37"]], Gs[sel])
        pkt = aeq(sel, mass)
        bt = np.array([aeq(z, mass) for z in ziehungen])
        bs = np.sort(bt)                                   # ±inf zulässig (außerhalb der Eichkurve)
        lo, hi = bs[int(0.05 * len(bs))], bs[int(0.95 * len(bs)) - 1]
        erg[mn] = (pkt, lo, hi)
        zl.append(f"| {mn} | " + " | ".join(f"{x:.3f}" for x in werte) + f" | {k37:.3f} | {_fmt_s(pkt)} | "
                  f"[{_fmt_s(lo)}; {_fmt_s(hi)}] |")
    pkt = erg["q Median"][0]
    gilt = BEREICH[0] <= pkt <= BEREICH[1]
    zl += ["", "## Vorab-Regel", "",
           f"q (Median, Runde ≥ 4) gilt als Freigabemaß, wenn das äquivalente σ von K37 in "
           f"[{BEREICH[0]:g}; {BEREICH[1]:g}] liegt: {_fmt_s(pkt)}.", "",
           f"**{'q ist Freigabemaß.' if gilt else 'q ist kein verlässliches Freigabemaß; es fehlt noch ein Offline-Maß, das online vorhersagt.'}**"]
    lb_abw = np.max(np.abs(A["lb0"] - A["lb0_gesp"]) / np.maximum(np.abs(A["lb0_gesp"]), 1.0))
    zl += ["", f"Prüfung: Master-Wiederaufbau größte relative Abweichung {lb_abw:.1e}; Richtungen je Zustand "
           f"{np.min(A['n_basis'])}–{np.max(A['n_basis'])}."]
    if ARM_S0 in j:
        d = np.abs(A["G"][:, j[ARM_S0]] - Gs) / np.maximum(np.abs(Gs), 1e-9)
        zl.append(f"Prüfung Z3 um λ* ungestört gegen G*: größte relative Abweichung {np.max(d):.1e}, q Median "
                  f"{np.median(A['q'][:, j[ARM_S0]]):.3f}, MILPs Mittel {np.mean(A['milps'][:, j[ARM_S0]]):.2f}.")
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))
    return erg


# ---------------------------------------------------------------- Ablauf
def alle(parallel: int, teile: int, je: int, label: str | None, mit_s0: bool, instanzen: list[str] | None,
         fortsetzen: Path | None) -> None:
    from netz_sslp.ridge_zv import _pool
    if fortsetzen:
        ordner = fortsetzen.resolve()
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    else:
        m_lab = json.loads((SSLP / LABELS / "meta.json").read_text(encoding="utf-8"))
        alle_inst = list(m_lab["instanzen"])
        ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        (ordner / "vorhersage").mkdir(parents=True)
        proben = {n: [int(i) for i in stichprobe(n, je)] for n in alle_inst}
        t0 = time.time()
        info = vorhersagen(ordner, alle_inst, proben)
        print(f"K37 außerhalb der Stichprobe: σ zu λ* {info['sigma_stern']}, {time.time() - t0:.0f} s", flush=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), daten=DATEN, labels=LABELS, je=je,
                    teile=teile, arme=ARME + ([ARM_S0] if mit_s0 else []), vorhersage=info,
                    instanzen=instanzen or alle_inst, rechner=f"{platform.node()} ({platform.platform()})")
    teile = meta["teile"]
    pfad = ordner / "meta.json"
    pfad.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    t0 = time.time()
    fehler = _pool(ordner, [(f"bewertung_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
                            for t in range(teile) for n in meta["instanzen"]
                            if not (ordner / "bewertung" / f"{n}_t{t}.npz").exists()], parallel,
                   modul="netz_sslp.schritt0")
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    meta["fehler"] = fehler
    pfad.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {fehler})" if fehler else ""), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "bewerten", "bericht"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--teile", type=int, default=2)
    ap.add_argument("--je", type=int, default=JE)
    ap.add_argument("--label", default=None)
    ap.add_argument("--mit-s0", action="store_true")
    ap.add_argument("--instanzen", default=None, help="Komma-Liste (nur Bewertung; Vorhersage immer auf allen 12)")
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(a.parallel, a.teile, a.je, a.label, a.mit_s0, a.instanzen.split(",") if a.instanzen else None,
             a.fortsetzen)
    elif a.modus == "bewerten":
        bewerten(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]))
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
