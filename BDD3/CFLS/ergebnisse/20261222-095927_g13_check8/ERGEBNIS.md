# CFL-S-Paket 20261222-095927_g13_check8

Gurobi 13.0.1, Python 3.11.18, Rechner Windows-10-10.0.26300-SP0 (128 logische Kerne). Seeds [0]. Lücken zum Orakel in %, Zeiten in s. In Klammern Rahmaniani et al. (2020).

## Stufe A: Wurzel (Tab. 1 und 4), 16 fertige Aufträge

Je Instanz Median über die Seeds, je Gruppe Mittel über vorhandene Instanzen (Teilmenge).

### K1 (δ₀ 0.001, Profil core+E2)

| Gruppe | n | BD | BDD1 | BDD3 | Zeit BDD3 | UB BDD3 | Ende BDD3 |
|---|---|---|---|---|---|---|---|
| 101–104 | 2/4 | 20,95 (22,63) | 19,78 (21,38) | 1,34 (1,03) | 3.163 (697) | 0,00 (0,07) | gap_reached 1, root_budget 1 |
| 111–114 | 2/4 | 8,74 (8,45) | 8,05 (7,73) | 1,81 (1,05) | 3.600 (1.582) | 1,58 (0,06) | root_budget 2 |
| 121–124 | 2/4 | 19,58 (19,23) | 18,90 (18,38) | 2,60 (1,51) | 3.600 (3.004) | 3,48 (0,08) | root_budget 2 |
| 131–134 | 2/4 | 26,63 (24,14) | 26,47 (23,76) | 4,03 (2,32) | 3.600 (2.229) | 1,84 (1,41) | root_budget 2 |

| Instanz | BD | BDD1 | BDD3 LB | Zeit | UB BDD3 | Ende |
|---|---|---|---|---|---|---|
| cap101 | 17,45 | 16,65 | 0,93 | 2.725 | -0,00 | gap_reached 1 |
| cap103 | 24,45 | 22,90 | 1,76 | 3.600 | 0,00 | root_budget 1 |
| cap112 | 8,98 | 8,24 | 1,60 | 3.600 | 0,45 | root_budget 1 |
| cap113 | 8,50 | 7,86 | 2,01 | 3.600 | 2,72 | root_budget 1 |
| cap122 | 19,03 | 18,54 | 2,24 | 3.600 | 0,29 | root_budget 1 |
| cap123 | 20,14 | 19,27 | 2,95 | 3.600 | 6,67 | root_budget 1 |
| cap132 | 25,22 | 25,14 | 3,29 | 3.600 | 0,33 | root_budget 1 |
| cap134 | 28,03 | 27,80 | 4,77 | 3.600 | 3,35 | root_budget 1 |

### K3 (δ₀ 0.001, Profil bdd3_extensions)

| Gruppe | n | BD | BDD1 | BDD3 | Zeit BDD3 | UB BDD3 | Ende BDD3 |
|---|---|---|---|---|---|---|---|
| 101–104 | 2/4 | 20,95 (22,63) | 19,85 (21,38) | 1,18 (1,03) | 2.970 (697) | 0,00 (0,07) | gap_reached 1, root_budget 1 |
| 111–114 | 2/4 | 8,74 (8,45) | 8,22 (7,73) | 1,38 (1,05) | 3.600 (1.582) | 0,00 (0,06) | root_budget 2 |
| 121–124 | 2/4 | 19,58 (19,23) | 19,26 (18,38) | 2,38 (1,51) | 3.600 (3.004) | 1,53 (0,08) | root_budget 2 |
| 131–134 | 2/4 | 26,63 (24,14) | 26,51 (23,76) | 3,42 (2,32) | 3.600 (2.229) | 1,03 (1,41) | root_budget 2 |

| Instanz | BD | BDD1 | BDD3 LB | Zeit | UB BDD3 | Ende |
|---|---|---|---|---|---|---|
| cap101 | 17,45 | 16,71 | 0,93 | 2.341 | -0,00 | gap_reached 1 |
| cap103 | 24,45 | 23,00 | 1,44 | 3.600 | 0,00 | root_budget 1 |
| cap112 | 8,98 | 8,41 | 1,38 | 3.600 | 0,00 | root_budget 1 |
| cap113 | 8,50 | 8,04 | 1,37 | 3.600 | 0,00 | root_budget 1 |
| cap122 | 19,03 | 18,85 | 2,06 | 3.600 | 0,48 | root_budget 1 |
| cap123 | 20,14 | 19,67 | 2,71 | 3.600 | 2,59 | root_budget 1 |
| cap132 | 25,22 | 25,15 | 3,05 | 3.600 | 0,01 | root_budget 1 |
| cap134 | 28,03 | 27,87 | 3,79 | 3.600 | 2,04 | root_budget 1 |

### Regel

- d(K): 
- K1: unvollständig
- K2: unvollständig
- K3: unvollständig
- **Wahl: None** (keine gültige Konfiguration)

