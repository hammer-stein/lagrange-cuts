# NRLS ohne Netz: zentrierte Suche um λ̄ gegen RLS

Lauf `20261207-183940_mittel`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Zeitlimit 3600 s (Wirtsuhr), höchstens 48 Läufe gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). Hauptgröße: Zeit bis 1 % Lücke, nicht erreicht = 3.600 s; SGM mit Shift 10 s; Einzelverhältnis = (t_mittel + 10) / (t_cl + 10).

Arme: cl = RLS (`RstrMIP_K10_d0.5_early`); mittel = RLS-Gerüst mit zentrierter Suche Z3 um λ̄_s (Mittel der letzten Lagrange-Cut-Steigungen der anderen Szenarien).

## Vorab-Regel

Über alle Instanzen des Laufs: **Gewinn**, wenn SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller und kein Einzelverhältnis > 1,25; **kein Schaden**, wenn SGM-Verhältnis ≤ 1,00 und kein Einzelverhältnis > 1,25; sonst **Schaden**. Teilgruppen nur beschreibend.

| Gruppe | Instanzen | SGM cl (s) | SGM mittel (s) | SGM-Verhältnis | schlechtestes Einzel | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|--:|--:|--:|--:|--:|--:|--:|---|
| alle (Regel) | 24 | 1563 | 1833 | 1.173 | 2.96 | 9 | 3 / 15 | **Schaden** |
| s50 | 12 | 956 | 1186 | 1.240 | 2.96 | 6 | 2 / 8 | – |
| s200 | 12 | 2549 | 2831 | 1.110 | 1.44 | 3 | 1 / 7 | – |
| test | 4 | 953 | 1381 | 1.450 | 2.96 | 3 | 1 / 3 | – |

Grober Bezug auf den vier Testinstanzen (Orakel-Lauf 02.12.2026, anderer Lauf): RLS 1.002 s, Z3 um λ* 408 s, mit Störung σ 0,1 707 s, σ 0,3 910 s.

## Zusammenfassung je Arm

| Arm | Gruppe | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | MILPs bis 1 % (Median der erreichten) | MILPs je Separation | s je MILP | Abbrüche |
|---|---|--:|--:|---|--:|--:|--:|---|
| cl | s50 | 10/12 | 0.68 % | 2.4 / 0.7 / 0.7 | 3562 | 4.52 | 0.222 | frueh 12 |
| mittel | s50 | 8/12 | 0.74 % | 2.6 / 0.9 / 0.7 | 2764 | 3.63 | 0.281 | frueh 10, zeit 2 |
| cl | s200 | 8/12 | 0.93 % | 9.2 / 3.1 / 1.0 | 9728 | 4.58 | 0.225 | frueh 7, zeit 5 |
| mittel | s200 | 6/12 | 1.21 % | 7.5 / 3.1 / 1.3 | 9942 | 3.74 | 0.264 | frueh 3, zeit 9 |

## Separationen im mittel-Arm

Anteil mit λ̄ als Zentrum; Cut-Anteil und MILPs je Separation mit / ohne λ̄; h am Zentrum / h des Cuts (Median, mit λ̄ und Cut); Anteil, in dem das Zentrum λ̄ selbst der eingefügte Cut ist (keine Umzentrierung); Umzentrierungen je Separation (Mittel).

| Instanz | Separationen | mit λ̄ | Cut-Anteil mit / ohne | MILPs mit / ohne | h(λ̄)/h(Cut) | Zentrum bleibt | Umzentrierungen |
|---|--:|--:|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 997 | 1.00 | 0.99 / 1.00 | 3.06 / 5.00 | -0.34 | 0.25 | 1.38 |
| sslp2_20_100_50 | 1000 | 1.00 | 0.97 / 1.00 | 3.33 / 3.00 | -0.83 | 0.21 | 1.51 |
| sslp3_20_100_50 | 1049 | 1.00 | 1.00 / 1.00 | 3.02 / 3.00 | -0.19 | 0.29 | 1.37 |
| sslp1_30_70_50 | 900 | 1.00 | 0.99 / 1.00 | 3.54 / 3.00 | -0.36 | 0.23 | 1.56 |
| sslp2_30_70_50 | 1150 | 1.00 | 1.00 / 1.00 | 2.53 / 6.00 | 0.26 | 0.37 | 1.11 |
| sslp3_30_70_50 | 1050 | 1.00 | 0.99 / 1.00 | 3.29 / 2.00 | -0.40 | 0.25 | 1.50 |
| sslp1_40_50_50 | 1300 | 1.00 | 0.97 / 1.00 | 3.95 / 4.00 | -0.86 | 0.21 | 1.86 |
| sslp2_40_50_50 | 1247 | 1.00 | 0.95 / 1.00 | 3.92 / 3.00 | -1.33 | 0.19 | 1.83 |
| sslp3_40_50_50 | 1000 | 1.00 | 0.99 / 1.00 | 4.08 / 2.00 | -0.39 | 0.22 | 1.66 |
| sslp1_50_40_50 | 1250 | 1.00 | 0.98 / 1.00 | 4.28 / 8.00 | -0.43 | 0.26 | 1.86 |
| sslp2_50_40_50 | 1250 | 1.00 | 0.98 / 1.00 | 3.87 / 3.00 | -0.93 | 0.21 | 1.82 |
| sslp3_50_40_50 | 1000 | 1.00 | 1.00 / 1.00 | 4.31 / 6.00 | -0.42 | 0.24 | 1.77 |
| sslp1_20_100_200 | 3397 | 1.00 | 0.98 / 1.00 | 3.66 / 4.00 | -1.03 | 0.24 | 1.59 |
| sslp2_20_100_200 | 3363 | 1.00 | 0.96 / 1.00 | 3.70 / 4.00 | -1.46 | 0.22 | 1.63 |
| sslp3_20_100_200 | 3782 | 1.00 | 0.98 / 1.00 | 3.25 / 3.00 | -0.50 | 0.26 | 1.50 |
| sslp1_30_70_200 | 3598 | 1.00 | 0.99 / 1.00 | 3.32 / 3.00 | -0.11 | 0.30 | 1.36 |
| sslp2_30_70_200 | 2894 | 1.00 | 0.99 / 1.00 | 3.52 / 4.00 | -0.03 | 0.31 | 1.46 |
| sslp3_30_70_200 | 3599 | 1.00 | 0.99 / 1.00 | 3.24 / 2.00 | -0.24 | 0.28 | 1.46 |
| sslp1_40_50_200 | 3052 | 1.00 | 0.99 / 1.00 | 3.72 / 3.00 | -0.52 | 0.25 | 1.66 |
| sslp2_40_50_200 | 2951 | 1.00 | 0.98 / 1.00 | 3.94 / 3.00 | -0.18 | 0.29 | 1.61 |
| sslp3_40_50_200 | 3278 | 1.00 | 0.99 / 1.00 | 3.87 / 2.00 | -0.31 | 0.27 | 1.70 |
| sslp1_50_40_200 | 3200 | 1.00 | 0.99 / 1.00 | 3.54 / 8.00 | -0.36 | 0.28 | 1.52 |
| sslp2_50_40_200 | 3427 | 1.00 | 0.99 / 1.00 | 4.61 / 5.00 | -0.42 | 0.26 | 2.01 |
| sslp3_50_40_200 | 3398 | 1.00 | 0.99 / 1.00 | 3.97 / 2.00 | -0.29 | 0.31 | 1.62 |

## Zeit bis 1 % (s, Wirtszeit)

| Instanz | cl | mittel | Einzelverhältnis |
|---|--:|--:|--:|
| sslp1_20_100_50 | 282 | 367 | 1.29 |
| sslp2_20_100_50 | 306 | 440 | 1.42 |
| sslp3_20_100_50 | 433 | 584 | 1.34 |
| sslp1_30_70_50 | 569 | 714 | 1.25 |
| sslp2_30_70_50 | 1211 | – | 2.96 |
| sslp3_30_70_50 | 793 | 885 | 1.12 |
| sslp1_40_50_50 | – | – | 1.00 |
| sslp2_40_50_50 | – | – | 1.00 |
| sslp3_40_50_50 | 914 | 752 | 0.82 |
| sslp1_50_40_50 | 2595 | – | 1.39 |
| sslp2_50_40_50 | 1306 | 1660 | 1.27 |
| sslp3_50_40_50 | 682 | 596 | 0.88 |
| sslp1_20_100_200 | 1344 | 1588 | 1.18 |
| sslp2_20_100_200 | 1507 | 2139 | 1.42 |
| sslp3_20_100_200 | 1930 | 2790 | 1.44 |
| sslp1_30_70_200 | 3096 | – | 1.16 |
| sslp2_30_70_200 | – | – | 1.00 |
| sslp3_30_70_200 | 2486 | 3119 | 1.25 |
| sslp1_40_50_200 | – | – | 1.00 |
| sslp2_40_50_200 | – | – | 1.00 |
| sslp3_40_50_200 | 2735 | 2218 | 0.81 |
| sslp1_50_40_200 | 3465 | – | 1.04 |
| sslp2_50_40_200 | – | – | 1.00 |
| sslp3_50_40_200 | 1568 | 1852 | 1.18 |

## MILPs bis 1 %

| Instanz | cl | mittel | Einzelverhältnis |
|---|--:|--:|--:|
| sslp1_20_100_50 | 2012 | 1992 | 1.29 |
| sslp2_20_100_50 | 1735 | 2303 | 1.42 |
| sslp3_20_100_50 | 2132 | 2482 | 1.34 |
| sslp1_30_70_50 | 2906 | 2729 | 1.25 |
| sslp2_30_70_50 | 3944 | – | 2.96 |
| sslp3_30_70_50 | 3180 | 2800 | 1.12 |
| sslp1_40_50_50 | – | – | 1.00 |
| sslp2_40_50_50 | – | – | 1.00 |
| sslp3_40_50_50 | 5858 | 3292 | 0.82 |
| sslp1_50_40_50 | 7661 | – | 1.39 |
| sslp2_50_40_50 | 5191 | 4337 | 1.27 |
| sslp3_50_40_50 | 4183 | 3318 | 0.88 |
| sslp1_20_100_200 | 8657 | 8998 | 1.18 |
| sslp2_20_100_200 | 7514 | 10032 | 1.42 |
| sslp3_20_100_200 | 8876 | 10531 | 1.44 |
| sslp1_30_70_200 | 13731 | – | 1.16 |
| sslp2_30_70_200 | – | – | 1.00 |
| sslp3_30_70_200 | 9577 | 11101 | 1.25 |
| sslp1_40_50_200 | – | – | 1.00 |
| sslp2_40_50_200 | – | – | 1.00 |
| sslp3_40_50_200 | 15880 | 9631 | 0.81 |
| sslp1_50_40_200 | 14322 | – | 1.04 |
| sslp2_50_40_200 | – | – | 1.00 |
| sslp3_50_40_200 | 9879 | 9853 | 1.18 |

## Lücke bei 600 / 1800 / 3600 s (%)

| Instanz | cl | mittel | Einzelverhältnis |
|---|--:|--:|--:|
| sslp1_20_100_50 | 0.10 / 0.10 / 0.10 | 0.28 / 0.04 / 0.04 | 1.29 |
| sslp2_20_100_50 | 0.44 / 0.44 / 0.44 | 0.63 / 0.20 / 0.20 | 1.42 |
| sslp3_20_100_50 | 0.47 / 0.47 / 0.47 | 0.87 / 0.31 / 0.31 | 1.34 |
| sslp1_30_70_50 | 0.88 / 0.71 / 0.71 | 1.22 / 0.64 / 0.64 | 1.25 |
| sslp2_30_70_50 | 3.13 / 0.86 / 0.86 | 3.44 / 2.00 / 1.86 | 2.96 |
| sslp3_30_70_50 | 1.52 / 0.08 / 0.08 | 2.05 / 0.25 / 0.25 | 1.12 |
| sslp1_40_50_50 | 3.42 / 1.40 / 1.40 | 4.17 / 1.58 / 1.58 | 1.00 |
| sslp2_40_50_50 | 4.64 / 2.27 / 2.27 | 6.06 / 2.20 / 1.75 | 1.00 |
| sslp3_40_50_50 | 2.27 / 0.22 / 0.22 | 1.53 / 0.01 / 0.01 | 0.82 |
| sslp1_50_40_50 | 6.75 / 1.48 / 1.00 | 6.04 / 2.78 / 1.91 | 1.39 |
| sslp2_50_40_50 | 4.54 / 0.60 / 0.60 | 4.38 / 0.90 / 0.35 | 1.27 |
| sslp3_50_40_50 | 1.01 / 0.06 / 0.06 | 0.57 / 0.03 / 0.03 | 0.88 |
| sslp1_20_100_200 | 4.13 / 0.16 / 0.13 | 2.51 / 0.96 / 0.07 | 1.18 |
| sslp2_20_100_200 | 7.04 / 0.82 / 0.59 | 2.83 / 1.55 / 0.47 | 1.42 |
| sslp3_20_100_200 | 6.61 / 1.20 / 0.63 | 5.99 / 2.04 / 0.58 | 1.44 |
| sslp1_30_70_200 | 7.39 / 2.60 / 0.69 | 7.72 / 2.39 / 1.03 | 1.16 |
| sslp2_30_70_200 | 10.55 / 4.82 / 1.59 | 9.88 / 3.87 / 2.28 | 1.00 |
| sslp3_30_70_200 | 7.03 / 1.83 / 0.11 | 6.65 / 2.02 / 0.37 | 1.25 |
| sslp1_40_50_200 | 12.38 / 5.12 / 1.76 | 6.84 / 4.01 / 2.53 | 1.00 |
| sslp2_40_50_200 | 13.19 / 5.85 / 2.35 | 9.75 / 6.26 / 3.94 | 1.00 |
| sslp3_40_50_200 | 10.18 / 2.87 / 0.30 | 5.14 / 2.18 / 0.12 | 0.81 |
| sslp1_50_40_200 | 11.78 / 3.80 / 0.94 | 9.32 / 4.40 / 1.41 | 1.04 |
| sslp2_50_40_200 | 14.79 / 7.43 / 2.47 | 18.73 / 6.88 / 2.53 | 1.00 |
| sslp3_50_40_200 | 5.43 / 0.90 / 0.31 | 4.51 / 1.03 / 0.07 | 1.18 |

## Runden / Abbruch / Ende (s) / Endlücke (%)

| Instanz | cl | mittel | Einzelverhältnis |
|---|--:|--:|--:|
| sslp1_20_100_50 | 15 / frueh / 475 / 0.10 | 20 / frueh / 739 / 0.04 | 1.29 |
| sslp2_20_100_50 | 14 / frueh / 437 / 0.44 | 20 / frueh / 831 / 0.20 | 1.42 |
| sslp3_20_100_50 | 16 / frueh / 565 / 0.47 | 21 / frueh / 905 / 0.31 | 1.34 |
| sslp1_30_70_50 | 18 / frueh / 661 / 0.71 | 18 / frueh / 943 / 0.64 | 1.25 |
| sslp2_30_70_50 | 21 / frueh / 1266 / 0.86 | 24 / zeit / 3820 / 1.86 | 2.96 |
| sslp3_30_70_50 | 20 / frueh / 1245 / 0.08 | 21 / frueh / 1264 / 0.25 | 1.12 |
| sslp1_40_50_50 | 20 / frueh / 1211 / 1.40 | 26 / frueh / 1583 / 1.58 | 1.00 |
| sslp2_40_50_50 | 21 / frueh / 1305 / 2.27 | 25 / frueh / 2768 / 1.75 | 1.00 |
| sslp3_40_50_50 | 20 / frueh / 1350 / 0.22 | 20 / frueh / 1173 / 0.01 | 0.82 |
| sslp1_50_40_50 | 24 / frueh / 2595 / 1.00 | 26 / zeit / 3716 / 1.91 | 1.39 |
| sslp2_50_40_50 | 21 / frueh / 1580 / 0.60 | 25 / frueh / 2695 / 0.35 | 1.27 |
| sslp3_50_40_50 | 18 / frueh / 1074 / 0.06 | 20 / frueh / 1077 / 0.03 | 0.88 |
| sslp1_20_100_200 | 15 / frueh / 1925 / 0.13 | 17 / frueh / 2861 / 0.07 | 1.18 |
| sslp2_20_100_200 | 15 / frueh / 2042 / 0.59 | 17 / frueh / 3098 / 0.47 | 1.42 |
| sslp3_20_100_200 | 15 / frueh / 2458 / 0.63 | 19 / zeit / 3600 / 0.47 | 1.44 |
| sslp1_30_70_200 | 16 / frueh / 3550 / 0.69 | 19 / zeit / 3636 / 1.03 | 1.16 |
| sslp2_30_70_200 | 15 / zeit / 3600 / 1.53 | 15 / zeit / 3600 / 2.07 | 1.00 |
| sslp3_30_70_200 | 17 / frueh / 3451 / 0.11 | 19 / zeit / 3605 / 0.37 | 1.25 |
| sslp1_40_50_200 | 15 / zeit / 3619 / 1.76 | 16 / zeit / 3600 / 2.44 | 1.00 |
| sslp2_40_50_200 | 16 / zeit / 3600 / 2.27 | 15 / zeit / 3600 / 3.49 | 1.00 |
| sslp3_40_50_200 | 15 / zeit / 3600 / 0.23 | 17 / zeit / 3600 / 0.09 | 0.81 |
| sslp1_50_40_200 | 17 / frueh / 3465 / 0.94 | 17 / zeit / 3631 / 1.41 | 1.04 |
| sslp2_50_40_200 | 13 / zeit / 3600 / 2.01 | 18 / zeit / 3600 / 2.49 | 1.00 |
| sslp3_50_40_200 | 14 / frueh / 2679 / 0.31 | 17 / frueh / 3005 / 0.07 | 1.18 |

## MILPs je Separation / s je MILP

| Instanz | cl | mittel | Einzelverhältnis |
|---|--:|--:|--:|
| sslp1_20_100_50 | 3.45 / 0.176 | 3.10 / 0.229 | 1.29 |
| sslp2_20_100_50 | 3.01 / 0.201 | 3.35 / 0.239 | 1.42 |
| sslp3_20_100_50 | 3.10 / 0.220 | 3.06 / 0.266 | 1.34 |
| sslp1_30_70_50 | 3.45 / 0.204 | 3.59 / 0.282 | 1.25 |
| sslp2_30_70_50 | 3.84 / 0.299 | 2.57 / 0.337 | 2.96 |
| sslp3_30_70_50 | 3.84 / 0.297 | 3.34 / 0.340 | 1.12 |
| sslp1_40_50_50 | 5.13 / 0.203 | 3.96 / 0.260 | 1.00 |
| sslp2_40_50_50 | 4.49 / 0.254 | 3.91 / 0.345 | 1.00 |
| sslp3_40_50_50 | 6.71 / 0.186 | 4.12 / 0.274 | 0.82 |
| sslp1_50_40_50 | 6.38 / 0.186 | 4.31 / 0.245 | 1.39 |
| sslp2_50_40_50 | 5.19 / 0.234 | 3.89 / 0.319 | 1.27 |
| sslp3_50_40_50 | 5.68 / 0.199 | 4.36 / 0.232 | 0.88 |
| sslp1_20_100_200 | 3.55 / 0.174 | 3.70 / 0.220 | 1.18 |
| sslp2_20_100_200 | 3.01 / 0.221 | 3.72 / 0.241 | 1.42 |
| sslp3_20_100_200 | 3.38 / 0.236 | 3.28 / 0.281 | 1.44 |
| sslp1_30_70_200 | 4.58 / 0.229 | 3.36 / 0.259 | 1.16 |
| sslp2_30_70_200 | 4.14 / 0.299 | 3.59 / 0.337 | 1.00 |
| sslp3_30_70_200 | 3.35 / 0.291 | 3.29 / 0.283 | 1.25 |
| sslp1_40_50_200 | 5.62 / 0.210 | 3.77 / 0.298 | 1.00 |
| sslp2_40_50_200 | 4.32 / 0.252 | 3.99 / 0.282 | 1.00 |
| sslp3_40_50_200 | 6.22 / 0.193 | 3.92 / 0.268 | 0.81 |
| sslp1_50_40_200 | 4.21 / 0.230 | 3.60 / 0.293 | 1.04 |
| sslp2_50_40_200 | 7.98 / 0.160 | 4.65 / 0.196 | 1.00 |
| sslp3_50_40_200 | 4.66 / 0.200 | 4.01 / 0.211 | 1.18 |

Einzelverhältnis in allen Tabellen: Zeit bis 1 % wie in der Vorab-Regel. Kontrolle der Last: „s je MILP“ von cl auf |S| = 50 lag im Orakel-Lauf vom 02.12. bei 0,18–0,31 s.

## Einordnung (Claude auf dem Mac, 08.12.2026; nach der Vorab-Regel, nicht Teil von ihr)

**Urteil nach Vorab-Regel: Schaden.** SGM-Verhältnis 1,173, auf 15 von 24 Instanzen langsamer, 9 Einzelverhältnisse
über 1,25 (bis 2,96 auf sslp2_30_70_50). Beide Größen von |S| verlieren (1,24 bzw. 1,11).

**Mechanismus: billigere, aber schwächere Runden.**
- MILPs bis Runde 10 im Median 0,61× cl, aber die Lücke nach Runde 10 ist im geometrischen Mittel 1,45× so groß
  (Runde 1: 0,99, Runde 3: 1,16, Runde 8: 1,18). Der mittel-Arm braucht mehr Runden (|S| = 50: 18–26 statt 14–24).
- Jede Runde kostet zusätzlich: s je MILP 0,26 statt 0,22 s; das Auswahl-MIP steigt von 6 % auf 15 % der Zeit
  (mehr Runden, mehr Benders-Steigungen).
- Die zentrierte Suche endet mit schlechtem Zentrum früh: Der δ-Test misst gegen die Verletzung des Zentrums, und die
  Normierung bestraft den Abstand zum Zentrum. Wie offline schon bei σ = 0,3 gesehen, holt Z3 die Höhe dann nicht
  zurück.

**Ursache: λ̄ ist meist veraltet.** Szenarien werden in fester Reihenfolge separiert; λ̄_s mittelt die letzten Cuts
der anderen Szenarien, also für frühe Szenarien einer Runde fast nur Cuts vom **vorigen Anker**. Verletzung am
Zentrum relativ zum eingefügten Cut (Median), Anteil verletzender Zentren, MILPs je Separation, Umzentrierungen:

| Runde | Lage in der Runde (s < 20 % / Mitte / s ≥ 80 % von |S|) | h(λ̄)/h(Cut) | Zentrum verletzt | MILPs | Umzentrierungen |
|---|---|--:|--:|--:|--:|
| 1 | früh / Mitte / spät | 1,00 / 1,00 / 1,00 | 92 / 96 / 96 % | 1,6 / 1,4 / 1,5 | 0,2 / 0,1 / 0,1 |
| 2–3 | früh / Mitte / spät | −3,05 / −1,02 / 1,00 | 2 / 29 / 79 % | 4,6 / 4,1 / 2,1 | 1,7 / 1,5 / 0,4 |
| ≥ 4 | früh / Mitte / spät | −2,16 / −0,50 / 0,51 | 14 / 39 / 63 % | 4,5 / 3,8 / 3,1 | 2,4 / 1,8 / 1,1 |

In Runde 1 (alle Cuts am selben Anker) und am Ende späterer Runden (Mehrheit der Cuts schon am aktuellen Anker) ist
λ̄ ein gutes Zentrum; am Anfang einer Runde fast nie. Das erklärt auch den Unterschied zum Offline-Nachspielen
(07.12., Runde ≥ 4: λ̄ q 0,48 gegen RLS 0,39): Dort war λ̄ nur aus Cuts **derselben Runde** gebildet, also immer am
aktuellen Anker, und aus RLS-Cuts statt aus Z3-Cuts.

**Folgen.**
- Ein Zentrum ohne Lernen ist für NRLS kein Bezug, der RLS schlägt; Bezug für das Netz bleibt RLS.
- Die zentrierte Suche schadet mit schlechtem Zentrum. Ein Netz muss das Zentrum verlässlich treffen, oder die Suche
  braucht einen Rückfall (Zentrum nur nutzen, wenn es am Anker verletzt; sonst RLS).
- Die Steigungen anderer Szenarien tragen Information nur, wenn sie am aktuellen Anker entstanden sind. Für Netzeingaben
  (λ^{s'}, λ̄) muss das Alter bzw. der Anker mitgegeben oder auf die aktuelle Runde beschränkt werden.
- Offline-Nachspielen an RLS-Zuständen überschätzt Zentren, deren Eingaben online anders entstehen.

### Nachtrag 08.12.2026: Sind Cuts mit λ̄ vom aktuellen Anker besser als RLS?

Online nicht direkt messbar (cl protokolliert keine Separationen, die Bahnen beider Arme weichen ab). Darum offline an
den 500 erfassten RLS-Zuständen (Stichprobe der Zentriert-Tests), Z3 um λ̄ aus drei Quellen, gepaart mit RLS (B10);
q = h(Cut)/h(λ*), Skript nur im Scratchpad:

| Runde ≥ 4 (n = 374) | q Median | MILPs je Sep. | h(Zentrum)/h* |
|---|--:|--:|--:|
| RLS | 0,39 | 5,1 | – |
| λ̄ nur aus früheren Szenarien derselben Runde (aktueller Anker) | **0,48** | **3,9** | 0,04 |
| λ̄ nur aus der vorigen Runde (alter Anker) | 0,38 | 5,8 | −1,51 |
| λ̄ wie online (früher: aktuelle Runde, später: vorige Runde) | 0,42 | 5,2 | −0,74 |

- Mit λ̄ vom aktuellen Anker sind die Cuts **stärker als RLS** und billiger: gepaart Δq +0,08 (Runde ≥ 4) bzw. +0,11
  (Runde 2–3, MILPs 1,5 statt 4,1). Der Vorteil wächst mit der Zahl schon gelöster Szenarien: 1–4 → Δq +0,03/+0,04,
  20 und mehr → +0,10, dann in 79 % mindestens so stark wie RLS.
- λ̄ vom alten Anker bringt die Höhe von RLS, kostet aber mehr MILPs. Das erklärt den Schaden online.
- Online-Gegenstück: In Runde 1 (alle Cuts am selben Anker) war die Lücke nach der Runde 0,99× cl bei 0,56× MILPs.
- Grenzen: RLS-Zustände statt Z3-Zustände; online stammen die Cuts der anderen Szenarien selbst aus Z3.

### Nachtrag 08.12.2026: Wie viele gelöste Szenarien der Runde braucht λ̄?

Offline an denselben 500 RLS-Zuständen, Runde ≥ 2 (n = 472, für alle k dieselben Zustände): Z3 um λ̄_k = Mittel der
Cut-Steigungen von k zufällig gewählten anderen Szenarien **derselben Runde** (aktueller Anker; verschachtelte
Teilmengen, fester Seed), gepaart gegen RLS. Test „schlechter“: einseitiger Wilcoxon-Vorzeichen-Rang-Test auf
Δq = q_k − q_RLS (Nullen geteilt), 95 %-Intervall des Medians per Bootstrap. Skript nur im Scratchpad.

| k | q Median (RLS 0,42) | Δq Median [95 %-KI] | q ≥ RLS | p (schlechter) | MILPs (RLS 4,85) |
|---|--:|--:|--:|--:|--:|
| 1 | 0,41 | +0,004 [−0,014; +0,015] | 51 % | 0,47 | 3,14 |
| 2 | 0,46 | +0,025 [+0,008; +0,044] | 57 % | 1,00 | 2,95 |
| 3 | 0,47 | +0,030 [+0,013; +0,045] | 59 % | 1,00 | 2,97 |
| 5 | 0,49 | +0,053 [+0,034; +0,071] | 62 % | 1,00 | 3,04 |
| 8 | 0,51 | +0,063 [+0,051; +0,081] | 67 % | 1,00 | 3,20 |
| 12 | 0,52 | +0,061 [+0,043; +0,081] | 69 % | 1,00 | 3,29 |
| 20 | 0,55 | +0,084 [+0,070; +0,095] | 75 % | 1,00 | 3,34 |

- **Schon k = 1 ist nicht signifikant schlechter** (p 0,47; Runde 2–3: 0,84, Runde ≥ 4: 0,26) und spart 1,7 MILPs je
  Separation. Das Intervall begrenzt einen möglichen Verlust auf etwa 0,02 in q (≈ 5 % der RLS-Höhe).
- **Ab k = 2 signifikant besser**; der Gewinn wächst bis k = 20 auf +0,08 (Runde ≥ 4: +0,02 bei k = 2, +0,08 bei k = 20).
- Entscheidend ist also nicht die Zahl, sondern der Anker: ein einziger Cut am aktuellen Anker genügt, während das
  online verwendete Mittel aus wenigen aktuellen und vielen alten Cuts schadet.
- Grenzen: RLS-Zustände und RLS-Cuts der anderen Szenarien (online wären es Z3-Cuts); 472 Zustände aus 20
  Trainingsinstanzen mit |S| = 50; kein Test für mehrere k gemeinsam korrigiert (am Ergebnis ändert das nichts, alle
  p für „schlechter“ ≥ 0,26).
