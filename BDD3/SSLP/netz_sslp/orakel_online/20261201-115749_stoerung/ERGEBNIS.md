# Orakel-Online-Test: Ergebnis

Lauf `20261201-115749_stoerung`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Pool 2. Uhr in den Orakel-Armen ohne Orakelzeit. Lücke in % zu z* (C&L `_BnC.txt`), Zeiten in Wirtszeit.

Arme: cl = C&L-Nachbau; orakel = λ* als Start und 11. Richtung; orakel_s<σ> = λ* gestört mit σ im slog-Raum (Huber im Mittel ≈ 0,03 / 0,12 / 0,43 / 0,78 bei σ = 0,25 / 0,5 / 1 / 1,5).

## Zusammenfassung je Arm

Vorab-Regel je Orakel-Arm gegen cl: Gewinn, wenn auf mindestens 3 der 4 Instanzen 1 % früher und das verschobene geometrische Mittel der Zeit bis 1 % (Shift 10 s, nicht erreicht = 3.600 s) um mindestens 25 % sinkt.

| Arm | Zeit bis 1 % (SGM, s) | früher als cl | Senkung | Regel | 1 % erreicht | mittlere Endlücke | s je MILP (Mittel) | Huber der Störung | Startcut behalten (Runde ≥ 2) | h_start/h* (Runde ≥ 2, Median) | Orakelzeit (Wand, s) |
|---|--:|--:|--:|---|--:|--:|--:|--:|--:|--:|--:|
| cl | 1052 | – | – | – | 4/4 | 0.54 % | 0.228 | – | – | – | 0 |
| orakel_s0.1 | 989 | 2/4 | 6 % | kein Gewinn | 4/4 | 0.20 % | 0.374 | 0.00 | 0.16 | 0.05 | 31851 |
| orakel_s0.25 | 1136 | 1/4 | -8 % | kein Gewinn | 3/4 | 0.48 % | 0.264 | 0.03 | 0.03 | -1.08 | 41359 |
| orakel_s0.5 | 1077 | 2/4 | -2 % | kein Gewinn | 3/4 | 0.48 % | 0.245 | 0.12 | 0.00 | -3.87 | 43717 |
| orakel_s1 | 1410 | 2/4 | -34 % | kein Gewinn | 2/4 | 0.68 % | 0.198 | 0.42 | 0.00 | -8.47 | 40986 |

## Zeit bis 1 % (s, Wirtszeit)

| Instanz | cl | orakel_s0.1 | orakel_s0.25 | orakel_s0.5 | orakel_s1 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 372 | 471 | 377 | 390 | 333 |
| sslp2_30_70_50 | 1272 | 1320 | 1497 | 1209 | – |
| sslp3_40_50_50 | 903 | 848 | 808 | 784 | 898 |
| sslp1_50_40_50 | 2834 | 1802 | – | – | – |

## Wirts-MILPs bis 1 % (uhrunabhängig)

| Instanz | cl | orakel_s0.1 | orakel_s0.25 | orakel_s0.5 | orakel_s1 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 2012 | 2170 | 2121 | 2414 | 2416 |
| sslp2_30_70_50 | 3944 | 3167 | 4382 | 3815 | – |
| sslp3_40_50_50 | 5858 | 2203 | 2981 | 3149 | 4518 |
| sslp1_50_40_50 | 7661 | 4755 | – | – | – |

## Lücke nach Runde 3 / 5 / 10 (%, uhrunabhängig)

| Instanz | cl | orakel_s0.1 | orakel_s0.25 | orakel_s0.5 | orakel_s1 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 11.4 / 5.6 / 1.0 | 13.5 / 7.6 / 1.0 | 12.9 / 5.5 / 1.0 | 12.7 / 6.7 / 1.2 | 12.2 / 6.0 / 0.8 |
| sslp2_30_70_50 | 21.2 / 12.4 / 4.7 | 16.1 / 9.7 / 2.9 | 20.1 / 12.1 / 4.4 | 19.8 / 11.7 / 3.1 | 18.0 / 9.8 / 3.4 |
| sslp3_40_50_50 | 21.7 / 15.6 / 6.7 | 14.9 / 7.3 / 0.4 | 14.9 / 8.7 / 1.3 | 16.4 / 9.1 / 1.1 | 16.2 / 9.2 / 1.8 |
| sslp1_50_40_50 | 29.9 / 18.1 / 9.1 | 14.5 / 8.6 / 2.7 | 21.6 / 13.6 / 5.0 | 27.1 / 16.7 / 5.0 | 32.2 / 21.1 / 6.5 |

## Runden bis Abbruch / Endlücke (%)

| Instanz | cl | orakel_s0.1 | orakel_s0.25 | orakel_s0.5 | orakel_s1 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 15 / 0.10 | 16 / 0.01 | 16 / 0.04 | 17 / 0.02 | 14 / 0.16 |
| sslp2_30_70_50 | 21 / 0.86 | 18 / 0.44 | 20 / 0.82 | 19 / 0.71 | 17 / 1.25 |
| sslp3_40_50_50 | 20 / 0.22 | 13 / 0.03 | 15 / 0.04 | 15 / 0.01 | 16 / 0.08 |
| sslp1_50_40_50 | 24 / 1.00 | 18 / 0.32 | 19 / 1.03 | 19 / 1.18 | 21 / 1.23 |

## MILPs je Separation / s je MILP

| Instanz | cl | orakel_s0.1 | orakel_s0.25 | orakel_s0.5 | orakel_s1 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 3.45 / 0.212 | 3.93 / 0.248 | 4.29 / 0.199 | 4.20 / 0.184 | 4.61 / 0.158 |
| sslp2_30_70_50 | 3.84 / 0.314 | 4.15 / 0.448 | 4.55 / 0.339 | 4.33 / 0.318 | 4.93 / 0.246 |
| sslp3_40_50_50 | 6.71 / 0.183 | 4.75 / 0.424 | 5.53 / 0.313 | 5.81 / 0.282 | 7.02 / 0.223 |
| sslp1_50_40_50 | 6.38 / 0.204 | 6.17 / 0.375 | 7.39 / 0.206 | 6.55 / 0.197 | 7.40 / 0.164 |

Kontrolle der Last: „s je MILP“ von cl sollte nahe am Lauf vom 30.11. liegen (0,19–0,29 s); MILPs bei λ* sind in sich teurer (Lauf 30.11.: 0,32–0,64 s).
