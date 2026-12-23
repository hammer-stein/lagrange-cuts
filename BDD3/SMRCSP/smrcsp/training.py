"""S3a/b für SMRCSP: Lernpfade, Bezugspunkt y* und Netze Bauform C über die gemeinsame Kette `netz_sslp.kette`
(Regeln wie SSLP: U-B, `szen0`, Saaten 1–3, Nachschärfen 913, u-Kappe, Modellwahl Durchgang 2 bei T2 und T7).

Problemeigen sind nur Lernmenge L / Prüfmenge (`paket_c.MENGEN`) und der Bezugspunkt y*: die beste ganzzahlige
Lösung des eigenen Wirts RLS* + B&C (`wirt.rls`, 7200 s, Ziel 0,01 %), exakt nachgerechnet (Gegenprobe
cᵀy* + Σ_s p_s Q_s(y*) = obere Schranke des B&C, 1e-6 relativ). Begründung (Probe 22.12.): Auf der Klasse 10/20/10/100
weist die EF in 3600 s nur 5/24, RLS* 14/24 Optima nach (S2); ein Halt ohne Nachweis würde die schweren Lerninstanzen
verlieren, die die echten λ*-Labels tragen. y* dient nur als binärer Bezugspunkt mit exaktem Q_s (Gültigkeit der
Höhen hängt nicht an der Optimalität); die Restlücke steht in `L_bnc/<name>.json`. Die zwölf B&C laufen parallel
(je 1 Thread) und gleichzeitig mit den Lernpfaden.

Aufruf (aus BDD3/SMRCSP, Python aus ../SSLP/.venv-g10):
  python -m smrcsp.training <suite> --torch-python <python mit torch> [--parallel 12]
Ergebnis: <suite>/modelle.json ({"1": {"modell": …, …}, "2": …, "3": …}) für `paket_c kette` (S3 → S4 → Hauptlauf).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np

from smrcsp import paket_c

BNC_ZEIT = 7200.0


def optimum(name: str, aus: Path, zeit: float = BNC_ZEIT):
    """(Instanz, y*) aus RLS* + B&C mit Gegenprobe über den Nachbau-Wirt; schreibt `aus/<name>.json`."""
    from sslp_wirte.modell import umgebung
    from sslp_wirte.problem import laden
    from smrcsp import wirt
    aus.mkdir(parents=True, exist_ok=True)
    ic = laden(name)
    r = wirt.rls(ic, zeit)
    b = r["bnc"]
    if b["x_ub"] is None:
        raise RuntimeError(f"{name}: B&C ohne ganzzahlige Lösung")
    y = np.rint(np.asarray(b["x_ub"], float))
    env = umgebung(1)
    try:
        q = [ic.szenario(s, env).rekurs_exakt(y) for s in range(ic.S)]
    finally:
        env.dispose()
    wert = float(ic.c @ y + ic.p @ np.asarray(q))
    if not np.isclose(wert, b["ub_exakt"], rtol=1e-6, atol=1e-6):
        raise RuntimeError(f"{name}: Gegenprobe {wert} gegen obere Schranke {b['ub_exakt']}")
    luecke = (wert - b["schranke"]) / max(abs(wert), 1e-9)
    (aus / f"{name}.json").write_text(json.dumps(dict(wert=wert, schranke=b["schranke"], luecke=luecke,
                                                      optimal=b["optimal"], zeit=r["gesamtzeit"], y=y.tolist()),
                                                 default=float), encoding="utf-8")
    return ic, y


def _bezug_job(suite: Path, name: str, zeit: float) -> None:
    """Eigener Prozess: y* rechnen und als Bezugspunkt der Kette ablegen (`L_optima/<name>.npz`)."""
    from netz_sslp import kette
    ziel = suite / "L_optima" / f"{name}.npz"
    if ziel.exists():
        return
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ic, y = optimum(name, suite / "L_bnc", zeit)
    kette.bezugspunkt(ziel, ic, y)


def bezugspunkte(suite: Path, namen: list[str], parallel: int, zeit: float) -> None:
    import sys
    from concurrent.futures import ThreadPoolExecutor

    def eins(n: str) -> None:
        if (suite / "L_optima" / f"{n}.npz").exists():
            return
        log = suite / "L_bnc" / f"{n}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            subprocess.run([sys.executable, "-m", "smrcsp.training", str(suite), "--bezug", n, "--zeit", str(zeit)],
                           cwd=paket_c.WURZEL, stdout=fh, stderr=subprocess.STDOUT, check=True,
                           env=dict(os.environ, PYTHONUNBUFFERED="1"))

    with ThreadPoolExecutor(max(1, parallel)) as pool:
        list(pool.map(eins, namen))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("suite", type=Path)
    ap.add_argument("--torch-python", type=Path)
    ap.add_argument("--parallel", type=int, default=12)
    ap.add_argument("--bezug", help="intern: nur y* dieser Lerninstanz")
    ap.add_argument("--zeit", type=float, default=BNC_ZEIT)
    a = ap.parse_args()
    if a.bezug:
        _bezug_job(a.suite.resolve(), a.bezug, a.zeit)
        return
    if a.torch_python is None:
        raise SystemExit("--torch-python fehlt")
    import gurobipy as gp
    if gp.gurobi.version()[:3] != (10, 0, 3):
        raise SystemExit("Trainingstreiber braucht Gurobi 10.0.3")
    py = os.path.abspath(a.torch_python)
    subprocess.run([py, "-c", "import torch, numpy"], check=True)
    from netz_sslp import kette
    suite = a.suite.resolve()
    suite.mkdir(parents=True, exist_ok=True)
    namen, valid = paket_c.namen("L"), tuple(paket_c.name(s) for s in paket_c.MENGEN["VALID"])
    rauch = paket_c.RAUCH
    zeit_bnc = 120.0 if rauch else BNC_ZEIT
    zeit_pfad = 30.0 if rauch else kette.ZEIT_PFAD
    try:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as ex:            # y* und Lernpfade gleichzeitig (je 1 Thread je Prozess)
            fs = [ex.submit(bezugspunkte, suite, namen, a.parallel, zeit_bnc),
                  ex.submit(kette.erfassen, suite / "L_pfade", namen, a.parallel, zeit_pfad)]
            for f in fs:
                f.result()
        modelle = kette.kette(suite, namen, valid, lambda n: optimum(n, suite / "L_bnc", zeit_bnc), "SMRCSP", py,
                              a.parallel, 1, zeit=zeit_pfad, rauch=rauch)
    except Exception as exc:
        print(f"URTEIL S3b halt {exc}", flush=True)
        raise
    print(f"URTEIL S3b ok {suite / 'modelle.json'} ({', '.join(sorted(modelle))})", flush=True)


if __name__ == "__main__":
    main()
