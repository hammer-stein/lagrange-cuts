# Orakel-Wechsel: `20261218-012238_schluss_orakel`

Quelle `gesamtzeit/laeufe/20261217-230904_schluss_O`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3. Kandidaten: alle Phasenenden (Phase = |S| bearbeitete Szenarien, RLS eine Runde). Orakel = kleinste Gesamtzeit (Wirt + B&C) der ersten Messung; berichtet wird die **Nachmessung** desselben Stands (zweites, unabhängiges B&C). SGM mit Shift 10 s. Verfahren im Kopf von `gesamtzeit/orakel_staende.py`. Die Nachmessungen laufen gemeinsam am Ende, meist bei geringerer Last als die ersten Messungen; diese Verschiebung trifft alle Verfahren gleich. Aussagekräftig ist darum der Unterschied von 2./1. zwischen den Verfahren, nicht sein Absolutwert.

## Prüfungen

- Rückgaben ≠ 0: 0 von 2101
- Nachmessung fehlt: 0
- Nachmessung nicht gelöst (Limit 3600 s): 9

## Orakel je Verfahren

| Arm | Orakel (Nachmessung) | 1. Messung | 2./1. (SGM) | 2./1. je Instanz | Paper-Regel | Orakel / Paper | Phase Orakel / Paper (Median) | Lücke am Orakel-Stand (Median) | Kandidaten / gerechnet |
|---|--:|--:|--:|---|--:|--:|---|--:|---|
| UB_C1 | 487 | 515 | 0.947 | 0.80–1.02 | 662 | 0.740 | 8 / 13 | 0.83 % | 1654 / 341 |
| UB_C3 | 579 | 604 | 0.960 | 0.82–1.01 | 673 | 0.863 | 7 / 12 | 0.91 % | 1843 / 370 |
| UB_C2 | 584 | 604 | 0.967 | 0.88–1.01 | 647 | 0.903 | 7 / 12 | 0.82 % | 2001 / 369 |
| RLS (veröffentlicht) | 654 | 692 | 0.947 | 0.85–1.01 | 864 | 0.760 | 14 / 19 | 1.93 % | 447 / 447 |
| Lbb | 708 | 767 | 0.924 | 0.63–1.01 | 743 | 0.955 | 10 / 14 | 1.47 % | 673 / 463 |

## Vergleich mit Orakel-Wechsel (Nachmessung)

Bester Arm (kleinstes SGM): **UB_C1**. Ausschluss: exakter Wilcoxon einseitig auf log(t + 10), Holm über die Arme, α = 0,05; Vorzeichentest und Bootstrap (95 %) dazu. RLS und Lbb sind Bezüge.

| Arm | SGM (s) | / bester | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | p Vorzeichen | Status |
|---|--:|--:|---|--:|--:|--:|---|
| UB_C1 | 487 | 1.000 | – | – | – | – | bester |
| UB_C3 | 579 | 1.186 | [0.96; 1.57] | 13/24 | 0.494 (0.560) | 0.798 | Kandidat |
| UB_C2 | 584 | 1.194 | [0.97; 1.57] | 11/24 | 0.280 (0.560) | 0.500 | Kandidat |
| RLS (veröffentlicht) | 654 | 1.336 | [1.05; 1.60] | 3/24 | – | – | Bezug |
| Lbb | 708 | 1.446 | [1.10; 1.91] | 1/24 | – | – | Bezug |

Gegen die Bezüge, Paper-Regel und Orakel nebeneinander (SGM-Verhältnis Arm / Bezug, schneller, Wilcoxon zweiseitig):

| Arm | / RLS Paper | / RLS Orakel | schneller (Orakel) | p | / Lbb Paper | / Lbb Orakel | schneller (Orakel) | p |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| UB_C1 | 0.768 | 0.748 | 21/24 | 0.000 | 0.893 | 0.692 | 23/24 | 0.000 |
| UB_C3 | 0.781 | 0.887 | 17/24 | 0.042 | 0.907 | 0.820 | 20/24 | 0.001 |
| UB_C2 | 0.752 | 0.894 | 18/24 | 0.039 | 0.873 | 0.826 | 19/24 | 0.001 |

## Je Instanz (Orakel-Stand: Phase, Wirt + B&C 1. → 2. Messung)

| Instanz | UB_C1 | UB_C2 | UB_C3 | RLS (veröffentlicht) | Lbb |
|---|--:|--:|--:|--:|--:|
| gen301_20_100_50 | P3: 86 → 86 | P3: 103 → 102 | P4: 116 → 116 | P10: 233 → 236 | P5: 149 → 149 |
| gen302_20_100_50 | P12: 875 → 794 | – | – | P17: 821 → 763 | – |
| gen303_20_100_50 | P12: 1081 → 860 | – | – | P19: 939 → 873 | – |
| gen304_20_100_50 | P6: 229 → 229 | P6: 240 → 241 | P5: 182 → 182 | P12: 373 → 372 | P7: 240 → 240 |
| gen305_20_100_50 | P5: 204 → 204 | P6: 252 → 251 | P5: 191 → 192 | P13: 404 → 398 | P7: 292 → 294 |
| gen306_20_100_50 | P12: 833 → 780 | P12: 848 → 746 | P12: 907 → 806 | P18: 822 → 751 | P26: 1027 → 849 |
| gen307_30_70_50 | P6: 334 → 330 | P7: 356 → 357 | P6: 324 → 325 | P13: 766 → 655 | P7: 463 → 464 |
| gen308_30_70_50 | P9: 569 → 532 | P7: 429 → 429 | P7: 496 → 447 | P14: 743 → 689 | P14: 765 → 757 |
| gen309_30_70_50 | – | – | – | P18: 1267 → 1101 | P34: 1707 → 1409 |
| gen310_30_70_50 | P6: 371 → 336 | P6: 386 → 344 | P6: 298 → 298 | P13: 625 → 588 | P8: 407 → 407 |
| gen311_30_70_50 | P8: 634 → 572 | P8: 570 → 560 | P9: 643 → 641 | P18: 934 → 927 | P18: 1673 → 1050 |
| gen312_30_70_50 | P9: 466 → 461 | P8: 489 → 450 | P7: 491 → 439 | P16: 639 → 641 | P13: 570 → 572 |
| gen313_40_50_50 | P8: 680 → 584 | P9: 542 → 543 | P9: 579 → 578 | P14: 913 → 870 | P10: 788 → 742 |
| gen314_40_50_50 | P8: 482 → 480 | P9: 672 → 623 | P12: 709 → 664 | P12: 651 → 610 | P8: 612 → 567 |
| gen315_40_50_50 | P13: 884 → 883 | P9: 776 → 721 | P10: 825 → 774 | P17: 1137 → 1031 | P15: 1074 → 981 |
| gen316_40_50_50 | P10: 878 → 745 | P13: 965 → 877 | P13: 835 → 834 | P16: 807 → 807 | P15: 1025 → 907 |
| gen317_40_50_50 | P4: 194 → 195 | P5: 227 → 227 | P4: 172 → 172 | P11: 511 → 512 | P7: 396 → 398 |
| gen318_40_50_50 | P6: 253 → 253 | P5: 234 → 237 | P5: 228 → 229 | P9: 381 → 383 | P6: 341 → 307 |
| gen319_50_40_50 | P4: 224 → 228 | P4: 176 → 177 | P5: 217 → 219 | P9: 437 → 438 | P7: 370 → 372 |
| gen320_50_40_50 | P7: 473 → 416 | P7: 369 → 372 | P7: 447 → 446 | P13: 774 → 698 | P10: 776 → 699 |
| gen321_50_40_50 | P15: 1005 → 993 | P12: 878 → 813 | P11: 901 → 786 | P18: 1094 → 1029 | P16: 1232 → 993 |
| gen322_50_40_50 | P14: 1026 → 962 | P16: 1165 → 1113 | P20: 1560 → 1283 | P17: 1205 → 1058 | P32: 1569 → 1355 |
| gen323_50_40_50 | P8: 570 → 504 | P8: 448 → 450 | P7: 473 → 421 | P14: 879 → 763 | P10: 701 → 620 |
| gen324_50_40_50 | P6: 275 → 272 | P6: 323 → 283 | P5: 301 → 273 | P13: 555 → 550 | P7: 419 → 411 |
