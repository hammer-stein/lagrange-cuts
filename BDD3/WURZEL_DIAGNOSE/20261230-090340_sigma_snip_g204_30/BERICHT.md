# Wurzel-Diagnose

Ordner `20261230-090340_sigma_snip_g204_30`. Zeiten auf der Wirtsuhr (ohne Orakel), in s.

## LB über der Wirtszeit (Aufbau + Schleife)

| Arm | σ | LB 250 s | LB 500 s | LB 750 s | LB 1000 s | LB 1250 s | LB 1500 s | LB Ende | Zeit Ende | Abbruch |
|---|---|---|---|---|---|---|---|---|---|---|
| orakel_s0 | 0 | 0.199473 | 0.200066 | 0.200066 | 0.200066 | 0.200066 | 0.200066 | 0.200066 | 1594 | zeit |
| orakel_s0.03 | 0.03 | 0.195997 | 0.197723 | 0.198183 | 0.198601 | 0.198978 | 0.19929 | 0.199404 | 1594 | zeit |
| 20261229-104424_snip_g204_30:orakel |  | 0.19052 | 0.192853 | 0.194846 | 0.19626 | 0.197252 | 0.197958 | 0.198218 | 1596 | zeit |
| 20261229-104424_snip_g204_30:rls |  | 0.163567 | 0.192475 | 0.197748 | 0.199353 | 0.199353 | 0.199353 | 0.199353 | 938 | frueh |

## orakel_s0 (g204_30, Abbruch zeit, Wand 9217 s, Cache {'treffer': 1, 'abweichungen': 1, 'neu': 112})

64 Iterationen, Wirtszeit 1580 s, LB 0.200066, 2985 Cuts, 3708 Szenario-MILPs.

Anteile gesamt: master 0%, benders 1%, basis_mip 2%, cut_lp 0%, unter 94%, reihung 0%, sonst 2%

| bis Iteration | Zeit | Szenarien | Cuts | LB-Gewinn | s/Szenario | s/Cut | MILPs/Szenario | s/MILP | Anteil unter | Anteil master | Anteil basis_mip |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 215 | 352 | 317 | 0.0359 | 0.612 | 0.680 | 2.41 | 0.232 | 91% | 0% | 1% |
| 31 | 298 | 352 | 311 | 0.0006009 | 0.846 | 0.958 | 1.89 | 0.428 | 95% | 0% | 1% |
| 47 | 247 | 396 | 79 | 8.412e-08 | 0.624 | 3.129 | 1.43 | 0.413 | 95% | 0% | 2% |
| 63 | 820 | 1421 | 41 | 1.569e-08 | 0.577 | 19.991 | 1.15 | 0.471 | 94% | 0% | 3% |

Zentrierte Suche je Viertel: bis 16: 10% der Vorschläge ohne Verletzung, Schritte 1, Cut-Quote 90%; bis 32: 15% der Vorschläge ohne Verletzung, Schritte 1, Cut-Quote 88%; bis 48: 87% der Vorschläge ohne Verletzung, Schritte 1, Cut-Quote 20%; bis 64: 100% der Vorschläge ohne Verletzung, Schritte 1, Cut-Quote 3%

## orakel_s0.03 (g204_30, Abbruch zeit, Wand 19198 s, Cache {'treffer': 1, 'abweichungen': 1, 'neu': 81})

82 Iterationen, Wirtszeit 1580 s, LB 0.199404, 3797 Cuts, 5004 Szenario-MILPs.

Anteile gesamt: master 0%, benders 1%, basis_mip 1%, cut_lp 0%, unter 95%, reihung 1%, sonst 2%

| bis Iteration | Zeit | Szenarien | Cuts | LB-Gewinn | s/Szenario | s/Cut | MILPs/Szenario | s/MILP | Anteil unter | Anteil master | Anteil basis_mip |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 315 | 440 | 419 | 0.03297 | 0.715 | 0.751 | 2.48 | 0.269 | 93% | 0% | 1% |
| 40 | 481 | 462 | 436 | 0.001808 | 1.041 | 1.104 | 2.70 | 0.371 | 96% | 0% | 1% |
| 61 | 417 | 462 | 392 | 0.0006289 | 0.902 | 1.064 | 3.00 | 0.288 | 96% | 0% | 1% |
| 81 | 367 | 440 | 313 | 0.0004339 | 0.835 | 1.174 | 2.91 | 0.270 | 94% | 0% | 2% |

Zentrierte Suche je Viertel: bis 20: 15% der Vorschläge ohne Verletzung, Schritte 1, Cut-Quote 95%; bis 41: 46% der Vorschläge ohne Verletzung, Schritte 2, Cut-Quote 94%; bis 62: 67% der Vorschläge ohne Verletzung, Schritte 3, Cut-Quote 84%; bis 82: 80% der Vorschläge ohne Verletzung, Schritte 3, Cut-Quote 69%

## 20261229-104424_snip_g204_30:orakel (g204_30, Abbruch zeit, Wand 5061 s, Cache {'treffer': 59, 'abweichungen': 0, 'neu': 23})

82 Iterationen, Wirtszeit 1580 s, LB 0.198218, 3797 Cuts, 5383 Szenario-MILPs.

Anteile gesamt: master 0%, benders 1%, basis_mip 1%, cut_lp 0%, unter 95%, reihung 1%, sonst 2%

| bis Iteration | Zeit | Szenarien | Cuts | LB-Gewinn | s/Szenario | s/Cut | MILPs/Szenario | s/MILP | Anteil unter | Anteil master | Anteil basis_mip |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 329 | 440 | 424 | 0.02777 | 0.748 | 0.776 | 3.09 | 0.227 | 94% | 0% | 1% |
| 40 | 411 | 462 | 443 | 0.003641 | 0.889 | 0.927 | 2.81 | 0.304 | 96% | 0% | 1% |
| 61 | 415 | 462 | 380 | 0.001894 | 0.898 | 1.092 | 3.09 | 0.277 | 95% | 0% | 1% |
| 81 | 425 | 460 | 313 | 0.001341 | 0.924 | 1.358 | 2.83 | 0.305 | 93% | 0% | 2% |

Zentrierte Suche je Viertel: bis 20: 29% der Vorschläge ohne Verletzung, Schritte 1, Cut-Quote 96%; bis 41: 58% der Vorschläge ohne Verletzung, Schritte 3, Cut-Quote 92%; bis 62: 78% der Vorschläge ohne Verletzung, Schritte 3, Cut-Quote 82%; bis 82: 88% der Vorschläge ohne Verletzung, Schritte 3, Cut-Quote 64%

## 20261229-104424_snip_g204_30:rls (g204_30, Abbruch frueh, Wand 938 s, Cache {'treffer': None, 'abweichungen': None, 'neu': None})

10 Iterationen, Wirtszeit 923 s, LB 0.199353, 4117 Cuts, 5944 Szenario-MILPs.

Anteile gesamt: benders 4%, basis_mip 4%, cut_lp 1%, unter 89%, sonst 2%

| bis Iteration | Zeit | Szenarien | Cuts | LB-Gewinn | s/Szenario | s/Cut | MILPs/Szenario | s/MILP | Anteil unter | Anteil master | Anteil basis_mip |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 442 | 673 | 723 | 0.02891 | 0.657 | 0.612 | 5.24 | 0.115 | 92% | 0% | 1% |
| 4 | 317 | 685 | 652 | 0.005998 | 0.462 | 0.486 | 2.30 | 0.183 | 91% | 0% | 4% |
| 7 | 141 | 357 | 310 | 0.0007038 | 0.394 | 0.454 | 2.17 | 0.151 | 83% | 0% | 10% |
| 9 | 23 | 44 | 15 | 0.0001763 | 0.514 | 1.508 | 1.52 | 0.154 | 46% | 0% | 39% |
