# Plan Nachtlauf 2 (WS08, bis 12 h): Welches Netz ist am besten? (Entwurf 16.12.2026)

Stand: gebaut und auf dem Mac im Rauchtest geprüft (16.12. abends); Auftrag für die WS08 in `AUFTRAG_NACHT2.md`.
Entscheidungen des Nutzers vom 16.12. in Abschnitt 8. Code: `nacht2.py` (Treiber), `nacht2_torch.py` (überwachtes
Training), `gesamtzeit/lauf.py` Stufe 7, `gesamtzeit/switch_staende.py` (`--t-ref-ziel paper`, Ziele `u<g>k<k>`).
Nutzer 16.12.: Hauptvergleich zwischen den Armen = Wechselregel aus dem RLS-Paper (C&L), für jeden Arm gleich.

## 1. Frage und Antwortform

Welche Netzvariante bringt NLrb auf **12 frischen Instanzen** die kürzeste Gesamtzeit bis zum Optimum (Wurzel + B&C)?
Feste Bezüge: RLS und Lbb, je wie veröffentlicht.

Antwort am Ende:
- **Hauptvergleich:** Rangliste nach SGM der Gesamtzeit, **alle Arme mit derselben Wechselregel aus dem C&L-Paper**
  (Paper-Regel, unten). Dazu die Menge der Arme, die nicht signifikant schlechter sind als der beste Arm
  (Abschnitt 6).
- **Nebenvergleich:** dasselbe mit der vorab festgelegten KP-Regel je Arm (Abschnitt 3).
- **Beschreibend:** die beste feste Regel je Arm im Nachhinein (dichte Stände).

**Paper-Regel** (`gesamtzeit.lauf.paper_index`, C&L-Frühabbruch als Wechselregel):
- Wechsel auf B&C am Ende der ersten Phase p ≥ 5, für die LB_p − LB_{p−5} < 0,01 · (LB_p − LB_0) gilt.
- LB_0 ist die LP-Schranke.
- **Phase = ein voller Durchlauf, also |S| bearbeitete Szenarien, nicht eine einzelne Batch-Iteration.** Bei NLrb und
  Lbb (β = 5 %, 20 Batches je Durchlauf) umfasst das Fenster „5 Phasen“ also 5 volle Durchläufe, wie bei RLS 5 Runden.
  So ist es in `gesamtzeit.lauf.phasen` umgesetzt; die Grenzen liegen dort, wo die Summe der bearbeiteten Szenarien ein
  Vielfaches von |S| erreicht.
- RLS selbst behält seinen veröffentlichten Frühabbruch (`sslp_wirte/cl.py`, `frueh_index`). Er prüft die letzten 5
  Einträge der Schrankenliste, und RLS schreibt 2 Einträge je Runde (Master vor und nach dem Benders-Nachziehen). Das
  Fenster umfasst dort also etwa 2,5 Runden. Diese Abweichung gehört zum veröffentlichten Verfahren und wird im Bericht
  genannt.
- Feuert die Regel bis zum Wirtsende nicht, gilt der Stand am Ende.
- Die Regel ist für alle Arme gleich und frei von Parametern, die wir auf unseren Daten gewählt haben. Darum trägt sie
  den Hauptvergleich.
- Bisher (gen12, BNCP) war sie bei allen Armen langsamer als die beste KP-Regel, z. B. Netz 2 mit 521–1.699 s gegen
  413–536 s. Der Grund ist die **Wirtszeit**: Die Regel feuert spät (Netz 2 im Mittel bei 583 s gegen 314 s am Stand
  KP 0,25 %). Das B&C dort ist billig (Mittel 34 s), weil die Lücke klein ist. Die 4–5 zensierten Instanzen je Arm
  kamen aus der Kappe T_cap der dichten Stände, nicht aus dem B&C-Limit. In diesem Lauf wird der Paper-Stand direkt in
  O gerechnet, also ohne T_cap; das B&C-Limit bleibt 3.600 s wie überall.

## 2. Instanzen

- Frisch: `gen201`–`gen212`, je drei in den Größenklassen von gen101–112:
  - gen201–203 `_20_100_50`,
  - gen204–206 `_30_70_50`,
  - gen207–209 `_40_50_50`,
  - gen210–212 `_50_40_50`.
- Die Namen kommen bisher nirgends vor. Die Instanzen werden aus dem Namen deterministisch erzeugt
  (`sslp_wirte.daten.laden`).
- Training nur auf gen101–112. Die frischen Instanzen sieht kein Modell vorher, auch keine Regel.
- z* und x* kommen aus den B&C-Läufen selbst. Prüfung: Alle optimalen B&C-Werte je Instanz stimmen auf 1e-6 überein.

## 3. Arme

Alle NLrb-Arme laufen mit demselben Wirt (Reihung, zentriert, β 0,05, RstrMIP K 10, δ 0,5). Sie unterscheiden sich nur
im λ-Vorschlag.

Spalte „KP-Regel“ = Nebenvergleich, einheitlich KP 0,25 % (Nutzer 16.12.). Im Hauptvergleich wechseln alle Arme nach
der Paper-Regel.

| # | Arm | Modell | KP-Regel (Nebenvergleich, vorab) | Herkunft |
|---|---|---|---|---|
| 1 | Netz 2 neu | Szenario-Attention ohne E3, λ*, neu trainiert (Abschnitt 4) | KP 0,25 % | beste feste Regel gen12 |
| 2 | Netz 2 alt | `szen_ohne_e3_alle` (E* = 3) | KP 0,25 % | Brücke zu allen bisherigen Läufen; misst den Trainingseffekt |
| 3 | Netz 2 ohne Attention | Kontrolle `szen0` ohne E3, neu trainiert wie 1 | KP 0,25 % | Nutzerwunsch: Vergleich zur Attention |
| 4 | Kern-Ridge | Ridge auf den Netz-2-Eingaben, λ* (`kern_alle`) | KP 0,25 % | auf \|S\| = 200 gleichauf mit Netz 2 (0,996) |
| 5 | SU-A | λ-Kopf Höhe an ŷ, Start Netz 2, neu trainiert (Abschnitt 4) | KP 0,25 % | gen12: 0,968 bei gleicher Regel, 10/12 |
| 6 | U-B | λ-Kopf soft-min, Zufallsstart, neu trainiert | KP 0,25 % | gen12: 1,05–1,06, nicht signifikant |
| 7 | Mischform U-B → Netz 2, Übergabe 1 % | 6 → 1 | siehe unten | gen12: 0,943, 6/12 |
| 8 | Mischform U-B → Netz 2, Übergabe 2 % | 6 → 1, früher übergeben | siehe unten | mehr Netz-2-Phasen nahe x* |
| 9 | Mischform U-B → Netz 2, Übergabe 0,5 % | 6 → 1, später übergeben | siehe unten | mehr Wurzelvorsprung von U-B |
| 10 | Mischform SU-A → Netz 2, Übergabe 1 % | 5 → 1 | siehe unten | SU-A hatte bei gleicher Lücke das kleinere B&C-Plus |
| 11 | RLS wie veröffentlicht | `cl`, C&L-Standardkonfiguration | Paper-Regel = eigener Frühabbruch (Haupt- und Nebenvergleich gleich) | fester Bezug |
| 12 | Lbb | `lg`, β 5 %, ε = 0 | Hauptvergleich: Paper-Regel (5 volle Durchläufe); daneben wie veröffentlicht (kein Frühabbruch [L4], B&C am Ende). Keine KP-Regel | fester Bezug |

Die Arme 9 und 10 laufen mit, weil die Zeitrechnung in Abschnitt 5 aufgeht (Nutzer 16.12.: abhängig von der
Gesamtlaufzeit). **Die Arme 13 (GNN ohne E3) und 14 (U-Bh) entfallen beim Bau:**
- GNN ohne E3: Eine Epoche kostet etwa 260 s (Faltungsmodell: 5.166 s für 20 Epochen). Ausreichendes Training nach
  Abschnitt 4 (mindestens 30 Epochen, 3 Saaten, Zwilling auf 12 Instanzen) bräuchte über 3 h allein für dieses Netz.
- U-Bh: Die Verlaufseingaben (Typ 4a) gibt es nur offline (`nacht_t.daten_h`); online müsste der Wirt sie erst neu
  berechnen, und ihre Gleichheit mit den Lerndaten lässt sich vor der Nacht nicht prüfen. Ein stiller Fehler in den
  Eingaben würde den Arm verfälschen, ohne dass es auffällt.

**Paper-Regel bei den Mischformen:** Sie wird unverändert angewandt, wie bei allen Armen. Auf gen12 lag der Paper-Stand
bei Netz 2 im Mittel bei 583 s, die Übergabe der Mischform bei 75–138 s (Phase 3–4). Liegt der Paper-Stand weniger als 2 Netz-2-Phasen hinter der
Übergabe, wird das je Instanz vermerkt (keine Verschiebung; der Hauptvergleich bleibt regelgleich).

**KP-Regel der Mischformen** (Nebenvergleich, aus der B&C-Analyse, `nacht/ANALYSE_OFFEN.md`):
- Die späten Netz-2-Cuts schließen die offenen ganzzahligen Punkte um x*. Darum zählt die KP-Regel erst **nach der
  Übergabe**.
- Davor müssen mindestens **k = 2 volle Netz-2-Phasen** gelaufen sein. Kein Stand darf auf den Übergabepunkt fallen.
- Nebenvergleich: KP 0,25 % nach der Übergabe, mit k = 2.
- Begründung: Auf gen12 hatte die Mischform am Stand 0,25 % nach der Übergabe 44–99 Netz-2-Iterationen, das sind
  2–4 Phasen. Dort war ihr B&C in 9/12 schneller als das von Netz 2.

**Nicht dabei, mit Grund:**
- GNN + E3 (1,138, p = 0,04), K37 (p = 0,004 auf \|S\| = 200), SPU-B (1,239 gegen SU-A, p = 0,006), Unrolling:
  signifikant schlechter oder zu teuer.
- U-B+RKM, U-B+RKMp: kein Gewinn gegen U-B, mehr Aufwand.
- E3-Varianten: E3 kostet online etwa so viel, wie es bringt.
- Die λ-Kopf-Varianten U-Bm, SU-B, U-A, U-C: nie online geprüft, offline ohne Vorsprung.

## 4. Training: ausreichend und geprüft

**Befund im alten Stand:**
- Das Netz-2-Endmodell `szen_ohne_e3_alle` wählte E* = 3. Die Prüfkurve auf 3 Instanzen schwankt von Epoche zu Epoche
  um ±15 % (0,0313 / 0,0279 / **0,0254** / 0,0360 / …). Mit Geduld 8 gewann das Rauschminimum.
- Die Faltungsmodelle wählten E* = 9–24, bei derselben Rauschhöhe.
- Die λ-Köpfe liefen mit fester Epochenzahl (SU 2 × 6 = 12, U 5 × 6 = 30). Das Prüfziel **stieg bis zur letzten
  Epoche** (SU-A F1 0,562 → 0,588; U-B05 F0 0,14 → 0,26). Sie sind also untertrainiert.

**Neue Regeln:**

*Überwachte Netze (Arme 1, 3)*, `nacht2_torch.py` (Netze und Prüfmaß aus `netz13_torch`):
- Prüfmenge PRUEF4 = 4 von 12 Instanzen, eine je Größenklasse: gen101, gen105, gen109, gen110; gelernt wird auf den
  übrigen 8.
- Mindestens 30, höchstens 100 Epochen.
- Abbruch über das **geglättete Prüfmaß** (gleitendes Mittel über 5 Epochen) mit Geduld 25. E* = Epoche mit dem
  kleinsten geglätteten Maß.
- Lernrate fest 1e-3 (keine Halbierung): ein Parameter weniger, und das Endmodell kann gleichzeitig lernen.
- 3 Saaten. Gewählt wird die Saat mit dem besten geglätteten Prüfmaß.
- Endmodell: Ein Zwilling lernt gleichzeitig auf allen 12 Instanzen (gleiche Saat), hält jede Epoche fest und
  speichert den Stand nach E* Epochen.
- Bezug für T6: die alte Regel (60 Epochen, Geduld 8, Prüfen auf 2 der 8 Lerninstanzen) auf derselben Lernmenge,
  gemessen auf PRUEF4.

*λ-Köpfe (Arme 5, 6)*, `nacht2.py koepfe` mit Nachschärfen wie im T-Lauf (913 MILPs je Training und Runde):
- U-B mit τ = 0,05 (U-B05; im T-Lauf in 2 von 3 Faltungen gewählt).
- Durchgang 1 lernt auf denselben 8 Instanzen und prüft auf PRUEF4. Start (SU-A) bzw. u-Kappe (U-B): das Netz-2-Modell
  aus Durchgang 1 der überwachten Netze (hat PRUEF4 nicht gesehen); Durchgang 2: das Netz-2-Endmodell.
- Epochen je Runde: SU 5 (statt 2), U 8 (statt 5).
- Runden bis zum Plateau: mindestens 6, höchstens 14. Ende, wenn das Rundenmittel des Prüfziels über 2 Runden um
  weniger als 1 % steigt. Ohne Plateau bei 14: einmal verlängert bis 20.
- Durchgang 2 lernt auf allen 12 Instanzen. Er läuft **in denselben Runden** wie Durchgang 1 und hört mit ihm auf;
  sein Stand nach Runde R* ist das Endmodell. Das spart die zweite Rundenfolge (sonst bis zu 2 × 14 Runden).
- τ je Ebene wie im T-Lauf.

**Schranken je Modell** (automatisch, Ergebnis in `TRAINING.md`):

| Schranke | Bedingung |
|---|---|
| Schranke | Bedingung | Art |
|---|---|---|
| T1 Mindestdauer | E* ≥ 15 (überwacht) bzw. R* ≥ 6 (Köpfe) | berichtet |
| T2 Lernfortschritt | überwacht: geglättetes Prüfmaß bei E* mindestens 5 % besser als nach Epoche 1; Köpfe: Rundenmittel bei R* über dem Wert vor dem Training, U um 5 %, SU um 1 % (SU startet schon trainiert) | hart |
| T3 Plateau | überwacht: Abbruch durch Geduld, nicht durch die Höchstzahl (sonst diese Saat einmal mit 200 Epochen neu); Köpfe: Plateau vor der Höchstzahl (sonst verlängert) | hart (überwacht), berichtet (Köpfe) |
| T4 Trainingsverlust | bei E* höchstens 0,9 × Epoche 1 (nur überwacht) | hart |
| T5 Saatenstreuung | Spanne des geglätteten Prüfmaßes über die 3 Saaten < 10 % | berichtet |
| T6 Kein Rückschritt | Prüfmaß bei E* höchstens 1,05 × alte Regel auf PRUEF4 (nur überwacht) | berichtet |
| T7 Wirt = torch | numpy gegen torch < 1e-4 | hart |

T1 ist nur berichtet: Mit mindestens 30 Epochen und Geduld 25 kann das Training nicht mehr zu früh abbrechen. Ein
kleines E* heißt dann, dass das Netz wirklich früh am besten ist.

**Rückfall bei verfehlter harter Schranke** (automatisch in `nacht2.py modelle`, Vermerk in `TRAINING.md`):
- Arm 1 entfällt (Arm 2 deckt Netz 2 ab); die Mischformen nehmen dann Netz 2 alt als zweites Modell.
- Arm 3 entfällt.
- Arme 5/6: das Modell aus Durchgang 1 wird verwendet.
- Die Mischformen nehmen immer das verwendete Modell ihrer Teile.

Alle Lernkurven werden abgelegt: Trainingsverlust und Prüfmaß je Epoche und Saat (`modelle/*_pruef.jsonl`), das
Rundenmittel je Kopf (`koepfe.json`), dazu je Modell eine SVG-Abbildung in `training/` mit E* markiert, damit eine
Epoche-1-Wahl sofort auffällt.

## 5. Ablauf und Zeit (WS08, 64 Kerne)

| Block | Inhalt | Zeit |
|---|---|--:|
| 0 | Stand prüfen | 0,1 h |
| 1 | Training: erst Netz 2 neu und Kontrolle (je 3 Saaten + Zwilling + alte Regel, 14 Prozesse, 45–75 min), dann SU-A und U-B (Durchgang 1 und 2 in denselben Runden, 6–14 Runden zu 4–5 min); Schranken; Rauchtest aller 12 Arme auf gen201 (120 s) | 2–2,5 h |
| 2 | O online: 12 Arme × 12 = 144 Jobs, Pool 60, instanzweise verschränkt, Wirt bis 3.600 s Uhr. B&C an jedem Stand (keine Leiterregel): Paper-Stand und KP-Stand 0,25 % (Mischformen u0.25k2), Lbb zusätzlich am Ende; Limit 3.600 s | 3–3,5 h |
| 3 | Dichte Stände (`switch_staende`, beschreibend): KP {0,1; 0,15; 0,35; 0,5} %, für die Mischformen nach der Übergabe mit k ∈ {1, 2, 3}; Diagnose L0,75/L1 (Limit 1.800 s) für die Arme 1, 3, 6, 7; T_ref = Paper-Stand, gemeinsames T_cap je Instanz. Paper- und KP-0,25-%-Stände aus O werden übernommen | 1,5–2 h |
| 4 | Offene ganzzahlige Punkte am Paper- und KP-Stand je Arm (`analyse_offen.py`, Gurobi-Pool), Bericht | 0,5 h |
| | **Summe** | **7–8,5 h** (Puffer 3,5 h) |

**Rechnung Block 2** (aus den O-Läufen vom 16.12.):
- Wirt im Mittel 2.200–3.200 s Wand je Job, längster 5.800 s (Last).
- B&C am Stand KP 0,25 %: Netz 2 im Mittel 35–52 s, U-B 344–390 s, einzelne bis zum Limit 3.600 s. Am Paper-Stand
  im Mittel 20–34 s.
- Bisher kosteten die Stände 0,5 % und 1 % den Großteil des B&C (Job-Summe 1.000–2.300 s). Sie fallen in O weg.
- Also etwa 3.200 s je Job: 144 × 3.200 s / 60 ≈ 2,1 h, der längste Job (Wirt 5.800 s + B&C 3.600 s) ≈ 2,6 h.
  Mit Schwanz 3–3,5 h. Die großen Instanzen (`_20_100`, `_30_70`) starten zuerst.

**Wenn es eng wird** (Block 1 länger als 3 h), entfallen in dieser Reihenfolge: Arm 10, Arm 9, die Diagnose-Stände.

- Push nach jedem Block wie bisher. `cuts.npz` bleiben stehen; die der Arme 1, 6 und 7–10 werden mit `git add -f`
  committet (≈ 0,3 MB je Datei), damit Block 4 auf dem Mac nachrechenbar ist.
- Beim Rauchtest fiel eine alte Lücke im Wirt auf: Läuft die Wirtsuhr ab, während ein Lagrange-MILP noch keine Lösung
  hat, brach der Job ab (Rückgabe 1). In den bisherigen O-Läufen kam das nie vor, auf dem Mac mit 40 s Wurzel zweimal.
  `sslp_wirte/zentriert.py` behandelt diesen Fall jetzt wie das Zeitende (kein Cut). Nur dieser Fall ändert sich;
  sonst bleibt der Ablauf gleich.

## 6. Auswertung (vorab festgelegt)

**Hauptvergleich (bindend), alle Arme mit der Paper-Regel:**
- Gesamtzeit = Wirt + B&C am Paper-Stand des Arms (RLS: eigener Frühabbruch).
- Ungelöst: als Intervall [Wirt + Limit, Kappe 7.200 s]. Streng: Arm oben, Bezug unten.
- SGM mit Shift 10 s.
- **Bester Arm** = kleinstes SGM (streng).
- **Kandidat bleibt**, wenn er gegen den besten Arm nicht signifikant langsamer ist. Test: exakter Wilcoxon-Test,
  einseitig (Arm langsamer), auf log(t + 10), gepaart über die 12 Instanzen, mit Holm-Korrektur über alle Arme,
  α = 0,05. Zensierte Zeiten gehen dabei günstig für den Arm ein (Arm unten, bester Arm oben): Ausgeschlossen wird nur,
  was auch so signifikant langsamer ist. Vorzeichentest und Bootstrap-Intervall des SGM-Verhältnisses (streng) werden
  mitberichtet.
- Gegen die Bezüge: jeder Arm / Lbb (Paper-Regel) und / RLS, mit denselben Tests. Lbb wie veröffentlicht wird
  daneben berichtet.

**Nebenvergleich (bindend, zweitrangig), jeder Arm mit seiner KP-Regel aus Abschnitt 3:** dieselben Maße und Tests.
Weichen Haupt- und Nebenvergleich im besten Arm ab, wird das ausgewiesen, nicht aufgelöst.

**Beschreibend:**
- Beste feste Regel je Arm im Nachhinein (dichte Stände), mit dem Hinweis auf die Auswahl auf denselben Instanzen.
- B&C bei gleicher Lücke (L0,75, L1).
- Offene ganzzahlige Punkte am Paper-Stand und am KP-Stand. Für die Mischformen gegen die Zahl der Netz-2-Phasen nach der
  Übergabe: Erreicht die Mischform Netz-2-Niveau bei kürzerer Wirtszeit?
- Trainingseffekt: Arm 1 gegen Arm 2.
- Attention: Arm 1 gegen Arm 3.

## 7. Prüfungen im Lauf

- Rückgaben 0; `cuts.npz` und `bnc_fertig` in jedem Arm-/Instanzordner.
- z*-Übereinstimmung über alle Arme ≤ 1e-6.
- Mischformen: `umgeschaltet` je Instanz vorhanden. Wird nie übergeben, gilt der Arm dort als reines U-B bzw. SU-A;
  das wird vermerkt.
- Training: alle Schranken T1–T7 in `TRAINING.md`.
- Last: `lastprobe.jsonl` wie bisher, Arme instanzweise verschränkt.

## 8. Entscheidungen des Nutzers (16.12.)

1. Hauptvergleich: alle Arme mit der Paper-Regel aus dem RLS-Paper, Phase = voller Durchlauf über |S| (nicht eine
   Batch-Iteration). Nebenvergleich: alle Arme KP 0,25 %; Mischformen KP 0,25 % nach der Übergabe mit k = 2.
2. Arm 2 (Netz 2 alt) läuft als Brücke mit.
3. Arme 9 und 10 laufen mit, da die Gesamtzeit reicht (7–8,5 h von 12 h).
4. GNN ohne E3 und U-Bh sollten mitlaufen, wenn die Zeit reicht. Beim Bau entfallen, Gründe in Abschnitt 3 (GNN:
   Trainingszeit; U-Bh: Online-Eingaben nicht prüfbar).
5. Lbb: wie veröffentlicht (kein Frühabbruch, B&C am Ende) und mit der Paper-Regel aus dem RLS-Paper.
6. B&C-Limit einheitlich 3.600 s. Die frühere Sorge um Zensur am Paper-Stand hat sich als Wirkung von T_cap der
   dichten Stände erwiesen (Abschnitt 1).
