# Vergleich 20261221-170932_cl_r1

Gurobi 10.0.3, NumPy 2.4.6, Python 3.11.18, 1 Thread je Lauf, 12 parallel, Rechner Windows-10-10.0.26300-SP0. Stufe: r1. Rückgabe ok: 12/12. Höchster Speicher je Lauf: 0 MB.

| Auftrag | ok | Größe | eigen | C&L |
|---|---|---|---|---|
| instance0_30__bbc | True | LP-Schranke | 0.1682322341 | 0.1682322341 |
| | | Optimum, gelöst | 0.21642916, True | 0.21642916, True |
| | | Zeit, B&C-Zeit, Knoten | 59 s, 34 s, 644 | 72 s, 39 s, – |
| instance0_30__lbc | True | Zeit, B&C-Zeit, Knoten | 1656 s, 40 s, 225 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 10, 1.61 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 64 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_30__rstrmip20 | True | Lücke bei 600 s | 5.79 % | 11.26 % |
|  |  | Lücke bei 1800 s | 1.62 % | 1.38 % |
|  |  | Lücke bei 3600 s | 1.62 % | 1.34 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 329.1, 10.663), (2, 539.7, 5.788), (3, 732.2, 3.469), (4, 986.3, 2.402), (5, 1162.7, 1.933)] | [(1, 378.9, 11.261), (2, 615.2, 6.639), (3, 832.4, 4.169), (4, 1048.7, 2.814), (5, 1211.7, 2.252)] |
| instance0_50__bbc | True | LP-Schranke | 0.1334277670 | 0.1334277670 |
| | | Optimum, gelöst | 0.18243860, True | 0.18243860, True |
| | | Zeit, B&C-Zeit, Knoten | 121 s, 90 s, 2494 | 165 s, 117 s, – |
| instance0_50__lbc | True | Zeit, B&C-Zeit, Knoten | 3540 s, 104 s, 631 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 24, 2.00 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 79 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_50__rstrmip20 | True | Lücke bei 600 s | 15.15 % | 15.68 % |
|  |  | Lücke bei 1800 s | 3.89 % | 4.01 % |
|  |  | Lücke bei 3600 s | 2.19 % | 2.52 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 370.2, 15.152), (2, 607.7, 9.849), (3, 814.9, 7.655), (4, 1127.4, 5.036), (5, 1466.6, 4.28)] | [(1, 360.8, 15.683), (2, 609.1, 10.774), (3, 877.0, 8.12), (4, 1156.0, 6.273), (5, 1437.3, 4.85)] |
| instance0_70__bbc | True | LP-Schranke | 0.1065466147 | 0.1065466147 |
| | | Optimum, gelöst | 0.15010833, True | 0.15010833, True |
| | | Zeit, B&C-Zeit, Knoten | 164 s, 128 s, 4353 | 213 s, 157 s, – |
| instance0_70__lbc | True | Zeit, B&C-Zeit, Knoten | 3381 s, 112 s, 981 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 26, 2.74 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 135 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_70__rstrmip20 | True | Lücke bei 600 s | 13.28 % | 18.82 % |
|  |  | Lücke bei 1800 s | 4.34 % | 5.43 % |
|  |  | Lücke bei 3600 s | 3.03 % | 2.92 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 383.5, 19.062), (2, 534.4, 13.284), (3, 696.9, 10.601), (4, 921.1, 8.142), (5, 1148.9, 6.29)] | [(1, 562.1, 18.825), (2, 764.9, 13.423), (3, 960.2, 10.421), (4, 1197.0, 8.527), (5, 1441.6, 6.641)] |
| instance0_90__bbc | True | LP-Schranke | 0.0837756102 | 0.0837756102 |
| | | Optimum, gelöst | 0.12148547, True | 0.12148547, True |
| | | Zeit, B&C-Zeit, Knoten | 127 s, 86 s, 2533 | 179 s, 116 s, – |
| instance0_90__lbc | True | Zeit, B&C-Zeit, Knoten | 2916 s, 128 s, 1075 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 25, 3.51 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 161 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_90__rstrmip20 | True | Lücke bei 600 s | 15.60 % | 22.13 % |
|  |  | Lücke bei 1800 s | 4.80 % | 6.05 % |
|  |  | Lücke bei 3600 s | 3.01 % | 3.44 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 348.4, 22.35), (2, 524.0, 15.603), (3, 700.1, 11.668), (4, 952.8, 10.459), (5, 1157.3, 8.704)] | [(1, 426.9, 22.131), (2, 683.7, 16.256), (3, 883.1, 12.324), (4, 1136.8, 10.289), (5, 1380.0, 8.178)] |

## Tabellen (Mittel über die Instanzen dieser Suite)

| Größe | eigen | C&L (gleiche Instanzen) | C&L Paper (20) |
|---|---|---|---|
| Tab. 1 nach RstrMIP K = 20, 60 min, min / max / Ø | 1.6 / 3.0 / 2.5 % (4) | 1.3 / 3.4 / 2.6 % | 0,8 / 5,9 / 3,0 % |
| Tab. 4 BBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 4/4, 118 s, 84 s, 2506 | 4/4, 157 s, –, – | 20/20, 163 s, 116 s, 3348 |
| Tab. 4 LBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 4/4, 2873 s, 96 s, 728 | – | 20/20, 2333 s, 71 s, 1231 |
| Tab. 5 LBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 4/4, 2887 s, 110 s, 1395 | – | 20/20, 2385 s, 71 s, 4236 |

## Regel

- (a) Modell gleich (LP-Schranke rel. ≤ 1e-06, Optimum rel. ≤ 0.0001, gelöst) in 4/4: **erfüllt**
- (b) Tab. 1: Lücke nach 60 min je Instanz ≤ C&L + 1.5 pp und im Mittel ≤ C&L + 1.0 pp (Mittel eigen 2.46 % gegen C&L 2.56 %): **erfüllt**
- (c) Tab. 4: LBC löst 4/4, BBC 4/4, Ø-Zeit LBC/BBC ≥ 3 (eigen 24.4; C&L 14,3): **erfüllt**
- Tab. 5 (Befund): LBC ohne Presolve/Cuts gelöst 4/4 (C&L 20/20)
- **Replikation bestanden** (a ∧ b ∧ c)
