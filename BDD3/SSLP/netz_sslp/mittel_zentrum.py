"""NRLS ohne Netz: zentrierte Suche um das Mittel λ̄ von Cut-Steigungen anderer Szenarien (07.12./08.12.2026).

Frage: Wie viel bringt die zentrierte Suche (Z3, `sslp_wirte/zentriert.py`) online gegen RLS, wenn das Zentrum ohne
Lernen und ohne Orakel gewählt wird? Offline (500 erfasste Separationen, Runde ≥ 4) war λ̄ das beste Zentrum ohne
Lernen: q = h/h* Median 0,48 bei 4,1 MILPs je Separation, RLS 0,39 / 5,1, λ* mit Störung σ 0,1 0,56 / 2,5. Das Ergebnis
ist der Bezug, den ein Zentrum-Netz für NRLS schlagen muss.

Zwei Arme je Instanz, sonst alles gleich (RLS-Nachbau RstrMIP, K = 10, δ = 0,5, α = 1, earlyTmn, Gurobi 10.0.3,
float64, 1 Thread, Zeitlimit 3.600 s Wirtsuhr, alle Läufe gleichzeitig):
- **cl:** RLS ohne Vorschlag.
- **mittel:** RLS-Gerüst (Auswahl-MIP, Basis, Annahmeregel, Runden, Frühabbruch unverändert), aber die Separation eines
  Szenarios s ist die zentrierte Suche Z3 um λ̄_s (`KonfigCL.vorschlag_modus = "zentriert"`):
  λ̄_s = Mittel der Steigungen des jeweils letzten Lagrange-Cuts aller anderen Szenarien s' ≠ s, die schon einen
  haben (aus dieser Runde, sonst aus früheren). Hat noch kein anderes Szenario einen Lagrange-Cut (erste Separation
  von Runde 1), läuft die Separation wie RLS. Steigungen im Code-Vorzeichen g = −π/π0 wie die Benders-Steigungen.
  Die Rechenzeit für λ̄ zählt zur Uhr (Gegensatz zu den Orakel-Armen: hier gibt es nichts auszublenden).

- **aktuell** (Lauf 2, Beschluss 08.12.2026): wie mittel, aber λ̄_s nur aus den Lagrange-Cuts, die **in der laufenden
  Runde** (also am aktuellen Anker) schon eingefügt wurden; liegt noch keiner vor (erstes Szenario jeder Runde und alle
  bis zum ersten Cut der Runde), läuft die Separation wie RLS. Steigungen vom vorigen Anker gehen nie ein.
  Grund: Lauf 1 (Arm mittel, `20261207-183940_mittel`) ergab Schaden (SGM 1,173), weil λ̄ für frühe Szenarien einer
  Runde fast nur aus Cuts vom alten Anker bestand; offline (472 RLS-Zustände, Runde ≥ 2) ist Z3 um λ̄ aus k Cuts der
  laufenden Runde schon bei k = 1 nicht signifikant schlechter als RLS (Wilcoxon p 0,47) und ab k = 2 signifikant
  besser. Mindestzahl k = 1, keine Rückfallregel, feste Reihenfolge der Szenarien (Nutzerentscheid 08.12.2026).

Protokoll je Separation der Z3-Arme (`separationen.jsonl`): Runde, Szenario, Stelle in der Runde (`lage`, 1 = erste
Separation der Runde), ob λ̄ vorlag und aus wie vielen Szenarien (`n_andere`), Cut, MILPs, Grund, MILP-Zeit, rohe
Verletzung h am Zentrum (erstes MILP) und des Cuts, Umzentrierungen.

Vorab-Regel (festgelegt vor dem Lauf, Form wie G1 im NLrb-Protokoll; Zeit bis 1 % Lücke zu z*, nicht erreicht =
3.600 s, Einzelverhältnis (t_Z3-Arm + 10) / (t_cl + 10), SGM mit Shift 10 s), über alle 24 Instanzen:
- **Gewinn**, wenn SGM-Verhältnis Z3-Arm/cl ≤ 0,75, auf mindestens 3/4 der Instanzen schneller (Einzelverhältnis < 1;
  beide nicht erreicht zählt nicht als schneller) und kein Einzelverhältnis > 1,25.
- **Kein Schaden**, wenn SGM-Verhältnis ≤ 1,00 und kein Einzelverhältnis > 1,25.
- Folge: Gewinn → λ̄-Zentrum ist der Bezug für das Zentrum-Netz (Netz gegen RLS und gegen λ̄-Zentrum). Nur kein
  Schaden → λ̄ bleibt Ausgangspunkt des Netzes, Gewinn muss vom Netz kommen. Schaden → Mechanik mit schlechtem Zentrum
  prüfen, bevor ein Netz trainiert wird.
Getrennt für |S| = 50 und |S| = 200 und für die vier NRLS-Testinstanzen nur beschreibend (dort als grober Bezug die
Orakel-Arme vom 02.12.: Z3 um λ* 408 s, σ 0,1 707 s, σ 0,3 910 s, RLS 1.002 s; anderer Lauf).

Aufruf (aus BDD3/SSLP, Umgebung .venv-g10):
  python -m netz_sslp.mittel_zentrum alle [--arme cl,aktuell] [--instanzen alle|s50|s200|test|a,b] [--zeit 3600]
                                          [--parallel 48] [--label aktuell]
  python -m netz_sslp.mittel_zentrum bericht <lauf>      (auf dem Mac; braucht die C&L-Dateien `_BnC.txt`)
Ausgabe: netz_sslp/mittel_zentrum/<zeit>_<label>/<arm>/<instanz>/ (ergebnis.json/.txt, stdout.log,
separationen.jsonl).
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

from sslp_wirte.cl import KonfigCL, rstr_lag

from .instanzen import TEST

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "mittel_zentrum"
ARME = ("cl", "mittel", "aktuell")         # mögliche Arme; Lauf 1: cl, mittel; Lauf 2: cl, aktuell
GROESSEN = [(20, 100), (30, 70), (40, 50), (50, 40)]
S50 = [f"sslp{k}_{m}_{n}_50" for (m, n) in GROESSEN for k in (1, 2, 3)]
S200 = [f"sslp{k}_{m}_{n}_200" for (m, n) in GROESSEN for k in (1, 2, 3)]
GRUPPEN = {"alle": S50 + S200, "s50": S50, "s200": S200, "test": TEST}
T_MAX, SHIFT = 3600.0, 10.0


class MittelHook:
    """Vorschlag λ̄_s und Protokoll; merkt sich je Szenario Runde und Steigung des letzten Lagrange-Cuts.
    `nur_runde`: λ̄_s nur aus Cuts der laufenden Runde (Arm aktuell), sonst aus dem letzten Cut je Szenario (mittel)."""

    def __init__(self, protokoll: Path, nur_runde: bool = False):
        self.protokoll, self.nur_runde = protokoll, nur_runde
        self.letzte: dict[int, tuple[int, np.ndarray]] = {}
        self.n_andere: dict[int, int] = {}
        self.lage: dict[int, int] = {}
        self.runde, self.pos = 0, 0

    def vorschlag(self, s: int, ktx, richtungen):
        if ktx.runde != self.runde:
            self.runde, self.pos = ktx.runde, 0
        self.pos += 1
        self.lage[s] = self.pos
        andere = [g for t, (r, g) in self.letzte.items() if t != s and (r == self.runde or not self.nur_runde)]
        self.n_andere[s] = len(andere)
        if not andere:
            return None
        g = np.mean(andere, axis=0)
        return g if np.all(np.isfinite(g)) and np.abs(g).max() > 0 else None

    def beobachter(self, ev: dict) -> None:
        s = ev["s"]
        x, th = np.asarray(ev["x"], float), float(ev["theta_s"])
        zeile = dict(runde=ev["runde"], s=s, lage=self.lage.pop(s, 0), zusatz=bool(ev["zusatz"]),
                     n_andere=self.n_andere.pop(s, 0),
                     cut=bool(ev["cut"]), milps=int(ev["schritte"]), grund=ev["grund"],
                     milp_zeit=float(ev["milp_zeit"]))
        if ev["cut"]:
            pi, pi0 = np.asarray(ev["pi"], float), float(ev["pi0"])
            self.letzte[s] = (int(ev["runde"]), -pi / pi0)
            zeile["h_cut"] = float((ev["L"] - pi @ x) / pi0 - th)
        if ev.get("h_start") is not None:
            zeile["h_start"] = float(ev["h_start"])
        if ev.get("n_umz") is not None:
            zeile["n_umz"] = int(ev["n_umz"])
        with open(self.protokoll, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(zeile) + "\n")


def konfig(arm: str, zeit: float) -> dict:
    k = dict(early=True, zeitlimit=zeit)
    if arm != "cl":
        k["vorschlag_modus"] = "zentriert"
    return k


def einzellauf(ordner: Path) -> None:
    from vorversuch_netz.erfassung import instanz
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    inst = instanz(a["instanz"])
    k = KonfigCL(**a["konfig"])
    t0 = time.time()
    if a["arm"] != "cl":
        (ordner / "separationen.jsonl").unlink(missing_ok=True)
        hook = MittelHook(ordner / "separationen.jsonl", nur_runde=(a["arm"] == "aktuell"))
        erg = rstr_lag(inst, k, ausgabe=ordner / "ergebnis", vorschlag=hook.vorschlag, beobachter=hook.beobachter)
    else:
        erg = rstr_lag(inst, k, ausgabe=ordner / "ergebnis")
    print(f"fertig: LB {erg['lb']}, Runden {erg['runden']}, Abbruch {erg['abbruch']}, Wirtszeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)


def alle(instanzen: list[str], zeit: float, parallel: int, label: str, arme: tuple[str, ...]) -> Path:
    assert arme[0] == "cl" and len(arme) == 2 and arme[1] in ARME, arme
    import gurobipy
    jetzt = dt.datetime.now().astimezone()
    lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
    jobs = []
    for name in instanzen:                         # je Instanz beide Arme nebeneinander (gleiche Last)
        for arm in arme:
            job = lauf / arm / name
            job.mkdir(parents=True)
            (job / "auftrag.json").write_text(json.dumps({"instanz": name, "arm": arm, "konfig": konfig(arm, zeit)},
                                                         indent=1), encoding="utf-8")
            jobs.append(job)
    meta = {"start": jetzt.isoformat(timespec="seconds"), "befehl": " ".join(sys.argv), "instanzen": instanzen,
            "arme": list(arme), "parallel": parallel, "zeitlimit": zeit,
            "verfahren": {a: KonfigCL(**konfig(a, zeit)).name() + ("" if a == "cl" else f"_Z3_{a}") for a in arme},
            "python": platform.python_version(), "numpy": np.__version__,
            "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
            "rechner": {"system": platform.platform(), "cpu": platform.processor() or platform.machine(),
                        "kerne": os.cpu_count()}}
    (lauf / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Lauf: {lauf} ({len(jobs)} Läufe, höchstens {parallel} gleichzeitig)", flush=True)
    env = os.environ | {"PYTHONUTF8": "1"}

    def ausfuehren(job: Path) -> int:
        with open(job / "stdout.log", "w", encoding="utf-8") as log:
            r = subprocess.run([sys.executable, "-m", "netz_sslp.mittel_zentrum", "_einzel", str(job)], cwd=SSLP,
                               stdout=log, stderr=subprocess.STDOUT, env=env)
        print(f"[{dt.datetime.now():%H:%M:%S}] {job.parent.name}/{job.name}: Rückgabe {r.returncode}", flush=True)
        return r.returncode

    with ThreadPoolExecutor(min(parallel, len(jobs))) as ex:
        codes = list(ex.map(ausfuehren, jobs))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    meta["rueckgaben"] = {f"{j.parent.name}/{j.name}": c for j, c in zip(jobs, codes)}
    (lauf / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    if any(codes):
        raise SystemExit(f"Läufe mit Fehler: {[str(j) for j, c in zip(jobs, codes) if c]}")
    return lauf


# ---------- Bericht ----------

def _f(x, n=2) -> str:
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{n}f}"


def _med(v):
    v = [w for w in v if w is not None and math.isfinite(w)]
    return statistics.median(v) if v else None


def regel(t_m: list[float], t_c: list[float]) -> dict:
    """Vorab-Regel (Modulkopf) auf gepaarten Zeiten bis 1 % (nicht erreicht = T_MAX)."""
    from sslp_wirte.auswertung import sgm
    q = [(a + SHIFT) / (b + SHIFT) for a, b in zip(t_m, t_c)]
    v = sgm(t_m) / sgm(t_c)
    schneller = sum(a < b for a, b in zip(t_m, t_c))
    langsamer = sum(a > b for a, b in zip(t_m, t_c))
    ueber = sum(x > 1.25 for x in q)
    gewinn = v <= 0.75 and schneller >= 0.75 * len(q) and ueber == 0
    ok = v <= 1.00 and ueber == 0
    return dict(sgm_m=sgm(t_m), sgm_c=sgm(t_c), v=v, max=max(q), ueber=ueber, schneller=schneller,
                langsamer=langsamer, n=len(q), urteil="Gewinn" if gewinn else ("kein Schaden" if ok else "Schaden"))


def bericht(lauf: Path) -> str:
    from sslp_wirte.auswertung import PAPER, kennzahlen, lesen, luecke
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    namen = meta["instanzen"]
    arme = meta.get("arme", ["cl", "mittel"])
    neu = arme[1]
    d = {}
    for name in namen:
        z = lesen(PAPER / f"{name}_BnC.txt")[1]
        d[name] = {}
        for arm in arme:
            o = lauf / arm / name
            e = json.loads((o / "ergebnis.json").read_text(encoding="utf-8"))
            v = e["verlauf"]
            k = kennzahlen(lesen(o / "ergebnis.txt")[0], z)
            sep = sum(r["szenarien"] for r in v)
            n_unter = v[-1]["n_unter"] if v else 0
            p = o / "separationen.jsonl"
            k.update(abbruch=e["abbruch"], sep=sep, mps=(n_unter / sep) if sep else None,
                     spm=(v[-1]["unter"] / n_unter) if n_unter else None,
                     milps_1pz=next((w["n_unter"] for w in v if luecke(w["lb"], z) <= 1.0), None),
                     prot=[json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else [])
            d[name][arm] = k
    t1 = lambda n, a: d[n][a]["zeit_1pz"] if d[n][a]["zeit_1pz"] is not None else T_MAX

    md = ["# NRLS ohne Netz: zentrierte Suche um λ̄ gegen RLS", "",
          f"Lauf `{lauf.name}`, Rechner {meta['rechner']['system']}, Gurobi {meta['gurobi']}, Zeitlimit "
          f"{meta['zeitlimit']:.0f} s (Wirtsuhr), höchstens {meta['parallel']} Läufe gleichzeitig. Lücke in % zu z* "
          "(C&L `_BnC.txt`). Hauptgröße: Zeit bis 1 % Lücke, nicht erreicht = 3.600 s; SGM mit Shift 10 s; "
          f"Einzelverhältnis = (t_{neu} + 10) / (t_cl + 10).", "",
          "Arme: cl = RLS (`" + meta["verfahren"]["cl"] + f"`); {neu} = RLS-Gerüst mit zentrierter Suche Z3 um λ̄_s, "
          + ("Mittel der letzten Lagrange-Cut-Steigungen der anderen Szenarien." if neu == "mittel" else
             "Mittel der Lagrange-Cut-Steigungen, die in der laufenden Runde schon eingefügt wurden (sonst RLS)."), "",
          "## Vorab-Regel", "",
          "Über alle Instanzen des Laufs: **Gewinn**, wenn SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen "
          "schneller und kein Einzelverhältnis > 1,25; **kein Schaden**, wenn SGM-Verhältnis ≤ 1,00 und kein "
          "Einzelverhältnis > 1,25; sonst **Schaden**. Teilgruppen nur beschreibend.", "",
          f"| Gruppe | Instanzen | SGM cl (s) | SGM {neu} (s) | SGM-Verhältnis | schlechtestes Einzel | Einzel > 1,25 | "
          "schneller / langsamer | Urteil |", "|---|--:|--:|--:|--:|--:|--:|--:|---|"]
    gruppen = [("alle (Regel)", namen)] + [(g, [n for n in namen if n in GRUPPEN[g]]) for g in ("s50", "s200", "test")]
    for i, (g, ns) in enumerate(gruppen):
        if not ns or (i > 0 and ns == namen):
            continue
        r = regel([t1(n, neu) for n in ns], [t1(n, "cl") for n in ns])
        urteil = f"**{r['urteil']}**" if i == 0 else "–"
        md.append(f"| {g} | {r['n']} | {r['sgm_c']:.0f} | {r['sgm_m']:.0f} | {r['v']:.3f} | {r['max']:.2f} | "
                  f"{r['ueber']} | {r['schneller']} / {r['langsamer']} | {urteil} |")
    md += ["", "Grober Bezug auf den vier Testinstanzen (Orakel-Lauf 02.12.2026, anderer Lauf): RLS 1.002 s, Z3 um λ* "
           "408 s, mit Störung σ 0,1 707 s, σ 0,3 910 s."]
    if neu == "aktuell":
        md += ["", "Bezug Lauf 1 (`20261207-183940_mittel`, λ̄ mit Cuts vom alten Anker, eigener Lauf): SGM-Verhältnis "
               "1,173 (|S| = 50: 1,240, |S| = 200: 1,110), 3 / 15 schneller / langsamer, Urteil Schaden."]

    md += ["", "## Zusammenfassung je Arm", "",
           "| Arm | Gruppe | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | MILPs bis 1 % "
           "(Median der erreichten) | MILPs je Separation | s je MILP | Abbrüche |",
           "|---|---|--:|--:|---|--:|--:|--:|---|"]
    for g, ns in gruppen[1:3]:
        if not ns:
            continue
        for arm in arme:
            ks = [d[n][arm] for n in ns]
            zaehl = {a: sum(k["abbruch"] == a for k in ks) for a in sorted({k["abbruch"] for k in ks})}
            md.append(f"| {arm} | {g} | {sum(k['zeit_1pz'] is not None for k in ks)}/{len(ks)} | "
                      f"{statistics.fmean(k['luecke_ende'] for k in ks):.2f} % | "
                      + " / ".join(_f(statistics.fmean(k[f'luecke_{t}'] for k in ks if k[f'luecke_{t}'] is not None), 1)
                                   for t in (600, 1800, 3600))
                      + f" | {_f(_med([k['milps_1pz'] for k in ks]), 0)} | "
                      f"{_f(statistics.fmean(k['mps'] or 0 for k in ks))} | {_f(statistics.fmean(k['spm'] or 0 for k in ks), 3)} | "
                      + ", ".join(f"{a} {c}" for a, c in zaehl.items()) + " |")

    md += ["", f"## Separationen im Arm {neu}", "",
           "Anteil mit λ̄ als Zentrum; Cut-Anteil und MILPs je Separation mit / ohne λ̄; h am Zentrum / h des Cuts "
           "(Median, mit λ̄ und Cut); Anteil, in dem das Zentrum λ̄ selbst der eingefügte Cut ist (keine "
           "Umzentrierung); Umzentrierungen je Separation (Mittel).", "",
           "| Instanz | Separationen | mit λ̄ | Cut-Anteil mit / ohne | MILPs mit / ohne | h(λ̄)/h(Cut) | "
           "Zentrum bleibt | Umzentrierungen |", "|---|--:|--:|--:|--:|--:|--:|--:|"]
    for n in namen:
        p = d[n][neu]["prot"]
        mit, ohne = [r for r in p if r["zusatz"]], [r for r in p if not r["zusatz"]]
        anteil = lambda rs, f: (sum(f(r) for r in rs) / len(rs)) if rs else None
        mittel = lambda rs, f: statistics.fmean(f(r) for r in rs) if rs else None
        hq = _med([r["h_start"] / r["h_cut"] for r in mit if r["cut"] and r.get("h_start") is not None
                   and r.get("h_cut")])
        bleibt = anteil([r for r in mit if r["cut"] and "n_umz" in r], lambda r: r["n_umz"] == 0)
        md.append(f"| {n} | {len(p)} | {_f(anteil(p, lambda r: r['zusatz']))} | "
                  f"{_f(anteil(mit, lambda r: r['cut']))} / {_f(anteil(ohne, lambda r: r['cut']))} | "
                  f"{_f(mittel(mit, lambda r: r['milps']))} / {_f(mittel(ohne, lambda r: r['milps']))} | {_f(hq)} | "
                  f"{_f(bleibt)} | {_f(mittel([r for r in mit if 'n_umz' in r], lambda r: r['n_umz']))} |")

    alle_p = [r for n in namen for r in d[n][neu]["prot"]]
    if alle_p and "lage" in alle_p[0]:
        md += ["", "## Zentrum nach Zahl der Cuts im Mittel (alle Instanzen)", "",
               "n_andere = Zahl der Cuts, aus denen λ̄ gebildet wurde (0 = Separation wie RLS). Zentrum verletzt = "
               "h(λ̄) > 0; h(λ̄)/h(Cut) Median über Separationen mit Cut; MILPs und Umzentrierungen im Mittel.", "",
               "| Runden | n_andere | Separationen | Cut-Anteil | Zentrum verletzt | h(λ̄)/h(Cut) | MILPs | Umzentrierungen |",
               "|---|---|--:|--:|--:|--:|--:|--:|"]
        for rl, rf in (("1", lambda r: r == 1), ("2–3", lambda r: 2 <= r <= 3), ("≥ 4", lambda r: r >= 4)):
            for bl, lo, hi in (("0", 0, 0), ("1", 1, 1), ("2–4", 2, 4), ("5–9", 5, 9), ("10–19", 10, 19),
                               ("≥ 20", 20, 10 ** 9)):
                rs = [r for r in alle_p if rf(r["runde"]) and lo <= r["n_andere"] <= hi]
                if not rs:
                    continue
                mit_h = [r for r in rs if r.get("h_start") is not None]
                hq = _med([r["h_start"] / r["h_cut"] for r in mit_h if r["cut"] and r.get("h_cut")])
                umz = [r["n_umz"] for r in rs if "n_umz" in r]
                md.append(f"| {rl} | {bl} | {len(rs)} | {_f(sum(r['cut'] for r in rs) / len(rs))} | "
                          f"{_f(sum(r['h_start'] > 0 for r in mit_h) / len(mit_h) if mit_h else None)} | {_f(hq)} | "
                          f"{_f(statistics.fmean(r['milps'] for r in rs))} | {_f(statistics.fmean(umz) if umz else None)} |")

    def tabelle(titel: str, wert) -> None:
        md.extend(["", f"## {titel}", "", f"| Instanz | cl | {neu} | Einzelverhältnis |", "|---|--:|--:|--:|"])
        for n in namen:
            q = (t1(n, neu) + SHIFT) / (t1(n, "cl") + SHIFT)
            md.append(f"| {n} | {wert(d[n]['cl'])} | {wert(d[n][neu])} | {q:.2f} |")

    tabelle("Zeit bis 1 % (s, Wirtszeit)", lambda k: _f(k["zeit_1pz"], 0))
    tabelle("MILPs bis 1 %", lambda k: str(k["milps_1pz"]) if k["milps_1pz"] else "–")
    tabelle("Lücke bei 600 / 1800 / 3600 s (%)", lambda k: " / ".join(_f(k[f"luecke_{t}"], 2) for t in (600, 1800, 3600)))
    tabelle("Runden / Abbruch / Ende (s) / Endlücke (%)",
            lambda k: f"{k['runden']} / {k['abbruch']} / {k['zeit_ende']:.0f} / {_f(k['luecke_ende'])}")
    tabelle("MILPs je Separation / s je MILP", lambda k: f"{_f(k['mps'])} / {_f(k['spm'], 3)}")
    md += ["", "Einzelverhältnis in allen Tabellen: Zeit bis 1 % wie in der Vorab-Regel. Kontrolle der Last: „s je MILP“ "
           "von cl auf |S| = 50 lag im Orakel-Lauf vom 02.12. bei 0,18–0,31 s."]
    text = "\n".join(md) + "\n"
    ziel = lauf / "ERGEBNIS.md"
    if ziel.exists() and "## Einordnung" in ziel.read_text(encoding="utf-8"):
        ziel = lauf / "ERGEBNIS_bericht.md"         # Einordnung von Hand nicht überschreiben
    ziel.write_text(text, encoding="utf-8")
    return text


def main() -> None:
    if len(sys.argv) > 2 and sys.argv[1] == "_einzel":
        return einzellauf(Path(sys.argv[2]))
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--instanzen", default="alle", help="alle | s50 | s200 | test | Komma-Liste")
    ap.add_argument("--zeit", type=float, default=T_MAX)
    ap.add_argument("--parallel", type=int, default=48, help="höchstens so viele Läufe gleichzeitig (1 Thread je Lauf)")
    ap.add_argument("--label", default="aktuell")
    ap.add_argument("--arme", default="cl,aktuell", help="cl und genau ein Z3-Arm: mittel (Lauf 1) oder aktuell (Lauf 2)")
    a = ap.parse_args()
    if a.was == "alle":
        namen = GRUPPEN.get(a.instanzen) or a.instanzen.split(",")
        print(alle(namen, a.zeit, a.parallel, a.label, tuple(a.arme.split(","))))
    else:
        print(bericht(a.lauf))


if __name__ == "__main__":
    main()
