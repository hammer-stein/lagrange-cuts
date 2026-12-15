# NLrb (Neural Lagrangian cuts by ranked batch): Protokoll (vorab festgelegt, 03.12.2026)

**Name (Nutzerentscheid 04.12.2026):** Das Verfahren heißt **NLrb**, Neural Lagrangian cuts by ranked batch. Es ist
unser eigenes Verfahren. Das Gerüst stammt aus Lbb, neu sind die Batches als Abschnitte der Reihung nach ĥ_s; das N
steht wie bei NRLS für die zentrierte Suche um den Netzvorschlag. Auch die Prüfung mit Orakel statt Netz ist NLrb
(das Orakel vertritt das Netz); eine Variante ohne N gibt es nicht. Im Code heißt es weiter Reihungsverfahren
(`reihung/`, Arme `reih_zent_…`), damit die Läufe lesbar bleiben.

Neues Verfahren aus RLS (Chen & Luedtke) und Lbb (Luo & Gao), mit einem Vorschlag λ'_s je Szenario (später Netz,
hier Orakel λ*). Beschluss des Nutzers am 03.12.2026 abends; dieser erste Lauf ersetzt die Reihenfolge „erst 4b, dann
Neues“: Teil A von Schritt 4b läuft im selben Lauf mit, Teil B ist zurückgestellt.

## Herleitung in zwei Sätzen

RLS trägt durch das innere Modell, die Suche in wenigen Dimensionen, den frühen Abbruch (δ) und den Achsenabschnitt
aus der MILP-Schranke; diese Bausteine bleiben. Die Stillstandsprüfung (`mittel_cuts/AUSWERTUNG_ORAKEL.md`, Nachtrag)
zeigt, dass die Endlücke von etwa 1 % an der Suche im Benders-Spann liegt; deshalb kommt der Ausgangspunkt der Suche
und die Auswahl der Szenarien aus dem Vorschlag im ganzen Raum.

## Verfahren (`reihung/wirt.py`)

Gerüst wie Lbb (`sslp_wirte/lg.py`, [L1]–[L4]): Batch κ = ⌊β·|S|⌋, Master neu sobald die gelösten Szenarien einer
Iteration zusammen positiv verletzt sind (ε = 0), Benders-Nachziehen einmal je τ = ⌈|S|/κ⌉ bearbeitete Batches,
kein Frühabbruch, Ende nach einem vollen Durchlauf ohne Cut am selben x̂ oder bei 3.600 s.

Je Iteration (Anker x̂, θ̂ aus dem Master):
1. Vorschlag λ'_s für alle Szenarien.
2. **Reihung** nach ĥ_s(λ'_s) = min_p(λ'_sᵀx_p + y_p) − λ'_sᵀx̂ − θ̂_s aus dem inneren Modell (kein MILP, kein
   RstrMIP für alle). Die Batches sind die Abschnitte der Reihung.
3. Je Szenario des obersten Batches: RstrMIP wählt nur die Basis (K = 10, kein Ausschluss), dann **zentrierte Suche
   Z3** um λ'_s (wie NRLS, `sslp_wirte/zentriert.py`, δ = 0,5, α = 1). Cut = bester ausgewerteter Punkt,
   Achsenabschnitt ObjBound, also gültig unabhängig vom Vorschlag.
4. Kein Cut im Batch → nächster Batch der Reihung am selben x̂.

Festlegungen, wo der Beschluss schweigt:
- [R1] Szenario ohne Vorschlag (Orakel liefert kein λ*, bisher praktisch nie): Lbb-Separation für dieses Szenario.
- [R2] Gleichstand in der Reihung: kleinere Szenarionummer zuerst.
- [R3] Annahmeschwelle, Gewicht p_s im Stoppkriterium und Verletzung wie im Lbb-Wirt.
- [R4] LP-Phase (Benders-Nachziehen) nach Anzahl wie Lbb [L3]: nach τ bearbeiteten Batches, also nach |S|
  bearbeiteten Plätzen, nicht erst wenn jedes Szenario einmal dran war. Bei Lbb ist beides dasselbe, weil die Batches
  reihum laufen. Bei der Reihung kann ein Szenario mehrfach drankommen und ein anderes länger warten. Das ist gewollt
  (gierige Auswahl nach ĥ). Gültigkeit und Ende sind davon nicht berührt: Die LP-Phase rechnet ohnehin über alle
  Szenarien, und „kein_cut“ verlangt einen vollen Durchlauf über alle |S| am selben x̂. Der Bericht weist die
  Abdeckung je LP-Phase und die längste Wartezeit aus (Nachtrag 04.12.2026; Teil 1: nie ein Szenario ausgelassen,
  im Hauptarm Median 36–44 von 50 je LP-Phase, Wartezeit bis 92 Iterationen bei τ = 25). Mit dem Netz beobachten:
  Ein schlechter Vorschlag λ_NN senkt ĥ_s und kann genau dort Wartezeit erzeugen, wo das Netz schwach ist. Eine
  Absicherung (z. B. ein Platz je Batch für das am längsten wartende Szenario) erst bei Bedarf.

## Orakel statt Netz (nur Prüfung)

- λ* wie die Orakel-Labels und Schritt 4: ganzer Raum, α = 10·‖c‖₁, δ = 0,001, Budget 120 s, Uhr steht.
- **Frisch** bekommt jedes Szenario λ*, bevor es separiert wird (am aktuellen x̂ und inneren Modell).
- **Reihung:** λ* aller Szenarien wird erneuert, sobald seit der letzten Erneuerung |S| Szenarien bearbeitet wurden
  (einmal je Durchlauf, in Iteration 1 sofort); dazwischen reiht der zuletzt gerechnete Vorschlag. Grund: frisch für
  alle in jeder Iteration kostete etwa 80 CPU-h je Arm und Instanz. Ein Netz schlüge jede Iteration frisch vor; die
  Reihung ist hier also eher schlechter als später, der Test also vorsichtig.
- **Start der Suche** am zuletzt gerechneten exakten λ* des Szenarios (beim ersten Mal an der LP-Lösung wie C&L).
  Das ändert nur die Rechenzeit des Orakels; die Suche endet wie immer am δ-Test. Kalibrierung siehe unten.
- **Störung** wie Schritt 4b (`mittel_cuts.orakel.stoeren`, slog-Maß), z fest je (Instanz, Aufruf, Szenario).

## Arme (4 Testinstanzen mit |S| = 50, alle gleichzeitig)

| Arm | Inhalt |
|---|---|
| `cl` | RLS (Anschluss an NRLS) |
| `lg` | Lbb, β = 5 %, **Messlatte** |
| `lg_sicher_v0.5_b0.2` | NLbb mit λ̄ |
| `reih_zent_b0.05_s0` | neu, σ = 0 (Obergrenze) |
| `reih_zent_b0.05_s0.1` | neu, σ = 0,1, **Hauptarm** |
| `reih_zent_b0.1_s0.1`, `reih_zent_b0.2_s0.1` | Batchgröße |
| `reih_zent_b0.05_s0.3` | Robustheit, beschreibend |
| `zykl_zent_b0.05_s0.1` | Ablation A1: Lbb-Batches reihum + zentrierte Suche (was bringt die Reihung?) |
| `reih_rls_b0.05_s0.1` | Ablation A2: Reihung + Lbb-Separation ohne Vorschlag (was bringt die zentrierte Suche?) |
| `lg_sicher_v0.5_b0.2_oa`, `_oa_s0.1`, `_oa_s0.3` | Schritt 4b Teil A (Regeln dort, `mittel_cuts/PROTOKOLL.md`) |

## Regeln (vorab)

Hauptgröße Zeit bis 1 % Lücke zu z* (nicht erreicht = 3.600 s), SGM mit Shift 10 s, Einzelverhältnis
(t_a + 10)/(t_b + 10), alles gepaart im selben Lauf.

- **G1 (Gewinn):** `reih_zent_b0.05_s0.1` gegen `lg`: SGM-Verhältnis ≤ 0,75, auf mindestens 3 von 4 Instanzen
  schneller, kein Einzelverhältnis > 1,25. Erfüllt → dieselben Arme auf den 12 Instanzen mit |S| = 200, danach Netz.
- **σ = 0:** `reih_zent_b0.05_s0` gegen `lg`. Präzisierung von „klar besser“ (vorab): SGM-Verhältnis ≤ 0,75. Sonst
  Abbruchsignal für die Linie (Entscheidung beim Nutzer).
- **Batch:** β = 5 % bleibt (Lbb-Wert, kein neuer Parameter), außer β = 10 % oder 20 % hat gegen den Hauptarm ein
  SGM-Verhältnis ≤ 0,90.
- **Ablation:** Ein Baustein gilt als begründet, wenn sein Wegfall (A1 bzw. A2 gegen den Hauptarm) das SGM-Verhältnis
  auf ≥ 1,10 bringt.
- **4b:** O1 (Zwischenstand auf 4 Instanzen) und S1 unverändert aus `mittel_cuts/PROTOKOLL.md`.
- Beschreibend: σ = 0,3; neues Verfahren gegen 4b bei gleicher Störung; Endlücke, Abbrüche („kein_cut“ =
  Stillstand), MILPs bis 1 %, s je MILP, Orakelkosten.

## Ende der neuen Arme (Nutzerentscheid 03.12.2026)

Mit Orakel wartet jede Iteration auf die frischen Suchen; die Wandzeit ist ein Vielfaches der Wirtsuhr (Rauchtest:
120 s Wirtsuhr, 2.060 s Wand). Ohne weiteres Ende liefen die neuen Arme nach 1 % noch tagelang bis „kein_cut“ oder
3.600 s Wirtsuhr. Deshalb enden die **neuen Arme** zusätzlich, sobald die Lücke zu z* nach einer Iteration
≤ 0,5 % ist („ziel“), spätestens nach 12 h Wandzeit („wand“). Die Hauptgröße (Zeit bis 1 %) bleibt davon unberührt;
berichtet wird zusätzlich die Zeit bis 0,5 %. Endlücke und Lücke bei 3.600 s der neuen Arme sind nicht mit den übrigen
vergleichbar. z* steht fest im Code (`reihung/lauf.py`, aus den C&L-Dateien `_BnC.txt`, wie im Bericht). Bezugs- und
4b-Arme laufen unverändert.

## Ausführung

Alle 13 Arme × 4 Instanzen gleichzeitig (Nutzerentscheid: alle Arme, Überbelegung am Anfang in Kauf genommen und im
Bericht vermerkt). Orakel-Prozesse je Arm (nur Wandzeit): neue Arme 3 / 2 / 2 / 1 (sslp1_50_40_50 / sslp3_40_50_50 /
sslp2_30_70_50 / sslp1_20_100_50), 4b-Arme 4 / 2 / 3 / 1. Siehe `AUFTRAG_REIHUNG.md`. Bericht auf dem Mac:
`python -m reihung.lauf bericht reihung/laeufe/<lauf>`.

## Kalibrierung (Mac, 03.12.2026)

`reih_zent_b0.05_s0.1` auf sslp1_20_100_50, 120 s Wirtsuhr, Pool 3 (Mac zugleich anders belastet):
- 108 Iterationen, 216 Separationen, alle mit Cut, alle aus dem obersten Batch; 1,14 MILPs je Separation (meist
  bleibt der Cut der Vorschlag selbst); 1,1 s Wirtsuhr je Iteration.
- Suchen: frisch 8,5 s im Mittel (Median 6,6 s), Erneuerung 11,1 s; Erneuerung ab der LP-Lösung 11,8 s, ab dem
  letzten λ* 10,4 bzw. 11,3 s. Der Start am letzten λ* spart also wenig (5–10 %); er bleibt, weil er nichts ändert
  außer der Orakelzeit.
- Wand 2.060 s für 120 s Wirtsuhr. Hochrechnung WS08 (s je Suche aus Schritt 4: 6,8 / 16,5 / 21,8 / 38,2 s): je
  Iteration etwa 1,3 · t (zwei Suchen parallel) plus anteilig die Erneuerung; sslp1_50_40_50 bis 0,5 % bei
  300–450 Iterationen etwa 6–10 h, σ = 0,3 länger. Kritischer Pfad also etwa 8–12 h, begrenzt durch die 12-h-Grenze.

## Vergleichslauf σ = 0,3 und A2 (vorab festgelegt, 04.12.2026)

**Anlass:** Der Hauptlauf `20261203-232550_reihung` brach nach 11,2 h ab (`STAND.md` dort). Die Arme
`reih_zent_b0.05_s0.3` und `reih_rls_b0.05_s0.1` (A2) fehlten auf 1 bzw. 2 Instanzen; ihr Nachlauf unter viel
geringerer Last hätte Zeiten geliefert, die nicht mit dem Hauptlauf vergleichbar sind, und wäre erst nachts fertig.
Nutzerentscheid: eigener Vergleichslauf, in dem alle nötigen Vergleiche unter gleicher Last laufen. Danach (Nutzerentscheid) Neulauf von Schritt 4b Teil A durch die NLbb-Sitzung; alle Nachläufe werden beendet.

**Arme:** `lg`, `reih_zent_b0.05_s0.1` (Hauptarm), `reih_zent_b0.05_s0.3`, `reih_rls_b0.05_s0.1` auf den 4
Testinstanzen, alle gleichzeitig, Orakel-Pool 12 je Arm (die WS08 ist fast frei; die Poolgröße ändert nur die
Wandzeit). Neue Arme enden schon bei 1 % Lücke (`--ziel 1`) oder 12 h; die Hauptgröße bleibt unberührt, die Zeit bis
0,5 % entfällt. Code unverändert bis auf die laufende Dokumentation (Ausnahme von der Meilenstein-Regel der README,
Nutzerentscheid: kurzer Lauf, nur laufende Dokumentation: `verlauf.jsonl` je Iteration, ungepufferte Ausgabe,
Rückgaben fortlaufend in `meta.json`).

**Regeln:**
- **A2 (Ablation zentrierte Suche):** wie oben, `reih_rls_b0.05_s0.1` gegen den Hauptarm in diesem Lauf; begründet bei
  SGM-Verhältnis ≥ 1,10.
- **σ = 0,3:** beschreibend gegen `lg` und gegen den Hauptarm.
- **Bestätigung G1:** Hauptarm gegen `lg` in diesem Lauf (unter anderer Last als im Hauptlauf), beschreibend.
- **Determinismus:** `lg` und Hauptarm müssen dieselben Pfade wie im Hauptlauf rechnen (MILPs bis 1 % gleich); eine
  Abweichung wird berichtet.

Geschätzte Dauer 3–3,5 h (kritischer Pfad: σ = 0,3 und Hauptarm auf sslp1_50_40_50, je Iteration zwei Suchen
nacheinander abzuwarten; Hauptarm dort im Hauptlauf 193 Iterationen bis 1 %).

**Ergebnis (04.12.2026, WS08, Lauf `20261204-135647_vergleich`, 13:57–20:45 Uhr, alle 16 Rückgaben 0; Bericht
`laeufe/20261204-135647_vergleich/ERGEBNIS.md`):**
- **G1 bestätigt:** Hauptarm gegen `lg` SGM 0,530 (Hauptlauf 0,591), 4/4 schneller, schlechtestes Einzel 0,86.
- **A2: zentrierte Suche begründet**, deutlich: `reih_rls_b0.05_s0.1` gegen den Hauptarm 1,858 (Schwelle 1,10),
  1/3, zwei Einzel > 1,25. A2 gegen `lg` 0,985: Die Reihung allein bringt ohne Vorschlag in der Suche fast nichts;
  der Gewinn kommt aus der zentrierten Suche um λ'. Mit A1 (1,101, Hauptlauf) trägt die Reihung also etwa 10 %, die
  zentrierte Suche den Rest. A2 bleibt auf sslp1_50_40_50 wie `lg` hängen (kein_cut bei 1,31 %).
- **σ = 0,3 (beschreibend):** gegen den Hauptarm 1,424, 0/4 schneller; gegen `lg` 0,755, 2/2, schlechtestes Einzel
  1,10. Die MILPs bis 1 % liegen mit σ = 0,3 auf dem Niveau von `lg` (1297/2383/1312 gegen 1117/2389/1297), mit
  σ = 0,1 bei etwa der Hälfte. σ = 0,3 erreicht 1 % aber auch auf sslp1_50_40_50, wo `lg` hängen bleibt. Reihe der
  SGM gegen `lg`: σ 0 → 0,236 (Hauptlauf), σ 0,1 → 0,53–0,59, σ 0,3 → 0,755. Das Netz sollte also deutlich unter
  σ = 0,3 liegen.
- **Determinismus erfüllt:** Für alle 12 Paare aus Arm und Instanz, die in beiden Läufen 1 % erreichen, ist der Pfad der
  unteren Schranke bis 1 % bitgleich (MILPs bis 1 % und Iteration gleich, nur die Zeiten unterscheiden sich wegen
  anderer Last, meist um 5–15 % kürzer, einmal länger). `lg` auf sslp1_50_40_50 rechnet bitgleich bis zum
  Zeitlimit des Hauptlaufs (Iteration 530, dort 3.600 s); ohne Zeitdruck endet `lg` dort nach 547 Iterationen mit
  kein_cut bei 1,08 %. Das Hängenbleiben von `lg` auf dieser Instanz ist also strukturell, nicht eine Frage der Zeit.
- **Abdeckung ([R4]):** Hauptarm je LP-Phase im Median 39–48 von 50, längste Wartezeit 62–88 Iterationen; A2 nur
  12–33 von 50, Wartezeit bis 437 (der RstrMIP-Ausschluss bündelt die Bearbeitung noch stärker).

## Lauf |S| = 200 (vorab festgelegt, 05.12.2026)

**Anlass:** G1 ist auf den 4 Testinstanzen erfüllt (Hauptlauf und Vergleichslauf). Nach der Regel G1 folgen dieselben
Arme auf den 12 Instanzen mit |S| = 200. Nutzerentscheid 04./05.12.: vor einem Bericht, der NLrb als Verfahren
vertritt, gehört |S| = 200 dazu; nicht alle Arme, sondern die, deren Aussage von |S| abhängt.

**Arme** (`reihung.lauf.ARME_200`): `cl` (RLS), `lg` (Lbb), `reih_zent_b0.05_s0` (Orakel), `reih_zent_b0.05_s0.1`
(NLrb), `zykl_zent_b0.05_s0.1` (A1). Begründung: Orakel und NLrb zeigen, ob der Gewinn mit |S| trägt; A1, weil der
Beitrag der Reihung bei |S| = 50 nur knapp über der Schwelle lag und mit mehr Szenarien zur Auswahl wachsen sollte;
RLS kostet kein Orakel (1 Kern, höchstens 1 h) und hält die Spalte „gegen RLS“. Nicht wiederholt: Batch 10/20 %,
σ = 0,3 und A2, weil ihre Befunde auf |S| = 50 eindeutig waren und nicht von der Zahl der Szenarien abhängen sollten.

**Einstellungen:** wie im Hauptlauf; Batch β = 5 % = 10 Szenarien; 3.600 s Wirtsuhr. NLrb-Arme enden bei 1 % Lücke zu
z* (Hauptgröße, wie im Vergleichslauf) oder nach 12 h Wandzeit; z* der 12 Instanzen fest im Code (`Z_STERN`, aus den
C&L-Dateien `_BnC.txt`).

**Staffelung:** Höchstens 4 Instanzen gleichzeitig (`--gruppen 4`), je Instanz alle 5 Arme zusammen, damit die
verglichenen Arme dieselbe Last sehen; die nächste Instanz startet, sobald eine fertig ist. Reihenfolge nach
Standortzahl absteigend (50_40, 40_50, 30_70, 20_100; dort ist Lbb am langsamsten oder bleibt stehen). Orakel-Pool 8
je NLrb-Arm. Belegung: 4 × (5 Wirte + 3 × 8 Orakel) = 116 Prozesse, davon höchstens 96 Orakelsuchen gleichzeitig, meist
deutlich weniger. Die Poolgröße ändert nur die Wandzeit, nicht den Pfad.

**Dauer (Schätzung):** Lbb erreicht 1 % auf |S| = 200 nach 95–172 Iterationen (Baseline-Läufe 01.12.). Mit 10 frischen
Suchen je Iteration (etwa 1 min Wand bei Pool 8) und einer Erneuerung der Reihung je Durchlauf (200 Suchen, etwa
12 min) etwa 3–8 h je Instanz, also 15–25 h für alle 12. Orakelkosten zusammen grob 300–400 CPU-Stunden.

**Wiederanlauf (README-Regel 04.12.2026):** wie bei NLbb (Schritt 4b) über den Orakel-Cache. Jeder NLrb-Arm schreibt
jeden Orakelaufruf sofort mit Prüfsumme der Eingaben (Anker, θ̂_s, inneres Modell, Start) nach `orakel_cache.jsonl`.
Nach einem Abbruch rechnet `reihung.lauf alle --fortsetzen <lauf>` die unfertigen Arme von vorn, das Orakel antwortet
aus dem Cache, solange die Prüfsumme stimmt; jeder Treffer weist nach, dass der Pfad derselbe ist. Verloren geht nur
die Wirtszeit. Ausgaben des abgebrochenen Versuchs wandern nach `abgebrochen_<n>/`, `stdout.log` wird fortgeschrieben.
`lg` dokumentiert laufend (`verlauf.jsonl`), NLrb ohnehin; `cl` rechnet nach einem Abbruch von vorn (kein Orakel,
höchstens 1 h). Der Cache ist zugleich ein Satz von λ*-Labels an den Ankern von NLrb (für das Netz, Abschnitt 4.5 der
Zusammenfassung).

**Regeln (vorab):**
- **G1 auf |S| = 200:** NLrb gegen `lg`: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller (9 von 12),
  kein Einzelverhältnis > 1,25.
- **Orakel:** `reih_zent_b0.05_s0` gegen `lg`: SGM-Verhältnis ≤ 0,75.
- **A1:** `zykl_zent_b0.05_s0.1` gegen NLrb: Reihung begründet bei SGM-Verhältnis ≥ 1,10.
- Beschreibend: RLS gegen Lbb; Instanzen, auf denen Lbb über 1 % stehen bleibt (in den Baseline-Läufen
  sslp1_40_50_200, sslp2_40_50_200, sslp2_30_70_200, sslp1_50_40_200); MILPs bis 1 %; Abdeckung der Szenarien.
- Zusammen mit den 4 Testinstanzen stehen dann 16 Instanzen; eine gemeinsame Auswertung über 16 ist beschreibend, weil
  die Läufe zu verschiedenen Zeiten liefen (Verhältnisse je Lauf, MILP-Zahlen übergreifend).

**Ergebnis (06.12.2026, WS08, Lauf `20261205-130106_s200`, 05.12. 13:01 bis 06.12. 00:06 Uhr, 11,1 h, alle 60
Rückgaben 0, kein Wiederanlauf nötig; Bericht `laeufe/20261205-130106_s200/ERGEBNIS.md`):**
- **G1 knapp nicht erfüllt:** NLrb gegen `lg` SGM 0,766 (Schwelle 0,75), schneller auf 10 von 12 (≥ 9 erfüllt),
  schlechtestes Einzel 1,00 (≤ 1,25 erfüllt). Die beiden übrigen Instanzen (sslp1/2_40_50_200) erreicht in 3.600 s
  weder `lg` noch NLrb, sie gehen mit 3.600 : 3.600 als Gleichstand ein. Ohne diese beiden 0,726 (beschreibend, nicht
  vorab festgelegt). Zeit bis 2 % 0,659, bis 1,5 % 0,713: Der Vorsprung ist früh am größten.
- **Orakel erfüllt:** σ = 0 gegen `lg` 0,306, 12/12, schlechtestes Einzel 0,73; 1 % auf allen 12 Instanzen, auch dort,
  wo alle anderen Arme darüber bleiben.
- **A1: Reihung formal nicht begründet:** reihum gegen NLrb 1,0998 (Schwelle 1,10), aber auf allen 10 entschiedenen
  Instanzen langsamer (0/10, Einzel 1,00–1,21); ohne die zwei Gleichstände 1,121. MILPs bis 1 % A1/NLrb 1,069 (10).
  Wie bei |S| = 50 (1,101) trägt die Reihung etwa 10 %; sie wächst mit |S| nicht.
- **Stillstand von `lg`:** auf sslp1/2_40_50_200 bricht `lg` mit kein_cut bei 2,11/2,95 % ab, RLS endet bei 2,24/2,60 %;
  NLrb steht bei 3.600 s auf 1,16/1,44 % und fällt noch (bei 2.700 s 1,37/1,79 %). Auf sslp1_50_40_200 und
  sslp2_30_70_200 erreicht `lg` 1 % in 3.600 s nicht (1,13/1,34 %), NLrb nach 2.347/2.310 s.
- **MILPs bis 1 % gegen `lg`** (geometrisches Mittel über die 8 Instanzen, auf denen beide 1 % erreichen): NLrb 0,438,
  Orakel 0,111, A1 0,474; RLS/Lbb 1,955 (7). Das Orakel braucht auf jeder Instanz 500–780 MILPs, unabhängig von der
  Größe der Instanz.
- **Warum der Zeitgewinn kleiner ist als der MILP-Gewinn:** Die Wirtszeit liegt bei allen Armen zu 94–98 % in den
  Unterproblemen; ein MILP kostet bei NLrb im Median 0,51 s, bei `lg` 0,29 s, mit Orakel 1,05 s. Vermutlich sind
  die Lagrange-Unterprobleme bei λ nahe λ* schwerer (nicht eigens geprüft); der Master spielt keine Rolle.
- **RLS gegen Lbb:** 1,363, 0/8, sieben Einzel > 1,25; die Reihenfolge RLS < Lbb < NLrb bleibt.
- **Abdeckung ([R4]):** NLrb je LP-Phase im Median 139–193 von 200 Szenarien, längste Wartezeit 45–126 Iterationen,
  kein Szenario nie bearbeitet; Orakel 160–190, Wartezeit 28–40.
- **Vergleich mit |S| = 50:** Orakel 0,236 → 0,306, NLrb 0,53–0,59 → 0,766, A1 1,101 → 1,100. Der Gewinn von NLrb
  gegen Lbb wird mit mehr Szenarien kleiner, bleibt aber auf keiner Instanz hinter Lbb zurück.

## Hauptgröße Gesamtzeit bis zum Optimum und Abbruchregel der Wurzel (Nutzerentscheide 07.12.2026)

**Anlass:** Der Kipppunkt-Lauf (`kipppunkt/PROTOKOLL.md`, Ergebnis 07.12.) zeigt, dass B&C ab etwa 1–1,5 % Lücke am
schnellsten zum Optimum kommt und dass B&C ab dem Cut-Pool von NLrb bei gleicher Lücke 4–7× schneller ist als ab dem
von Lbb. Die Zeit bis 1 % sieht diesen Unterschied nicht. Wer ein zweistufiges Programm rechnet, will das Optimum;
die Lösungszeit ist auch bei C&L die Hauptzahl. Der beste Stand des Kipppunkt-Laufs ist aber mit Kenntnis von z*
gewählt, und NLrb endete bisher bei 1 % Lücke zu z*; beides ist in der Praxis nicht verfügbar.

**Abbruchregel der Wurzel (ohne z*):** Anstieg der unteren Schranke je Phase
ΔLB = (LB nach der Phase − LB vor der Phase) / |LB vor der Phase| · 100. Die Wurzel endet nach der ersten Phase mit
ΔLB < Schwelle; dann B&C. Nicht relativ zur verbleibenden Lücke: NLrb schließt je Phase gleichmäßig 40–50 % der
Lücke, das gibt kein Signal und bräuchte z* oder eine obere Schranke.
- **Phase = |S| bearbeitete Szenarien, für alle Verfahren gleich:** bei NLrb und Lbb τ = ⌈|S|/κ⌉ = 20 Batches, also
  die bestehende LP-Phase ([R4]); bei RLS eine Runde (eine Runde geht über alle Szenarien). So zählt die Regel bei
  jedem Verfahren dieselbe Arbeit. Die erste Phase beginnt an der Benders-LP-Schranke.
- **Schwelle aus einem vorab festen Gitter, je Verfahren gewählt:** ΔLB < 0,25 / 0,5 / 0,75 / 1 / 1,5 / 2 %, dazu
  „keine Regel“ (Ende der Wurzel). Ausdrücklich ohne 3 % (B&C wird ab etwa 3 % Lücke in 1 h meist nicht fertig).
  Alle Verfahren bekommen dasselbe Gitter. Gilt eine Schwelle erst nach dem eigenen Ende des Verfahrens, ist ihr
  Stand das Ende.

**Hauptgröße:** Gesamtzeit bis zum Optimum = Wirtszeit bis zum Abbruch der Wurzel + B&C-Zeit, **bei der besten
Schwelle des Verfahrens**: je Verfahren eine Schwelle (kleinstes SGM über alle Instanzen der Stufe), nicht je Instanz.
B&C wie im Kipppunkt-Lauf (C&L `BendersBnC` nachgebaut, Integer-L-shaped- und Benders-Cuts als Lazy Constraints,
Heuristics = 0, MIPGap 1e-4, 1 Thread, ohne Aufbau der Modelle). Nicht gelöst: feste Obergrenze Wirtszeitlimit +
B&C-Limit. SGM mit Shift 10 s wie bisher.

**Zweite Größe:** Gesamtzeit bei der festen Schwelle 1 % für alle Verfahren (frei von der Auswahl).

**Auswahl und Prüfung in zwei Stufen:** Auf denselben Instanzen gewählt und gemessen begünstigt die Auswahl jedes
Verfahren. Daher:
1. **|S| = 200 (12 Instanzen):** Schwelle je Verfahren wählen; berichten, wie stark die Gesamtzeit je Verfahren mit
   der Schwelle schwankt (alle Gitterpunkte).
2. **|S| = 50 (12 Instanzen):** mit der auf |S| = 200 gewählten Schwelle je Verfahren, vor diesem Lauf fest
   eingetragen. Diese Stufe ist die belastbare Hauptaussage.

**Diagnosegrößen:** Zeit bis 1 % (bisherige Hauptgröße), Lücke beim Abbruch, B&C-Zeit und Knoten.

**Grundlage** (NLrb σ 0,1, Lauf |S| = 200): Um 1,5 % Lücke steigt die Schranke je Phase um etwa 0,6–0,9 %; mit 1 %
bräche NLrb bei etwa 1,0–2,1 % Lücke ab, im Median um 1,5 % (bester Stand im Kipppunkt-Lauf). Auf sslp1/2_40_50_200
bräche NLrb um 2 % ab; laut Kipppunkt-Lauf ist das dort günstiger (2.289 / 3.311 s ab 2 % gegen 2.842 / 3.920 s ab
1,5 %).

**Einschränkung:** ΔLB ist relativ zu |LB| und damit nicht unabhängig von einer Verschiebung der Zielfunktion um eine
Konstante. Für SSLP (|LB| etwa 290–1.000) unkritisch; bei anderen Problemklassen vor der Übernahme prüfen.

**Umsetzung:** Die Regel beendet nur, sie ändert den Pfad nicht. Die Wirte rechnen daher ohne eingebaute Regel bis zu
ihrem eigenen Ende (Zeitlimit 3.600 s Wirtsuhr, Lbb/NLrb kein_cut; NLrb also nicht mehr bei 1 % zu z*). Die Stände an
jedem Gitterpunkt werden danach aus dem Verlauf (Phasengrenzen aus den bearbeiteten Szenarien) und den gesicherten
Master-Zeilen bestimmt, wie im Kipppunkt-Lauf; B&C ab jedem dieser Stände, gleiche Stände nur einmal. Kein Eingriff in
die Wirte. Arme und Vorab-Regeln des Laufs folgen in einem eigenen Abschnitt.

## Lauf Gesamtzeit, Stufe 1: |S| = 200 (vorab festgelegt, 07.12.2026)

**Frage:** Welche Schwelle der Abbruchregel ist je Verfahren die beste, und wie schneiden die Verfahren in der
Gesamtzeit bis zum Optimum ab, wenn keines z* kennt?

**Instanzen:** die 12 mit |S| = 200 (wie im Lauf |S| = 200 und im Kipppunkt-Lauf).

**Arme (Nutzerentscheid 07.12.):**

| Arm | Code | Wirt | Orakel |
|---|---|---|---|
| NLrb σ 0,1 | `reih_zent_b0.05_s0.1` | wie im Lauf \|S\| = 200, aber ohne Ende bei 1 % | Cache des Laufs \|S\| = 200 (gleicher Pfad bis 1 %), danach neu |
| NLrb σ 0,3 | `reih_zent_b0.05_s0.3` | wie NLrb σ 0,1 | neu |
| NRLS σ 0,1 | `nrls_s0.1` | RLS (RstrMIP, K = 10, δ = 0,5), ohne Frühabbruch; je Runde λ* für alle Szenarien der Auswahl, gestört wie bei NLrb (σ 0,1, Skala θ̂_s), zentrierte Suche Z3 um λ' | neu, mit Cache für den Wiederanlauf |
| Lbb | `lg` | wie im Kipppunkt-Lauf (bis kein_cut oder Zeit) | – |
| RLS mit Regel | `cl_regel` | RLS ohne Frühabbruch | – |
| RLS wie veröffentlicht | `cl` | RLS mit Frühabbruch (C&L `earlyTmn`) | – |

- Wirtsuhr 3.600 s, bei den Orakel-Armen ohne Orakelzeit (Wandzeit höchstens 12 h). Alle Wirte rechnen bis zu ihrem
  eigenen Ende; die Regel wird danach angelegt (Abschnitt oben, „Umsetzung“).
- Lbb mit und ohne Regel kommen aus demselben Wirtslauf (Spalte „Ende“ = ohne Regel).
- RLS wie veröffentlicht zählt nur am eigenen Ende (Frühabbruch). Bis dahin ist sein Pfad derselbe wie bei RLS mit
  Regel; seine Gitterstände werden daher nicht eigens gerechnet.
- Nicht dabei: Orakel σ 0, A1, NRLS λ̄, NLbb λ̄, NLbb σ 0,1 (für später vorgemerkt).

**Ablauf je Arm und Instanz:** Wurzel bis zum eigenen Ende, alle Master-Zeilen sichern; Stände an den Gitterpunkten
0,25 / 0,5 / 0,75 / 1 / 1,5 / 2 % (Ende der ersten Phase mit ΔLB < g, sonst Ende) und am Ende; Prüfung LP-Wert des
Stands = Schranke im Verlauf (relativ ≤ 1e-6); B&C je Stand wie im Kipppunkt-Lauf, **Limit 3.600 s**, Leiterregel
(von der kleinsten zur größten Lücke; nach dem ersten Stand am Limit zählen die Stände mit größerer Lücke als nicht
gelöst). Nicht gelöst: 3.600 + 3.600 s.

**Vorab-Regeln:**
- **G1 (Hauptregel, Form wie bisher):** NLrb σ 0,1 gegen Lbb, je an seiner besten Schwelle: SGM-Verhältnis der
  Gesamtzeit ≤ 0,75, auf mindestens 9 von 12 Instanzen schneller, kein Einzelverhältnis > 1,25. In Stufe 1 wählt der
  Lauf die Schwellen auf denselben Instanzen, auf denen er misst; das Urteil ist vorläufig, bindend ist Stufe 2.
- **G1 bei fester Schwelle 1 %** (zweite Größe, frei von der Auswahl).
- **Beschreibend:** NRLS gegen RLS mit Regel (Wirkung des Orakelvorschlags im RLS-Gerüst); NLrb gegen NRLS (Reihung und
  Batch gegen RLS-Gerüst, beide mit Orakel); σ 0,3 gegen Lbb und gegen NLrb σ 0,1 (wie viel Orakelgüte nötig ist);
  NLrb gegen RLS wie veröffentlicht; RLS und Lbb je mit Regel gegen ohne.
- Je Arm: Gesamtzeit an allen Gitterpunkten und Spanne (größtes / kleinstes SGM), Lücke beim Abbruch, Wirts- und
  B&C-Zeit, Knoten.
- **Für Stufe 2:** die gewählte Schwelle je Verfahren wird nach diesem Lauf hier eingetragen, bevor Stufe 2 startet.

**Ausführung:** `python -m gesamtzeit.lauf alle --instanzen s200` (Code `gesamtzeit/lauf.py`, B&C aus
`kipppunkt/bnc.py`) auf der WS08, weil der Orakel-Cache von NLrb σ 0,1 dort entstanden ist. Belegung: höchstens 6
Orakel-Jobs gleichzeitig mit je bis zu 8 Suchprozessen, daneben höchstens 12 Jobs ohne Orakel (zusammen etwa 60 der 64
Kerne). Wiederanlauf `alle --fortsetzen <lauf>`: Orakel-Arme rechnen aus ihrem Cache nach, fertige Stände bleiben.
Bericht `python -m gesamtzeit.lauf bericht <lauf>`. Der Ablauf auf der WS08 läuft ohne Zwischenfreigabe durch;
Claude dort darf Fehler im Ablauf nur in `gesamtzeit/lauf.py` beheben, ohne zu ändern, was gemessen wird (Regeln und
Protokoll der Korrekturen: `gesamtzeit/AUFTRAG_GESAMTZEIT.md`, `gesamtzeit/KORREKTUREN.md`).

**Pause und Belegung (Nutzerentscheid 08.12.2026):** Nach 51 von 72 fertigen Jobs wird der Lauf für einen
anderen Lauf angehalten und danach mit 10 statt 6 Orakel-Jobs gleichzeitig fortgesetzt (die CPU-Last lag bei 6
Orakel-Jobs nur bei etwa 25 %). Die bei der Pause laufenden Wurzeln rechnen von vorn, Orakel aus dem Cache; die
Belegungen stehen in `meta.json`. Einschränkung: Die Zeiten der Jobs nach der Fortsetzung entstehen unter anderer
Last als die der übrigen. Schon im ersten Teil schwanken die Zeiten bei bitgleichen Pfaden um bis zu ±30 % mit der
Last (RLS veröffentlicht gegen RLS mit Regel 1,09–1,38 bei identischem Pfad); der Bericht nennt das.

**Ergebnis Stufe 1 (09.12.2026, WS08, Lauf `gesamtzeit/laeufe/20261207-205547_gesamtzeit`, 33 h Rechenzeit):** Alle 72
Rückgaben 0, keine Korrekturen. Der eine Orakelfehler (NLrb σ 0,1 / sslp3_50_40_200, Gurobi-Status 9 in der λ*-Suche)
lief bei der unveränderten Nachrechnung durch. Orakel-Caches ohne Abweichung. Prüfungen: 250 gelöste Stände treffen z*
(größte relative Abweichung 6e-9), LP-Wert = Schranke im Verlauf (2e-11). Bericht `ERGEBNIS.md` im Laufordner.

| Verfahren | beste Schwelle | SGM Gesamtzeit (s) | gelöst | Spanne über das Gitter |
|---|---|--:|--:|--:|
| NLrb σ 0,1 | 1 % | 1.687 | 12/12 | 2,14 |
| NLrb σ 0,3 | 0,5 % | 2.388 | 11/12 | 1,82 |
| Lbb | 0,25 % | 2.412 | 9/12 | 1,99 |
| NRLS σ 0,1 | 0,75 % | 2.438 | 10/12 | 1,73 |
| RLS mit Regel | 0,25 % | 2.771 | 12/12 | 2,21 |
| RLS wie veröffentlicht | Ende | 3.668 | 11/12 | – |

- **G1 an der besten Schwelle: erfüllt (vorläufig).** NLrb / Lbb 0,701, 11 von 12 schneller, schlechtestes Einzel
  1,11 (sslp3_50_40_200, Lbb dort 1.165 s). Bindend ist Stufe 2.
- **G1 bei fester Schwelle 1 %: nicht erfüllt** allein wegen des Einzelkriteriums: 0,522, 11 / 1, aber
  sslp3_50_40_200 1,76 (Lbb 733 s gegen NLrb 1.297 s). Lbb löst bei 1 % nur 6 von 12.
- Beschreibend: NLrb gegen RLS wie veröffentlicht 0,461 (12 / 0), gegen RLS mit Regel 0,610 (11 / 1), gegen NRLS
  0,693 (8 / 4). NRLS gegen RLS mit Regel 0,880 (7 / 5). **σ 0,3 gegen Lbb 0,990 (4 / 7), gegen NLrb σ 0,1 1,41
  (1 / 11):** Mit einem Vorschlag der Güte σ 0,3 ist der Vorsprung vor Lbb weg. Regel gegen ohne Regel: RLS 0,756
  (größtenteils Lasteffekt, siehe unten), Lbb 0,813.
- **Lbb und die Leiterregel:** Auf 3 Instanzen ist Lbb bei 0,25 % ungelöst. Auf sslp2_40_50 und sslp2_30_70 erreicht
  schon der Stand am Ende (kleinste Lücke) das Limit, die übrigen Stände sind übersprungen; auf sslp1_40_50 erreicht
  der Stand bei 0,25 % (2,37 % Lücke) das Limit. Empfindlichkeit, für Lbb am günstigsten: Lbb je Instanz mit seinem
  besten Stand (mit Kenntnis der Ergebnisse) gegen NLrb bei 1 % ergibt 0,833 (10 / 2).
- **Last (Einschränkung, nicht vorab geregelt):** Wirtspfade und B&C sind zwischen Läufen bitgleich, die Zeiten
  schwanken mit der Last. Gegen den Kipppunkt-Lauf (gleiche Pfade, gleicher Rechner) lief Lbb hier mit Faktor 0,75
  (0,70–0,79), RLS mit Regel 0,78, NLrb σ 0,1 1,02 (0,75–1,22; die Jobs nach der Fortsetzung mit 10 Orakel-Jobs am
  langsamsten). RLS wie veröffentlicht brauchte für denselben Pfad 9–38 % länger als RLS mit Regel. Teilt man jede
  gelöste Gesamtzeit durch den Faktor ihres Jobs, wird G1 0,552 (12 / 0, schlechtestes Einzel 0,88) und NLrb gegen
  RLS mit Regel 0,471. Die gemessenen Zahlen benachteiligen NLrb also eher.
- **Abbruchregel bei RLS und NRLS:** Der Anstieg je Runde springt (RLS: Runde 1 bringt 0,6–5,7 %, Runde 2 etwa 17 %).
  Ab 1,5 % bricht RLS deshalb nach Runde 1 ab (Median 34,6 % Lücke), NRLS bei 0,5 % schon mit 2,7 % Lücke gegenüber
  0,5 % bei 0,25 %. Bei Lbb und NLrb fällt der Anstieg je Phase gleichmäßig. Die Wahl je Verfahren fängt das ab (RLS
  wählt 0,25 %), die Regel passt aber zu RLS schlechter.
- Gegen den Kipppunkt-Lauf (Stand mit Kenntnis von z*): NLrb 1.547 s am besten Stand dort, hier mit der Regel ohne z*
  1.687 s (andere Last).

**Für Stufe 2 festgelegte Schwellen (nach der Vorab-Regel: kleinstes SGM je Verfahren):** NLrb σ 0,1: 1 %;
NLrb σ 0,3: 0,5 %; NRLS σ 0,1: 0,75 %; Lbb: 0,25 %; RLS mit Regel: 0,25 %; RLS wie veröffentlicht: Ende.

**Festlegung des Nutzers (09.12.2026): KP* = 0,25 % ist für Lbb und RLS optimal** (KP* = Schwelle der Abbruchregel mit
dem kleinsten SGM der Gesamtzeit). Sie gilt für Stufe 2 und die weiteren Vergleiche. 0,25 % ist der kleinste
Gitterpunkt; kleinere Schwellen wurden nicht gemessen.

## Lauf Gesamtzeit, Stufe 2: |S| = 50 (vorab festgelegt, 09.12.2026)

**Frage:** Hält der Vorsprung von NLrb vor Lbb mit den in Stufe 1 festgelegten Schwellen auf anderen Instanzen? Das ist
die bindende Aussage zur Gesamtzeit bis zum Optimum.

**Instanzen:** die 12 mit |S| = 50 (sslp1/2/3 mit 50_40, 40_50, 30_70, 20_100). z* aus den C&L-Dateien `_BnC.txt`
(fest im Code, `gesamtzeit/lauf.py`, `Z50`). Einschränkung: 4 davon (sslp1_20_100, sslp2_30_70, sslp3_40_50,
sslp1_50_40) waren die Testinstanzen der Kalibrierung von NLrb (β, σ); die übrigen 8 sind für NLrb frisch.

**Arme (Nutzerentscheid 09.12.): drei Wirtsläufe je Instanz, sechs Verfahren**

| Verfahren | Wirtslauf | Stand |
|---|---|---|
| NLrb σ 0,1 | `reih_zent_b0.05_s0.1`, Orakel frisch | KP* = 1 % |
| Lbb mit Regel | `lg` | KP* = 0,25 % |
| Lbb ohne Regel | derselbe | Ende (kein_cut oder Zeit) |
| RLS mit Regel | `cl_regel` (RLS ohne Frühabbruch) | KP* = 0,25 % |
| RLS ohne Regel | derselbe | Ende |
| RLS wie veröffentlicht | derselbe | Runde des C&L-Frühabbruchs (sonst Ende) |

- **RLS wie veröffentlicht wird aus dem Pfad von RLS mit Regel abgeleitet, nicht eigens gerechnet.** In Stufe 1 waren
  die Pfade beider Arme bis zur letzten Runde bitgleich; der Frühabbruch, auf dem Verlauf von `cl_regel` nachgerechnet
  (Prüfung nach jeder Runde wie im Code), trifft auf allen 4 Frühabbrüchen Runde und Zeilenzahl des eigenen Arms. Ein
  eigener Job hätte nur Lastrauschen zugefügt (Stufe 1: 9–38 % längere Zeiten für denselben Pfad).
- KP* aus Stufe 1 (Abschnitt oben): NLrb 1 %, Lbb und RLS 0,25 %.
- Nicht dabei: NLrb σ 0,3, NRLS, die zweite Größe (feste Schwelle 1 % für alle).

**Ablauf** wie in Stufe 1: Wirt bis zum eigenen Ende (3.600 s Wirtsuhr, NLrb ohne Orakelzeit, Wandzeit höchstens
12 h), Stände nur an den festen Schwellen und am Ende, Prüfung LP-Wert = Schranke, B&C wie im Kipppunkt-Lauf mit Limit
3.600 s, Leiterregel; nicht gelöst = 7.200 s. NLrb mit 4 Suchprozessen je Job (die Ergebnisse der Suchen hängen davon
nicht ab).

**Last (Lehre aus Stufe 1):** Alle 36 Jobs starten gleichzeitig, instanzweise verschränkt, sodass alle Arme anfangs
dieselbe Last sehen. Eine Lastprobe (feste Rechenarbeit auf einem Kern) läuft alle 5 min; der Bericht nennt je Job den
Lastfaktor und G1 lastbereinigt als Empfindlichkeit (nicht bindend).

**Vorab-Regel G1 (bindend):** NLrb σ 0,1 (1 %) gegen Lbb mit Regel (0,25 %): SGM-Verhältnis der Gesamtzeit ≤ 0,75,
auf mindestens 9 von 12 Instanzen schneller, kein Einzelverhältnis (t_a + 10) / (t_b + 10) > 1,25. Sonst nicht
erfüllt.

**Beschreibend:** NLrb gegen RLS mit Regel, RLS wie veröffentlicht, Lbb ohne Regel und RLS ohne Regel; je Lbb und
RLS mit gegen ohne Regel; RLS mit Regel gegen wie veröffentlicht. Dazu Lücke beim Abbruch, Wirts- und B&C-Zeit.

**Ausführung:** `python -m gesamtzeit.lauf alle --stufe 2` auf der WS08 (Auftrag `gesamtzeit/AUFTRAG_STUFE2.md`),
Bericht `python -m gesamtzeit.lauf bericht <lauf>`.

**Ergebnis Stufe 2 (10.12.2026, WS08, Lauf `gesamtzeit/laeufe/20261209-130727_stufe2`, etwa 9 h):** Alle 36 Rückgaben
0, keine Korrekturen; 71 gelöste Stände treffen z* (größte relative Abweichung 1e-8), Orakel-Caches ohne Abweichung.
Last gleich verteilt (Lastfaktoren 0,98–1,06).

| Verfahren | SGM Gesamtzeit (s) | gelöst | Lücke beim Abbruch (Median) |
|---|--:|--:|--:|
| NLrb σ 0,1 (1 %) | 362 | 12/12 | 1,72 % |
| Lbb mit Regel (0,25 %) | 571 | 12/12 | 0,80 % |
| RLS mit Regel (0,25 %) | 806 | 12/12 | 1,02 % |
| Lbb ohne Regel | 924 | 12/12 | 0,39 % |
| RLS wie veröffentlicht | 1.036 | 12/12 | 0,53 % |
| RLS ohne Regel | 1.904 | 12/12 | 0,22 % |

- **G1 (bindend): erfüllt.** NLrb / Lbb 0,641, 12 von 12 schneller, schlechtestes Einzel 0,95 (sslp3_50_40_50);
  lastbereinigt 0,664. Beschreibend: auf den 8 für NLrb frischen Instanzen etwa 0,63, auf den 4 Kalibrierinstanzen
  etwa 0,65; am knappsten auf 20_100 (etwa 0,86).
- Beschreibend: NLrb gegen RLS mit Regel 0,456, gegen RLS wie veröffentlicht 0,356 (je 12 / 0). Regel gegen ohne:
  Lbb 0,622 (11 / 1, sslp2_40_50 1,46), RLS 0,426 (12 / 0); RLS mit Regel gegen veröffentlicht 0,780 (12 / 0).
- Einschränkung: NLrb σ 0,1 nutzt das gestörte Orakel; die Aussage gilt für einen Vorschlag dieser Güte, nicht für
  ein Netz (Stufe 1: mit σ 0,3 kein Vorsprung vor Lbb).

## Lauf Gesamtzeit, Stufe 3: Online-Test Ridge, |S| = 50 (vorab festgelegt, 10.12.2026)

**Frage:** Hält der Vorsprung von NLrb vor Lbb, wenn das Zentrum der Suche nicht vom Orakel kommt, sondern aus einem
gelernten Modell (Ridge, `netz_sslp/RIDGE_PLAN.md` Schritt 5), dessen Zeit auf der Wirtsuhr zählt?

**Modelle:** Ridge quadratisch, Ziel λ_c, Merkmale Kern A–D plus E7 (K7) bzw. plus E3 und E7 (K37), einmal auf allen
12 gen-Instanzen angepasst, α per 3-fold über die 12 (`netz_sslp/ridge_online.py`). Keine Testinstanz war im Training.
Zwei Datenquellen, **nicht gemischt** (Nutzerentscheid 10.12.: methodisch unsauber):
- **NLrb-Daten** (RIDGE_PLAN 1b): Zustände aus NLrb σ 0,1 auf gen101–112 (`netz_sslp/nlrb_daten`, WS08, fertig etwa
  0 Uhr), alle Zustände ohne Vorauswahl, Labels λ_c und E3/E7 in der Nacht (`netz_sslp/nlrb_labels.py`) → NLrb-K7,
  NLrb-K37. Das ist die Datenquelle, die zum Einsatz passt (NLrb-Anker, NLrb-Verlauf, NLrb-Master).
- **RLS-Daten** (Schritt 1, `daten_v2`): RLS-K7 (`ridge_online/20261210-163613_k7`), RLS-K37 (`…/20261210-163108_k37`).
Merkmale online wie beim Mitschreiben der NLrb-Daten; E3/E7 online gleich den Trainingsmerkmalen (Prüfung 1e-7).

**Arme (Nutzerentscheid 10.12.), Hauptlauf:** fünf Wirtsläufe je Instanz, 60 Jobs.

| Verfahren | Wirtslauf | Stand |
|---|---|---|
| NLrb-Ridge NLrb-K7 (**bindend**) | `reih_zent_b0.05_ridge_nlrb_k7`: NLrb wie σ 0,1, Vorschlag NLrb-K7 | KP* = 1 % |
| NLrb-Ridge NLrb-K37 (beschreibend: lohnt E3?) | `reih_zent_b0.05_ridge_nlrb_k37` | KP* = 1 % |
| NLrb-Ridge RLS-K7 (beschreibend: lohnt die NLrb-Datenquelle?) | `reih_zent_b0.05_ridge_rls_k7` | KP* = 1 % |
| Lbb mit / ohne Regel | `lg` | 0,25 % / Ende |
| RLS mit / ohne Regel, wie veröffentlicht | `cl_regel` | 0,25 % / Ende / Frühabbruch |

- Warum K7 bindend: Im Rauchtest (sslp3_50_40_50, 120 s, RLS-Modelle) kostete der Vorschlag mit E3 31 % der
  Wirtszeit (E3 = 2m LPs je Vorschlag, 65 ms bei m = 50), ohne E3 1,4 %. Offline brachte E3 nur +0,5 % ΣG (B5,
  Intervall über 0 hinweg). Der Arm mit E3 zeigt, ob E3 online seine Kosten trägt.
- Vorschläge wie das Orakel in NLrb σ 0,1: alle Szenarien einmal je Durchlauf, sonst je Batch frisch; kein Orakel,
  keine Störung. Die Zeit des Vorschlags zählt auf der Wirtsuhr (`KonfigR.vorschlag_uhr`).

**Ausweichlauf (Nutzerentscheid 10.12.):** Ist der Datenlauf um 08:00 nicht fertig oder scheitert der Label- oder
Modellschritt (auch nur teilweise, etwa nur K37), rechnet Stufe 3 ohne NLrb-Arme: RLS-K7 (bindend), RLS-K37
(beschreibend), Lbb, RLS, 48 Jobs. Keine Mischformen. Der Bericht nennt oben „Ausweichlauf ohne NLrb-Trainingsdaten“
und den Grund; Laufordner `…_stufe3_ridge_rls`.

**Ablauf** wie Stufe 2 (Wirt bis zum eigenen Ende, 3.600 s Wirtsuhr, B&C-Limit 3.600 s, Leiterregel, nicht gelöst =
7.200 s); alle Jobs zugleich (WS08: 64 physische Kerne), Lastprobe alle 5 min. Lbb und RLS werden neu gerechnet
(gleiche Last wie die Ridge-Arme, Lehre aus Stufe 1). Bricht Stufe 3 ab oder hat ein Job Rückgabe ≠ 0: einmal
`--fortsetzen`.

**Vorab-Regeln (bindend, `RIDGE_PLAN.md` Schritt 5):** der bindende Ridge-Arm (1 %) gegen Lbb mit Regel (0,25 %):
- **G1:** SGM-Verhältnis ≤ 0,75, auf mindestens 9 von 12 Instanzen schneller, kein Einzel > 1,25;
- **Schaden:** SGM-Verhältnis > 1,00.

**Beschreibend:** die weiteren Ridge-Arme gegen Lbb und gegen den bindenden Arm; der bindende Arm gegen RLS mit
Regel, RLS wie veröffentlicht, Lbb und RLS ohne Regel; Anteil des Vorschlags an der Wirtszeit. Bezug auf Stufe 2
(anderer Lauf, nur beschreibend): bindender Arm gegen NLrb-Orakel σ 0,1, dazu Lbb Stufe 3 gegen Stufe 2 als Maß für
das Rauschen zwischen Läufen.

**Ausführung:** Nachtkette `gesamtzeit/kette_stufe3.py` auf der WS08 (Auftrag `gesamtzeit/AUFTRAG_STUFE3.md`): Warten
auf den Datenlauf, `git pull`, Labels, Modelle, Stufe 3 (`gesamtzeit.lauf alle --stufe 3 --ridge …`), Bericht,
lokaler Commit. Stand in `gesamtzeit/laeufe/STAND_STUFE3.md`.

**Ergebnis Stufe 3 (11.12.2026, WS08, Nachtkette `kette_20261210-190747`, Lauf
`gesamtzeit/laeufe/20261210-211649_stufe3_ridge`, Hauptlauf):** Labels 1,97 h (22.797 Zustände, 0 Fehler), Modelle
NLrb-K7 / NLrb-K37 (α 10.000, σ zu λ_c 0,345 / 0,343), Stufe 3 2,0 h, 60/60 Rückgaben 0; 85 gelöste Stände treffen
z* (1,4e-8). Last gleich verteilt (Lastfaktoren 1,02–1,06).

| Verfahren | SGM Gesamtzeit (s) | gelöst | Lücke beim Abbruch (Median) | Wirt / B&C (s, Median) |
|---|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K7 (1 %) | 1.099 | 10/12 | 1,65 % | 272 / 524 |
| NLrb-Ridge NLrb-K37 (1 %) | 895 | 11/12 | 1,56 % | 346 / 314 |
| NLrb-Ridge RLS-K7 (1 %) | 2.466 | 5/12 | 2,10 % | 205 / 368 |
| Lbb mit Regel (0,25 %) | 726 | 12/12 | 0,80 % | 667 / 34 |
| RLS mit Regel (0,25 %) | 1.010 | 12/12 | 1,02 % | 1.114 / 45 |

- **G1 (bindend): nicht erfüllt; Schaden (bindend): ja.** NLrb-K7 / Lbb 1,507, 5 / 7, schlechtestes Einzel 6,06
  (lastbereinigt 1,566).
- Beschreibend: NLrb-K37 / Lbb 1,230; NLrb-K7 / NLrb-K37 1,225 (E3 trägt online trotz 19 % Vorschlagszeit);
  NLrb-K7 / RLS-K7 0,448 (die NLrb-Datenquelle zählt stark); NLrb-K7 gegen RLS wie veröffentlicht 0,860.
- **Ursache ist der B&C, nicht die Schranke** (Nachrechnung Mac, Mediane über 12 Instanzen): Bis 2 % Lücke braucht
  NLrb-Ridge so lange wie NLrb-Orakel σ 0,1 (213 gegen 212 s Wirtsuhr), bis 1 % 420 gegen 349 s, Lbb 517 s. Am Stand
  der 1-%-Regel sind Lücke (1,65 gegen 1,72 %) und Masterzeilen (1.027 gegen 983) fast gleich wie beim Orakel, der
  B&C braucht aber 526 gegen 61 s (Knoten 4.400 gegen 1.600). Die Cuts um das Ridge-Zentrum heben das LP gleich gut,
  helfen dem B&C aber deutlich weniger. Dazu trennt NLrb-Ridge 6,4 Szenarien je Iteration (Orakel 3,4), findet also
  seltener einen Cut, und endet fast nie mit kein_cut (Wirt bis 3.600 s).
- Lbb Stufe 3 / Stufe 2: 1,268 (0 / 12), die WS08 rechnete mit 60 Jobs langsamer als in Stufe 2; Vergleiche nur
  innerhalb eines Laufs.

## Stufe 3, Nachrechnung des B&C an weiteren Ständen (beschreibend, vorbereitet 11.12.2026)

**Frage:** Wie lange bräuchte der B&C an späteren Ständen derselben Wirtsläufe der Ridge-Arme, und stützen die
Ridge-Cuts den B&C bei gleicher Lücke schlechter als Lbb-Cuts?

**Verfahren** (`gesamtzeit/nachbnc.py`): kein neuer Wirtslauf, die Master-Zeilen (`cuts.npz`) und Verläufe von
`gesamtzeit/laeufe/20261210-211649_stufe3_ridge` werden gelesen. Je Wirtslauf (drei Ridge-Arme und Lbb, 48 Jobs)
B&C an
- den Ständen der Abbruchregel mit KP 0,25 / 0,5 / 0,75 / 1 / 1,5 / 2 % und am Ende (umsetzbar, ohne z*);
- dem ersten Stand mit Lücke zu z* ≤ 1 / 0,5 / 0,25 % (nur Diagnose).

B&C wie im Lauf (1 Thread, Limit 3.600 s, LP-Prüfung, Leiterregel), alle Jobs zugleich, Lastprobe. Gesamtzeit =
Wirtszeit aus dem Lauf + B&C-Zeit dieses Laufs; Lbb mit Regel (0,25 %) wird im selben Lauf mitgerechnet.

**Alles beschreibend:** Der beste Stand wird nachträglich auf denselben Instanzen gewählt; eine neue Vorab-Regel
bräuchte frische Instanzen oder einen neuen Lauf. Ausführung auf der WS08: `gesamtzeit/AUFTRAG_STUFE3_NACH.md`;
Voraussetzung: die `cuts.npz` von Stufe 3 liegen dort noch.

**Nicht ausgeführt (11.12.2026):** Die WS08 hatte die 48 `cuts.npz` nach dem Push gelöscht, wie es
`gesamtzeit/AUFTRAG_STUFE3.md` vorsah; Phase 0 fand 0 statt 48 und hielt an. Ersatz ist Stufe 3b (unten).
`gesamtzeit/nachbnc.py` bleibt als Werkzeug für Läufe, deren `cuts.npz` noch da sind. Künftige Aufträge löschen
`cuts.npz` nicht mehr; das tut nur der Nutzer.

## Lauf Gesamtzeit, Stufe 3b: Wiederholung mit allen Ständen, |S| = 50 (vorab festgelegt, 11.12.2026)

**Anlass:** Stufe 3 ergab Schaden (NLrb-K7 / Lbb 1,507). Die Schranke war nicht die Ursache, sondern der B&C am
Stand der 1-%-Regel (9× länger als beim Orakel σ 0,1 bei gleicher Lücke und Zeilenzahl). Bis zum 1-%-Stand trennen
Ridge und Orakel gleich: Cut-Quote 1,00 gegen 0,99, alle 50 Szenarien mit Cuts, höchstens 8–10 Cuts je Szenario.
Die Verletzung je Cut am Masterpunkt ist bei Ridge sogar größer (Median 20,1 gegen 16,6). **Vermutung:** Die Cuts um
das Ridge-Zentrum sind am gebrochenen Masterpunkt steil, an den ganzzahligen Punkten um x* aber locker. Nachrechnen
ging nicht mehr, weil die `cuts.npz` von Stufe 3 gelöscht waren.

**Arme** (48 Jobs, alle zugleich, `gesamtzeit.lauf alle --stufe 4`, Nutzerentscheid 11.12.):
- **NLrb-Ridge NLrb-K37** (Kern A–D + E3 + E7, `netz_sslp/ridge_online/20261210-190747_nlrb_k37`), **bindend**.
  Gewählt nach Stufe 3 (K7 / K37 1,225); da der Lauf neu ist, ist die Regel vorab gesetzt.
- NLrb-Ridge NLrb-K7 (`…_nlrb_k7`), beschreibend.
- Lbb und RLS wie in Stufe 2 und 3.
- Ohne RLS-K7 (Stufe 3: 3,364) und ohne Orakelarm (Lbb ist die Referenz; weniger Last als mit 60 Jobs).

Wirte, Wirtsuhr, B&C (1 Thread, Limit 3.600 s, Leiterregel), Lastprobe und Phasen wie in Stufe 3.

**Vorab-Regeln (bindend, wie Stufe 3):** NLrb-K37 mit KP 1 % gegen Lbb mit KP* 0,25 %.
- **G1:** SGM-Verhältnis ≤ 0,75, auf mindestens 9 von 12 Instanzen schneller, kein Einzelverhältnis über 1,25.
- **Schaden:** SGM-Verhältnis > 1,00.

**Neu, alles beschreibend:**
1. **B&C an allen Ständen:**
   - die Stände der Abbruchregel mit KP 0,25 / 0,5 / 0,75 / 1 / 1,5 / 2 % und am Ende;
   - die Lücken-Stände „L1“, „L0.5“, „L0.25“ (erster Stand mit Lücke zu z* ≤ g, nur Diagnose);
   - bei RLS zusätzlich „frueh“.
   Damit sieht man, welche Schwelle für Ridge die beste wäre. Gewählt wird sie nachträglich, also nur beschreibend.
   Eine Schwelle für Ridge bräuchte einen eigenen Lauf.
2. **Diagnose „Stütze am Optimum“** (`gesamtzeit/lauf.py`, `stuetze`), an jedem Stand, auch an übersprungenen. Die
   Masterschranke M(y) der Cuts des Stands wird an ganzzahligen Punkten ausgewertet, ohne LP:
   - die Lücke bei x*;
   - der Anteil der Nachbarn von x* (eine Anlage auf oder zu, ein Tausch) mit M(y) < z*;
   - ihr Median-Abstand zu z*.
   x* je Instanz steht in `gesamtzeit/x_stern_s50.json`. Es ist in Stufe 3 für alle Arme und gelösten Stände gleich;
   der Lauf prüft das erneut (`x_gleich`). **Die Vermutung gilt als gestützt**, wenn NLrb-K37 an den Lücken-Ständen
   L1 und L0.5 im Median eine größere Lücke bei x* oder mehr nicht abschneidbare Nachbarn hat als Lbb. Hält sie,
   wäre das nächste Trainingsziel der Mastergewinn an ganzzahligen Punkten statt im LP.
3. **Bezug Stufe 3:** dieselben Arme in beiden Läufen; das schätzt das Rauschen zwischen den Läufen.

**Rauchtests (Mac, 11.12.):**
- sslp1_40_50_50 mit allen vier Armen, 300 s: 4/4 mit Rückgabe 0; Diagnose auch an übersprungenen Ständen.
- sslp3_50_40_50 mit K37 und Lbb, 300 s, B&C-Limit 120 s:
  - alle 12 Stände gelöst, alle Lücken-Stände erreicht;
  - B&C-Lösung = x* auf 12 von 12;
  - LP-Prüfung 5e-16.
- Fortsetzen und `nachbnc` auf den gemeinsamen Funktionen geprüft.
- Die Berichte von Stufe 2 und 3 bleiben mit dem neuen Code unverändert.

**Dauer auf der WS08:** geschätzt 2,5–3,5 h. Der Wirt läuft 3.600 s. Danach kommt der B&C an bis zu 10 Ständen je
Job, von der kleinsten Lücke an; nach dem ersten Limit bricht er ab. Ausführung: `gesamtzeit/AUFTRAG_STUFE3B.md`.

### Ergebnis Stufe 3b (WS08, 11.12.2026, `gesamtzeit/laeufe/20261211-151741_stufe3b`)

**Lauf:** 48/48 Jobs mit Rückgabe 0, 3,2 h, keine Korrekturen. Die Lastfaktoren liegen zwischen 1,00 und 1,02, also
gleich verteilt. Prüfungen:
- B&C-Optimum gegen z*: Abweichung ≤ 2,2e-8;
- LP gegen Verlauf: Abweichung ≤ 9,5e-13;
- B&C-Lösung = x* auf 300 von 300 gelösten Ständen.

| Verfahren | SGM (s) | gelöst | Lücke beim Abbruch | Wirt (s) | B&C (s) |
|---|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K37 (1 %, bindend) | 922 | 11/12 | 1,56 % | 280 | 402 |
| NLrb-Ridge NLrb-K7 (1 %) | 1.178 | 10/12 | 1,65 % | 209 | 934 |
| Lbb mit Regel (0,25 %) | 664 | 12/12 | 0,80 % | 577 | 37 |
| RLS mit Regel (0,25 %) | 930 | 12/12 | 1,02 % | 1.028 | 50 |

Lücke, Wirt und B&C sind Mediane; beim B&C nur über die gelösten Instanzen.

**Urteile (vorab festgelegt):**
- **G1 nicht erfüllt.**
- **Schaden:** NLrb-K37 / Lbb 1,383; 7 Instanzen schneller, 5 langsamer; schlechtestes Einzelverhältnis 6,02;
  lastbereinigt 1,384.

Gegen Stufe 3 (beschreibend):
- K37 1,030 und K7 1,070, beide wie in Stufe 3;
- Lbb 0,916, mit 48 statt 60 Jobs etwas schneller als in Stufe 3.

Hinweis: K37 / K7 ist hier 0,785, in Stufe 3 war es 1 / 1,225 = 0,816.

**Alle Stände (beschreibend, Schwelle nachträglich gewählt):**

| NLrb-Ridge / Lbb mit Regel | KP 0,25 % | KP 0,5 % | KP 1 % |
|---|--:|--:|--:|
| K37 | 1,007 | 0,980 | 1,383 |
| K7 | 0,910 | 0,971 | 1,762 |

- Mit kleiner Schwelle ist NLrb-Ridge also gleichauf mit Lbb. Zum Beispiel K37 bei KP 0,25 %: Lücke 0,78 % gegen
  0,80 %, Wirt 583 gegen 577 s, B&C 51 gegen 37 s (Mediane).
- Ohne die Vorschlagszeit wäre K37 bei KP 0,25 % etwa 0,84 (10 Instanzen schneller, 2 langsamer). Das ist eine grobe
  Schätzung: Wirtszeit × (1 − Anteil des Vorschlags); E3 kostet 19 % der Wirtszeit.

**B&C bei gleicher Lücke zu z*** (Median über die Instanzen, die die Lücke erreichen):

| Arm | ≤ 1 % | ≤ 0,5 % | ≤ 0,25 % |
|---|--:|--:|--:|
| K37 | 104 s | 9 s | 3 s |
| Lbb | 52 s | 9 s | 3 s |
| RLS | 27 s | 11 s | 3 s |

**Vergleich mit dem Orakel (andere Läufe, beschreibend):** An der Lücke, an der NLrb-Orakel σ 0,1 in Stufe 2
abbrach (Median 1,72 %), braucht der B&C mit Orakel-Cuts 46 s (SGM). Aus den Ständen dieses Laufs interpoliert
(log-linear) brauchen bei derselben Lücke:
- K37 259 s (10 der 12 Instanzen haben einen Stand jenseits dieser Lücke);
- Lbb 276 s;
- RLS 84 s.

**Diagnose Stütze am Optimum:** Das vorab gesetzte Kriterium ist formal erfüllt. Im Median gilt:
- bei L1: Lücke bei x* 0,67 gegen 0,75 % (K37 gegen Lbb), nicht abschneidbare Nachbarn 0,28 gegen 0,23;
- bei L0.5: Lücke bei x* 0,39 gegen 0,30 %, nicht abschneidbare Nachbarn 0,05 gegen 0,04.

Gepaart je Instanz ist der Unterschied aber klein:
- L1: +0,03 Prozentpunkte Lücke bei x*, +0,06 beim Anteil offener Nachbarn, B&C-Faktor 1,92 (9 Instanzen);
- L0.5: +0,05, +0,01, B&C-Faktor 1,09 (6 Instanzen).

Die Ridge-Cuts stützen den B&C an ganzzahligen Punkten also nur etwas schlechter als die Lbb-Cuts.

**Einordnung (Claude, Mac, 12.12.2026):**
- Die Vermutung aus Stufe 3 („Ridge-Cuts stützen den B&C schlechter“) ist zu eng. **Ridge-Cuts verhalten sich im
  B&C fast wie Lbb-Cuts. Besonders sind die Orakel-Cuts (λ* mit σ 0,1):** Bei gleicher Lücke braucht der B&C mit
  ihnen etwa 6× weniger Zeit als mit Lbb-Cuts.
- Die Schwelle KP* = 1 % für NLrb wurde mit Orakel-Cuts gewählt; nur mit ihnen ist ein Abbruch bei 1,5–2 % Lücke
  billig. Mit Ridge-Cuts gilt dieselbe Lage wie bei Lbb: Erst eine kleine Schwelle (0,25–0,5 %) macht den B&C billig,
  und dann ist NLrb-Ridge gleichauf mit Lbb.
- Das passt zu Stufe 1 der Gesamtzeit: NLrb σ 0,3 / Lbb 0,990. Das Ridge-Modell liegt bei σ 0,34 zu λ* (slog-Maß,
  NLrb-Daten), also im Bereich von σ 0,3. **Der Engpass ist die Güte des Vorschlags, nicht die Abbruchregel oder die
  Merkmale.** Für einen Vorsprung braucht es etwa σ 0,1, also die Güte des Orakels.
- Was sich ohne bessere Vorschläge holen ließe, ist beschreibend und klein: Schwelle 0,25–0,5 % für NLrb-Ridge und
  ein billigeres E3 (geschätzt etwa 0,84). G1 (0,75) würde das nicht erreichen.

## Einheitliche Abbruchregel KP 0,5 % (Nutzerentscheid 12.12.2026, vorläufig)

**Entscheid:** Ab sofort gilt für alle Verfahren (NLrb in jeder Form, Lbb, RLS) dieselbe Abbruchregel der Wurzel:
Abbruch nach der ersten Phase mit ΔLB < **0,5 %** von |LB vor der Phase|, danach B&C. Sie ersetzt die je Verfahren
gewählten Schwellen (NLrb 1 %, Lbb/RLS KP* 0,25 %). Lbb und RLS werden zusätzlich wie veröffentlicht verglichen
(RLS mit dem C&L-Frühabbruch, Lbb bis kein Cut). Die Regel gilt **vorerst**: Ein Abbruchkriterium aus der
Unsicherheit (UQ) des späteren Netzes ist vorgemerkt.

**Grund:** Der richtige Abbruchzeitpunkt hängt davon ab, wie gut die Cuts den B&C stützen; bei gleicher Lücke
brauchen Orakel-Cuts etwa 6× weniger B&C als Lbb- oder Ridge-Cuts (Stufe 3b). Die NLrb-Schwelle 1 % passte deshalb
nur zum Orakel und war auf denselben Instanzen gewählt.

**Offline-Vergleich (Claude, Mac, beschreibend, B&C-Zeit log-linear zwischen gerechneten Ständen geschätzt; Stufe 1
`20261207-205547_gesamtzeit`, Stufe 3b `20261211-151741_stufe3b`).** Verhältnis zu Lbb mit KP 0,25 %:

| Regel (für alle gleich) | NLrb Orakel σ 0,1 (S1) | NLrb σ 0,3 (S1) | NLrb-K37 (S3b) | NLrb-K7 (S3b) | Lbb selbst (S1 / S3b) |
|---|--:|--:|--:|--:|--:|
| KP 0,25 % | 1,09 | 1,11 | 1,01 | 0,91 | 1,00 / 1,00 |
| **KP 0,5 %** | **0,87** | **1,05** | **0,98** | **0,97** | 1,07 / 1,14 |
| KP 1 % | 0,75 | 1,14 | 1,32 | 1,60 | 1,16 / 1,70 |
| C&L (Anstieg über 5 Phasen < ρ · Gesamtanstieg, bestes ρ 5 %) | 1,30 | 1,24 | 1,14 | 1,05 | 1,03 / 1,02 |
| Grenzertrag je s < α · erste Phase (α 1 %) | 0,84 | 1,01 | 0,95 | 0,95 | 1,04 / 1,13 |
| B&C-Probe nach jeder Phase (bestes Budget) | 1,08 | 1,39 | 1,64 | 1,56 | 1,21 / 1,33 |
| Vorhersage ĥ des nächsten Batches (beste Schwelle je Arm) | 0,78 (2 %) | 1,06 (0,5 %) | 1,00 (0,5 %) | 0,92 (0,05 %) | – |

KP 0,5 % liegt für jedes Verfahren nahe an seinem Bestwert, auf beiden Instanzgrößen, mit einem Parameter. C&L
bricht zu spät ab, die Probe scheitert an ihren Kosten, die Vorhersage-Regel braucht je Vorschlagsgüte eine andere
Schwelle (ĥ ist in 58–80 % der Iterationen 0; Rangkorrelation zum tatsächlichen Anstieg 0,94 beim Orakel, 0,25–0,28
bei Ridge). Preis: Unter einer gemeinsamen Regel schrumpft der Vorsprung des Orakels gegen Lbb in Stufe 1 von 0,65
(eigene Schwelle) auf 0,87. Zeiten zwischen Stufe 1 und 3b sind nicht direkt vergleichbar (|S|, Uhr, Last); belastbar
sind nur Rangfolgen und Verhältnisse innerhalb eines Laufs. Skripte nur im Scratchpad.

## Freigabelauf Netzverfahren 1–3 (gen-Instanzen, vorab festgelegt 13.12.2026)

**Anlass:** Schritt 0 (`netz_sslp/NETZ13_LUECKEN.md`) zeigt, dass Maße einer einzelnen Separation (q, ΣG) die
Online-Rangfolge nicht vorhersagen: K37 ist dort gleichauf mit dem Orakel σ 0,1, online aber nicht. Der Nutzer hat
deshalb entschieden (13.12.), die Netze **online** freizugeben, auf den 12 gen-Instanzen mit Faltungsmodellen, unter
KP 0,5 %, mit Gesamtzeit bis zum Optimum.

**Netze** (Code `netz_sslp/netz13*.py`, Verfahren im Kopf von `netz_sslp/netz13.py`):
1. bipartites GNN über Anlagen und Kunden des Szenarios (2 Runden);
2. Attention über die Szenarien eines Aufrufs (2 Schichten, ein Kopf), Kontrolle ohne Szenario-Attention nur offline;
3. Unrolling: K37-Start, eine Auswertung der Zwischenrelaxation (z ganzzahlig, y stetig), ein Korrekturschritt.

Ziel ist slog(λ*·sk), Merkmale Kern A–D (+ E3), Training je Faltung auf den 8 anderen Instanzen, Epochenzahl aus 6/2,
dann Neutraining auf allen 8. Keine weitere Wahl von Architektur, Breite oder Lernrate nach Sicht von Ergebnissen.

**E3 (offline, vor dem Online-Lauf; Nutzerentscheid 13.12.: Entscheid nach dem Training):** Netz 1 und 2 werden mit
und ohne E3 trainiert. Empfohlen wird die Variante mit E3, wenn ihr σ zu λ* außerhalb der Stichprobe in Runde ≥ 4
höchstens 0,95 × das σ ohne E3 ist (E3 kostet online etwa 19 % der Wirtszeit). Entscheiden tut der Nutzer beim Halt
nach dem Training. Netz 3 nutzt E3, weil der K37-Start es braucht.

**Halt nach dem Training (Nutzerentscheid 13.12.):** Die WS08 hält nach dem Training an und pusht die Netzergebnisse.
Der Online-Lauf startet erst nach dem Entscheid (`netz_sslp.netz13 waehlen`; `--stufe 5` verweigert sonst den Start).
Claude prüft auf dem Mac und legt dem Nutzer vor:
- **P1 Rechnung:** Für alle Modelle weicht numpy von torch um höchstens 1e-4 ab (sonst Fehler, kein Online-Lauf).
- **P2 Training gelaufen:** die gewählten Epochen je Modell und Faltung. Liegt die Hälfte der Modelle bei höchstens
  2 Epochen, wird ein Fehler gesucht (vgl. die entartete Epochenwahl im Cluster-Lauf P1.2).
- **P3 Plausibilität:** σ zu λ* außerhalb der Stichprobe gegen K37 und gegen den Lernfehler. Ist ein Netz in Runde ≥ 4
  um mehr als 25 % schlechter als K37, wird ein Fehler gesucht. Gibt es keinen, ist das ein Befund, kein Grund zum
  Abstimmen.
- **P4 Kosten Netz 3:** Zeit der Zwischenrelaxation auf der WS08 (Median, 90-%-Quantil) und der daraus erwartete
  Anteil an der Wirtszeit.

Der Nutzer entscheidet dann zwei Dinge:
- E3 je Netz 1 und 2;
- welche Netze online gehen (ein Netz darf wegfallen, etwa Netz 3 wegen der Kosten).

Nach dem Halt sind nur Fehlerbehebungen erlaubt. Architektur, Breite, Lernrate und Epochen werden nicht nach den σ-Werten
abgestimmt. Freigaberegel, Bezug K37, KP und Limits bleiben fest.

**Arme** (instanzweise verschränkt): NLrb-Netz 1, 2, 3; NLrb-Ridge K37 mit Faltungsmodellen (Bezug); NLrb-Orakel σ 0,1;
Lbb. Für alle Arme gilt Wirt bis 3.600 s Wirtsuhr. Vorschlagszeit der Netze und von K37 wird gezählt, Orakelzeit
nicht. Stände an KP 0,25 / 0,5 / 1 %, B&C mit Limit 3.600 s.

**Freigaberegel (bindend, KP 0,5 %):** Ein Netz ist für den Lauf auf |S| = 200 freigegeben, wenn beide Bedingungen
gelten:
- SGM(Netz) / SGM(K37) ≤ **0,90**;
- es ist auf mindestens **7 von 12** Instanzen schneller als K37.

Mehrere freigegebene Netze werden alle auf |S| = 200 geprüft. Kein Netz freigegeben heißt: Die Netztypen bringen bei
diesen Merkmalen und dieser Datenmenge nichts gegenüber Ridge. Nächster Schritt wäre dann die Lernkurve
(8 → mehr Instanzen) oder ein anderes Trainingsziel, nicht eine Abstimmung der Netze.

**Beschreibend:** Verhältnisse zu Lbb und zum Orakel σ 0,1; KP 0,25 % und 1 %; Anteil der Vorschlagszeit an der
Wirtszeit.

**Einschränkungen:**
- z* der gen-Instanzen ist unbekannt, Lücken gibt es nur über den besten Optimalwert der B&C.
- Die Instanzen sind Trainingsinstanzen der Label-Läufe; die Faltungen halten je Instanz ihr Modell fern, die Bahnen
  der Labels stammen aber aus NLrb σ 0,1 auf denselben Instanzen. Die Freigabe gilt deshalb nur unter Vorbehalt, bindend
  ist erst |S| = 200 (Nutzerentscheid 13.12.).
- Im Mac-Rauchtest (gen101, 150 s, Probemodelle) braucht Netz 3 rund 0,7 der Wirtszeit für den Vorschlag, die anderen
  beiden Netze 0,02–0,03, K37 0,19. Die Kosten gehen ungekürzt in die Gesamtzeit ein.

**Entscheid beim Halt (Nutzer, 13.12.2026), nach dem Training auf der WS08 (`netz_sslp/netz13/20261213-150129_netz13`,
P1–P4 bestanden, Auswertung in `netz_sslp/NETZ13_LUECKEN.md`):**
- Netz 1 (GNN) **mit E3**, Netz 2 (Szenario-Attention) **ohne E3**, wie von der Vorab-Regel empfohlen.
- Netz 3 (Unrolling) geht **nicht online**:
  - Offline ist es gegenüber K37 nur 0,5 % besser, in 2 von 3 Faltungen bleibt das Prüfmaß flach.
  - Ein Vorschlag kostet etwa 17-mal so viel wie bei K37.
- Der Freigabelauf hat damit 5 Arme: Netz 1, Netz 2, K37 mit Faltungen, Orakel σ 0,1 und Lbb. Die Freigaberegel gilt
  unverändert je Netz.

### Ergebnis Freigabelauf (WS08, `gesamtzeit/laeufe/20261213-184607_freigabe_netz13`, 2,5 h, 60/60 Rückgabe 0)

Gesamtzeit bei KP 0,5 % (SGM): Szenario-Attention 360 s, NLrb-Orakel σ 0,1 373 s, K37 406 s, GNN 410 s, Lbb 430 s.
Die Prüfungen sind bestanden: Optimalwerte über alle Arme und Stände bis 1,4e-8 gleich, Lastfaktoren 1,03–1,17.

**Freigaberegel:**
- **Netz 2 (Szenario-Attention ohne E3): freigegeben**, 0,889 gegen K37, 9 von 12 schneller.
- **Netz 1 (GNN mit E3): nicht freigegeben**, 1,009, 5 von 12 schneller.

**Zerlegung (beschreibend, `gesamtzeit/zerlegung_netz13.py`, Ausgabe `ZERLEGUNG.txt` im Laufordner):**
- **Der Vorsprung von Netz 2 ist ein Kosteneffekt.** Der Vorschlag kostet bei Netz 2 im Median 3 s bis zum Stand, bei
  K37 und beim GNN 52 s. Das ist E3; E7 ist billig, und Netz 2 nutzt es ebenfalls.
  - Ohne die Vorschlagszeit braucht Netz 2 im Median 6 % mehr Wirtszeit als K37 (7 von 12 Instanzen langsamer) und
    einen längeren B&C (SGM 53 s gegen 39 s).
  - Rechnet man K37 ohne Vorschlagszeit, stünde Netz 2 bei 1,025 (5 von 12 schneller).
  - Je Separation ist Netz 2 also nicht besser als K37, eher etwas schlechter. Das passt zum Offline-σ (0,383 gegen
    0,378).
- **GNN:** Ohne Vorschlagszeit ist es gleichauf mit K37 (350 s gegen 351 s). Gleiche Güte, gleiche Kosten.
- **Die Freigabe ist knapp.**
  - Ohne gen103 steht das Verhältnis bei 0,964: Dort braucht der B&C nach K37 1.306 s, nach Netz 2 308 s.
  - Bootstrap über Instanzen: 90-%-Bereich 0,73–1,07, in 45 % der Ziehungen über 0,90.
  - Die übrigen Leave-one-out-Werte liegen bei 0,82–0,91.
- **Orakel σ 0,1:** Es hat die teuersten MILPs (1,15 s gegen 0,85–0,97 s), aber den kürzesten B&C (SGM 11 s). Bei
  KP 1 % ist es klar am schnellsten (309 s), bei KP 0,5 % nicht.

## Lauf |S| = 200: Netz 2 bindend (vorab festgelegt 14.12.2026)

**Anlass:** Netz 2 (Szenario-Attention ohne E3) ist im Freigabelauf freigegeben (0,889 gegen K37). Die Zerlegung zeigt
aber, dass der Vorsprung aus den gesparten E3-Kosten kommt. Nach dem Nutzerentscheid vom 13.12. ist der Lauf auf
den 12 C&L-Instanzen mit |S| = 200 bindend. Der Nutzer hat am 14.12. zugestimmt, ihn mit einer Kostenkontrolle
vorzubereiten.

**Modelle** (`netz_sslp.netz13 endmodelle`, im Trainingslauf `netz_sslp/netz13/20261213-150129_netz13`), alle auf den
12 gen-Instanzen mit |S| = 50, ohne Faltungen:
- **Netz 2:** Szenario-Attention ohne E3, Ziel λ*. Verfahren wie im Training; die Epochenzahl kommt aus 9 Lern- und 3
  Prüfinstanzen, danach Neutraining auf allen 12.
- **Kern-Ridge (Kostenkontrolle):** quadratischer Ridge auf denselben Eingaben wie Netz 2 (Kern A–D + E7, ohne E3;
  Nutzerentscheid 14.12.: nur E3 fällt weg, weil unklar ist, ob E7 etwas bringt), Ziel λ*, α per
  Kreuzvalidierung über die Faltungen. Gleich billig wie Netz 2, aber linear in den quadratischen Merkmalen.
- **K37:** wie bisher (Kern + E3 + E7, Ziel λ_c), auf allen 12 angepasst.

Die Modelle werden nicht auf die |S|-200-Instanzen abgestimmt. Die Übertragung von |S| = 50 auf |S| = 200 ist Teil des
Tests.

**Arme** (instanzweise verschränkt): NLrb-Netz 2, NLrb-Ridge Kern, NLrb-Ridge K37 und Lbb.
- Für alle Arme gilt: Wirt bis 3.600 s Wirtsuhr, die Zeit gelernter Vorschläge zählt mit.
- Stände an KP 0,25 / 0,5 / 1 %, B&C mit Limit 3.600 s.
- Bindend ist KP 0,5 %.
- Kein Orakel-Arm: Auf |S| = 200 ist er zu teuer und für die Fragen unten nicht nötig.

**Bindend (KP 0,5 %):**
- **G1:** NLrb-Netz 2 / Lbb hat SGM-Verhältnis ≤ 0,75, ist auf mindestens 9 von 12 Instanzen schneller und hat kein
  Einzelverhältnis über 1,25.
- **Schaden:** NLrb-Netz 2 / Lbb hat SGM-Verhältnis > 1,00.
- **Zuschreibung:** NLrb-Netz 2 / NLrb-Ridge Kern hat SGM-Verhältnis ≤ 0,90 und ist auf mindestens 7 von 12 Instanzen
  schneller (Form der Freigaberegel). Dann trägt die Architektur bei. Sonst ist ein Beitrag der Architektur nicht
  nachgewiesen, und ein Vorsprung gegen K37 ist dem Verzicht auf E3 zuzuschreiben. Die Schwellen sind dieselben wie im
  Freigabelauf (0,90 und mindestens 7/12, vom Nutzer am 14.12. bestätigt).

**Beschreibend:**
- Netz 2 / K37, Kern / Lbb, K37 / Lbb und Kern / K37;
- KP 0,25 % und 1 %;
- Anteil der Vorschlagszeit an der Wirtszeit.

**Mac-Rauchtest (14.12., sslp1_20_100_200, 90 s Wirt, Probemodelle):** 4/4 Rückgabe 0. Die Vorschlagszeit liegt bei
Netz 2 und Kern-Ridge bei 0,06 der Wirtszeit, bei K37 bei 0,25.

### Ergebnis Lauf |S| = 200 (WS08, `gesamtzeit/laeufe/20261214-133813_s200_netz2`, 3,5 h, 48/48 Rückgabe 0)

Gesamtzeit bei KP 0,5 % (SGM; gelöst): Netz 2 2.288 s (10/12), Kern-Ridge 2.485 s (9/12), K37 2.674 s (9/12),
Lbb 3.108 s (8/12). Die Prüfungen sind bestanden: Optimalwerte bis 4,9e-9 gleich, Lastfaktoren 0,99–1,05.
Endmodelle: Netz 2 mit 3 Epochen; σ außerhalb der Stichprobe in Runde ≥ 4 bei Netz 2 0,383, beim Kern-Ridge 0,375.

**Bindend:**
- **G1 erfüllt:** NLrb-Netz 2 / Lbb 0,737, 9 schneller, 1 langsamer, 2 gleich (beide nicht gelöst), größtes
  Einzelverhältnis 1,06.
- **Kein Schaden.**
- **Zuschreibung nicht erfüllt:** Netz 2 / Kern-Ridge 0,921, 5 / 5. Ein Beitrag der Architektur ist nicht nachgewiesen.

**Zerlegung (beschreibend, `gesamtzeit/zerlegung_netz13.py`, Ausgabe `ZERLEGUNG.txt` im Laufordner):**
- **G1 ist in der Richtung fest, an der Schwelle knapp.**
  - Leave-one-out 0,71–0,77; bei 5 von 12 ausgelassenen Instanzen läge das Verhältnis über 0,75.
  - Bootstrap 90 %: 0,64–0,85, P(≤ 0,75) = 0,57, P(> 1) = 0.
  - Lbb ist viermal nicht gelöst und wird dort mit 7.200 s gekappt. Die Kappung begünstigt also eher Lbb.
- **Woher der Vorsprung gegen Lbb kommt:** Bis zum Stand braucht NLrb weniger Phasen (6 gegen 7) und weniger MILPs
  (Median 1.105 gegen 1.397), bei gleichem Preis je MILP. Der B&C ist kürzer (465 s gegen 608 s).
- **Zuschreibung hängt an einer Instanz.**
  - Ohne sslp1_30_70_200 steht Netz 2 / Kern-Ridge bei 1,004, auf den 9 von beiden gelösten Instanzen bei 1,005.
  - Dort hält der Kern-Ridge schon am 1-%-Stand an (Lücke 1,71 %) und verfehlt im B&C das Limit. Netz 2 löst bei
    1,64 % in 1.652 s.
  - In Wirtszeit sind beide gleich (SGM 1.172 s gegen 1.149 s).
- **E3 bringt auch auf |S| = 200 nichts.** K37 zahlt bis zum Stand im Median 195 s für den Vorschlag. Ohne diese Zeit
  ist seine Wirtszeit gleich der der billigen Arme (SGM 1.130 s gegen 1.137–1.160 s).
- **Zwei Instanzen löst kein Arm:** sslp2_40_50_200 und sslp2_30_70_200. Am 0,5-%-Stand liegen die Lücken dort bei
  1,1–3,9 %, und der B&C stößt ans Limit.
