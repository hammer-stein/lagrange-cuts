# Reihungsverfahren mit Orakel: Ergebnis `20261204-135647_vergleich`

Lauf `20261204-135647_vergleich`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Zeitlimit 3600 s (Wirtsuhr, Orakel bei angehaltener Uhr), 4 Instanzen × 4 Arme, alle gleichzeitig. Lücke in % zu z* (C&L `_BnC.txt`). Hauptgröße: Zeit bis 1 % Lücke, nicht erreicht = 3600 s, SGM mit Shift 10 s. Einzelverhältnis = (t_a + 10) / (t_b + 10). Regeln aus `reihung/PROTOKOLL.md` bzw. `mittel_cuts/PROTOKOLL.md` (Schritt 4b). Neue Arme enden zusätzlich bei Lücke ≤ 1 % („ziel“) oder nach 12.0 h Wandzeit („wand“); Endlücke und Lücke bei 3.600 s sind für sie daher nicht mit den übrigen Armen vergleichbar. Alle Arme liefen gleichzeitig.

Verfahren: lg = `LG_b0.05_e0_RstrMIP_K10_d0.5`; reih_zent_b0.05_s0.1 = `R_reih_zentriert_b0.05_e0_s0.1_cache_RstrMIP_K10_d0.5`; reih_zent_b0.05_s0.3 = `R_reih_zentriert_b0.05_e0_s0.3_cache_RstrMIP_K10_d0.5`; reih_rls_b0.05_s0.1 = `R_reih_rls_b0.05_e0_s0.1_cache_RstrMIP_K10_d0.5`

## Vorab-Regeln

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| reih_zent_b0.05_s0.1 | lg | 0.530 | 0.86 | 0 | 4 / 0 | G1 **erfüllt** |
| reih_rls_b0.05_s0.1 | reih_zent_b0.05_s0.1 | 1.858 | 4.28 | 2 | 1 / 3 | zentrierte Suche **begründet** |

Regeln: **G1** Hauptarm gegen lg: SGM ≤ 0,75, mindestens 3 von 4 schneller, kein Einzel > 1,25. **σ = 0**: SGM ≤ 0,75 gegen lg, sonst Abbruchsignal. **Batch**: Wechsel von β = 5 % nur bei SGM ≤ 0,90 gegen den Hauptarm. **Ablation**: Baustein begründet, wenn sein Wegfall das SGM um mindestens 10 % verschlechtert (≥ 1,10). **O1/S1** wie Schritt 4b (gegen den λ̄-Arm).

## Alle Arme gegen lg (beschreibend)

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| reih_zent_b0.05_s0.1 | lg | 0.530 | 0.86 | 0 | 4 / 0 | – |
| reih_zent_b0.05_s0.3 | lg | 0.755 | 1.10 | 0 | 2 / 2 | – |
| reih_rls_b0.05_s0.1 | lg | 0.985 | 1.33 | 1 | 2 / 1 | – |

**σ = 0,3 gegen den Hauptarm (σ = 0,1; beschreibend):**

| Arm | Bezug | SGM-Verhältnis | schlechtestes Einzelverhältnis | Einzel > 1,25 | schneller / langsamer | Urteil |
|---|---|--:|--:|--:|--:|---|
| reih_zent_b0.05_s0.3 | reih_zent_b0.05_s0.1 | 1.424 | 1.54 | 4 | 0 / 4 | – |

## Zusammenfassung je Arm

| Arm | Zeit bis 1 % (SGM, s) | 1 % erreicht | mittlere Endlücke | Lücke 600 / 1800 / 3600 s (Mittel) | MILPs bis 1 % (Median) | Abbrüche |
|---|--:|--:|--:|---|--:|---|
| lg | 776 | 3/4 | 0.55 % | 1.4 / 0.6 / 0.5 | 1297 | kein_cut 4 |
| reih_zent_b0.05_s0.1 | 411 | 4/4 | 0.98 % | 1.1 / 1.0 / 1.0 | 933 | ziel 4 |
| reih_zent_b0.05_s0.3 | 585 | 4/4 | 1.00 % | 1.5 / 1.0 / 1.0 | 1848 | ziel 4 |
| reih_rls_b0.05_s0.1 | 764 | 3/4 | 1.08 % | 1.7 / 1.1 / 1.1 | 1260 | kein_cut 1, ziel 3 |

## Zeit bis 1 % (s)

| Arm | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|--:|--:|--:|
| lg | 223 | 1017 | 431 | – |
| reih_zent_b0.05_s0.1 | 191 | 621 | 285 | 833 |
| reih_zent_b0.05_s0.3 | 246 | 920 | 444 | 1155 |
| reih_rls_b0.05_s0.1 | 191 | 1358 | 352 | – |

## MILPs bis 1 %

| Arm | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|--:|--:|--:|
| lg | 1117 | 2389 | 1297 | – |
| reih_zent_b0.05_s0.1 | 633 | 1233 | 576 | 1316 |
| reih_zent_b0.05_s0.3 | 1297 | 2383 | 1312 | 3388 |
| reih_rls_b0.05_s0.1 | 1115 | 3462 | 1260 | – |

## Iterationen / Abbruch / Ende (s) / Endlücke (%)

| Arm | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|--:|--:|--:|
| lg | 346 / kein_cut / 535 / 0.22 | 463 / kein_cut / 1318 / 0.90 | 278 / kein_cut / 889 / -0.00 | 547 / kein_cut / 3353 / 1.08 |
| reih_zent_b0.05_s0.1 | 130 / ziel / 191 / 1.00 | 202 / ziel / 621 / 0.98 | 111 / ziel / 285 / 0.96 | 193 / ziel / 833 / 1.00 |
| reih_zent_b0.05_s0.3 | 191 / ziel / 246 / 1.00 | 326 / ziel / 920 / 0.99 | 192 / ziel / 444 / 0.99 | 412 / ziel / 1155 / 1.00 |
| reih_rls_b0.05_s0.1 | 140 / ziel / 191 / 0.99 | 591 / ziel / 1358 / 1.00 | 167 / ziel / 352 / 1.00 | 736 / kein_cut / 3503 / 1.31 |

## Neue Arme: Separation und Reihung (Summe über Instanzen)

Separationen = Szenarien mit Suche (A2: nach RstrMIP-Ausschluss); Cut-Anteil; Anteil der Cuts aus dem obersten Batch der Iteration; MILPs je Separation (Mittel); s je MILP; Verletzung des Cuts / Vorhersage beim frischen λ' (Median, nur zentrierte Suche); Iterationen mit Erneuerung der Reihung.

| Arm | Separationen | Cut-Anteil | Cuts aus Batch 1 | MILPs je Sep. | s je MILP | Cut / ĥ(λ') | Erneuerungen |
|---|--:|--:|--:|--:|--:|--:|--:|
| reih_zent_b0.05_s0.1 | 1276 | 97% | 100% | 2.82 | 0.521 | 0.72 | 28 |
| reih_zent_b0.05_s0.3 | 2426 | 83% | 96% | 3.54 | 0.288 | 0.61 | 50 |
| reih_rls_b0.05_s0.1 | 6374 | 37% | 68% | 2.07 | 0.239 | – | 127 |

## Neue Arme: Abdeckung der Szenarien

Je Instanz: Szenarien nie bearbeitet / längste Wartezeit eines Szenarios auf die nächste Bearbeitung (Iterationen) / verschiedene Szenarien je LP-Phase (Median, Minimum) von |S|. Die LP-Phase kommt wie bei Lbb nach τ = ⌈|S|/κ⌉ bearbeiteten Batches; mit festen Batches reihum (Lbb, A1) ist jede LP-Phase voll abgedeckt und die Wartezeit höchstens τ. Gezählt sind alle bearbeiteten Szenarien (A2: auch nach RstrMIP-Ausschluss); Lauf bis zum Ende des Arms.

| Arm | τ | sslp1_20_100_50 | sslp2_30_70_50 | sslp3_40_50_50 | sslp1_50_40_50 |
|---|--:|---|---|---|---|
| reih_zent_b0.05_s0.1 | 25 | 0 / 62 / 48, 39 von 50 | 0 / 80 / 42, 37 von 50 | 0 / 62 / 46, 36 von 50 | 0 / 88 / 39, 36 von 50 |
| reih_zent_b0.05_s0.3 | 25 | 0 / 87 / 41, 30 von 50 | 0 / 113 / 38, 31 von 50 | 0 / 117 / 41, 37 von 50 | 0 / 124 / 34, 21 von 50 |
| reih_rls_b0.05_s0.1 | 25 | 0 / 110 / 33, 23 von 50 | 0 / 333 / 12, 6 von 50 | 0 / 127 / 26, 12 von 50 | 0 / 437 / 14, 6 von 50 |

## Orakel der neuen Arme (Summe über Instanzen)

| Arm | Suchen | ohne λ* | s je Suche (Mittel / Median / Max) | MILPs je Suche (Median) | Orakelzeit (h) | Wandzeit (h) |
|---|--:|--:|--:|--:|--:|--:|
| reih_zent_b0.05_s0.1 | 2620 | 0 | 30.5 / 28.4 / 120 | 55 | 7.02 | 7.55 |
| reih_zent_b0.05_s0.3 | 4824 | 0 | 30.8 / 28.6 / 120 | 52 | 13.18 | 13.95 |
| reih_rls_b0.05_s0.1 | 6350 | 0 | 34.2 / 32.6 / 120 | 55 | 5.86 | 7.36 |
