# NLrb (Reihungsverfahren) mit Orakel: Ergebnis `20261205-130106_s200`

Lauf `20261205-130106_s200`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Zeitlimit 3600 s (Wirtsuhr, Orakel bei angehaltener Uhr), 12 Instanzen × 5 Arme, alle gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). Hauptgröße: Zeit bis 1 % Lücke, nicht erreicht = 3600 s, SGM mit Shift 10 s. Einzelverhältnis = (t_a + 10) / (t_b + 10). Regeln aus `reihung/PROTOKOLL.md` bzw. `mittel_cuts/PROTOKOLL.md` (Schritt 4b). Neue Arme enden zusätzlich bei Lücke ≤ 1 % („ziel“) oder nach 12.0 h Wandzeit („wand“); Endlücke und Lücke bei 3.600 s sind für sie daher nicht mit den übrigen Armen vergleichbar. Alle Arme liefen gleichzeitig.

Verfahren: cl = `RstrMIP_K10_d0.5_early`; lg = `LG_b0.05_e0_RstrMIP_K10_d0.5`; reih_zent_b0.05_s0 = `R_reih_zentriert_b0.05_e0_s0_cache_RstrMIP_K10_d0.5`; reih_zent_b0.05_s0.1 = `R_reih_zentriert_b0.05_e0_s0.1_cache_RstrMIP_K10_d0.5`; zykl_zent_b0.05_s0.1 = `R_zykl_zentriert_b0.05_e0_s0.1_cache_RstrMIP_K10_d0.5`

## Vorab-Regeln

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| reih_zent_b0.05_s0.1 | lg | 0.766 | 1.00 | 0 | 10 / 0 | G1 nicht erfüllt |
| reih_zent_b0.05_s0 | lg | 0.306 | 0.73 | 0 | 12 / 0 | σ = 0 trägt |
| zykl_zent_b0.05_s0.1 | reih_zent_b0.05_s0.1 | 1.100 | 1.21 | 0 | 0 / 10 | Reihung nicht begründet |

Regeln: **G1** Hauptarm gegen lg: SGM ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25. **σ = 0**: SGM ≤ 0,75 gegen lg, sonst Abbruchsignal. **Batch**: Wechsel von β = 5 % nur bei SGM ≤ 0,90 gegen den Hauptarm. **Ablation**: Baustein begründet, wenn sein Wegfall das SGM um mindestens 10 % verschlechtert (≥ 1,10). **O1/S1** wie Schritt 4b (gegen den λ̄-Arm).

## Alle Arme gegen lg (beschreibend)

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| cl | lg | 1.363 | 1.93 | 7 | 0 / 8 | – |
| reih_zent_b0.05_s0 | lg | 0.306 | 0.73 | 0 | 12 / 0 | – |
| reih_zent_b0.05_s0.1 | lg | 0.766 | 1.00 | 0 | 10 / 0 | – |
| zykl_zent_b0.05_s0.1 | lg | 0.842 | 1.07 | 0 | 9 / 1 | – |

## Zusammenfassung je Arm

| Arm | Zeit bis 1 % (SGM, s) | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | MILPs bis 1 % (Median) | Abbrüche |
|---|--:|--:|--:|---|--:|---|
| cl | 2667 | 7/12 | 1.13 % | 11.1 / 3.5 / 1.2 | 9577 | frueh 4, zeit 8 |
| lg | 1957 | 8/12 | 0.89 % | 5.3 / 1.5 / 0.9 | 5033 | kein_cut 7, zeit 5 |
| reih_zent_b0.05_s0 | 599 | 12/12 | 0.88 % | 2.3 / 0.9 / 0.9 | 672 | ziel 12 |
| reih_zent_b0.05_s0.1 | 1499 | 10/12 | 1.04 % | 3.0 / 1.3 / 1.0 | 2877 | zeit 2, ziel 10 |
| zykl_zent_b0.05_s0.1 | 1649 | 10/12 | 1.04 % | 3.5 / 1.4 / 1.0 | 2959 | zeit 2, ziel 10 |

## Zeit bis 1 % (s)

| Arm | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| cl | – | – | 1584 | – | – | 2943 | 3334 | – | 2828 | 1558 | 1546 | 2017 |
| lg | – | 3196 | 1030 | – | – | 1521 | 2203 | – | 1551 | 888 | 959 | 1279 |
| reih_zent_b0.05_s0 | 942 | 951 | 748 | 854 | 834 | 569 | 574 | 705 | 540 | 311 | 320 | 356 |
| reih_zent_b0.05_s0.1 | 2347 | 2104 | 904 | – | – | 1021 | 1402 | 2310 | 1166 | 662 | 856 | 1006 |
| zykl_zent_b0.05_s0.1 | 2578 | 2473 | 1099 | – | – | 1124 | 1406 | 2581 | 1183 | 795 | 936 | 1224 |

## MILPs bis 1 %

| Arm | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| cl | – | – | 9879 | – | – | 15880 | 13731 | – | 9577 | 8657 | 7514 | 8876 |
| lg | – | 12517 | 4217 | – | – | 6547 | 8102 | – | 4999 | 4912 | 3917 | 5067 |
| reih_zent_b0.05_s0 | 688 | 739 | 614 | 768 | 778 | 503 | 653 | 646 | 659 | 671 | 703 | 672 |
| reih_zent_b0.05_s0.1 | 3750 | 3438 | 1700 | – | – | 1962 | 3066 | 4311 | 2564 | 2211 | 2688 | 3427 |
| zykl_zent_b0.05_s0.1 | 3859 | 3666 | 1965 | – | – | 2259 | 3064 | 4278 | 2600 | 2518 | 2854 | 3761 |

## Iterationen / Abbruch / Ende (s) / Endlücke (%)

| Arm | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| cl | 15 / zeit / 3600 / 1.32 | 12 / zeit / 3600 / 2.79 | 14 / frueh / 3029 / 0.31 | 13 / zeit / 3600 / 2.24 | 14 / zeit / 3600 / 2.60 | 14 / zeit / 3600 / 0.32 | 16 / zeit / 3621 / 0.76 | 14 / zeit / 3600 / 1.61 | 16 / zeit / 3600 / 0.23 | 15 / frueh / 2215 / 0.13 | 15 / frueh / 2076 / 0.59 | 15 / frueh / 2516 / 0.63 |
| lg | 407 / zeit / 3600 / 1.13 | 192 / zeit / 3600 / 0.82 | 191 / kein_cut / 2362 / 0.00 | 318 / kein_cut / 3454 / 2.11 | 361 / kein_cut / 3573 / 2.95 | 220 / zeit / 3600 / 0.09 | 373 / zeit / 3600 / 0.52 | 333 / zeit / 3600 / 1.34 | 488 / kein_cut / 3233 / 0.43 | 397 / kein_cut / 2282 / 0.16 | 235 / kein_cut / 1726 / 0.54 | 327 / kein_cut / 2196 / 0.59 |
| reih_zent_b0.05_s0 | 41 / ziel / 942 / 0.82 | 41 / ziel / 951 / 0.73 | 36 / ziel / 748 / 0.92 | 45 / ziel / 854 / 0.95 | 46 / ziel / 834 / 0.89 | 30 / ziel / 569 / 0.85 | 43 / ziel / 574 / 0.88 | 44 / ziel / 705 / 0.85 | 42 / ziel / 540 / 0.96 | 42 / ziel / 311 / 0.89 | 46 / ziel / 320 / 0.86 | 46 / ziel / 356 / 0.98 |
| reih_zent_b0.05_s0.1 | 112 / ziel / 2347 / 0.99 | 101 / ziel / 2104 / 0.96 | 67 / ziel / 904 / 0.96 | 215 / zeit / 3600 / 1.16 | 188 / zeit / 3600 / 1.44 | 78 / ziel / 1021 / 0.99 | 112 / ziel / 1402 / 0.99 | 130 / ziel / 2310 / 1.00 | 95 / ziel / 1166 / 1.00 | 87 / ziel / 662 / 0.98 | 98 / ziel / 856 / 0.99 | 112 / ziel / 1006 / 0.99 |
| zykl_zent_b0.05_s0.1 | 111 / ziel / 2578 / 1.00 | 102 / ziel / 2473 / 1.00 | 72 / ziel / 1099 / 1.00 | 185 / zeit / 3600 / 1.14 | 164 / zeit / 3600 / 1.51 | 83 / ziel / 1124 / 0.98 | 113 / ziel / 1406 / 0.99 | 126 / ziel / 2581 / 0.98 | 89 / ziel / 1183 / 0.99 | 92 / ziel / 795 / 0.97 | 98 / ziel / 936 / 0.98 | 120 / ziel / 1224 / 0.98 |

## Neue Arme: Separation und Reihung (Summe über Instanzen)

Separationen = Szenarien mit Suche (A2: nach RstrMIP-Ausschluss); Cut-Anteil; Anteil der Cuts aus dem obersten Batch der Iteration; MILPs je Separation (Mittel); s je MILP; Verletzung des Cuts / Vorhersage beim frischen λ' (Median, nur zentrierte Suche); Iterationen mit Erneuerung der Reihung.

| Arm | Separationen | Cut-Anteil | Cuts aus Batch 1 | MILPs je Sep. | s je MILP | Cut / ĥ(λ') | Erneuerungen |
|---|--:|--:|--:|--:|--:|--:|--:|
| reih_zent_b0.05_s0 | 5020 | 100% | 100% | 1.13 | 1.316 | 0.97 | 34 |
| reih_zent_b0.05_s0.1 | 14059 | 88% | 100% | 2.88 | 0.506 | 0.72 | 76 |
| zykl_zent_b0.05_s0.1 | 13550 | 92% | 100% | 3.04 | 0.539 | 0.72 | 0 |

## Neue Arme: Abdeckung der Szenarien

Je Instanz: Szenarien nie bearbeitet / längste Wartezeit eines Szenarios auf die nächste Bearbeitung (Iterationen) / verschiedene Szenarien je LP-Phase (Median, Minimum) von |S|. Die LP-Phase kommt wie bei Lbb nach τ = ⌈|S|/κ⌉ bearbeiteten Batches; mit festen Batches reihum (Lbb, A1) ist jede LP-Phase voll abgedeckt und die Wartezeit höchstens τ. Gezählt sind alle bearbeiteten Szenarien (A2: auch nach RstrMIP-Ausschluss); Lauf bis zum Ende des Arms.

| Arm | τ | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|--:|---|---|---|---|---|---|---|---|---|---|---|---|
| reih_zent_b0.05_s0 | 20 | 0 / 32 / 179, 169 von 200 | 0 / 32 / 180, 168 von 200 | 0 / 29 / 182, 182 von 200 | 0 / 39 / 184, 182 von 200 | 0 / 36 / 186, 183 von 200 | 0 / 28 / 186, 186 von 200 | 0 / 37 / 166, 138 von 200 | 0 / 33 / 183, 175 von 200 | 0 / 36 / 190, 185 von 200 | 0 / 36 / 166, 137 von 200 | 0 / 40 / 160, 127 von 200 | 0 / 32 / 189, 183 von 200 |
| reih_zent_b0.05_s0.1 | 20 | 0 / 63 / 172, 143 von 200 | 0 / 67 / 174, 147 von 200 | 0 / 45 / 185, 169 von 200 | 0 / 126 / 139, 113 von 200 | 0 / 88 / 153, 121 von 200 | 0 / 50 / 193, 165 von 200 | 0 / 67 / 188, 154 von 200 | 0 / 60 / 180, 139 von 200 | 0 / 55 / 186, 160 von 200 | 0 / 62 / 177, 155 von 200 | 0 / 72 / 185, 166 von 200 | 0 / 57 / 182, 151 von 200 |
| zykl_zent_b0.05_s0.1 | 20 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 | 0 / 20 / 200, 200 von 200 |

## Orakel der neuen Arme (Summe über Instanzen)

| Arm | Suchen | ohne λ* | s je Suche (Mittel / Median / Max) | MILPs je Suche (Median) | Orakelzeit (h) | Wandzeit (h) |
|---|--:|--:|--:|--:|--:|--:|
| reih_zent_b0.05_s0 | 11480 | 0 | 27.3 / 23.4 / 120 | 57 | 13.31 | 15.45 |
| reih_zent_b0.05_s0.1 | 28510 | 0 | 29.3 / 25.6 / 120 | 53 | 36.71 | 42.54 |
| zykl_zent_b0.05_s0.1 | 13560 | 0 | 31.2 / 27.9 / 121 | 57 | 22.32 | 28.60 |
