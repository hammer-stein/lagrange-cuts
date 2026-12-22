# CFL-S-Paket 20261222-112244_s1b_cfls

Gurobi 10.0.3 vs 13.x, Python 3.11.18, Rechner Windows-10-10.0.26300-SP0 (128 logische Kerne). Seeds [0]. Lücken zum Orakel in %, Zeiten in s. In Klammern Rahmaniani et al. (2020).

## Stufe A: Wurzel (Tab. 1 und 4), 0 fertige Aufträge

Je Instanz Median über die Seeds, je Gruppe Mittel über 4 Instanzen.

## Stufe B: Gesamtlauf (Tab. 2), 16 fertige Aufträge

Zeit = Mittel über gelöste Läufe (Ziel 1 %); Lücke = Mittel der Endlücke (UB − LB)/UB über alle Läufe; gelöst je Seed.

| Gruppe | BDD3 Zeit | BDD3 Lücke | BDD3 gelöst | RLS Zeit | RLS Lücke | RLS gelöst | RLS Wurzel-LB |
|---|---|---|---|---|---|---|---|
| 101–104 | 3.386 (1.100) | 0,95 (0,75) | 4 von 4 (4/4) | – | – | 0 von 4 | – |
| 111–114 | 8.584 (2.490) | 0,94 (0,94) | 4 von 4 (4/4) | – | – | 0 von 4 | – |
| 121–124 | 14.471 (4.278) | 1,12 (1,04) | 3 von 4 (4/4) | – | – | 0 von 4 | – |
| 131–134 | 17.711 (18.803) | 0,99 (1,10) | 4 von 4 (3/4) | – | – | 0 von 4 | – |

### Einzelinstanzen (Stufe B)

| Instanz | Verfahren | Konfig | Status | Zeit (s) | Endlücke % | LB-Orakel % | UB-Orakel % | gelöst |
|---|---|---|---|---|---|---|---|---|
| cap101 | bdd3 | K3 | gap_reached | 2.304 | 0,86 | 0,86 | -0,00 | ja |
| cap102 | bdd3 | K3 | gap_reached | 3.698 | 1,00 | 0,99 | 0,00 | ja |
| cap103 | bdd3 | K3 | gap_reached | 3.961 | 1,00 | 1,00 | 0,00 | ja |
| cap104 | bdd3 | K3 | gap_reached | 3.580 | 0,96 | 0,96 | -0,00 | ja |
| cap111 | bdd3 | K3 | gap_reached | 2.772 | 0,99 | 0,99 | -0,00 | ja |
| cap112 | bdd3 | K3 | gap_reached | 5.777 | 1,00 | 1,00 | 0,00 | ja |
| cap113 | bdd3 | K3 | gap_reached | 7.780 | 0,99 | 0,99 | 0,00 | ja |
| cap114 | bdd3 | K3 | gap_reached | 18.006 | 0,77 | 0,77 | 0,00 | ja |
| cap121 | bdd3 | K3 | gap_reached | 4.497 | 0,99 | 0,99 | -0,00 | ja |
| cap122 | bdd3 | K3 | gap_reached | 16.509 | 0,99 | 0,99 | -0,00 | ja |
| cap123 | bdd3 | K3 | gap_reached | 22.408 | 1,00 | 1,00 | -0,00 | ja |
| cap124 | bdd3 | K3 | time_limit | 36.000 | 1,51 | 1,51 | -0,00 | nein |
| cap131 | bdd3 | K3 | gap_reached | 7.966 | 0,98 | 0,98 | 0,00 | ja |
| cap132 | bdd3 | K3 | gap_reached | 16.060 | 1,00 | 1,00 | 0,00 | ja |
| cap133 | bdd3 | K3 | gap_reached | 32.532 | 1,00 | 1,00 | -0,00 | ja |
| cap134 | bdd3 | K3 | gap_reached | 14.284 | 1,00 | 1,00 | 0,00 | ja |

### RLS gegen BDD3 (Gesamtzeit, ungelöst = 36.000 s)

| Seed | Paare | SGM RLS / BDD3 (Shift 10 s) | RLS schneller |
|---|---|---|---|

