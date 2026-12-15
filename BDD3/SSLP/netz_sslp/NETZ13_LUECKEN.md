# Netzverfahren 1–3: offene Lücken vor dem Bau (13.12.2026)

Grundlage: `today/netztypen-fuer-lambda-vorschlag.md` (1 bipartites GNN, 2 Set Transformer / DeepSets, 3 Algorithm
Unrolling; 4–7 später, 7 nur als Teilnetz für Merkmale oder Startwerte). Nutzerauftrag: 1–3 detailliert aufbauen,
zuerst offline prüfen, ob das Verfahren grundsätzlich funktioniert, dann online die Leistung messen. Hier ist **noch
nichts gebaut**. Das Dokument sammelt, was vorher geklärt sein muss; die Fragen an den Nutzer stehen am Ende.

## Fünf Befunde aus den bisherigen Läufen, die die Planung verschieben

**B1. Gleiche Information bringt das gleiche Ergebnis.**
- Im Netz-Test vom 09.12. (`netz_lernbar/20261209-105624`, RLS-Zustände) hatten MLP und Satz-Netz dieselben Merkmale
  wie Ridge. Das Satz-Netz ist im Kern DeepSets: Austauschblöcke über die Anlagen.
- Ergebnis Runde ≥ 4: 0,287 bzw. 0,288 gegen 0,296 für Ridge. Schon der Lernfehler lag bei 0,25.
- Ein Netz gewinnt also nur, wenn es **neue Information** sieht:
  - die Rohdaten des Szenarios (Kosten q_ij, Bedarfe, anwesende Kunden h_i^s) → GNN (1);
  - die anderen Szenarien am selben Anker → Attention über die Szenarien (2);
  - Auswertungen bei Probe-λ → Unrolling (3).
- Verfahren 2 nur über die Anlagen, mit den Ridge-Merkmalen, würde den Test vom 09.12. wiederholen.

**B2. Ein Teil des Labels ist Zufall.**
- Etwa 60 % des Abstands zu λ* liegt in flachen Richtungen des Duals. Entartungstest 09.12.: σ 0,284 zu λ*, aber nur
  0,172 zur Menge N_0,01 = {λ : h(λ) ≥ 0,99·h*}.
- In den NLrb-Daten startet das Orakel am letzten λ* desselben Szenarios. Welches der gleich guten λ es liefert, hängt
  also vom Pfad ab, nicht vom Zustand. Diesen Anteil lernt kein Netz; er setzt eine Untergrenze für σ zu λ*.
- λ_c erbt das, weil es proximal zu λ* gebildet wird.

**B3. Der Mastergewinn ΣG hat online falsch vorhergesagt; q und σ lagen richtig.**
- Stufe B (10.12.): Z3 um die Ridge-Vorhersage kam auf ΣG/ΣG* 0,850, also mehr als Z3 um λ* mit σ 0,1 (0,783).
  Online lag Ridge aber auf dem Niveau von σ 0,3.
- Die Höhe nach Z3 (q = h/h*, Runde ≥ 4, 09.12.) ordnet richtig: Ridge 0,41, σ 0,3 0,41, σ 0,1 0,56. Auch σ zu λ*
  (0,34) passt zum Online-Befund.
- Der Mastergewinn im LP misst also nicht, was den B&C stützt.
- **Vorbehalt:** Die q-Zahlen stammen von RLS-Zuständen und einem älteren Ridge-Modell. Mit NLrb-K37 auf
  NLrb-Zuständen ist das noch nicht nachgeprüft (Schritt 0 unten).

**B4. Unter KP 0,5 % erreicht selbst das Orakel σ 0,1 G1 vermutlich nicht.**
- Offline-Schätzung aus Stufe 1 (|S| = 200): σ 0,1 / Lbb ist 0,87 unter der gemeinsamen Regel, gegen 0,65 mit eigener
  Schwelle. G1 verlangt 0,75.
- Für |S| = 50 unter KP 0,5 % gibt es keine Orakelzahl.
- Ein Netz auf dem Niveau σ 0,1 würde G1 also wahrscheinlich verfehlen.

**B5. LP-Subgradienten zeigen auf das LP-Dual.**
- Das Lagrange-Dual der LP-Relaxation wird von den LP-Dualen der Kopierbedingung maximiert; sein Wert ist Q_LP(x̂).
  Diese Duale sind schon Merkmal B (`lam_hat`).
- Ein Unrolling mit LP-Subgradienten läuft also auf λ_LP zu und liefert kaum Information über Merkmal B hinaus.
- Was fehlt, ist die Ganzzahligkeit. Sie steckt nur in MILP-Auswertungen oder in stärkeren Relaxationen.

## Lücken nach Thema (Vorschlag; „N“ = entscheidet der Nutzer)

### 1. Trainingsziel und Labels

- **L1.1 Label (N).** Zur Wahl stehen:
  - λ* (vorhanden);
  - λ_c (vorhanden, `nlrb_labels/20261210-190747`, alle 22.797 Zustände);
  - ein neues, vom Pfad unabhängiges Label, z. B. die Projektion von λ_LP auf N_0,01. λ_LP ist eine feste Funktion des
    Zustands, die Wahl unter gleich guten λ wird also eindeutig (wie p1, aber ohne Modell). Kosten wie p1: etwa 2 CPU-h
    je 1.000 Zustände, also WS08 3–5 h für alle.
  - Wegen B3 spricht viel gegen λ_c als alleiniges Ziel.
- **L1.2 Verlust.**
  - Für 1 und 2: MSE im slog-Maß wie bei Ridge, mit sk = m / max(|θ̂_s|, 1) und Kappung u_max.
  - Für 3: Verlust am Ende der Kette, wahlweise mit Gewichten je Schritt.
  - Ein Verlust über N_ε (bei Entartung nicht bestrafen) ist im Training nicht billig auszuwerten; dafür gibt es das
    Label aus L1.1.
- **L1.3 Datenmenge.**
  - 22.797 Zustände, aber nur 12 Instanzen. Je Faltung lernt das Netz auf 8 Instanzen.
  - Vorschlag: zuerst eine Lernkurve über die Zahl der Lerninstanzen (4 → 8). Steigt sie noch, weitere gen-Instanzen
    erzeugen (WS08: Datenlauf 6,4 h und Labels 2 h je 12 Instanzen). **N**, aber erst nach der Lernkurve.
- **L1.4 Für 3** lassen sich die Auswertungen nicht vorab speichern, weil λ_k von θ abhängt. Das Training braucht sie
  in der Schleife (siehe 5).

### 2. Eingaben je Verfahren

- **1 GNN.**
  - Bei SSLP ist der Graph vollständig bipartit: Jeder Kunde kann jede Anlage nutzen. Das geht mit dichten
    m×n-Matrizen; PyTorch Geometric ist nicht nötig.
  - Anlagenknoten: x̂_j, c_j, u_j, λ_LP,j, Auslastung, reduzierte Kosten, λ_prev,j und die Kernspalten je Anlage.
  - Kundenknoten: h_i^s, Bedarf, LP-Zuordnung.
  - Kanten: q_ij, d_ij, LP-Fluss y_ij.
  - Global: θ̂_s, Runde, E7. Abwesende Kunden (h_i^s = 0) werden maskiert.
- **2 Set Transformer.** Wegen B1 schlage ich vor, dass 2 die **Attention über die Szenarien am selben Anker** ist,
  mit einer Zusammenfassung je Szenario als Token (Ridge-Merkmale oder der Encoder aus 1). Die Attention nur über die
  Anlagen läuft als Kontrolle mit. **N.**
  - Online werden bei jeder Erneuerung alle S Szenarien am selben Anker gemeinsam vorhergesagt; in den Daten
    gruppierbar über (`runde`, `n_master`). Für Teilaufrufe mit weniger als S Szenarien ist der Umgang noch offen.
  - Keine λ aus Cuts derselben Runde als Eingabe, wenn diese Cuts selbst aus dem Vorschlag stammen. Lehre aus dem
    λ̄-Lauf 2: Diese Rückkopplung machte alle Steigungen einer Runde gleich.
- **3 Unrolling: Startpunkt und Auswertung.**
  - Start: NLrb-K37, damit 3 unabhängig von 1 und 2 ist; die Kombination kommt später.
  - Die Auswertung je Schritt ist die eigentliche Lücke (**N**):
    - **(a) LP:** billig, aber nach B5 kaum neue Information.
    - **(b) Zwischenrelaxation:** Kopien z ganzzahlig, Zuordnungen y stetig, also ein MILP mit nur m Binärvariablen.
      Das sieht die Ganzzahligkeit der Öffnungen.
    - **(c) Volles MILP:** Dann ist 3 ein gelerntes Z3. Das greift in die Separation selbst ein, nicht nur in den
      Vorschlag. Die Gültigkeit bleibt, denn jeder Cut kommt weiter aus einem exakten MILP.
- **E3 (19 % der Wirtszeit).** Vorschlag: jedes Verfahren offline mit und ohne E3. Das GNN sieht die Kosten selbst und
  könnte E3 ersetzen. Die Entscheidung fällt nach der Vorab-Regel, einschließlich der Kosten. **N**, ob die Netze E3
  überhaupt bekommen dürfen.
- **7 als Teilnetz:** erst nach 1–3. Die Schnittstelle (zusätzliche Knotenmerkmale bzw. Startwert) wird gleich
  vorgesehen.

### 3. Offline-Test

- Gleiche Faltungen F0–F2 über gen101–gen112, NLrb-Zustände, slog-Maß. Bezug ist NLrb-K37 mit derselben
  Faltungsrechnung.
- Hyperparameter je Verfahren vorab festlegen und nur klein über die innere Faltung wählen. Die Epochenwahl richtet
  sich nach je Instanz normierten Verlusten (Lehre aus der entarteten 1-SD-Regel).
- **Maße:**
  - σ zu λ* (alle Runden, Runde ≥ 4);
  - Abstand zu N_0,01 (rechnet die Entartung heraus; braucht MILPs, auf einer Stichprobe);
  - Lernfehler (Informationsgrenze, B1);
  - **Stufe B auf 500 frischen NLrb-Zuständen:** q nach Z3 und MILPs, mit Eichpunkten Z3 um λ* σ 0,1 / 0,2 / 0,3 auf
    denselben Zuständen. ΣG nur beschreibend (B3).
- **Schritt 0, vor jedem Netz (Mac, etwa 15–30 min):** Stufe B mit NLrb-K37 und den Eichpunkten auf NLrb-Zuständen.
  Die Frage: Ordnet q das Modell K37 wie online bei etwa σ 0,3 ein? Wenn ja, ist q das Freigabemaß. Wenn nicht,
  fehlt uns noch ein Offline-Maß, das online vorhersagt.
- **Vorab-Regel für die Freigabe (N).** Vorschlag:
  - q nach Z3 in Runde ≥ 4 mindestens auf halbem Weg von σ 0,3 zu σ 0,1, also „online-äquivalent σ ≤ 0,2“;
  - das 90-%-Cluster-Bootstrap-Intervall über Instanzen liegt dabei ganz über K37.
  - Der Nutzer hat am 07.12. festgelegt, die Mindestgüte nicht ohne Rückfrage als slog-Schwelle zu formulieren.

### 4. Online-Test

- **Abbruchregel:** KP 0,5 % für alle (Entscheid 12.12.). Ein Abbruch aus der Unsicherheit des Netzes kommt erst mit
  Verfahren 5.
- **Arme:**
  - NLrb mit dem Offline-Sieger (vorab: nur Modelle mit Freigabe);
  - NLrb-Ridge K37 als Brücke;
  - Lbb und RLS, beide mit KP 0,5 %, zusätzlich wie veröffentlicht (Entscheid 12.12.).
- **G1 unter KP 0,5 % (N).** Nach B4 ist 0,75 vielleicht selbst für σ 0,1 nicht erreichbar. Zwei Wege:
  - vorher ein Orakel-Eichlauf (NLrb σ 0,1 und σ 0,2, KP 0,5 %, |S| = 50, WS08 etwa 3 h), danach G1 festlegen;
  - oder G1 lassen, wie es ist, und einen Gleichstand als mögliches Ergebnis hinnehmen.
- **Instanzen (N).** Die 12 C&L-Instanzen mit |S| = 50 liefen schon in Stufe 2, 3 und 3b, und KP* wurde an ihnen
  gewählt. Vorschlag: bindend die 12 mit |S| = 200 (bisher nur Stufe 1), |S| = 50 beschreibend; oder neue
  Testinstanzen erzeugen.
- **Technik und Ablauf:**
  - Vorschlagszeit auf der Wirtsuhr wie bei Ridge.
  - Jobs instanzweise verschränkt starten (WS08-Lastrauschen).
  - `cuts.npz` bleiben liegen.

### 5. Technik

- **Training:** torch 2.15 liegt in `BDD3/netz_prototyp/anchor/.venv-netz` (Mac, MPS vorhanden) und wird wie bei
  `netz_lernbar` als Unterprozess aufgerufen. PyG ist nicht installiert und nicht nötig.
- **Wirt:** bleibt ohne torch. Die Vorwärtsrechnung läuft in numpy (Vorbild `netz_np.py`), mit einer Prüfung gegen
  torch wie `ridge_online pruefen`. Dann braucht auch die WS08 kein torch.
- **Gurobi:** `.venv-netz` hat Gurobi 13, SSLP-Auswertungen sollen mit Gurobi 10 laufen. Für 3 mit Auswertungen in der
  Schleife braucht es deshalb torch in `.venv-g10` oder einen G10-Hilfsprozess. 1 und 2 brauchen im Training kein
  Gurobi.
- **Ort und Kosten:**
  - 1 und 2 auf dem Mac (kleine Netze, 22,8k Zustände: Minuten bis wenige Stunden).
  - 3 mit K = 5 Schritten und etwa 30 Epochen: rund 3,4 Mio. Auswertungen. Mit LP sind das etwa 5–20 CPU-h, mit
    Zwischenrelaxation mehr. Darum WS08, oder auf einer Teilmenge der Zustände trainieren.

### 6. Reihenfolge und Anbindung

- **Vorschlag:**
  1. Schritt 0: Eichung des Offline-Maßes, optional der Orakel-Eichlauf online.
  2. 1 GNN.
  3. 2 Szenario-Attention, wiederverwendet den Encoder aus 1, als Token-Quelle sind auch Ridge-Merkmale möglich.
  4. 3 Unrolling, Start K37.
- 1 und 3 sind unabhängig voneinander; 2 hängt nur an 1, wenn es dessen Encoder nutzt.
- **Anbindung:** eine Klasse `NetzVorschlag` mit der Schnittstelle von `RidgeVorschlag` (`__call__(aufgaben)` →
  `{s: pi, …}`, `einhaengen`, Zeit auf der Wirtsuhr).
  - Für 2 passt der Gruppenaufruf: Bei der Erneuerung enthält `aufgaben` alle S Szenarien.
  - Für 3 (c) ändert sich Z3 selbst, nicht nur der Vorschlag.

## Entscheide (Nutzer, 13.12.2026): alle Empfehlungen übernommen

1. **Label:** zuerst λ*. Das vom Pfad unabhängige Label (λ_LP projiziert auf N_0,01) kommt nur, wenn der Zufallsanteil
   (B2) sich als Grenze zeigt.
2. **Freigabe offline:** q nach Z3, geeicht an λ* mit σ 0,1 / 0,2 / 0,3, Schwelle „online-äquivalent σ ≤ 0,2“. Vorher
   kommt Schritt 0.
3. **Verfahren 2:** Attention über die Szenarien ist die Hauptform, die Attention über die Anlagen nur Kontrolle.
4. **Verfahren 3:** Auswertung je Schritt mit der Zwischenrelaxation (z ganzzahlig, y stetig).
5. **G1:** Vor dem Netz-Online-Test kommt ein Orakel-Eichlauf σ 0,1 / 0,2 unter KP 0,5 % auf der WS08; G1 wird danach
   festgelegt.
6. **Testinstanzen online:** bindend die 12 mit |S| = 200, |S| = 50 beschreibend.
7. **E3:** Jedes Netz wird offline mit und ohne E3 gerechnet; die Kosten gehen in die Regel ein.
8. **Trainingsinstanzen:** Erst die Lernkurve über 4 bzw. 8 Lerninstanzen, dann über neue Instanzen entscheiden.

Start mit Schritt 0 (`netz_sslp/schritt0.py`).

## Fragen an den Nutzer (beantwortet, siehe oben)

1. **Label:** λ*, λ_c oder ein neues, vom Pfad unabhängiges Label (Projektion von λ_LP auf N_0,01, WS08 3–5 h)?
2. **Freigabe offline:** q nach Z3 mit Eichung σ 0,1 / 0,2 / 0,3 und Schwelle „online-äquivalent σ ≤ 0,2“, nach
   Schritt 0? Oder ein anderes Maß bzw. eine andere Schwelle?
3. **Verfahren 2:** Attention über die Szenarien als Hauptform, die über die Anlagen nur als Kontrolle?
4. **Verfahren 3:** Auswertung je Schritt mit LP, Zwischenrelaxation oder vollem MILP (= gelerntes Z3)?
5. **G1 unter KP 0,5 %:** erst ein Orakel-Eichlauf σ 0,1 / 0,2 auf der WS08, oder G1 unverändert?
6. **Testinstanzen online:** |S| = 200 bindend, |S| = 50 erneut, oder neue Instanzen?
7. **E3 als Eingabe:** erlaubt, mit Kosten in der Regel, oder Netze grundsätzlich ohne E3?
8. **Mehr Trainingsinstanzen:** erst nach der Lernkurve entscheiden?

## Ergebnis Schritt 0 (Mac, 13.12.2026, `schritt0/20261213-135936`, 10 min)

504 NLrb-Zustände (42 je Instanz, 404 davon in Runde ≥ 4), Z3 wie im Wirt. K37 wird je Faltung auf den 8 anderen
Instanzen angepasst und liegt bei σ 0,365 zu λ*, in Runde ≥ 4 bei 0,378.

| Runde ≥ 4 | K37 | λ* σ 0,1 | σ 0,2 | σ 0,3 | σ 0,5 | Lbb | λ* exakt |
|---|--:|--:|--:|--:|--:|--:|--:|
| q Median | 0,159 | 0,158 | 0 | 0 | 0 | 0 | 1,000 |
| q Mittel | 0,274 | 0,292 | 0,227 | 0,208 | 0,194 | 0,154 | 1,006 |
| ohne Cut | 0,46 | 0,46 | 0,53 | 0,58 | 0,59 | 0,67 | 0,01 |
| ΣG/ΣG* | 0,369 | 0,287 | 0,226 | 0,205 | 0,182 | 0,161 | 1,000 |
| MILPs | 2,87 | 3,24 | 3,36 | 3,40 | 3,48 | 2,23 | 1,06 |

**Vorab-Regel: nicht erfüllt.** Nach dem q-Median entspricht K37 einem σ unter 0,1 (90-%-Intervall [< 0,1; 0,20]).
Gefordert war [0,25; 0,45]. Nach dem q-Mittel liegt K37 bei 0,13, nach ΣG ebenfalls unter 0,1. **Kein Maß, das eine
einzelne Separation bewertet, gibt die Online-Rangfolge wieder:**
- Je Separation ist K37 so gut wie das Orakel σ 0,1, online lag es aber deutlich dahinter.
- Lbb ist hier am schwächsten, unter σ 0,5. Online ist Lbb bei KP 0,5 % gleichauf mit K37 und bei KP 1 % sogar vor
  ihm.

Mögliche Gründe:
1. Die Zustände stammen vom Pfad des Orakels σ 0,1; online erzeugt jedes Verfahren seinen eigenen Pfad.
2. Den Online-Unterschied macht vor allem die Stütze des ganzen Cut-Pools im B&C (Stufe 3b: Orakel-Cuts brauchen etwa
   6× weniger B&C). Das ist keine Eigenschaft eines einzelnen Cuts.
3. Spät ist das Signal je Separation schwach. h* ist klein, und in fast der Hälfte der Fälle findet auch σ 0,1 keinen
   Cut.

Prüfungen: Der Master wird auf 3,6e-11 genau wieder aufgebaut. Z3 um λ* ohne Störung trifft G* im Median exakt
(ΣG/ΣG* 0,99999); in 10 % der Fälle weicht es um mehr als 2 % ab, weil das MILP nahe λ* mehrere gleich gute Lösungen
hat.

**Folge:** Eine Offline-Freigabe über einzelne Separationen trägt nicht. Neuer Vorschlag: die Freigabe über einen
Online-Lauf auf den gen-Instanzen (Training), mit Faltungsmodellen, KP 0,5 % und Gesamtzeit bis zum Optimum. Arme:
Netz, K37, Orakel σ 0,1 und Lbb. Etwa 3–4 h auf der WS08 je Netz; der Nutzer entscheidet.

## Freigabe online (Nutzerentscheid 13.12.2026): Paket für die WS08

Die Freigabe läuft über einen Online-Lauf auf den 12 gen-Instanzen mit Faltungsmodellen, unter KP 0,5 %. Gemessen
wird die Gesamtzeit bis zum Optimum. Die Regeln stehen vorab in `reihung/PROTOKOLL.md`, Abschnitt „Freigabelauf
Netzverfahren 1–3“, der Auftrag in `netz_sslp/AUFTRAG_NETZ13.md`.

Code:
- `netz13.py`: Daten, K37 je Faltung, Zwischenrelaxation, Training, E3-Wahl, Prüfung, Bericht;
- `netz13_torch.py`: Training;
- `netz13_np.py`: Vorwärtsrechnung im Wirt, ohne torch;
- `netz13_online.py`: Vorschlag im Wirt;
- `gesamtzeit/lauf.py --stufe 5`.

Unrolling mit **K = 1**: Eine Auswertung der Zwischenrelaxation kostet 0,1–1,3 s, und ein Lauf hat 4.000–6.000
Vorschläge.

Mac-Rauchtests (bestanden):
- offline mit 30 Zuständen je Instanz und 2 Epochen: numpy gegen torch ≤ 3e-7;
- online auf gen101 mit 150 s: 5 von 6 Armen mit Rückgabe 0; den Orakel-Arm habe ich wegen der Dauer abgebrochen.

Netz 3 braucht dort etwa 0,7 der Wirtszeit für den Vorschlag, Netz 1 und 2 nur 0,02–0,03, K37 0,19.

## Ergebnis Training (WS08, `netz13/20261213-150129_netz13`, 2,3 h) und Zwischenentscheide beim Halt

Der Lauf rechnete mit Fassung `22e958b` (siehe `netz13/STAND.md`), mit torch 2.8.0 statt 2.15.0. Die VC++-Laufzeit
der WS08 ist zu alt für 2.9 und neuer. Für den Online-Lauf ist das ohne Belang, dort rechnet numpy.

σ zu λ* außerhalb der Stichprobe (slog):

| Modell | alle | Runde 1 | Runde 2–3 | Runde ≥ 4 | ≥ 4 gegen K37 |
|---|--:|--:|--:|--:|--:|
| K37 (Bezug) | 0,365 | 0,332 | 0,255 | 0,378 | – |
| 1 GNN mit E3 | 0,353 | 0,257 | 0,222 | 0,371 | −1,9 % |
| 1 GNN ohne E3 | 0,381 | 0,268 | 0,240 | 0,401 | +6,1 % |
| 2 Szenario-Attention mit E3 | 0,358 | 0,266 | 0,231 | 0,376 | −0,5 % |
| 2 Szenario-Attention ohne E3 | 0,365 | 0,279 | 0,235 | 0,383 | +1,3 % |
| Kontrolle ohne Szenario-Attention, mit E3 | 0,359 | 0,278 | 0,226 | 0,376 | −0,5 % |
| 3 Unrolling | 0,359 | 0,287 | 0,241 | 0,376 | −0,5 % |

Prüfpunkte (PROTOKOLL, „Halt nach dem Training“):
- **P1 Rechnung:** bestanden für die 3 Modelle, die die erste Fassung prüft (≤ 4,4e-7). gnn ohne E3, szen mit E3 und
  die Kontrolle prüft Teil 2 vor dem Entscheid (`netz13 pruefen`).
- **P2 Training gelaufen:** bestanden. Nur 2 von 18 Modellen liegen bei 2 Epochen, beide aus dem Unrolling (F0, F1).
  - Die übrigen Modelle liegen bei 5–27 Epochen.
  - Beim Unrolling sinkt das Prüfmaß in F0 und F1 nur um 1–2 % unter den K37-Start: Der Korrekturschritt lernt dort
    fast nichts.
  - Beim GNN springt das Prüfmaß in F0 zwischendurch auf das 4–5-Fache (Epoche 9–10). Die frühe beste Epoche fängt das
    ab; nach den Regeln wird nichts abgestimmt.
- **P3 Plausibilität:** bestanden. Kein Netz ist mehr als 25 % schlechter als K37.
  - **Befund:** In Runde ≥ 4 liegen alle Netze innerhalb von −2 % bis +6 % um K37.
  - Gewinne gibt es nur früh: Das GNN mit E3 ist in Runde 1 um 23 % und in Runde 2–3 um 13 % besser als K37.
  - Die Szenario-Attention ist offline genau so gut wie die Kontrolle ohne sie (0,376 = 0,376).
- **P4 Kosten Netz 3:** Die Zwischenrelaxation braucht auf der WS08 im Median 0,40 s (90 %: 0,79 s) je Auswertung.
  - Im Mac-Rauchtest kostete ein Unrolling-Vorschlag 1,31 s, gegen 0,08 s bei K37 und 0,007–0,015 s bei den Netzen 1
    und 2 (dort ohne E3).
  - Damit kam Netz 3 in 150 s auf 84 Vorschläge, K37 auf 368.

Was daraus folgt:
1. **E3 (Entscheid Nutzer):** Nach der Vorab-Regel ist für das GNN die Variante **mit** E3 empfohlen
   (0,371 / 0,401 = 0,925 ≤ 0,95), für die Szenario-Attention die Variante **ohne** E3 (0,376 / 0,383 = 0,981).
   - Mit E3 kostet das GNN online etwa so viel wie K37, nämlich rund 19 % der Wirtszeit für Merkmale.
2. **Netz 3 (Entscheid Nutzer):** Offline bringt es gegenüber K37 nichts (−0,5 %, in 2 von 3 Faltungen ein flaches
   Prüfmaß), online kostet es pro Vorschlag etwa 17-mal so viel wie K37.
   - Die Freigaberegel (≤ 0,90 gegen K37) kann es praktisch nicht erfüllen.
   - **Empfehlung:** nicht online. Der Befund steht so fest: Ein Unrolling-Schritt über die Zwischenrelaxation lernt
     auf diesen Merkmalen nichts dazu.
3. **Erwartung an den Online-Lauf:** In den späten Runden sind die Netze offline gleichauf mit K37. Ein Vorsprung
   online kann deshalb nur aus den frühen Runden kommen, wo das GNN 13–23 % besser ist. Genau das prüft der Lauf. Nach
   Schritt 0 sagt σ online ohnehin wenig voraus. Der Lauf bleibt sinnvoll.
4. **Deutung (Hypothese):** Mehr Information senkt den Fehler in Runde ≥ 4 nicht. Das spricht dafür, dass dort das
   Label begrenzt, nicht die Architektur: λ* ist zum Teil pfadabhängig, und etwa 60 % des Abstands liegen in flachen
   Richtungen.
   - Falls kein Netz freigegeben wird, ist der nächste Schritt eher das pfadunabhängige Label (Entscheid 1, Rückfall)
     als die Lernkurve.
   - Das lässt sich offline vor oder neben dem Online-Lauf prüfen: Zerlegung des Restfehlers in flache und steile
     Richtungen.

**Entscheid (Nutzer, 13.12.):** Die Empfehlung ist übernommen: GNN mit E3, Szenario-Attention ohne E3, Netz 3 nicht
online. Teil 2 steht in `netz_sslp/AUFTRAG_NETZ13_TEIL2.md`.

## Ergebnis Freigabelauf (WS08, 13.12.) und Zwischenentscheide (14.12.)

Netz 2 (Szenario-Attention ohne E3) ist freigegeben (0,889 gegen K37, 9/12), das GNN nicht (1,009, 5/12). Details
stehen im PROTOKOLL unter „Ergebnis Freigabelauf“.

Kern des Befunds: **Der Vorsprung kommt aus den Kosten, nicht aus der Güte.**
- Netz 2 spart die E3-Merkmale (E7 nutzt es auch): Vorschlagszeit bis zum Stand 3 s statt 52 s.
- Je Separation ist es gleich gut oder etwas schlechter als K37: Wirtszeit ohne Vorschlag +6 %, B&C länger.
- Die Freigabe ist knapp: ohne gen103 0,964, im Bootstrap in 45 % der Ziehungen über 0,90.

Was daraus folgt (Vorschlag):
1. **Netz 2 geht wie vorab festgelegt in den bindenden Lauf auf |S| = 200.** Die Regel ist erfüllt; nachträglich
   wird nichts verschärft.
2. **Dazu eine Kostenkontrolle:** Ridge auf denselben Eingaben wie Netz 2 (Kern A–D + E7, ohne E3, gleich billig).
   - Nur so lässt sich sagen, ob die Architektur etwas bringt oder nur der Verzicht auf E3.
   - Ältere Läufe sprechen eher für E3 (K7 / K37 1,23 bei KP 1 %), deshalb ist der Ausgang offen.
3. **Regel für |S| = 200 vorab festlegen**, auf die Frage gerichtet, was das Verfahren leisten soll:
   - bindend Netz 2 / Lbb (Form G1);
   - Netz 2 / Kern-Ridge als Zuschreibung;
   - K37 beschreibend.
4. **GNN und Unrolling sind abgeschlossen.** Beide erreichen die Güte von K37, nicht mehr.
5. **Richtung:** Kein Lerner kommt über die Güte von K37 hinaus, das stützt die Label-Hypothese. Der Kostenhebel ist mit
   dem Verzicht auf E3 weitgehend ausgeschöpft. Mehr Güte verspricht eher ein anderes Label (pfadunabhängig) oder
   ein anderes Trainingsziel (λ_NN ohne Label, `today/concept.md`) als eine weitere Architektur.

**Entscheid (Nutzer, 14.12.):** Der Lauf auf |S| = 200 ist vorbereitet. Arme: Netz 2, Kern-Ridge als Kostenkontrolle, K37
und Lbb. Regeln stehen im PROTOKOLL unter „Lauf |S| = 200“, der Auftrag in `netz_sslp/AUFTRAG_NETZ13_S200.md`.

## Ergebnis |S| = 200 (WS08, 14.12.) und Folgerungen

**G1 ist erfüllt:** NLrb-Netz 2 / Lbb 0,737, 9 / 1. Damit schlägt NLrb mit einem gelernten Vorschlag ohne Orakel Lbb
nach der vorab festgelegten Hauptregel. In der Richtung ist das fest (Bootstrap nie über 1), an der Schwelle 0,75 knapp.

Die **Zuschreibung ist nicht erfüllt** (Netz 2 / Kern-Ridge 0,921, 5 / 5). Ohne eine einzige Instanz liegen beide
gleichauf (1,004). Der Kern-Ridge, gleich billig, steht gegen Lbb bei 0,80. E3 bringt auch hier nichts.

Folgerungen (Vorschlag):
1. **Vorschlag des Verfahrens = Kern-Ridge (Kern + E7, Ziel λ*)**, nach dem Leitprinzip Einfachheit. Netz 2 ist nicht
   nachweisbar besser und braucht torch, Training und mehr Parameter. Netz 2 bleibt als Alternative im Conceptpool.
2. **E3 entfällt endgültig** (vgl. Funktionsanalyse).
3. **Bestätigung auf frischen Daten** vor jeder Aussage im Paper (Regel: Ablation und frische Daten), vorab festgelegt:
   - neue |S|-200-Instanzen, z. B. 12 gen-Instanzen mit neuen Saaten;
   - Arme NLrb-Kern-Ridge und Lbb, bindend G1;
   - Netz 2 nur beschreibend.
4. **Die Abbruchregel bei |S| = 200 ist ein offener Hebel.** Am 0,5-%-Stand bleiben Lücken von 1,1–3,9 %; zwei
   Instanzen löst kein Verfahren. Ein Thema für später, nicht für die Bestätigung.

**Entscheid (Nutzer, 14.12.):** Wir bleiben bei **Netz 2**, nicht beim Kern-Ridge (Folgerung 1 oben ist damit hinfällig).
Bevor es weitergeht, wird die Funktionsanalyse abgewartet, die gerade auf der WS08 läuft
(`netz_sslp/AUFTRAG_ANALYSE_FUNKTION.md`). Danach werden die möglichen Erweiterungen auf Netz 2 angewandt und getestet.

**RLS zum Vergleich (beschreibend):** Im Lauf vom 07.12. (`gesamtzeit/laeufe/20261207-205547_gesamtzeit`) lief RLS auf
denselben 12 Instanzen, mit gleichem Rechner und gleichen Limits, aber einer älteren Fassung des Treibers und unter
anderer Last.

| RLS | SGM (s) | gelöst | Netz 2 / RLS direkt | über Lbb-Brücke |
|---|--:|--:|--:|--:|
| mit KP 0,5 % | 2.924 | 10/12 | 0,78 (9/12 schneller) | 0,68 |
| mit KP 0,25 % (KP*) | 2.771 | 12/12 | 0,83 | 0,72 |
| wie veröffentlicht (C&L-Frühabbruch) | 3.668 | 11/12 | 0,62 | 0,54 |

Die Lbb-Brücke rechnet mit der Drift von Lbb zwischen den Läufen: Lbb war am 14.12. 1,15-mal so langsam wie am 07.12.
(je Instanz 1,00–1,53). Für einen belastbaren Vergleich müsste RLS im selben Lauf mitlaufen.

**Vorgemerkt (Nutzer, 14.12.):** Der zweite Kopf „Switch“ (`today/concept.md` §4, Wechsel von der Wurzel zu B&C statt
KP 0,5 %) ist heißer Kandidat mit großem Potential. Begründung: Auf |S| = 200 entscheidet der B&C die Einzelfälle,
die Güte des Vorschlags dagegen hängt bei allen Lernern auf dem Niveau von K37 fest. Alles Weitere wird zuerst über
die laufenden Läufe zu §0 geklärt (Funktionsanalyse auf der WS08).
