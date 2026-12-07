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
