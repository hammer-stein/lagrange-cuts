# Gesamtzeit bis zum Optimum, Stufe 1: Ergebnis `20261207-205547_gesamtzeit`

Lauf `20261207-205547_gesamtzeit`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Wirt bis 3600 s Wirtsuhr (Orakelzeit nicht gezählt), B&C-Limit 3600 s, 12 Instanzen × 6 Arme. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau). Nicht gelöst, übersprungen oder fehlend: 7200 s. SGM mit Shift 10 s. Abbruchregel: erste Phase mit ΔLB < g (Phase = |S| bearbeitete Szenarien bzw. eine RLS-Runde). Regeln: `reihung/PROTOKOLL.md`.

## Gesamtzeit je Schwelle (SGM, s; gelöst)

| Arm | 0.25 % | 0.5 % | 0.75 % | 1 % | 1.5 % | 2 % | Ende | beste Schwelle | Spanne max/min |
|---|--:|--:|--:|--:|--:|--:|--:|---|--:|
| NLrb σ 0,3 | 2473 (12) | 2388 (11) | 2407 (10) | 2670 (10) | 3163 (8) | 4346 (4) | 3619 (12) | 0.5 % | 1.82 |
| NRLS σ 0,1 | 3066 (12) | 2615 (11) | 2438 (10) | 2888 (8) | 3206 (7) | 4207 (4) | 3661 (12) | 0.75 % | 1.73 |
| NLrb | 2431 (12) | 1947 (12) | 1699 (12) | 1687 (12) | 2022 (9) | 2660 (8) | 3618 (12) | 1 % | 2.14 |
| Lbb | 2412 (9) | 2710 (8) | 3054 (7) | 3242 (6) | 4050 (5) | 4789 (4) | 2969 (10) | 0.25 % | 1.99 |
| RLS (Regel) | 2771 (12) | 2924 (10) | 3732 (8) | 5029 (4) | 5560 (2) | 6135 (1) | 3526 (12) | 0.25 % | 2.21 |
| RLS (veröffentlicht) | – | – | – | – | – | – | 3668 (11) | Ende | 1.00 |

RLS (veröffentlicht) zählt nur am eigenen Ende (Frühabbruch nach C&L).

## Vorab-Regeln

| Regel | Vergleich | Schwellen | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|---|--:|--:|--:|---|
| G1 (beste Schwelle) | NLrb / Lbb | 1 % / 0.25 % | 0.701 | 11 / 1 | 1.11 | erfüllt |
| G1 (Schwelle 1 %) | NLrb / Lbb | 1 % / 1 % | 0.522 | 11 / 1 | 1.76 | nicht erfüllt |
| σ 0,3 gegen Lbb (beschreibend) | NLrb σ 0,3 / Lbb | 0.5 % / 0.25 % | 0.990 | 4 / 7 | 1.38 | – |
| σ 0,3 gegen NLrb (beschreibend) | NLrb σ 0,3 / NLrb | 0.5 % / 1 % | 1.413 | 1 / 11 | 2.15 | – |
| NRLS gegen RLS (beschreibend) | NRLS σ 0,1 / RLS (Regel) | 0.75 % / 0.25 % | 0.880 | 7 / 5 | 4.53 | – |
| NLrb gegen NRLS (beschreibend) | NLrb / NRLS σ 0,1 | 1 % / 0.75 % | 0.693 | 8 / 4 | 1.52 | – |
| NLrb gegen RLS veröff. (beschreibend) | NLrb / RLS (veröffentlicht) | 1 % / Ende | 0.461 | 12 / 0 | 0.80 | – |
| RLS Regel gegen veröff. (beschreibend) | RLS (Regel) / RLS (veröffentlicht) | 0.25 % / Ende | 0.756 | 12 / 0 | 0.95 | – |
| Lbb Regel gegen ohne (beschreibend) | Lbb / Lbb | 0.25 % / Ende | 0.813 | 8 / 2 | 1.46 | – |

G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25. Stufe 1 wählt die Schwellen auf denselben Instanzen, auf denen sie misst; belastbar ist Stufe 2 (|S| = 50).

## Stand je Schwelle (Median über Instanzen)

| Arm | Schwelle | Phase | Lücke | Wirt (s) | B&C (s, gelöste) | Knoten | gelöst |
|---|---|--:|--:|--:|--:|--:|--:|
| NLrb σ 0,3 | 0.25 % | 9 | 0.74 | 2248 | 110 | 532 | 12/12 |
| NLrb σ 0,3 | 0.5 % | 8 | 1.15 | 1938 | 174 | 817 | 11/12 |
| NLrb σ 0,3 | 0.75 % | 7 | 1.39 | 1628 | 244 | 2110 | 10/12 |
| NLrb σ 0,3 | 1 % | 6 | 1.89 | 1254 | 470 | 3272 | 10/12 |
| NLrb σ 0,3 | 1.5 % | 6 | 2.74 | 1250 | 714 | 4506 | 8/12 |
| NLrb σ 0,3 | 2 % | 5 | 3.09 | 919 | 645 | 3072 | 4/12 |
| NLrb σ 0,3 | Ende | – | 0.34 | 3600 | 44 | 187 | 12/12 |
| NRLS σ 0,1 | 0.25 % | 12 | 0.52 | 3544 | 78 | 196 | 12/12 |
| NRLS σ 0,1 | 0.5 % | 9 | 2.66 | 1572 | 335 | 801 | 11/12 |
| NRLS σ 0,1 | 0.75 % | 7 | 3.79 | 881 | 604 | 2014 | 10/12 |
| NRLS σ 0,1 | 1 % | 6 | 5.16 | 594 | 1035 | 3552 | 8/12 |
| NRLS σ 0,1 | 1.5 % | 4 | 5.94 | 513 | 1324 | 3857 | 7/12 |
| NRLS σ 0,1 | 2 % | 4 | 6.99 | 366 | 645 | 2148 | 4/12 |
| NRLS σ 0,1 | Ende | 12 | 0.25 | 3600 | 39 | 134 | 12/12 |
| NLrb | 0.25 % | 8 | 0.38 | 2451 | 53 | 154 | 12/12 |
| NLrb | 0.5 % | 6 | 0.71 | 1934 | 84 | 298 | 12/12 |
| NLrb | 0.75 % | 5 | 1.12 | 1504 | 184 | 926 | 12/12 |
| NLrb | 1 % | 5 | 1.28 | 1345 | 224 | 1530 | 12/12 |
| NLrb | 1.5 % | 4 | 1.79 | 1031 | 190 | 1342 | 9/12 |
| NLrb | 2 % | 4 | 2.38 | 1031 | 243 | 1209 | 8/12 |
| NLrb | Ende | – | 0.08 | 3600 | 14 | 50 | 12/12 |
| Lbb | 0.25 % | 8 | 0.83 | 1561 | 176 | 1085 | 9/12 |
| Lbb | 0.5 % | 7 | 1.20 | 1297 | 275 | 1510 | 8/12 |
| Lbb | 0.75 % | 6 | 1.47 | 1196 | 361 | 2119 | 7/12 |
| Lbb | 1 % | 6 | 1.78 | 1054 | 494 | 2489 | 6/12 |
| Lbb | 1.5 % | 5 | 2.41 | 843 | 1229 | 3531 | 5/12 |
| Lbb | 2 % | 4 | 2.87 | 604 | 1877 | 4988 | 4/12 |
| Lbb | Ende | – | 0.54 | 2528 | 40 | 364 | 10/12 |
| RLS (Regel) | 0.25 % | 14 | 1.00 | 2577 | 284 | 1359 | 12/12 |
| RLS (Regel) | 0.5 % | 11 | 1.54 | 1961 | 399 | 2098 | 10/12 |
| RLS (Regel) | 0.75 % | 10 | 2.40 | 1808 | 595 | 2678 | 8/12 |
| RLS (Regel) | 1 % | 9 | 3.94 | 1261 | 657 | 3680 | 4/12 |
| RLS (Regel) | 1.5 % | 1 | 34.56 | 115 | 327 | 1706 | 2/12 |
| RLS (Regel) | 2 % | 1 | 34.56 | 115 | 161 | 1806 | 1/12 |
| RLS (Regel) | Ende | 15 | 0.56 | 3600 | 73 | 348 | 12/12 |
| RLS (veröffentlicht) | Ende | – | 0.74 | 3600 | 141 | 577 | 11/12 |

## Gesamtzeit je Instanz an der besten Schwelle (s; * = nicht gelöst)

| Arm (Schwelle) | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| NLrb σ 0,3 (0.5 %) | 2510 | 2637 | 1549 | 2813 | 7200* | 2184 | 2086 | 4104 | 2163 | 1098 | 1494 | 2480 |
| NRLS σ 0,1 (0.75 %) | 2849 | 2485 | 1041 | 2066 | 2511 | 680 | 3482 | 7200* | 1601 | 1904 | 7200* | 3039 |
| NLrb (1 %) | 1618 | 1700 | 1297 | 2200 | 3347 | 1043 | 1628 | 4697 | 1504 | 752 | 1184 | 1878 |
| Lbb (0.25 %) | 1896 | 2619 | 1165 | 7200* | 7200* | 1778 | 2186 | 7200* | 1566 | 901 | 1226 | 2636 |
| RLS (Regel) (0.25 %) | 3066 | 4007 | 2074 | 3728 | 6205 | 2822 | 2717 | 4201 | 2373 | 1285 | 1583 | 2224 |
| RLS (veröffentlicht) (Ende) | 3817 | 4219 | 3222 | 4171 | 7200* | 3612 | 3858 | 5887 | 3641 | 2194 | 2211 | 2622 |

## Wirte

| Arm | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NLrb σ 0,3 | 274 / wand / 3282 | 260 / zeit / 3600 | 234 / kein_cut / 2797 | 360 / zeit / 3600 | 299 / zeit / 3600 | 236 / kein_cut / 3404 | 348 / zeit / 3600 | 222 / zeit / 3600 | 289 / zeit / 3600 | 519 / kein_cut / 3534 | 560 / zeit / 3600 | 490 / zeit / 3600 |
| NRLS σ 0,1 | 12 / zeit / 3600 | 11 / zeit / 3600 | 10 / zeit / 3600 | 12 / zeit / 3600 | 13 / zeit / 3600 | 13 / zeit / 3600 | 16 / zeit / 3600 | 12 / zeit / 3600 | 15 / zeit / 3600 | 21 / kein_cut / 3425 | 19 / zeit / 3600 | 18 / zeit / 3600 |
| NLrb | 203 / zeit / 3600 | 199 / zeit / 3600 | 160 / zeit / 3600 | 227 / zeit / 3600 | 197 / zeit / 3600 | 164 / kein_cut / 3163 | 254 / zeit / 3600 | 164 / zeit / 3600 | 202 / zeit / 3600 | 362 / kein_cut / 3517 | 391 / zeit / 3600 | 325 / zeit / 3600 |
| Lbb | 452 / kein_cut / 2768 | 307 / zeit / 3603 | 191 / kein_cut / 1620 | 318 / kein_cut / 2342 | 361 / kein_cut / 2688 | 289 / zeit / 3600 | 377 / kein_cut / 2756 | 389 / kein_cut / 3203 | 488 / kein_cut / 2369 | 397 / kein_cut / 1614 | 235 / kein_cut / 1268 | 327 / kein_cut / 1691 |
| RLS (Regel) | 20 / zeit / 3600 | 13 / zeit / 3600 | 19 / kein_cut / 3243 | 16 / zeit / 3605 | 18 / zeit / 3600 | 17 / zeit / 3600 | 22 / zeit / 3622 | 18 / zeit / 3608 | 21 / zeit / 3600 | 24 / kein_cut / 2249 | 25 / kein_cut / 1976 | 28 / kein_cut / 2858 |
| RLS (veröffentlicht) | 17 / zeit / 3611 | 12 / zeit / 3600 | 14 / frueh / 3218 | 14 / zeit / 3600 | 14 / zeit / 3600 | 14 / zeit / 3600 | 15 / zeit / 3600 | 14 / zeit / 3600 | 16 / zeit / 3600 | 15 / frueh / 2184 | 15 / frueh / 2146 | 15 / frueh / 2481 |

Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).

## Prüfungen und Orakel

- Optimum des B&C gegen z*: größte relative Abweichung 6.43e-09 über 250 gelöste Stände.
- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung 1.86e-11 über 290 Stände.
- Rückgaben: 72 von 72 mit 0.
- NLrb σ 0,3: 101710 Orakelsuchen im Cache, 532 CPU-h; Cache-Abweichungen: keine.
- NRLS σ 0,1: 33634 Orakelsuchen im Cache, 214 CPU-h; Cache-Abweichungen: keine.
- NLrb: 62030 Orakelsuchen im Cache, 335 CPU-h; Cache-Abweichungen: keine.

## Für Stufe 2 (|S| = 50) gewählte Schwellen

- NLrb σ 0,3: 0.5 %
- NRLS σ 0,1: 0.75 %
- NLrb: 1 %
- Lbb: 0.25 %
- RLS (Regel): 0.25 %
- RLS (veröffentlicht): Ende
