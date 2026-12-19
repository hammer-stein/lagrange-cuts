"""Orakel-Wechsel (Nutzerentscheid 17.12.2026, `netz_sslp/nacht/AUSWERTUNG_NACHT2.md` Abschnitt 8): je Verfahren und
Instanz der Stand mit der kleinsten Gesamtzeit (Wirtsuhr + B&C) unter **allen Phasenenden**, für alle Verfahren gleich
(Phase = |S| bearbeitete Szenarien, bei RLS eine Runde; `lauf.phasen`). Zweite Wechselmethode neben der Paper-Regel.

Ablauf aus vorhandenen Wirtsläufen (`cuts.npz`), ohne neue Wirtsläufe:
1. Kandidaten = Phasenenden des Verlaufs (gleiche Zeilenzahl zusammengefasst, früheste Wirtszeit). Schon gerechnete
   Stände werden übernommen: aus dem Quelllauf (`bnc.jsonl`, z. B. Paper-Stand) und aus einem Lauf der dichten Stände
   (`--s`, `switch_staende`), soweit sie auf ein Phasenende fallen.
2. **Kappung am besten Stand:** Ein Kandidat mit Wirtszeit w bekommt das B&C-Limit min(3.600, T_best − w) s, T_best =
   bisher beste Gesamtzeit dieser Instanz und dieses Verfahrens (bei Jobbeginn gelesen). Wird er darin nicht fertig, kann
   er T_best nicht schlagen; Kandidaten mit w ≥ T_best − 1 s werden nicht gerechnet. Das Orakel ist damit exakt (auf
   die erste Messung bezogen), unabhängig von der Reihenfolge. Reihenfolge: zuerst die Nachbarn des besten bekannten
   Stands (Abstand in Phasen), über alle Instanzen verschränkt.
3. **Nachmessung** (Nutzerentscheid 17.12. über den Seitenchat): Der gewählte Stand wird ein zweites Mal unabhängig mit
   B&C gerechnet (Limit 3.600 s). Berichtet wird Wirtszeit + zweites B&C; der Abstand zur ersten Messung zeigt, wie
   stark das Minimum über verrauschte B&C-Zeiten ein Verfahren begünstigt (mehr Phasenenden = mehr Chancen).

**Frisch** (`--frisch`, Bauform-Lauf 17.12., `netz_sslp/nacht/AUSWERTUNG_ORAKEL2.md` Abschnitt 3): Übernommene Messungen
zählen nicht als erste Messung, jeder Kandidat wird in diesem Lauf gerechnet; die übernommenen Werte setzen nur die
Anfangskappe T_best = FRISCH_ABSTAND × kleinster übernommener Wert (Sicherheitsabstand gegen Lastunterschiede zwischen
den Läufen). So stammt jede erste Messung aus demselben Lauf, für alle Verfahren gleich.

**Paper-Stand zuerst** (`--paper-zuerst`, |S|=200-Lauf 18.12., `netz_sslp/KONZEPT_S200_UB.md` Abschnitt 7): Lehre aus
`netz_sslp/nacht/AUSWERTUNG_BAUFORM.md` Abschnitt 3 (dasselbe B&C lief im Orakel-Lauf etwa doppelt so lang wie im
Online-Lauf). Darum zählt keine Messung aus dem Online-Lauf: Zuerst wird für jedes Paar der Paper-Stand in diesem Lauf
gelöst (volles Limit 3.600 s), dann die übrigen Phasenenden. Kappe = dieser Paper-Wert (nicht gelöst: `kappe`); kein
Kandidat bekommt mehr als Kappe − Wirtszeit, die Kappe sinkt mit jedem besseren Stand. Orakel ≤ Paper gilt damit per
Bau; `paper` im Bericht ist der Paper-Wert dieses Laufs, `paper_online` der des Online-Laufs, `faktor` = B&C hier /
B&C online am Paper-Stand (gleiche Knoten, nur zur Einordnung der Messbedingungen).

B&C wie im Lauf (`lauf.bnc_rechnen`: 1 Thread, LP-Prüfung ≤ 1e-6, ohne Leiterregel), je Job ein Stand.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m gesamtzeit.orakel_staende alle gesamtzeit/laeufe/<O> [--s gesamtzeit/laeufe/<S>] [--arme a,b]
                                      [--instanzen a,b] [--pool 60] [--label orakel]
  python -m gesamtzeit.orakel_staende alle --fortsetzen gesamtzeit/laeufe/<lauf>
  python -m gesamtzeit.orakel_staende bericht gesamtzeit/laeufe/<lauf>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
sys.path.insert(0, str(SSLP))

from gesamtzeit.lauf import AUS, _jsonl, bnc_rechnen, cuts_ok, luecke, phasen, zeilenende  # noqa: E402
from gesamtzeit.switch_staende import ergebnisse as s_ergebnisse, zstern_quelle  # noqa: E402

BNC_MAX = 3600.0
MIN_LIMIT = 1.0
FRISCH_ABSTAND = 1.5


def _quelle_bnc(o: Path) -> list[dict]:
    return _jsonl(o / "bnc.jsonl") if (o / "bnc.jsonl").exists() else []


def kandidaten(quelle: Path, arm: str, n: str, zs: float, s_daten: dict | None, frisch: bool = False) -> list[dict]:
    """Phasenenden mit übernommenen ersten Messungen (`T1`, `herkunft`) oder zu rechnen; `frisch`: übernommene Werte
    nur als `T_bekannt` (Kappe), alle Kandidaten werden gerechnet."""
    from sslp_wirte.daten import laden
    o = quelle / arm / n
    erg = json.loads((o / "ergebnis.json").read_text(encoding="utf-8"))
    v = erg["verlauf"]
    bekannt: dict[int, tuple] = {}                         # Zeilenzahl → (T oder None = nicht besser, Herkunft)
    for r in _quelle_bnc(o):
        if r.get("uebersprungen"):
            continue
        bekannt[r["n"]] = (r["zeit"] + r["zeit_bnc"] if r.get("optimal") else None, "O")
    if s_daten is not None and (arm, n) in s_daten:
        for s in s_daten[arm, n]["staende"]:
            if s.get("quelle") or s.get("optimal") is None or any(str(z).startswith("L") for z in s["ziele"]):
                continue
            if s["n"] not in bekannt or bekannt[s["n"]][0] is None:
                bekannt[s["n"]] = (s["T"], "S")            # S zensiert: langsamer als T_cap ≥ Paper-Stand
    aus, gesehen = [], set()
    for k, q in enumerate(phasen(erg, arm, laden(n).S)):
        e = v[q["i"]]
        if e["n_cuts"] in gesehen:
            continue
        gesehen.add(e["n_cuts"])
        d = dict(n=e["n_cuts"], zeit=e["zeit"], lb=e["lb"], i=q["i"], phase=k + 1, luecke=luecke(zs, e["lb"]),
                 ziele=[f"P{k + 1}"])
        if e["n_cuts"] in bekannt:
            if frisch:
                d.update(T_bekannt=bekannt[e["n_cuts"]][0], herkunft_bekannt=bekannt[e["n_cuts"]][1])
            else:
                d.update(T1=bekannt[e["n_cuts"]][0], herkunft=bekannt[e["n_cuts"]][1])
        aus.append(d)
    return aus


def paper_T(quelle: Path, arm: str, n: str, kappe: float) -> tuple[float, int | None]:
    r = next((r for r in _quelle_bnc(quelle / arm / n) if "paper" in r["ziele"]), None)
    if r is None:
        return float("nan"), None
    return (r["zeit"] + r["zeit_bnc"] if r.get("optimal") else kappe), r.get("phase")


def job(ordner: Path, n_zeilen: int, limit: float, nach: bool) -> None:
    """Ein Stand (eigener Prozess); `nach` = Nachmessung des Orakel-Stands."""
    from sslp_wirte.daten import laden
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    st = dict(next(s for s in a["staende"] if s["n"] == n_zeilen), limit=limit)
    inst = laden(a["instanz"])
    with np.load(SSLP / a["quelle"] / "cuts.npz") as z:
        cuts = {k: z[k] for k in z.files}
    datei = ordner / (f"nach_{n_zeilen}.jsonl" if nach else f"bnc_{n_zeilen}.jsonl")
    bnc_rechnen(datei, inst, cuts, [st], limit, a["zs"], None, leiter=False)


def _T1(o: Path, s: dict) -> float | None:
    """Erste Messung eines Kandidaten: übernommen oder gerechnet; None = nicht besser / nicht gerechnet."""
    if "T1" in s:
        return s["T1"]
    r = _jsonl(o / f"bnc_{s['n']}.jsonl")
    return s["zeit"] + r[0]["zeit_bnc"] if r and r[0].get("optimal") else None


def _paper_n(quelle_o: Path) -> int | None:
    r = next((r for r in _quelle_bnc(quelle_o) if "paper" in r["ziele"]), None)
    return None if r is None else r["n"]


def _staende_aus(erg: dict, arm: str, S: int, zs: float) -> tuple[list[dict], int]:
    """Kandidaten (Phasenenden) eines Wirtslaufs ohne übernommene Messungen und der Paper-Stand (wie `lauf.staende`:
    erstes Feuern der Paper-Regel, RLS Frühabbruch-Kriterium, sonst Endstand); der Paper-Stand wird markiert und, wenn
    er kein Phasenende ist, angehängt."""
    from gesamtzeit.lauf import paper_index
    v, aus, gesehen = erg["verlauf"], [], set()
    for k, q in enumerate(phasen(erg, arm, S)):
        e = v[q["i"]]
        if e["n_cuts"] in gesehen:
            continue
        gesehen.add(e["n_cuts"])
        aus.append(dict(n=e["n_cuts"], zeit=e["zeit"], lb=e["lb"], i=q["i"], phase=k + 1, luecke=luecke(zs, e["lb"]),
                        ziele=[f"P{k + 1}"]))
    i = paper_index(erg, arm, S)
    i = len(v) - 1 if i is None else i
    pn = v[i]["n_cuts"]
    t = [s for s in aus if s["n"] == pn]
    if not t:
        t = [dict(n=pn, zeit=v[i]["zeit"], lb=v[i]["lb"], i=i, phase=len(aus) + 1, luecke=luecke(zs, v[i]["lb"]),
                  ziele=["paper"])]
        aus.append(t[0])
    t[0]["paper"] = True
    return aus, pn


def _nachlauf(lauf: Path, meta: dict, auftrag: dict, best: dict, eins, pool: int, env: dict, sperre, schreiben) -> dict:
    """Orakel mit Wirts-Nachlauf (`--nachlauf`, Nutzerentscheid 19.12.2026, `netz_sslp/KONZEPT_S200_UB.md` Abschnitt 7):
    1. Paper-Stand aus dem Online-Lauf zuerst lösen (volles Limit); 2. Wirt je Paar neu, ohne Stopp, aber nach der
    Wechselregel nur noch so lange, wie das B&C am Paper-Stand dauerte (ungelöst: bis zum Wirtslimit), denn danach kann
    kein späterer Stand die Paper-Gesamtzeit schlagen; 3. Kandidaten = alle Phasenenden des Nachlaufs (auch nach dem
    Paper-Stand), Wirtszeiten aus dem Nachlauf. Die Messung am Paper-Stand gilt weiter, wenn der Nachlauf dort dieselben
    Master-Zeilen hat (`gleich`); sonst wird sie beiseitegelegt (`vor_bnc_*`) und neu gerechnet."""
    from sslp_wirte.daten import laden
    quelle = SSLP / meta["quelle"]
    zeitlimit = json.loads((quelle / "meta.json").read_text(encoding="utf-8"))["zeitlimit"]
    reihe = [(arm, n) for n in meta["instanzen"] for arm in meta["arme"]]      # verschränkt je Instanz
    offen = [(arm, n) for arm, n in reihe if not auftrag[arm, n].get("nachlauf")]
    for k in reihe:
        best.setdefault(k, meta["kappe"])
    # 1. Paper-Stand aus dem Online-Lauf
    with ThreadPoolExecutor(max(pool, 1)) as ex:
        for f in [ex.submit(eins, arm, n, s["n"], s["zeit"], False, True) for arm, n in offen
                  for s in auftrag[arm, n]["staende"] if s.get("paper")]:
            f.result()

    # 2. Wirts-Nachlauf
    def wirt(arm: str, n: str) -> None:
        o = lauf / arm / n
        w = o / "wirt"
        if (w / "ergebnis.json").exists() and cuts_ok(w):
            return
        sp = next(s for s in auftrag[arm, n]["staende"] if s.get("paper"))
        r = _jsonl(o / f"bnc_{sp['n']}.jsonl")
        budget = float(r[0]["zeit_bnc"]) if r and r[0].get("optimal") else float(zeitlimit)
        qa = json.loads((quelle / arm / n / "auftrag.json").read_text(encoding="utf-8"))
        k = dict(qa["konfig"])
        k.pop("paper_stopp", None)
        k["nachlauf"] = budget
        if arm in ("cl", "cl_regel"):
            k["early"] = False
        qa.update(konfig=k, nachlauf_budget=budget)
        w.mkdir(exist_ok=True)
        (w / "auftrag.json").write_text(json.dumps(qa, indent=1), encoding="utf-8")
        t0 = time.time()
        with open(w / "stdout.log", "a", encoding="utf-8") as log:
            rc = subprocess.call([sys.executable, "-m", "gesamtzeit.lauf", "wurzel", str(w)], cwd=SSLP, stdout=log,
                                 stderr=subprocess.STDOUT, env=env)
        with sperre:
            meta["rueckgaben"][f"{arm}/{n}/wirt"] = rc
            meta.setdefault("jobzeiten", {})[f"{arm}/{n}/wirt"] = [t0, time.time()]
            schreiben()
        print(f"fertig Nachlauf {arm}/{n}: Rückgabe {rc}, Budget {budget:.0f} s", flush=True)

    with ThreadPoolExecutor(max(pool, 1)) as ex:
        for f in [ex.submit(wirt, arm, n) for arm, n in offen]:
            f.result()

    # 3. Kandidaten aus dem Nachlauf
    for arm, n in offen:
        o, a = lauf / arm / n, auftrag[arm, n]
        w = o / "wirt"
        if not ((w / "ergebnis.json").exists() and cuts_ok(w)):
            sys.exit(f"Nachlauf {arm}/{n} ohne Ergebnis (Rückgabe {meta['rueckgaben'].get(f'{arm}/{n}/wirt')})")
        erg = json.loads((w / "ergebnis.json").read_text(encoding="utf-8"))
        st, pn = _staende_aus(erg, arm, laden(n).S, a["zs"])
        alt = next(s["n"] for s in a["staende"] if s.get("paper"))
        gleich = alt == pn
        if gleich:
            with np.load(SSLP / a["quelle"] / "cuts.npz") as z1, np.load(w / "cuts.npz") as z2:
                gleich = all(np.array_equal(z1[x][:pn], z2[x][:pn]) for x in ("s", "art", "a", "b", "rhs"))
        if not gleich and (o / f"bnc_{alt}.jsonl").exists():
            os.replace(o / f"bnc_{alt}.jsonl", o / f"vor_bnc_{alt}.jsonl")
        neu = dict(a, quelle=w.relative_to(SSLP).as_posix(), staende=st, nachlauf=dict(
            budget=json.loads((w / "auftrag.json").read_text(encoding="utf-8"))["nachlauf_budget"], paper_n_online=alt,
            paper_n=pn, gleich=bool(gleich), regel_zeit=erg.get("regel_zeit"), wirt_ende=erg["zeit"],
            abbruch=erg.get("abbruch"), quelle_online=a["quelle"]))
        (o / "auftrag.json").write_text(json.dumps(neu, indent=1, default=float), encoding="utf-8")
        auftrag[arm, n] = neu
    with sperre:
        meta["nachlauf_gleich"] = sum(bool(auftrag[k]["nachlauf"]["gleich"]) for k in reihe)
        schreiben()
    return auftrag


def alle(quelle: Path | None, s_lauf: Path | None, arme: list[str] | None, instanzen: list[str] | None, pool: int,
         label: str, fortsetzen: Path | None, frisch: bool = False, paper_zuerst: bool = False,
         nachlauf: bool = False) -> Path:
    import gurobipy
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen.resolve()
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
        for f in list(lauf.glob("*/*/bnc_*.jsonl")) + list(lauf.glob("*/*/nach_*.jsonl")):
            zeilenende(f)
    else:
        quelle = quelle.resolve()
        qm = json.loads((quelle / "meta.json").read_text(encoding="utf-8"))
        arme = arme or qm["arme"]
        instanzen = instanzen or qm["instanzen"]
        fehlt = [f"{a}/{n}" for a in arme for n in instanzen if not cuts_ok(quelle / a / n)]
        if fehlt:
            sys.exit(f"cuts.npz fehlt für {len(fehlt)} Wirtsläufe, z. B. {fehlt[:3]}")
        s_daten = s_ergebnisse(s_lauf.resolve())[0] if s_lauf else None
        kappe = qm["zeitlimit"] + qm["bnc_limit"]
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv), art="orakel_staende",
                    quelle=quelle.relative_to(SSLP).as_posix(),
                    s_lauf=s_lauf.resolve().relative_to(SSLP).as_posix() if s_lauf else None, arme=arme,
                    instanzen=instanzen, kappe=kappe, bnc_max=BNC_MAX, pool=pool, rechner=platform.platform(),
                    gurobi=".".join(map(str, gurobipy.gurobi.version())), rueckgaben={}, frisch=frisch,
                    paper_zuerst=paper_zuerst, nachlauf=nachlauf)
        if paper_zuerst and (frisch or s_lauf):
            sys.exit("--paper-zuerst ersetzt --frisch und --s")
        if nachlauf and not paper_zuerst:
            sys.exit("--nachlauf braucht --paper-zuerst")
        for arm in arme:
            for n in instanzen:
                zs = zstern_quelle(quelle, arme, n)
                st = kandidaten(quelle, arm, n, zs, s_daten, frisch or paper_zuerst)
                if paper_zuerst:
                    pn = _paper_n(quelle / arm / n)
                    treffer = [s for s in st if s["n"] == pn]
                    if not treffer and pn is not None:      # Wirt endete vor der Regel („zeit“): Endstand
                        e = json.loads((quelle / arm / n / "ergebnis.json").read_text(encoding="utf-8"))["verlauf"]
                        i = next((i for i, x in enumerate(e) if x["n_cuts"] == pn), None)
                        if i is not None:
                            treffer = [dict(n=pn, zeit=e[i]["zeit"], lb=e[i]["lb"], i=i, phase=len(st) + 1,
                                            luecke=luecke(zs, e[i]["lb"]), ziele=["paper"])]
                            st.append(treffer[0])
                    if len(treffer) != 1:
                        sys.exit(f"{arm}/{n}: Paper-Stand {pn} ist kein Phasenende")
                    treffer[0]["paper"] = True
                    for s in st:                            # nichts aus dem Online-Lauf übernehmen
                        s.pop("T_bekannt", None), s.pop("herkunft_bekannt", None)
                o = lauf / arm / n
                o.mkdir(parents=True)
                (o / "auftrag.json").write_text(json.dumps(dict(
                    instanz=n, arm=arm, zs=zs, quelle=(quelle / arm / n).relative_to(SSLP).as_posix(), staende=st),
                    indent=1, default=float), encoding="utf-8")
    print(lauf, flush=True)
    sperre, halt = threading.Lock(), threading.Event()
    env = dict(os.environ, PYTHONUNBUFFERED="1")

    def schreiben():
        (lauf / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    schreiben()

    def lastprobe() -> None:
        while not halt.is_set():
            try:
                aus = subprocess.run([sys.executable, "-m", "gesamtzeit.lauf", "probe"], cwd=SSLP, env=env,
                                     capture_output=True, text=True, timeout=600)
                with open(lauf / "lastprobe.jsonl", "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(dict(t=time.time(), sekunden=float(aus.stdout.strip()))) + "\n")
            except Exception as e:
                print(f"Lastprobe: {e}", flush=True)
            halt.wait(300.0)

    threading.Thread(target=lastprobe, daemon=True).start()

    def eins(arm: str, n: str, nz: int, w: float, nach: bool = False, voll: bool = False) -> None:
        o = lauf / arm / n
        f = o / (f"nach_{nz}.jsonl" if nach else f"bnc_{nz}.jsonl")
        if f.exists() and _jsonl(f):
            return
        with sperre:
            lim = BNC_MAX if (nach or voll) else min(BNC_MAX, best[arm, n] - w)
        if lim < MIN_LIMIT:
            with sperre:
                meta.setdefault("nicht_gerechnet", {})[f"{arm}/{n}/{nz}"] = round(lim, 2)
            return
        t0 = time.time()
        with open(o / f"stdout_{'nach_' if nach else ''}{nz}.log", "a", encoding="utf-8") as log:
            rc = subprocess.call([sys.executable, "-m", "gesamtzeit.orakel_staende", "job", str(o), "--n", str(nz),
                                  "--limit", f"{lim:.3f}"] + (["--nach"] if nach else []),
                                 cwd=SSLP, stdout=log, stderr=subprocess.STDOUT, env=env)
        r = _jsonl(f)
        with sperre:
            schl = f"{arm}/{n}/{'nach_' if nach else ''}{nz}"
            meta["rueckgaben"][schl] = rc
            meta.setdefault("jobzeiten", {})[schl] = [t0, time.time()]
            if not nach and r and r[0].get("optimal"):
                best[arm, n] = min(best[arm, n], w + r[0]["zeit_bnc"])
            schreiben()
        print(f"fertig {schl}: Rückgabe {rc}, Limit {lim:.0f} s", flush=True)

    auftrag = {(arm, n): json.loads((lauf / arm / n / "auftrag.json").read_text(encoding="utf-8"))
               for arm in meta["arme"] for n in meta["instanzen"]}
    best: dict = {}
    jobs = []
    pz = bool(meta.get("paper_zuerst"))
    if meta.get("nachlauf"):
        auftrag = _nachlauf(lauf, meta, auftrag, best, eins, pool, env, sperre, schreiben)
    for (arm, n), a in auftrag.items():
        o = lauf / arm / n
        t = [(_T1(o, s), s) for s in a["staende"]]
        ok = [(x, s) for x, s in t if x is not None]
        b = min(ok, key=lambda q: q[0]) if ok else (meta["kappe"], None)
        kb = [(s["T_bekannt"], s) for s in a["staende"] if s.get("T_bekannt") is not None]
        if kb:                                              # frisch: übernommene Werte nur als Kappe mit Abstand
            x, s = min(kb, key=lambda q: q[0])
            if FRISCH_ABSTAND * x < b[0]:
                b = (FRISCH_ABSTAND * x, s if b[1] is None else b[1])
        best[arm, n] = b[0]
        bp = b[1]["phase"] if b[1] else 0
        if meta.get("paper_zuerst"):                         # Nachbarn des Paper-Stands zuerst
            bp = next(s["phase"] for s in a["staende"] if s.get("paper"))
        offen = [s for x, s in t if "T1" not in s and not (o / f"bnc_{s['n']}.jsonl").exists()]
        offen.sort(key=lambda s: abs(s["phase"] - bp))
        jobs += [(r, arm, n, s["n"], s["zeit"]) for r, s in enumerate(offen)]
    jobs.sort(key=lambda j: (j[0], j[2], j[1]))            # Rang zuerst, dann Instanz, Arm (verschränkt)


    if pz:
        # 1. Paper-Stand jedes Paars in diesem Lauf, volles Limit; sein Wert ist die Kappe für alle übrigen Kandidaten
        pj = [(n, arm, next(s for s in a["staende"] if s.get("paper"))) for (arm, n), a in auftrag.items()]
        pj.sort(key=lambda j: (j[0], j[1]))
        with ThreadPoolExecutor(max(pool, 1)) as ex:
            for f in [ex.submit(eins, arm, n, s["n"], s["zeit"], False, True) for n, arm, s in pj]:
                f.result()
        for n, arm, s in pj:
            x = _T1(lauf / arm / n, s)
            best[arm, n] = meta["kappe"] if x is None else x
        pn = {(arm, n): s["n"] for n, arm, s in pj}
        jobs = [j for j in jobs if j[3] != pn[j[1], j[2]]]
    meta["jobs"] = len(jobs)
    schreiben()
    print(f"{len(jobs)} Phasenenden offen (vor Kappung)", flush=True)
    with ThreadPoolExecutor(max(pool, 1)) as ex:
        for f in [ex.submit(eins, a, n, nz, w) for _, a, n, nz, w in jobs]:
            f.result()

    # Nachmessung des Orakel-Stands
    wahl = {}
    for (arm, n), a in auftrag.items():
        o = lauf / arm / n
        ok = [(x, s) for s in a["staende"] if (x := _T1(o, s)) is not None]
        if ok:
            x, s = min(ok, key=lambda q: q[0])
            wahl[f"{arm}/{n}"] = dict(n=s["n"], phase=s["phase"], T1=x)
    meta["wahl"] = wahl
    schreiben()
    nach = sorted(wahl.items(), key=lambda kv: (kv[0].split("/")[1], kv[0]))
    with ThreadPoolExecutor(max(pool, 1)) as ex:
        for f in [ex.submit(eins, k.split("/")[0], k.split("/")[1], w["n"],
                            next(s["zeit"] for s in auftrag[tuple(k.split("/"))]["staende"] if s["n"] == w["n"]),
                            True) for k, w in nach]:
            f.result()
    halt.set()
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    schreiben()
    print(bericht(lauf), flush=True)
    return lauf


# ---------------------------------------------------------------- Auswertung
def ergebnisse(lauf: Path) -> tuple[dict, dict]:
    """E[(arm, n)] = dict(T1, T2, phase, luecke, paper, paper_phase, gerechnet, nicht_besser, zensiert2)."""
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    quelle, kappe = SSLP / meta["quelle"], meta["kappe"]
    E = {}
    for arm in meta["arme"]:
        for n in meta["instanzen"]:
            o = lauf / arm / n
            a = json.loads((o / "auftrag.json").read_text(encoding="utf-8"))
            ok, gerechnet, nb = [], 0, 0
            for s in a["staende"]:
                x = _T1(o, s)
                if "T1" not in s and (o / f"bnc_{s['n']}.jsonl").exists():
                    gerechnet += 1
                    nb += x is None
                if x is not None:
                    ok.append((x, s))
            tp, pp = paper_T(quelle, arm, n, kappe)
            d = dict(paper=tp, paper_phase=pp, gerechnet=gerechnet, nicht_besser=nb, kandidaten=len(a["staende"]))
            if meta.get("paper_zuerst"):                    # Paper-Wert dieses Laufs; der des Online-Laufs nur daneben
                sp = next(s for s in a["staende"] if s.get("paper"))
                x = _T1(o, sp)
                r_or, r_on = _jsonl(o / f"bnc_{sp['n']}.jsonl"), next(
                    (r for r in _quelle_bnc(quelle / arm / n) if "paper" in r["ziele"]), None)
                fk = (r_or[0]["zeit_bnc"] / r_on["zeit_bnc"]) if (r_or and r_or[0].get("optimal") and r_on
                                                                 and r_on.get("optimal") and r_on["zeit_bnc"] > 0) else None
                d.update(paper=kappe if x is None else x, paper_online=tp, faktor=fk)
            if ok:
                x, s = min(ok, key=lambda q: q[0])
                r2 = _jsonl(o / f"nach_{s['n']}.jsonl")
                t2 = (s["zeit"] + (r2[0]["zeit_bnc"] if r2[0].get("optimal") else BNC_MAX)) if r2 else float("nan")
                d.update(T1=x, T2=t2, zensiert2=bool(r2) and not r2[0].get("optimal"), phase=s["phase"],
                         luecke=s["luecke"], wirt=s["zeit"], herkunft=s.get("herkunft", "neu"))
            else:
                d.update(T1=kappe, T2=kappe, zensiert2=True, phase=None, luecke=float("nan"), wirt=float("nan"),
                         herkunft="–")
            E[arm, n] = d
    return E, meta


def bericht(lauf: Path) -> str:
    from netz_sslp.nacht2 import _kurz, bootstrap, holm, sgm, vorzeichen_p, wilcoxon_p
    E, meta = ergebnisse(lauf)
    I, arme = meta["instanzen"], meta["arme"]
    lg = lambda v: np.log(np.asarray(v, float) + 10.0)  # noqa: E731
    T2 = {a: [E[a, n]["T2"] for n in I] for a in arme}
    T1 = {a: [E[a, n]["T1"] for n in I] for a in arme}
    P = {a: [E[a, n]["paper"] for n in I] for a in arme}
    fehlt2 = [f"{a}/{n}" for a in arme for n in I if np.isnan(E[a, n]["T2"])]
    zl = [f"# Orakel-Wechsel: `{lauf.name}`", "",
          f"Quelle `{meta['quelle']}`" + (f", dichte Stände `{meta['s_lauf']}`" if meta.get("s_lauf") else "")
          + f", Rechner {meta['rechner']}, Gurobi {meta['gurobi']}. Kandidaten: alle Phasenenden (Phase = |S| "
          "bearbeitete Szenarien, RLS eine Runde). Orakel = kleinste Gesamtzeit (Wirt + B&C) der ersten Messung; "
          "berichtet wird die **Nachmessung** desselben Stands (zweites, unabhängiges B&C). SGM mit Shift 10 s. "
          "Verfahren im Kopf von `gesamtzeit/orakel_staende.py`. Die Nachmessungen laufen gemeinsam am Ende, meist bei "
          "geringerer Last als die ersten Messungen; diese Verschiebung trifft alle Verfahren gleich. Aussagekräftig ist "
          "darum der Unterschied von 2./1. zwischen den Verfahren, nicht sein Absolutwert.", "",
          "## Prüfungen", "",
          f"- Rückgaben ≠ 0: {sum(1 for r in meta['rueckgaben'].values() if r != 0)} von {len(meta['rueckgaben'])}",
          f"- Nachmessung fehlt: {len(fehlt2)}" + (f" ({', '.join(fehlt2[:5])})" if fehlt2 else ""),
          f"- Nachmessung nicht gelöst (Limit {BNC_MAX:.0f} s): "
          f"{sum(E[a, n]['zensiert2'] for a in arme for n in I if not np.isnan(E[a, n]['T2']))}"]
    if meta.get("paper_zuerst"):
        nz = sum(E[a, n]["paper"] >= meta["kappe"] for a in arme for n in I)
        zl += [f"- **Paper-Stand zuerst:** Paper-Regel unten = Paper-Stand in diesem Lauf gelöst (nicht gelöst: {nz}); "
               "Orakel ≤ Paper per Bau. B&C hier / B&C im Online-Lauf am Paper-Stand (gleiche Knoten), Median je Arm: "
               + "; ".join(f"{_kurz(a)} {np.median(v):.2f}" for a in arme
                           if (v := [E[a, n]['faktor'] for n in I if E[a, n].get('faktor')]))]
    zl += ["", "## Orakel je Verfahren", "",
          "| Arm | Orakel (Nachmessung) | 1. Messung | 2./1. (SGM) | 2./1. je Instanz | Paper-Regel | Orakel / Paper "
          "| Phase Orakel / Paper (Median) | Lücke am Orakel-Stand (Median) | Kandidaten / gerechnet |",
          "|---|--:|--:|--:|---|--:|--:|---|--:|---|"]
    ok = [a for a in arme if not any(np.isnan(T2[a]))]
    for a in sorted(ok, key=lambda a: sgm(T2[a])):
        q = np.asarray(T2[a]) / np.asarray(T1[a])
        ph = [E[a, n]["phase"] for n in I if E[a, n]["phase"]]
        pp = [E[a, n]["paper_phase"] for n in I if E[a, n]["paper_phase"]]
        zl.append(f"| {_kurz(a)} | {sgm(T2[a]):.0f} | {sgm(T1[a]):.0f} | {(sgm(T2[a]) + 10) / (sgm(T1[a]) + 10):.3f} "
                  f"| {q.min():.2f}–{q.max():.2f} | {sgm(P[a]):.0f} | {(sgm(T2[a]) + 10) / (sgm(P[a]) + 10):.3f} | "
                  f"{np.median(ph):.0f} / {np.median(pp) if pp else float('nan'):.0f} | "
                  f"{np.nanmedian([E[a, n]['luecke'] for n in I]):.2f} % | "
                  f"{sum(E[a, n]['kandidaten'] for n in I)} / {sum(E[a, n]['gerechnet'] for n in I)} |")
    erg = dict(lauf=lauf.name, instanzen=I, arme={})
    if ok:
        bester = min(ok, key=lambda a: sgm(T2[a]))
        bezug = [a for a in ("cl", "lg") if a in ok]
        kand = [a for a in ok if a not in bezug]
        bester_k = min(kand, key=lambda a: sgm(T2[a])) if kand else bester
        p1 = {a: wilcoxon_p(lg(T2[a]) - lg(T2[bester_k]), "groesser") for a in kand if a != bester_k}
        ph = holm(p1)
        zl += ["", "## Vergleich mit Orakel-Wechsel (Nachmessung)", "",
               f"Bester Arm (kleinstes SGM): **{_kurz(bester_k)}**. Ausschluss: exakter Wilcoxon einseitig auf "
               "log(t + 10), Holm über die Arme, α = 0,05; Vorzeichentest und Bootstrap (95 %) dazu. RLS und Lbb sind "
               "Bezüge.", "",
               "| Arm | SGM (s) | / bester | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | p Vorzeichen "
               "| Status |", "|---|--:|--:|---|--:|--:|--:|---|"]
        for a in sorted(ok, key=lambda a: sgm(T2[a])):
            r = (sgm(T2[a]) + 10) / (sgm(T2[bester_k]) + 10)
            if a == bester_k:
                zl.append(f"| {_kurz(a)} | {sgm(T2[a]):.0f} | 1.000 | – | – | – | – | bester |")
                st = "bester"
            else:
                lo, hi = bootstrap(T2[a], T2[bester_k])
                d = lg(T2[a]) - lg(T2[bester_k])
                if a in bezug:
                    st = "Bezug"
                    pw = pv = float("nan")
                else:
                    st = "ausgeschlossen" if ph[a] < 0.05 else "Kandidat"
                    pw, pv = p1[a], vorzeichen_p(d, "groesser")
                zl.append(f"| {_kurz(a)} | {sgm(T2[a]):.0f} | {r:.3f} | [{lo:.2f}; {hi:.2f}] | {int((d < 0).sum())}/{len(I)} | "
                          + ("– | – | " if a in bezug else f"{pw:.3f} ({ph[a]:.3f}) | {pv:.3f} | ") + f"{st} |")
            erg["arme"][a] = dict(orakel=sgm(T2[a]), erste=sgm(T1[a]), paper=sgm(P[a]), status=st)
        if bezug:
            zl += ["", "Gegen die Bezüge, Paper-Regel und Orakel nebeneinander (SGM-Verhältnis Arm / Bezug, schneller, "
                   "Wilcoxon zweiseitig):", "",
                   "| Arm | / RLS Paper | / RLS Orakel | schneller (Orakel) | p | / Lbb Paper | / Lbb Orakel "
                   "| schneller (Orakel) | p |", "|---|--:|--:|--:|--:|--:|--:|--:|--:|"]
            for a in sorted(kand, key=lambda a: sgm(T2[a])):
                z = f"| {_kurz(a)} "
                for b in ("cl", "lg"):
                    if b not in bezug:
                        z += "| – | – | – | – "
                        continue
                    d = lg(T2[a]) - lg(T2[b])
                    z += (f"| {(sgm(P[a]) + 10) / (sgm(P[b]) + 10):.3f} | {(sgm(T2[a]) + 10) / (sgm(T2[b]) + 10):.3f} | "
                          f"{int((d < 0).sum())}/{len(I)} | {wilcoxon_p(d):.3f} ")
                    erg["arme"][a][f"zu_{b}"] = dict(paper=(sgm(P[a]) + 10) / (sgm(P[b]) + 10),
                                                     orakel=(sgm(T2[a]) + 10) / (sgm(T2[b]) + 10), p=wilcoxon_p(d))
                zl.append(z + "|")
    zl += ["", "## Je Instanz (Orakel-Stand: Phase, Wirt + B&C 1. → 2. Messung)", "",
           "| Instanz | " + " | ".join(_kurz(a) for a in arme) + " |", "|---|" + "--:|" * len(arme)]
    for n in I:
        zz = []
        for a in arme:
            e = E[a, n]
            zz.append("–" if e["phase"] is None else f"P{e['phase']}: {e['T1']:.0f} → {e['T2']:.0f}")
        zl.append(f"| {n} | " + " | ".join(zz) + " |")
    text = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS_ORAKEL.md").write_text(text, encoding="utf-8")
    (lauf / "ergebnis_orakel.json").write_text(json.dumps(erg, indent=1, default=float), encoding="utf-8")
    return text


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("alle")
    p.add_argument("quelle", nargs="?", type=Path)
    p.add_argument("--s", type=Path)
    p.add_argument("--arme")
    p.add_argument("--instanzen")
    p.add_argument("--pool", type=int, default=60)
    p.add_argument("--label", default="orakel")
    p.add_argument("--fortsetzen", type=Path)
    p.add_argument("--frisch", action="store_true", help="übernommene Messungen nur als Kappe (alle neu rechnen)")
    p.add_argument("--paper-zuerst", action="store_true",
                   help="Paper-Stand zuerst in diesem Lauf lösen, sein Wert ist die Kappe (|S|=200-Lauf)")
    p.add_argument("--nachlauf", action="store_true",
                   help="mit --paper-zuerst: Wirt je Paar neu, nach der Wechselregel noch B&C-Zeit am Paper-Stand weiter; "
                        "Kandidaten auch nach dem Paper-Stand (|S|=200-Lauf, 19.12.)")
    p = sub.add_parser("job")
    p.add_argument("ordner", type=Path)
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--limit", type=float, required=True)
    p.add_argument("--nach", action="store_true")
    p = sub.add_parser("bericht")
    p.add_argument("lauf", type=Path)
    a = ap.parse_args()
    if a.cmd == "alle":
        if a.fortsetzen is None and a.quelle is None:
            sys.exit("Quelle oder --fortsetzen angeben")
        alle(a.quelle, a.s, a.arme.split(",") if a.arme else None, a.instanzen.split(",") if a.instanzen else None,
             a.pool, a.label, a.fortsetzen, a.frisch, a.paper_zuerst, a.nachlauf)
    elif a.cmd == "job":
        job(a.ordner, a.n, a.limit, a.nach)
    else:
        print(bericht(a.lauf.resolve()))


if __name__ == "__main__":
    main()
