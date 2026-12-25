"""Stufen S0 und S2 des CFL-S-Gesamtpakets (Plan `today/plan-cfls-replikation.md` §8). S1 (Replikation BDD3) steht
in `cfls.paket` (`anlegen`, `starten`). S3, S4, Hauptlauf und Orakel-Wechsel laufen seit 25.12.2026 über
`cfls.paket_c` (Paket C; der alte Entwurf hier ist entfernt). Alle Regeln, Maße und Schwellen sind vorab festgelegt.

  python -m cfls.stufen s0 <suite> --frei-gb <GB> [--orakel-threads 16]
  python -m cfls.stufen s2 <suite> [--parallel P]
  python -m cfls.stufen bericht <suite>                               # HAUPTLAUF.md (S2)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

from cfls import wirt  # noqa: F401  (setzt die Pfade zu BDD3/SSLP und BDD3/PROX)
from cfls.paket import CFLS, INSTANZEN, _job, _n, _sgm, ausfuehren, fertig, lesen, urteil

PROX = CFLS.parent / "PROX"

# ---- Mengen (Plan §8.1): Block 1 = Paper, 2 = Lernen, 3 = Entwicklung, 4 = Test (frisch)
MENGEN = {"P": list(INSTANZEN), "L": [f"{i}-b2" for i in INSTANZEN], "E": [f"{i}-b3" for i in INSTANZEN],
          "T": [f"{i}-b4" for i in INSTANZEN]}
RAUCH_S0 = "cap134-b3"                            # aus E; auf T rechnet vor dem Hauptlauf niemand
# ---- S0
P_MAX, SPEICHER_ANTEIL, WACHSTUM = 60, 0.7, 2.0
ZEIT_PROBE = 600.0
# ---- S2 (Kandidaten nur aus C&L: R1 = LBC wie SSLP, R2 = K 20 wie SNIP)
R_KAND = {"R1": dict(K=10, delta=0.5), "R2": dict(K=20, delta=0.5)}
ZEIT_EICH, R2_FAKTOR, UB_TOL = 7200.0, 0.95, 0.01
ZIEL = 0.01                                       # Ziel 1 % wie Paper Tab. 2 (S3, S4, Hauptlauf: `cfls.paket_c`)

# ---- nur Rauchtest auf dem Mac (synthetische Instanzen, kurze Zeiten); auf der WS08 nie setzen
if os.environ.get("CFLS_RAUCH_MENGEN"):
    MENGEN = json.loads(os.environ["CFLS_RAUCH_MENGEN"])
    RAUCH_S0 = MENGEN["E"][0]
    ZEIT_PROBE = ZEIT_EICH = float(os.environ.get("CFLS_RAUCH_ZEIT", "60"))


def _lade(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _schreibe(p: Path, d: dict) -> None:
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _zeit(e: dict, kappe: float) -> float:
    return float(e["zeit"]) if e.get("geloest") else kappe


def _kern_auftrag(verfahren: str, instanz: str, zeit: float, **kw) -> dict:
    return dict(verfahren=verfahren, instanz=instanz, seed=0, zeit=zeit, ziel=ZIEL, **kw)


# ---------------------------------------------------------------- S0
def s0(a) -> None:
    suite = Path(a.suite).resolve()
    from bdd3_cfls.data import load_bodur
    from bdd3_cfls.orakel import load_orakel
    n_daten, fehlt = 0, []
    for menge, namen in MENGEN.items():
        for name in namen:
            inst, _ = load_bodur(name)                  # prüft SHA-256 der Rohdatei
            n_daten += 1
            if menge in ("P", "E", "T") and load_orakel(inst).value is None:
                fehlt.append(name)
    print(f"S0: {n_daten} Instanzen geladen (SHA geprüft), Orakel fehlt für {len(fehlt)}", flush=True)
    if fehlt:                                           # sequentiell: orakel.json wird je Instanz neu geschrieben
        r = subprocess.run([sys.executable, "-m", "bdd3_cfls.cli", "orakel", *fehlt, "--time-limit", "3600",
                            "--threads", str(a.orakel_threads), "--out", str(suite / "S0" / "orakel")], cwd=PROX)
        if r.returncode != 0:
            urteil(suite, "S0", f"halt Orakel-Rechnung Rückgabe {r.returncode}")
            return
        noch = [n for n in fehlt if load_orakel(load_bodur(n)[0]).value is None]
        if noch:
            urteil(suite, "S0", f"halt Orakel ohne Optimum: {','.join(noch)}")
            return
    jobs = [_job(suite / "S0" / f"{_n(RAUCH_S0)}__bdd3_K2", dict(verfahren="bdd3", instanz=RAUCH_S0, seed=0, konfig="K2",
                                                                 ressourcen="smoke_original", arm="bdd3")),
            _job(suite / "S0" / f"{_n(RAUCH_S0)}__rls", _kern_auftrag("rls", RAUCH_S0, ZEIT_PROBE, arm="rls", K=10)),
            _job(suite / "S0" / f"{_n(RAUCH_S0)}__nlrb_orakel",
                 _kern_auftrag("nlrb", RAUCH_S0, ZEIT_PROBE, arm="nlrb_orakel", modell=None))]
    codes = ausfuehren(jobs, 3, suite / "lauf.log")
    if any(c != 0 for c in codes.values()) or not all(fertig(j) for j in jobs):
        urteil(suite, "S0", f"halt Speicherprobe: Rückgaben {codes}")
        return
    spitzen = {j.name: float(_lade(j / "ergebnis.json").get("peak_rss_mib") or 0.0) for j in jobs}
    spitze_gb = max(spitzen.values()) / 1024.0
    P = max(1, min(P_MAX, math.floor(SPEICHER_ANTEIL * a.frei_gb / (WACHSTUM * max(spitze_gb, 0.25)))))
    _schreibe(suite / "s0.json", dict(n_daten=n_daten, orakel_neu=fehlt, spitzen_mib=spitzen, frei_gb=a.frei_gb,
                                      parallel=P))
    urteil(suite, "S0", f"ok P={P} spitze={spitze_gb:.2f}GB")


# ---------------------------------------------------------------- S2
def s2(a) -> None:
    suite = Path(a.suite).resolve()
    jobs = [_job(suite / "S2" / f"{_n(i)}__{r}", _kern_auftrag("rls", i, ZEIT_EICH, arm=r, **kw))
            for i in MENGEN["E"] for r, kw in R_KAND.items()]          # je Instanz beide Kandidaten nebeneinander
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    erg = lesen(suite / "S2")
    if len(erg) < len(jobs):
        urteil(suite, "S2", f"halt {len(jobs) - len(erg)} Aufträge ohne Ergebnis")
        return
    falsch = [e["_job"] for e in erg if e.get("geloest") and e.get("optimum")
              and abs(e["ub"] - e["optimum"]) > UB_TOL * abs(e["optimum"])]
    if falsch:
        urteil(suite, "S2", f"halt UB weicht vom Orakel ab: {','.join(falsch)}")
        return
    sgm = {r: _sgm([_zeit(e, ZEIT_EICH) for e in erg if e["arm"] == r]) for r in R_KAND}
    wahl = "R2" if sgm["R2"] <= R2_FAKTOR * sgm["R1"] else "R1"
    _schreibe(suite / "s2.json", dict(wahl=wahl, kandidat=R_KAND[wahl], sgm=sgm,
                                      geloest={r: sum(1 for e in erg if e["arm"] == r and e.get("geloest")) for r in R_KAND},
                                      regel=f"R2 nur, wenn SGM(R2) <= {R2_FAKTOR} · SGM(R1)"))
    urteil(suite, "S2", f"RLS={wahl} sgm_R1={sgm['R1']:.1f} sgm_R2={sgm['R2']:.1f}")


# ---------------------------------------------------------------- S3 Freigabe
def bericht(a) -> None:
    suite = Path(a.suite).resolve()
    z = [f"# CFL-S-Gesamtpaket {suite.name}: S2 (S3, S4 und Hauptlauf: `cfls.paket_c`)", ""]
    if (suite / "URTEIL.txt").exists():
        z += ["## Urteile", "", "```", *(suite / "URTEIL.txt").read_text(encoding="utf-8").splitlines(), "```", ""]
    for name, datei in (("S2 Eichung RLS", "s2.json"),):
        if (suite / datei).exists():
            z += [f"## {name}", "", "```json", (suite / datei).read_text(encoding="utf-8"), "```", ""]
    (suite / "HAUPTLAUF.md").write_text("\n".join(z) + "\n", encoding="utf-8")
    print(suite / "HAUPTLAUF.md")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("s0")
    q.add_argument("suite")
    q.add_argument("--frei-gb", type=float, required=True)
    q.add_argument("--orakel-threads", type=int, default=16)
    q = sub.add_parser("s2")
    q.add_argument("suite")
    q.add_argument("--parallel", type=int, default=48)
    q = sub.add_parser("bericht")
    q.add_argument("suite")
    a = p.parse_args()
    dict(s0=s0, s2=s2, bericht=bericht)[a.cmd](a)


if __name__ == "__main__":
    main()
