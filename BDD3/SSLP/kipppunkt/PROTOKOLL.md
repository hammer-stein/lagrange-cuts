# Kipppunkt Wurzel → Branch & Cut (vorab festgelegt, 07.12.2026)

## Frage

Ab welcher Lücke zu z* lohnt es sich nicht mehr, am Wurzelknoten weitere Lagrange-Cuts zu erzeugen, weil Branch & Cut
(B&C) von dort schneller zum Optimum kommt? Und ändert sich der Vergleich der Verfahren, wenn man so zu Ende löst?

Anlass (Nutzerfrage 06.12.2026): In den C&L-Dateien (`_BnC.txt`, RLS-Wurzel, dann B&C) braucht B&C ab ≤ 0,6 % Lücke
2–42 s, ab 1,0–2,6 % 8–700 s, ab der Benders-LP-Wurzel (33–59 %) wird es in 2 h nicht fertig. Die letzte Iteration der
C&L-Wurzel kostet 150–500 s für 0,03–0,11 Prozentpunkte. Zwischen 2,6 % und 33 % gibt es keinen Messpunkt. Die
bisherige Hauptgröße (Zeit bis 1 %) misst womöglich das Falsche, wenn ohnehin per B&C zu Ende gelöst wird.

## Arme und Instanzen

- RLS (`cl`), Lbb (`lg`), NLrb (`reih_zent_b0.05_s0.1`, σ = 0,1, Orakel statt Netz) auf den 12 Instanzen mit
  |S| = 200, mit denselben Aufträgen wie im Lauf `reihung/laeufe/20261205-130106_s200` (3.600 s Wirtsuhr; NLrb endet
  zusätzlich bei 1 %).
- NLrb bekommt den Orakel-Cache jenes Laufs. Solange der Pfad derselbe ist, antwortet das Orakel aus dem Cache (keine
  neuen Suchen); jeder Treffer weist das nach. Weicht der Pfad ab, rechnet das Orakel ab dort neu (Bericht nennt das).
- Nicht dabei: Orakel σ = 0 und A1 (ihre Frage ist durch den Lauf |S| = 200 beantwortet).

## Ablauf je Arm und Instanz

1. **Wurzel:** Der Wirt rechnet wie gehabt; am Ende werden alle Zeilen des Masters (Benders- und Lagrange-Cuts, in
   Einfügereihenfolge) gesichert. Kein Eingriff in die Wirte; die Zeilen stehen ohnehin im Master-Protokoll.
2. **Stände:** bei den Lücken 10 / 5 / 3 / 2 / 1,5 / 1 % (erste Iteration mit Lücke ≤ g, alle Zeilen bis dorthin) und
   am Ende der Wurzel (RLS: Frühabbruch oder Zeit; Lbb: kein_cut oder Zeit; NLrb: 1 % oder Zeit). Fallen zwei Stände
   zusammen, wird einmal gerechnet. Jeder Stand wird geprüft: LP-Wert des Masters aus seinen Zeilen = Schranke im
   Verlauf (relativ ≤ 1e-6).
3. **B&C** je Stand, nachgebaut nach C&L `BendersBnC`: Master mit x binär und den Zeilen des Stands; an jeder
   ganzzahligen Lösung je Szenario Integer-L-shaped-Cut (Q_s(x) exakt) und Benders-Cut, falls verletzt (tol 1e-6).
   Gurobi 10.0.3, 1 Thread, Heuristics = 0, LazyConstraints = 1, sonst Standard (MIPGap 1e-4). **Limit 3.600 s** je
   Stand für die Lösung (ohne Aufbau der Modelle). Ergebnis gilt als gelöst, wenn Gurobi Optimalität meldet; geprüft
   wird der Zielwert gegen z* (C&L).
4. **Leiterregel (spart Rechenzeit):** Die Stände eines Arms und einer Instanz laufen von der kleinsten zur größten
   Lücke. Erreicht ein Stand das Limit, werden die Stände mit größerer Lücke nicht mehr gerechnet und zählen als nicht
   gelöst (weniger Zeilen, schwächerer Master; dass B&C von dort schneller wäre, ist nicht zu erwarten).

## Hauptgröße

**Gesamtzeit bis zum Optimum = Wirtszeit bis zum Stand + B&C-Zeit.** Wirtszeit wie bisher (NLrb ohne Orakelzeit),
B&C-Zeit ohne Aufbau der Modelle (in einem gemeinsamen Prozess stünden sie schon; die Wirtsuhr enthält den Aufbau
ebenfalls nicht). Nicht gelöst, übersprungen oder Stand nicht erreicht: feste Obergrenze 3.600 + 3.600 s (größer als
jede gelöste Gesamtzeit; so kann ein ungelöster Stand nie als bester gelten).
SGM mit Shift 10 s, Einzelverhältnis (t_a + 10) / (t_b + 10). Alle Zeiten aus diesem Lauf (nicht aus dem Lauf
|S| = 200), weil nur so Wirt und B&C unter derselben Last laufen.

## Auswertung (vorab festgelegt, beschreibend)

- **K1 Kipppunkt je Verfahren:** der Stand mit dem kleinsten SGM der Gesamtzeit; dazu je Instanz der beste Stand.
- **K2 Vergleich der Verfahren:** NLrb / Lbb, NLrb / RLS, RLS / Lbb, je Stand und jedes Verfahren an seinem besten
  Stand (SGM-Verhältnis, schneller / langsamer).
- **K3 Wurzel bis zum Ende gegen den besten Stand** (so rechnet C&L): Wie viel Gesamtzeit kostet das Weiterrechnen?
- Getrennt: Wirtszeit bis zum Stand und B&C-Zeit (Median), Knoten.
- Bezugsspalte: RLS + B&C bei C&L (anderer Rechner, Gurobi 8.1), nur beschreibend.

Es gibt keine Erfolgsschwelle: Der Lauf misst, wo der Kipppunkt liegt. **Folgerung (Vorschlag, Entscheidung beim
Nutzer):** Liegt der beste Stand für Lbb und NLrb bei 2 % oder darüber, schlage ich vor, für künftige Läufe die
Gesamtzeit bis zum Optimum mit Wechsel am Kipppunkt als Hauptgröße zu nehmen statt der Zeit bis 1 %.

## Ausführung

`python -m kipppunkt.lauf alle --instanzen s200` (Code `kipppunkt/lauf.py`, `kipppunkt/bnc.py`), auf der WS08, weil der
Orakel-Cache dort entstanden ist und der Pfad nur auf demselben Rechner sicher gleich bleibt. Höchstens 18 Jobs
gleichzeitig (`--pool`), NLrb zuerst. Wiederanlauf: `alle --fortsetzen <lauf>`; fertige Jobs bleiben, eine Wurzel
ohne gesicherte Zeilen rechnet von vorn (NLrb aus dem Cache), gerechnete Stände bleiben (`bnc.jsonl`).
Die gesicherten Zeilen (`cuts.npz`) werden nicht committet.

## Ergebnis (07.12.2026, WS08, Lauf `laeufe/20261207-102453_kipppunkt`, 10:25–16:32 Uhr, 6,1 h)

Alle 36 Rückgaben 0. NLrb: Orakel-Cache auf allen 12 Instanzen ohne Abweichung (67–223 Treffer, 0 neu gerechnet),
der Pfad ist also derselbe wie im Lauf |S| = 200. Prüfungen: 114 gelöste Stände treffen z* (größte relative Abweichung
6e-9), LP-Wert der Stände = Schranke im Verlauf (1,8e-11). Bericht `laeufe/20261207-102453_kipppunkt/ERGEBNIS.md`.

- **K1 Kipppunkt:** bester Stand (SGM der Gesamtzeit) bei RLS 1,5 % (3.515 s), Lbb 1 % (3.115 s), NLrb 1,5 %
  (1.547 s). Die Kurve ist zwischen 1 und 2 % flach (NLrb 1.808 / 1.547 / 2.087 s bei 1 / 1,5 / 2 %); ab 3 % wird
  B&C in 1 h meist nicht fertig (3 % gelöst: RLS 5/12, Lbb 3/12, NLrb 5/12; 10 %: keiner). Je Instanz liegt der beste
  Stand bei NLrb zwischen 1 und 3 %, bei Lbb meist bei 1 % oder am Ende. Der Kipppunkt liegt also bei etwa 1–1,5 %,
  tiefer als nach den C&L-Dateien geschätzt (2–3 %): Bei |S| = 200 kostet jede ganzzahlige Lösung im B&C 200
  Rekurs-MILPs und -LPs (55–64 % der B&C-Zeit).
- **K3 Wurzel bis zum Ende:** kostet gegenüber dem besten Stand wenig: RLS +4 %, Lbb +16 %, NLrb +6 % (NLrb endet
  ohnehin bei 1 %).
- **Der Kipppunkt hängt vom Cut-Pool ab, nicht nur von der Lücke:** Bei gleicher Lücke ist B&C ab dem Stand von Lbb
  4–7× langsamer als ab NLrb (geometrisches Mittel der B&C-Zeit NLrb/Lbb 0,13 / 0,15 / 0,19 / 0,24 bei
  3 / 2 / 1,5 / 1 %, jeweils alle schneller) und ab RLS (0,15–0,29); Lbb erzeugt dabei 3–5× so viele ganzzahlige
  Lösungen (Median etwa 300 gegen 60–110). NLrb gegen RLS 0,70–0,93. NLrb hat bei gleicher Lücke sogar weniger Zeilen
  als Lbb (1,5 %: 3.756 gegen 4.041). Ursache nicht geprüft; naheliegend: Cuts nahe λ* sind auch abseits des Ankers
  straffer als die Cuts der RstrMIP-Suche ohne Vorschlag.
- **K2 Vergleich der Verfahren, Gesamtzeit bis zum Optimum:** NLrb / Lbb 0,498 je am besten Stand (12/0), bei
  1,5 % 0,402 (12/0), am Ende 0,456 (12/0); NLrb / RLS 0,442 (12/0); RLS / Lbb 1,128 (2/7). Mit B&C zu Ende gelöst
  ist der Vorsprung von NLrb deutlich größer als bei der Zeit bis 1 % (G1 0,766): kürzere Wurzel und schnelleres B&C.
- **Folgerung nach der Vorab-Regel:** Der beste Stand liegt für Lbb (1 %) und NLrb (1,5 %) unter 2 %; der Vorschlag,
  die Hauptgröße zu wechseln, ist damit nicht ausgelöst. Die Zeit bis 1 % liegt nahe am Kipppunkt und bleibt als
  Hauptgröße vertretbar; sie unterschätzt aber den Vorteil von NLrb, weil sie die Güte des Cut-Pools für B&C nicht
  sieht.
- Bezug C&L (RLS + B&C, anderer Rechner, Gurobi 8.1): 2.321–6.412 s; unser RLS am Ende + B&C 2.089–5.666 s (eine
  Instanz ungelöst), also dieselbe Größenordnung.
