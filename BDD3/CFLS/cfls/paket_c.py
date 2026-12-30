"""Paket C für CFL-S, zweigeteilt (Nutzerentscheid 26.12.2026): Teil 1 Lerndaten + Potenzialprobe, Teil 2 Training →
S3 → S4 → Hauptlauf. Erstfassung 25.12.2026.

Wie FMCND (`BDD3/FMCND/fmcnd/paket_c.py`) auf dem gemeinsamen Treiber `netz_sslp.paket_c`; hier nur der CFL-S-Wirt
(`cfls.wirt`) und die Pipeline. Ersetzt S3, S4, Hauptlauf und Orakel-Wechsel aus `cfls.stufen`/`cfls.wechsel` (alter
Entwurf: Orakel-Wechsel im Hauptlauf, NLrb mit K = 10 gegen RLS* mit K = 20, Lernpfade mit K = 10).

Festgelegt:
- K* = K3 für BDD3 (Paket A: `bdd3_extensions`, δ₀ = 0,001; Nutzerentscheid nach dem 1-h-Check 22.12., 8/8 gegen K1),
  RLS* = R2 aus Paket B (`s2.json`: K = 20, δ = 0,5, α = 1, Frühabbruch), Gurobi 10.0.3, Ziel 1 %.
- NLrb Bauform C mit K, δ von RLS*; Lernpfade ebenso (`kette.erfassen(konfig=…)`).
- Mengen (Plan §8.1): L = Block 2 (`-b2`, 16; Prüfmenge cap101/111/121/131-b2), E = Block 3 (`-b3`, 16), P = Block 1
  (16, Paper), T = Block 4 (`-b4`, 16, frisch). Zeitgrenze S3 und Probe 7200 s wie S2, Hauptlauf 10 h wie Tab. 2.
- Potenzialprobe (Teil 1) auf 6 E-Instanzen (27.12.: 6 reichen; 26.12. kurz 12): je Gruppe 101–124 leicht bis schwer (für eine grobe
  Aussage; die Gruppe 131–134 bleibt wegen der Orakelkosten der größten Instanzen draußen), ausgewertet mit
  Paper-Regel und Orakel-Wechsel; danach Halt, Teil 2 nur auf Wort des Nutzers.
- S3: Paper-Regel, NLrb Saat 1 gegen RLS* auf E: Faktor ≤ 0,90 und mindestens 9/16 schneller (vorab im CFL-S-Plan
  §8, Mehrheit), Schranken verträglich.
- Hauptlauf: P und T × {BDD3 K3, RLS*, NLrb Saat 1–3}; Bericht je Menge gegen RLS* (Hauptbezug) und BDD3.

  python -m cfls.paket_c anlegen --paket-b <suite B>                              legt ergebnisse/<zeit>_paket_c an
  python -m cfls.paket_c teil1 <suite> --parallel P                              Lerndaten + Potenzialprobe, Halt
  python -m cfls.paket_c teil2 <suite> --torch-python <py> --parallel P          nur auf Wort des Nutzers
  python -m cfls.paket_c orakel <suite> --parallel P                             nur auf Wort des Nutzers
  Rückfall nach `URTEIL S3 halt`: probe/kette <suite> --variante ersatz; Einzelstufen potenzial, training, s3, s4,
  haupt, kette (fortsetzbar).
Rauchtest auf dem Mac: CFLS_RAUCH=1 (synthetische Kleinstinstanzen, kurze Zeiten, Tore nur mechanisch; auf der WS08
nie setzen).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import math
import os
import sys
from dataclasses import asdict
from pathlib import Path

CFLS = Path(__file__).resolve().parents[1]
BDD3 = CFLS.parent
for _p in (BDD3 / "SSLP", BDD3 / "PROX", CFLS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from netz_sslp import paket_c as K  # noqa: E402

from cfls.paket import ERGEBNISSE, INSTANZEN  # noqa: E402

RAUCH = bool(os.environ.get("CFLS_RAUCH"))
ZIEL = 0.01
BDD3_KONFIG = "K3"
# Probe: je Gruppe 101–124 leicht bis schwer nach der Wandzeit von R2 in S2 (6; Nutzerentscheid 27.12.: 6 reichen)
POTENZIAL = ["cap101-b3", "cap104-b3", "cap111-b3", "cap121-b3", "cap122-b3", "cap123-b3"]


def _syn(seed: int, n: int = 6, m: int = 8, S: int = 4) -> str:
    return f"synthetic_n{n}_m{m}_S{S}_seed{seed}"


if RAUCH:
    MENGEN = dict(L=[_syn(3), _syn(9, 5, 7, 5)], VALID=(_syn(3),), E=[_syn(11), _syn(12)], POT=[_syn(11)],
                  HAUPT={"P": [_syn(21)], "T": [_syn(22)]})
else:
    MENGEN = dict(L=[f"{i}-b2" for i in INSTANZEN], VALID=("cap101-b2", "cap111-b2", "cap121-b2", "cap131-b2"),
                  E=[f"{i}-b3" for i in INSTANZEN], POT=POTENZIAL,
                  HAUPT={"P": list(INSTANZEN), "T": [f"{i}-b4" for i in INSTANZEN]})


class CWirt(K.Wirt):
    MODUL = "cfls.paket_c"
    WURZEL = CFLS
    E = MENGEN["E"]
    HAUPT = MENGEN["HAUPT"]
    POTENZIAL = MENGEN["POT"]
    ARME_HAUPT = ("bdd3", "rls", *K.SAATEN)
    ZEIT = 120.0 if RAUCH else 7200.0
    ZEIT_HAUPT = 120.0 if RAUCH else 36000.0
    RAUCHZEIT = 60.0 if RAUCH else 600.0
    FREI_Q, FREI_SIEGE = (math.inf, 0) if RAUCH else (0.90, 9)
    S3_SCHLECHT = math.inf if RAUCH else 1.5   # Orakel-Wechsel statt Schwelle (Nutzerentscheid 30.12.2026)
    POT_Q = math.inf if RAUCH else 0.90
    ORAKEL_WAND = 900.0 if RAUCH else 12 * 3600.0
    RAUCH = RAUCH

    def __init__(self, rls: dict | None = None):
        self.rk = dict(K=20, delta=0.5) if rls is None else dict(rls)

    def rls_konfig(self, zeit: float, voll: bool) -> dict:
        from sslp_wirte.cl import KonfigCL
        return asdict(KonfigCL(K=self.rk["K"], delta=self.rk["delta"], zeitlimit=zeit, mip=True, newn=True,
                               early=not voll, threads=1))

    def nlrb_konfig(self, zeit: float, voll: bool, sigma: float | None = None) -> dict:
        """Bauform C (`reih_zent_b0.05`) mit K, δ von RLS*; Netz auf der Wirtsuhr bzw. Orakel (Uhr ohne Orakel)."""
        from reihung.lauf import konfig
        from reihung.wirt import KonfigR
        kw = konfig(f"reih_zent_b0.05_s{0.0 if sigma is None else sigma:g}", zeit)
        kw.update(K=self.rk["K"], delta=self.rk["delta"], paper_stopp=not voll, threads=1)
        if sigma is None:
            kw.update(vorschlag_uhr=True, wand_max=zeit)
        else:
            kw.update(wand_max=self.ORAKEL_WAND, orakel_pool=self.ORAKEL_POOL)
            if RAUCH:
                kw.update(orakel_budget=10.0)
        return asdict(KonfigR(**kw))

    def anderer_auftrag(self, arm: str, n: str, zeit: float) -> dict:
        """BDD3 K3: volle Paper-Ressourcen (10 h) nur im Hauptlauf, sonst Rauch-Ressourcen mit `zeit` als Budget."""
        if arm != "bdd3":
            raise ValueError(f"unbekannter Arm {arm}")
        if zeit >= 36000.0 and not RAUCH:
            return dict(konfig=BDD3_KONFIG, ressourcen="paper_full", seed=0)
        return dict(konfig=BDD3_KONFIG, ressourcen="smoke_original", budget_rauch=zeit, seed=0)

    def laden(self, name: str):
        from cfls.wirt import InstanzCFLS
        return InstanzCFLS.laden(name)

    def zustand(self, ic):
        from cfls.wirt import zustand
        return zustand(ic, 1, 0)

    def cuts_speichern(self, z, datei: Path) -> None:
        from cfls.wirt import cuts_speichern
        cuts_speichern(z, datei)

    def baum(self, ic, cuts: list, anzahl: int, budget: float, log: Path, lb: float) -> dict:
        """B&C wie `wirt.branch_and_cut` (Ziel 1 %, exakt bewertete UB) auf dem Master (mit Gesamtkapazitätszeile) aus
        den ersten `anzahl` Zeilen; vorher Prüfung, dass dessen LP-Wert die LB des Stands ist."""
        from types import SimpleNamespace
        import gurobipy as gp
        from cfls.wirt import Master, Szenario, branch_and_cut
        env = gp.Env(empty=True)
        env.setParam("OutputFlag", 0)
        env.setParam("Threads", 1)
        env.setParam("Seed", 0)
        env.start()
        ms = Master(ic, env)
        for s, _art, a, b, rhs in cuts[:anzahl]:
            ms.cut_einfuegen(s, a, b, rhs)
        lp = ms.loesen()[0]
        if not math.isclose(lp, lb, rel_tol=1e-6, abs_tol=1e-6):
            raise RuntimeError(f"Stand mit {anzahl} Zeilen hat LP-Wert {lp}, erwartet {lb}")
        z = SimpleNamespace(inst=ic, master=ms, szen=[Szenario(ic, s, env) for s in range(ic.S)])
        b = branch_and_cut(z, budget, ziel=ZIEL, log=str(log))
        return dict(optimal=bool(b["optimal"]), zeit=b["zeit"], wert=b["ub_exakt"], schranke=b["schranke"],
                    status=b["status"], knoten=b["knoten"], luecke=b["luecke"], mipsol=b["mipsol"], cuts=b["cuts"])

    def fingerabdruck(self, name: str) -> str:
        import numpy as np
        roh = self.laden(name).roh
        h = hashlib.sha256(name.encode())
        for f in ("f", "u", "c", "r_raw", "d", "p"):
            h.update(np.ascontiguousarray(np.asarray(getattr(roh, f), float)).tobytes())
        h.update(repr((float(roh.D_raw), float(roh.D_max))).encode())
        return h.hexdigest()

    def anderer_arm(self, job: dict, ordner: Path) -> dict | None:
        """BDD3 K3 (Rahmaniani et al. 2020, `bdd3_cfls`) mit eigenem Ablauf und Baum."""
        if job["arm"] != "bdd3":
            return None
        from cfls.auftrag import bdd3
        r = bdd3(dict(job), ordner)
        K.schreiben(ordner / "bdd3.json", r)
        return dict(instanz=job["instanz"], arm="bdd3", paper="ende", zeitlimit=float(job["zeit"]),
                    abbruch=r["status"], lp_schranke=None, vorschlaege=None, vorschlag_zeit=None,
                    kandidaten={"ende": dict(gesamt=r["zeit"], optimal=bool(r["geloest"]), wert=r["ub"],
                                             schranke=r["lb"], luecke=r["luecke"], status=r["status"])})

    def code(self) -> dict:
        return {f: K.sha(CFLS / "cfls" / f) for f in ("wirt.py", "merkmale.py", "paket_c.py", "auftrag.py")}


def wirt(suite: Path | None = None) -> CWirt:
    if suite is None or not (suite / "eingaben.json").exists():
        return CWirt()
    return CWirt(rls=K.lesen(suite / "eingaben.json")["rls_konfig"])


# ---------------------------------------------------------------------------------------------------- Stufen
def anlegen(paket_b: Path, label: str) -> Path:
    b = K.lesen(paket_b / "s2.json")
    if b.get("wahl") not in ("R1", "R2") or not b.get("kandidat"):
        raise RuntimeError(f"Paket B ohne gültige Wahl: {b.get('wahl')}")
    suite = ERGEBNISSE / f"{dt.datetime.now():%Y%m%d-%H%M%S}_{label}"
    suite.mkdir(parents=True)
    K.schreiben(suite / "eingaben.json", dict(
        bdd3=BDD3_KONFIG, rls=b["wahl"], rls_konfig=dict(K=int(b["kandidat"]["K"]), delta=float(b["kandidat"]["delta"])),
        paket_b=str(paket_b), rauch=RAUCH, regel_b=b.get("regel"),
        begruendung_bdd3="K3: Paket A S1a d = 1,893 (vor K1 2,222), 1-h-Check 22.12. K3 8/8 gegen K1, Nutzerentscheid"))
    print(suite)
    return suite


def _bezug(name: str, ordner: Path) -> None:
    """y* einer Lerninstanz in eigenem Prozess (`kette` überspringt vorhandene)."""
    from netz_sslp import kette
    from cfls.training import optimum
    ziel = ordner / "L_optima" / f"{name}.npz"
    if not ziel.exists():
        kette.bezugspunkt(ziel, *optimum(name, ordner / "L_ef"))


def training(suite: Path, torch_python: str | None, parallel: int, nur_daten: bool = False) -> dict:
    """y* (Bodur-Orakel oder EF mit Transport-Gegenprobe, `cfls.training.optimum`), dann die gemeinsame Kette; mit
    `nur_daten` (Teil 1) bis zum Packen."""
    from netz_sslp import kette
    from cfls.training import optimum
    w = wirt(suite)
    konfig = dict(K=w.rk["K"], delta=w.rk["delta"])
    if RAUCH:
        konfig.update(orakel_budget=10.0, wand_max=900.0)
    ordner = suite / ("S3_training_rauch" if RAUCH else "S3_training")
    if not nur_daten:                 # y* zuerst (30.12.2026): ein fehlendes Optimum hält vor den Lernpfaden an, nicht danach
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(min(parallel, 8)) as pool:
            for f in [pool.submit(_bezug, n, ordner) for n in MENGEN["L"]]:
                f.result()
    modelle = kette.kette(ordner, MENGEN["L"], tuple(MENGEN["VALID"]), lambda n: optimum(n, ordner / "L_ef"), "CFLS",
                          torch_python, parallel, 2, zeit=15.0 if RAUCH else kette.ZEIT_PFAD, rauch=RAUCH,
                          konfig=konfig, nur_daten=nur_daten, leer_ok=True,
                          orakel_ersatz=True,            # 30.12.2026: skalenfreie Suche wie der Orakel-Arm
                          orakel_pool=1 if RAUCH else 3)   # 16 Lernpfade × (1 + 3) = 64 Prozesse
    if nur_daten:
        return modelle
    m = {s: v["modell"] for s, v in modelle.items()}
    K.schreiben(suite / "modelle.json", m)
    return m


def gurobi_pruefen() -> None:
    import gurobipy as gp
    if gp.gurobi.version()[:3] != (10, 0, 3):
        raise RuntimeError("CFL-S-Paket benötigt Gurobi 10.0.3")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stufe", choices=("anlegen", "teil1", "teil2", "potenzial", "potenzial_orakel", "training", "s3", "s4", "haupt", "kette",
                                      "orakel", "probe", "job", "orakel_job", "stand_job", "daten", "eins_prozent"))
    ap.add_argument("suite", type=Path, nargs="?")
    ap.add_argument("--paket-b", type=Path)
    ap.add_argument("--label", default="paket_c")
    ap.add_argument("--torch-python")
    ap.add_argument("--parallel", type=int, default=24)
    ap.add_argument("--variante", default="", choices=tuple(K.VARIANTEN))
    a = ap.parse_args()
    if a.stufe == "anlegen":
        anlegen(a.paket_b.resolve(), a.label)
        return
    suite = a.suite.resolve()
    if a.stufe == "job":
        K.einzel(wirt(), suite)
        return
    if a.stufe == "orakel_job":
        K.orakel_einzel(wirt(), suite)
        return
    if a.stufe == "stand_job":
        K.stand_einzel(wirt(), suite)
        return
    w = wirt(suite)
    bez = ("rls", "bdd3")
    try:
        if a.stufe == "teil1":
            gurobi_pruefen()
            K.teil1(w, suite, a.parallel)
        elif a.stufe == "daten":
            gurobi_pruefen()
            training(suite, None, a.parallel, nur_daten=True)
        elif a.stufe == "teil2":
            gurobi_pruefen()
            K.teil2(w, suite, a.parallel, lambda: training(suite, a.torch_python, a.parallel), ("rls", "bdd3"))
        elif a.stufe == "potenzial":
            K.potenzial(w, suite, a.parallel)
        elif a.stufe == "potenzial_orakel":
            K.potenzial_orakel(w, suite, a.parallel)
        elif a.stufe == "training":
            training(suite, a.torch_python, a.parallel)
        elif a.stufe == "s3":
            K.s3(w, suite, w.modelle_lesen(suite), a.parallel, a.variante)
        elif a.stufe == "s4":
            K.s4(w, suite, a.parallel, a.variante)
        elif a.stufe == "haupt":
            K.haupt(w, suite, a.parallel, bez)
        elif a.stufe == "kette":
            K.kette(w, suite, w.modelle_lesen(suite), a.parallel, a.variante, bez)
        elif a.stufe == "orakel":
            K.orakel(w, suite, a.parallel, bez)
        elif a.stufe == "eins_prozent":
            K.eins_prozent(suite)
        elif a.stufe == "probe":
            K.probe(w, suite, a.parallel, a.variante)
    except Exception:
        print(f"URTEIL {a.stufe.upper()} halt", flush=True)
        raise


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()
