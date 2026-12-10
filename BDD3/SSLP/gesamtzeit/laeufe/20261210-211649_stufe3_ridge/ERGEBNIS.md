# Gesamtzeit bis zum Optimum, Stufe 3 (|S| = 50): Ergebnis `20261210-211649_stufe3_ridge`

Lauf `20261210-211649_stufe3_ridge`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, 12 Instanzen. Wirt bis 3600 s Wirtsuhr (NLrb-Ridge mit Vorhersagezeit), B&C-Limit 3600 s, Leiterregel. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau); nicht gelöst oder übersprungen: 7200 s. SGM mit Shift 10 s. Feste Schwellen aus Stufe 1 (KP*); RLS wie veröffentlicht = Stand des C&L-Frühabbruchs auf dem Pfad von RLS mit Regel (bzw. Ende). Regeln: `reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe 3“.

## Gesamtzeit je Verfahren

| Verfahren | SGM (s) | gelöst | Lücke beim Abbruch (Median) | Wirt (s, Median) | B&C (s, Median gelöste) |
|---|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K7 (1 %) | 1099 | 10/12 | 1.65 % | 272 | 524 |
| NLrb-Ridge NLrb-K37 (1 %) | 895 | 11/12 | 1.56 % | 346 | 314 |
| NLrb-Ridge RLS-K7 (1 %) | 2466 | 5/12 | 2.10 % | 205 | 368 |
| Lbb mit Regel (0,25 %) | 726 | 12/12 | 0.80 % | 667 | 34 |
| Lbb ohne Regel | 1153 | 12/12 | 0.39 % | 1135 | 5 |
| RLS mit Regel (0,25 %) | 1010 | 12/12 | 1.02 % | 1114 | 45 |
| RLS ohne Regel | 2157 | 12/12 | 0.22 % | 2234 | 2 |
| RLS wie veröffentlicht | 1280 | 12/12 | 0.53 % | 1438 | 12 |

## Vorab-Regel und Vergleiche

| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|--:|--:|--:|---|
| **G1 (bindend)** | NLrb-Ridge NLrb-K7 (1 %) / Lbb mit Regel (0,25 %) | 1.507 | 5 / 7 | 6.06 | **nicht erfüllt** |
| **Schaden (bindend)** | NLrb-Ridge NLrb-K7 (1 %) / Lbb mit Regel (0,25 %) | 1.507 | – | – | **Schaden** (SGM-Verhältnis > 1,00) |
| beschreibend | NLrb-Ridge NLrb-K7 (1 %) / RLS mit Regel (0,25 %) | 1.087 | 6 / 6 | 5.60 | – |
| beschreibend | NLrb-Ridge NLrb-K7 (1 %) / RLS wie veröffentlicht | 0.860 | 7 / 5 | 4.69 | – |
| beschreibend | NLrb-Ridge NLrb-K7 (1 %) / Lbb ohne Regel | 0.954 | 7 / 5 | 4.97 | – |
| beschreibend | NLrb-Ridge NLrb-K7 (1 %) / RLS ohne Regel | 0.512 | 9 / 3 | 3.26 | – |
| beschreibend | NLrb-Ridge NLrb-K37 (1 %) / Lbb mit Regel (0,25 %) | 1.230 | 7 / 5 | 5.96 | – |
| beschreibend | NLrb-Ridge NLrb-K7 (1 %) / NLrb-Ridge NLrb-K37 (1 %) | 1.225 | 5 / 6 | 3.25 | – |
| beschreibend | NLrb-Ridge RLS-K7 (1 %) / Lbb mit Regel (0,25 %) | 3.364 | 3 / 9 | 13.98 | – |
| beschreibend | NLrb-Ridge NLrb-K7 (1 %) / NLrb-Ridge RLS-K7 (1 %) | 0.448 | 8 / 2 | 1.42 | – |
| Regel gegen ohne | Lbb mit Regel (0,25 %) / Lbb ohne Regel | 0.633 | 11 / 1 | 1.36 | – |
| Regel gegen ohne | RLS mit Regel (0,25 %) / RLS ohne Regel | 0.471 | 12 / 0 | 0.62 | – |
| Regel gegen veröffentlicht | RLS mit Regel (0,25 %) / RLS wie veröffentlicht | 0.791 | 12 / 0 | 0.90 | – |

G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzelverhältnis (t_a + 10) / (t_b + 10) > 1,25. Schaden: SGM-Verhältnis > 1,00 (RIDGE_PLAN.md Schritt 5).

## Bezug Stufe 2 (anderer Lauf, `20261209-130727_stufe2`; beschreibend, Lastrauschen zwischen Läufen ±30 %)

| Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel |
|---|--:|--:|--:|
| NLrb-Ridge NLrb-K7 (1 %) / NLrb-Orakel σ 0,1 (Stufe 2) | 2.980 | 1 / 11 | 12.73 |
| NLrb-Orakel σ 0,1 (Stufe 2) / Lbb mit Regel (Stufe 2) | 0.641 | 12 / 0 | 0.95 |
| Lbb mit Regel: Stufe 3 / Stufe 2 | 1.268 | 0 / 12 | 1.37 |

- NLrb-Ridge NLrb-K7 (`netz_sslp/ridge_online/20261210-190747_nlrb_k7/modell.npz`): 66870 Vorschläge, Anteil an der Wirtszeit 0.8%, gekappt 0.
- NLrb-Ridge NLrb-K37 (`netz_sslp/ridge_online/20261210-190747_nlrb_k37/modell.npz`): 58800 Vorschläge, Anteil an der Wirtszeit 19.0%, gekappt 0.
- NLrb-Ridge RLS-K7 (`netz_sslp/ridge_online/20261210-163613_k7/modell.npz`): 73878 Vorschläge, Anteil an der Wirtszeit 1.1%, gekappt 0.

## Gesamtzeit je Instanz (s; * = nicht gelöst)

| Verfahren | sslp1_50_40_50 | sslp2_50_40_50 | sslp3_50_40_50 | sslp1_40_50_50 | sslp2_40_50_50 | sslp3_40_50_50 | sslp1_30_70_50 | sslp2_30_70_50 | sslp3_30_70_50 | sslp1_20_100_50 | sslp2_20_100_50 | sslp3_20_100_50 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K7 (1 %) | 900 | 494 | 299 | 1922 | 7200* | 464 | 753 | 7200* | 779 | 297 | 881 | 3115 |
| NLrb-Ridge NLrb-K37 (1 %) | 681 | 673 | 373 | 746 | 2604 | 494 | 1129 | 7200* | 757 | 258 | 1026 | 953 |
| NLrb-Ridge RLS-K7 (1 %) | 7200* | 945 | 244 | 7200* | 7200* | 323 | 7200* | 7200* | 7200* | 497 | 1271 | 7200* |
| Lbb mit Regel (0,25 %) | 1008 | 1074 | 595 | 886 | 2286 | 610 | 509 | 1199 | 768 | 300 | 370 | 506 |
| Lbb ohne Regel | 3471 | 1867 | 752 | 1348 | 1676 | 941 | 990 | 1440 | 1405 | 551 | 533 | 889 |
| RLS mit Regel (0,25 %) | 1983 | 1585 | 1042 | 1288 | 1316 | 1343 | 630 | 1279 | 1064 | 541 | 543 | 596 |
| RLS ohne Regel | 4434 | 3725 | 3604 | 3801 | 2596 | 2280 | 1229 | 2205 | 1885 | 1532 | 882 | 1089 |
| RLS wie veröffentlicht | 4434 | 1891 | 1240 | 1509 | 1526 | 1602 | 805 | 1530 | 1432 | 635 | 601 | 741 |

## Wirte

| Arm | sslp1_50_40_50 | sslp2_50_40_50 | sslp3_50_40_50 | sslp1_40_50_50 | sslp2_40_50_50 | sslp3_40_50_50 | sslp1_30_70_50 | sslp2_30_70_50 | sslp3_30_70_50 | sslp1_20_100_50 | sslp2_20_100_50 | sslp3_20_100_50 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NLrb-Ridge NLrb-K7 | 474 / zeit / 3600 | 520 / zeit / 3600 | 308 / kein_cut / 1482 | 480 / zeit / 3600 | 509 / zeit / 3600 | 429 / zeit / 3600 | 558 / zeit / 3600 | 508 / zeit / 3600 | 555 / zeit / 3600 | 473 / kein_cut / 1893 | 753 / zeit / 3600 | 636 / zeit / 3600 |
| NLrb-Ridge NLrb-K37 | 473 / zeit / 3603 | 471 / zeit / 3600 | 295 / kein_cut / 1826 | 449 / zeit / 3606 | 441 / zeit / 3600 | 432 / zeit / 3600 | 483 / zeit / 3600 | 417 / zeit / 3600 | 541 / zeit / 3600 | 433 / kein_cut / 1892 | 515 / zeit / 3602 | 697 / zeit / 3600 |
| NLrb-Ridge RLS-K7 | 639 / zeit / 3613 | 699 / zeit / 3600 | 239 / kein_cut / 738 | 575 / kein_cut / 2821 | 617 / zeit / 3600 | 247 / kein_cut / 915 | 575 / zeit / 3600 | 595 / zeit / 3600 | 665 / zeit / 3600 | 557 / kein_cut / 2016 | 660 / kein_cut / 2970 | 596 / kein_cut / 2806 |
| Lbb | 547 / kein_cut / 3464 | 471 / kein_cut / 1862 | 233 / kein_cut / 752 | 469 / kein_cut / 1291 | 429 / kein_cut / 1406 | 278 / kein_cut / 941 | 429 / kein_cut / 978 | 463 / kein_cut / 1416 | 500 / kein_cut / 1403 | 346 / kein_cut / 549 | 310 / kein_cut / 528 | 429 / kein_cut / 886 |
| RLS (Regel) | 25 / zeit / 4407 | 28 / zeit / 3720 | 36 / zeit / 3604 | 39 / zeit / 3757 | 54 / kein_cut / 2518 | 27 / kein_cut / 2280 | 38 / kein_cut / 1227 | 47 / kein_cut / 2188 | 26 / kein_cut / 1885 | 41 / kein_cut / 1532 | 33 / kein_cut / 880 | 35 / kein_cut / 1087 |

Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).

## Last (Lastprobe alle 5 min, feste Rechenarbeit auf 1 Kern)

- NLrb-Ridge NLrb-K7: Lastfaktor geometrisch 1.02 (1.01–1.06; 1 = Median aller Proben, größer = langsamer).
- NLrb-Ridge NLrb-K37: Lastfaktor geometrisch 1.02 (1.01–1.04; 1 = Median aller Proben, größer = langsamer).
- NLrb-Ridge RLS-K7: Lastfaktor geometrisch 1.02 (1.01–1.08; 1 = Median aller Proben, größer = langsamer).
- Lbb: Lastfaktor geometrisch 1.06 (1.02–1.08; 1 = Median aller Proben, größer = langsamer).
- RLS (Regel): Lastfaktor geometrisch 1.04 (1.01–1.07; 1 = Median aller Proben, größer = langsamer).

Empfindlichkeit (nicht vorab geregelt): gelöste Gesamtzeiten durch den Lastfaktor ihres Jobs:

| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|--:|--:|--:|---|
| G1 lastbereinigt | NLrb-Ridge NLrb-K7 (1 %) / Lbb mit Regel (0,25 %) | 1.566 | 4 / 8 | 6.45 | – |

## Prüfungen und Orakel

- Optimum des B&C gegen z*: größte relative Abweichung 1.35e-08 über 85 gelöste Stände.
- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung 9.54e-13 über 95 Stände.
- Rückgaben: 60 von 60 mit 0.
