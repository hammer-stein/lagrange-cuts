# Conceptpool

Stand: 14.11.2026

## Wozu diese Datei da ist

Hier werden spannende Konzepte aus verschiedenen Richtungen gesammelt, die **nicht** Teil des aktuellen Modells sind. Hinein gehören zwei Arten von Konzepten:

1. **Grundlegende Alternativen.** Eine KI entwickelt einen Ansatz, der eine **Säule** des Modells verändern, ersetzen oder streichen würde. In einem **Bausteinlauf** wird so etwas nie direkt umgesetzt, sondern hier abgelegt. In einem **Säulenlauf** landen hier die Alternativen, die geprüft, aber nicht übernommen wurden.
2. **Zurückgestellte Konzepte.** Ideen, die jetzt noch nicht umgesetzt werden, aber für spätere Ansätze interessant sein könnten (z. B. für das neuronale Netz, andere Problemklassen, mehrstufige Probleme).

Nicht hinein gehören Detailverbesserungen an Bausteinen. Die werden direkt im Modell umgesetzt und in der Übergabe-Notiz begründet.

Ein Eintrag verändert das Modell nicht. Übernommen wird ein Konzept nur in einem Säulenlauf, den der Nutzer beauftragt. Dann wird der Eintrag auf Status „übernommen“ gesetzt und auf die Stelle im Modell verwiesen.

### Säulen und Bausteine

- **Säule:** ein tragendes, eindeutiges Konzept eines Ansatzes. Fällt es weg, ist es ein anderer Ansatz.
- **Baustein:** jede Ausgestaltung einer Säule: Schritte, Formeln, Parameter, Varianten, Alternativen. **Modifikationen sind immer Bausteine.**
- **Säulenlauf:** Säulen dürfen aufgebaut, verändert, ersetzt oder gestrichen werden.
- **Bausteinlauf:** Säulen bleiben fest, nur Bausteine werden verbessert.

Die Regeln stehen verbindlich in `ablauf.md`, Regel R8.

### Vorlage für einen Eintrag

```markdown
## K<n> <Titel>

- **Herkunft:** <Lauf / Chat, KI, Datum>
- **Status:** Idee | ausgearbeitet | getestet | übernommen | verworfen
- **Betroffene Säulen:** <z. B. S5 des Modells in lagrange-cuts-ml-notizen.md>
- **Kern in einem Satz:** <…>

### Beschreibung
### Belege
### Was daran interessant ist
### Offene Fragen und Risiken
### Bezug (Dateien, Literatur)
```

### Übersicht

| Kennung | Titel | Status | Betroffene Säulen |
|---|---|---|---|
| K1 | Gedächtnis-Cut: Neu-Lösen statt Reparieren, A und B als ein Verfahren | getestet (Spieltest, SSLP-Vortest der Cut-Höhe) | S4, S5 |
| K2 | Punkte statt Multiplikatoren vorschlagen | Idee | S3, Netz |
| K3 | Methode A per Gedächtnis-LP statt Bundle | getestet (Spieltest, SSLP-Vortest der Cut-Höhe) | S4 |
| K4 | Tsay 1, Tsay 2 und gelernte Kontaktbereiche für CFL-S | Ideen; Randsekante allgemein widerlegt | CFL-S: S3, Netz und Orakel |
| K5 | Laufender Mittelwert als Lagrange-Anker in BDD3 | Idee (Einschätzung mit Ankerdaten) | BDD3: Ankerwahl, PROX, Netz |

---

## K1 Gedächtnis-Cut: Neu-Lösen statt Reparieren, A und B als ein Verfahren

- **Herkunft:** Claude, Lauf 001 (19.10.2026); präzisiert von ChatGPT in Lauf 002; schlanke Fassung im Chat am 19.10. abends. Am 20.10. aus dem Modell herausgenommen, weil es Säule S5 (Kernpunkt-Cut mit Reparatur) grundlegend verändert.
- **Status:** getestet. Spieltest und SSLP-Vortest der Cut-Höhe liegen vor, kein End-to-End-Lauf.
- **Betroffene Säulen:** S5 (das Reparaturprinzip entfällt), S4 (A und B werden zwei Modi desselben Verfahrens).
- **Kern in einem Satz:** Statt eine zu flache Steigung schrittweise steiler zu machen, kommt jeder vom Prüf-MIP gefundene verletzende Plan ins Gedächtnis, und ein LP über alle bekannten Punkte schlägt die nächste Steigung neu vor.

### Beschreibung

**Der Weg vom ursprünglichen B zum Gedächtnis-Cut**

| Stufe | Wann | Was B ist |
|---|---|---|
| 1. Ursprung | Nutzer, 19.10. vormittags | Cut dauerhaft straff bei x^k. Ein Netz sagt eine flache Steigung vorher, bewusst leicht über Q_s. Danach 1–2 gleichmäßige Abstiege, bis der Cut wieder unter Q_s liegt. |
| 2. Präzisiert | Notizen, 19.10. | Gleichmäßiger Abstieg entlang der Haltrichtung d als Dinkelbach-Iteration. Netz sagt den Randpunkt vorher, Sicherheitsabstand δ getrennt. Verlust „Höhe nach der Reparatur“. |
| 3. Ohne Netz | Testplan, 19.10. | Start aus dem Gedächtnis-LP (B-LP), innerer Kernpunkt x̂_ε, gezielte statt gleichmäßige Reparatur, Rückfall auf SB. Das ist der Stand, auf den das Modell am 20.10. zurückgesetzt wurde. |
| 4. Gedächtnis-Cut | Lauf 001 | Reparatur ersetzt durch Neu-Lösen des LP (Zeilengenerierung). A und B lösen dasselbe LP, nur Zielpunkt und eine Gleichung unterscheiden sich. Ohne Bestätigung Rückfall auf SB. |
| 5. Präzisiert | Lauf 002 (ChatGPT) | Zielwert t = Q_s^lb(x^k) statt Q_s(x^k). Bestätigung über δ = β − min(β, ObjBound). Obergrenze W gilt nur für denselben Kopiebereich. Keine allgemeine Dominanz über SB. |
| 6. Schlank | Chat, 19.10. abends | K = 1 (ein LP, ein Prüf-MIP pro Aufruf), kein SB-Rückfall, steiler Cut A′ immer an. Gleiches MIP-Budget wie die Basis. |

**Das Verfahren (Stufen 4 und 5).** Gedächtnis Z_s mit Punkten z_i und zulässigen Kosten q̄_i ≥ Q_s(z_i). Gesucht ist ein Cut (μ, β):

  W_s = max μ⊤p + β  s.t.  μ⊤z_i + β ≤ q̄_i  für alle i,  (μ, β) ∈ E

- **Modus A** (Anker-Generator): p = x̂^k, E ohne Einschränkung. W_s ist die Mischungs-Obergrenze U_s(p).
- **Modus B** (x^k-Generator): p = x̂_ε, E = {μ⊤x^k + β = t}, t = Q_s^lb(x^k).

Ablauf je Aufruf:
1. LP lösen: (μ, β), W_s.
2. Nur A: Erreicht ein vorhandener Cut am Anker W_s − tol, wird kein MIP gerechnet.
3. Prüf-MIP bei μ: b = min(β, ObjBound), δ = β − b. Der Cut (μ, b) geht in den Master, der gefundene Punkt ins Gedächtnis.
4. δ ≤ tol: bestätigt, der Cut ist optimal in seiner Klasse. Sonst zurück zu 1, höchstens K MIPs.
5. Nur B, ohne Bestätigung: SB-Cut bei x^k (entfällt in der schlanken Fassung, dort sorgt A′ für Trennung und Endlichkeit).

**Schlanke Fassung (Stufe 6), Begründung über die Kosten.** Pro Szenario und Runde braucht die Basis etwa 1,8 Cut-MIPs (SB am Anker, SB bei x^k in 53 von 64 Runden). A + B mit K = 5 brauchen nach den Vortest-Zahlen etwa 5,9 (A 2,5; B 3,7 in 83 % der Runden; SB-Rückfall in 40 % davon). Im ungünstigsten Fall sind es 11 MIPs (A 5, B 5, SB 1), möglicherweise nur für einen bereits bekannten Cut. Mit K = 1 und ohne SB-Rückfall sind es höchstens 2, so viel wie in der Basis. Das Lernen wandert dann aus der Runde in die Benders-Schleife: ein MIP pro Runde, das Gedächtnis wächst über die Runden.

### Belege

Spieltest (Lauf 001): 8 Standorte, exaktes Orakel über alle 256 Pläne, entspricht der binären Kopie.

| | früh | spät |
|---|---|---|
| A, K = 5: Lücke zur Hülle am Anker | 0,000 % | 0,000 % |
| A, K = 5: MIPs pro Runde | 3,1 | 0,8 (55 % der Runden ohne MIP) |
| A, K = 1: Lücke | 3,6 % | 0,02 % |
| B, K = 5: Qualität am Kernpunkt (0 = steiler Cut, 1 = Magnanti–Wong), Median | 0 (Rückfall) | 1,00 |
| B, K = 5: MIPs einschließlich Rückfall | 6,0 | 2,5 |
| Vergleich: B mit gezielter Reparatur (Säule S5), Qualität | −0,67 | 1,00 (2,8 MIPs) |

SSLP-Vortest (Lauf 002, ChatGPT): Seeds 100–107, jede fünfte Runde der Basis-Trajektorien, binäre Kopie, K = 5.

| | bestätigt | Prüf-MIPs je Aufruf | Runden mit Höhengewinn > 0,1 % der Kostenskala |
|---|---:|---:|---:|
| A gegen LP-Cut am Anker | 396/500 | 2,47 | 92/100 |
| B (nur neue Cuts) gegen SB am Kernpunkt | 302/500 | 3,74 | 95/100 |

Höhengewinne sind keine Zielfunktions- oder Laufzeitverbesserungen.

### Was daran interessant ist

1. **Zwei Näherungen statt einer.** Die Cuts nähern Q_s von unten, das Gedächtnis von oben (billigste Mischung bekannter Punkte). Das LP ist die Stützgerade der oberen Näherung. Daraus folgt für jedes Szenario und jeden Punkt eine kostenlose, beweisbare Lücke, die zeigt, wo weitere MIPs lohnen.
2. **Jedes MIP zählt mehrfach.** Ein Prüf-MIP zertifiziert den aktuellen Cut und verbessert alle künftigen, in allen Runden, an allen Ankern, in beiden Modi. Auch die Q-Auswertungen für die obere Schranke werden mitverwertet. Das Gedächtnis ist ein nichtparametrisches Modell von Q_s, ein „Lernen ohne Netz“.
3. **Magnanti–Wong fast zum Preis von SB.** Statt eines zweiten, oft schwierigeren Subproblems genügt ein kleines LP über bekannte Punkte. Der Kernpunkt kommt gratis aus dem laufenden Mittelwert.
4. **Billiger Zugang zur binären Hülle.** Mit binärer Kopie nähert das Gedächtnis die konvexe Hülle über den binären Punkten an, die über dem LP-Cut liegt. Dort zeigt der Vortest den größten Abstand.
5. **Folge für das Netz.** Das Gedächtnis-LP ist der natürliche Gegner jeder gelernten Steigung. Ein Netz hätte vor allem früh eine Aufgabe, wenn das Gedächtnis klein ist.

### Offene Fragen und Risiken

- Höhere Cuts am Anker oder Kernpunkt trennen bei x^k nicht unbedingt besser. End-to-End ist nichts gemessen.
- Mit stetiger Kopie bringt Modus A laut Test 2a des Codes nichts.
- In frühen Runden bestätigt Modus B im Spieltest nie.
- B mit K = 1 ist nicht getestet.

### Bezug

- Die erste Fassung des Exposés beschrieb diese Fassung (Stufen 4 und 5, K = 5 mit SB-Rückfall); sie liegt unter `sicherung/009_expose_main.tex`. Das aktuelle Exposé in `expose/` beschreibt das Modell mit B mit Reparatur.
- Skripte: `spieltest/check_simple*.py` (Spieltest), `spieltest/preflight_sslp_002.py`, `spieltest/batch_preflight_002.py` (Vortest), Ergebnisse in `spieltest/ergebnisse_002_vortest.md`.
- Literatur: Chen und Luedtke (2022) speichern beim Erzeugen von Lagrange-Cuts ebenfalls alle gefundenen Lösungen über die Iterationen, lösen ein eingeschränktes Cut-Problem darauf und prüfen mit dem Szenario-MIP. Der Mechanismus ist also bekannt. Möglicherweise neu: die Magnanti–Wong-Variante bei x^k mit laufendem Mittelwert als Kernpunkt, die Obergrenze U_s als Zertifikat und Abbruchregel je Szenario, der Einbau mit gleichem MIP-Budget, die binäre Kopie als Hebel. Vor einer Veröffentlichung gezielt prüfen.

---

## K2 Punkte statt Multiplikatoren vorschlagen

- **Herkunft:** Claude, Chat am 20.10.2026 (Analyse von K1)
- **Status:** Idee
- **Betroffene Säulen:** S3 (Gedächtnis) und die spätere Rolle des Netzes
- **Kern in einem Satz:** Statt eine Steigung vorherzusagen, schlägt ein Netz oder eine einfache Heuristik vielversprechende Pläne z vor, die mit einer Q-Auswertung bei festem z ins Gedächtnis kommen.

### Beschreibung

Das Gedächtnis wird bisher nur durch Punkte gefüllt, die ohnehin anfallen (Q-Auswertungen bei x^k, Prüf-MIPs). Gezielt gewählte zusätzliche Punkte, etwa Nachbarn von x^k (ein Server mehr oder weniger) oder vom Netz vorgeschlagene Pläne, könnten die obere Näherung früh schärfen. Eine Q-Auswertung bei festem z ist meist leichter als ein Lagrange-Subproblem, und jeder Punkt hilft allen künftigen Cuts.

### Was daran interessant ist

- Ein falscher Vorschlag schadet nicht, er kostet nur eine Auswertung.
- Punkte vorzuschlagen ist eine Aufgabe nahe an Primalheuristiken und eventuell leichter zu lernen als Multiplikatoren.

### Offene Fragen

- Lohnt eine zusätzliche Auswertung gegenüber einem Prüf-MIP, das ebenfalls einen Punkt liefert?
- Welche Nachbarn sind am informativsten (z. B. die mit dem größten Beitrag zur Mischung U_s)?

---

## K3 Methode A per Gedächtnis-LP statt Bundle

- **Herkunft:** Claude, Lauf 001 (als Teil von K1); nach dem Zurücksetzen von B am 20.10. zunächst als Baustein von S4 behalten; in Lauf 010 (Säulenlauf, 20.10.) aus dem Modell genommen.
- **Status:** getestet. Spieltest und SSLP-Vortest der Cut-Höhe, kein End-to-End-Lauf.
- **Betroffene Säulen:** S4. Ersetzt Warmstart und Bundle-Schritte durch ein LP über alle Gedächtnispunkte.
- **Kern in einem Satz:** Am Anker schlägt ein LP über alle bisher ausgewerteten Punkte die Steigung vor, ein MIP prüft sie, und ein verletzender Punkt führt zu einem neuen LP (Spaltengenerierung), ohne Startpunkt und ohne Schrittparameter.

### Beschreibung

1. Gedächtnis-LP am Anker: max μ⊤x̂ + β unter μ⊤z_i + β ≤ q̄_i für alle Gedächtnispunkte. Der Wert U_s(x̂) ist eine Obergrenze für jeden gültigen Cut am Anker.
2. Vorab-Stopp: Erreicht ein Cut im Master am Anker U_s(x̂) − tol, kein MIP.
3. Prüf-MIP bei μ: Cut (μ, min(β, ObjBound)), Punkt ins Gedächtnis.
4. Bestätigt (ObjBound ≥ β − tol): der höchste gültige Cut am Anker. Sonst LP neu, höchstens 3 MIPs.

### Belege

- Spieltest (8 Standorte, exaktes Orakel, entspricht binärer Kopie): mit 3 MIPs früh 0,31 % und spät 0 % Lücke zur Hülle am Anker, 2,5 bzw. 0,8 MIPs pro Runde. Zum Vergleich Bundle mit Gedächtnis und Warmstart, 2 MIPs: 0,33 % bzw. 0,10 %; Warmstart nur aus der Vorrunde: 1,4 % bzw. 2,3 %.
- SSLP-Vortest (Lauf 002, binäre Kopie, 5 MIPs): 396 von 500 Aufrufen bestätigt, 2,47 Prüf-MIPs je Aufruf, 87 ohne MIP; Höhengewinn gegen den LP-Cut über 0,1 % der Kostenskala in 92 von 100 Rundenpunkten.

### Warum zurückgestellt

Der Nutzer hat entschieden, zuerst das ursprüngliche Konzept A (Warmstart plus kurzes Bundle) geradlinig zu testen. K3 ist spät im Lauf im Spieltest besser, verändert aber den Mechanismus grundlegend (kein Startpunkt, keine Bundle-Schritte, Bestätigung über eine LP-Obergrenze).

### Bezug

- Zusammenhang mit K1: K3 ist der A-Teil des Gedächtnis-Cuts.
- Umsetzung: Klasse `Memory` in `spieltest/preflight_sslp_002.py`; Spieltest `spieltest/check_simple_a2.py`.

---

## K4 Tsay 1, Tsay 2 und gelernte Kontaktbereiche für CFL-S

- **Herkunft:** Nutzer/ChatGPT, Chat am 11.11.2026; kein neuer Wechselbetrieb-Lauf.
- **Status:** Ideen; das allgemeine Verfahren aus nur zwei CFL-S-Randwerten ist durch ein exakt nachgerechnetes Gegenbeispiel widerlegt.
- **Betroffene Säulen:** S3 der CFL-S-Spezifikation (Orakel und Cut-Gültigkeit), spätere Rolle des Netzes. Kein Bestandteil des aktiven Modells.
- **Kern in einem Satz:** Das Netz soll günstige stärkere Relaxierungen auswählen; jede daraus gewonnene Cut-Höhe braucht weiterhin ein mathematisches Zertifikat.

### Beschreibung

**Tsay 1:** Kundenspezifische Liefergrenzen `x_ij^s <= (d_j^s)_+ z_i` verstärken das LP- oder MILP-Orakel. **Tsay 2:** Das Netz wählt eine binäre Koordinate, beide Fixierungen werden als LP gelöst, der kleinere Wert ist eine gültige verstärkte Untergrenze. Die Namen sind auf Nutzerwunsch festgehalten; sie behaupten keine Neuheit der bekannten Formulierungs- bzw. Disjunktionsmechanismen.

Die davon getrennte neue Frage betrifft einen vorhergesagten Bereich, der mindestens einen globalen Berührpunkt zur vorgegebenen Steigung enthält. Ein solcher Bereich kann prinzipiell helfen. Seine Randsekante liefert bei der konvexen CFL-S-Transportwertfunktion jedoch eine obere statt einer unteren Näherung. Schon ein symmetrisches Beispiel mit drei binären optionalen Standorten verletzt einen ganzzahligen Szenariowert, obwohl das Intervall den globalen Berührpunkt sicher enthält.

### Belege und Bezug

Ausführliche Definitionen, Säulen/Bausteine, Gegenbeispiel mit acht enumerierten Transport-LPs, Bedingungen für gültige Bereichsrelaxierungen und alternative Literatur: [ideas/tsay-ideen.md](ideas/tsay-ideen.md). Passendere Anwendung für Sekanten: konkave Kostenkomponenten in der Kraftwerkseinsatzplanung, Füllner/Rebennack (2022), DOI 10.1007/s10107-021-01740-0. Diese Alternative garantiert weder eine konkave gesamte Szenariowertfunktion noch MILP-freie Orakel.

---

## K5 Laufender Mittelwert als Lagrange-Anker in BDD3

- **Herkunft:** Nutzer/Claude, Chat am 14.11.2026; kein Wechselbetrieb-Lauf. Auf Nutzerwunsch nur vorgemerkt, nicht getestet.
- **Status:** Idee mit Einschätzung aus vorhandenen Ankerdaten.
- **Betroffene Säulen:** BDD3-Lagrange-Phase (Ankerwahl, Einfügeregel), PROX-Suche, Netz relativ zur vorigen Steigung.
- **Kern in einem Satz:** Den Lagrange-Cut nicht beim eingerasteten Masterpunkt y^k, sondern beim laufenden Mittelwert der bisherigen y^k erzeugen, um das Springen des Masters zu dämpfen.

### Beschreibung

Anker der Lagrange-Phase wäre ȳ^k = Mittel der bisherigen y^k (sinnvoll nur über die Lagrange-Anker; frühe LP-Punkte ziehen ihn in eine falsche Gegend). Gültigkeit bleibt (jeder Anker liefert gültige Cuts), die erreichbare Wurzelschranke ebenfalls; nur der Weg dorthin ändert sich. Robustere Variante: In-Out-Mischung ŷ = ½ (ȳ + y^k) mit Rückfall auf einen Cut bei y^k, wenn nichts trennt (wie Säule S1 in `lagrange-cuts-ml-notizen.md`).

### Belege

Lagrange-Anker der Warmstart- und Netz-vorige-Solverläufe (13.11.2026): Bei y^k sind im Median 11–25 von 50 Koordinaten gebrochen (cap134-Warmstart 41), beim Mittelwert 45–50 von 50. y^k springt von Anker zu Anker um 4,5–11 in L1 (cap134-Warmstart 2,8); der Abstand y^k zum vorigen Mittelwert liegt bei 3,5–9.

### Was daran interessant ist

Dämpfung des Springens (In-Out-Stabilisierung, Ben-Ameur/Neto 2007, Fischetti/Ljubić/Sinnl 2017): Cuts in der Mitte gelten für viele künftige Masterpunkte. Potenzial vor allem bei PROX pur (N7: 18–35 Anker). Die vorige Steigung wäre ein besserer Warmstart, weil aufeinanderfolgende Mittelwerte näher beieinander liegen.

### Offene Fragen und Risiken

- Teurere Anker: Fast keine ganzzahligen Koordinaten mehr, also keine E1-Fixierung, PROX sucht in fast allen Dimensionen, λ wirkt überall als Preis (viele Gleichstände, schwere MILPs; dann wäre K4/Tsay 1 wieder relevant).
- Schwächere Cuts am Masterpunkt: Weniger Cuts trennen (y^k, θ^k), LB-Gewinn je Anker sinkt, Stagnation greift früher; Rückfall bei y^k nötig.
- Nachlauf des 1/k-Mittels nahe am Optimum, spürbar bei vielen Ankern.
- Netz vorige + PROX erreicht das 1-%-Gap schon nach 5–8 Ankern; dort erwartet Claude eher Nachteile. Das Netz müsste mit Daten von Mittelwert-Bahnen neu trainiert werden.
- Erster Test, falls gewünscht: Warmstart ohne Netz mit In-Out-Anker auf cap112 und cap134.

### Bezug

`BDD3/PROX/bdd3_cfls/algorithm.py` (`_root_pass`: Einrasten, Einfügeregel), `BDD3/netz_prototyp/LB/MD/netz-vorige.md` (Solverläufe), Säule S1 in `lagrange-cuts-ml-notizen.md`.

