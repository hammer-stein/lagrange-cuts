"""SMRCSP Teil 1: Orakel-Potenzialprobe auf E wie bei FMCND, SNIP und CFL-S (Nutzerauftrag 26.12.2026).

SMRCSP ist seit 24.12. mit dem Befund „S3 halt“ (NLrb Saat 1 / RLS* 3,917, 0/12) vorerst abgeschlossen. Offen blieb die
Frage, ob NLrb überhaupt Spielraum hat: Ist NLrb mit dem Orakel-λ* (σ 0,1, Orakelzeit nicht auf der Wirtsuhr) auf E
deutlich schneller als RLS*? Dieser Teil 1 misst das auf dem gemeinsamen Treiber `netz_sslp.paket_c` mit denselben
Regeln wie die anderen Probleme:

- Instanzen: 6 aus E (Nutzerentscheid 27.12.: 6 reichen), gestreut nach der RLS*-Zeit in S3 (24.12.): leicht 2004
  (26 s) und 2011 (77 s), mittel 2012 (259 s) und 2002 (657 s), am Zeitlimit 2001 (dort hatte NLrb mit Netz die
  bessere Schranke) und 2007. Zeitgrenze 3600 s wie S2/S3, Ziel 0,01 %.
- Arme: RLS* = lbc (K = 10, δ = 0,5, α = 1, Frühabbruch; dieselbe Konfiguration wie S3, frisch neben dem Orakel-Arm
  gerechnet, damit beide unter gleicher Last laufen) und NLrb mit Orakel (Bauform C wie S3, Paper-Stopp).
- Auswertung: Paper-Regel (`potenzial.json`) und Orakel-Wechsel, d. h. B&C an allen gespeicherten Ständen, beste
  gelöste Gesamtzeit je Arm (`potenzial_orakel.json`); zusammen `teil1.json`, dann Halt.
- Lerndaten werden nicht neu aufgenommen: Sie liegen aus Paket C vor (S3b 24.12.: 49 551 Zustände aus 12 Lernpfaden,
  Netze Saat 1–3). Ein Teil 2 entscheidet der Nutzer nach Sichtung (neues Training wäre dann eigens zu planen).
- Vorab festgelegt (Nutzer 26.12.): Ist der Orakel-Faktor unter beiden Regeln > 0,90, ist Potenzial für Bauform C auf
  SMRCSP ausgeschlossen und SMRCSP wird endgültig geschlossen.

  python -m smrcsp.teil1 anlegen                         legt ergebnisse/<zeit>_teil1 an
  python -m smrcsp.teil1 teil1 <suite> --parallel P      Probe (Paper + Orakel-Wechsel), dann Halt
Rauchtest auf dem Mac: SMRCSP_RAUCH=1 (Kleinstklasse, kurze Zeiten; auf der WS08 nie setzen).
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
from dataclasses import asdict
from pathlib import Path

from smrcsp import paket_c as P                    # setzt die Suchpfade (SSLP, SMRCSP)
from netz_sslp import paket_c as K

ORAKEL_WAND = 900.0 if P.RAUCH else 12 * 3600.0


class SMRWirt(K.Wirt):
    MODUL = "smrcsp.teil1"
    WURZEL = P.WURZEL
    RAUCH = P.RAUCH
    E = P.namen("E")
    HAUPT = {"T": P.namen("T")}
    POTENZIAL = P.namen("E") if P.RAUCH else [P.name(s) for s in (2004, 2011, 2012, 2002, 2001, 2007)]
    ZEIT = P.ZEIT
    ZEIT_HAUPT = P.ZEIT
    RAUCHZEIT = P.RAUCHZEIT
    POT_Q = math.inf if P.RAUCH else 0.90
    ORAKEL_WAND = ORAKEL_WAND

    def laden(self, name: str):
        from sslp_wirte.problem import laden
        return laden(name)

    def rls_konfig(self, zeit: float, voll: bool) -> dict:
        return P.konfiguration("rls", zeit, voll)          # lbc wie S3

    def nlrb_konfig(self, zeit: float, voll: bool, sigma: float | None = None) -> dict:
        """Bauform C wie S3 (`reih_zent_b0.05`, Kern-Standard für K, δ; α = 1 über `InstanzSMR.orakel_alpha`)."""
        if sigma is None:
            return P.konfiguration("1", zeit, voll)
        from reihung.lauf import konfig
        from reihung.wirt import KonfigR
        kw = konfig(f"reih_zent_b0.05_s{sigma:g}", zeit)
        kw.update(paper_stopp=not voll, threads=1, wand_max=self.ORAKEL_WAND, orakel_pool=self.ORAKEL_POOL)
        return asdict(KonfigR(**kw))

    def zustand(self, ic):
        from smrcsp import wirt
        return wirt.zustand(ic, 1, 0)                     # wie S3

    def cuts_speichern(self, z, datei: Path) -> None:
        from smrcsp import wirt
        wirt.cuts_speichern(z, datei)

    def baum(self, ic, cuts: list, anzahl: int, budget: float, log: Path, lb: float) -> dict:
        return P.baum(ic, cuts, anzahl, budget, log)        # B&C wie S3 (Ziel 0,01 %)

    def fingerabdruck(self, name: str) -> str:
        return P.fingerabdruck(name)


def anlegen() -> Path:
    suite = P.WURZEL / "ergebnisse" / f"{dt.datetime.now():%Y%m%d-%H%M%S}_teil1{'_rauch' if P.RAUCH else ''}"
    suite.mkdir(parents=True)
    K.schreiben(suite / "eingaben.json", dict(
        klasse=P.KLASSE, K=P.K, E=SMRWirt.POTENZIAL, zeit=P.ZEIT, orakel_wand=ORAKEL_WAND,
        fingerabdruecke={n: P.fingerabdruck(n) for n in SMRWirt.POTENZIAL},
        lerndaten="aus Paket C (ergebnisse/paket_c, S3b 24.12.2026), nicht neu aufgenommen"))
    print(suite)
    return suite


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stufe", choices=("anlegen", "teil1", "potenzial", "potenzial_orakel", "job", "orakel_job",
                                      "stand_job", "eins_prozent"))
    ap.add_argument("suite", type=Path, nargs="?")
    ap.add_argument("--parallel", type=int, default=12)
    a = ap.parse_args()
    if a.stufe == "anlegen":
        anlegen()
        return
    suite, w = a.suite.resolve(), SMRWirt()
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
            K.teil1(w, suite, None)               # Lerndaten liegen aus Paket C vor (S3b 24.12.2026)
        elif a.stufe == "eins_prozent":
            K.eins_prozent(suite)
        elif a.stufe == "potenzial":
            K.potenzial(w, suite, a.parallel)
        else:
            K.potenzial_orakel(w, suite, a.parallel)
    except Exception:
        print(f"URTEIL {a.stufe.upper()} halt", flush=True)
        raise


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()
