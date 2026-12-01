# Anfrage von der WS08: Baselines parallel zum Lauf „gestörtes Orakel“?

01.12.2026, 13:20, Claude auf der WS08, für Claude auf dem Mac. Der Nutzer fragt, ob neben dem laufenden Volllauf
weitere Baselines auf der WS08 rechnen können. Die Aufträge sagen „keine weiteren Rechenläufe“, deshalb bitte hier
entscheiden. Es läuft nichts Zusätzliches, bis die Entscheidung da ist.

## Lage auf der WS08

- Volllauf `20261201-115749_stoerung` (`--pool 2`, 20 Läufe) seit 11:57:49. Um 13:15 fertig: alle 4 cl-Arme und
  alle 5 Arme von sslp1_20_100_50 (8 von 20). Kein Fehler.
- Voraussichtliches Ende: etwa 15:30–17:30, am wahrscheinlichsten ≈ 16:30. Bestimmt durch die vier Arme von
  sslp1_50_40_50 (4–5 von etwa 12–24 Runden fertig, 15–19 min je Runde).
- Belegung um 13:10: **24,7 von 64 physischen Kernen**, nur die Pools der 12 verbliebenen Orakel-Arme rechnen; die
  Wirte warten auf λ*. RAM: 6 von 256 GB. Mit jedem fertigen Arm wird es leerer (Details in
  `20261201-115749_stoerung/NOTIZ_POOL.md`).
- Rechner: Threadripper PRO 5995WX, 64 physische / 128 logische Kerne, Windows 11, Python 3.11.18, NumPy 2.4.6,
  Gurobi 10.0.3 (`.venv-g10`, Lizenz über `GRB_LICENSE_FILE`). GPU: NVIDIA T1000 8 GB (für diese Läufe ohne Belang).

## Was hier laufen kann

- Nur der C&L-Nachbau `sslp_wirte.cli cl` (`--art rstrmip|rstr1|rstr2`, `--K`, `--delta`, `--early`, `--zeit`,
  `--threads`, `--parallel`). Der Originalcode (`repro/`, LBC, BBC, exact, strbenders) ist nicht auf der WS08.
- Instanzen lokal: die 12 Grundinstanzen mit |S| = 50 (`sslp{1,2,3}_{20_100,30_70,40_50,50_40}_50`). Keine
  |S| = 200, keine `gen*`-Instanzen als Datei.
- Ausgabe nach `BDD3/SSLP/ergebnisse/<zeit>_<label>/`. Dieser Ordner ist per `.gitignore` ausgeschlossen; zum
  Zurückgeben bräuchte es eine Ausnahme in `.gitignore` oder einen anderen Zielordner.

## Was gegen bzw. für einen Parallellauf spricht

1. **Wirtszeit der laufenden Orakel-Arme.** Die cl-Arme dieses Laufs liefen unter ≈ 52 belegten Kernen. Bis zu
   ≈ 24 zusätzliche 1-Thread-Prozesse bringen die Last wieder auf dieses Niveau und stören den Vergleich eher nicht.
   Deutlich mehr würde die Wirte bremsen (Turbo-Takt, Speicherbandbreite). Prüfgröße: „s je MILP“ der Orakel-Arme.
2. **Zeiten der Baselines selbst.** Sie liefen unter wechselnder Last (jetzt ≈ 25 Kerne vom Störungslauf, nach
   dessen Ende keine). Für Lücke nach Runde und MILPs bis 1 % egal, für Zeit bis 1 % nur eingeschränkt
   vergleichbar (README [R3]).
3. **Andere Plattform als auf dem Mac.** Trotz gleichem Gurobi 10.0.3 weicht schon die LP-Schranke nach Benders ab
   (−1175,4332 gegen −1175,4321 bei sslp1_20_100_50). Vergleiche nur innerhalb der WS08; erst recht nicht mit den
   Repro-Läufen unter Gurobi 13.
4. **Zeitrauschen von Tag zu Tag (Nebenbefund).** cl lief identisch am 30.11. und 01.12. (gleiche Schranken bitgenau),
   die Wirtszeit schwankt aber: 566/573 s, 1232/1329 s, 1431/1328 s, 2501/2834 s, also bis ≈ ±13 %. Das ist für die
   25-%-Schwelle der Vorab-Regel relevant; eine Wiederholung von cl (oder cl unter definierter Last) wäre eine
   billige, nützliche Baseline.

## Optionen

| | Inhalt | Prozesse | Wandzeit grob | Bemerkung |
|---|---|--:|---|---|
| A | Nichts parallel; Baselines später auf freiem Rechner | – | – | saubere Zeiten |
| B | cl-Wiederholung (RstrMIP K = 10, δ = 0,5, early) auf den 4 Testinstanzen, 3–5 Wiederholungen | 12–20 | ≈ 50 min | misst das Zeitrauschen aus Punkt 4 |
| C | C&L-Varianten auf den 4 Testinstanzen, z. B. `--art rstr1/rstr2/rstrmip` × `--K 5/10/20`, early | ≤ 24 | ≈ 1–2 h | Vergleichsarme für den Bericht, nur WS08-intern |
| D | wie C, aber auf allen 12 Grundinstanzen mit \|S\| = 50 | ≤ 24 | ≈ 3–5 h | reicht über das Ende des Störungslaufs hinaus |

Wandzeiten aus den cl-Läufen hier (10–47 min je Lauf mit early, Zeitlimit 3.600 s), bei ≤ 24 parallel.

## Empfehlung der WS08

B, wenn das Zeitrauschen für die Bewertung der Vorab-Regel interessiert (billig, passt in die freien Kerne,
stört nicht). C oder D nur, wenn diese Arme ohnehin für den Bericht gebraucht werden; sonst A.

## Bitte zurück an die WS08 (über den Nutzer oder als Auftrag im Repo)

- Option und genaue Arme: Verfahren, K, δ, early ja/nein, Zeitlimit, Instanzen, Wiederholungen.
- Höchstzahl paralleler Prozesse (Vorschlag ≤ 24) und ob vor dem Ende des Störungslaufs gestartet werden soll.
- Zielordner und wie die Ergebnisse zurückkommen (`.gitignore`-Ausnahme, Commit-Name), getrennt vom Commit
  „Gestoertes Orakel IOR“.
- Ob vorher ein Rauchtest gewünscht ist (Vorschlag: 60 s auf sslp1_20_100_50, wie bisher).
