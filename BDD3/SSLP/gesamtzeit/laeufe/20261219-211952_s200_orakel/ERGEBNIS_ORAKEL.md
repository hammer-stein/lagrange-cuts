# Orakel-Wechsel: `20261219-211952_s200_orakel`

Quelle `gesamtzeit/laeufe/20261218-163912_s200_ub`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3. Kandidaten: alle Phasenenden (Phase = |S| bearbeitete Szenarien, RLS eine Runde). Orakel = kleinste Gesamtzeit (Wirt + B&C) der ersten Messung; berichtet wird die **Nachmessung** desselben Stands (zweites, unabhängiges B&C). SGM mit Shift 10 s. Verfahren im Kopf von `gesamtzeit/orakel_staende.py`. Die Nachmessungen laufen gemeinsam am Ende, meist bei geringerer Last als die ersten Messungen; diese Verschiebung trifft alle Verfahren gleich. Aussagekräftig ist darum der Unterschied von 2./1. zwischen den Verfahren, nicht sein Absolutwert.

## Prüfungen

- Rückgaben ≠ 0: 0 von 944
- Nachmessung fehlt: 0
- Nachmessung nicht gelöst (Limit 3600 s): 5
- **Paper-Stand zuerst:** Paper-Regel unten = Paper-Stand in diesem Lauf gelöst (nicht gelöst: 6); Orakel ≤ Paper per Bau. B&C hier / B&C im Online-Lauf am Paper-Stand (gleiche Knoten), Median je Arm: UB_A1 0.72; UB_C1 0.74; RLS (veröffentlicht) 0.81; Lbb 0.69

## Orakel je Verfahren

| Arm | Orakel (Nachmessung) | 1. Messung | 2./1. (SGM) | 2./1. je Instanz | Paper-Regel | Orakel / Paper | Phase Orakel / Paper (Median) | Lücke am Orakel-Stand (Median) | Kandidaten / gerechnet |
|---|--:|--:|--:|---|--:|--:|---|--:|---|
| UB_C1 | 1557 | 1669 | 0.933 | 0.72–1.03 | 2235 | 0.698 | 6 / 11 | 0.36 % | 200 / 200 |
| UB_A1 | 1654 | 1781 | 0.929 | 0.78–1.03 | 2335 | 0.710 | 6 / 10 | 0.43 % | 236 / 236 |
| RLS (veröffentlicht) | 2241 | 2487 | 0.902 | 0.79–1.02 | 3011 | 0.745 | 13 / 16 | 1.33 % | 234 / 229 |
| Lbb | 2470 | 2543 | 0.971 | 0.86–1.04 | 3000 | 0.824 | 10 / 13 | 0.61 % | 188 / 187 |

## Vergleich mit Orakel-Wechsel (Nachmessung)

Bester Arm (kleinstes SGM): **UB_C1**. Ausschluss: exakter Wilcoxon einseitig auf log(t + 10), Holm über die Arme, α = 0,05; Vorzeichentest und Bootstrap (95 %) dazu. RLS und Lbb sind Bezüge.

| Arm | SGM (s) | / bester | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | p Vorzeichen | Status |
|---|--:|--:|---|--:|--:|--:|---|
| UB_C1 | 1557 | 1.000 | – | – | – | – | bester |
| UB_A1 | 1654 | 1.062 | [0.96; 1.23] | 5/12 | 0.382 (0.382) | 0.500 | Kandidat |
| RLS (veröffentlicht) | 2241 | 1.437 | [1.07; 1.86] | 2/12 | – | – | Bezug |
| Lbb | 2470 | 1.583 | [1.27; 2.01] | 1/12 | – | – | Bezug |

Gegen die Bezüge, Paper-Regel und Orakel nebeneinander (SGM-Verhältnis Arm / Bezug, schneller, Wilcoxon zweiseitig):

| Arm | / RLS Paper | / RLS Orakel | schneller (Orakel) | p | / Lbb Paper | / Lbb Orakel | schneller (Orakel) | p |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| UB_C1 | 0.743 | 0.696 | 10/12 | 0.042 | 0.746 | 0.632 | 10/12 | 0.002 |
| UB_A1 | 0.776 | 0.739 | 10/12 | 0.176 | 0.779 | 0.671 | 10/12 | 0.002 |

## Je Instanz (Orakel-Stand: Phase, Wirt + B&C 1. → 2. Messung)

| Instanz | UB_A1 | UB_C1 | RLS (veröffentlicht) | Lbb |
|---|--:|--:|--:|--:|
| sslp1_50_40_200 | P6: 1418 → 1222 | P6: 1331 → 1183 | P13: 2556 → 2246 | P10: 2024 → 1900 |
| sslp2_50_40_200 | P6: 1618 → 1509 | P6: 1380 → 1308 | P12: 3823 → 3039 | P8: 2512 → 2160 |
| sslp3_50_40_200 | P3: 415 → 408 | P3: 380 → 377 | P8: 912 → 898 | P4: 773 → 670 |
| sslp1_40_50_200 | P71: 10243 → 7958 | P11: 5204 → 3770 | P13: 3997 → 3157 | – |
| sslp2_40_50_200 | – | – | P17: 5039 → 4576 | – |
| sslp3_40_50_200 | P4: 707 → 700 | P4: 712 → 667 | P11: 2265 → 2018 | P6: 1415 → 1363 |
| sslp1_30_70_200 | P9: 1686 → 1613 | P10: 1959 → 1801 | P12: 2795 → 2417 | P12: 2338 → 2276 |
| sslp2_30_70_200 | P11: 2726 → 2799 | P11: 2878 → 2832 | P16: 4680 → 3788 | – |
| sslp3_30_70_200 | P6: 1325 → 1308 | P7: 1553 → 1464 | P13: 2290 → 2121 | P13: 1858 → 1889 |
| sslp1_20_100_200 | P4: 810 → 687 | P5: 796 → 780 | P12: 1330 → 1299 | P7: 994 → 976 |
| sslp2_20_100_200 | P6: 1400 → 1127 | P6: 1154 → 1025 | P15: 1674 → 1697 | P11: 1393 → 1444 |
| sslp3_20_100_200 | P11: 1934 → 1973 | P11: 2026 → 2083 | P15: 2056 → 2090 | P12: 1708 → 1768 |
