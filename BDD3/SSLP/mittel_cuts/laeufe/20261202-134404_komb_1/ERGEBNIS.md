# Szenarienmittel-Cuts: Ergebnis

Lauf `20261202-134404_komb_1`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Zeitlimit 3600 s, 6 Instanzen × 8 Arme in 1 Welle(n), je Instanz alle Arme gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). Hauptgröße: Zeit bis 1 % Lücke, nicht erreicht = 3600 s, verschobenes geometrisches Mittel (SGM, Shift 10 s). Regeln aus `PROTOKOLL.md`.

Verfahren: lg = `LG_b0.05_e0_RstrMIP_K10_d0.5`; lg_b0.1 = `LG_b0.1_e0_RstrMIP_K10_d0.5`; lg_b0.2 = `LG_b0.2_e0_RstrMIP_K10_d0.5`; lg_sicher_b0.1 = `LG_b0.1_e0_mittel_sicher_RstrMIP_K10_d0.5`; lg_sicher_b0.2 = `LG_b0.2_e0_mittel_sicher_RstrMIP_K10_d0.5`; lg_sicher_v0.5 = `LG_b0.05_e0_mittel_sicher_v0.5_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.1 = `LG_b0.1_e0_mittel_sicher_v0.5_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.2 = `LG_b0.2_e0_mittel_sicher_v0.5_RstrMIP_K10_d0.5`

## Vorab-Regeln

R1 je Arm mit λ̄-Cuts gegen lg: (a) SGM-Verhältnis der Zeit bis 1 % ≤ 1,10 und kein Einzelverhältnis > 1,25; (b) auf Instanzen, auf denen keiner der beiden 1 % erreicht, Endlücke ≤ 1,25 × lg.

| Arm | SGM-Verhältnis zu lg | schlechtestes Einzelverhältnis | Instanzen > 1,25 | (b) Endlücken-verhältnisse | R1 |
|---|--:|--:|--:|---|---|
| lg_sicher_b0.1 | 1.078 | 1.44 | 4 | – | nicht erfüllt |
| lg_sicher_b0.2 | 1.106 | 1.37 | 3 | – | nicht erfüllt |
| lg_sicher_v0.5 | 1.062 | 1.17 | 0 | 1.60 | nicht erfüllt |
| lg_sicher_v0.5_b0.1 | 1.091 | 1.22 | 0 | 1.46 | nicht erfüllt |
| lg_sicher_v0.5_b0.2 | 0.937 | 1.17 | 0 | – | **erfüllt** |

Kleinstes SGM-Verhältnis zu lg (Sieger für Schritt 4 nach Protokoll): **lg_sicher_v0.5_b0.2** (0.937).

**Gleiche Batchgröße** (Kontrolle zu M4): jede Kontrolle lg_b<β> gegen lg (reiner Batcheffekt) und jeder λ̄-Arm mit Batch β gegen lg_b<β> (λ̄-Beitrag bei gleichem Batch). Verhältnis < 1 = schneller.

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Instanzen > 1,25 | schneller / langsamer |
|---|---|--:|--:|--:|--:|
| lg_b0.1 | lg | 1.070 | 1.24 | 0 | 1 / 4 |
| lg_b0.2 | lg | 1.106 | 1.31 | 1 | 0 / 5 |
| lg_sicher_b0.1 | lg_b0.1 | 1.007 | 1.33 | 2 | 1 / 5 |
| lg_sicher_v0.5_b0.1 | lg_b0.1 | 1.020 | 1.13 | 0 | 2 / 3 |
| lg_sicher_b0.2 | lg_b0.2 | 1.000 | 1.26 | 1 | 1 / 5 |
| lg_sicher_v0.5_b0.2 | lg_b0.2 | 0.847 | 1.06 | 0 | 4 / 2 |

## Zusammenfassung je Arm

| Arm | Gruppe | Zeit bis 1 % (SGM, s) | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | MILPs bis 1 % (Median) | MILPs gesamt (Mittel) |
|---|---|--:|--:|--:|---|--:|--:|
| lg | alle | 1147 | 5/6 | 0.40 % | 3.2 / 0.6 / 0.4 | 4999 | 7622 |
| lg | |S| = 50 | 872 | 1/2 | 0.65 % | 1.7 / 0.7 / 0.6 | 1117 | 3891 |
| lg | |S| = 200 | 1314 | 4/4 | 0.28 % | 3.9 / 0.5 / 0.3 | 5033 | 9488 |
| lg_b0.1 | alle | 1227 | 5/6 | 0.48 % | 3.2 / 0.7 / 0.5 | 5138 | 8247 |
| lg_b0.1 | |S| = 50 | 891 | 1/2 | 0.80 % | 1.8 / 0.9 / 0.8 | 1275 | 4629 |
| lg_b0.1 | |S| = 200 | 1439 | 4/4 | 0.31 % | 3.9 / 0.6 / 0.3 | 5216 | 10056 |
| lg_b0.2 | alle | 1268 | 5/6 | 0.41 % | 3.7 / 0.7 / 0.4 | 5561 | 7745 |
| lg_b0.2 | |S| = 50 | 948 | 1/2 | 0.62 % | 2.0 / 0.7 / 0.6 | 1384 | 4422 |
| lg_b0.2 | |S| = 200 | 1466 | 4/4 | 0.31 % | 4.6 / 0.7 / 0.3 | 5565 | 9406 |
| lg_sicher_b0.1 | alle | 1236 | 6/6 | 0.38 % | 4.0 / 0.8 / 0.4 | 5214 | 7295 |
| lg_sicher_b0.1 | |S| = 50 | 641 | 2/2 | 0.48 % | 2.2 / 0.5 / 0.5 | 2670 | 3720 |
| lg_sicher_b0.1 | |S| = 200 | 1714 | 4/4 | 0.32 % | 4.9 / 0.9 / 0.3 | 5755 | 9082 |
| lg_sicher_b0.2 | alle | 1268 | 6/6 | 0.32 % | 4.1 / 0.9 / 0.3 | 5250 | 8312 |
| lg_sicher_b0.2 | |S| = 50 | 710 | 2/2 | 0.47 % | 2.0 / 0.5 / 0.5 | 2980 | 4524 |
| lg_sicher_b0.2 | |S| = 200 | 1692 | 4/4 | 0.25 % | 5.2 / 1.0 / 0.2 | 5982 | 10207 |
| lg_sicher_v0.5 | alle | 1217 | 5/6 | 0.54 % | 2.7 / 0.8 / 0.5 | 4263 | 6368 |
| lg_sicher_v0.5 | |S| = 50 | 894 | 1/2 | 0.99 % | 1.7 / 1.0 / 1.0 | 889 | 2982 |
| lg_sicher_v0.5 | |S| = 200 | 1420 | 4/4 | 0.31 % | 3.3 / 0.7 / 0.3 | 4328 | 8060 |
| lg_sicher_v0.5_b0.1 | alle | 1251 | 5/6 | 0.49 % | 3.2 / 0.8 / 0.5 | 4478 | 6897 |
| lg_sicher_v0.5_b0.1 | |S| = 50 | 904 | 1/2 | 0.87 % | 2.0 / 0.9 / 0.9 | 915 | 3684 |
| lg_sicher_v0.5_b0.1 | |S| = 200 | 1472 | 4/4 | 0.30 % | 3.8 / 0.7 / 0.3 | 4631 | 8503 |
| lg_sicher_v0.5_b0.2 | alle | 1074 | 6/6 | 0.30 % | 3.1 / 0.6 / 0.3 | 4672 | 7422 |
| lg_sicher_v0.5_b0.2 | |S| = 50 | 589 | 2/2 | 0.38 % | 1.6 / 0.5 / 0.4 | 2759 | 4339 |
| lg_sicher_v0.5_b0.2 | |S| = 200 | 1449 | 4/4 | 0.26 % | 3.9 / 0.7 / 0.3 | 5066 | 8964 |

## Zeit bis 1 % (s)

| Instanz | lg | lg_b0.1 | lg_b0.2 | lg_sicher_b0.1 | lg_sicher_b0.2 | lg_sicher_v0.5 | lg_sicher_v0.5_b0.1 | lg_sicher_v0.5_b0.2 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 206 | 215 | 244 | 274 | 259 | 216 | 221 | 242 |
| sslp1_50_40_50 | – | – | – | 1481 | 1915 | – | – | 1413 |
| sslp3_20_100_200 | 1313 | 1429 | 1374 | 1900 | 1733 | 1353 | 1526 | 1452 |
| sslp3_30_70_200 | 1563 | 1528 | 1566 | 1838 | 1810 | 1606 | 1521 | 1652 |
| sslp3_40_50_200 | 1534 | 1664 | 1719 | 1926 | 2012 | 1793 | 1877 | 1661 |
| sslp3_50_40_200 | 948 | 1180 | 1248 | 1282 | 1300 | 1044 | 1076 | 1107 |

## MILPs bis 1 % (uhrunabhängig)

| Instanz | lg | lg_b0.1 | lg_b0.2 | lg_sicher_b0.1 | lg_sicher_b0.2 | lg_sicher_v0.5 | lg_sicher_v0.5_b0.1 | lg_sicher_v0.5_b0.2 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 1117 | 1275 | 1384 | 1166 | 1344 | 889 | 915 | 1231 |
| sslp1_50_40_50 | – | – | – | 4173 | 4615 | – | – | 4287 |
| sslp3_20_100_200 | 5067 | 5138 | 5561 | 5949 | 6677 | 4392 | 4784 | 5194 |
| sslp3_30_70_200 | 4999 | 4919 | 5141 | 5561 | 5215 | 4263 | 4478 | 4938 |
| sslp3_40_50_200 | 6547 | 7460 | 7304 | 6841 | 7085 | 5344 | 6149 | 6746 |
| sslp3_50_40_200 | 4217 | 5295 | 5569 | 4868 | 5286 | 3590 | 4323 | 4406 |

## Lücke 600 / 1800 / 3600 s (%)

| Instanz | lg | lg_b0.1 | lg_b0.2 | lg_sicher_b0.1 | lg_sicher_b0.2 | lg_sicher_v0.5 | lg_sicher_v0.5_b0.1 | lg_sicher_v0.5_b0.2 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 0.22 / 0.22 / 0.22 | 0.33 / 0.22 / 0.22 | 0.19 / 0.10 / 0.10 | 0.19 / 0.18 / 0.18 | 0.09 / 0.08 / 0.08 | 0.26 / 0.26 / 0.26 | 0.18 / 0.18 / 0.18 | 0.12 / 0.10 / 0.10 |
| sslp1_50_40_50 | 3.25 / 1.19 / 1.08 | 3.36 / 1.50 / 1.39 | 3.75 / 1.31 / 1.13 | 4.27 / 0.90 / 0.78 | 3.93 / 1.02 / 0.85 | 3.13 / 1.73 / 1.73 | 3.75 / 1.66 / 1.57 | 3.02 / 0.80 / 0.65 |
| sslp3_20_100_200 | 2.86 / 0.68 / 0.59 | 2.99 / 0.80 / 0.78 | 3.24 / 0.78 / 0.77 | 3.94 / 1.06 / 0.81 | 4.58 / 0.96 / 0.52 | 2.50 / 0.78 / 0.77 | 2.94 / 0.84 / 0.78 | 3.22 / 0.82 / 0.78 |
| sslp3_30_70_200 | 3.87 / 0.74 / 0.43 | 4.00 / 0.73 / 0.42 | 4.65 / 0.78 / 0.39 | 4.50 / 1.03 / 0.48 | 4.95 / 1.04 / 0.46 | 3.32 / 0.82 / 0.47 | 3.53 / 0.75 / 0.38 | 3.96 / 0.82 / 0.23 |
| sslp3_40_50_200 | 5.84 / 0.56 / 0.09 | 5.78 / 0.78 / 0.03 | 6.95 / 0.77 / 0.08 | 7.75 / 1.31 / 0.01 | 7.58 / 1.56 / 0.01 | 4.78 / 0.99 / -0.00 | 6.25 / 1.07 / 0.02 | 5.43 / 0.67 / 0.02 |
| sslp3_50_40_200 | 2.95 / 0.10 / 0.00 | 2.99 / 0.21 / 0.01 | 3.66 / 0.49 / -0.00 | 3.32 / 0.23 / -0.00 | 3.69 / 0.45 / -0.00 | 2.43 / 0.31 / -0.00 | 2.35 / 0.18 / -0.00 | 3.14 / 0.32 / 0.00 |

## Runden bzw. Iterationen / Abbruch / Ende (s) / Endlücke (%)

| Instanz | lg | lg_b0.1 | lg_b0.2 | lg_sicher_b0.1 | lg_sicher_b0.2 | lg_sicher_v0.5 | lg_sicher_v0.5_b0.1 | lg_sicher_v0.5_b0.2 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 346 / kein_cut / 524 / 0.22 | 272 / kein_cut / 780 / 0.22 | 155 / kein_cut / 856 / 0.10 | 150 / kein_cut / 656 / 0.18 | 169 / kein_cut / 880 / 0.08 | 215 / kein_cut / 498 / 0.26 | 142 / kein_cut / 544 / 0.18 | 137 / kein_cut / 877 / 0.10 |
| sslp1_50_40_50 | 547 / kein_cut / 3337 / 1.08 | 311 / kein_cut / 3082 / 1.39 | 165 / zeit / 3600 / 1.13 | 208 / zeit / 3606 / 0.78 | 129 / zeit / 3600 / 0.85 | 373 / kein_cut / 1601 / 1.73 | 281 / kein_cut / 2808 / 1.57 | 136 / zeit / 3600 / 0.65 |
| sslp3_20_100_200 | 327 / kein_cut / 2280 / 0.59 | 146 / kein_cut / 2004 / 0.78 | 86 / kein_cut / 1963 / 0.77 | 128 / kein_cut / 2478 / 0.81 | 101 / kein_cut / 2848 / 0.52 | 197 / kein_cut / 2025 / 0.77 | 119 / kein_cut / 2206 / 0.78 | 87 / kein_cut / 2171 / 0.78 |
| sslp3_30_70_200 | 488 / kein_cut / 3159 / 0.43 | 212 / kein_cut / 2897 / 0.42 | 115 / kein_cut / 2961 / 0.39 | 197 / kein_cut / 3003 / 0.48 | 117 / kein_cut / 3171 / 0.46 | 332 / kein_cut / 2943 / 0.47 | 193 / kein_cut / 3022 / 0.38 | 97 / kein_cut / 3302 / 0.23 |
| sslp3_40_50_200 | 226 / zeit / 3600 / 0.09 | 101 / zeit / 3600 / 0.03 | 58 / zeit / 3600 / 0.08 | 113 / zeit / 3600 / 0.01 | 37 / zeit / 3600 / 0.00 | 203 / kein_cut / 3433 / -0.00 | 81 / zeit / 3600 / 0.02 | 57 / zeit / 3600 / 0.02 |
| sslp3_50_40_200 | 191 / kein_cut / 2256 / 0.00 | 220 / kein_cut / 3488 / 0.01 | 72 / kein_cut / 2837 / -0.00 | 69 / kein_cut / 2539 / -0.00 | 44 / kein_cut / 2945 / -0.00 | 169 / kein_cut / 2681 / -0.00 | 82 / kein_cut / 2448 / -0.00 | 42 / kein_cut / 2457 / 0.00 |

## Zeitaufteilung (s, Summe über Instanzen)

| Arm | Gruppe | MILP-Zeit | davon Mittel-Phase | Auswahl-MIP | Cut-LP | Benders | Master |
|---|---|--:|--:|--:|--:|--:|--:|
| lg | alle | 12620 | 0 | 2159 | 89 | 135 | 24 |
| lg | |S| = 50 | 1900 | 0 | 1867 | 20 | 31 | 6 |
| lg | |S| = 200 | 10719 | 0 | 292 | 69 | 104 | 18 |
| lg_b0.1 | alle | 13425 | 0 | 2022 | 98 | 140 | 15 |
| lg_b0.1 | |S| = 50 | 2045 | 0 | 1712 | 23 | 34 | 3 |
| lg_b0.1 | |S| = 200 | 11379 | 0 | 310 | 76 | 106 | 12 |
| lg_b0.2 | alle | 13082 | 0 | 2384 | 87 | 135 | 9 |
| lg_b0.2 | |S| = 50 | 2210 | 0 | 2150 | 20 | 33 | 2 |
| lg_b0.2 | |S| = 200 | 10872 | 0 | 234 | 67 | 101 | 6 |
| lg_sicher_b0.1 | alle | 13243 | 3970 | 2322 | 58 | 121 | 16 |
| lg_sicher_b0.1 | |S| = 50 | 2049 | 486 | 2131 | 14 | 29 | 3 |
| lg_sicher_b0.1 | |S| = 200 | 11194 | 3484 | 191 | 45 | 92 | 13 |
| lg_sicher_b0.2 | alle | 14166 | 2842 | 2516 | 78 | 139 | 10 |
| lg_sicher_b0.2 | |S| = 50 | 2133 | 326 | 2257 | 18 | 33 | 2 |
| lg_sicher_b0.2 | |S| = 200 | 12033 | 2515 | 260 | 61 | 106 | 8 |
| lg_sicher_v0.5 | alle | 12211 | 2966 | 633 | 56 | 121 | 21 |
| lg_sicher_v0.5 | |S| = 50 | 1583 | 333 | 441 | 11 | 28 | 4 |
| lg_sicher_v0.5 | |S| = 200 | 10628 | 2634 | 193 | 45 | 93 | 17 |
| lg_sicher_v0.5_b0.1 | alle | 12756 | 2450 | 1545 | 67 | 120 | 13 |
| lg_sicher_v0.5_b0.1 | |S| = 50 | 1873 | 288 | 1382 | 16 | 30 | 3 |
| lg_sicher_v0.5_b0.1 | |S| = 200 | 10882 | 2162 | 164 | 51 | 89 | 10 |
| lg_sicher_v0.5_b0.2 | alle | 13286 | 1727 | 2395 | 75 | 126 | 9 |
| lg_sicher_v0.5_b0.2 | |S| = 50 | 2203 | 210 | 2182 | 19 | 33 | 2 |
| lg_sicher_v0.5_b0.2 | |S| = 200 | 11083 | 1517 | 213 | 56 | 93 | 7 |

## λ̄-Phase je Arm (Summe über Instanzen)

Unbearbeitete Szenarien = λ̄-Kandidaten; davon sicher ausgelassen (Vorhersage ≤ tol), durch Auswahl ausgelassen (M2/M3), MILP gelöst; MILP ohne Lösung (nur mit kurzem Limit); eingefügt = verletzt; Zeitanteil der λ̄-MILPs an der MILP-Zeit; echte/vorhergesagte Verletzung bei positiver Vorhersage (1 = Schranke exakt, kleiner = schwächere ObjBound, etwa unter M1).

| Arm | Kandidaten | sicher aus | Auswahl aus | λ̄-MILPs | ohne Lösung | eingefügt | Zeitanteil | s je λ̄-MILP | echt/vorhergesagt (Median) |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| lg_sicher_b0.1 | 105059 | 92658 | 0 | 12401 | 0 | 12117 | 30% | 0.320 | 1.00 |
| lg_sicher_b0.2 | 57658 | 48285 | 0 | 9373 | 0 | 9183 | 20% | 0.303 | 0.96 |
| lg_sicher_v0.5 | 195604 | 180887 | 7186 | 7531 | 0 | 7156 | 24% | 0.394 | 0.90 |
| lg_sicher_v0.5_b0.1 | 102266 | 89373 | 6342 | 6551 | 0 | 6434 | 19% | 0.374 | 0.93 |
| lg_sicher_v0.5_b0.2 | 54959 | 45488 | 4677 | 4794 | 0 | 4741 | 13% | 0.360 | 0.92 |
