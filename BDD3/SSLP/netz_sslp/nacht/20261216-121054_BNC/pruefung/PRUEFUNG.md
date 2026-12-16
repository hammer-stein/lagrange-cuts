# Prüfung Block 1 (U-B+RKM schlechter als U-B), 16.12.2026

Anlass: Vorfilter verfehlt (Leitmaß spät −0,461 gegen −0,325, −41,8 %), unerwartet deutlich. Prüfung nur lesend
(`pruef_bnc.py`, Ausgabe `pruef_ausgabe.txt`), 1 Kern, niedrige Priorität, während Block 2 lief. Nichts geändert.

## Ergebnis: kein Fehler in Lauf oder Bewertung

- **Bewertung reproduziert den T-Lauf:** U-B gegen Netz 2 überwacht +60,0 % (T-Lauf +59,9 %). U-B und U-B+RKM laufen in
  denselben exakten Jobs mit denselben 14 Punkten; Faltungsmodelle richtig (F0/F2 U-B05+RKM, F1 U-B20+RKM).
- **Training gleich aufgesetzt:** gleiche Saaten, 6 Runden × 5 Epochen, Nachschärfen 913, Zufallsstart wie U-B; alle 11
  B&C-Punkte im soft-min, ungültige Punkte ausgeblendet.
- **Punktdaten:** Q0 (Q1) für alle 22.797 Zustände endlich. Gegen exakte Cache-Werte des T-Laufs am selben (s, ȳ):
  20.559 Treffer, Cache nie unter Q0; 666 Fälle mit Cache über Q0 (lockere obere Schranken, jetzt verbessert). Keine
  Masterschätzung über Q_s.

## Ursache: das Ziel selbst

| spät, Minimum an der Klemme −3 | Kern (3 Punkte) | alle 14 |
|---|--:|--:|
| Netz 2 überwacht | 0,471 | 0,802 |
| λ* | 0,006 | 0,339 |
| U-B | 0,201 | 0,589 |
| U-B+RKM | 0,249 | 0,637 |

- Bei 14 Punkten liegt das Minimum in rund 60 % der späten Zustände an der Klemme → Gradient 0; die späten Zustände,
  die das Leitmaß misst, tragen kaum zum Lernen bei.
- Mit τ 0,05 (F0, F2) ist das soft-min fast ein hartes Minimum: liegt ein K- oder M-Punkt bei −3 und der Anker bei −0,5,
  hat der Anker Gewicht ≈ e^−50. Das Netz lernt vom Anker weg; das Leitmaß hängt am Anker.
- Ankerhöhe spät U-B → U-B+RKM: F0 −0,779 → −0,855, F1 −0,507 → −0,846, F2 −1,101 → −1,327. Je Zustand: RKM in 45 %
  schlechter, in 25 % besser (Median −0,036).
- Prüfziel U-B+RKM über die Runden flach (F0 −0,84 → −0,84), U-B stieg (F0 0,17 → 0,26).
- Ungültig (Nenner zu klein): R 38 % (ȳ schon besucht), M1 50 %. Gültige Punkte haben oft kleine Nenner → stark negative
  relative Höhe, auch für λ* (34 % an der Klemme).

**Schluss:** Das Ziel „schlechtester von 14 Punkten“ zieht das Netz vom Anker weg. Eine Variante mit festem Ankergewicht
(Anker + kleiner Anteil soft-min über die B&C-Punkte) wäre eine neue Zelle, nach Auftrag nicht erlaubt, nur mit neuem Paket.
