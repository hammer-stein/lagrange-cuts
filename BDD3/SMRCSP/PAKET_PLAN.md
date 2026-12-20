# SMRCSP: Plan des WS08-Gesamtpakets (Entwurf 19.12.2026)

Auftrag: `today/prompts-pakete-ws08.md`, „Gemeinsamer Teil“ und Abschnitt 1. Grundlage: `today/plan-smrcsp-dx-rls-nlrb.md`,
`README.md`, Generatorprüfung `ergebnisse/20261219_generatorpruefung`.

Arme im Hauptlauf (Nutzer 19.12.): **NLrb** (Bauform C, Saaten 1–3) und **RLS** (selbst aufgesetzt und geeicht).
**R** von Deng & Xie (beide Formen) ist zuschaltbar, Standard aus, bis Punkt d entschieden ist. Lbb und ADPBA sind
nicht im Paket.

## 0. Entscheid zu R1: durch S1 ersetzt

Der Mac-Lauf R1 (`ergebnisse/20261218-160602_r1`, 197 von 248 Aufträgen) wird **nicht** abgeschlossen. Die offene
Klasse 5/5/10/100 läuft in S1 mit 20 statt 3 Saaten mit. Gründe:
1. Die Generatorprüfung zeigt: Bei 3 Saaten misst die R1-Regel vor allem, welche Instanzen gezogen wurden. Auf
   Instanzen mit ähnlichem Optimum wie Tab. 2 entsteht das Muster von Deng & Xie genau, auf unseren Saaten 1–3 nicht.
   Die 51 offenen Aufträge mit 3 Saaten würden daran nichts ändern.
2. Die Regel wird ohnehin auf eine Verteilungsaussage umgestellt (S1). Dafür braucht es viele Saaten, also die WS08.
3. Die 1,5 h Mac-Rechenzeit fallen weg; Mac- und WS08-Zeiten sind ohnehin nicht vergleichbar.

R1 bleibt als Vorlauf mit seinen Befunden (Single-Cut, beide Lesarten, Rolle von L*). Entschieden ist in R1 nur
Single gegen Multi (Single). K und das Muster entscheidet S1 neu.

## 1. Zwei Teile

| Teil | Stufen | Code | Bereit |
|---|---|---|---|
| **1** | S0 Bestand, S1 Instanzanker Deng & Xie, S1G Größenwahl und Gate G-SMRCSP, S2 Eichung RLS | steht weitgehend (`dx.py`, `cl_klasse.py`, `ef.py`); neu nur Treiber, Regeln, Auftrag | nach Bau und Mac-Rauchtest |
| **2** | S3 Eichung NLrb, S4 Hauptlauf vorbereitet | **neu zu bauen** (SMRCSP-Wirt im Nachbau-Kern mit Nebenbedingungen der ersten Stufe, B&C an den Ständen, Orakel λ*, Merkmale A/B, Datenläufe, Training, Online-Netz) | nach Gate G-SMRCSP |

Warum zwei Teile: Das Gate G-SMRCSP (Vorprüfung, `today/smrcsp-pruefung.md` §6) ist offen. Auf den Größen von
Deng & Xie ist die erweiterte Form bei N = 10 viel schneller als jedes Zerlegungsverfahren (R1: EF 1,5–3,4 s gegen
47–150 s). Ist sie auch auf größeren Klassen schneller, entscheidest du, ob sich SMRCSP lohnt. Teil 2 ist der größte
Aufwand des Pakets; er soll erst gebaut werden, wenn das Gate bestanden ist. Teil 1 läuft derweil auf der WS08.

Claude auf der WS08 arbeitet Teil 1 eigenständig ab und hält nach S2 an. Teil 2 kommt per Pull nach; die Auftragsdatei
hat dann die Stufen S3 und S4.

## 2. Teil 1

### S0 Bestand

- Code-Stand (Commit-Hash), SHA-256 aller Code-Dateien und der Instanzlisten; Instanzen erzeugt der Generator aus
  Saaten, ihr Hash steht je Auftrag in `ergebnis.json`.
- Umgebung `BDD3/SSLP/.venv-g10` (Gurobi 10.0.3), 1 Thread je Auftrag (`gurobi.env`).
- `pytest` in `BDD3/SMRCSP` grün (56 Tests am 19.12.).
- Speicher: 4 Probeaufträge (größte Klasse S1G, EF und RLS) messen den Spitzenspeicher. Parallelzahl P =
  min(56, ⌊0,8 · freier Speicher / Spitze⌋), höchstens 56 der 64 Kerne.
- URTEIL S0: ok | halt (Tests rot, Umgebung fehlt).

### S1 Instanzanker Deng & Xie (Tab. 2)

Ziel: zeigen, dass unser Generator und unser Nachbau die Zahlen von Deng & Xie als gewöhnliche Ziehung enthalten.

- **Instanzen:** alle 8 Klassen von Tab. 2 (\|J\| ∈ {5, 7}, \|J_B\| ∈ {5, 10}, T = 10, N ∈ {10, 100}), Saaten 1–20.
  N = 10 und N = 100 teilen je Saat dieselben Daten, nur die Szenarien sind neu gezogen. Das scheint auch bei Deng &
  Xie so zu sein (gleiche Optima je Paar).
- **S1a K-Wahl:** erweiterte Form für K ∈ {1, …, 5} auf den 4 Klassen mit N = 10, Saaten 1–20, 600 s.
  - Regel (wie R1, jetzt auf 4 Klassen): d(K) = Σ_Klassen |log(Median der EF-Optima / Tab.-2-Wert)|; nur gelöste
    Instanzen, und nur K mit mindestens 80 % gelösten. K = 3 bleibt, solange das beste K d nicht um mehr als 10 %
    senkt.
  - Zusätzlich beschreibend: Perzentil jedes Tab.-2-Werts in unserer Verteilung.
- **S1b Arme:** mit dem gewählten K auf allen 8 Klassen × 20 Saaten, Zeitgrenze 3.600 s wie Deng & Xie:
  - Deng & Xie: L, B, SB in den Lesarten „Muster D&X“ und „L* für alle“, R einmal (R ist in beiden Lesarten
    identisch). Single-Cut (R1).
  - Dazu RLS (`lbc`, C&L-Original), BBC (`bbc`) und die erweiterte Form (`ef`): Zahlen für das Gate auf den Größen
    von Deng & Xie.
  - Je Instanz alle Arme verschränkt gestartet (Lastrauschen).
- **Regel Muster (vorab, Verteilung statt Einzelwert):**
  - (a) R ist schneller als L und B (SGM mit Shift 10 s über die Saaten) in mindestens 6 von 8 Klassen.
  - (b) In jeder Klasse mit \|J_B\| = 10 schließt R in mindestens 20 % der Saaten mit höchstens 25 Knoten. Dann ist
    der Wert von Deng & Xie (1 Knoten) eine gewöhnliche Ziehung. Beschreibend dazu: Quartile der Knoten und die
    Teilmenge der Instanzen, deren Optimum höchstens 15 % vom Tab.-2-Wert abweicht.
  - (c) Das geometrische Mittel von (Knoten R + 1)/(Knoten SB + 1) über alle Instanzen liegt in [1/3, 3].
  - Ergebnis „Muster getroffen“ oder „nicht getroffen, Abweichung …“. Kein Halt: R ist Nebenbezug und im Hauptlauf
    aus. Die Abweichung wird berichtet.
- Dauer (Schätzung): S1a etwa 0,5 h, S1b etwa 5–8 h bei P ≈ 50. Budget 12 h; danach Abbruch mit Teilauswertung.
- URTEIL S1: K=… muster=getroffen|nicht_getroffen.

### S1G Größenwahl und Gate G-SMRCSP (= V4)

Ziel: Klassen finden, auf denen RLS 300–3.000 s braucht, und prüfen, ob Lagrange dort Stand der Technik ist.

- **Kandidaten (vorab, in dieser Reihenfolge):** G1 = (10, 10, 10, 100), G2 = (10, 20, 10, 100), G3 = (10, 20, 20, 100),
  G4 = (15, 20, 20, 200) als (\|J\|, \|J_B\|, T, N), gewähltes K, Saaten 1–10, 3.600 s.
- **Arme:** RLS (`lbc`), BBC (`bbc`), erweiterte Form (`ef`); dazu L und SB von Deng & Xie („Muster D&X“) als Bezug
  außerhalb von RLS.
- **Regel Größe:** die erste Klasse der Liste mit Median der RLS-Zeit in [300, 3.000] s (die Schwierigkeit wächst
  nicht gleichmäßig: Probe 19.12., README). Zählen nur Klassen, in denen RLS mindestens die Hälfte der Saaten löst
  (sonst ist der Median zensiert). Liegt keine darin: unter diesen die Klasse mit dem Median am nächsten am Band
  (log-Abstand). Löst RLS nirgends die Hälfte: Halt (`halt_daten`). Ergänzt nach dem Mac-Rauchtest am 19.12., vor
  jedem echten Lauf.
- **Gate G-SMRCSP** auf der gewählten Klasse (SGM mit Shift 10 s):
  - RLS/BBC ≤ 0,5 und RLS/EF ≤ 0,8 → bestanden, weiter mit S2.
  - RLS/BBC ≤ 0,5, aber RLS/EF > 0,8 → **Halt**: Lagrange schlägt Benders, nicht aber Gurobi auf der erweiterten
    Form. Du entscheidest, ob SMRCSP weiterläuft (nur relative Aussage gegen RLS).
  - RLS/BBC > 0,5 → **Halt**: RLS ist hier kein klarer Fortschritt gegen Benders.
- Dauer: etwa 3–6 h bei P ≈ 50. Budget 8 h.
- URTEIL S1G: klasse=… gate=bestanden|halt_ef|halt_bbc.

### S2 Eichung RLS

Auf **Entwicklungsinstanzen** der in S1G gewählten Klasse (Saaten 2001–2012; Training 1001–1999, Test 3001–3999 sind
für Teil 2 reserviert).
- **Kandidaten (vorab):** C&L-Standard (RstrMIP, K = 10, δ = 0,5, Frühabbruch, dann B&C) sowie K = 5, K = 20 und
  δ = 0,2 bei sonst gleichen Werten.
- **Maß:** Gesamtzeit bis zum Optimum nach der Paper-Regel (RLS mit eigenem Frühabbruch, dann B&C), SGM mit Shift
  10 s über 12 Instanzen.
- **Regel:** Der C&L-Standard bleibt, solange kein Kandidat das Maß um mehr als 10 % senkt und dabei auf mindestens
  8 von 12 Instanzen schneller ist. Sonst gewinnt der beste Kandidat.
- **Prüfung:** Optimum jedes RLS-Laufs = EF-Optimum (bzw. Bestwert, wenn die EF nicht löst), Abweichung höchstens
  0,01 %.
- Dauer: etwa 2–4 h. Budget 6 h, höchstens eine Zusatzrunde mit 12 weiteren Entwicklungsinstanzen (2013–2024), wenn
  zwei Kandidaten innerhalb von 3 % liegen.
- URTEIL S2: rls=K…_d… ; danach **Halt** (Ende Teil 1).

## 3. Teil 2 (nach dem Gate)

### S3 Eichung NLrb

Bausteine, die neu entstehen (Plan §3):
1. **Wirt im Nachbau-Kern** (`smrcsp/wirt/`): Szenario-Modelle (Lagrange-Unterproblem, Rekurs-MILP, Rekurs-LP),
   Master und Level-Projektion **mit den Nebenbedingungen der ersten Stufe** (Zuordnung je Job, Kapazität in 1..T0),
   z in der Kopie (E1). Die allgemeinen Teile aus `BDD3/SSLP/sslp_wirte` (RstrMIP, Separation, Z3, Reihung,
   Paper-Stopp) werden über eine Zustands-Schnittstelle genutzt, nicht kopiert.
2. **Prüfung [K4]:** Nachbau-RLS gegen C&L-Original (`cl_klasse.py`) bitgleich bis zur ersten Netzentscheidung bzw.
   bis das Zeitlimit trennt; Gültigkeit aller Masterzeilen (Aufzählung auf Kleininstanzen), Optimum = EF.
3. **B&C an den Ständen** (Integer-L-Shaped + Benders, Lazy-Callback), für Paper-Regel und Orakel-Wechsel.
4. **Orakel λ\*** und **Merkmale A/B** nach Plan §3.1, vor dem Training festgelegt und eingefroren.
5. **Daten und Training** nach der SSLP-Pipeline: 12 Lerninstanzen (Saaten 1001–1012), Bauform C, Ziel U-B, 3
   Saaten, Runden- und Epochenregeln unverändert; Zwilling (online = offline), numpy = torch.
6. **Freigabe online** gegen RLS auf 12 Entwicklungsinstanzen (2001–2012), Paper-Regel: NLrb/RLS ≤ 0,90 und mindestens
   7 von 12 schneller (wie die Netzfreigabe auf SSLP).

### S4 Hauptlauf vorbereitet

- Eingefrorene Konfiguration aller Arme (`HAUPTLAUF_KONFIG.json`, mit Hash): NLrb Saaten 1–3, RLS (aus S2), R
  zuschaltbar (Standard aus).
- Instanzen: 24 frische Testinstanzen (Saaten 3001–3024) der gewählten Klasse, dazu die Tab.-2-Klassen als
  veröffentlichter Bezug (Saaten 1–20 aus S1, nur beschreibend; Deng & Xie haben keine Instanzen veröffentlicht).
- Paper-Regel (Haupt) und Orakel-Wechsel, je Instanz alle Arme verschränkt; Auswertung wie SSLP (SGM, Siege,
  Vorzeichentest, schlechteste Saat vorn).
- Rauchtest auf einer Instanz, dann **Halt** bis zu deinem Wort.

## 4. Was Claude auf der WS08 darf und nicht darf

Wie im gemeinsamen Teil des Auftrags. Für SMRCSP konkret: wählen nur unter den oben gelisteten K-Werten, Klassen und
RLS-Kandidaten; keine Eichung auf Saaten ≥ 3001; Bewertungsregeln dieser Datei unverändert.

## 5. Offene Entscheide für dich

1. Teil 1 jetzt, Teil 2 erst nach dem Gate (Empfehlung) – oder beide Teile vor dem ersten Push.
2. R1 durch S1 ersetzt (Abschnitt 0); du hattest zuvor „wie geplant fortsetzen“ gesagt.
3. E5 (Schranke L im B&C von RLS und NLrb): Hauptvergleich analytisch wie im C&L-Code (Empfehlung), „L* für alle“
   nur als Zusatzarm in S4, Standard aus.
