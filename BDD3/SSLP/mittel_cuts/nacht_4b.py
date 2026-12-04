"""Lauf Schritt 4b (Protokoll „Schritt 4b“, 03./04.12.2026): Orakel für alle unbearbeiteten Szenarien, Mischform.

Teil A (Standard, etwa 2–4 h): die 4 Testinstanzen mit |S| = 50, je 5 Arme
  lg, lg_sicher_v0.5_b0.2 (λ̄), lg_sicher_v0.5_b0.2_oa (λ*, σ = 0), …_oa_s0.1, …_oa_s0.3.
  Danach Bericht `laeufe/ERGEBNIS_o4b_teilA.md` und ein lokaler Commit der Ergebnisse (kein Push).
Teil B (nur mit `--mit-b`, zurückgestellt bis zur Freigabe durch den Nutzer): die 12 Instanzen mit |S| = 200, je
  3 Arme (lg, λ̄, σ = 0), höchstens 6 Instanzen gleichzeitig, teuerste zuerst. Danach Gesamtbericht über alle
  16 Instanzen (Regel O1) `laeufe/ERGEBNIS_o4b_gesamt.md` und ein zweiter lokaler Commit.

Wiederanlauf (README-Regel 04.12.2026): Jeder Arm des L&G-Wirts schreibt `verlauf.jsonl` je Iteration, jeder
Orakel-Arm jeden Orakelaufruf sofort nach `orakel_cache.jsonl` (der Zwischenstand: fast die ganze Wandzeit steckt im
Orakel); Rückgaben stehen fortlaufend in `meta.json`. Nach einem Abbruch: derselbe Befehl mit `--fortsetzen`. Fertige
Arme werden übersprungen, die übrigen rechnen von vorn und nehmen die Orakelantworten aus dem Cache, solange die
Eingaben übereinstimmen (Prüfsumme). So ist der Pfad nachweislich derselbe; verloren geht nur die Wirtszeit (≤ 1 h).
Ein voller Zustand (Master, Basis, MIP-Starts) als Meilenstein wurde verworfen: Nach dem Neuaufbau weicht die
LP-Lösung des Masters in der 14. Stelle ab, und der Pfad läuft auseinander (Test auf dem Mac, 04.12.).

Je Instanz ein eigener Lauf (`baseline.alle` mit einer Instanz), damit jede Instanz eine eigene Poolgröße bekommt:
Die Orakelkosten je Instanz unterscheiden sich um mehr als das Zwanzigfache (Schätzung aus dem Orakel-PoC vom
03.12.: Kandidaten × mittlere Suchzeit). Die Poolgröße ändert nur die Wandzeit, nicht das Ergebnis.

Aufruf aus BDD3/SSLP auf der WS08 (Umgebung .venv-g10):  python -m mittel_cuts.nacht_4b  [--fortsetzen]
Rauchtest:  python -m mittel_cuts.nacht_4b --instanzen-a sslp1_20_100_50 --zeit 120 --pool-a 4 --kein-commit
            --praefix rauch4b   (Ordner *_rauch4b_* und ERGEBNIS_rauch4b_teilA.md danach löschen)
"""
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from mittel_cuts.baseline import AUS, SSLP, alle, bericht

LAMBDA_BAR = "lg_sicher_v0.5_b0.2"
ARME_A = ["lg", LAMBDA_BAR, f"{LAMBDA_BAR}_oa", f"{LAMBDA_BAR}_oa_s0.1", f"{LAMBDA_BAR}_oa_s0.3"]
ARME_B = ["lg", LAMBDA_BAR, f"{LAMBDA_BAR}_oa"]
# Teil A: Pool je Orakel-Arm nach gemessenen Orakelkosten des σ = 0-Arms im Reihungslauf vom 03./04.12. (CPU-h je Arm:
# 9,2 / 7,1 / 4,8 / 2,6); 3 Orakel-Arme je Instanz, zusammen 3 · 20 = 60 Prozesse plus anfangs 8 Wirte (lg, λ̄)
POOL_A = {"sslp1_50_40_50": 7, "sslp2_30_70_50": 6, "sslp3_40_50_50": 4, "sslp1_20_100_50": 3}
# Teil B: teuerste zuerst (geschätzte CPU-h des Orakel-Arms in Klammern), 6 gleichzeitig mit Pool 8
REIHE_B = ["sslp2_50_40_200",   # 114
           "sslp2_40_50_200",   # 109
           "sslp3_40_50_200",   # 97
           "sslp1_50_40_200",   # 86
           "sslp3_50_40_200",   # 82
           "sslp1_40_50_200",   # 80
           "sslp1_30_70_200",   # 70
           "sslp2_30_70_200",   # 53
           "sslp3_30_70_200",   # 53
           "sslp1_20_100_200",  # 30
           "sslp3_20_100_200",  # 20
           "sslp2_20_100_200"]  # 16
SLOTS_B, POOL_B = 6, 8
REPO = SSLP.parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zeit", type=float, default=3600.0)
    ap.add_argument("--mit-b", action="store_true", help="nach Teil A auch Teil B (nur nach Freigabe des Nutzers)")
    ap.add_argument("--fortsetzen", action="store_true", help="in den letzten Laufordnern weiterrechnen")
    ap.add_argument("--rauch-abbruch", type=int, default=0,
                    help="Rauchtest: Orakel-Arme brechen nach so vielen Orakelaufrufen ab")
    ap.add_argument("--instanzen-a", default=",".join(POOL_A), help="Rauchtest: andere Instanzen für Teil A")
    ap.add_argument("--pool-a", type=int, default=None, help="Rauchtest: einheitlicher Pool in Teil A")
    ap.add_argument("--kein-commit", action="store_true")
    ap.add_argument("--praefix", default="o4b", help="Rauchtest: anderer Name für Laufordner und Berichte")
    a = ap.parse_args()
    stempel = f"{dt.datetime.now():%Y%m%d-%H%M%S}"
    protokoll = AUS / f"{stempel}_{a.praefix}_treiber.log"

    def log(text: str) -> None:
        zeile = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {text}"
        print(zeile, flush=True)
        with open(protokoll, "a", encoding="utf-8") as fh:
            fh.write(zeile + "\n")

    def instanz(name: str, arme: list[str], pool: int, label: str) -> Path | None:
        alt = sorted(AUS.glob(f"*_{label}_{name}")) if a.fortsetzen else []
        alt = [p for p in alt if (p / "meta.json").exists()]
        log(f"{'Fortsetzen' if alt else 'Start'} {name} ({label}, Pool {pool}){': ' + alt[-1].name if alt else ''}")
        try:
            lauf = alle([name], arme, a.zeit, f"{label}_{name}", pool, wiederanlauf=True,
                        fortsetzen=alt[-1] if alt else None, orakel_abbruch=a.rauch_abbruch)
            log(f"Ende {name}: {lauf.name}")
            return lauf
        except BaseException:                        # SystemExit bei Fehlern einzelner Arme: weiterlaufen
            log(f"FEHLER {name}:\n{traceback.format_exc()}")
            hits = sorted(AUS.glob(f"*_{label}_{name}"))
            return hits[-1] if hits else None

    def berichten(laeufe: list[Path], ziel: Path) -> None:
        try:
            bericht(laeufe, ziel=ziel)
            log(f"Bericht {ziel.name} geschrieben")
        except BaseException:
            log(f"FEHLER Bericht {ziel.name}:\n{traceback.format_exc()}")

    def commit(pfade: list[Path], nachricht: str) -> None:
        if a.kein_commit:
            return
        rel = [str(p.relative_to(REPO)) for p in pfade if p.exists()]
        try:
            subprocess.run(["git", "add", "--", *rel], cwd=REPO, check=True)
            r = subprocess.run(["git", "commit", "-m", nachricht, "--", *rel], cwd=REPO, capture_output=True,
                               text=True)
            log(f"Commit ({r.returncode}): {r.stdout.strip()[:300]} {r.stderr.strip()[:300]}")
        except BaseException:
            log(f"FEHLER Commit:\n{traceback.format_exc()}")

    namen_a = a.instanzen_a.split(",")
    log(f"Teil A: {namen_a} × {ARME_A}")
    with ThreadPoolExecutor(len(namen_a)) as ex:
        laeufe_a = list(ex.map(lambda n: instanz(n, ARME_A, a.pool_a or POOL_A.get(n, 4), f"{a.praefix}_A"), namen_a))
    laeufe_a = [l for l in laeufe_a if l is not None]
    ziel_a = AUS / f"ERGEBNIS_{a.praefix}_teilA.md"
    berichten(laeufe_a, ziel_a)
    commit(laeufe_a + [ziel_a, protokoll], "Schritt 4b Teil A: Orakel für alle, 4 Testinstanzen × 5 Arme "
           "(lg, λ̄, λ*, λ* mit σ 0,1 / 0,3), WS08\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    log("Teil A fertig und lokal committet (Push durch Sitzung/Nutzer)")
    if not a.mit_b:
        return

    log(f"Teil B: {REIHE_B} × {ARME_B}, {SLOTS_B} gleichzeitig, Pool {POOL_B}")
    with ThreadPoolExecutor(SLOTS_B) as ex:
        laeufe_b = list(ex.map(lambda n: instanz(n, ARME_B, POOL_B, f"{a.praefix}_B"), REIHE_B))
    laeufe_b = [l for l in laeufe_b if l is not None]
    ziel = AUS / f"ERGEBNIS_{a.praefix}_gesamt.md"
    berichten(laeufe_a + laeufe_b, ziel)
    commit(laeufe_b + [ziel, protokoll], "Schritt 4b Teil B: Orakel für alle, 12 Instanzen |S| = 200 × 3 Arme, "
           "Gesamtbericht O1 über 16 Instanzen, WS08\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    log("Teil B fertig und lokal committet")


if __name__ == "__main__":
    main()
