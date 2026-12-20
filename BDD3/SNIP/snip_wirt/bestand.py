"""Prüft die Daten des SNIP-Replikationspakets vor S1."""
import hashlib
import json

from snip_wirt.wirt import FOKUS, SNIP


def pruefen():
    daten = SNIP / "daten"
    dateien = json.loads((daten / "manifest.json").read_text(encoding="utf-8"))["dateien"]
    manifest = {d["pfad"]: d["sha256"] for d in dateien}
    namen = ["Scenarios.txt", "psi_reformat.txt"]
    namen += [f"{art}_instance{i}.txt" for art in ("int", "nonint") for i in range(5)]
    pfade = [f"chen_luedtke/Instances_SNIP/{n}" for n in namen]
    pfade += [f"chen_luedtke/Results_in_the_paper/{n}_3_{v}.txt" for n in FOKUS
              for v in ("BendersBnC", "IterRstrLag_0.5_20_True_0.1_0.01_True")]
    fehler = []
    for p in pfade:
        datei = daten / p
        if not datei.is_file() or hashlib.sha256(datei.read_bytes()).hexdigest() != manifest.get(p):
            fehler.append(p)
    return fehler


if __name__ == "__main__":
    import gurobipy

    fehler = pruefen()
    version = gurobipy.gurobi.version()
    print(f"URTEIL S0 {'halt' if fehler or version != (10, 0, 3) else 'bereit'} Gurobi={version} Dateien={fehler}")
    raise SystemExit(bool(fehler or version != (10, 0, 3)))
