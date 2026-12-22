# CFL-S-Paket 20261221-211927_paket_a

Gurobi 10.0.3, Python 3.11.18, Rechner Windows-10-10.0.26300-SP0 (128 logische Kerne). Seeds [0, 1, 2]. Lücken zum Orakel in %, Zeiten in s. In Klammern Rahmaniani et al. (2020).

## Stufe A: Wurzel (Tab. 1 und 4), 144 fertige Aufträge

Je Instanz Median über die Seeds, je Gruppe Mittel über 4 Instanzen.

### K1 (δ₀ 0.001, Profil core+E2)

| Gruppe | BD | BDD1 | BDD3 | Zeit BDD3 | UB BDD3 | Ende BDD3 |
|---|---|---|---|---|---|---|
| 101–104 | 22,40 (22,63) | 21,07 (21,38) | 1,28 (1,03) | 3.266 (697) | 0,00 (0,07) | gap_reached 3, root_budget 9 |
| 111–114 | 8,72 (8,45) | 7,97 (7,73) | 1,93 (1,05) | 3.600 (1.582) | 4,84 (0,06) | gap_reached 1, root_budget 11 |
| 121–124 | 18,92 (19,23) | 18,21 (18,38) | 3,29 (1,51) | 3.600 (3.004) | 3,02 (0,08) | root_budget 12 |
| 131–134 | 25,23 (24,14) | 25,12 (23,76) | 4,30 (2,32) | 3.600 (2.229) | 1,10 (1,41) | root_budget 12 |

### K2 (δ₀ 0.01, Profil bdd3_extensions)

| Gruppe | BD | BDD1 | BDD3 | Zeit BDD3 | UB BDD3 | Ende BDD3 |
|---|---|---|---|---|---|---|
| 101–104 | 22,40 (22,63) | 21,18 (21,38) | 10,34 (1,03) | 3.600 (697) | 1,75 (0,07) | root_budget 12 |
| 111–114 | 8,72 (8,45) | 8,12 (7,73) | 3,32 (1,05) | 3.600 (1.582) | 1,34 (0,06) | root_budget 12 |
| 121–124 | 18,92 (19,23) | 18,38 (18,38) | 9,30 (1,51) | 3.600 (3.004) | 5,04 (0,08) | root_budget 12 |
| 131–134 | 25,23 (24,14) | 25,14 (23,76) | 12,03 (2,32) | 3.600 (2.229) | 7,04 (1,41) | root_budget 12 |

### K3 (δ₀ 0.001, Profil bdd3_extensions)

| Gruppe | BD | BDD1 | BDD3 | Zeit BDD3 | UB BDD3 | Ende BDD3 |
|---|---|---|---|---|---|---|
| 101–104 | 22,40 (22,63) | 21,18 (21,38) | 1,36 (1,03) | 3.381 (697) | 0,00 (0,07) | gap_reached 3, root_budget 9 |
| 111–114 | 8,72 (8,45) | 8,12 (7,73) | 1,47 (1,05) | 3.513 (1.582) | 0,00 (0,06) | gap_reached 3, root_budget 9 |
| 121–124 | 18,92 (19,23) | 18,38 (18,38) | 3,13 (1,51) | 3.600 (3.004) | 2,95 (0,08) | root_budget 12 |
| 131–134 | 25,23 (24,14) | 25,14 (23,76) | 4,02 (2,32) | 3.600 (2.229) | 1,35 (1,41) | root_budget 12 |

### Regel

- d(K): K1 2,222, K2 6,921, K3 1,893
- K1: (a) BDD3 < BDD1 überall: ja, (b) UB ≤ 1,5 %: nein
- K2: (a) BDD3 < BDD1 überall: ja, (b) UB ≤ 1,5 %: nein
- K3: (a) BDD3 < BDD1 überall: ja, (b) UB ≤ 1,5 %: nein
- **Wahl: None** (keine gültige Konfiguration)

