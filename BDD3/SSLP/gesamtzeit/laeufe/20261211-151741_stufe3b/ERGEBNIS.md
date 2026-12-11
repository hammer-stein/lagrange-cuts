# Gesamtzeit bis zum Optimum, Stufe 3b (|S| = 50): Ergebnis `20261211-151741_stufe3b`

Lauf `20261211-151741_stufe3b`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, 12 Instanzen. Wirt bis 3600 s Wirtsuhr (NLrb-Ridge mit Vorhersagezeit), B&C-Limit 3600 s, Leiterregel. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau); nicht gelöst oder übersprungen: 7200 s. SGM mit Shift 10 s. Feste Schwellen aus Stufe 1 (KP*); RLS wie veröffentlicht = Stand des C&L-Frühabbruchs auf dem Pfad von RLS mit Regel (bzw. Ende). Regeln: `reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe 3b“.

## Gesamtzeit je Verfahren

| Verfahren | SGM (s) | gelöst | Lücke beim Abbruch (Median) | Wirt (s, Median) | B&C (s, Median gelöste) |
|---|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K37 (1 %) | 922 | 11/12 | 1.56 % | 280 | 402 |
| NLrb-Ridge NLrb-K7 (1 %) | 1178 | 10/12 | 1.65 % | 209 | 934 |
| Lbb mit Regel (0,25 %) | 664 | 12/12 | 0.80 % | 577 | 37 |
| Lbb ohne Regel | 1053 | 12/12 | 0.39 % | 1023 | 6 |
| RLS mit Regel (0,25 %) | 930 | 12/12 | 1.02 % | 1028 | 50 |
| RLS ohne Regel | 2107 | 12/12 | 0.22 % | 2171 | 3 |
| RLS wie veröffentlicht | 1203 | 12/12 | 0.53 % | 1348 | 12 |

## Vorab-Regel und Vergleiche

| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|--:|--:|--:|---|
| **G1 (bindend)** | NLrb-Ridge NLrb-K37 (1 %) / Lbb mit Regel (0,25 %) | 1.383 | 7 / 5 | 6.02 | **nicht erfüllt** |
| **Schaden (bindend)** | NLrb-Ridge NLrb-K37 (1 %) / Lbb mit Regel (0,25 %) | 1.383 | – | – | **Schaden** (SGM-Verhältnis > 1,00) |
| beschreibend | NLrb-Ridge NLrb-K37 (1 %) / RLS mit Regel (0,25 %) | 0.992 | 7 / 5 | 5.99 | – |
| beschreibend | NLrb-Ridge NLrb-K37 (1 %) / RLS wie veröffentlicht | 0.768 | 7 / 5 | 4.98 | – |
| beschreibend | NLrb-Ridge NLrb-K37 (1 %) / Lbb ohne Regel | 0.877 | 7 / 5 | 5.34 | – |
| beschreibend | NLrb-Ridge NLrb-K37 (1 %) / RLS ohne Regel | 0.440 | 8 / 4 | 3.33 | – |
| beschreibend | NLrb-Ridge NLrb-K7 (1 %) / Lbb mit Regel (0,25 %) | 1.762 | 3 / 9 | 6.48 | – |
| beschreibend | NLrb-Ridge NLrb-K37 (1 %) / NLrb-Ridge NLrb-K7 (1 %) | 0.785 | 6 / 5 | 1.40 | – |
| Regel gegen ohne | Lbb mit Regel (0,25 %) / Lbb ohne Regel | 0.634 | 11 / 1 | 2.06 | – |
| Regel gegen ohne | RLS mit Regel (0,25 %) / RLS ohne Regel | 0.444 | 12 / 0 | 0.59 | – |
| Regel gegen veröffentlicht | RLS mit Regel (0,25 %) / RLS wie veröffentlicht | 0.775 | 12 / 0 | 0.90 | – |

G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzelverhältnis (t_a + 10) / (t_b + 10) > 1,25. Schaden: SGM-Verhältnis > 1,00 (RIDGE_PLAN.md Schritt 5).

## Bezug Stufe 3 (gleiche Wirte und Modelle, anderer Lauf, `20261210-211649_stufe3_ridge`; beschreibend)

| Arm, Stand | SGM-Verhältnis Stufe 3b / Stufe 3 | schneller / langsamer | schlechtestes Einzel |
|---|--:|--:|--:|
| NLrb-Ridge NLrb-K37 (1 %) | 1.030 | 4 / 7 | 1.45 |
| NLrb-Ridge NLrb-K7 (1 %) | 1.070 | 4 / 6 | 1.57 |
| Lbb mit Regel (0,25 %) | 0.916 | 11 / 1 | 1.45 |
| Lbb ohne Regel | 0.914 | 11 / 1 | 1.03 |
| RLS mit Regel (0,25 %) | 0.921 | 12 / 0 | 0.98 |
| RLS ohne Regel | 0.977 | 9 / 3 | 1.10 |
| RLS wie veröffentlicht | 0.940 | 11 / 1 | 1.10 |

## Alle Stände der Abbruchregel (beschreibend, Schwelle nachträglich gewählt)

Zelle: SGM der Gesamtzeit (s) und gelöste Instanzen.

| Arm | KP 0.25 % | KP 0.5 % | KP 0.75 % | KP 1 % | KP 1.5 % | KP 2 % | Ende |
|---|--:|--:|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K37 | 669 (12/12) | 651 (12/12) | 721 (11/12) | 922 (11/12) | 1018 (11/12) | 1504 (10/12) | 3226 (12/12) |
| NLrb-Ridge NLrb-K7 | 603 (12/12) | 645 (12/12) | 816 (11/12) | 1178 (10/12) | 1375 (9/12) | 2411 (6/12) | 3150 (12/12) |
| Lbb | 664 (12/12) | 792 (11/12) | 1135 (9/12) | 1312 (9/12) | 2689 (5/12) | 2956 (5/12) | 1053 (12/12) |
| RLS (Regel) | 930 (12/12) | 973 (11/12) | 2985 (6/12) | 4783 (2/12) | 6282 (2/12) | 7200 (0/12) | 2107 (12/12) |

Gegen Lbb mit Regel (0,25 %): SGM-Verhältnis (schneller / langsamer, schlechtestes Einzel).

| Arm | KP 0.25 % | KP 0.5 % | KP 0.75 % | KP 1 % | KP 1.5 % | KP 2 % | Ende |
|---|--:|--:|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K37 | 1.007 (5/7, 1.38) | 0.980 (8/4, 2.97) | 1.084 (8/4, 6.02) | 1.383 (7/5, 6.02) | 1.525 (5/7, 7.70) | 2.246 (5/7, 16.39) | 4.799 (0/12, 11.69) |
| NLrb-Ridge NLrb-K7 | 0.910 (5/7, 1.40) | 0.971 (7/5, 2.55) | 1.225 (7/5, 6.02) | 1.762 (3/9, 6.48) | 2.054 (3/9, 16.39) | 3.592 (3/9, 16.39) | 4.687 (0/12, 11.69) |
| RLS (Regel) | 1.394 (1/11, 2.33) | 1.459 (0/12, 2.17) | 4.443 (0/12, 28.64) | 7.109 (1/11, 28.64) | 9.333 (0/12, 28.64) | 10.695 (0/12, 28.64) | 3.140 (1/11, 6.96) |

## Gleiche Lücke zu z* (Diagnose, erster Stand mit Lücke ≤ g)

Zelle: Median über die Instanzen, die die Lücke erreichen: B&C (s, Limit zählt 3600) / Knoten / Zeilen / Wirt (s); in Klammern erreicht, davon ohne Optimum oder übersprungen.

| Arm | Lücke ≤ 1 % | Lücke ≤ 0.5 % | Lücke ≤ 0.25 % |
|---|--:|--:|--:|
| NLrb-Ridge NLrb-K37 | 104 / 1538 / 1026 / 284 (10, 0) | 9 / 188 / 1066 / 487 (7, 0) | 3 / 61 / 1157 / 567 (5, 0) |
| NLrb-Ridge NLrb-K7 | 91 / 1399 / 1097 / 285 (10, 0) | 10 / 210 / 1167 / 474 (8, 0) | 4 / 62 / 1445 / 1468 (7, 0) |
| Lbb | 52 / 1538 / 1068 / 364 (9, 0) | 9 / 259 / 1079 / 394 (7, 0) | 3 / 72 / 1174 / 526 (5, 0) |
| RLS (Regel) | 27 / 439 / 1941 / 810 (10, 0) | 11 / 129 / 1947 / 868 (7, 0) | 3 / 52 / 1991 / 973 (7, 0) |

## Stütze am Optimum (Diagnose, `stuetze` in `gesamtzeit/lauf.py`)

Zelle: Median über Instanzen: Lücke bei x* (%) / Anteil der Nachbarn von x* mit Masterschranke < z* / Median von (z* − M(y)) / |z*| über die Nachbarn (%; > 0 = per Schranke nicht abschneidbar). Nachbarn: eine Anlage auf oder zu, ein Tausch offen ↔ zu.

| Arm | KP 1 % | KP 0,25 % | Lücke ≤ 1 % | Lücke ≤ 0.5 % | Lücke ≤ 0.25 % |
|---|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K37 | 1.20 / 0.40 / -0.15 | 0.57 / 0.17 / -0.82 | 0.67 / 0.28 / -0.70 | 0.39 / 0.05 / -1.21 | 0.20 / 0.00 / -0.88 |
| NLrb-Ridge NLrb-K7 | 1.31 / 0.50 / 0.04 | 0.62 / 0.13 / -1.01 | 0.77 / 0.26 / -0.71 | 0.40 / 0.03 / -1.23 | 0.19 / 0.00 / -1.62 |
| Lbb | 1.20 / 0.50 / -0.03 | 0.49 / 0.13 / -0.98 | 0.75 / 0.23 / -0.56 | 0.30 / 0.04 / -1.21 | 0.17 / 0.00 / -1.65 |
| RLS (Regel) | 4.26 / 0.90 / 2.71 | 0.41 / 0.03 / -1.54 | 0.39 / 0.04 / -1.45 | 0.22 / 0.00 / -1.88 | 0.13 / 0.00 / -2.20 |

B&C-Lösung = x*: 300 von 300 gelösten Ständen.

## Bezug Stufe 2 (anderer Lauf, `20261209-130727_stufe2`; beschreibend, Lastrauschen zwischen Läufen ±30 %)

| Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel |
|---|--:|--:|--:|
| NLrb-Ridge NLrb-K37 (1 %) / NLrb-Orakel σ 0,1 (Stufe 2) | 2.504 | 1 / 11 | 12.73 |
| NLrb-Orakel σ 0,1 (Stufe 2) / Lbb mit Regel (Stufe 2) | 0.641 | 12 / 0 | 0.95 |
| Lbb mit Regel: Stufe 3b / Stufe 2 | 1.161 | 1 / 11 | 1.59 |

- NLrb-Ridge NLrb-K37 (`netz_sslp/ridge_online/20261210-190747_nlrb_k37/modell.npz`): 55988 Vorschläge, Anteil an der Wirtszeit 19.4%, gekappt 0.
- NLrb-Ridge NLrb-K7 (`netz_sslp/ridge_online/20261210-190747_nlrb_k7/modell.npz`): 64408 Vorschläge, Anteil an der Wirtszeit 0.9%, gekappt 0.

## Gesamtzeit je Instanz (s; * = nicht gelöst)

| Verfahren | sslp1_50_40_50 | sslp2_50_40_50 | sslp3_50_40_50 | sslp1_40_50_50 | sslp2_40_50_50 | sslp3_40_50_50 | sslp1_30_70_50 | sslp2_30_70_50 | sslp3_30_70_50 | sslp1_20_100_50 | sslp2_20_100_50 | sslp3_20_100_50 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| NLrb-Ridge NLrb-K37 (1 %) | 684 | 619 | 306 | 763 | 2621 | 416 | 1645 | 7200* | 951 | 204 | 1117 | 1297 |
| NLrb-Ridge NLrb-K7 (1 %) | 1160 | 438 | 233 | 1936 | 7200* | 389 | 1190 | 7200* | 1229 | 311 | 1115 | 2842 |
| Lbb mit Regel (0,25 %) | 943 | 982 | 508 | 800 | 3310 | 528 | 430 | 1188 | 678 | 242 | 299 | 430 |
| Lbb ohne Regel | 3582 | 1784 | 658 | 1244 | 1602 | 843 | 877 | 1340 | 1310 | 479 | 449 | 778 |
| RLS mit Regel (0,25 %) | 1909 | 1493 | 976 | 1230 | 1290 | 1244 | 564 | 1193 | 973 | 465 | 466 | 527 |
| RLS ohne Regel | 4899 | 3799 | 3600 | 3681 | 2705 | 2208 | 1162 | 2152 | 1804 | 1448 | 795 | 991 |
| RLS wie veröffentlicht | 4899 | 1806 | 1178 | 1447 | 1496 | 1508 | 733 | 1439 | 1341 | 553 | 520 | 653 |

## Wirte

| Arm | sslp1_50_40_50 | sslp2_50_40_50 | sslp3_50_40_50 | sslp1_40_50_50 | sslp2_40_50_50 | sslp3_40_50_50 | sslp1_30_70_50 | sslp2_30_70_50 | sslp3_30_70_50 | sslp1_20_100_50 | sslp2_20_100_50 | sslp3_20_100_50 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NLrb-Ridge NLrb-K37 | 461 / zeit / 3600 | 460 / zeit / 3600 | 295 / kein_cut / 1739 | 443 / zeit / 3600 | 436 / zeit / 3600 | 422 / zeit / 3600 | 468 / zeit / 3600 | 412 / zeit / 3600 | 525 / zeit / 3600 | 433 / kein_cut / 1836 | 504 / zeit / 3600 | 674 / zeit / 3600 |
| NLrb-Ridge NLrb-K7 | 475 / zeit / 3601 | 501 / zeit / 3600 | 308 / kein_cut / 1370 | 473 / zeit / 3600 | 496 / zeit / 3600 | 413 / zeit / 3600 | 541 / zeit / 3600 | 500 / zeit / 3600 | 550 / zeit / 3600 | 473 / kein_cut / 1794 | 732 / zeit / 3600 | 635 / zeit / 3600 |
| Lbb | 547 / kein_cut / 3574 | 471 / kein_cut / 1777 | 233 / kein_cut / 658 | 469 / kein_cut / 1180 | 429 / kein_cut / 1299 | 278 / kein_cut / 843 | 429 / kein_cut / 865 | 463 / kein_cut / 1311 | 500 / kein_cut / 1308 | 346 / kein_cut / 478 | 310 / kein_cut / 443 | 429 / kein_cut / 775 |
| RLS (Regel) | 25 / zeit / 4861 | 28 / zeit / 3793 | 34 / zeit / 3600 | 38 / zeit / 3601 | 54 / kein_cut / 2574 | 27 / kein_cut / 2208 | 38 / kein_cut / 1159 | 47 / kein_cut / 2134 | 26 / kein_cut / 1803 | 41 / kein_cut / 1447 | 33 / kein_cut / 793 | 35 / kein_cut / 988 |

Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).

## Last (Lastprobe alle 5 min, feste Rechenarbeit auf 1 Kern)

- NLrb-Ridge NLrb-K37: Lastfaktor geometrisch 1.01 (1.00–1.02; 1 = Median aller Proben, größer = langsamer).
- NLrb-Ridge NLrb-K7: Lastfaktor geometrisch 1.01 (1.00–1.02; 1 = Median aller Proben, größer = langsamer).
- Lbb: Lastfaktor geometrisch 1.01 (1.00–1.02; 1 = Median aller Proben, größer = langsamer).
- RLS (Regel): Lastfaktor geometrisch 1.02 (1.01–1.02; 1 = Median aller Proben, größer = langsamer).

Empfindlichkeit (nicht vorab geregelt): gelöste Gesamtzeiten durch den Lastfaktor ihres Jobs:

| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|--:|--:|--:|---|
| G1 lastbereinigt | NLrb-Ridge NLrb-K37 (1 %) / Lbb mit Regel (0,25 %) | 1.384 | 7 / 5 | 6.13 | – |

## Prüfungen und Orakel

- Optimum des B&C gegen z*: größte relative Abweichung 2.18e-08 über 300 gelöste Stände.
- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung 9.54e-13 über 327 Stände.
- Rückgaben: 48 von 48 mit 0.
