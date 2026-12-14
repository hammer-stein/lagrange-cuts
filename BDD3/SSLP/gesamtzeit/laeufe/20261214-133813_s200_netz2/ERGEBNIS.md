# Lauf |S| = 200, Netz 2 (Endmodelle): `20261214-133813_s200_netz2`

Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Wirt bis 3600 s Wirtsuhr (Orakelzeit nicht gezählt, Zeit gelernter Vorschläge gezählt), B&C-Limit 3600 s, 12 Instanzen × 4 Arme. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit; nicht gelöst: 7200 s. SGM mit Shift 10 s. Bindend KP 0.5 % für alle Verfahren. Modelle: `netz_sslp\netz13\20261213-150129_netz13`. Regeln: `reihung/PROTOKOLL.md`, „Lauf |S| = 200“.

## Gesamtzeit (SGM, s)

| Arm | KP 0.25 % | KP 0.5 % | KP 1 % | gelöst bei 0.5 % | Wirt bis Stand (Median, s) | B&C (Median, s) | Vorschlag / Wirtszeit (Median) |
|---|--:|--:|--:|--:|--:|--:|--:|
| NLrb-Netz 2 Szenario-Attention | 2392 | 2288 | 2766 | 10/12 | 1190 | 465 | 0.01 |
| NLrb-Ridge Kern (Kostenkontrolle) | 2700 | 2485 | 2919 | 9/12 | 1185 | 341 | 0.01 |
| NLrb-Ridge K37 | 2728 | 2674 | 3017 | 9/12 | 1376 | 505 | 0.19 |
| Lbb | 2783 | 3108 | 3559 | 8/12 | 1518 | 386 | – |

## Bindend (Vorab-Regel, KP 0.5 %)

| Regel | Paar | SGM-Verhältnis | schneller / langsamer | größtes Einzelverhältnis | Ergebnis |
|---|---|--:|--:|--:|---|
| G1 (≤ 0,75, ≥ 9/12 schneller, kein Einzel > 1,25) | NLrb-Netz 2 Szenario-Attention / Lbb | 0.737 | 9 / 1 | 1.06 | **erfüllt** |
| Schaden (> 1,00) | NLrb-Netz 2 Szenario-Attention / Lbb | 0.737 | – | – | **kein Schaden** |
| Zuschreibung (≤ 0.9, ≥ 7/12 schneller) | NLrb-Netz 2 Szenario-Attention / NLrb-Ridge Kern (Kostenkontrolle) | 0.921 | 5 / 5 | 1.31 | **kein Beitrag der Architektur nachgewiesen** |

## Beschreibend: Verhältnisse je Paar (KP 0,5 %)

| Paar | SGM-Verhältnis | schneller / langsamer |
|---|--:|--:|
| NLrb-Netz 2 Szenario-Attention / NLrb-Ridge K37 | 0.856 | 10 / 0 |
| NLrb-Ridge Kern (Kostenkontrolle) / Lbb | 0.800 | 8 / 2 |
| NLrb-Ridge K37 / Lbb | 0.861 | 7 / 2 |
| NLrb-Ridge Kern (Kostenkontrolle) / NLrb-Ridge K37 | 0.930 | 7 / 3 |

Prüfungen: Rückgabe 0 in 48/48 Jobs; Optimalwerte der B&C über alle Arme und Stände je Instanz größte relative Spanne 4.9e-09; Lastfaktoren 0.99–1.05.
