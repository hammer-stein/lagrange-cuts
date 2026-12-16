"""Nachtlauf Block S1 (15.12.2026, `netz_sslp/NACHTLAUF_PLAN.md`): Gewinn eines Wechsels Wurzel → B&C und Labels für
den Switch-Kopf, aus den Master-Zeilen (`cuts.npz`) vorhandener Wirtsläufe, ohne neue Wirtsläufe.

Stände je Wirtslauf (Funktion `staende` aus `gesamtzeit/lauf.py`, gleiche Stände zusammengefasst):
- Lücke zu z* ≤ 1,5 / 1,25 / 1 / 0,75 / 0,5 / 0,35 / 0,25 % (erster Stand des Verlaufs, „L…“);
- Abbruchregel KP 0,25 / 0,35 / 0,5 / 0,75 / 1 / 1,5 %;
- nur Stände mit Lücke ≤ 2 % (Kipppunktlauf 07.12.: ab 3 % wird der B&C in 1 h meist nicht fertig, bester Stand bei
  1–1,5 %).
z*: C&L-Wert; für gen-Instanzen das B&C-Optimum der Quelle (alle Arme gleich).

**Kappung statt Leiterregel:** Bezug ist T_ref = Gesamtzeit der Quelle bei KP 0,5 % (nicht gelöst: Wirtslimit +
B&C-Limit). Ein Stand mit Wirtszeit w bekommt das B&C-Limit min(3.600, T_ref − w + 60) s. Wird er darin nicht fertig,
kann er den Bezug nicht schlagen und gilt als „nicht besser“ (zensiert). Stände mit Limit < 5 s werden nicht gerechnet.
Stände, die die Quelle schon gerechnet hat (gleiche Zeilenzahl), werden übernommen. Damit laufen alle Stände parallel,
je Job ein Stand, B&C wie im Lauf (`lauf.bnc_rechnen`: 1 Thread, LP-Prüfung ≤ 1e-6).

Ergebnis (`ERGEBNIS.md`, `labels.json`): je Instanz Gesamtzeit je Stand, bester Stand, Gewinn bester Stand / KP 0,5 %
(SGM, Shift 10 s), beste feste Regel (KP oder Lücke) über alle Instanzen. Alles beschreibend.

Optionen des Pakets BNC (16.12.2026, `netz_sslp/PLAN_BNC_PUNKTE.md`), Vorgabe wie bisher:
- `--ziele`: eigene Standmenge (Zahlen = KP in %, „paper“ = Abbruchregel des C&L-Papers, `lauf.paper_index`, „L<g>“).
- `--t-ref-arme a,b,…`: gemeinsamer Bezug je Instanz T_cap = größtes T_ref dieser Arme (statt des eigenen T_ref); ein
  zensierter Stand ist dann langsamer als KP 0,5 % jedes dieser Arme. Arme außerhalb der Liste behalten ihr T_ref.
- `--diagnose L0.75,L1 --diagnose-arme … --diagnose-limit 1800`: Diagnose-Stände mit festem B&C-Limit (nicht an T_ref
  gebunden), nur für die genannten Arme; fällt ein Diagnose-Stand mit einem Regelstand zusammen, gilt das größere Limit.
- RLS veröffentlicht (Arm `cl`): T_ref ist sein Ende (C&L-Frühabbruch), nicht KP 0,5 %.

Nachtlauf 2 (16.12.2026, `netz_sslp/PLAN_NACHT2.md`): `--t-ref-ziel paper` (T_ref = Gesamtzeit am Paper-Stand der
Quelle, RLS am Ende); Ziele „u<g>k<k>“ für die Mischformen (KP g erst ab k Netz-2-Phasen nach der Übergabe, Phase der
Übergabe aus `vorschlag.json` der Quelle; Arme ohne Übergabe: wie KP g).

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m gesamtzeit.switch_staende alle gesamtzeit/laeufe/<quelle> --arme a[,b] [--pool 48] [--label s1_s200]
  python -m gesamtzeit.switch_staende alle --fortsetzen gesamtzeit/laeufe/<lauf>
  python -m gesamtzeit.switch_staende bericht gesamtzeit/laeufe/<lauf>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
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

from gesamtzeit.lauf import (AUS, SHIFT, _jsonl, bnc_rechnen, cuts_ok, gesamtzeit, staende,  # noqa: E402
                             uebergabe_phase, z_stern, zeilenende)

KP = [0.25, 0.35, 0.5, 0.75, 1.0, 1.5]
LUECKEN_S = [1.5, 1.25, 1.0, 0.75, 0.5, 0.35, 0.25]
ZIELE = KP + [f"L{g:g}" for g in LUECKEN_S]
MAX_LUECKE = float(os.environ.get("SWITCH_MAX_LUECKE", "2.0"))   # Umgebungsvariable nur für Rauchtests
BNC_MAX = 3600.0
ZUGABE = 60.0
T_REF_ZIEL: float | str = 0.5           # Bezugsstand von T_ref (Nachtlauf 2: „paper“)


def _sgm(w) -> float:
    w = np.asarray(list(w), float)
    return float(np.exp(np.mean(np.log(w + SHIFT))) - SHIFT)


def _quelle_staende(o: Path) -> list[dict]:
    return _jsonl(o / "bnc.jsonl") if (o / "bnc.jsonl").exists() else []


def zstern_quelle(quelle: Path, arme: list[str], n: str) -> float:
    zs = z_stern(n)
    if zs is not None:
        return zs
    w = [s["bnc_wert"] for a in arme for s in _quelle_staende(quelle / a / n) if s.get("optimal")]
    if not w:
        for a in [p.name for p in quelle.iterdir() if p.is_dir()]:
            w += [s["bnc_wert"] for s in _quelle_staende(quelle / a / n) if s.get("optimal")]
    if not w:                                              # z. B. Rauchtest: gelöste Stände anderer Läufe
        for f in AUS.glob(f"*/*/{n}/bnc.jsonl"):
            w += [s["bnc_wert"] for s in _jsonl(f) if s.get("optimal") and s.get("bnc_wert") is not None]
    if not w:
        raise RuntimeError(f"{n}: kein z* (kein gelöster Stand in der Quelle)")
    if (max(w) - min(w)) > 1e-6 * max(1.0, abs(w[0])):
        raise RuntimeError(f"{n}: B&C-Optima der Quelle uneinig ({min(w)} … {max(w)})")
    return float(np.median(w))


def t_ref_quelle(quelle: Path, arm: str, n: str, kappe: float) -> float:
    """Gesamtzeit der Quelle bei T_REF_ZIEL (Vorgabe KP 0,5 %; RLS veröffentlicht: an seinem Ende)."""
    o = quelle / arm / n
    ziel = "ende" if arm == "cl" and T_REF_ZIEL != "paper" else T_REF_ZIEL
    t_ref, status = gesamtzeit(dict(staende=_quelle_staende(o)), ziel, kappe)
    if status == "fehlt":
        raise RuntimeError(f"{arm}/{n}: Quelle ohne Bezugsstand")
    return t_ref


def plan(quelle: Path, arm: str, n: str, zs: float, kappe: float, ziele: list | None = None, t_bez: float | None = None,
         diagnose: list | None = None, diag_limit: float = 0.0) -> tuple[list[dict], float]:
    """Stände eines Wirtslaufs mit Limit oder übernommenem Ergebnis; T_ref = Gesamtzeit der Quelle bei KP 0,5 %.
    Limit min(BNC_MAX, t_bez − Wirtszeit + ZUGABE) mit t_bez = T_ref (Vorgabe) oder gemeinsamem T_cap; Diagnose-Stände
    mindestens diag_limit."""
    from sslp_wirte.daten import laden
    o = quelle / arm / n
    erg = json.loads((o / "ergebnis.json").read_text(encoding="utf-8"))
    inst = laden(n)
    diagnose = diagnose or []
    st = staende(erg, arm, inst.S, zs, list(ziele or ZIELE) + diagnose, uebergabe_phase(o))
    # übernommen werden nur Stände, die die Quelle gerechnet hat (nicht die nach der Leiterregel übersprungenen)
    alt = {s["n"]: s for s in _quelle_staende(o) if not s.get("uebersprungen")}
    t_ref = t_ref_quelle(quelle, arm, n, kappe)
    t_bez = t_ref if t_bez is None else t_bez
    aus = []
    for s in st:
        diag = any(z in diagnose for z in s["ziele"])
        if s["luecke"] > MAX_LUECKE + 1e-9 and not diag:
            continue
        d = dict(s, t_bez=t_bez)
        if s["n"] in alt:
            q = alt[s["n"]]
            d.update(quelle=True, optimal=bool(q.get("optimal")), zeit_bnc=q.get("zeit_bnc"),
                     limit=q.get("bnc_limit", None), bnc_knoten=q.get("bnc_knoten"))
        else:
            lim = min(BNC_MAX, t_bez - s["zeit"] + ZUGABE)
            if diag:
                lim = max(lim, diag_limit)
            d.update(quelle=False, limit=lim, rechnen=lim >= 5.0)
        aus.append(d)
    return aus, t_ref


def job(ordner: Path, n_zeilen: int) -> None:
    """Ein Stand (eigener Prozess)."""
    from sslp_wirte.daten import laden
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    st = next(s for s in a["staende"] if s["n"] == n_zeilen)
    inst = laden(a["instanz"])
    q = SSLP / a["quelle"]
    with np.load(q / "cuts.npz") as z:
        cuts = {k: z[k] for k in z.files}
    bnc_rechnen(ordner / f"bnc_{n_zeilen}.jsonl", inst, cuts, [st], float(st["limit"]), a["zs"], None)


def ziele_lesen(text: str | None) -> list | None:
    """„0.05,0.1,paper,L1,u0.25k2“ → [0.05, 0.1, "paper", "L1", "u0.25k2"]."""
    if not text:
        return None
    return [z if z == "paper" or z.startswith(("L", "u")) else float(z) for z in text.split(",")]


def alle(quelle: Path | None, arme: list[str] | None, instanzen: list[str] | None, pool: int, label: str,
         fortsetzen: Path | None, ziele: list | None = None, t_ref_arme: list[str] | None = None,
         diagnose: list | None = None, diagnose_arme: list[str] | None = None, diag_limit: float = 1800.0) -> Path:
    import gurobipy
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen.resolve()
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
        for f in lauf.glob("*/*/bnc_*.jsonl"):
            zeilenende(f)
    else:
        quelle = quelle.resolve()
        qm = json.loads((quelle / "meta.json").read_text(encoding="utf-8"))
        arme = arme or [qm["arme"][0]]
        instanzen = instanzen or qm["instanzen"]
        fehlt = [f"{a}/{n}" for a in arme for n in instanzen if not cuts_ok(quelle / a / n)]
        if fehlt:
            sys.exit(f"cuts.npz fehlt für {len(fehlt)} Wirtsläufe, z. B. {fehlt[:3]}")
        kappe = qm["zeitlimit"] + qm["bnc_limit"]
        ziele = ziele or ZIELE
        diagnose, diagnose_arme = diagnose or [], diagnose_arme or arme
        t_ref_arme = [a for a in (t_ref_arme or []) if a in arme]
        t_cap = {n: max(t_ref_quelle(quelle, a, n, kappe) for a in t_ref_arme) for n in instanzen} if t_ref_arme else {}
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv), art="switch_staende",
                    t_ref_ziel=T_REF_ZIEL,
                    quelle=str(quelle.relative_to(SSLP)), arme=arme, instanzen=instanzen, kappe=kappe, ziele=ziele,
                    t_ref_arme=t_ref_arme, t_cap=t_cap, diagnose=diagnose, diagnose_arme=diagnose_arme,
                    diagnose_limit=diag_limit,
                    max_luecke=MAX_LUECKE, bnc_max=BNC_MAX, zugabe=ZUGABE, pool=pool, rechner=platform.platform(),
                    gurobi=".".join(map(str, gurobipy.gurobi.version())), rueckgaben={})
        for arm in arme:
            for n in instanzen:
                zs = zstern_quelle(quelle, arme, n)
                dg = diagnose if arm in diagnose_arme else []
                st, t_ref = plan(quelle, arm, n, zs, kappe, ziele, t_cap.get(n) if arm in t_ref_arme else None, dg,
                                 diag_limit)
                o = lauf / arm / n
                o.mkdir(parents=True)
                (o / "auftrag.json").write_text(json.dumps(dict(
                    instanz=n, arm=arm, zs=zs, t_ref=t_ref, t_bez=t_cap.get(n, t_ref) if arm in t_ref_arme else t_ref,
                    quelle=str((quelle / arm / n).relative_to(SSLP)), staende=st), indent=1, default=float),
                    encoding="utf-8")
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

    def eins(arm: str, n: str, nz: int) -> None:
        o = lauf / arm / n
        f = o / f"bnc_{nz}.jsonl"
        if f.exists() and _jsonl(f):
            return
        t0 = time.time()
        with open(o / f"stdout_{nz}.log", "a", encoding="utf-8") as log:
            rc = subprocess.call([sys.executable, "-m", "gesamtzeit.switch_staende", "job", str(o), "--n", str(nz)],
                                 cwd=SSLP, stdout=log, stderr=subprocess.STDOUT, env=env)
        with sperre:
            meta["rueckgaben"][f"{arm}/{n}/{nz}"] = rc
            meta.setdefault("jobzeiten", {})[f"{arm}/{n}/{nz}"] = [t0, time.time()]
            schreiben()
            print(f"fertig {arm} {n} Stand {nz}: Rückgabe {rc}", flush=True)

    jobs = []
    for arm in meta["arme"]:
        for n in meta["instanzen"]:
            a = json.loads((lauf / arm / n / "auftrag.json").read_text(encoding="utf-8"))
            jobs += [(s["limit"], arm, n, s["n"]) for s in a["staende"] if s.get("rechnen")]
    jobs.sort(key=lambda j: -j[0])                         # längste Limits zuerst (kürzeste Gesamtdauer)
    meta["jobs"] = len(jobs)
    schreiben()
    print(f"{len(jobs)} Stände zu rechnen", flush=True)
    with ThreadPoolExecutor(max(pool, 1)) as ex:
        for f in [ex.submit(eins, a, n, nz) for _, a, n, nz in jobs]:
            f.result()
    halt.set()
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    schreiben()
    bericht(lauf)
    return lauf


# ---------------------------------------------------------------- Auswertung
def ergebnisse(lauf: Path) -> tuple[dict, dict]:
    """D[(arm, n)] = dict(t_ref, staende=[… mit T, zensiert]); meta."""
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    D = {}
    for arm in meta["arme"]:
        for n in meta["instanzen"]:
            o = lauf / arm / n
            a = json.loads((o / "auftrag.json").read_text(encoding="utf-8"))
            st = []
            for s in a["staende"]:
                d = dict(s)
                if not s["quelle"]:
                    r = _jsonl(o / f"bnc_{s['n']}.jsonl") if (o / f"bnc_{s['n']}.jsonl").exists() else []
                    if r:
                        d.update(optimal=bool(r[0]["optimal"]), zeit_bnc=r[0].get("zeit_bnc"),
                                 bnc_knoten=r[0].get("bnc_knoten"), bnc_wert=r[0].get("bnc_wert"))
                    elif s.get("rechnen"):
                        d.update(optimal=None)                      # noch nicht gerechnet
                    else:
                        d.update(optimal=False)                     # Limit < 5 s: kann den Bezug nicht schlagen
                d["T"] = s["zeit"] + d["zeit_bnc"] if d.get("optimal") else None
                d["zensiert"] = d.get("optimal") is False
                st.append(d)
            D[arm, n] = dict(t_ref=a["t_ref"], t_bez=a.get("t_bez", a["t_ref"]), zs=a["zs"], staende=st)
    return D, meta


def _ziel_T(e: dict, ziel, kappe: float) -> float:
    s = next((x for x in e["staende"] if ziel in x["ziele"]), None)
    if s is None:
        return float("nan")
    return s["T"] if s["T"] is not None else kappe


def bericht(lauf: Path) -> str:
    D, meta = ergebnisse(lauf)
    namen, kappe = meta["instanzen"], meta["kappe"]
    zl = [f"# Block S1: Gewinn des Wechsels Wurzel → B&C: `{lauf.name}`", "",
          f"Quelle `{meta['quelle']}`, Rechner {meta['rechner']}, Gurobi {meta['gurobi']}. Stände bis "
          f"{meta['max_luecke']:g} % Lücke, B&C-Limit min({meta['bnc_max']:.0f}, T_ref − Wirtszeit + {meta['zugabe']:.0f}) s; "
          f"T_ref = Gesamtzeit der Quelle bei KP 0,5 %. Nicht gelöst: {kappe:.0f} s. SGM mit Shift {SHIFT:.0f} s. "
          "Beschreibend. Verfahren im Kopf von `gesamtzeit/switch_staende.py`.", ""]
    labels = {}
    for arm in meta["arme"]:
        zl += [f"## {arm}", "", "| Instanz | T_ref (KP 0,5 %) | bester Stand | Lücke dort | Wirt + B&C | bester / T_ref |",
               "|---|--:|---|--:|--:|--:|"]
        best, ref = [], []
        for n in namen:
            e = D[arm, n]
            ok = [s for s in e["staende"] if s["T"] is not None]
            b = min(ok, key=lambda s: s["T"]) if ok else None
            tb = min(b["T"], e["t_ref"]) if b else e["t_ref"]
            best.append(tb)
            ref.append(e["t_ref"])
            zl.append(f"| {n} | {e['t_ref']:.0f} | " + (f"{', '.join(map(str, b['ziele']))} | {b['luecke']:.2f} % | "
                                                         f"{b['zeit']:.0f} + {b['zeit_bnc']:.0f} | {tb / e['t_ref']:.3f} |"
                                                         if b else "– | – | – | 1 |"))
            labels.setdefault(arm, {})[n] = dict(
                t_ref=e["t_ref"], zs=e["zs"],
                staende=[dict(n=s["n"], zeit=s["zeit"], lb=s["lb"], luecke=s["luecke"], ziele=s["ziele"], T=s["T"],
                              zensiert=s["zensiert"], quelle=s["quelle"]) for s in e["staende"]])
        zl += ["", f"**Gewinn des besten Standes:** SGM bester {_sgm(best):.0f} s gegen KP 0,5 % {_sgm(ref):.0f} s, "
                   f"Verhältnis {_sgm(best) / _sgm(ref):.3f}.", "",
               "Feste Regeln über alle Instanzen (SGM; fehlender Stand = Bezug KP 0,5 %):", "",
               "| Regel | SGM (s) | / KP 0,5 % | gelöst |", "|---|--:|--:|--:|"]
        for z in meta.get("ziele", ZIELE):
            T = []
            for n in namen:
                t = _ziel_T(D[arm, n], z, kappe)
                T.append(D[arm, n]["t_ref"] if math.isnan(t) else t)
            name = ("KP " + format(z, "g") + " %" if not isinstance(z, str) else
                    "Paper (C&L)" if z == "paper" else "Lücke ≤ " + z[1:] + " %")
            zl.append(f"| {name} | "
                      f"{_sgm(T):.0f} | {_sgm(T) / _sgm(ref):.3f} | {sum(t < kappe for t in T)}/{len(T)} |")
        zl.append("")
    rg = meta.get("rueckgaben", {})
    zl += ["## Prüfungen", "", f"- Rückgaben: {sum(v == 0 for v in rg.values())} von {len(rg)} mit 0 "
                               f"(geplant {meta.get('jobs', '?')})."]
    opt = [abs(s["bnc_wert"] - e["zs"]) / max(1.0, abs(e["zs"])) for e in D.values() for s in e["staende"]
           if s.get("optimal") and s.get("bnc_wert") is not None]
    if opt:
        zl.append(f"- B&C-Optimum gegen z*: größte relative Abweichung {max(opt):.1e} über {len(opt)} Stände.")
    text = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    (lauf / "labels.json").write_text(json.dumps(labels, indent=1, default=float), encoding="utf-8")
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "job", "bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--arme", default=None)
    ap.add_argument("--instanzen", default=None)
    ap.add_argument("--pool", type=int, default=48)
    ap.add_argument("--label", default="s1")
    ap.add_argument("--fortsetzen", type=Path, default=None)
    ap.add_argument("--ziele", default=None, help="Standmenge, z. B. 0.05,0.1,0.15,0.25,0.35,0.5,paper (Vorgabe: S1)")
    ap.add_argument("--t-ref-arme", default=None, help="gemeinsamer Bezug T_cap je Instanz über diese Arme")
    ap.add_argument("--diagnose", default=None, help="Diagnose-Stände mit festem Limit, z. B. L0.75,L1")
    ap.add_argument("--diagnose-arme", default=None)
    ap.add_argument("--diagnose-limit", type=float, default=1800.0)
    ap.add_argument("--t-ref-ziel", default="0.5", help="Bezugsstand von T_ref: KP in % oder „paper“")
    a = ap.parse_args()
    global T_REF_ZIEL
    T_REF_ZIEL = a.t_ref_ziel if a.t_ref_ziel == "paper" else float(a.t_ref_ziel)
    if a.was == "job":
        return job(a.lauf, a.n)
    if a.was == "bericht":
        print(bericht(a.lauf.resolve()))
        return
    liste = lambda x: x.split(",") if x else None
    lauf = alle(a.lauf, liste(a.arme), liste(a.instanzen), a.pool, a.label, a.fortsetzen, ziele_lesen(a.ziele),
                liste(a.t_ref_arme), ziele_lesen(a.diagnose), liste(a.diagnose_arme), a.diagnose_limit)
    print(f"Lauf fertig: {lauf}", flush=True)


if __name__ == "__main__":
    main()
