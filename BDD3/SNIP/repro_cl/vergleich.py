"""Eigene Läufe des C&L-Originalcodes auf SNIP mit den Ergebnisdateien von Chen & Luedtke vergleichen.

Aufruf (aus BDD3/SNIP):
  ../SSLP/.venv-g10/bin/python repro_cl/vergleich.py ergebnisse/<suite>   # schreibt <suite>/vergleich.md und .json
  ../SSLP/.venv-g10/bin/python repro_cl/vergleich.py --paper              # Tab. 1, 4, 5 allein aus den C&L-Dateien

Lücke = 100·(z* − LB)/z* mit z* = ObjVal aus der C&L-Datei <instanz>_3_BendersBnC.txt (BBC, alle 20 gelöst).
LP-Schranke = letzte Wurzelzeile der BBC-Datei (Schnittebenen-Phase konvergiert, tol 1e-4).
Die Regeln für R0 und R1 stehen in today/plan-snip-replikation.md (Abschnitt 3) und sind hier fest eingebaut.
"""
import json
import re
import statistics as st
import sys
from pathlib import Path

from verfahren import BUDGETS, INSTANZEN, SNIPNO

SNIP = Path(__file__).resolve().parents[1]
PAPER = SNIP / "daten" / "chen_luedtke" / "Results_in_the_paper"
TAB1 = "IterRstrLag_0.5_20_True_0.1_0.01_True.txt"
DATEI = {"bbc": "BendersBnC.txt", "bbc5": "BendersBnC.txt", "lbc": "BnC.txt", "rstrmip20": TAB1,
         "rstrmip": "IterRstrLag_0.5_10_True_0.1_0.01_True.txt", "strbenders": "StrBenders.txt"}
LOG = {"bbc": "BendersBnC", "bbc5": "BendersBnC", "lbc": "BnC"}
# C&L, Tab. 4 und Tab. 5 (nur als Mittel über 20 berichtet; LBC hat keine Datei je Instanz)
PAPER_LBC = {"tab4": dict(geloest=20, zeit=2333, bnc=71, knoten=1231),
             "tab5": dict(geloest=20, zeit=2385, bnc=71, knoten=4236)}

# Toleranzen der Regeln (vorab festgelegt)
TOL_LP = 1e-6        # relative Abweichung der LP-Schranke
TOL_OPT = 1e-4       # relative Abweichung des Optimums (C&L-Toleranz im B&C)
TAB1_JE = 1.5        # Prozentpunkte über C&L je Instanz
TAB1_MITTEL = 1.0    # Prozentpunkte über C&L im Mittel
LBC_BBC_MIN = 3.0    # Zeitverhältnis LBC/BBC mindestens (C&L: 2333/163 ≈ 14)


def lesen(pfad: Path) -> dict | None:
    """C&L-Ergebnisdatei: Kopf, Zeilen (iter, zeit, LB), B&C-Abschluss ('ObjVal') und zweiter Lauf ('*ObjVal')."""
    if not pfad.exists():
        return None
    d = {"kopf": None, "zeilen": [], "bnc": None, "bnc5": None}
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        if zeile.lstrip("*").startswith("ObjVal:"):
            werte = {k.lstrip("*"): float(v) for k, v in (t.split(": ", 1) for t in zeile.split("\t"))}
            d["bnc5" if zeile.startswith("*") else "bnc"] = werte
            continue
        teile = zeile.split("\t")
        if not teile[0].isdigit():
            if d["zeilen"] or d["bnc"]:              # zweiter Kopf: neuer Lauf, nur den letzten behalten
                d = {"kopf": None, "zeilen": [], "bnc": None, "bnc5": None}
            d["kopf"] = zeile
            continue
        d["zeilen"].append((int(teile[0]), float(teile[1]), float(teile[2])))
    return d


def knoten(log: Path) -> int | None:
    if not log.exists():
        return None
    m = re.findall(r"Explored (\d+) nodes", log.read_text(encoding="utf-8", errors="replace"))
    return int(m[-1]) if m else None


def zstern(inst: str) -> float:
    return lesen(PAPER / f"{inst}_{SNIPNO}_BendersBnC.txt")["bnc"]["ObjVal"]


def luecke(lb: float, z: float) -> float:
    return 100 * (z - lb) / abs(z)


def lb_bei(d: dict, t: float) -> float | None:
    vor = [lb for (_, zeit, lb) in d["zeilen"] if zeit <= t]
    return vor[-1] if vor else None


def geloest(b: dict | None) -> bool:
    return b is not None and abs(b["ObjVal"] - b["ObjBnd"]) <= TOL_OPT * max(abs(b["ObjVal"]), 1e-12)


def kennzahlen(v: str, d: dict | None, z: float, logdir: Path | None) -> dict | None:
    if d is None:
        return None
    k = {"runden": len(d["zeilen"])}
    if d["zeilen"]:
        k["lb_ende"], k["zeit_ende"] = d["zeilen"][-1][2], d["zeilen"][-1][1]
        k["luecke_ende"] = luecke(k["lb_ende"], z)
        if v in ("rstrmip20", "rstrmip"):
            for t in (600, 1800, 3600):
                lb = lb_bei(d, t)
                k[f"luecke_{t}"] = None if lb is None else luecke(lb, z)
            k["runden_zeit"] = [(it, round(t, 1), round(luecke(lb, z), 3)) for it, t, lb in d["zeilen"][:5]]
        if v in ("bbc", "bbc5"):
            k["lp"] = d["zeilen"][-1][2]
    for teil, log in (("bnc", ""), ("bnc5", "_basic")):
        b = d[teil]
        if b:
            k[teil] = dict(objval=b["ObjVal"], objbnd=b["ObjBnd"], geloest=geloest(b),
                           zeit=b["TotalTime"], bnc_zeit=b["BnCTime"],
                           luecke=100 * (b["ObjVal"] - b["ObjBnd"]) / abs(b["ObjVal"]))
            if logdir is not None and v in LOG:
                k[teil]["knoten"] = knoten(logdir / f"{logdir.parent.name.split('__')[0]}_{SNIPNO}_{LOG[v]}{log}.log")
    return k


def paper() -> str:
    """Tab. 1, 4 und 5 allein aus den C&L-Dateien nachrechnen."""
    lp, k20, bbc_t, bbc_b, b5_ok, b5_b = [], [], [], [], 0, []
    for inst in INSTANZEN:
        z = zstern(inst)
        bb = lesen(PAPER / f"{inst}_{SNIPNO}_BendersBnC.txt")
        lp.append(luecke(bb["zeilen"][-1][2], z))
        k20.append(luecke(lb_bei(lesen(PAPER / f"{inst}_{SNIPNO}_{TAB1}"), 3600), z))
        bbc_t.append(bb["bnc"]["TotalTime"]); bbc_b.append(bb["bnc"]["BnCTime"])
        b5_ok += geloest(bb["bnc5"]); b5_b.append(bb["bnc5"]["BnCTime"])
    f = lambda w: f"{min(w):.1f} / {max(w):.1f} / {st.mean(w):.1f}"
    return "\n".join([
        "| Größe | aus den Dateien | Paper |", "|---|---|---|",
        f"| Tab. 1 LP-Lücke min / max / Ø | {f(lp)} % | 22,1 / 34,2 / 28,0 % |",
        f"| Tab. 1 nach RstrMIP K = 20, 60 min | {f(k20)} % | 0,8 / 5,9 / 3,0 % |",
        f"| Tab. 4 BBC gelöst, Ø Zeit, Ø B&C-Zeit | 20/20, {st.mean(bbc_t):.0f}, {st.mean(bbc_b):.0f} s | 20/20, 163, 116 s |",
        f"| Tab. 5 BBC gelöst, Ø B&C-Zeit | {b5_ok}/20, {st.mean(b5_b):.0f} s | 9/20, ≥ 4534 s |",
        "| Tab. 4/5 LBC | keine Datei je Instanz | 20/20, 2333 / 2385 s, B&C 71 s, 1231 / 4236 Knoten |",
    ])


def suite_auswerten(suite: Path) -> tuple[str, dict]:
    meta = json.loads((suite / "meta.json").read_text(encoding="utf-8"))
    erg = {}
    for job in sorted(p for p in suite.iterdir() if p.is_dir() and "__" in p.name):
        inst, v = job.name.split("__")
        z = zstern(inst)
        eigen = kennzahlen(v, lesen(job / "Results" / f"{inst}_{SNIPNO}_{DATEI[v]}"), z, job / "Results")
        ref = None if v == "lbc" else kennzahlen(v, lesen(PAPER / f"{inst}_{SNIPNO}_{DATEI[v]}"), z, None)
        sp = job / "status.json"
        status = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
        erg[job.name] = {"instanz": inst, "verfahren": v, "z": z, "eigen": eigen, "cl": ref,
                         "ok": status.get("ok"), "wandzeit": status.get("wandzeit_s"),
                         "speicher_mb": status.get("speicher_spitze_mb")}

    sp_max = max((e["speicher_mb"] or 0 for e in erg.values()), default=0)
    zeilen = [f"# Vergleich {suite.name}", "",
              f"Gurobi {meta['gurobi']}, NumPy {meta.get('numpy')}, Python {meta['python']}, "
              f"{meta['threads_je_lauf']} Thread je Lauf, {meta['parallel']} parallel, Rechner {meta['rechner']['system']}. "
              f"Stufe: {meta.get('stufe')}. Rückgabe ok: {sum(e['ok'] is True for e in erg.values())}/{len(erg)}. "
              f"Höchster Speicher je Lauf: {sp_max:.0f} MB.", "",
              "| Auftrag | ok | Größe | eigen | C&L |", "|---|---|---|---|---|"]
    pruef = {}
    for name, e in erg.items():
        v, ei, cl = e["verfahren"], e["eigen"] or {}, e["cl"] or {}
        b, b5 = ei.get("bnc") or {}, ei.get("bnc5") or {}
        if v in ("bbc", "bbc5"):
            lp_rel = abs(ei["lp"] - cl["lp"]) / abs(cl["lp"]) if "lp" in ei else None
            opt_rel = abs(b["objval"] - e["z"]) / e["z"] if b else None
            pruef[name] = dict(lp_rel=lp_rel, opt_rel=opt_rel, geloest=bool(b.get("geloest")),
                               zeit=b.get("zeit"), bnc_zeit=b.get("bnc_zeit"), knoten=b.get("knoten"),
                               zeit_cl=cl["bnc"]["zeit"], geloest5=bool(b5.get("geloest")) if b5 else None,
                               bnc_zeit5=b5.get("bnc_zeit"), knoten5=b5.get("knoten"))
            zeilen.append(f"| {name} | {e['ok']} | LP-Schranke | {ei.get('lp', float('nan')):.10f} | {cl['lp']:.10f} |")
            zeilen.append(f"| | | Optimum, gelöst | {b.get('objval', float('nan')):.8f}, "
                          f"{b.get('geloest')} | {e['z']:.8f}, True |")
            zeilen.append(f"| | | Zeit, B&C-Zeit, Knoten | {_t(b)} | {_t(cl.get('bnc'))} |")
            if v == "bbc5":
                zeilen.append(f"| | | Tab. 5: gelöst, Lücke, B&C-Zeit | {_t5(b5)} | {_t5(cl.get('bnc5'))} |")
        elif v in ("rstrmip20", "rstrmip"):
            pruef[name] = dict(luecke_3600=ei.get("luecke_3600") if ei.get("luecke_3600") is not None
                               else ei.get("luecke_ende"), luecke_3600_cl=cl.get("luecke_3600"),
                               luecke_600=ei.get("luecke_600"), luecke_600_cl=cl.get("luecke_600"),
                               zeit_ende=ei.get("zeit_ende"))
            for t in (600, 1800, 3600):
                zeilen.append(f"| {name if t == 600 else ''} | {e['ok'] if t == 600 else ''} | Lücke bei {t} s | "
                              f"{_p(ei.get(f'luecke_{t}'))} | {_p(cl.get(f'luecke_{t}'))} |")
            zeilen.append(f"| | | erste Runden (Runde, s, Lücke %) | {ei.get('runden_zeit')} | {cl.get('runden_zeit')} |")
        elif v == "lbc":
            pruef[name] = dict(geloest=bool(b.get("geloest")), zeit=b.get("zeit"), bnc_zeit=b.get("bnc_zeit"),
                               knoten=b.get("knoten"), geloest5=bool(b5.get("geloest")), zeit5=b5.get("zeit"),
                               bnc_zeit5=b5.get("bnc_zeit"), knoten5=b5.get("knoten"))
            zeilen.append(f"| {name} | {e['ok']} | Zeit, B&C-Zeit, Knoten | {_t(b)} | Ø 2333, 71, 1231 (Tab. 4) |")
            zeilen.append(f"| | | Runden bis Frühabbruch, Lücke danach | {ei.get('runden')}, {_p(ei.get('luecke_ende'))} | – |")
            zeilen.append(f"| | | Tab. 5: gelöst, Lücke, B&C-Zeit | {_t5(b5)} | Ø 2385, 71, 4236 (Tab. 5) |")

    tab = _tabellen(erg, pruef)
    regel, urteil = _regel(meta.get("stufe"), erg, pruef)
    zeilen += ["", "## Tabellen (Mittel über die Instanzen dieser Suite)", ""] + tab
    zeilen += ["", "## Regel", ""] + regel
    return "\n".join(zeilen) + "\n", {"auftraege": erg, "pruefung": pruef, "urteil": urteil}


def _p(x):
    return "–" if x is None else f"{x:.2f} %"


def _t(b):
    return "–" if not b else f"{b['zeit']:.0f} s, {b['bnc_zeit']:.0f} s, {b.get('knoten', '–')}"


def _t5(b):
    return "–" if not b else f"{b['geloest']}, {b['luecke']:.2f} %, {b['bnc_zeit']:.0f} s"


def _mittel(w):
    w = [x for x in w if x is not None]
    return st.mean(w) if w else None


def _f(x, n=0):
    return "–" if x is None else f"{x:.{n}f}"


def _tabellen(erg: dict, pruef: dict) -> list[str]:
    """Tab. 1, 4, 5 in der Form von C&L für die Instanzen dieser Suite (eigen gegen C&L-Dateien)."""
    def von(*vs):
        return {n: p for n, p in pruef.items() if erg[n]["verfahren"] in vs}
    out = ["| Größe | eigen | C&L (gleiche Instanzen) | C&L Paper (20) |", "|---|---|---|---|"]
    r = von("rstrmip20")
    if r:
        e = [p["luecke_3600"] for p in r.values() if p["luecke_3600"] is not None]
        c = [p["luecke_3600_cl"] for p in r.values()]
        out.append(f"| Tab. 1 nach RstrMIP K = 20, 60 min, min / max / Ø | "
                   f"{_f(min(e), 1)} / {_f(max(e), 1)} / {_f(st.mean(e), 1)} % ({len(e)}) | "
                   f"{min(c):.1f} / {max(c):.1f} / {st.mean(c):.1f} % | 0,8 / 5,9 / 3,0 % |" if e else
                   "| Tab. 1 | – | – | 0,8 / 5,9 / 3,0 % |")
    b = von("bbc", "bbc5")
    if b:
        out.append(f"| Tab. 4 BBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | {sum(p['geloest'] for p in b.values())}/{len(b)}, "
                   f"{_f(_mittel(p['zeit'] for p in b.values()))} s, {_f(_mittel(p['bnc_zeit'] for p in b.values()))} s, "
                   f"{_f(_mittel(p['knoten'] for p in b.values()))} | {len(b)}/{len(b)}, "
                   f"{_f(_mittel(p['zeit_cl'] for p in b.values()))} s, –, – | 20/20, 163 s, 116 s, 3348 |")
    b5 = {n: p for n, p in b.items() if p.get("geloest5") is not None}
    if b5:
        cl5 = [erg[n]["cl"]["bnc5"] for n in b5]
        out.append(f"| Tab. 5 BBC gelöst, Ø B&C-Zeit, Ø Knoten | {sum(p['geloest5'] for p in b5.values())}/{len(b5)}, "
                   f"{_f(_mittel(p['bnc_zeit5'] for p in b5.values()))} s, {_f(_mittel(p['knoten5'] for p in b5.values()))} | "
                   f"{sum(x['geloest'] for x in cl5)}/{len(cl5)}, {_f(st.mean(x['bnc_zeit'] for x in cl5))} s, – | "
                   f"9/20, ≥ 4534 s, ≥ 2923914 |")
    l = von("lbc")
    if l:
        out.append(f"| Tab. 4 LBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | {sum(p['geloest'] for p in l.values())}/{len(l)}, "
                   f"{_f(_mittel(p['zeit'] for p in l.values()))} s, {_f(_mittel(p['bnc_zeit'] for p in l.values()))} s, "
                   f"{_f(_mittel(p['knoten'] for p in l.values()))} | – | 20/20, 2333 s, 71 s, 1231 |")
        out.append(f"| Tab. 5 LBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | {sum(p['geloest5'] for p in l.values())}/{len(l)}, "
                   f"{_f(_mittel(p['zeit5'] for p in l.values()))} s, {_f(_mittel(p['bnc_zeit5'] for p in l.values()))} s, "
                   f"{_f(_mittel(p['knoten5'] for p in l.values()))} | – | 20/20, 2385 s, 71 s, 4236 |")
    return out


def _regel(stufe: str | None, erg: dict, pruef: dict) -> tuple[list[str], dict]:
    bbc = {n: p for n, p in pruef.items() if erg[n]["verfahren"] in ("bbc", "bbc5")}
    gut = [n for n, p in bbc.items() if p["lp_rel"] is not None and p["lp_rel"] <= TOL_LP
           and p["opt_rel"] is not None and p["opt_rel"] <= TOL_OPT and p["geloest"]]
    a = bool(bbc) and len(gut) == len(bbc)
    urteil = {"stufe": stufe, "a": a, "a_abweichend": sorted(set(bbc) - set(gut))}
    out = [f"- (a) Modell gleich (LP-Schranke rel. ≤ {TOL_LP:g}, Optimum rel. ≤ {TOL_OPT:g}, gelöst) in "
           f"{len(gut)}/{len(bbc)}: **{'erfüllt' if a else 'verfehlt'}**"
           + (f" (abweichend: {', '.join(urteil['a_abweichend'])})" if urteil["a_abweichend"] else "")]
    if stufe in ("r0", "tab5"):
        if stufe == "r0":
            out.append("- R0: RstrMIP-Runden nur als Befund (Zeit je Runde, Lücke je Runde gegen C&L), keine Schwelle.")
        else:
            out.append("- Tab. 5: Zahl gelöster BBC-Läufe ohne Presolve/Cuts und B&C-Zeit nur als Befund (C&L 9/20).")
        urteil["bestanden"] = a
        out.append(f"- **Stufe {stufe} {'bestanden' if a else 'nicht bestanden'}** (a)")
        return out, urteil
    r = {n: p for n, p in pruef.items() if erg[n]["verfahren"] == "rstrmip20"}
    l = {n: p for n, p in pruef.items() if erg[n]["verfahren"] == "lbc"}
    ueber = sorted(n for n, p in r.items()
                   if p["luecke_3600"] is None or p["luecke_3600"] > p["luecke_3600_cl"] + TAB1_JE)
    mittel = (_mittel(p["luecke_3600"] for p in r.values()), _mittel(p["luecke_3600_cl"] for p in r.values()))
    b = bool(r) and not ueber and mittel[0] is not None and mittel[0] <= mittel[1] + TAB1_MITTEL
    out.append(f"- (b) Tab. 1: Lücke nach 60 min je Instanz ≤ C&L + {TAB1_JE} pp und im Mittel ≤ C&L + {TAB1_MITTEL} pp "
               f"(Mittel eigen {_p(mittel[0])} gegen C&L {_p(mittel[1])}): **{'erfüllt' if b else 'verfehlt'}**"
               + (f" (darüber: {', '.join(ueber)})" if ueber else ""))
    t_l, t_b = _mittel(p["zeit"] for p in l.values()), _mittel(p["zeit"] for p in bbc.values())
    verh = t_l / t_b if t_l and t_b else None
    c = (bool(l) and all(p["geloest"] for p in l.values()) and all(p["geloest"] for p in bbc.values())
         and verh is not None and verh >= LBC_BBC_MIN)
    out.append(f"- (c) Tab. 4: LBC löst {sum(p['geloest'] for p in l.values())}/{len(l)}, BBC "
               f"{sum(p['geloest'] for p in bbc.values())}/{len(bbc)}, Ø-Zeit LBC/BBC ≥ {LBC_BBC_MIN:g} "
               f"(eigen {'–' if verh is None else f'{verh:.1f}'}; C&L 14,3): **{'erfüllt' if c else 'verfehlt'}**")
    out.append(f"- Tab. 5 (Befund): LBC ohne Presolve/Cuts gelöst {sum(p['geloest5'] for p in l.values())}/{len(l)} (C&L 20/20)")
    urteil.update(b=b, b_darueber=ueber, b_mittel=mittel, c=c, verhaeltnis_lbc_bbc=verh, bestanden=a and b and c)
    out.append(f"- **Replikation {'bestanden' if a and b and c else 'nicht bestanden'}** (a ∧ b ∧ c)")
    return out, urteil


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--paper":
        print(paper())
        return
    suite = Path(sys.argv[1]).resolve()
    md, js = suite_auswerten(suite)
    (suite / "vergleich.md").write_text(md, encoding="utf-8")
    (suite / "vergleich.json").write_text(json.dumps(js, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(md)
    u = js["urteil"]
    print(f"URTEIL stufe={u['stufe']} bestanden={u['bestanden']} a={u['a']} b={u.get('b')} c={u.get('c')}")


if __name__ == "__main__":
    main()
