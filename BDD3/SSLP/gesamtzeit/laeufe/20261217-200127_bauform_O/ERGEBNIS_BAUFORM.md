# Bauform-Lauf U-B: `20261217-200127_bauform_O`

Stufe 8 (`gesamtzeit.lauf`), Modelle `netz_sslp\nacht\20261217-182012_BF`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3. Paper-Regel für alle Arme, B&C nur am Paper-Stand, Limit 3600 s (nicht gelöst = 7200 s, zensiert). SGM mit Shift 10 s; Variante = 12 Instanzen × 2 Saaten, je Instanz das geometrische Mittel der Saaten. Regeln vorab in `netz_sslp/PLAN_BAUFORM.md`.

Rückgaben ≠ 0: 0 von 108; zensierte Zeiten: 0.

## Eichung

A_alt (U-B aus Nachtlauf 2, gleiches Modell) jetzt 535 s, in Nachtlauf 2 564 s → Verhältnis 0.949, r = 5.1 %. Grenze g = max(3 %, r) = **5.1 %**.

## Varianten

| Variante | SGM (s) | Saat 1 | Saat 2 | größte / kleinste Saat | Phase Paper (Median) |
|---|--:|--:|--:|--:|--:|
| A: mit Attention, ohne Verlauf | 535 | 537 | 533 | 1.007 | 12 |
| B: mit Attention, mit Verlauf | 554 | 561 | 548 | 1.024 | 12 |
| C: ohne Attention, ohne Verlauf | 560 | 594 | 528 | 1.125 | 12 |
| D: ohne Attention, mit Verlauf | 573 | 568 | 577 | 1.016 | 11 |
| A_alt: U-B aus Nachtlauf 2 | 535 | – | – | – | 12 |

## Entscheid

| Schritt | Vergleich | Verhältnis | schneller | je Saat | Grenze | Ergebnis |
|---|---|--:|--:|---|---|---|
| 1 Attention | C / A | 1.047 | 4/12 | 1.106 / 0.990 | ≤ 1.051 | Attention fällt weg |
| 2 Verlauf | D / C | 1.023 | 8/12 | 0.957 / 1.093 | ≤ 0.949 und ≥ 7/12 | Verlauf fällt weg |
| Kontrolle | B / A | 1.036 | 5/12 | 1.045 / 1.027 | – | nur berichtet |

**Gewählte Bauform: C: ohne Attention, ohne Verlauf.**

## Je Instanz (Gesamtzeit Paper-Regel in s, Saatenmittel; A_alt mit Nachtlauf 2)

| Instanz | A | B | C | D | A_alt | A_alt Nachtlauf 2 |
|---|--:|--:|--:|--:|--:|--:|
| gen201_20_100_50 | 734 | 890 | 742 | 794 | 732 | 815 |
| gen202_20_100_50 | 467 | 420 | 489 | 407 | 394 | 396 |
| gen203_20_100_50 | 492 | 448 | 481 | 473 | 512 | 514 |
| gen204_30_70_50 | 672 | 712 | 706 | 677 | 705 | 707 |
| gen205_30_70_50 | 668 | 671 | 697 | 663 | 658 | 660 |
| gen206_30_70_50 | 550 | 549 | 571 | 518 | 534 | 539 |
| gen207_40_50_50 | 739 | 815 | 750 | 743 | 680 | 685 |
| gen208_40_50_50 | 464 | 405 | 447 | 391 | 378 | 383 |
| gen209_40_50_50 | 657 | 665 | 685 | 659 | 617 | 734 |
| gen210_50_40_50 | 571 | 623 | 548 | 629 | 746 | 794 |
| gen211_50_40_50 | 179 | 263 | 278 | 449 | 212 | 260 |
| gen212_50_40_50 | 565 | 526 | 552 | 644 | 595 | 614 |
