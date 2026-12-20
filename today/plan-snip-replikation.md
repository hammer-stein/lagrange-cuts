# SNIP: Replikation von Chen & Luedtke (RLS) vor dem Paketbau (Stand 18.12.2026)

Gleiches Prinzip wie bei SMRCSP (`plan-smrcsp-dx-rls-nlrb.md`, R0/R1): Erst wird der Hauptbezug lokal und
originalgetreu nachgerechnet, mit einer vorab festgelegten Regel. Erst danach wird das WS08-Paket gebaut.
SNIP ist Ersatzproblem (`plan-nlrb-neue-probleme.md`, Teil B). Notation nach C&L: x erste Stufe, π^s zweite Stufe,
D sensorfähige Kanten, u^s/v^s Start und Ziel, π̄ aus `psi`.

> **Grundsatz vom 19.12. (Nutzer, `plan-nlrb-neue-probleme.md` Abschnitt 2):** Pflichtarme sind nur Verfahren, die
> auf genau diesem Problem in der Literatur gerechnet wurden und dort das beste Lagrange-Verfahren sind.
> Für SNIP: **RLS** bleibt Hauptbezug (C&L rechnen es auf SNIP und schlagen dort ihren BDD-Nachbau; auch
> Rahmaniani rechnet BDD auf SNIP). **Lbb** ist kein Pflichtarm mehr, weil Luo & Gao SNIP nicht rechnen; Abschnitt 4
> ist entsprechend markiert. Kein Preprint hat SNIP gerechnet, also gibt es keinen Nebenbezug.

## 0. Was schon steht (Bestand vom 18.–24.11.)

| Baustein | Stand | Ort |
|---|---|---|
| Daten, 20 Fokusinstanzen (snipno 3, b ∈ {30, 50, 70, 90}, Instanzen 0–4) | Bodur-Archiv = C&L-Daten, Manifest mit SHA-256 | `BDD3/SNIP/daten/` |
| π̄ | `psi_reformat.txt` gehört nur zu Instanz 0; C&L und Rahmaniani nutzen die Datei trotzdem für alle 5 ([S2]). Für die Replikation daher mit Datei | README [S2] |
| Benders-LP-Schranke | **exakt repliziert** mit eigenem Modell: instance0_50 LB = 0,1334277670 = C&L; LP-Lücken je Budget treffen C&L und Rahmaniani | `bdd3_snip`, README „Befunde“ |
| z* | aus C&L `BendersBnC.txt` (BBC, alle 20 gelöst) | README [S4] |
| BDD3 (Rahmaniani) | **nicht repliziert:** Mit Paper-δ hebt die Lagrange-Phase nicht an (= BD, 26,86 % auf 0_50 statt Paper 3-50 19,20 %). Standardwirt seither (a) mit skalenfreiem δ: 22,82 % | README [S7]–[S10], Audit 23.11. |
| C&L-Originalcode | `snipMaster.py`, `master.py`, `runTest.py` (Commit f68d740), identisch mit der SSLP-Kopie, **auf SNIP noch nie gelaufen** | `BDD3/SNIP/daten/chen_luedtke/` |
| C&L-Ergebnisdateien | je Instanz: BBC (mit Tab.-5-Lauf), RstrMIP K = 10 und K = 20, StrBenders, ihr BDD-Nachbau (δ₀ = 100). **Keine LBC-Datei** (Tab. 4/5 nur als Mittel) | `…/Results_in_the_paper/` |

Neu ist also der Lauf des C&L-Originalcodes auf SNIP. Damit gibt es den Hauptbezug RLS je Instanz auf diesem Rechner.

## 1. Konfiguration (originalgetreu)

| Punkt | C&L (Paper, Dateiköpfe, Code) | wir |
|---|---|---|
| Code | `RunSnip` aus `runTest.py` | unverändert, je Auftrag eigener Arbeitsordner (`repro_cl/`) |
| Benders-Phase | Schnittebenen (`cutpl`), tol 1e-4 (§5.1: auf SNIP keine Level-Methode) | gleich |
| Lagrange | RstrMIP, δ = 50 %, α = 0,1 (§5.1), Level-Parameter 0,01, tol 1e-6, `newn`, `mip` | gleich |
| Tab. 1 | RstrMIP K = 20, Schranke nach 60 min (19 von 20 Dateiköpfen: 3600 s) | `rstrmip20`, 3600 s |
| Tab. 4 | LBC = RstrMIP K = 10, Frühabbruch (5 Runden < 1 % des bisherigen Anstiegs), dann B&C; BBC = Benders-B&C; 7200 s gesamt; Gurobi-Heuristik aus (Fehler in 8.1.1) | `lbc`, `bbc`, 7200 s; Heuristik bleibt aus (Code unverändert) |
| Tab. 5 | zweiter B&C ohne Presolve und Cuts (`doubleRun`) | in `lbc` eingeschaltet (kostet nur den B&C, Ø 71 s); für BBC eigener Arm `bbc5` (bis 2 × 7200 s) |
| Software | Python 3.6.5, Gurobi 8.1.1, NumPy 1 | `.venv-g10`: Python 3.11, **Gurobi 10.0.3**, NumPy 2.4.6. Gurobi 13 verzerrt RstrMIP (SSLP-Befund), ältere als 10 laufen auf dem Mac nicht |
| Gleitkomma | – | SNIP liest r, q, p, π̄ als Python-float bzw. float64; die float32-Falle von SSLP ([K3]) betrifft SNIP nicht. Prüfung in R0 |
| Threads | Gurobi-Standard auf 2 Kernen | 1 Thread je Lauf (`gurobi.env`), wie [R3]/[S5]; höchstens 4 parallel |
| Rechner | i7-7660U, Windows | Mac M1, später WS08 |

## 2. Zielwerte

Aus den C&L-Dateien nachgerechnet (`repro_cl/vergleich.py --paper`). Tab. 1 und die BBC-Werte von Tab. 4/5 treffen
das Paper **exakt**; die Auswertung ist damit geprüft.

| Größe | aus den Dateien | Paper |
|---|---|---|
| Tab. 1 LP-Lücke min / max / Ø | 22,1 / 34,2 / 28,0 % | gleich |
| Tab. 1 nach RstrMIP K = 20, 60 min | 0,8 / 5,9 / 3,0 % | gleich |
| Tab. 4 BBC: gelöst, Ø Zeit, Ø B&C-Zeit | 20/20, 163 s, 116 s | gleich |
| Tab. 5 BBC: gelöst, Ø B&C-Zeit | 9/20, 4534 s | gleich (Ø Zeit 4981 s nicht aus den Dateien nachrechenbar) |
| Tab. 4/5 LBC | keine Datei | 20/20, Ø 2333 / 2385 s, B&C 71 s, 1231 / 4236 Knoten |

Je Instanz für die R-Stufen (Lücke in % zu z*):

| Instanz | z* | LP | K = 20 nach 600 s | K = 20 nach 3600 s | BBC Zeit |
|---|---|---|---|---|---|
| instance0_30 | 0,21643 | 22,3 | 11,3 | 1,3 | 72 s |
| instance0_50 | 0,18244 | 26,9 | 15,7 | 2,5 | 165 s |
| instance0_70 | 0,15011 | 29,0 | 18,8 | 2,9 | 213 s |
| instance0_90 | 0,12149 | 31,0 | 22,1 | 3,4 | 179 s |

Wichtig für die Geschichte: Auf SNIP ist **BBC 14-mal schneller als LBC** (163 gegen 2333 s). Die Kernaussage
NLrb gegen RLS kann gelten, der Bestwert-Anspruch nicht (steht so schon in der Kandidatentabelle).

## 3. Lokale Replikationstests (Mac, vor dem Paketbau)

Werkzeug: `BDD3/SNIP/repro_cl/` (`lauf.py`, `auftrag.py`, `verfahren.py`, `vergleich.py`), Aufbau wie
`BDD3/SSLP/repro/`. Stufen sind in `lauf.py` fest hinterlegt, die Regel in `vergleich.py`.

### R0: Rauchtest (≈ 16 min Wandzeit, 3 Läufe parallel)
- `bbc` auf instance0_30 und instance0_50, `rstrmip20` auf instance0_50 mit 900 s (Runden 1–3).
- Prüft: Der Code läuft unter Gurobi 10 und NumPy 2. LP-Schranke und Optimum treffen die Dateien (Regel (a)).
  Zeit je RstrMIP-Runde gegen C&L (dort Runde 1 nach 361 s). Speicherspitze je Lauf (für die Zahl paralleler Läufe).
- Befehl (aus `BDD3/SNIP`): `../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe r0 --parallel 3`

### R1: Replikation, ein Fokusfall je Budget (≈ 2–3 h Wandzeit, 4 parallel)
- instance0_{30, 50, 70, 90} × {`bbc`, `rstrmip20`, `lbc`}, 12 Aufträge. Erst BBC (≈ 5 min), dann RstrMIP (60 min),
  dann LBC (≤ 7200 s, C&L-Mittel 2333 s).
- Befehl: `../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe r1 --parallel 4`, danach `repro_cl/vergleich.py <suite>`.

**Regel (vorab festgelegt, im Code fest):**
- **(a) Modell gleich:** Bei allen 4 BBC-Läufen liegt die LP-Schranke relativ ≤ 1e-6 an der C&L-Datei, das Optimum
  relativ ≤ 1e-4 an z*, und der Lauf ist gelöst.
- **(b) Tab. 1:** Die RstrMIP-Lücke (K = 20) nach 60 min liegt je Instanz höchstens 1,5 Prozentpunkte über C&L und im
  Mittel höchstens 1,0 Prozentpunkte darüber. Besser als C&L zählt als erfüllt.
- **(c) Tab. 4:** LBC und BBC lösen alle 4, und LBC braucht im Mittel mindestens 3-mal so lange wie BBC (C&L: 14-mal).
- **Replikation bestanden = (a) ∧ (b) ∧ (c).** Tab. 5 (LBC ohne Presolve/Cuts) und die Zeiten je Instanz sind
  nur Befund.
- Bei Fehlschlag: (a) verfehlt heißt Daten- oder Modellfehler, also Halt und Ursache suchen. (b) verfehlt heißt
  wahrscheinlich Solverpfad (vgl. SSLP mit Gurobi 13); dann die Runden gegen die Datei legen und berichten, ohne
  Parameter nachzustellen. (c) verfehlt wird so berichtet, wie es ausfällt.

### R2 (alle 20 Instanzen)
- Alle 20 Instanzen × `kern` (bbc, rstrmip20, lbc): rund 30–35 h Rechenzeit, Stufe `r2` (60 Aufträge).
- Stufe `tab5`: `bbc5` auf allen 20 für Tab. 5 (+ ≈ 25 h Rechenzeit).
- Danach ist RLS (= LBC) Hauptbezug je Instanz, mit derselben Software wie die späteren NLrb-Arme.

### Gesamtpaket für die WS08 (18.12., Nutzerauftrag „alle Stufen zusammen“)
Auftrag `BDD3/SNIP/AUFTRAG_CL_REPLIKATION.md`, alle Stufen nacheinander und allein auf der WS08:

| Block | Stufe | Aufträge | parallel | Dauer | Halt |
|---|---|---|---|---|---|
| 0 | Stand | – | – | 5 min | Tabellen aus den C&L-Dateien falsch |
| 1 | R0 | 3 | 3 | ≈ 20 min | Rückgabe ≠ 0 oder (a) verfehlt |
| 2 | R1 | 12 | 12 | ≈ 2–2,5 h | (a) verfehlt; (b)/(c) nur berichten |
| 3 | R2 | 60 | P aus Speicherregel, höchstens 60 | ≈ 2–2,5 h | (a) verfehlt |
| 4 | Tab. 5 | 20 | 20 | ≈ 1,5–4 h | (a) verfehlt |
| 5 | Bericht | – | – | – | – |

- **Speicherregel:** S = 3 × Höchstwert aus R0, P = min(60, ⌊0,8 · frei / S⌋).
- R2 rechnet instance0 noch einmal mit, damit alle 20 unter derselben Last messen. R1 gegen R2 zeigt den
  Lasteinfluss.
- **Befund [C1] (Ladeprobe 18.12.):** Der veröffentlichte C&L-Code läuft auf SNIP nicht. `SNIPinst.SolveBendersSub`
  hängt an `self.BendersCuts` an, das nirgends angelegt und nirgends gelesen wird. Das gibt einen AttributeError
  schon in `BuildPrimal`.
  - Reparatur ohne Eingriff in die C&L-Datei: `repro_cl/auftrag.py` legt nach `readData` einen leeren Speicher je
    Szenario an. Das ist verhaltensneutral.
  - Danach laden Code und Daten (9,6 s, 374 MB). r und p sind float64, die float32-Falle von SSLP entfällt.
  - `runTest.py` importiert auch `sslpMaster`/`sslpvMaster`. Der Läufer nimmt daher den vollständigen Codeordner
    unter `BDD3/SSLP/daten/chen_luedtke`.
- **Noch nie gelaufen:** die Pfade RstrMIP, Frühabbruch und B&C. Block 1 ist der erste echte Rauchtest. Die WS08
  darf weitere C&L-Fehler nur verhaltensneutral wie [C1] beheben, sonst hält sie an.
- **Repo:** Instanzen, die 40 C&L-Ergebnisdateien für z* und Tab. 1, `repro_cl/`, Auftrag und Plan sind in der
  Positivliste. Der C&L-Originalcode (5 Dateien) ist vorbereitet, aber auskommentiert: Er geht erst nach Freigabe des
  Nutzers ins private Repo.

## 4. Was für NLrb auf SNIP danach kommt (nicht Teil dieses Tests)
- **Kern:** Unsere RLS/Lbb/NLrb-Arme laufen auf dem eigenen Nachbau (`BDD3/SSLP/sslp_wirte`, Prüfregel [K4]:
  bitgenau gegen das Original). Für SNIP fehlt ein SNIP-Szenarioteil: Benders-Phase mit Schnittebenen statt Level,
  Lagrange-Unterproblem als MILP mit 320 Binärkopien und stetigem π, α = 0,1. Daten und Modell liefert `bdd3_snip`.
  Prüfung wie [K4] gegen die R1/R2-Läufe des Originals. Ohne float32-Thema ist Bitgleichheit direkt zu erwarten.
- **Wechselregel:** Paper-Regel = Frühabbruch von LBC (bei C&L auf SNIP so gerechnet), daneben Orakel-Wechsel.
- **Lbb:** Luo & Gao rechnen SNIP nicht. **Nach dem Grundsatz vom 19.12. kein Pflichtarm**; höchstens Zusatz auf
  Wunsch des Nutzers.
- **BDD:** nur als Paperwert (C&L-BDD Ø 20,7 %, Rahmaniani Tab. 1). Eigener BDD3 ist nicht repliziert, und RLS
  liegt ohnehin weit vorn (Ø 3,0 %).
- **Netz:** Alle 20 Instanzen teilen Graph, D und die 456 Szenarien und unterscheiden sich nur in b und r. Frische
  Instanzen für Training und Test brauchen einen Generator (z. B. r neu ziehen, andere Budgets). Dabei ist die
  π̄-Frage offen: Datei oder `--psi berechnet`.

## 5. Entscheide für den Nutzer
1. **Threads:** 1 je Lauf (Vorschlag; gleich wie SSLP und alle NLrb-Vergleiche) oder Gurobi-Standard (näher an
   C&L, aber nicht vergleichbar mit unseren Armen).
2. **R1-Instanzen:** instance0_{30,50,70,90} (Vorschlag; Instanz 0 ist die einzige, zu der `psi` wirklich passt,
   und 0_50 ist unser Pilotfall) oder je Budget eine andere Instanz.
3. **Tab. 5 für BBC** (`bbc5`): im Gesamtpaket als Block 4 enthalten (+ ≈ 25 h Rechenzeit, ≈ 1,5–4 h Wandzeit);
   vor dem Push streichbar.
4. **π̄ für frische Instanzen** (später, vor dem Netz): Datei-Konvention oder korrektes SNIP.
5. **C&L-Originalcode ins private Repo:** nötig für das WS08-Paket (offen).

Rechnerlage: R0–R2 und Tab. 5 laufen als Gesamtpaket auf der WS08 (Abschnitt 3). Ein Rauchtest auf dem Mac wäre
nur R0 (≈ 16 min) und nur nach „Jetzt starten“, wenn SMRCSP-R1 den Mac nicht belegt.


## S0–S4 auf der WS08

Der Ablauf bis zum eingefrorenen Hauptlauf steht in `BDD3/SNIP/AUFTRAG_WS08.md`. S1 übernimmt das Replikationspaket. S2 prüft den SNIP-Wirt je Runde gegen C&L. Der Original-Läufer initialisiert die reinen Protokollfelder `MaxSize` und `MinSize` auch bei leerem `ScenSet`. Für LBC liest K4 die Iterationszeilen aus der gemeinsamen `_BnC.txt`.

S3 verwendet 12 frische Trainingsinstanzen in den zwei SSLP-Trainingsdurchgängen und vier weitere Instanzen für die Online-Freigabe. Die acht frischen Testinstanzen und 20 veröffentlichten Instanzen gehen erst in die eingefrorene Liste für den Hauptlauf. Die SNIP-Merkmale verwenden eine Zeile pro Sensorkante. Der gemeinsame Kern liefert die Eingaben für Bauform C. Für die veröffentlichten Instanzen gilt die archivierte π̄-Datei, für neue Instanzen das jeweils berechnete π̄.

S4 endet nach dem Rauchtest mit `URTEIL S4 bereit HALT`. Die Konfiguration und die Modell- und Instanzdaten werden beim späteren Hauptlauf gegen ihre Hashes geprüft.
