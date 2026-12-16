# Entwurf: λ-Köpfe mit Trainingspunkten aus dem B&C-Bereich (16.12.2026)

Stand: Entwurf zur Besprechung, nichts gebaut, nichts gerechnet.

## Anlass

Nachtlauf 15./16.12. (`nacht/BERICHT.md`, `nacht/AUSWERTUNG.md`):
- Die höhentrainierten Köpfe (SU-A, U-B) erreichen jede Lücke an der Wurzel in 0,5–0,7 der Zeit von Netz 2.
- B&C braucht danach bei gleicher Lücke etwa das 1,7- bis 2,9-Fache. Online gehen sie bei KP 0,5 % auf 1,6–2,1 × Netz 2,
  mit Orakel-Wechsel auf 0,85–0,89.
- Die bisherigen Zielpunkte sind ŷ, y* und ŷ_next. Alle liegen auf der Wurzelbahn, keiner dort, wo B&C sucht.

**Frage:** Werden die Cuts im B&C nützlicher, wenn das Höhenziel auch ganzzahlige Punkte nahe ŷ enthält? Und kommt
der Wurzelgewinn dann in der Gesamtzeit an?

## 1. Neue Trainingspunkte

Alle Punkte sind binär. Die Höhe ist dort exakt definiert, Nenner N(z) = Q_s(z) − θ̂_s(z). Ein Punkt zählt, wenn
N(z) > NENNER_MIN · max(1, |Q_s(z)|), wie bisher.

| Kürzel | Punkte je Zustand | Quelle | Kosten |
|---|---|---|---|
| R | gerundeter Anker ȳ = round(ŷ) | Q1 (Block Q): Q_s(ȳ) liegt exakt vor | keine |
| K | k = 5 Kippungen von ȳ: die Anlagen j mit ŷ_j am nächsten an 0,5 | Q1: Δ_j liegt exakt vor | keine |
| M | bis zu 5 beste ganzzahlige Lösungen des Masters am Zustand (Gurobi-Lösungspool, 10 s, MIPGap 1 %) | neu: Master aus den Zeilen bis zur Runde des Zustands (`hoehe.bewerte_job` mit `mit_master` baut ihn schon) | 1 Master-MIP je (Instanz, Runde) plus je Punkt 1 Rekurs-MILP je Szenario (≈ 5 ms) |

- R und K sind „nahe am Anker“.
- M sind die Punkte, die B&C mit diesen Cuts tatsächlich ansteuern würde. Das ist am nächsten an der Frage.
- Knotenlösungen (LP an B&C-Knoten) bleiben vorerst draußen: Sie sind fraktional (Nenner unsicher) und brauchen einen
  Callback-Lauf je Zustand. Sie kommen nur dazu, wenn M nicht reicht.

Datenbau: M einmal je (Instanz, Runde), nicht je Szenario. Grob 12 Instanzen × ≈ 40 Runden ≈ 500 Master-MIPs, dazu
500 × 5 Punkte × 50 Szenarien ≈ 125.000 Rekurs-MILPs. Auf der WS08 etwa 15–20 min.

## 2. Ziel

Wie U-B, nur mit größerer Punktmenge: soft-min τ der relativen Höhe über den **Kern {ŷ, y*, ŷ_next}** (wie U-B) ∪
Zusatzpunkte, geklemmt auf [−3, 1], Zustandsgewicht wie bisher.
- Der Kern bleibt in allen neuen Zellen gleich (Nutzer 16.12.). So ändert sich gegenüber U-B nur eines, die
  Zusatzpunkte; U-B ist der direkte Bezug ohne neues Training.
- y* fällt wie bisher automatisch weg, wo sein Nenner ungültig ist (rund 50 % der Zustände).
- τ je Faltung **übernommen von U-B** (F0 0,05, F1 0,2, F2 0,05), kein neues Wählen. Gleiches Setup wie U-B.

## 3. Zellen (nur Ebene U, Nutzer 16.12.)

Nur Ebene U, von Null an, ohne Label. Gründe:
- U ist das einfachere Modell: Es braucht weder λ*-Labels noch ein vortrainiertes Netz 2.
- Offline lag U gleichauf mit SU (U-B −0,325, SU-A −0,326), an der Wurzel war U am schnellsten, mit Orakel-Wechsel
  leicht vorn (0,85 gegen 0,89).
- U hatte bei gleicher Lücke den größten B&C-Nachteil. Dort sollte der neue Hebel am deutlichsten wirken.

Bekannt und in Kauf genommen: Mit festen Wechselregeln war U-B online schwächer als SU-A (KP 0,25 %: ≥ 427 s und
11/12 gegen 370 s und 12/12). SU-A läuft nicht noch einmal online; sein Ergebnis aus dem Nachtlauf gilt.

Alles andere wie im Nachtlauf: Ersatzmodell mit Nachschärfen, 6 Runden, 3 Faltungen, Netz-2-Eingaben, Lernrate 1e-3.

| Zelle | Punkte |
|---|---|
| U-B | Bezug aus dem Nachtlauf (Modelle liegen vor, kein neues Training) |
| **U-B+RKM** | Kern + R + K + M |

Nur eine neue Zelle: Offline sagt nichts die Gesamtzeit voraus (Regel M), eine Auswahl zwischen Punkttypen wäre fast
Zufall, und online geht ohnehin nur ein Arm. Wirkt U-B+RKM, zerlegt ein späterer Lauf, welcher Punkttyp es war.
3 Trainings je Runde (3 Faltungen), etwa 20–30 min für 6 Runden.

**Nachschärfen:** Das Ersatzmodell L_s(λ) braucht auch an den neuen Punkten genug Cache-Zeilen. Die exakten Lösungen
aus R, K und M kommen in den Cache, bevor das Training beginnt.

**Mischform (kein Training):** Arm „U-B → Netz 2“. U-B schlägt λ vor, bis der LB-Anstieg je Phase unter 1 % fällt.
Danach schlägt Netz 2 vor, bis zum Wechsel in den B&C. So stammen die letzten Cuts vor dem B&C von Netz 2. Im Wirt
ist das ein Schalter im Vorschlag (zwei Modelle, Umschaltpunkt nach der Phasenregel). Die Umschaltschwelle 1 % ist
vorab gesetzt: Bei U-B liegt die Lücke dort etwa bei 1,5–2 %.

## 4. Messung

Offline sagt laut Regel M nichts die Gesamtzeit voraus. Deshalb entscheidet online. Offline wird nur vorgefiltert.

**Offline (Vorfilter):**
- Leitmaß wie im Nachtlauf (Wurzel).
- Neu: Höhe an den M-Punkten der Bewertungsstichprobe.
- U-B+RKM geht online, wenn sie im Leitmaß nicht mehr als 10 % hinter U-B liegt.
  Ein Wurzelverlust ist erlaubt, falls B&C ihn ausgleicht.

**Online gen12 (Block O, allein):** 5 Arme: Netz 2, U-B, U-B+RKM, die Mischform U-B → Netz 2 und **RLS
(veröffentlicht)**, Arm `cl` in `gesamtzeit/lauf.py`: C&L-Verfahren nach Originalspezifikation (RstrMIP, Parameter des
Papers, Gurobi 10), mit eingebautem Frühabbruch des Papers und anschließendem B&C. RLS ist Vergleichsarm, nicht
Kandidat für Regel O.
- Netz 2 und U-B laufen neu mit: direkter Bezug, und wegen des Lastrauschens der WS08 (±30 %) im selben Lauf.
- SU-A läuft nicht mit (Ergebnis aus dem Nachtlauf gilt).
- Lbb läuft nicht neu: Seine dichten Stände werden auf dem alten O-Lauf `20261216-030156_nacht_O` nachgerechnet
  (`cuts.npz` liegen vor).

Danach dichte Stände für alle 5 Arme (und Lbb auf dem alten Lauf).

**Neu bei den dichten Ständen:** feste Diagnose-Stände L0,75 und L1 mit B&C-Limit fest 1.800 s, nicht an T_ref gebunden,
nur für Netz 2, U-B, U-B+RKM und die Mischform. Nur so wird der B&C-Vergleich bei gleicher Lücke unzensiert. Diese
Stände sind nur Diagnose, nicht Wechselregel.

**Regel (vorab):**
- Ein neuer Arm trägt, wenn er mit seiner besten festen KP-Regel aus {0,05 %, 0,1 %, 0,15 %, 0,25 %, 0,35 %, 0,5 %} ≤ 0,90 × Netz 2 mit
  dessen bester fester Regel liegt (SGM, gen12) und auf ≥ 7/12 Instanzen schneller ist.
- Die Regelwahl im Nachhinein auf denselben Instanzen wird im Bericht als solche ausgewiesen. Ein Gewinn wird erst auf
  frischen Instanzen bestätigt (eigener Lauf).
- **Diagnose:** B&C-Zeit bei gleicher Lücke (L0,75, L1), neuer Arm und Mischform gegen U-B. Sinkt sie, wirkt der Hebel,
  auch wenn die Gesamtregel noch nicht greift.

## 5. Ablauf und Dauer (WS08, grob)

1. Datenbau M (20 min), Cache ergänzen.
2. Training U-B+RKM, 6 Runden (30 min), Bewertung und Bericht (15 min).
3. Mischform im Wirt bauen und auf dem Mac rauchtesten (vor dem Lauf).
4. O: 5 Arme × 12 Instanzen (etwa 2,5 h, allein; RLS dauert länger).
5. Dichte Stände für 5 Arme und Lbb (alter Lauf): KP-Menge, Paper-Regel, Diagnose-Stände (etwa 1,5 h, allein).
6. Bericht.

Zusammen etwa 5 h.

## 6. Entscheidungen (Nutzer 16.12.)

- Instanzen: die alten gen101–112 (Mechanikfrage auf denselben Instanzen wie der Nachtlauf). Bestätigung auf frischen
  Instanzen mit vorab festgelegter Regel folgt in einem eigenen Lauf, falls U-B+RKM oder die Mischform trägt.
- Kern ŷ, y*, ŷ_next; τ je Faltung von U-B übernommen (Abschnitt 2).
- Nur eine neue Zelle U-B+RKM; SU-A nicht erneut online; Lbb nur dichte Stände auf dem alten O-Lauf; Diagnose-Stände nur L0,75 / L1 für 4 Arme (Durchsicht 16.12.).
- Nur Ebene U (Abschnitt 3); Mischform U-B → Netz 2 als eigener Arm in O.
- RLS nach Originalspezifikation (Arm `cl`) als Vergleichsarm in O; Paper-Abbruchregel als zusätzliche Regel und Stand für alle Arme.
- Punktmenge M: bis zu 5 Pool-Lösungen je Master-MIP, Zeitlimit 10 s, MIPGap 1 %.
- Umschaltschwelle der Mischform: fest 1 % LB-Anstieg je Phase.
- Regelvergleich: beste feste KP-Regel je Arm aus {0,05 %, 0,1 %, 0,15 %, 0,25 %, 0,35 %, 0,5 %}. Die Stände 0,05 /
  0,1 / 0,15 % sind neu in `switch_staende.py`. Grund: Die Köpfe hatten ihr Optimum am Rand der alten Menge (KP 0,25 %),
  mit 25–40 % Abstand zum Orakel.
- Zusätzlich die **Abbruchregel des C&L-Papers** als Stand und Regel für alle Arme: Wechsel, sobald der LB-Anstieg
  über die letzten 5 Phasen kleiner ist als 1 % des Gesamtanstiegs seit der LP-Schranke (Phase = |S| bearbeitete
  Szenarien, bei RLS eine Runde; Umsetzung wie `frueh_index` in `gesamtzeit/lauf.py`). Auf den Bahnen des Nachtlaufs
  feuert sie nach 9–18 Phasen bei einem Anstieg je Phase von 0,00–0,09 %, mit Wurzelzeiten von 525–560 s (SGM).
  Sie wird als eigene Regel „Paper“ ausgewiesen, neben der KP-Menge.
- KP 0,5 % bleibt drin: Es ist der O-Lauf selbst (keine Zusatzkosten) und der Bezug T_ref der dichten Stände.
  Regel O und alle bisherigen Ergebnisse sind daran gemessen, und bei |S| = 200 war es für Netz 2 optimal.
  Außerdem ist es der früheste Wechsel. Dort hängt B&C am stärksten an der Cut-Menge, und dort verloren die Köpfe am
  meisten (gen103–106 an der Kappe). Wenn die B&C-Punkte wirken, sollte es sich bei KP 0,5 % am deutlichsten zeigen.

Keine offenen Punkte mehr. Nächster Schritt: Paket bauen (Datenbau M, Zellen RK/M/RKM in `hoehe.py` /
`hoehe_torch.py` / `nacht_t.py`, Mischform im Wirt, feste Diagnose-Stände in `switch_staende.py`), Rauchtest auf
dem Mac, dann WS08-Auftrag.
