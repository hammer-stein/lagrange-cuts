"""CFL-S S1b-Paket mit verschränktem Vorab-Check Gurobi 10 vs. Gurobi 13 bei gleicher Last (P = 16).

Ablauf:
  1. Vorab-Check (V/): 8 Instanzen (cap101, 103, 112, 113, 122, 123, 132, 134) × {G10, G13} × K3, Seed 0,
     `paper_root` (1 h), verschränkt bei P = 16 (8 × G10 + 8 × G13 gleichzeitig = 1 Welle ≈ 1 h).
  2. Entscheidungsregel (`entscheide_g10_g13`):
     - Standard ist G10 (konsistent mit den übrigen Problemen und dem Hauptlauf).
     - G13 gewinnt eine Instanz, wenn LB_G13 < LB_G10 - 0,05 pp oder (|LB_G13 - LB_G10| <= 0,05 pp und
       Zeit_G13 <= 0,90 * Zeit_G10).
     - G13 wird nur gewählt, wenn ALLE drei Bedingungen gelten:
       (1) G13 gewinnt >= 6 von 8 Instanzen,
       (2) Ø LB_G10 - Ø LB_G13 >= 0,25 pp (klar bessere mittlere Wurzellücke),
       (3) Ø UB_G13 <= Ø UB_G10 + 0,10 pp (keine UB-Verschlechterung).
     - Sonst bleibt es bei Standard G10.
  3. Stufe S1b (B/): Alle 16 Instanzen (cap101–134), BDD3 K3, `paper_full` (10 h / 5 h Wurzel, Ziel 1 %),
     Seed 0, P = 16, mit dem gewählten Solver (G10 oder G13).

Bedienung (aus BDD3/CFLS):
  python -m cfls.s1b_g10_g13 anlegen --label s1b_cfls --python-g10 <py10> --python-g13 <py13>
  python -m cfls.s1b_g10_g13 starten ergebnisse/<suite> --parallel 16 [--fortsetzen]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cfls import paket as P

CHECK8 = ["cap101", "cap103", "cap112", "cap113", "cap122", "cap123", "cap132", "cap134"]


def _f(v, nk=2):
    return P._f(v, nk)


def jobs_check(suite: Path, meta: dict) -> list[Path]:
    """16 verschränkte Check-Jobs (je Instanz G10 und G13 direkt hintereinander)."""
    s = meta["saaten"][0]
    k = meta.get("konfig", "K3")
    res = meta.get("ressourcen_check", "paper_root")
    out = []
    for i in meta["instanzen_check"]:
        for major in (10, 13):
            out.append(P._job(
                suite / "V" / f"{P._n(i)}__bdd3_{k}__g{major}__s{s}",
                dict(verfahren="bdd3", instanz=i, seed=s, konfig=k, ressourcen=res, gurobi_major=major),
            ))
    return out


def jobs_s1b(suite: Path, meta: dict, major: int) -> list[Path]:
    s = meta["saaten"][0]
    k = meta.get("konfig", "K3")
    res = meta.get("ressourcen_s1b", "paper_full")
    return [
        P._job(
            suite / "B" / f"{P._n(i)}__bdd3_{k}__g{major}__s{s}",
            dict(verfahren="bdd3", instanz=i, seed=s, konfig=k, ressourcen=res, gurobi_major=major),
        )
        for i in meta["instanzen"]
    ]


def _ausfuehren_mit_py(jobs: list[Path], py_map: dict[int, str], parallel: int, log: Path) -> dict[str, int]:
    env = dict(os.environ, PYTHONUTF8="1")

    def eins(job: Path) -> int:
        a = json.loads((job / "auftrag.json").read_text(encoding="utf-8"))
        major = int(a.get("gurobi_major", 10))
        py = py_map[major]
        with open(job / "stdout.log", "w", encoding="utf-8") as fh:
            r = subprocess.run([py, "-m", "cfls.auftrag", str(job)], cwd=P.CFLS, stdout=fh,
                               stderr=subprocess.STDOUT, env=env)
        zeile = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {job.parent.name}/{job.name} (G{major}): Rückgabe {r.returncode}"
        print(zeile, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(zeile + "\n")
        return r.returncode

    offen = [j for j in jobs if not P.fertig(j)]
    print(f"{len(jobs) - len(offen)} fertig, {len(offen)} offen, {parallel} parallel", flush=True)
    with ThreadPoolExecutor(max_workers=parallel) as ex:
        codes = list(ex.map(eins, offen))
    return {j.name: c for j, c in zip(offen, codes)}


def _major_aus_erg(e: dict) -> int:
    job = e.get("_job", "")
    if "__g13__" in job:
        return 13
    if "__g10__" in job:
        return 10
    return int(e.get("gurobi_major", 10))


def entscheide_g10_g13(erg_v: list[dict], instanzen: list[str] | None = None) -> dict:
    """Deterministische Wahl zwischen Standard G10 und G13 auf Basis der gepaarten Check-Läufe."""
    je: dict[str, dict[int, dict]] = {}
    for e in erg_v:
        je.setdefault(e["instanz"], {})[_major_aus_erg(e)] = e
    liste = instanzen or sorted(je)
    paare = []
    for i in liste:
        if 10 not in je.get(i, {}) or 13 not in je.get(i, {}):
            continue
        e10, e13 = je[i][10], je[i][13]
        lb10 = P._wv(e10, "BDD3", "gap_lb_prozent")
        lb13 = P._wv(e13, "BDD3", "gap_lb_prozent")
        ub10 = P._wv(e10, "BDD3", "gap_ub_prozent")
        ub13 = P._wv(e13, "BDD3", "gap_ub_prozent")
        t10 = P._wv(e10, "BDD3", "zeit_s")
        t13 = P._wv(e13, "BDD3", "zeit_s")
        if None in (lb10, lb13, ub10, ub13, t10, t13):
            continue
        if lb13 < lb10 - 0.05 or (abs(lb13 - lb10) <= 0.05 and t13 <= 0.90 * t10):
            sieger = "G13"
        elif lb10 < lb13 - 0.05 or (abs(lb13 - lb10) <= 0.05 and t10 <= 0.90 * t13):
            sieger = "G10"
        else:
            sieger = "gleich"
        paare.append(dict(instanz=i, lb10=lb10, lb13=lb13, ub10=ub10, ub13=ub13, t10=t10, t13=t13, sieger=sieger))

    n = len(paare)
    if n < len(liste):
        return dict(wahl="G10", major=10, vollstaendig=False, n_paare=n, soll=len(liste),
                    begruendung=f"unvollständig ({n}/{len(liste)} Paare) -> Standard G10", paare=paare)

    mean_lb10 = statistics.mean(p["lb10"] for p in paare)
    mean_lb13 = statistics.mean(p["lb13"] for p in paare)
    mean_ub10 = statistics.mean(p["ub10"] for p in paare)
    mean_ub13 = statistics.mean(p["ub13"] for p in paare)
    siege_g13 = sum(1 for p in paare if p["sieger"] == "G13")
    siege_g10 = sum(1 for p in paare if p["sieger"] == "G10")
    min_siege = max(1, (3 * n + 3) // 4)  # bei n=8: 6 von 8

    k1_mehrheit = siege_g13 >= min_siege
    k2_lb_vorteil = (mean_lb10 - mean_lb13) >= 0.25
    k3_ub_ok = mean_ub13 <= mean_ub10 + 0.10

    if k1_mehrheit and k2_lb_vorteil and k3_ub_ok:
        wahl, major = "G13", 13
        grund = (f"G13 klar besser: {siege_g13}/{n} Siege (>= {min_siege}), "
                 f"Ø LB {mean_lb13:.2f}% vs. {mean_lb10:.2f}% (Δ -{mean_lb10 - mean_lb13:.2f} pp >= 0,25), "
                 f"Ø UB {mean_ub13:.2f}% vs. {mean_ub10:.2f}%")
    else:
        wahl, major = "G10", 10
        grund = (f"Standard G10: G13-Kriterien nicht alle erfüllt "
                 f"(Siege {siege_g13}/{n} [>= {min_siege}: {k1_mehrheit}], "
                 f"ΔLB {mean_lb10 - mean_lb13:+.2f} pp [>= 0,25: {k2_lb_vorteil}], "
                 f"UB {mean_ub13:.2f}% vs. {mean_ub10:.2f}% [ok: {k3_ub_ok}])")

    return dict(
        wahl=wahl, major=major, vollstaendig=True, n_paare=n, soll=len(liste),
        siege_g13=siege_g13, siege_g10=siege_g10, min_siege=min_siege,
        mean_lb10=mean_lb10, mean_lb13=mean_lb13, delta_lb=mean_lb10 - mean_lb13,
        mean_ub10=mean_ub10, mean_ub13=mean_ub13,
        k1_mehrheit=k1_mehrheit, k2_lb_vorteil=k2_lb_vorteil, k3_ub_ok=k3_ub_ok,
        begruendung=grund, paare=paare,
    )


def schreibe_vergleich(suite: Path, r: dict) -> None:
    (suite / "vergleich_g10_g13.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    z = [
        f"# Vorab-Check G10 vs. G13 ({suite.name})",
        "",
        "Verschränkt bei gleicher Last (`P = 16`, 8 × G10 + 8 × G13 gleichzeitig, `BDD3 K3`, Seed 0, `paper_root` 1 h).",
        "",
        "| Instanz | G10 LB % | G13 LB % | G10 UB % | G13 UB % | G10 Zeit | G13 Zeit | Sieger |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for p in r["paare"]:
        z.append(f"| {p['instanz']} | {_f(p['lb10'])} | {_f(p['lb13'])} | {_f(p['ub10'])} | {_f(p['ub13'])} | "
                 f"{_f(p['t10'], 0)} s | {_f(p['t13'], 0)} s | {p['sieger']} |")
    if r.get("vollstaendig"):
        z.append(f"| **Mittel ({r['n_paare']})** | **{_f(r['mean_lb10'])}** | **{_f(r['mean_lb13'])}** | "
                 f"**{_f(r['mean_ub10'])}** | **{_f(r['mean_ub13'])}** | – | – | "
                 f"G13 {r['siege_g13']}/{r['n_paare']}, G10 {r['siege_g10']}/{r['n_paare']} |")
    z += ["", f"- **Entscheidung für S1b:** **`{r['wahl']}`**", f"- **Begründung:** {r['begruendung']}", ""]
    (suite / "VERGLEICH_G10_G13.md").write_text("\n".join(z), encoding="utf-8")


def anlegen(a) -> Path:
    jetzt = dt.datetime.now().astimezone()
    suite = P.ERGEBNISSE / f"{jetzt:%Y%m%d-%H%M%S}_{a.label}"
    inst_s1b = P.INSTANZEN if a.instanzen == ["alle"] else a.instanzen
    inst_chk = CHECK8 if a.check_instanzen == ["check8"] else a.check_instanzen
    meta = dict(
        start=jetzt.isoformat(timespec="seconds"),
        befehl=" ".join(sys.argv),
        instanzen=inst_s1b,
        instanzen_check=inst_chk,
        saaten=[int(a.seed)],
        konfig=a.konfig,
        zeit_b=P.ZEIT_B,
        python_g10=os.path.abspath(a.python_g10),
        python_g13=os.path.abspath(a.python_g13),
        python=platform.python_version(),
        gurobi="10.0.3 vs 13.x",
        rechner=dict(system=platform.platform(), cpu=platform.machine(), kerne=os.cpu_count()),
    )
    suite.mkdir(parents=True)
    (suite / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    jv = jobs_check(suite, meta)
    print(f"Suite {suite.relative_to(P.CFLS)}: Vorab-Check mit {len(jv)} Aufträgen angelegt; "
          f"S1b ({len(inst_s1b)} Instanzen, {a.konfig}) folgt automatisch mit dem Gewinner.")
    return suite


def starten(a) -> None:
    suite = Path(a.suite).resolve()
    meta = json.loads((suite / "meta.json").read_text(encoding="utf-8"))
    log = suite / "lauf.log"
    py_map = {10: meta["python_g10"], 13: meta["python_g13"]}

    jv = jobs_check(suite, meta)
    if not a.fortsetzen and any(P.fertig(j) for j in jv + list((suite / "B").glob("*"))):
        sys.exit("Suite enthält fertige Aufträge: mit --fortsetzen starten")

    print("Phase 1: Vorab-Check G10 vs. G13 (verschränkt, gleiche Last)", flush=True)
    _ausfuehren_mit_py(jv, py_map, a.parallel, log)
    if not all(P.fertig(j) for j in jv):
        P.urteil(suite, "G10_VS_G13", "halt unvollständige Vorab-Check-Aufträge")
        return
    r = entscheide_g10_g13(P.lesen(suite / "V"), meta["instanzen_check"])
    schreibe_vergleich(suite, r)
    P.urteil(suite, "G10_VS_G13", f"wahl={r['wahl']} siege_g13={r.get('siege_g13')}/{r['n_paare']} "
             f"lb10={r.get('mean_lb10', float('nan')):.2f} lb13={r.get('mean_lb13', float('nan')):.2f}")

    if a.nur_check:
        print(f"fertig (nur Check): {suite / 'VERGLEICH_G10_G13.md'}", flush=True)
        return

    major = int(r["major"])
    print(f"Phase 2: S1b (Tab. 2, {len(meta['instanzen'])} Instanzen, {meta['konfig']}, {r['wahl']})", flush=True)
    jb = jobs_s1b(suite, meta, major)
    _ausfuehren_mit_py(jb, py_map, a.parallel, log)
    P.bericht(suite)
    if not all(P.fertig(j) for j in jb):
        P.urteil(suite, "S1b", f"halt unvollständige Tab.-2-Aufträge ({r['wahl']})")
        return
    eb = P.lesen(suite / "B")
    n_gel = sum(1 for e in eb if e.get("geloest"))
    P.urteil(suite, "S1b", f"solver={r['wahl']} K*={meta['konfig']} tab2={n_gel}/{len(jb)}"
             + ("" if n_gel >= len(jb) - 2 else " (unter Ziel 14/16, kein Halt)"))
    print(f"fertig: {suite / 'VERGLEICH_G10_G13.md'} & {suite / 'ERGEBNIS.md'}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("anlegen")
    q.add_argument("--label", default="s1b_g10_g13")
    q.add_argument("--python-g10", required=True)
    q.add_argument("--python-g13", required=True)
    q.add_argument("--konfig", choices=["K1", "K2", "K3"], default="K3")
    q.add_argument("--seed", type=int, default=0)
    q.add_argument("--check-instanzen", nargs="+", default=["check8"])
    q.add_argument("--instanzen", nargs="+", default=["alle"])
    q = sub.add_parser("starten")
    q.add_argument("suite")
    q.add_argument("--parallel", type=int, default=16)
    q.add_argument("--fortsetzen", action="store_true")
    q.add_argument("--nur-check", action="store_true")
    a = p.parse_args()
    if a.cmd == "anlegen":
        anlegen(a)
    else:
        starten(a)


if __name__ == "__main__":
    main()
