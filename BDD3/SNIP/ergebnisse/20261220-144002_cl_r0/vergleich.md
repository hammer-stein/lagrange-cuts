# Vergleich 20261220-144002_cl_r0

Gurobi 10.0.3, NumPy 2.4.6, Python 3.11.18, 1 Thread je Lauf, 3 parallel, Rechner macOS-15.8.3-arm64-arm-64bit. Stufe: r0. Rückgabe ok: 3/3. Höchster Speicher je Lauf: 965 MB.

| Auftrag | ok | Größe | eigen | C&L |
|---|---|---|---|---|
| instance0_30__bbc | True | LP-Schranke | 0.1682322341 | 0.1682322341 |
| | | Optimum, gelöst | 0.21642916, True | 0.21642916, True |
| | | Zeit, B&C-Zeit, Knoten | 38 s, 22 s, 704 | 72 s, 39 s, – |
| instance0_50__bbc | True | LP-Schranke | 0.1334277670 | 0.1334277670 |
| | | Optimum, gelöst | 0.18243860, True | 0.18243860, True |
| | | Zeit, B&C-Zeit, Knoten | 89 s, 70 s, 1581 | 165 s, 117 s, – |
| instance0_50__rstrmip20 | True | Lücke bei 600 s | 9.76 % | 15.68 % |
|  |  | Lücke bei 1800 s | 4.89 % | 4.01 % |
|  |  | Lücke bei 3600 s | 4.89 % | 2.52 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 325.1, 15.152), (2, 526.0, 9.764), (3, 668.0, 7.53), (4, 817.1, 5.108), (5, 900.0, 4.89)] | [(1, 360.8, 15.683), (2, 609.1, 10.774), (3, 877.0, 8.12), (4, 1156.0, 6.273), (5, 1437.3, 4.85)] |

## Tabellen (Mittel über die Instanzen dieser Suite)

| Größe | eigen | C&L (gleiche Instanzen) | C&L Paper (20) |
|---|---|---|---|
| Tab. 1 nach RstrMIP K = 20, 60 min, min / max / Ø | 4.9 / 4.9 / 4.9 % (1) | 2.5 / 2.5 / 2.5 % | 0,8 / 5,9 / 3,0 % |
| Tab. 4 BBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 2/2, 64 s, 46 s, 1142 | 2/2, 118 s, –, – | 20/20, 163 s, 116 s, 3348 |

## Regel

- (a) Modell gleich (LP-Schranke rel. ≤ 1e-06, Optimum rel. ≤ 0.0001, gelöst) in 2/2: **erfüllt**
- R0: RstrMIP-Runden nur als Befund (Zeit je Runde, Lücke je Runde gegen C&L), keine Schwelle.
- **Stufe r0 bestanden** (a)
