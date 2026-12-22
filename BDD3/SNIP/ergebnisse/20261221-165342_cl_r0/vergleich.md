# Vergleich 20261221-165342_cl_r0

Gurobi 10.0.3, NumPy 2.4.6, Python 3.11.18, 1 Thread je Lauf, 3 parallel, Rechner Windows-10-10.0.26300-SP0. Stufe: r0. Rückgabe ok: 3/3. Höchster Speicher je Lauf: 0 MB.

| Auftrag | ok | Größe | eigen | C&L |
|---|---|---|---|---|
| instance0_30__bbc | True | LP-Schranke | 0.1682322341 | 0.1682322341 |
| | | Optimum, gelöst | 0.21642916, True | 0.21642916, True |
| | | Zeit, B&C-Zeit, Knoten | 52 s, 30 s, 644 | 72 s, 39 s, – |
| instance0_50__bbc | True | LP-Schranke | 0.1334277670 | 0.1334277670 |
| | | Optimum, gelöst | 0.18243860, True | 0.18243860, True |
| | | Zeit, B&C-Zeit, Knoten | 108 s, 79 s, 2494 | 165 s, 117 s, – |
| instance0_50__rstrmip20 | True | Lücke bei 600 s | 9.85 % | 15.68 % |
|  |  | Lücke bei 1800 s | 6.43 % | 4.01 % |
|  |  | Lücke bei 3600 s | 6.43 % | 2.52 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 336.6, 15.152), (2, 555.5, 9.849), (3, 721.6, 7.655), (4, 900.0, 6.431)] | [(1, 360.8, 15.683), (2, 609.1, 10.774), (3, 877.0, 8.12), (4, 1156.0, 6.273), (5, 1437.3, 4.85)] |

## Tabellen (Mittel über die Instanzen dieser Suite)

| Größe | eigen | C&L (gleiche Instanzen) | C&L Paper (20) |
|---|---|---|---|
| Tab. 1 nach RstrMIP K = 20, 60 min, min / max / Ø | 6.4 / 6.4 / 6.4 % (1) | 2.5 / 2.5 / 2.5 % | 0,8 / 5,9 / 3,0 % |
| Tab. 4 BBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 2/2, 80 s, 54 s, 1569 | 2/2, 118 s, –, – | 20/20, 163 s, 116 s, 3348 |

## Regel

- (a) Modell gleich (LP-Schranke rel. ≤ 1e-06, Optimum rel. ≤ 0.0001, gelöst) in 2/2: **erfüllt**
- R0: RstrMIP-Runden nur als Befund (Zeit je Runde, Lücke je Runde gegen C&L), keine Schwelle.
- **Stufe r0 bestanden** (a)
