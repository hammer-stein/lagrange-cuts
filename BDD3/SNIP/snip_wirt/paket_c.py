"""Paket C für SNIP, zweigeteilt (Nutzerentscheid 26.12.2026): Teil 1 Lerndaten + Potenzialprobe, Teil 2 Training →
S3 → S4 → Hauptlauf. Erstfassung 25.12.2026.

Wie FMCND (`BDD3/FMCND/fmcnd/paket_c.py`) auf dem gemeinsamen Treiber `netz_sslp.paket_c`; hier nur der SNIP-Wirt
(`snip_wirt.wirt`) und die Pipeline. Ersetzt den alten Entwurf `snip_wirt.paket` (S3/S4/Hauptlauf; dieser rechnete den
Orakel-Wechsel im Hauptlauf mit, ließ NLrb mit K = 10 aber ohne α von RLS* laufen und verlangte alle Saaten).

Festgelegt (Paket A/B, `codex_pakete/stand/SNIP.md`):
- RLS* = LBC von C&L wie in Tab. 4/5 repliziert und im [K4] Runde für Runde bitgleich geprüft: RstrMIP, K = 10,
  δ = 0,5, α (pi0Coef) = 0,1, tol 1e-6, Frühabbruch, B&C mit Gurobi-Standard (MIPGap 1e-4) – `wirt.konfig_rls`.
  (K = 20 ist die RstrMIP-Einstellung der Wurzeltabelle Tab. 1, nicht LBC.)
- NLrb Bauform C mit K, δ, α von RLS*; Lernpfade ebenso (K, δ über `kette.erfassen(konfig=…)`, α über
  `orakel_alpha` der Instanz).
- Zeitbezug ist der Nachbau-RLS* auf demselben Wirt (Wirt gegen Wirt + Netz). [K4]: Der Nachbau ist auf SNIP etwa 3×
  langsamer als das C&L-Original; das trifft RLS* und NLrb gleich (gleicher Wirt, gleiche Unterprobleme).
- Mengen (Generator, vorab 19.12.): L = g101–g112 (12; Prüfmenge g109–g112), E = g201–g204 (4, Probe und Freigabe),
  P = 20 Fokusinstanzen (C&L-Daten, archiviertes π̄), T = g301–g308 (8, frisch).
- Zeitgrenze 21 600 s je Auftrag (Nutzerauftrag 26.12.2026): C&L rechnen mit 7200 s, der Nachbau ist auf SNIP aber
  etwa 3× langsamer ([K4]; das Original schafft lbc 50/70/90 in 2788–3437 s, der Nachbau in 7200 s nur 16–20 von
  24–26 Runden). 3 × 7200 s gibt dem Nachbau dasselbe Budget wie C&L dem Original. Lernpfade ebenso 3 × 3600 s,
  Wandgrenze des Orakel-Arms 24 h.
- Potenzialprobe (Teil 1) auf den 4 E-Instanzen (28.12., vorher 6 mit g205/g206 aus der Menge `probe` g205–g212),
  12 Orakel-Prozesse, Kappen Orakel 1,5× RLS*, Wechsel 2× Bestzeit, Zwischenbericht `wurzeln.json` nach den Wurzeln
  (Generator-Menge `probe` bleibt angelegt, nur für
  die Probe), ausgewertet mit Paper-Regel und Orakel-Wechsel; danach Halt, Teil 2 nur auf Wort des Nutzers.
- S3: Paper-Regel, NLrb Saat 1 gegen RLS* auf E: Faktor ≤ 0,90 und mindestens 3/4 schneller (≈ 58 % wie SMRCSP 7/12,
  aufgerundet), Schranken verträglich.

  python -m snip_wirt.paket_c anlegen --paket-b <suite B>                          legt ergebnisse/<zeit>_paket_c an
  python -m snip_wirt.paket_c teil1 <suite> --parallel P                          Lerndaten + Potenzialprobe, Halt
  python -m snip_wirt.paket_c teil2 <suite> --torch-python <py> --parallel P      nur auf Wort des Nutzers
  python -m snip_wirt.paket_c orakel <suite> --parallel P                         nur auf Wort des Nutzers
  Rückfall nach `URTEIL S3 halt`: probe/kette <suite> --variante ersatz; Einzelstufen potenzial, training, s3, s4,
  haupt, kette (fortsetzbar).
Rauchtest auf dem Mac: SNIP_RAUCH=1 (Kleinstinstanzen `k<saat>_<b>` aus `generator.klein`, kurze Zeiten, Tore nur
mechanisch; auf der WS08 nie setzen).
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import sys
from dataclasses import asdict
from pathlib import Path

SNIP = Path(__file__).resolve().parents[1]
SSLP = SNIP.parent / "SSLP"
for _p in (SSLP, SNIP):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from netz_sslp import paket_c as K  # noqa: E402

from snip_wirt import generator, wirt  # noqa: E402

RAUCH = bool(os.environ.get("SNIP_RAUCH"))
ERGEBNISSE = SNIP / "ergebnisse"
RLS_K = 10                                          # LBC
RAUCH_SAATEN = (11, 12, 13, 14, 15, 16)             # Rauchinstanzen k11…k16 (Budget 4)
RAUCH_GROESSE = dict(N=40, n_kanten=160, nD=130, starts=10, ziele=3)   # 30 Szenarien; mit LP-Lücke und 3–9 Runden


def _rauch_name(saat: int) -> str:
    return f"k{saat}_4"


if RAUCH:
    MENGEN = dict(L=[_rauch_name(11), _rauch_name(12)], VALID=(_rauch_name(12),),
                  E=[_rauch_name(13), _rauch_name(14)], POT=[_rauch_name(13)],
                  HAUPT={"P": [_rauch_name(15)], "T": [_rauch_name(16)]})
else:
    MENGEN = dict(L=generator.instanzen("lernen"), VALID=("g109_50", "g110_70", "g111_90", "g112_30"),
                  E=generator.instanzen("pruefen"), POT=generator.instanzen("pruefen"),   # 28.12.: nur E (4)
                  HAUPT={"P": list(wirt.FOKUS), "T": generator.instanzen("test")})


def rauch_instanzen() -> None:
    """Rauchinstanzen erzeugen (Ordner `daten/frisch/k<saat>`, `generator.klein` mit `RAUCH_GROESSE`), falls sie
    fehlen. Die Standardgröße von `klein` hat keine LP-Lücke (Wurzel = LP, keine Lerndaten)."""
    for g in RAUCH_SAATEN:
        o = wirt.FRISCH / f"k{g}"
        if not (o / "psi_reformat.txt").exists():
            generator.klein(o, g, **RAUCH_GROESSE)


class SWirt(K.Wirt):
    MODUL = "snip_wirt.paket_c"
    WURZEL = SNIP
    E = MENGEN["E"]
    HAUPT = MENGEN["HAUPT"]
    POTENZIAL = MENGEN["POT"]
    ARME_HAUPT = ("rls", *K.SAATEN)
    ZEIT = 120.0 if RAUCH else 3 * 7200.0              # Nachbau ≈ 3× langsamer als C&L (Modulkopf)
    ZEIT_HAUPT = 120.0 if RAUCH else 3 * 7200.0
    RAUCHZEIT = 60.0 if RAUCH else 600.0
    FREI_Q, FREI_SIEGE = (math.inf, 0) if RAUCH else (0.90, 3)
    POT_Q = math.inf if RAUCH else 0.90
    ORAKEL_WAND = 900.0 if RAUCH else 24 * 3600.0
    RAUCH = RAUCH
    # Nutzerauftrag 28.12.2026: Probe nur auf E (4 statt 6), dafür 12 Orakel-Prozesse (gleiche Kernlast 4 × 13 = 52);
    # Kappen enger (Orakel 1,5× RLS*, Wechsel 2× Bestzeit). Folge: Niederlagen über der Kappe zählen nur bis dort, der
    # Faktor ist dann eine untere Schranke (über 0,90 sicher kein Potenzial, darunter offen).
    ORAKEL_POOL = 12
    KAPPE_PAPER = 1.5
    KAPPE_WECHSEL = 2.0

    def rls_konfig(self, zeit: float, voll: bool) -> dict:
        return asdict(wirt.konfig_rls(K=RLS_K, zeit=zeit, early=not voll))

    def nlrb_konfig(self, zeit: float, voll: bool, sigma: float | None = None) -> dict:
        """Bauform C (`reih_zent_b0.05`) mit K, δ, α, tol von RLS*; Netz auf der Wirtsuhr bzw. Orakel (Uhr ohne)."""
        from reihung.lauf import konfig
        from reihung.wirt import KonfigR
        r = wirt.konfig_rls(K=RLS_K, zeit=zeit)
        kw = konfig(f"reih_zent_b0.05_s{0.0 if sigma is None else sigma:g}", zeit)
        kw.update(K=r.K, delta=r.delta, alpha=r.alpha, tol=r.tol, benders_tol=r.benders_tol, paper_stopp=not voll,
                  threads=1)
        if sigma is None:
            kw.update(vorschlag_uhr=True, wand_max=zeit)
        else:
            kw.update(wand_max=self.ORAKEL_WAND, orakel_pool=self.ORAKEL_POOL)
            if RAUCH:
                kw.update(orakel_budget=10.0)
        return asdict(KonfigR(**kw))

    def laden(self, name: str):
        from sslp_wirte.problem import laden
        return laden(name)

    def zustand(self, ic):
        return wirt.zustand(ic)

    def cuts_speichern(self, z, datei: Path) -> None:
        wirt.cuts_speichern(z, datei)

    def baum(self, ic, cuts: list, anzahl: int, budget: float, log: Path, lb: float) -> dict:
        """B&C wie `wirt.branch_and_cut` (BendersBnC, MIPGap 1e-4) auf dem Master (mit Budgetzeile) aus den ersten
        `anzahl` Zeilen; vorher Prüfung, dass dessen LP-Wert die LB des Stands ist."""
        from types import SimpleNamespace
        env = wirt.umgebung(1)
        ms = wirt.Master(ic, env)
        for s, _art, a, b, rhs in cuts[:anzahl]:
            ms.cut_einfuegen(s, a, b, rhs)
        lp = ms.loesen()[0]
        if not math.isclose(lp, lb, rel_tol=1e-6, abs_tol=1e-9):
            raise RuntimeError(f"Stand mit {anzahl} Zeilen hat LP-Wert {lp}, erwartet {lb}")
        rlp = wirt.RekursLP(ic, env)
        z = SimpleNamespace(inst=ic, master=ms, szen=[SimpleNamespace(rlp=rlp)] * ic.S)
        b = wirt.branch_and_cut(z, budget, log=str(log))
        return dict(optimal=bool(b["optimal"]), zeit=b["zeit"], wert=b["wert"], schranke=b["schranke"],
                    status=b["status"], knoten=b["knoten"], luecke=b["luecke"], mipsol=b["mipsol"], cuts=b["cuts"])

    def fingerabdruck(self, name: str) -> str:
        return self.laden(name).fingerabdruck()

    def code(self) -> dict:
        return {f: K.sha(SNIP / "snip_wirt" / f) for f in ("wirt.py", "merkmale.py", "paket_c.py", "generator.py")}


# ---------------------------------------------------------------------------------------------------- Stufen
def k4_pruefen(paket_b: Path) -> None:
    """Paket B: vollständiger bestandener [K4]-Nachweis (BBC, RstrMIP K = 20, LBC je Budget auf instance0).
    Bestanden heißt laut AUFTRAG_PAKET_C.md: alle gemeinsamen Runden bitgleich (`erste_abweichung = None`) in allen 12
    Paaren. `ok` ist bei lbc 50/70/90 falsch, weil der Nachbau in 7200 s weniger Runden schafft (Selbstkorrektur WS08
    26.12.2026: vorher wurde `ok` geprüft, `anlegen` brach ab)."""
    erg = K.lesen(paket_b / "k4.json")
    erwartet = {f"instance0_{b}__{v}" for b in wirt.BUDGETS for v in ("bbc", "rstrmip20", "lbc")}
    if not erwartet.issubset(erg) or not all(erg[n].get("gemeinsam", 0) > 0 and erg[n]["erste_abweichung"] is None
                                             for n in erwartet):
        raise RuntimeError("Vollständiger bestandener K4-Nachweis aus Paket B erforderlich")


def anlegen(paket_b: Path | None, label: str) -> Path:
    if not RAUCH:
        if paket_b is None:
            raise RuntimeError("--paket-b fehlt")
        k4_pruefen(paket_b)
    suite = ERGEBNISSE / f"{dt.datetime.now():%Y%m%d-%H%M%S}_{label}"
    suite.mkdir(parents=True)
    K.schreiben(suite / "eingaben.json", dict(
        rls=asdict(wirt.konfig_rls(K=RLS_K, zeit=SWirt.ZEIT)), rls_name="LBC (C&L Tab. 4/5)",
        paket_b=None if paket_b is None else str(paket_b), rauch=RAUCH,
        hinweis="[K4] Paket B: Pfade bitgleich, Nachbau etwa 3x langsamer als das Original (gilt fuer RLS* und NLrb)"))
    print(suite)
    return suite


def instanzen_pruefen() -> None:
    if RAUCH:
        rauch_instanzen()
        return
    manifest = wirt.FRISCH / "manifest.json"
    if not manifest.exists():
        generator.alle()
    else:
        generator.ergaenzen()                      # neue Mengen (26.12.: probe), Bestehendes unberührt
    soll = {m: generator.instanzen(m) for m in generator.MENGEN}
    if K.lesen(manifest)["mengen"] != soll:
        raise RuntimeError("Manifest enthält abweichende Lern-, Entwicklungs- oder Testmengen")
    fehler = generator.pruefen()
    if fehler:
        raise RuntimeError(f"Generator-Manifest: {fehler}")


def training(suite: Path, torch_python: str | None, parallel: int, nur_daten: bool = False) -> dict:
    """y* (RLS* + B&C, zertifiziert; Rauch: bester Punkt nach kurzer Zeit), dann die gemeinsame Kette; mit
    `nur_daten` (Teil 1) bis zum Packen."""
    from netz_sslp import kette
    w = SWirt()

    def optimum(name):
        I = w.laden(name)
        e = wirt.rls(I, zeit=60.0 if RAUCH else SWirt.ZEIT, K=RLS_K)
        b = e["bnc"]
        if not b or b["x"] is None or not (b["optimal"] or RAUCH):
            raise RuntimeError(f"Kein zertifizierter B&C-Abschluss für Lerninstanz {name}")
        return I, b["x"]

    konfig = dict(K=RLS_K, delta=0.5)
    if RAUCH:
        konfig.update(orakel_budget=10.0, wand_max=900.0)
    modelle = kette.kette(suite / ("S3_training_rauch" if RAUCH else "S3_training"), MENGEN["L"],
                          tuple(MENGEN["VALID"]), optimum, "SNIP", torch_python, parallel,
                          zeit=60.0 if RAUCH else 3 * kette.ZEIT_PFAD, rauch=RAUCH, konfig=konfig,
                          nur_daten=nur_daten, leer_ok=True)
    if nur_daten:
        return modelle
    m = {s: v["modell"] for s, v in modelle.items()}
    K.schreiben(suite / "modelle.json", m)
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stufe", choices=("anlegen", "teil1", "teil2", "potenzial", "potenzial_orakel", "training", "s3", "s4", "haupt", "kette",
                                      "orakel", "probe", "job", "orakel_job", "stand_job", "daten", "eins_prozent"))
    ap.add_argument("suite", type=Path, nargs="?")
    ap.add_argument("--paket-b", type=Path)
    ap.add_argument("--label", default="paket_c")
    ap.add_argument("--torch-python")
    ap.add_argument("--parallel", type=int, default=12)
    ap.add_argument("--variante", default="", choices=tuple(K.VARIANTEN))
    a = ap.parse_args()
    if a.stufe == "anlegen":
        anlegen(a.paket_b.resolve() if a.paket_b else None, a.label)
        return
    suite = a.suite.resolve()
    w = SWirt()
    if a.stufe == "job":
        K.einzel(w, suite)
        return
    if a.stufe == "orakel_job":
        K.orakel_einzel(w, suite)
        return
    if a.stufe == "stand_job":
        K.stand_einzel(w, suite)
        return
    try:
        if a.stufe == "teil1":
            instanzen_pruefen()
            K.teil1(w, suite, a.parallel)
        elif a.stufe == "daten":
            instanzen_pruefen()
            training(suite, None, a.parallel, nur_daten=True)
        elif a.stufe == "teil2":
            instanzen_pruefen()
            K.teil2(w, suite, a.parallel, lambda: training(suite, a.torch_python, a.parallel))
        elif a.stufe == "potenzial":
            instanzen_pruefen()
            K.potenzial(w, suite, a.parallel)
        elif a.stufe == "potenzial_orakel":
            K.potenzial_orakel(w, suite, a.parallel)
        elif a.stufe == "training":
            instanzen_pruefen()
            training(suite, a.torch_python, a.parallel)
        elif a.stufe == "s3":
            K.s3(w, suite, w.modelle_lesen(suite), a.parallel, a.variante)
        elif a.stufe == "s4":
            K.s4(w, suite, a.parallel, a.variante)
        elif a.stufe == "haupt":
            K.haupt(w, suite, a.parallel)
        elif a.stufe == "kette":
            K.kette(w, suite, w.modelle_lesen(suite), a.parallel, a.variante)
        elif a.stufe == "orakel":
            K.orakel(w, suite, a.parallel)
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
