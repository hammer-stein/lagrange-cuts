# Reihungsverfahren mit Orakel: Ergebnis `20261203-232550_reihung`

Lauf `20261203-232550_reihung`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Zeitlimit 3600 s (Wirtsuhr, Orakel bei angehaltener Uhr), 4 Instanzen × 9 Arme, alle gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). Hauptgröße: Zeit bis 1 % Lücke, nicht erreicht = 3600 s, SGM mit Shift 10 s. Einzelverhältnis = (t_a + 10) / (t_b + 10). Regeln aus `reihung/PROTOKOLL.md` bzw. `mittel_cuts/PROTOKOLL.md` (Schritt 4b). Neue Arme enden zusätzlich bei Lücke ≤ 0.5 % („ziel“) oder nach 12.0 h Wandzeit („wand“); Endlücke und Lücke bei 3.600 s sind für sie daher nicht mit den übrigen Armen vergleichbar. Alle Arme liefen gleichzeitig. Anfangs war die WS08 überbelegt (Nutzerentscheid), frühe Arme (cl, lg, λ̄) messen also unter höherer Last als spät endende.

Verfahren: cl = `RstrMIP_K10_d0.5_early`; lg = `LG_b0.05_e0_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.2 = `LG_b0.2_e0_mittel_sicher_v0.5_RstrMIP_K10_d0.5`; reih_zent_b0.05_s0 = `R_reih_zentriert_b0.05_e0_s0_cache_RstrMIP_K10_d0.5`; reih_zent_b0.05_s0.1 = `R_reih_zentriert_b0.05_e0_s0.1_cache_RstrMIP_K10_d0.5`; reih_zent_b0.1_s0.1 = `R_reih_zentriert_b0.1_e0_s0.1_cache_RstrMIP_K10_d0.5`; reih_zent_b0.2_s0.1 = `R_reih_zentriert_b0.2_e0_s0.1_cache_RstrMIP_K10_d0.5`; zykl_zent_b0.05_s0.1 = `R_zykl_zentriert_b0.05_e0_s0.1_cache_RstrMIP_K10_d0.5`; lg_sicher_v0.5_b0.2_oa = `LG_b0.2_e0_mittel_sicher_v0.5_orakel_alle_RstrMIP_K10_d0.5`

**Teilbericht:** noch nicht auf allen Instanzen fertig und hier weggelassen: reih_zent_b0.05_s0.3, reih_rls_b0.05_s0.1, lg_sicher_v0.5_b0.2_oa_s0.1, lg_sicher_v0.5_b0.2_oa_s0.3.

## Vorab-Regeln

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| reih_zent_b0.05_s0.1 | lg | 0.591 | 0.89 | 0 | 4 / 0 | G1 **erfüllt** |
| reih_zent_b0.05_s0 | lg | 0.236 | 0.59 | 0 | 4 / 0 | σ = 0 trägt |
| reih_zent_b0.1_s0.1 | reih_zent_b0.05_s0.1 | 1.002 | 1.18 | 0 | 1 / 3 | Batch: β = 5 % bleibt |
| reih_zent_b0.2_s0.1 | reih_zent_b0.05_s0.1 | 1.092 | 1.18 | 0 | 0 / 4 | Batch: β = 5 % bleibt |
| zykl_zent_b0.05_s0.1 | reih_zent_b0.05_s0.1 | 1.101 | 1.20 | 0 | 1 / 3 | Reihung **begründet** |
| lg_sicher_v0.5_b0.2_oa | lg_sicher_v0.5_b0.2 | 0.594 | 0.79 | 0 | 4 / 0 | O1 (4b, Zwischenstand 4 Instanzen) **erfüllt** |

Regeln: **G1** Hauptarm gegen lg: SGM ≤ 0,75, mindestens 3 von 4 schneller, kein Einzel > 1,25. **σ = 0**: SGM ≤ 0,75 gegen lg, sonst Abbruchsignal. **Batch**: Wechsel von β = 5 % nur bei SGM ≤ 0,90 gegen den Hauptarm. **Ablation**: Baustein begründet, wenn sein Wegfall das SGM um mindestens 10 % verschlechtert (≥ 1,10). **O1/S1** wie Schritt 4b (gegen den λ̄-Arm).

## Alle Arme gegen lg (beschreibend)

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| cl | lg | 1.499 | 2.66 | 3 | 1 / 3 | – |
| lg_sicher_v0.5_b0.2 | lg | 0.854 | 1.30 | 1 | 2 / 2 | – |
| reih_zent_b0.05_s0 | lg | 0.236 | 0.59 | 0 | 4 / 0 | – |
| reih_zent_b0.05_s0.1 | lg | 0.591 | 0.89 | 0 | 4 / 0 | – |
| reih_zent_b0.1_s0.1 | lg | 0.592 | 1.05 | 0 | 3 / 1 | – |
| reih_zent_b0.2_s0.1 | lg | 0.645 | 1.06 | 0 | 3 / 1 | – |
| zykl_zent_b0.05_s0.1 | lg | 0.650 | 0.98 | 0 | 4 / 0 | – |
| lg_sicher_v0.5_b0.2_oa | lg | 0.508 | 1.03 | 0 | 3 / 1 | – |

**Neues Verfahren gegen NLbb mit Orakel für alle (gleiche Störung, beschreibend):**

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| reih_zent_b0.05_s0 | lg_sicher_v0.5_b0.2_oa | 0.466 | 0.57 | 0 | 4 / 0 | – |

## Zusammenfassung je Arm

| Arm | Zeit bis 1 % (SGM, s) | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | MILPs bis 1 % (Median) | Abbrüche |
|---|--:|--:|--:|---|--:|---|
| cl | 1188 | 4/4 | 0.54 % | 4.0 / 0.9 / 0.5 | 4901 | frueh 4 |
| lg | 793 | 3/4 | 0.55 % | 1.6 / 0.6 / 0.6 | 1297 | kein_cut 3, zeit 1 |
| lg_sicher_v0.5_b0.2 | 677 | 4/4 | 0.32 % | 1.4 / 0.4 / 0.3 | 1710 | kein_cut 3, zeit 1 |
| reih_zent_b0.05_s0 | 187 | 4/4 | 0.46 % | 0.5 / 0.5 / 0.5 | 174 | ziel 4 |
| reih_zent_b0.05_s0.1 | 468 | 4/4 | 0.50 % | 1.0 / 0.5 / 0.5 | 933 | ziel 4 |
| reih_zent_b0.1_s0.1 | 469 | 4/4 | 0.49 % | 1.2 / 0.5 / 0.5 | 956 | ziel 4 |
| reih_zent_b0.2_s0.1 | 511 | 4/4 | 0.48 % | 1.1 / 0.5 / 0.5 | 1048 | ziel 4 |
| zykl_zent_b0.05_s0.1 | 516 | 4/4 | 0.49 % | 1.2 / 0.5 / 0.5 | 972 | ziel 4 |
| lg_sicher_v0.5_b0.2_oa | 402 | 4/4 | 0.00 % | 0.3 / 0.0 / 0.0 | 784 | kein_cut 4 |

## Zeit bis 1 % (s)

| Arm | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|--:|--:|--:|
| cl | 374 | 1544 | 1044 | 3263 |
| lg | 232 | 1187 | 387 | – |
| lg_sicher_v0.5_b0.2 | 277 | 919 | 505 | 1612 |
| reih_zent_b0.05_s0 | 83 | 207 | 223 | 311 |
| reih_zent_b0.05_s0.1 | 206 | 705 | 345 | 945 |
| reih_zent_b0.1_s0.1 | 244 | 720 | 275 | 986 |
| reih_zent_b0.2_s0.1 | 246 | 835 | 346 | 950 |
| zykl_zent_b0.05_s0.1 | 228 | 846 | 344 | 1049 |
| lg_sicher_v0.5_b0.2_oa | 215 | 517 | 399 | 585 |

## Zeit bis 0.5 % (s; neue Arme enden dort, Endlücken daher nicht vergleichbar)

| Arm | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|--:|--:|--:|
| cl | 438 | – | 1305 | – |
| lg | 327 | – | 464 | – |
| lg_sicher_v0.5_b0.2 | 353 | – | 643 | – |
| reih_zent_b0.05_s0 | 95 | 235 | 226 | 370 |
| reih_zent_b0.05_s0.1 | 326 | 1064 | 454 | 1338 |
| reih_zent_b0.1_s0.1 | 340 | 1115 | 361 | 1388 |
| reih_zent_b0.2_s0.1 | 347 | 1249 | 475 | 1329 |
| zykl_zent_b0.05_s0.1 | 339 | 1161 | 453 | 1651 |
| lg_sicher_v0.5_b0.2_oa | 244 | 583 | 399 | 648 |

## MILPs bis 1 %

| Arm | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|--:|--:|--:|
| cl | 2012 | 3944 | 5858 | 7661 |
| lg | 1117 | 2389 | 1297 | – |
| lg_sicher_v0.5_b0.2 | 1231 | 2188 | 1203 | 4287 |
| reih_zent_b0.05_s0 | 167 | 188 | 167 | 181 |
| reih_zent_b0.05_s0.1 | 633 | 1233 | 576 | 1316 |
| reih_zent_b0.1_s0.1 | 726 | 1187 | 543 | 1391 |
| reih_zent_b0.2_s0.1 | 733 | 1362 | 584 | 1394 |
| zykl_zent_b0.05_s0.1 | 656 | 1289 | 547 | 1335 |
| lg_sicher_v0.5_b0.2_oa | 726 | 841 | 572 | 926 |

## Iterationen / Abbruch / Ende (s) / Endlücke (%)

| Arm | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|--:|--:|--:|
| cl | 15 / frueh / 571 / 0.10 | 21 / frueh / 1611 / 0.86 | 20 / frueh / 1606 / 0.22 | 24 / frueh / 3263 / 1.00 |
| lg | 346 / kein_cut / 608 / 0.22 | 463 / kein_cut / 1552 / 0.90 | 278 / kein_cut / 842 / -0.00 | 530 / zeit / 3602 / 1.09 |
| lg_sicher_v0.5_b0.2 | 137 / kein_cut / 1016 / 0.10 | 140 / kein_cut / 1736 / 0.52 | 62 / kein_cut / 1165 / -0.00 | 119 / zeit / 3629 / 0.67 |
| reih_zent_b0.05_s0 | 65 / ziel / 95 / 0.46 | 78 / ziel / 235 / 0.46 | 53 / ziel / 226 / 0.43 | 71 / ziel / 370 / 0.49 |
| reih_zent_b0.05_s0.1 | 172 / ziel / 326 / 0.49 | 268 / ziel / 1064 / 0.50 | 131 / ziel / 454 / 0.50 | 256 / ziel / 1338 / 0.49 |
| reih_zent_b0.1_s0.1 | 70 / ziel / 340 / 0.49 | 113 / ziel / 1115 / 0.48 | 53 / ziel / 361 / 0.49 | 114 / ziel / 1388 / 0.50 |
| reih_zent_b0.2_s0.1 | 38 / ziel / 347 / 0.49 | 63 / ziel / 1249 / 0.48 | 32 / ziel / 475 / 0.46 | 58 / ziel / 1329 / 0.48 |
| zykl_zent_b0.05_s0.1 | 159 / ziel / 339 / 0.49 | 247 / ziel / 1161 / 0.50 | 131 / ziel / 453 / 0.46 | 264 / ziel / 1651 / 0.49 |
| lg_sicher_v0.5_b0.2_oa | 35 / kein_cut / 470 / 0.00 | 34 / kein_cut / 1042 / 0.00 | 25 / kein_cut / 783 / 0.00 | 30 / kein_cut / 982 / 0.00 |

## Neue Arme: Separation und Reihung (Summe über Instanzen)

Separationen = Szenarien mit Suche (A2: nach RstrMIP-Ausschluss); Cut-Anteil; Anteil der Cuts aus dem obersten Batch der Iteration; MILPs je Separation (Mittel); s je MILP; Verletzung des Cuts / Vorhersage beim frischen λ' (Median, nur zentrierte Suche); Iterationen mit Erneuerung der Reihung.

| Arm | Separationen | Cut-Anteil | Cuts aus Batch 1 | MILPs je Sep. | s je MILP | Cut / ĥ(λ') | Erneuerungen |
|---|--:|--:|--:|--:|--:|--:|--:|
| reih_zent_b0.05_s0 | 534 | 100% | 100% | 1.08 | 1.545 | 0.97 | 13 |
| reih_zent_b0.05_s0.1 | 1740 | 88% | 97% | 3.08 | 0.574 | 0.73 | 37 |
| reih_zent_b0.1_s0.1 | 1760 | 91% | 100% | 3.01 | 0.584 | 0.73 | 37 |
| reih_zent_b0.2_s0.1 | 1910 | 93% | 100% | 2.91 | 0.595 | 0.71 | 40 |
| zykl_zent_b0.05_s0.1 | 1666 | 89% | 98% | 3.21 | 0.652 | 0.73 | 0 |

## Orakel der neuen Arme (Summe über Instanzen)

| Arm | Suchen | ohne λ* | s je Suche (Mittel / Median / Max) | MILPs je Suche (Median) | Orakelzeit (h) | Wandzeit (h) |
|---|--:|--:|--:|--:|--:|--:|
| reih_zent_b0.05_s0 | 1158 | 0 | 31.3 / 28.8 / 104 | 58 | 5.43 | 5.68 |
| reih_zent_b0.05_s0.1 | 3510 | 0 | 31.9 / 28.7 / 120 | 50 | 16.65 | 17.53 |
| reih_zent_b0.1_s0.1 | 3425 | 0 | 32.5 / 30.1 / 121 | 51 | 15.45 | 16.34 |
| reih_zent_b0.2_s0.1 | 3510 | 0 | 31.4 / 28.7 / 120 | 51 | 14.84 | 15.78 |
| zykl_zent_b0.05_s0.1 | 1666 | 0 | 35.4 / 32.6 / 120 | 52 | 10.09 | 11.09 |
