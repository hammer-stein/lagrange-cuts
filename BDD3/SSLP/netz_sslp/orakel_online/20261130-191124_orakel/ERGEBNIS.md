# Orakel-Online-Test: Ergebnis

Lauf `20261130-191124_orakel`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Pool 12. Uhr in den Orakel-Armen ohne Orakelzeit. Lücke in % zu z* (C&L `_BnC.txt`), Zeiten in Wirtszeit.

Arme: cl = C&L-Nachbau; orakel = λ* als Start und 11. Richtung; orakel_s<σ> = λ* gestört mit σ im slog-Raum (Huber im Mittel ≈ 0,03 / 0,12 / 0,43 / 0,78 bei σ = 0,25 / 0,5 / 1 / 1,5).

## Zusammenfassung je Arm

Vorab-Regel je Orakel-Arm gegen cl: Gewinn, wenn auf mindestens 3 der 4 Instanzen 1 % früher und das verschobene geometrische Mittel der Zeit bis 1 % (Shift 10 s, nicht erreicht = 3.600 s) um mindestens 25 % sinkt.

| Arm | Zeit bis 1 % (SGM, s) | früher als cl | Senkung | Regel | 1 % erreicht | mittlere Endlücke | s je MILP (Mittel) | Huber der Störung | Startcut behalten (Runde ≥ 2) | h_start/h* (Runde ≥ 2, Median) | Orakelzeit (Wand, s) |
|---|--:|--:|--:|---|--:|--:|--:|--:|--:|--:|--:|
| cl | 1020 | – | – | – | 4/4 | 0.54 % | 0.222 | – | – | – | 0 |
| orakel | 565 | 4/4 | 45 % | **Gewinn** | 4/4 | 0.00 % | 0.539 | – | 0.92 | 1.00 | 2550 |

## Zeit bis 1 % (s, Wirtszeit)

| Instanz | cl | orakel |
|---|--:|--:|
| sslp1_20_100_50 | 361 | 353 |
| sslp2_30_70_50 | 1184 | 585 |
| sslp3_40_50_50 | 999 | 578 |
| sslp1_50_40_50 | 2501 | 849 |

## Wirts-MILPs bis 1 % (uhrunabhängig)

| Instanz | cl | orakel |
|---|--:|--:|
| sslp1_20_100_50 | 2012 | 1229 |
| sslp2_30_70_50 | 3944 | 956 |
| sslp3_40_50_50 | 5858 | 682 |
| sslp1_50_40_50 | 7661 | 1313 |

## Lücke nach Runde 3 / 5 / 10 (%, uhrunabhängig)

| Instanz | cl | orakel |
|---|--:|--:|
| sslp1_20_100_50 | 11.4 / 5.6 / 1.0 | 12.2 / 5.8 / 1.0 |
| sslp2_30_70_50 | 21.2 / 12.4 / 4.7 | 7.2 / 5.2 / 0.6 |
| sslp3_40_50_50 | 21.7 / 15.6 / 6.7 | 12.4 / 2.6 / 0.0 |
| sslp1_50_40_50 | 29.9 / 18.1 / 9.1 | 7.0 / 5.5 / 0.1 |

## Runden bis Abbruch / Endlücke (%)

| Instanz | cl | orakel |
|---|--:|--:|
| sslp1_20_100_50 | 15 / 0.10 | 15 / 0.00 |
| sslp2_30_70_50 | 21 / 0.86 | 14 / 0.00 |
| sslp3_40_50_50 | 20 / 0.22 | 11 / 0.00 |
| sslp1_50_40_50 | 24 / 1.00 | 12 / 0.00 |

## MILPs je Separation / s je MILP

| Instanz | cl | orakel |
|---|--:|--:|
| sslp1_20_100_50 | 3.45 / 0.210 | 2.18 / 0.316 |
| sslp2_30_70_50 | 3.84 / 0.292 | 2.24 / 0.603 |
| sslp3_40_50_50 | 6.71 / 0.197 | 2.45 / 0.640 |
| sslp1_50_40_50 | 6.38 / 0.189 | 3.07 / 0.597 |

Kontrolle der Last: „s je MILP“ von cl sollte nahe am Lauf vom 30.11. liegen (0,19–0,29 s); MILPs bei λ* sind in sich teurer (Lauf 30.11.: 0,32–0,64 s).
