# Wurzel-Diagnose

Ordner `20261229-104424_snip_g204_30`. Zeiten auf der Wirtsuhr (ohne Orakel), in s.

## orakel (g204_30, Abbruch zeit, Wand 5061 s, Cache {'treffer': 59, 'abweichungen': 0, 'neu': 23})

82 Iterationen, Wirtszeit 1580 s, LB 0.198218, 3797 Cuts, 5383 Szenario-MILPs.

Anteile gesamt: master 0%, benders 1%, basis_mip 1%, cut_lp 0%, unter 95%, reihung 1%, sonst 2%

| bis Iteration | Zeit | Szenarien | Cuts | LB-Gewinn | s/Szenario | s/Cut | MILPs/Szenario | s/MILP | Anteil unter | Anteil master | Anteil basis_mip |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 329 | 440 | 424 | 0.02777 | 0.748 | 0.776 | 3.09 | 0.227 | 94% | 0% | 1% |
| 40 | 411 | 462 | 443 | 0.003641 | 0.889 | 0.927 | 2.81 | 0.304 | 96% | 0% | 1% |
| 61 | 415 | 462 | 380 | 0.001894 | 0.898 | 1.092 | 3.09 | 0.277 | 95% | 0% | 1% |
| 81 | 425 | 460 | 313 | 0.001341 | 0.924 | 1.358 | 2.83 | 0.305 | 93% | 0% | 2% |

## rls (g204_30, Abbruch frueh, Wand 938 s, Cache {'treffer': None, 'abweichungen': None, 'neu': None})

10 Iterationen, Wirtszeit 923 s, LB 0.199353, 4117 Cuts, 5944 Szenario-MILPs.

Anteile gesamt: benders 4%, basis_mip 4%, cut_lp 1%, unter 89%, sonst 2%

| bis Iteration | Zeit | Szenarien | Cuts | LB-Gewinn | s/Szenario | s/Cut | MILPs/Szenario | s/MILP | Anteil unter | Anteil master | Anteil basis_mip |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 442 | 673 | 723 | 0.02891 | 0.657 | 0.612 | 5.24 | 0.115 | 92% | 0% | 1% |
| 4 | 317 | 685 | 652 | 0.005998 | 0.462 | 0.486 | 2.30 | 0.183 | 91% | 0% | 4% |
| 7 | 141 | 357 | 310 | 0.0007038 | 0.394 | 0.454 | 2.17 | 0.151 | 83% | 0% | 10% |
| 9 | 23 | 44 | 15 | 0.0001763 | 0.514 | 1.508 | 1.52 | 0.154 | 46% | 0% | 39% |
