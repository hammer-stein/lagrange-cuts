# |S|=200-Lauf U-B: `20261218-163912_s200_ub`

Paper-Regel (RLS mit eigenem Frühabbruch), Wirtslimit 7200 s mit Stopp am Paper-Stand, B&C am Paper-Stand bis 3600 s; nicht gelöst = 10800 s (zensiert). SGM mit Shift 10 s, „Mittel“ = je Instanz geometrisches Mittel der Saaten, p = exakter Wilcoxon zweiseitig. 12 Instanzen. Konzept `netz_sslp/KONZEPT_S200_UB.md`.

Rückgaben ≠ 0: 0 von 96; zensierte Zeiten: 13.

## Ende des Wirts je Arm (Abbruchgrund: Anzahl)

| Arm | Abbruch |
|---|---|
| A1 | kein_cut: 1, paper: 11 |
| C1 | kein_cut: 1, paper: 11 |
| A2 | paper: 12 |
| C2 | kein_cut: 1, paper: 11 |
| A3 | paper: 12 |
| C3 | paper: 12 |
| cl | frueh: 11, zeit: 1 |
| lg | kein_cut: 1, paper: 11 |

„paper“ = Stopp am Paper-Stand; „kein_cut“ = Wirt vor der Regel von selbst fertig; „zeit“ = Wirtslimit vor der Regel; „frueh“ = Frühabbruch von RLS.

## Paper-Regel (Hauptmaß)

### U-B A (mit Attention)

| U-B | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|
| Saat 1 | 3251 | 0.699 | 9/12 | 0.042 | 0.787 | 6/12 | 0.105 |
| Saat 2 | 3396 | 0.730 | 10/12 | 0.021 | 0.822 | 7/12 | 0.123 |
| Saat 3 | 3395 | 0.730 | 9/12 | 0.052 | 0.822 | 8/12 | 0.037 |
| Mittel | 3347 | 0.720 | 9/12 | 0.034 | 0.810 | 7/12 | 0.067 |
- Gegen RLS: schlechteste Saat Saat 2 mit 0.730 (10/12, p 0.021) → vorn, signifikant.
- Gegen Lbb: schlechteste Saat Saat 2 mit 0.822 (7/12, p 0.123) → vorn.

### U-B C (ohne Attention)

| U-B | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|
| Saat 1 | 3375 | 0.725 | 9/12 | 0.077 | 0.817 | 6/12 | 0.131 |
| Saat 2 | 3356 | 0.721 | 9/12 | 0.110 | 0.812 | 6/12 | 0.232 |
| Saat 3 | 3324 | 0.715 | 9/12 | 0.064 | 0.805 | 6/12 | 0.084 |
| Mittel | 3351 | 0.721 | 9/12 | 0.064 | 0.811 | 6/12 | 0.131 |
- Gegen RLS: schlechteste Saat Saat 1 mit 0.725 (9/12, p 0.077) → vorn.
- Gegen Lbb: schlechteste Saat Saat 1 mit 0.817 (6/12, p 0.131) → vorn.

RLS 4655 s, Lbb 4134 s; Lbb / RLS 0.888.

## A gegen C (beschreibend)

| C / A | Verhältnis | schneller |
|---|--:|--:|
| Saat 1 | 1.038 | 2/12 |
| Saat 2 | 0.988 | 3/12 |
| Saat 3 | 0.979 | 4/12 |
| Mittel | 1.001 | 3/12 (p 0.413) |

Bezug: Grenze g = 5.1 % aus der Eichung des Bauform-Laufs (|S| = 50).

## Orakel-Wechsel (Saat 1, `20261219-211952_s200_orakel`, Paper-Stand zuerst)

Paper-Wert und Orakel aus demselben Lauf (Paper-Stand zuerst gelöst, Kappe = Paper-Wert); berichtet wird die Nachmessung des Orakel-Stands.

| Arm | Orakel (s) | Paper im Orakel-Lauf (s) | Orakel / Paper | / RLS | schneller | p | / Lbb | schneller | p | B&C-Faktor zum Online-Lauf (Median) |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| A1 | 1654 | 2335 | 0.710 | 0.739 | 10/12 | 0.176 | 0.671 | 10/12 | 0.002 | 0.72 |
| C1 | 1557 | 2235 | 0.698 | 0.696 | 10/12 | 0.042 | 0.632 | 10/12 | 0.002 | 0.74 |
| RLS | 2241 | 3011 | 0.745 | – | – | – | 0.908 | 3/12 | 0.677 | 0.81 |
| Lbb | 2470 | 3000 | 0.824 | 1.101 | 9/12 | 0.677 | – | – | – | 0.69 |

## Je Instanz (Paper-Regel, Gesamtzeit in s)

| Instanz | A Mittel | C Mittel | RLS | Lbb |
|---|--:|--:|--:|--:|
| sslp1_50_40_200 | 2092 | 2210 | 4750 | 2875 |
| sslp2_50_40_200 | 3636 | 3987 | 7275 | 5286 |
| sslp3_50_40_200 | 1633 | 1071 | 2896 | 2158 |
| sslp1_40_50_200 | 8562 | 10800 | 6912 | 10800 |
| sslp2_40_50_200 | 10800 | 10800 | 7102 | 10800 |
| sslp3_40_50_200 | 1849 | 1574 | 5458 | 4649 |
| sslp1_30_70_200 | 2323 | 2463 | 4659 | 3412 |
| sslp2_30_70_200 | 4595 | 4673 | 6232 | 7287 |
| sslp3_30_70_200 | 3687 | 3874 | 4824 | 3594 |
| sslp1_20_100_200 | 2719 | 2625 | 3063 | 2512 |
| sslp2_20_100_200 | 2749 | 3049 | 3189 | 2623 |
| sslp3_20_100_200 | 3145 | 3222 | 2820 | 2368 |
