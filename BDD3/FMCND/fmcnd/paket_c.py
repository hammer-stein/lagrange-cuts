"""Paket C für FMCND, zweigeteilt (Nutzerentscheid 26.12.2026), auf dem Treiber `netz_sslp.paket_c`.

Treiber: `netz_sslp.paket_c` (problemneutral, aus dem SMRCSP-Paket C). Hier nur der FMCND-Wirt und die Pipeline.
Eingaben aus den fertigen Paketen: K* = K3 (Paket A, `wahl_s1.json`) für den Arm BDD3, RLS* = R2 (Paket B,
`wahl_s2.json`: K = 20, δ = 0,5, α = 1, Frühabbruch) für RLS*, NLrb und die Lernpfade.

  python -m fmcnd.paket_c anlegen --paket-a <suite A> --paket-b <suite B>        legt ergebnisse/<zeit>_paket_c an
  python -m fmcnd.paket_c teil1 <suite> --parallel P                             Lerndaten + Potenzialprobe, dann Halt
  python -m fmcnd.paket_c teil2 <suite> --torch-python <py> --parallel P         nur auf Wort des Nutzers
  python -m fmcnd.paket_c orakel <suite> --parallel P                            Orakel-Wechsel, nur auf Wort des Nutzers
  Rückfall nach `URTEIL S3 halt`: probe/kette <suite> --variante ersatz (wie SMRCSP)
  Einzelstufen: potenzial, potenzial_orakel, training, s3, s4, haupt, kette (fortsetzbar)
Rauchtest auf dem Mac: FMCND_RAUCH=1 (kleine Mengen, kurze Zeiten, Tore nur mechanisch; auf der WS08 nie setzen).

Teil 1 (`teil1`): Potenzialprobe auf POTENZIAL (6 E-Instanzen, Nutzerentscheid 27.12.: 6 reichen), daneben die
Lerndatenaufnahme (EF-Referenzen auf L, Lernpfade mit K/δ von RLS*, y*, Packen), die am Ende der Probe angehalten und
in Teil 2 fortgesetzt wird. Die FMCND-Probe ist am 27.12. fertig gerechnet, ohne die Laufzeit-Hebel des Treibers
(Kappen, Orakel-Pool 8); `teil1` schreibt aus ihr nur noch `teil1.json` und startet keine Lerndaten.
Probe: NLrb mit Orakel-λ* (σ 0,1, Ersatzsuche α = 1 bei λ* jenseits der u-Kappe) gegen RLS*, ausgewertet mit der
Paper-Regel und mit dem Orakel-Wechsel (beste gelöste Gesamtzeit über alle Stände). Dann `teil1.json` und **Halt**:
Der Nutzer entscheidet, ob Potenzial da ist; Anpassungen vor Teil 2 sind ausdrücklich vorgesehen.

Teil 2 (`teil2`, nur auf Wort des Nutzers): Netze Saat 1–3 auf den Lerndaten aus Teil 1, dann
1. S3: Paper-Regel, NLrb Saat 1 gegen RLS* auf E (20): Faktor ≤ 0,90 und mindestens 12/20 schneller (≈ 58 % wie
   SMRCSP 7/12), Schranken verträglich; die RLS*-Aufträge der Probe zählen mit. Sonst HALT.
2. S4: Einfrieren (P und T, Arme BDD3 K3, RLS*, NLrb Saat 1–3, 10 h je Auftrag wie Plan §8 / Tab. 2), Rauchtest
   auf der ersten E-Instanz im Hauptlauf-Modus (600 s).
3. Hauptlauf ohne Halt, nur Paper-Regel; Bericht je Menge gegen RLS* (Hauptbezug) und BDD3, maßgeblich die langsamste
   Saat. Orakel-Wechsel vorbereitet (Wurzel bis zum eigenen Ende, `cuts.npz` + `wurzel.json` je Auftrag), nicht gerechnet.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
from dataclasses import asdict
from pathlib import Path

FMCND = Path(__file__).resolve().parents[1]
SSLP = FMCND.parent / "SSLP"
for _p in (SSLP, FMCND):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from netz_sslp import paket_c as K  # noqa: E402

from .auftrag import KONFIG_BDD3, KONFIG_RLS  # noqa: E402
from .paket import E, ERGEBNISSE, L, P, T, ZEIT_RLS, ZEIT_TAB2, ZEIT_TAB2_WURZEL  # noqa: E402

RAUCH = bool(os.environ.get("FMCND_RAUCH"))
ZIEL = 0.01                                        # Ziel-Lücke B&C wie S2 und Rahmaniani et al.
# Probe: die 6 Instanzen der ersten Probe (24.12.; Nutzerentscheid 27.12.: 6 reichen, die 6 Zusatzinstanzen entfallen)
POTENZIAL = ["r04.5-c0.2-s16", "r05.3-c0.2-s16", "r07.5-c0.2-s16", "r07.7-c0.2-s16", "r08.3-c0.2-s16",
             "r08.7-c0.2-s16"]
if RAUCH:
    MENGEN = dict(E=["r04.1-c0.2-s16", "r05.7-c0.2-s16"], POT=["r04.1-c0.2-s16"],
                  HAUPT={"P": ["r04.1-c0-s16"], "T": ["r04.1-c0.8-s16"]},
                  L=["r04.1-c0.4-s32", "r04.1-c0.6-s32"], VALID=("r04.1-c0.6-s32",))
else:
    from .training import VALID
    MENGEN = dict(E=list(E), POT=POTENZIAL, HAUPT={"P": list(P), "T": list(T)}, L=list(L), VALID=VALID)


class FWirt(K.Wirt):
    MODUL = "fmcnd.paket_c"
    WURZEL = FMCND
    E = MENGEN["E"]
    HAUPT = MENGEN["HAUPT"]
    POTENZIAL = MENGEN["POT"]
    ARME_HAUPT = ("bdd3", "rls", *K.SAATEN)
    ZEIT = 300.0 if RAUCH else ZEIT_RLS
    ZEIT_HAUPT = 300.0 if RAUCH else ZEIT_TAB2
    RAUCHZEIT = 120.0 if RAUCH else 600.0
    FREI_Q, FREI_SIEGE = (math.inf, 0) if RAUCH else (0.90, 12)
    POT_Q = math.inf if RAUCH else 0.90
    if not RAUCH:                 # Probe 26./27.12. ohne die Hebel gerechnet (gleiche Aufträge, nichts neu)
        ORAKEL_POOL, KAPPE_PAPER, KAPPE_WECHSEL = 4, None, None
    RAUCH = RAUCH

    def __init__(self, rls: str = "R2", bdd3: str = "K3"):
        self.rls, self.bdd3 = rls, bdd3
        self.rk = KONFIG_RLS[rls]

    # ---- Konfigurationen
    def rls_konfig(self, zeit: float, voll: bool) -> dict:
        from sslp_wirte.cl import KonfigCL
        return asdict(KonfigCL(K=self.rk["K"], delta=self.rk["delta"], zeitlimit=zeit, mip=True, newn=True,
                               early=self.rk["early"] and not voll, threads=1))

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
        return asdict(KonfigR(**kw))

    def anderer_auftrag(self, arm: str, n: str, zeit: float) -> dict:
        if arm != "bdd3":
            raise ValueError(f"unbekannter Arm {arm}")
        return dict(konfig=self.bdd3, variante="BDD3", seed=0, zeit_wurzel=min(zeit / 2, ZEIT_TAB2_WURZEL),
                    zeit_gesamt=zeit)

    # ---- Wirt
    def laden(self, name: str):
        from .rls_wirt import InstanzF
        return InstanzF.laden(name)

    def zustand(self, ic):
        from .rls_wirt import zustand
        return zustand(ic, 1, 0)

    def frist_setzen(self, z, frist):
        if frist is not None:
            z.benders_frist = frist

    def cuts_speichern(self, z, datei: Path) -> None:
        from .rls_wirt import cuts_speichern
        cuts_speichern(z, datei)

    def baum(self, ic, cuts: list, anzahl: int, budget: float, log: Path, lb: float) -> dict:
        """B&C wie `rls_wirt.branch_and_cut` (Ziel 1 %, Zulässigkeits- und Benders-Cuts lazy) auf dem Master aus den
        ersten `anzahl` Zeilen; vorher Prüfung, dass dessen LP-Wert der LB des Stands ist."""
        import gurobipy as gp
        from .rls_wirt import FZustand, Master, Szenario, branch_and_cut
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
        z = FZustand(inst=ic, env=env, master=ms, szen=[Szenario(ic, s, env) for s in range(ic.S)],
                     steigungen=[[] for _ in range(ic.S)])
        b = branch_and_cut(z, budget, ziel=ZIEL, log=str(log))
        return dict(optimal=bool(b["optimal"]), zeit=b["zeit"], wert=b["ub_exakt"], schranke=b["schranke"],
                    status=b["status"], knoten=b["knoten"], luecke=b["luecke"], mipsol=b["mipsol"], cuts=b["cuts"],
                    zul_cuts=b["zul_cuts"])

    def fingerabdruck(self, name: str) -> str:
        import numpy as np
        roh = self.laden(name).roh
        h = hashlib.sha256(name.encode())
        for f, v in sorted(vars(roh).items()):
            h.update(f.encode())
            h.update(np.ascontiguousarray(np.asarray(v)).tobytes() if not isinstance(v, str) else v.encode())
        return h.hexdigest()

    def anderer_arm(self, job: dict, ordner: Path) -> dict | None:
        """BDD3 K* (Rahmaniani et al. 2020, `fmcnd.algorithmus`) mit eigenem Baum; Stände und Masterzeilen für einen
        späteren Orakel-Wechsel (`cuts.npz`, `staende.json` wie Paket A)."""
        if job["arm"] != "bdd3":
            return None
        from .auftrag import bdd3
        r = bdd3(dict(job, orakel_staende=True), ordner)
        K.schreiben(ordner / "bdd3.json", r)
        return dict(instanz=job["instanz"], arm="bdd3", paper="ende", zeitlimit=float(job["zeit"]),
                    abbruch=r["ende_wurzel"], lp_schranke=None, vorschlaege=None, vorschlag_zeit=None,
                    kandidaten={"ende": dict(gesamt=r["zeit"], optimal=bool(r["geloest"]), wert=r["ub"],
                                             schranke=r["lb"], luecke=r["luecke"], knoten=r["knoten"],
                                             status=r["status"])})

    def code(self) -> dict:
        return {f: K.sha(FMCND / "fmcnd" / f) for f in ("rls_wirt.py", "merkmale.py", "paket_c.py", "algorithmus.py",
                                                         "auftrag.py", "daten.py")}


def wirt(suite: Path | None = None) -> FWirt:
    if suite is None or not (suite / "eingaben.json").exists():
        return FWirt()
    e = K.lesen(suite / "eingaben.json")
    return FWirt(rls=e["rls"], bdd3=e["bdd3"])


# ---------------------------------------------------------------------------------------------------- Stufen
def anlegen(paket_a: Path, paket_b: Path, label: str) -> Path:
    a, b = K.lesen(paket_a / "wahl_s1.json"), K.lesen(paket_b / "wahl_s2.json")
    if a.get("wahl") not in KONFIG_BDD3 or b.get("wahl") not in KONFIG_RLS:
        raise RuntimeError(f"Paket A/B ohne gültige Wahl: {a.get('wahl')}, {b.get('wahl')}")
    suite = ERGEBNISSE / f"{dt.datetime.now():%Y%m%d-%H%M%S}_{label}"
    suite.mkdir(parents=True)
    K.schreiben(suite / "eingaben.json", dict(bdd3=a["wahl"], rls=b["wahl"], rls_konfig=KONFIG_RLS[b["wahl"]],
                                              paket_a=str(paket_a), paket_b=str(paket_b), rauch=RAUCH,
                                              begruendung_a=a.get("begruendung"), begruendung_b=b.get("begruendung")))
    print(suite)
    return suite


def training(suite: Path, torch_python: str | None, parallel: int, nur_daten: bool = False) -> dict:
    """Lerndaten (EF-Referenzen, Lernpfade, y*, Packen) und, ohne `nur_daten`, die Netze Saat 1–3."""
    from .training import trainieren
    w = wirt(suite)
    aus = trainieren(suite, torch_python, parallel, MENGEN["L"], MENGEN["VALID"], rauch=RAUCH,
                     konfig=dict(K=w.rk["K"], delta=w.rk["delta"]), ef_zeit=600.0 if RAUCH else 7200.0,
                     nur_daten=nur_daten)
    if not nur_daten:
        K.schreiben(suite / "modelle.json", aus)
    return aus


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stufe", choices=("anlegen", "teil1", "teil2", "potenzial", "potenzial_orakel", "training", "s3", "s4", "haupt", "kette",
                                      "orakel", "probe", "job", "orakel_job", "stand_job", "daten", "eins_prozent"))
    ap.add_argument("suite", type=Path, nargs="?")
    ap.add_argument("--paket-a", type=Path)
    ap.add_argument("--paket-b", type=Path)
    ap.add_argument("--label", default="paket_c")
    ap.add_argument("--torch-python")
    ap.add_argument("--parallel", type=int, default=24)
    ap.add_argument("--variante", default="", choices=tuple(K.VARIANTEN))
    a = ap.parse_args()
    if a.stufe == "anlegen":
        anlegen(a.paket_a.resolve(), a.paket_b.resolve(), a.label)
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
            K.teil1(w, suite, a.parallel)
        elif a.stufe == "daten":
            training(suite, None, a.parallel, nur_daten=True)
        elif a.stufe == "teil2":
            K.teil2(w, suite, a.parallel, lambda: training(suite, a.torch_python, a.parallel), bez)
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
