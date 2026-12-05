"""Erster Lauf von NLrb (Reihungsverfahren) mit Orakel (Protokoll `reihung/PROTOKOLL.md`), dazu Teil A von Schritt 4b.

13 Arme auf den 4 Testinstanzen (|S| = 50), alle Arme aller Instanzen gleichzeitig in einem Laufordner, 3.600 s
Wirtsuhr, Gurobi 10.0.3, 1 Thread je Wirt:
- Bezug: cl (RLS), lg (Lbb, β = 5 %), lg_sicher_v0.5_b0.2 (NLbb mit λ̄)
- neu (`reihung.wirt`): reih_zent_b<β>_s<σ> = Reihung + zentrierte Suche; zykl_zent_… = Ablation A1 (Lbb-Batches
  reihum + zentrierte Suche); reih_rls_… = Ablation A2 (Reihung + Lbb-Separation ohne Vorschlag)
- Schritt 4b Teil A (`mittel_cuts`, Nutzerentscheid 03.12.): lg_sicher_v0.5_b0.2_oa, _oa_s0.1, _oa_s0.3

Lauf |S| = 200 (Protokoll „Lauf |S| = 200“): `--instanzen s200` nimmt die 12 Instanzen mit |S| = 200 und die Arme
`ARME_200`, gestaffelt zu 4 Instanzen (`--gruppen`), NLrb-Arme bis 1 %. Wiederanlauf über den Orakel-Cache:
`alle --fortsetzen <lauf>` (README-Regel 04.12.2026).

Aufruf aus BDD3/SSLP (Umgebung .venv-g10):
  python -m reihung.lauf alle [--instanzen a,b | s200] [--arme …] [--zeit 3600] [--pool N] [--gruppen g] [--label reihung]
  python -m reihung.lauf alle --fortsetzen <lauf>
  python -m reihung.lauf bericht <lauf>        (auf dem Mac; braucht die C&L-Ergebnisdateien für z*)
Ausgabe: reihung/laeufe/<zeit>_<label>/<arm>/<instanz>/ (auftrag.json, ergebnis.json/.txt, stdout.log,
reihung.jsonl bzw. mittel.jsonl).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "laeufe"
TEST50 = ["sslp1_20_100_50", "sslp2_30_70_50", "sslp3_40_50_50", "sslp1_50_40_50"]
LBAR = "lg_sicher_v0.5_b0.2"
HAUPT = "reih_zent_b0.05_s0.1"
ARME_BEZUG = ["cl", "lg", LBAR]
ARME_NEU = ["reih_zent_b0.05_s0", HAUPT, "reih_zent_b0.1_s0.1", "reih_zent_b0.2_s0.1", "reih_zent_b0.05_s0.3",
            "zykl_zent_b0.05_s0.1", "reih_rls_b0.05_s0.1"]
ARME_4B = [f"{LBAR}_oa", f"{LBAR}_oa_s0.1", f"{LBAR}_oa_s0.3"]
ARME = ARME_BEZUG + ARME_NEU + ARME_4B
# Lauf |S| = 200 (Protokoll „Lauf |S| = 200“): alle 12 Instanzen von C&L, größere Standortzahl zuerst (dort ist Lbb
# am langsamsten bzw. bleibt stehen), je Instanz RLS, Lbb, Orakel, Hauptvariante und A1
S200 = [f"sslp{k}_{g}_200" for g in ("50_40", "40_50", "30_70", "20_100") for k in (1, 2, 3)]
ARME_200 = ["cl", "lg", "reih_zent_b0.05_s0", HAUPT, "zykl_zent_b0.05_s0.1"]
POOL_200, GRUPPEN_200, ZIEL_200 = 8, 4, 1.0
# Prozesse je Orakel-Arm und Instanz (nur Wandzeit, nicht Ergebnis); Festlegung nach der Mac-Kalibrierung, siehe
# PROTOKOLL.md „Ausführung“
POOL_NEU = {"sslp1_50_40_50": 3, "sslp3_40_50_50": 2, "sslp2_30_70_50": 2, "sslp1_20_100_50": 1}
POOL_4B = {"sslp1_50_40_50": 4, "sslp3_40_50_50": 2, "sslp2_30_70_50": 3, "sslp1_20_100_50": 1}
# Ende der neuen Arme (Nutzerentscheid 03.12.2026): Lücke zu z* ≤ 0,5 % oder 12 h Wandzeit; z* aus C&L `_BnC.txt`
# (wie im Bericht), hier fest, weil die WS08 diese Dateien nicht hat
Z_STERN = {"sslp1_20_100_50": -884.6199764480679, "sslp2_30_70_50": -552.6999844498932,
           "sslp3_40_50_50": -402.8199897638459, "sslp1_50_40_50": -286.7999939012026,
           "sslp1_20_100_200": -883.7599763842047, "sslp1_30_70_200": -594.3349840303214,
           "sslp1_40_50_200": -391.5549885607986, "sslp1_50_40_200": -289.5699915980004,
           "sslp2_20_100_200": -873.8049773880002, "sslp2_30_70_200": -565.6199877987835,
           "sslp2_40_50_200": -381.45998921480214, "sslp2_50_40_200": -286.57499146117135,
           "sslp3_20_100_200": -853.9849763078189, "sslp3_30_70_200": -570.9949846538591,
           "sslp3_40_50_200": -387.8049906801809, "sslp3_50_40_200": -308.3399930395655}
ZIEL_LUECKE, WAND_MAX = 0.5, 12 * 3600.0


def neu(arm: str) -> bool:
    return arm.split("_")[0] in ("reih", "zykl")


def konfig(arm: str, zeit: float) -> dict:
    """reih|zykl _ zent|rls _ b<β> _ s<σ>; alles andere wie `mittel_cuts.baseline.konfig`."""
    if not neu(arm):
        from mittel_cuts.baseline import konfig as k_mittel
        return k_mittel(arm, zeit)
    t = arm.split("_")
    if len(t) != 4 or t[1] not in ("zent", "rls") or t[2][0] != "b" or t[3][0] != "s" or (t[0], t[1]) == ("zykl", "rls"):
        raise ValueError(f"unbekannter Arm {arm}")
    return dict(zeitlimit=zeit, reihung=t[0] == "reih", suche="zentriert" if t[1] == "zent" else "rls",
                beta=float(t[2][1:]), orakel_sigma=float(t[3][1:]))


def orakel_arm(arm: str) -> bool:
    return neu(arm) or bool(konfig(arm, 1.0).get("orakel"))


def pool_von(arm: str, name: str, pool: int | None) -> int:
    if pool is not None:
        return pool
    if name.endswith("_200"):
        return POOL_200
    return (POOL_NEU if neu(arm) else POOL_4B).get(name, 2)


# ---------- Einzellauf und Start ----------

def einzellauf(ordner: Path) -> None:
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    if not neu(a["arm"]):
        from mittel_cuts.baseline import einzellauf as e_mittel
        return e_mittel(ordner)
    from reihung.orakel_r import OrakelR
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.daten import laden
    inst = laden(a["instanz"])
    k = KonfigR(**a["konfig"])
    t0 = time.time()
    orakel = OrakelR(inst.name, k.orakel_pool, k.orakel_budget, k.orakel_sigma,
                     cache=(ordner / "orakel_cache.jsonl") if a.get("cache") else None,
                     abbruch_nach=a.get("orakel_abbruch", 0))
    if orakel.alt:
        print(f"Wiederanlauf: {len(orakel.alt)} Orakelaufrufe im Cache", flush=True)
    try:
        erg = reihung_lag(inst, k, orakel, ausgabe=ordner / "ergebnis")
    finally:
        if a.get("cache"):
            print(f"Orakel-Cache: {orakel.treffer} Treffer, {orakel.abweichungen} Abweichungen, "
                  f"{orakel.neu} neu gerechnet", flush=True)
        orakel.schliessen()
    print(f"fertig: LB {erg['lb']}, Iterationen {erg['runden']}, Abbruch {erg['abbruch']}, Zeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)


def _beiseite(job: Path) -> None:
    """Vor dem Fortsetzen: Ausgaben des abgebrochenen Versuchs nach `abgebrochen_<n>/` verschieben (nicht löschen).
    Auftrag, Orakel-Cache und stdout.log (wird fortgeschrieben) bleiben liegen."""
    alt = [f for f in job.iterdir() if f.is_file() and f.name not in ("auftrag.json", "orakel_cache.jsonl", "stdout.log")]
    if alt:
        n = 1 + sum(1 for d in job.iterdir() if d.is_dir() and d.name.startswith("abgebrochen_"))
        ziel = job / f"abgebrochen_{n}"
        ziel.mkdir()
        for f in alt:
            os.replace(f, ziel / f.name)


def alle(instanzen: list[str], arme: list[str], zeit: float, label: str, pool: int | None = None,
         wand: float = WAND_MAX, ziel: float = ZIEL_LUECKE, gruppen: int | None = None,
         fortsetzen: Path | None = None, orakel_abbruch: int = 0) -> Path:
    """Startet alle Arme × Instanzen. Ohne `gruppen` alle gleichzeitig; mit `gruppen` = g laufen höchstens g Instanzen
    gleichzeitig, je Instanz alle Arme zusammen (gleiche Last für die verglichenen Arme), die nächste Instanz startet,
    sobald eine fertig ist (Reihenfolge wie `instanzen`).

    Wiederanlauf (README-Regel 04.12.2026): Orakel-Arme schreiben jeden Orakelaufruf sofort in `orakel_cache.jsonl`,
    Lbb-Arme dokumentieren laufend (`verlauf.jsonl`), NLrb-Arme ohnehin; Rückgaben stehen fortlaufend in `meta.json`.
    `fortsetzen` = bestehender Laufordner: fertige Jobs (mit `ergebnis.json`) bleiben, die übrigen rechnen von vorn,
    das Orakel antwortet aus dem Cache (gleicher Pfad, nur die Wirtszeit geht verloren); Ausgaben des abgebrochenen
    Versuchs wandern nach `abgebrochen_<n>/`. `orakel_abbruch` (nur Rauchtest): Orakel-Arme brechen nach so vielen neu
    gerechneten Orakelaufrufen ab; beim Fortsetzen wird der Schalter wieder auf 0 gesetzt."""
    import threading
    import gurobipy
    from reihung.wirt import KonfigR
    from sslp_wirte.cl import KonfigCL
    from sslp_wirte.lg import KonfigLG
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        instanzen, arme, gruppen = meta["instanzen"], meta["arme"], meta.get("gruppen")
        jobs = [lauf / arm / name for name in instanzen for arm in arme
                if not (lauf / arm / name / "ergebnis.json").exists()]
        for j in jobs:
            af = json.loads((j / "auftrag.json").read_text(encoding="utf-8"))
            if af.get("orakel_abbruch"):
                af["orakel_abbruch"] = 0
                (j / "auftrag.json").write_text(json.dumps(af, indent=1), encoding="utf-8")
            _beiseite(j)
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
    else:
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        jobs, pools = [], {}
        for name in instanzen:
            for arm in arme:
                job = lauf / arm / name
                job.mkdir(parents=True)
                kf = konfig(arm, zeit)
                af = {"instanz": name, "arm": arm, "konfig": kf}
                if neu(arm):
                    kf.update(z_stern=Z_STERN.get(name), ziel_luecke=ziel, wand_max=wand)
                elif arm != "cl":
                    kf["laufend"] = True                  # Lbb-Wirt: verlauf.jsonl je Iteration
                if orakel_arm(arm):
                    kf["orakel_pool"] = pools[f"{arm}/{name}"] = pool_von(arm, name, pool)
                    af.update(cache=True, orakel_abbruch=orakel_abbruch)
                (job / "auftrag.json").write_text(json.dumps(af, indent=1), encoding="utf-8")
                jobs.append(job)

        def verfahren(a: str) -> str:
            kf = konfig(a, zeit)
            return (KonfigR(**kf) if neu(a) else KonfigCL(**kf) if a == "cl" else KonfigLG(**kf)).name()

        meta = {"start": jetzt.isoformat(timespec="seconds"), "befehl": " ".join(sys.argv), "instanzen": instanzen,
                "arme": arme, "zeitlimit": zeit, "pools": pools, "gruppen": gruppen,
                "ende_neu": {"ziel_luecke": ziel, "wand_max": wand}, "wiederanlauf": "orakel_cache",
                "verfahren": {a: verfahren(a) for a in arme},
                "python": platform.python_version(), "numpy": np.__version__,
                "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
                "rechner": {"system": platform.platform(), "cpu": platform.processor() or platform.machine(),
                            "kerne_logisch": os.cpu_count()}}
    meta.setdefault("rueckgaben", {})
    sperre = threading.Lock()

    def meta_schreiben() -> None:
        tmp = lauf / "meta.json.tmp"
        tmp.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, lauf / "meta.json")

    meta_schreiben()
    print(f"Lauf: {lauf} ({len(jobs)} Läufe, {'alle gleichzeitig' if not gruppen else f'{gruppen} Instanzen gleichzeitig'})",
          flush=True)

    def ausfuehren(job: Path) -> int:
        with open(job / "stdout.log", "a" if fortsetzen is not None else "w", encoding="utf-8") as log:
            if fortsetzen is not None:
                log.write(f"\n=== Fortsetzung {jetzt.isoformat(timespec='seconds')} ===\n")
                log.flush()
            r = subprocess.run([sys.executable, "-u", "-m", "reihung.lauf", "_einzel", str(job)], cwd=SSLP,
                               stdout=log, stderr=subprocess.STDOUT,
                               env=os.environ | {"PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"})
        print(f"[{dt.datetime.now():%H:%M:%S}] {job.parent.name}/{job.name}: Rückgabe {r.returncode}", flush=True)
        with sperre:                         # Rückgaben fortlaufend in meta.json (Regel 04.12.2026)
            meta["rueckgaben"][f"{job.parent.name}/{job.name}"] = r.returncode
            meta_schreiben()
        return r.returncode

    def instanz(name: str) -> list[int]:
        js = [j for j in jobs if j.name == name]
        print(f"[{dt.datetime.now():%H:%M:%S}] Start {name} ({len(js)} Arme)", flush=True)
        with ThreadPoolExecutor(len(js)) as ex:
            return list(ex.map(ausfuehren, js))

    codes = []
    if jobs:
        if gruppen:
            offen = [n for n in instanzen if any(j.name == n for j in jobs)]
            with ThreadPoolExecutor(gruppen) as ex:
                codes = [c for cs in ex.map(instanz, offen) for c in cs]
        else:
            with ThreadPoolExecutor(len(jobs)) as ex:
                codes = list(ex.map(ausfuehren, jobs))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    meta_schreiben()
    if any(codes):
        raise SystemExit(f"Läufe mit Fehler: {[c for c in codes if c]}")
    return lauf


# ---------- Bericht ----------

def _reihung_zeilen(lauf: Path, arm: str, name: str) -> tuple[list, list, list]:
    p = lauf / arm / name / "reihung.jsonl"
    if not p.exists():
        return [], [], []
    js = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]
    return ([r for j in js for r in j["zeilen"]], [r for j in js for r in j["orakel"]],
            [j["it"] for j in js if j["auffrischung"]])


def _abdeckung(lauf: Path, arm: str, name: str, verlauf: list, beta: float) -> dict | None:
    """Abdeckung der Szenarien: Die Reihung wählt je Iteration neu, die LP-Phase (Benders-Nachziehen, Lbb [L3]) kommt
    aber wie bei Lbb nach τ = ⌈|S|/κ⌉ bearbeiteten Batches. Gezählt wird, wie viele verschiedene Szenarien zwischen zwei
    LP-Phasen bearbeitet wurden (Lbb: immer |S|) und wie lange ein Szenario höchstens auf die nächste Bearbeitung wartet
    (Iterationen, offene Wartezeit bis zum Ende eingeschlossen; Lbb: τ)."""
    p = lauf / arm / name / "reihung.jsonl"
    if not p.exists():
        return None
    js = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]
    S = int(name.split("_")[-1])
    kappa = max(1, math.floor(beta * S + 1e-9))
    tau = math.ceil(S / kappa)
    batches = {w["runde"]: w["batches"] for w in verlauf}
    letzte, warte, phasen, aktuell, seit = {}, 0, [], set(), 0
    for j in js:
        it = j["it"]
        for r in j["zeilen"]:
            s = r[0]
            warte = max(warte, it - letzte.get(s, 0))         # erste Bearbeitung zählt ab Iteration 0
            letzte[s] = it
            aktuell.add(s)
        seit += batches.get(it, 0)
        if seit >= tau:
            phasen.append(len(aktuell))
            aktuell, seit = set(), 0
    ende = js[-1]["it"] if js else 0                          # offene Wartezeiten bis zum Ende zählen mit
    warte = max([warte] + [ende - letzte.get(s, 0) for s in range(S)])
    return dict(S=S, tau=tau, nie=S - len(letzte), warte=warte, phasen=phasen)


def bericht(lauf: Path, ziel: Path | None = None) -> str:
    from mittel_cuts.baseline import SCHWELLE, SHIFT, _f, kennzahlen, sgm
    from sslp_wirte.auswertung import PAPER, lesen
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    T, arme, namen = meta["zeitlimit"], meta["arme"], meta["instanzen"]
    # Teilbericht: nur Arme, die auf allen Instanzen fertig sind (z. B. nach Abbruch, Lauf 03./04.12.)
    fehlen = [a for a in arme if not all((lauf / a / n / "ergebnis.json").exists() for n in namen)]
    arme = [a for a in arme if a not in fehlen]
    d = {n: {a: kennzahlen(lauf, a, n, lesen(PAPER / f"{n}_BnC.txt")[1], T) for a in arme} for n in namen}

    def vergleich(a: str, b: str) -> dict:
        q = sgm([d[n][a]["t1_wert"] for n in namen]) / sgm([d[n][b]["t1_wert"] for n in namen])
        einzel = [(d[n][a]["t1_wert"] + SHIFT) / (d[n][b]["t1_wert"] + SHIFT) for n in namen]
        return dict(q=q, mx=max(einzel), ueber=sum(e > 1.25 for e in einzel),
                    schnell=sum(d[n][a]["t1_wert"] < d[n][b]["t1_wert"] for n in namen),
                    langsam=sum(d[n][a]["t1_wert"] > d[n][b]["t1_wert"] for n in namen),
                    einzel=", ".join(f"{e:.2f}" for e in einzel))

    da = lambda a: a in arme
    zl = meta.get("ende_neu", {}).get("ziel_luecke", ZIEL_LUECKE)
    last = (" Anfangs war die WS08 überbelegt (Nutzerentscheid), frühe Arme (cl, lg, λ̄) messen also unter höherer "
            "Last als spät endende." if f"{LBAR}_oa" in meta["arme"] else "")
    md = [f"# NLrb (Reihungsverfahren) mit Orakel: Ergebnis `{lauf.name}`", "",
          f"Lauf `{lauf.name}`, Rechner {meta['rechner']['system']}, Gurobi {meta['gurobi']}, Zeitlimit {T:.0f} s "
          f"(Wirtsuhr, Orakel bei angehaltener Uhr), {len(namen)} Instanzen × {len(arme)} Arme, alle gleichzeitig. "
          f"Lücke in % zu z* (C&L `_BnC.txt`). Hauptgröße: Zeit bis {SCHWELLE:g} % Lücke, nicht erreicht = {T:.0f} s, "
          f"SGM mit Shift {SHIFT:g} s. Einzelverhältnis = (t_a + {SHIFT:g}) / (t_b + {SHIFT:g}). Regeln aus "
          "`reihung/PROTOKOLL.md` bzw. `mittel_cuts/PROTOKOLL.md` (Schritt 4b). Neue Arme enden zusätzlich bei "
          f"Lücke ≤ {zl:g} % („ziel“) oder nach {meta.get('ende_neu', {}).get('wand_max', WAND_MAX) / 3600:.1f} h "
          "Wandzeit („wand“); Endlücke und Lücke bei 3.600 s sind für sie daher nicht mit den übrigen Armen "
          f"vergleichbar. Alle Arme liefen gleichzeitig.{last}", "",
          "Verfahren: " + "; ".join(f"{a} = `{meta['verfahren'][a]}`" for a in arme), ""]
    if fehlen:
        md += [f"**Teilbericht:** noch nicht auf allen Instanzen fertig und hier weggelassen: {', '.join(fehlen)}.", ""]
    md += ["## Vorab-Regeln", ""]
    zeile = lambda a, b, v, urteil: (f"| {a} | {b} | {v['q']:.3f} | {v['mx']:.2f} | {v['ueber']} | "
                                     f"{v['schnell']} / {v['langsam']} | {urteil} |")
    kopf = ["| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | "
            "Urteil |", "|---|---|--:|--:|--:|--:|---|"]
    regeln = []
    if da(HAUPT) and da("lg"):
        v = vergleich(HAUPT, "lg")
        ok = v["q"] <= 0.75 and v["schnell"] >= math.ceil(0.75 * len(namen)) and v["ueber"] == 0
        regeln.append(zeile(HAUPT, "lg", v, f"G1 {'**erfüllt**' if ok else 'nicht erfüllt'}"))
    if da("reih_zent_b0.05_s0") and da("lg"):
        v = vergleich("reih_zent_b0.05_s0", "lg")
        regeln.append(zeile("reih_zent_b0.05_s0", "lg", v,
                            "σ = 0 trägt" if v["q"] <= 0.75 else "**Abbruchsignal** (σ = 0 nicht klar besser)"))
    for a in ("reih_zent_b0.1_s0.1", "reih_zent_b0.2_s0.1"):
        if da(a) and da(HAUPT):
            v = vergleich(a, HAUPT)
            regeln.append(zeile(a, HAUPT, v, f"Batch: {'**wechseln**' if v['q'] <= 0.90 else 'β = 5 % bleibt'}"))
    for a, baustein in (("zykl_zent_b0.05_s0.1", "Reihung"), ("reih_rls_b0.05_s0.1", "zentrierte Suche")):
        if da(a) and da(HAUPT):
            v = vergleich(a, HAUPT)
            regeln.append(zeile(a, HAUPT, v, f"{baustein} {'**begründet**' if v['q'] >= 1.10 else 'nicht begründet'}"))
    if da(f"{LBAR}_oa") and da(LBAR):
        v = vergleich(f"{LBAR}_oa", LBAR)
        ok = v["q"] <= 0.90 and v["ueber"] == 0
        regeln.append(zeile(f"{LBAR}_oa", LBAR, v, f"O1 (4b, Zwischenstand 4 Instanzen) "
                                                   f"{'**erfüllt**' if ok else 'nicht erfüllt'}"))
    if da(f"{LBAR}_oa_s0.1") and da(LBAR):
        v = vergleich(f"{LBAR}_oa_s0.1", LBAR)
        ok = v["q"] <= 0.90 and v["schnell"] >= 3
        regeln.append(zeile(f"{LBAR}_oa_s0.1", LBAR, v, f"S1 (4b) {'**erfüllt**' if ok else 'nicht erfüllt'}"))
    md += kopf + regeln
    md += ["", "Regeln: **G1** Hauptarm gegen lg: SGM ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25. "
           "**σ = 0**: SGM ≤ 0,75 gegen lg, sonst Abbruchsignal. **Batch**: Wechsel von β = 5 % nur bei SGM ≤ 0,90 gegen "
           "den Hauptarm. **Ablation**: Baustein begründet, wenn sein Wegfall das SGM um mindestens 10 % "
           "verschlechtert (≥ 1,10). **O1/S1** wie Schritt 4b (gegen den λ̄-Arm).", ""]

    md += ["## Alle Arme gegen lg (beschreibend)", ""] + kopf
    for a in arme:
        if a != "lg" and da("lg"):
            md.append(zeile(a, "lg", vergleich(a, "lg"), "–"))
    if da("reih_zent_b0.05_s0.3") and da(HAUPT):
        md += ["", "**σ = 0,3 gegen den Hauptarm (σ = 0,1; beschreibend):**", ""] + kopf
        md.append(zeile("reih_zent_b0.05_s0.3", HAUPT, vergleich("reih_zent_b0.05_s0.3", HAUPT), "–"))
    paare = [(f"reih_zent_b0.05_s{s}", f"{LBAR}_oa" + ("" if s == "0" else f"_s{s}")) for s in ("0", "0.1", "0.3")]
    paare = [(a, b) for a, b in paare if da(a) and da(b)]
    if paare:
        md += ["", "**Neues Verfahren gegen NLbb mit Orakel für alle (gleiche Störung, beschreibend):**", ""] + kopf
        md += [zeile(a, b, vergleich(a, b), "–") for a, b in paare]

    md += ["", "## Zusammenfassung je Arm", "",
           "| Arm | Zeit bis 1 % (SGM, s) | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | "
           "MILPs bis 1 % (Median) | Abbrüche |", "|---|--:|--:|--:|---|--:|---|"]
    for a in arme:
        lt = lambda t: statistics.fmean(d[n][a]["luecke_t"][t] for n in namen if d[n][a]["luecke_t"][t] is not None)
        m1 = [d[n][a]["milps_1"] for n in namen if d[n][a]["milps_1"] is not None]
        ab = {}
        for n in namen:
            ab[d[n][a]["abbruch"]] = ab.get(d[n][a]["abbruch"], 0) + 1
        md.append(f"| {a} | {sgm([d[n][a]['t1_wert'] for n in namen]):.0f} | "
                  f"{sum(d[n][a]['t1'] is not None for n in namen)}/{len(namen)} | "
                  f"{statistics.fmean(d[n][a]['luecke_ende'] for n in namen):.2f} % | "
                  f"{' / '.join(_f(lt(t), 1) for t in (600, 1800, 3600))} | "
                  f"{_f(statistics.median(m1) if m1 else None, 0)} | "
                  f"{', '.join(f'{g} {c}' for g, c in sorted(ab.items()))} |")

    def tabelle(titel: str, wert) -> None:
        md.extend(["", f"## {titel}", "", "| Arm | " + " | ".join(namen) + " |", "|---|" + "--:|" * len(namen)])
        md.extend(f"| {a} | " + " | ".join(wert(d[n][a]) for n in namen) + " |" for a in arme)

    def t05(k) -> str:
        w = next((w for w in k["e"]["verlauf"] if 100 * (k["z"] - w["lb"]) / abs(k["z"]) <= zl), None)
        return _f(w["zeit"], 0) if w else "–"

    tabelle("Zeit bis 1 % (s)", lambda k: _f(k["t1"], 0))
    if zl < 1:
        tabelle(f"Zeit bis {zl:g} % (s; neue Arme enden dort, Endlücken daher nicht vergleichbar)", t05)
    tabelle("MILPs bis 1 %", lambda k: str(k["milps_1"]) if k["milps_1"] else "–")
    tabelle("Iterationen / Abbruch / Ende (s) / Endlücke (%)",
            lambda k: f"{k['runden']} / {k['abbruch']} / {k['zeit_ende']:.0f} / {_f(k['luecke_ende'])}")

    neue = [a for a in arme if neu(a)]
    if neue:
        md += ["", "## Neue Arme: Separation und Reihung (Summe über Instanzen)", "",
               "Separationen = Szenarien mit Suche (A2: nach RstrMIP-Ausschluss); Cut-Anteil; Anteil der Cuts aus dem "
               "obersten Batch der Iteration; MILPs je Separation (Mittel); s je MILP; Verletzung des Cuts / Vorhersage "
               "beim frischen λ' (Median, nur zentrierte Suche); Iterationen mit Erneuerung der Reihung.", "",
               "| Arm | Separationen | Cut-Anteil | Cuts aus Batch 1 | MILPs je Sep. | s je MILP | Cut / ĥ(λ') | "
               "Erneuerungen |", "|---|--:|--:|--:|--:|--:|--:|--:|"]
        for a in neue:
            Z, auffr = [], 0
            for n in namen:
                zz, _, af = _reihung_zeilen(lauf, a, n)
                Z += zz
                auffr += len(af)
            sep = [r for r in Z if r[6] != "rstr"]
            cuts = [r for r in sep if r[9]]
            quot = [r[8] / r[3] for r in cuts if r[3] and r[3] > 1e-9 and r[8] is not None]
            milps = sum(r[5] for r in sep)
            t_u = sum(d[n][a]["zeiten"]["unter"] for n in namen)
            md.append(f"| {a} | {len(sep)} | {len(cuts) / max(len(sep), 1):.0%} | "
                      f"{sum(r[1] == 0 for r in cuts) / max(len(cuts), 1):.0%} | {milps / max(len(sep), 1):.2f} | "
                      f"{_f(t_u / milps if milps else None, 3)} | {_f(float(np.median(quot)) if quot else None)} | "
                      f"{auffr} |")
        md += ["", "## Neue Arme: Abdeckung der Szenarien", "",
               "Je Instanz: Szenarien nie bearbeitet / längste Wartezeit eines Szenarios auf die nächste Bearbeitung "
               "(Iterationen) / verschiedene Szenarien je LP-Phase (Median, Minimum) von |S|. Die LP-Phase kommt wie "
               "bei Lbb nach τ = ⌈|S|/κ⌉ bearbeiteten Batches; mit festen Batches reihum (Lbb, A1) ist jede LP-Phase "
               "voll abgedeckt und die Wartezeit höchstens τ. Gezählt sind alle bearbeiteten Szenarien (A2: auch nach "
               "RstrMIP-Ausschluss); Lauf bis zum Ende des Arms.", "",
               "| Arm | τ | " + " | ".join(namen) + " |", "|---|--:|" + "---|" * len(namen)]
        for a in neue:
            ab = [_abdeckung(lauf, a, n, d[n][a]["e"]["verlauf"], konfig(a, T)["beta"]) for n in namen]
            zelle = lambda x: ("–" if x is None else f"{x['nie']} / {x['warte']} / "
                               + (f"{statistics.median(x['phasen']):.0f}, {min(x['phasen'])} von {x['S']}"
                                  if x["phasen"] else f"– von {x['S']}"))
            taus = sorted({x["tau"] for x in ab if x})
            md.append(f"| {a} | {', '.join(map(str, taus))} | " + " | ".join(zelle(x) for x in ab) + " |")
        md += ["", "## Orakel der neuen Arme (Summe über Instanzen)", "",
               "| Arm | Suchen | ohne λ* | s je Suche (Mittel / Median / Max) | MILPs je Suche (Median) | "
               "Orakelzeit (h) | Wandzeit (h) |", "|---|--:|--:|--:|--:|--:|--:|"]
        for a in neue:
            R = [r for n in namen for r in _reihung_zeilen(lauf, a, n)[1]]
            if not R:
                continue
            zt = [r[4] for r in R]
            md.append(f"| {a} | {len(R)} | {sum(1 - r[1] for r in R)} | {statistics.fmean(zt):.1f} / "
                      f"{np.median(zt):.1f} / {max(zt):.0f} | {np.median([r[3] for r in R]):.0f} | "
                      f"{sum(d[n][a]['e']['verlauf'][-1].get('orakel', 0.0) for n in namen) / 3600:.2f} | "
                      f"{sum(d[n][a]['e'].get('wandzeit') or 0 for n in namen) / 3600:.2f} |")
    text = "\n".join(md) + "\n"
    (ziel or lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def main() -> None:
    if len(sys.argv) > 2 and sys.argv[1] == "_einzel":
        return einzellauf(Path(sys.argv[2]))
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--zeit", type=float, default=3600.0)
    ap.add_argument("--instanzen", default=",".join(TEST50))
    ap.add_argument("--arme", default=",".join(ARME))
    ap.add_argument("--label", default="reihung")
    ap.add_argument("--pool", type=int, default=None, help="einheitliche Poolgröße je Orakel-Arm (Rauchtest)")
    ap.add_argument("--wand", type=float, default=WAND_MAX, help="Wandzeitgrenze der neuen Arme in s")
    ap.add_argument("--ziel", type=float, default=None, help="Ziel-Lücke der neuen Arme in %% (Standard 0,5; s200: 1)")
    ap.add_argument("--gruppen", type=int, default=None, help="höchstens so viele Instanzen gleichzeitig")
    ap.add_argument("--fortsetzen", type=Path, default=None, help="bestehenden Laufordner fortsetzen")
    ap.add_argument("--rauch-abbruch", type=int, default=0, help="nur Rauchtest: Abbruch nach n Orakelaufrufen")
    a = ap.parse_args()
    if a.was == "alle":
        s200 = a.instanzen == "s200"
        inst = S200 if s200 else a.instanzen.split(",")
        arme = (ARME_200 if s200 and a.arme == ",".join(ARME) else a.arme.split(","))
        ziel = a.ziel if a.ziel is not None else (ZIEL_200 if s200 else ZIEL_LUECKE)
        gruppen = a.gruppen if a.gruppen is not None else (GRUPPEN_200 if s200 else None)
        print(alle(inst, arme, a.zeit, a.label, a.pool, a.wand, ziel, gruppen, a.fortsetzen, a.rauch_abbruch))
    else:
        print(bericht(a.lauf))


if __name__ == "__main__":
    main()
