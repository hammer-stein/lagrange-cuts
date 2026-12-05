# Szenarienmittel-Cuts: Ergebnis

Lauf `20261204-213711_o4b_A_sslp1_20_100_50 + 20261204-213711_o4b_A_sslp1_50_40_50 + 20261204-213711_o4b_A_sslp2_30_70_50 + 20261204-213711_o4b_A_sslp3_40_50_50`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Zeitlimit 3600 s, 4 Instanzen × 5 Arme in 4 Welle(n), je Instanz alle Arme gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). Hauptgröße: Zeit bis 1 % Lücke, nicht erreicht = 3600 s, verschobenes geometrisches Mittel (SGM, Shift 10 s). Regeln aus `PROTOKOLL.md`.

Verfahren: lg = `LG_b0.05_e0_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.2 = `LG_b0.2_e0_mittel_sicher_v0.5_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.2_oa = `LG_b0.2_e0_mittel_sicher_v0.5_orakel_alle_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.2_oa_s0.1 = `LG_b0.2_e0_mittel_sicher_v0.5_orakel_alle_s0.1_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.2_oa_s0.3 = `LG_b0.2_e0_mittel_sicher_v0.5_orakel_alle_s0.3_RstrMIP_K10_d0.5`

## Vorab-Regeln

R1 je Arm mit λ̄-Cuts gegen lg: (a) SGM-Verhältnis der Zeit bis 1 % ≤ 1,10 und kein Einzelverhältnis > 1,25; (b) auf Instanzen, auf denen keiner der beiden 1 % erreicht, Endlücke ≤ 1,25 × lg.

| Arm | SGM-Verhältnis zu lg | schlechtestes Einzelverhältnis | Instanzen > 1,25 | (b) Endlücken-verhältnisse | R1 |
|---|--:|--:|--:|---|---|
| lg_sicher_v0.5_b0.2 | 0.840 | 1.17 | 0 | – | **erfüllt** |
| lg_sicher_v0.5_b0.2_oa | 0.482 | 0.95 | 0 | – | **erfüllt** |
| lg_sicher_v0.5_b0.2_oa_s0.1 | 1.007 | 1.13 | 0 | 0.99 | **erfüllt** |
| lg_sicher_v0.5_b0.2_oa_s0.3 | 1.364 | 3.28 | 1 | 1.63 | nicht erfüllt |

Kleinstes SGM-Verhältnis zu lg (Sieger für Schritt 4 nach Protokoll): **lg_sicher_v0.5_b0.2_oa** (0.482).

**Regel O1 (Schritt 4 / 4b):** Orakel-Arm gegen den λ̄-Arm gleicher Spezifikation: SGM-Verhältnis ≤ 0,90 und kein Einzelverhältnis > 1,25 → Schritt 5 (Störungstest, Netz). **Zwischenstand auf 4 Instanzen; O1 gilt auf allen 16.**

| Orakel-Arm | λ̄-Arm | SGM-Verhältnis | schlechtestes Einzelverhältnis | Instanzen > 1,25 | schneller / langsamer | O1 |
|---|---|--:|--:|--:|--:|---|
| lg_sicher_v0.5_b0.2_oa | lg_sicher_v0.5_b0.2 | 0.574 | 0.87 | 0 | 4 / 0 | **erfüllt** |

**Robustheit (Schritt 4b, gestörtes Orakel):** je σ-Arm gegen den λ̄-Arm und gegen das ungestörte Orakel. Regel S1: bei σ = 0,1 SGM-Verhältnis zum λ̄-Arm ≤ 0,90 und mindestens 3 von 4 Instanzen schneller; σ = 0,3 beschreibend.

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | schneller / langsamer | S1 |
|---|---|--:|--:|--:|---|
| lg_sicher_v0.5_b0.2_oa_s0.1 | lg_sicher_v0.5_b0.2 | 1.199 | 2.27 | 3 / 1 | nicht erfüllt |
| lg_sicher_v0.5_b0.2_oa_s0.1 | lg_sicher_v0.5_b0.2_oa | 2.089 | 6.74 | 0 / 4 | – |
| lg_sicher_v0.5_b0.2_oa_s0.3 | lg_sicher_v0.5_b0.2 | 1.624 | 3.65 | 2 / 2 | – |
| lg_sicher_v0.5_b0.2_oa_s0.3 | lg_sicher_v0.5_b0.2_oa | 2.830 | 7.63 | 0 / 4 | – |

## Zusammenfassung je Arm

| Arm | Gruppe | Zeit bis 1 % (SGM, s) | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | MILPs bis 1 % (Median) | MILPs gesamt (Mittel) |
|---|---|--:|--:|--:|---|--:|--:|
| lg | alle | 768 | 3/4 | 0.55 % | 1.4 / 0.6 / 0.5 | 1297 | 3278 |
| lg | |S| = 50 | 768 | 3/4 | 0.55 % | 1.4 / 0.6 / 0.5 | 1297 | 3278 |
| lg_sicher_v0.5_b0.2 | alle | 645 | 4/4 | 0.32 % | 1.6 / 0.4 / 0.3 | 1710 | 3567 |
| lg_sicher_v0.5_b0.2 | |S| = 50 | 645 | 4/4 | 0.32 % | 1.6 / 0.4 / 0.3 | 1710 | 3567 |
| lg_sicher_v0.5_b0.2_oa | alle | 370 | 4/4 | 0.00 % | 0.1 / 0.0 / 0.0 | 784 | 1527 |
| lg_sicher_v0.5_b0.2_oa | |S| = 50 | 370 | 4/4 | 0.00 % | 0.1 / 0.0 / 0.0 | 784 | 1527 |
| lg_sicher_v0.5_b0.2_oa_s0.1 | alle | 773 | 3/4 | 0.51 % | 1.2 / 0.5 / 0.5 | 947 | 3026 |
| lg_sicher_v0.5_b0.2_oa_s0.1 | |S| = 50 | 773 | 3/4 | 0.51 % | 1.2 / 0.5 / 0.5 | 947 | 3026 |
| lg_sicher_v0.5_b0.2_oa_s0.3 | alle | 1047 | 2/4 | 0.76 % | 1.4 / 0.8 / 0.8 | 1242 | 3266 |
| lg_sicher_v0.5_b0.2_oa_s0.3 | |S| = 50 | 1047 | 2/4 | 0.76 % | 1.4 / 0.8 / 0.8 | 1242 | 3266 |

## Zeit bis 1 % (s)

| Instanz | lg | lg_sicher_v0.5_b0.2 | lg_sicher_v0.5_b0.2_oa | lg_sicher_v0.5_b0.2_oa_s0.1 | lg_sicher_v0.5_b0.2_oa_s0.3 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 209 | 246 | 198 | 237 | 218 |
| sslp1_50_40_50 | – | 1580 | 526 | – | – |
| sslp2_30_70_50 | 1090 | 980 | 463 | 968 | – |
| sslp3_40_50_50 | 410 | 446 | 385 | 420 | 410 |

## MILPs bis 1 % (uhrunabhängig)

| Instanz | lg | lg_sicher_v0.5_b0.2 | lg_sicher_v0.5_b0.2_oa | lg_sicher_v0.5_b0.2_oa_s0.1 | lg_sicher_v0.5_b0.2_oa_s0.3 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 1117 | 1231 | 726 | 913 | 1183 |
| sslp1_50_40_50 | – | 4287 | 926 | – | – |
| sslp2_30_70_50 | 2389 | 2188 | 841 | 1979 | – |
| sslp3_40_50_50 | 1297 | 1203 | 572 | 947 | 1301 |

## Lücke 600 / 1800 / 3600 s (%)

| Instanz | lg | lg_sicher_v0.5_b0.2 | lg_sicher_v0.5_b0.2_oa | lg_sicher_v0.5_b0.2_oa_s0.1 | lg_sicher_v0.5_b0.2_oa_s0.3 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 0.22 / 0.22 / 0.22 | 0.12 / 0.10 / 0.10 | 0.00 / 0.00 / 0.00 | 0.13 / 0.11 / 0.11 | 0.18 / 0.18 / 0.18 |
| sslp1_50_40_50 | 3.30 / 1.20 / 1.08 | 3.55 / 0.87 / 0.67 | 0.27 / 0.00 / 0.00 | 2.62 / 1.08 / 1.07 | 3.29 / 1.75 / 1.75 |
| sslp2_30_70_50 | 1.92 / 0.90 / 0.90 | 2.07 / 0.52 / 0.52 | 0.06 / 0.00 / 0.00 | 1.67 / 0.85 / 0.85 | 1.95 / 1.09 / 1.09 |
| sslp3_40_50_50 | 0.23 / -0.00 / -0.00 | 0.47 / -0.00 / -0.00 | 0.00 / 0.00 / 0.00 | 0.32 / 0.00 / 0.00 | 0.27 / -0.00 / -0.00 |

## Runden bzw. Iterationen / Abbruch / Ende (s) / Endlücke (%)

| Instanz | lg | lg_sicher_v0.5_b0.2 | lg_sicher_v0.5_b0.2_oa | lg_sicher_v0.5_b0.2_oa_s0.1 | lg_sicher_v0.5_b0.2_oa_s0.3 |
|---|--:|--:|--:|--:|--:|
| sslp1_20_100_50 | 346 / kein_cut / 541 / 0.22 | 137 / kein_cut / 925 / 0.10 | 35 / kein_cut / 445 / 0.00 | 110 / kein_cut / 666 / 0.11 | 128 / kein_cut / 586 / 0.18 |
| sslp1_50_40_50 | 547 / kein_cut / 3473 / 1.08 | 124 / zeit / 3600 / 0.67 | 30 / kein_cut / 865 / 0.00 | 145 / kein_cut / 1942 / 1.07 | 156 / kein_cut / 1852 / 1.75 |
| sslp2_30_70_50 | 463 / kein_cut / 1416 / 0.90 | 140 / kein_cut / 1687 / 0.52 | 34 / kein_cut / 908 / 0.00 | 144 / kein_cut / 1408 / 0.85 | 132 / kein_cut / 1276 / 1.09 |
| sslp3_40_50_50 | 278 / kein_cut / 902 / -0.00 | 62 / kein_cut / 1056 / -0.00 | 25 / kein_cut / 737 / 0.00 | 124 / kein_cut / 1622 / 0.00 | 72 / kein_cut / 1068 / -0.00 |

## Zeitaufteilung (s, Summe über Instanzen)

| Arm | Gruppe | MILP-Zeit | davon Mittel-Phase | Auswahl-MIP | Cut-LP | Benders | Master |
|---|---|--:|--:|--:|--:|--:|--:|
| lg | alle | 4187 | 0 | 2004 | 32 | 43 | 10 |
| lg | |S| = 50 | 4187 | 0 | 2004 | 32 | 43 | 10 |
| lg_sicher_v0.5_b0.2 | alle | 4955 | 509 | 2171 | 32 | 45 | 3 |
| lg_sicher_v0.5_b0.2 | |S| = 50 | 4955 | 509 | 2171 | 32 | 45 | 3 |
| lg_sicher_v0.5_b0.2_oa | alle | 2866 | 1674 | 40 | 7 | 33 | 1 |
| lg_sicher_v0.5_b0.2_oa | |S| = 50 | 2866 | 1674 | 40 | 7 | 33 | 1 |
| lg_sicher_v0.5_b0.2_oa_s0.1 | alle | 4712 | 1129 | 808 | 23 | 43 | 3 |
| lg_sicher_v0.5_b0.2_oa_s0.1 | |S| = 50 | 4712 | 1129 | 808 | 23 | 43 | 3 |
| lg_sicher_v0.5_b0.2_oa_s0.3 | alle | 3990 | 270 | 669 | 27 | 40 | 3 |
| lg_sicher_v0.5_b0.2_oa_s0.3 | |S| = 50 | 3990 | 270 | 669 | 27 | 40 | 3 |

## λ̄-Phase je Arm (Summe über Instanzen)

Unbearbeitete Szenarien = λ̄-Kandidaten; davon sicher ausgelassen (Vorhersage ≤ tol), durch Auswahl ausgelassen (M2/M3), MILP gelöst; MILP ohne Lösung (nur mit kurzem Limit); eingefügt = verletzt; Zeitanteil der λ̄-MILPs an der MILP-Zeit; echte/vorhergesagte Verletzung bei positiver Vorhersage (1 = Schranke exakt, kleiner = schwächere ObjBound, etwa unter M1).

| Arm | Kandidaten | sicher aus | Auswahl aus | λ̄-MILPs | ohne Lösung | eingefügt | Zeitanteil | s je λ̄-MILP | echt/vorhergesagt (Median) |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| lg_sicher_v0.5_b0.2 | 17932 | 15372 | 1238 | 1322 | 0 | 1302 | 10% | 0.385 | 0.92 |
| lg_sicher_v0.5_b0.2_oa | 4470 | 1504 | 1468 | 1498 | 0 | 1418 | 58% | 1.117 | 1.00 |
| lg_sicher_v0.5_b0.2_oa_s0.1 | 19950 | 16341 | 1696 | 1913 | 0 | 1203 | 24% | 0.590 | 0.35 |
| lg_sicher_v0.5_b0.2_oa_s0.3 | 18820 | 16428 | 1125 | 1267 | 0 | 650 | 7% | 0.213 | 0.04 |

## Orakel (Schritt 4, Summe über Instanzen)

λ*-Suchen bei angehaltener Uhr (Start bei λ̄); gefunden = λ* geliefert (sonst Cut bei λ̄); Zeit und MILPs je Suche (Median, Maximum); Gründe des Endes; Orakelzeit = Wandzeit, in der die Wirtsuhr stand.

| Arm | Suchen | gefunden | s je Suche (Median / Max) | MILPs je Suche (Median / Max) | Gründe | Orakelzeit (h) | Wandzeit (h) |
|---|--:|--:|--:|--:|---|--:|--:|
| lg_sicher_v0.5_b0.2_oa | 4470 | 4457 | 10.4 / 120 | 37 / 1001 | delta 3657, gleich 680, qp 14, ub_klein 103, zeit 16 | 4.63 | 5.45 |
| lg_sicher_v0.5_b0.2_oa_s0.1 | 19950 | 19899 | 18.7 / 120 | 33 / 1001 | delta 17582, gleich 2313, ub_klein 2, zeit 53 | 23.59 | 25.15 |
| lg_sicher_v0.5_b0.2_oa_s0.3 | 18820 | 18812 | 22.6 / 120 | 45 / 967 | delta 17419, gleich 1246, qp 18, ub_klein 114, zeit 23 | 24.81 | 26.14 |
