# Orakel-Online-Test: Ergebnis

Lauf `20261202-170625_zentriert`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Pool 36. Uhr in den Orakel-Armen ohne Orakelzeit. Lücke in % zu z* (C&L `_BnC.txt`), Zeiten in Wirtszeit.

Arme: cl = C&L-Nachbau; orakel = λ* als Start und 11. Richtung; richtung = λ* nur als 11. Richtung (erstes MILP wie C&L); zentriert = zentrierte Suche Z3 um λ*; Suffix _s<σ> = λ* gestört mit σ im slog-Raum (Huber im Mittel ≈ 0,005 / 0,03 / 0,12 / 0,43 bei σ = 0,1 / 0,25 / 0,5 / 1).

## Zusammenfassung je Arm

Vorab-Regel je Orakel-Arm gegen cl: Gewinn, wenn auf mindestens 3 der 4 Instanzen 1 % früher und das verschobene geometrische Mittel der Zeit bis 1 % (Shift 10 s, nicht erreicht = 3.600 s) um mindestens 25 % sinkt.

| Arm | Zeit bis 1 % (SGM, s) | früher als cl | Senkung | Regel | 1 % erreicht | mittlere Endlücke | s je MILP (Mittel) | MILPs bis 1 % zu cl (geom.) | Huber der Störung | Startcut behalten (Runde ≥ 2) | h_start/h* (Runde ≥ 2, Median) | Gewicht λ' im Cut (Runde ≥ 2, Median) | Orakelzeit (Wand, s) |
|---|--:|--:|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| cl | 1002 | – | – | – | 4/4 | 0.54 % | 0.216 | 1.00 | – | – | – | – | 0 |
| orakel | 544 | 3/4 | 46 % | **Gewinn** | 4/4 | 0.00 % | 0.518 | 0.23 | – | 0.92 | 1.00 | 1.00 | 36598 |
| orakel_s0.1 | 980 | 2/4 | 2 % | kein Gewinn | 4/4 | 0.20 % | 0.370 | 0.67 | 0.00 | 0.16 | 0.05 | 0.22 | 39846 |
| orakel_s0.3 | 1286 | 1/4 | -28 % | kein Gewinn | 2/4 | 0.59 % | 0.242 | – | 0.04 | 0.02 | -1.29 | 0.03 | 41540 |
| zentriert | 408 | 4/4 | 59 % | **Gewinn** | 4/4 | 0.00 % | 0.712 | 0.10 | – | 0.91 | 1.00 | – | 32930 |
| zentriert_s0.1 | 707 | 3/4 | 29 % | **Gewinn** | 4/4 | 0.15 % | 0.501 | 0.35 | 0.00 | 0.34 | -0.14 | – | 41640 |
| zentriert_s0.3 | 910 | 2/4 | 9 % | kein Gewinn | 4/4 | 0.48 % | 0.342 | 0.63 | 0.04 | 0.11 | -1.91 | – | 42373 |

## Vorab-Regel Stufe 2 (zentrierte Suche gegen bisherigen Ansatz)

| Kriterium | Wert | erfüllt |
|---|---|---|
| Robustheit: zentriert_s0.1 gegen cl (≥ 3/4 früher, SGM −25 %) | 3/4 früher, 29 % | ja |
| Robustheit: SGM zentriert_s0.1 < orakel_s0.1 | 707 gegen 980 s | ja |
| Nichtunterlegenheit: SGM zentriert ≤ 1,10 · orakel (σ = 0) | 408 gegen 544 s (0.75) | ja |

**Ergebnis: die zentrierte Suche ersetzt den bisherigen Ansatz.**

Umzentrierungen je Separation (Mittel): zentriert: 0.07, zentriert_s0.1: 1.41, zentriert_s0.3: 2.26

## Zeit bis 1 % (s, Wirtszeit)

| Instanz | cl | orakel | orakel_s0.1 | orakel_s0.3 | zentriert | zentriert_s0.1 | zentriert_s0.3 |
|---|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 317 | 358 | 464 | 331 | 220 | 400 | 346 |
| sslp2_30_70_50 | 1259 | 606 | 1306 | – | 483 | 1113 | 1393 |
| sslp3_40_50_50 | 916 | 538 | 819 | 625 | 416 | 501 | 742 |
| sslp1_50_40_50 | 2718 | 748 | 1846 | – | 621 | 1112 | 1893 |

## Wirts-MILPs bis 1 % (uhrunabhängig)

| Instanz | cl | orakel | orakel_s0.1 | orakel_s0.3 | zentriert | zentriert_s0.1 | zentriert_s0.3 |
|---|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 2012 | 1229 | 2170 | 2172 | 450 | 1373 | 1997 |
| sslp2_30_70_50 | 3944 | 956 | 3167 | – | 502 | 2001 | 3338 |
| sslp3_40_50_50 | 5858 | 682 | 2203 | 2887 | 352 | 1024 | 2078 |
| sslp1_50_40_50 | 7661 | 1313 | 4755 | – | 503 | 1861 | 3951 |

## Lücke nach Runde 3 / 5 / 10 (%, uhrunabhängig)

| Instanz | cl | orakel | orakel_s0.1 | orakel_s0.3 | zentriert | zentriert_s0.1 | zentriert_s0.3 |
|---|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 11.4 / 5.6 / 1.0 | 12.2 / 5.8 / 1.0 | 13.5 / 7.6 / 1.0 | 13.2 / 5.3 / 1.0 | 8.9 / 4.3 / 0.2 | 9.2 / 6.2 / 1.5 | 11.7 / 7.4 / 1.3 |
| sslp2_30_70_50 | 21.2 / 12.4 / 4.7 | 7.2 / 5.2 / 0.6 | 16.1 / 9.7 / 2.9 | 19.6 / 11.9 / 3.8 | 10.2 / 6.7 / 0.3 | 9.9 / 7.7 / 2.6 | 16.5 / 10.2 / 3.7 |
| sslp3_40_50_50 | 21.7 / 15.6 / 6.7 | 12.4 / 2.6 / 0.0 | 14.9 / 7.3 / 0.4 | 16.1 / 9.8 / 1.4 | 2.0 / 1.2 / 0.0 | 6.5 / 5.0 / 0.9 | 13.3 / 8.1 / 1.8 |
| sslp1_50_40_50 | 29.9 / 18.1 / 9.1 | 7.0 / 5.5 / 0.1 | 14.5 / 8.6 / 2.7 | 26.0 / 18.1 / 6.2 | 5.0 / 1.1 / 0.0 | 10.4 / 6.7 / 2.0 | 19.0 / 12.7 / 4.6 |

## Runden bis Abbruch / Endlücke (%)

| Instanz | cl | orakel | orakel_s0.1 | orakel_s0.3 | zentriert | zentriert_s0.1 | zentriert_s0.3 |
|---|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 15 / 0.10 | 15 / 0.00 | 16 / 0.01 | 15 / 0.05 | 13 / 0.00 | 18 / 0.01 | 17 / 0.10 |
| sslp2_30_70_50 | 21 / 0.86 | 14 / 0.00 | 18 / 0.44 | 18 / 1.05 | 13 / 0.00 | 20 / 0.28 | 19 / 0.87 |
| sslp3_40_50_50 | 20 / 0.22 | 11 / 0.00 | 13 / 0.03 | 15 / 0.05 | 10 / 0.00 | 14 / 0.01 | 17 / 0.01 |
| sslp1_50_40_50 | 24 / 1.00 | 12 / 0.01 | 18 / 0.32 | 19 / 1.21 | 10 / 0.01 | 16 / 0.30 | 19 / 0.95 |

## MILPs je Separation / s je MILP

| Instanz | cl | orakel | orakel_s0.1 | orakel_s0.3 | zentriert | zentriert_s0.1 | zentriert_s0.3 |
|---|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 3.45 / 0.177 | 2.18 / 0.314 | 3.93 / 0.244 | 4.25 / 0.167 | 1.28 / 0.384 | 2.72 / 0.309 | 3.36 / 0.188 |
| sslp2_30_70_50 | 3.84 / 0.311 | 2.24 / 0.629 | 4.15 / 0.443 | 4.36 / 0.315 | 1.47 / 0.824 | 2.94 / 0.571 | 3.69 / 0.410 |
| sslp3_40_50_50 | 6.71 / 0.182 | 2.59 / 0.567 | 4.75 / 0.406 | 5.39 / 0.253 | 2.43 / 0.600 | 2.69 / 0.549 | 3.87 / 0.394 |
| sslp1_50_40_50 | 6.38 / 0.194 | 2.97 / 0.560 | 6.17 / 0.387 | 6.90 / 0.231 | 1.78 / 1.040 | 3.02 / 0.574 | 4.18 / 0.378 |

Kontrolle der Last: „s je MILP“ von cl sollte nahe am Lauf vom 30.11. liegen (0,19–0,29 s); MILPs bei λ* sind in sich teurer (Lauf 30.11.: 0,32–0,64 s).
