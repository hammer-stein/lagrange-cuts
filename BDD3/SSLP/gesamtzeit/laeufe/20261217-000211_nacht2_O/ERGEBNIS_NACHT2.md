# Nachtlauf 2: Ergebnis auf 12 frischen Instanzen

O-Lauf `20261217-000211_nacht2_O`, dichte Stände `20261217-022203_nacht2_S`, 2026-12-17 02:48. Plan `netz_sslp/PLAN_NACHT2.md` (Regeln vorab). Gesamtzeit = Wirtsuhr am Stand + B&C; nicht gelöst als Intervall [Wirt + Limit, 7200 s]. SGM mit Shift 10 s.

## Prüfungen

- Rückgaben ≠ 0: 0 
- z*-Übereinstimmung über alle Arme: größte relative Abweichung 3.3e-08 (12/12 Instanzen mit gelöstem Stand)
- Misch U-B → N2 (1 %): Übergabe in 12/12 Instanzen
- Misch U-B → N2 (2 %): Übergabe in 12/12 Instanzen
- Misch U-B → N2 (0,5 %): Übergabe in 12/12 Instanzen
- Misch SU-A → N2 (1 %): Übergabe in 12/12 Instanzen

## Hauptvergleich: Paper-Regel (C&L) für alle Arme

Bester Arm (kleinstes SGM, streng = obere Intervallgrenze): **Misch U-B → N2 (1 %)**. Ausschluss nur, wenn ein Arm auch günstig gerechnet (Arm unten, bester Arm oben) signifikant langsamer ist: exakter Wilcoxon einseitig auf log(t + 10), Holm über die Arme, α = 0,05; Vorzeichentest und Bootstrap (95 %) des SGM-Verhältnisses (streng: Arm oben / bester unten) dazu.

| Arm | Stand | SGM (s) unten / oben | zensiert | / bester (streng) | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | p Vorzeichen | Status |
|---|---|--:|--:|--:|---|--:|--:|--:|---|
| Misch U-B → N2 (1 %) | paper | 560 / 560 | 0 | 1.000 | [1.00; 1.00] | – | – | – | bester |
| U-B | paper | 564 / 564 | 0 | 1.006 | [0.90; 1.14] | 6/12 | 0.515 (1.000) | 0.613 | Kandidat |
| Misch U-B → N2 (2 %) | paper | 567 / 567 | 0 | 1.012 | [0.99; 1.04] | 7/12 | 0.485 (1.000) | 0.806 | Kandidat |
| Misch U-B → N2 (0,5 %) | paper | 585 / 585 | 0 | 1.044 | [0.97; 1.13] | 7/12 | 0.339 (1.000) | 0.806 | Kandidat |
| SU-A | paper | 644 / 644 | 0 | 1.147 | [1.06; 1.24] | 3/12 | 0.008 (0.032) | 0.073 | ausgeschlossen |
| Lbb | paper | 645 / 645 | 0 | 1.149 | [1.02; 1.32] | – | – | – | Bezug |
| Misch SU-A → N2 (1 %) | paper | 652 / 652 | 0 | 1.162 | [1.06; 1.28] | 2/12 | 0.005 (0.023) | 0.019 | ausgeschlossen |
| Netz 2 alt (E* = 3) | paper | 653 / 653 | 0 | 1.163 | [1.07; 1.30] | 2/12 | 0.002 (0.017) | 0.019 | ausgeschlossen |
| Kern-Ridge | paper | 660 / 660 | 0 | 1.175 | [1.09; 1.27] | 1/12 | 0.001 (0.006) | 0.003 | ausgeschlossen |
| Netz 2 ohne Attention | paper | 679 / 679 | 0 | 1.208 | [1.08; 1.37] | 3/12 | 0.003 (0.021) | 0.073 | ausgeschlossen |
| Netz 2 neu | paper | 682 / 682 | 0 | 1.213 | [1.11; 1.33] | 1/12 | 0.000 (0.004) | 0.003 | ausgeschlossen |
| RLS (veröffentlicht) | paper | 801 / 801 | 0 | 1.422 | [1.26; 1.61] | – | – | – | Bezug |

Gegen die Bezüge (streng: Arm oben / Bezug unten; Wilcoxon zweiseitig):

| Arm | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|
| Netz 2 neu | 0.853 | 11/12 | 0.001 | 1.056 | 4/12 | 0.129 |
| Netz 2 alt (E* = 3) | 0.818 | 11/12 | 0.001 | 1.013 | 5/12 | 0.733 |
| Netz 2 ohne Attention | 0.849 | 10/12 | 0.016 | 1.052 | 5/12 | 0.339 |
| Kern-Ridge | 0.826 | 11/12 | 0.002 | 1.023 | 6/12 | 0.569 |
| SU-A | 0.806 | 10/12 | 0.012 | 0.998 | 5/12 | 0.677 |
| U-B | 0.708 | 11/12 | 0.003 | 0.876 | 8/12 | 0.204 |
| Misch U-B → N2 (1 %) | 0.703 | 11/12 | 0.001 | 0.871 | 9/12 | 0.052 |
| Misch U-B → N2 (2 %) | 0.712 | 11/12 | 0.001 | 0.881 | 9/12 | 0.064 |
| Misch U-B → N2 (0,5 %) | 0.734 | 11/12 | 0.001 | 0.909 | 7/12 | 0.266 |
| Misch SU-A → N2 (1 %) | 0.817 | 11/12 | 0.001 | 1.011 | 4/12 | 0.470 |

Zusammensetzung (Median je Arm): Wirtsuhr am Stand, B&C, Phase des Stands.

| Arm | Wirt (s) | B&C (s) | Phase |
|---|--:|--:|--:|
| Misch U-B → N2 (1 %) | 542 | 3 | 10 |
| U-B | 615 | 3 | 12 |
| Misch U-B → N2 (2 %) | 544 | 3 | 10 |
| Misch U-B → N2 (0,5 %) | 599 | 2 | 11 |
| SU-A | 670 | 2 | 15 |
| Lbb | 701 | 3 | 14 |
| Misch SU-A → N2 (1 %) | 628 | 2 | 13 |
| Netz 2 alt (E* = 3) | 632 | 5 | 12 |
| Kern-Ridge | 661 | 7 | 12 |
| Netz 2 ohne Attention | 666 | 4 | 12 |
| Netz 2 neu | 651 | 3 | 12 |
| RLS (veröffentlicht) | 800 | 3 | 18 |

**Nicht signifikant schlechter als der beste Arm:** Misch U-B → N2 (1 %), U-B, Misch U-B → N2 (2 %), Misch U-B → N2 (0,5 %).

## Nebenvergleich: KP 0,25 % (Mischformen nach der Übergabe, k = 2); Lbb wie veröffentlicht

Bester Arm (kleinstes SGM, streng = obere Intervallgrenze): **U-B**. Ausschluss nur, wenn ein Arm auch günstig gerechnet (Arm unten, bester Arm oben) signifikant langsamer ist: exakter Wilcoxon einseitig auf log(t + 10), Holm über die Arme, α = 0,05; Vorzeichentest und Bootstrap (95 %) des SGM-Verhältnisses (streng: Arm oben / bester unten) dazu.

| Arm | Stand | SGM (s) unten / oben | zensiert | / bester (streng) | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | p Vorzeichen | Status |
|---|---|--:|--:|--:|---|--:|--:|--:|---|
| U-B | 0.25 | 340 / 340 | 0 | 1.000 | [1.00; 1.00] | – | – | – | bester |
| Misch U-B → N2 (1 %) | u0.25k2 | 342 / 342 | 0 | 1.008 | [0.87; 1.14] | 5/12 | 0.285 (0.285) | 0.387 | Kandidat |
| Misch U-B → N2 (2 %) | u0.25k2 | 368 / 368 | 0 | 1.083 | [0.99; 1.17] | 3/12 | 0.046 (0.106) | 0.073 | Kandidat |
| Misch U-B → N2 (0,5 %) | u0.25k2 | 381 / 381 | 0 | 1.119 | [0.95; 1.26] | 2/12 | 0.032 (0.106) | 0.019 | Kandidat |
| Misch SU-A → N2 (1 %) | u0.25k2 | 423 / 423 | 0 | 1.238 | [1.01; 1.46] | 2/12 | 0.021 (0.106) | 0.019 | Kandidat |
| SU-A | 0.25 | 428 / 428 | 0 | 1.252 | [1.15; 1.36] | 0/12 | 0.000 (0.002) | 0.000 | ausgeschlossen |
| Kern-Ridge | 0.25 | 436 / 436 | 0 | 1.275 | [1.03; 1.50] | 2/12 | 0.021 (0.106) | 0.019 | Kandidat |
| Netz 2 alt (E* = 3) | 0.25 | 452 / 452 | 0 | 1.322 | [1.08; 1.56] | 1/12 | 0.013 (0.094) | 0.003 | Kandidat |
| Netz 2 neu | 0.25 | 454 / 454 | 0 | 1.329 | [1.12; 1.56] | 2/12 | 0.008 (0.064) | 0.019 | Kandidat |
| Netz 2 ohne Attention | 0.25 | 479 / 479 | 0 | 1.399 | [1.10; 1.69] | 1/12 | 0.013 (0.094) | 0.003 | Kandidat |
| Lbb | ende | 796 / 796 | 0 | 2.305 | [1.71; 2.86] | – | – | – | Bezug |
| RLS (veröffentlicht) | paper | 801 / 801 | 0 | 2.320 | [1.70; 2.87] | – | – | – | Bezug |

Gegen die Bezüge (streng: Arm oben / Bezug unten; Wilcoxon zweiseitig):

| Arm | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|
| Netz 2 neu | 0.573 | 11/12 | 0.001 | 0.576 | 11/12 | 0.001 |
| Netz 2 alt (E* = 3) | 0.570 | 11/12 | 0.001 | 0.573 | 12/12 | 0.000 |
| Netz 2 ohne Attention | 0.603 | 12/12 | 0.000 | 0.607 | 12/12 | 0.000 |
| Kern-Ridge | 0.549 | 12/12 | 0.000 | 0.553 | 12/12 | 0.000 |
| SU-A | 0.540 | 11/12 | 0.034 | 0.543 | 11/12 | 0.034 |
| U-B | 0.431 | 11/12 | 0.001 | 0.434 | 11/12 | 0.001 |
| Misch U-B → N2 (1 %) | 0.435 | 11/12 | 0.001 | 0.437 | 12/12 | 0.000 |
| Misch U-B → N2 (2 %) | 0.467 | 11/12 | 0.003 | 0.470 | 11/12 | 0.002 |
| Misch U-B → N2 (0,5 %) | 0.482 | 11/12 | 0.001 | 0.485 | 12/12 | 0.000 |
| Misch SU-A → N2 (1 %) | 0.534 | 12/12 | 0.000 | 0.537 | 12/12 | 0.000 |

Zusammensetzung (Median je Arm): Wirtsuhr am Stand, B&C, Phase des Stands.

| Arm | Wirt (s) | B&C (s) | Phase |
|---|--:|--:|--:|
| U-B | 273 | 8 | 6 |
| Misch U-B → N2 (1 %) | 312 | 7 | 6 |
| Misch U-B → N2 (2 %) | 301 | 7 | 6 |
| Misch U-B → N2 (0,5 %) | 371 | 4 | 7 |
| Misch SU-A → N2 (1 %) | 387 | 9 | 9 |
| SU-A | 364 | 12 | 10 |
| Kern-Ridge | 394 | 16 | 7 |
| Netz 2 alt (E* = 3) | 431 | 25 | 7 |
| Netz 2 neu | 433 | 13 | 7 |
| Netz 2 ohne Attention | 443 | 10 | 8 |
| Lbb | 861 | 3 | 13 |
| RLS (veröffentlicht) | 800 | 3 | 18 |

**Nicht signifikant schlechter als der beste Arm:** U-B, Netz 2 neu, Netz 2 alt (E* = 3), Netz 2 ohne Attention, Kern-Ridge, Misch U-B → N2 (1 %), Misch U-B → N2 (2 %), Misch U-B → N2 (0,5 %), Misch SU-A → N2 (1 %).

Haupt- und Nebenvergleich wählen verschiedene beste Arme (Misch U-B → N2 (1 %) / U-B); vorab festgelegt: der Hauptvergleich gilt.

## Zuschreibungen (Hauptvergleich, beschreibend)

| Vergleich | SGM-Verhältnis | schneller | p (zweiseitig) |
|---|--:|--:|--:|
| Training neu / alt (Netz 2) | 1.043 | 6/12 | 0.424 |
| Attention: ohne / mit | 0.996 | 7/12 | 0.850 |

## Dichte Stände (beschreibend; Regelwahl im Nachhinein auf denselben Instanzen)

| Arm | beste Regel unten | SGM | beste Regel oben | SGM | Paper (O) |
|---|---|--:|---|--:|--:|
| Netz 2 neu | 0.25 | 484 | 0.25 | 577 | 682 |
| Netz 2 alt (E* = 3) | 0.25 | 475 | 0.25 | 563 | 653 |
| Netz 2 ohne Attention | 0.35 | 478 | 0.25 | 479 | 679 |
| Kern-Ridge | 0.25 | 465 | 0.15 | 497 | 660 |
| SU-A | 0.35 | 409 | 0.25 | 428 | 644 |
| U-B | 0.25 | 340 | 0.25 | 340 | 564 |
| Misch U-B → N2 (1 %) | 0.25 | 338 | 0.25 | 338 | 560 |
| Misch U-B → N2 (2 %) | u0.35k2 | 356 | u0.35k2 | 356 | 567 |
| Misch U-B → N2 (0,5 %) | u0.5k1 | 350 | 0.25 | 356 | 585 |
| Misch SU-A → N2 (1 %) | 0.35 | 407 | 0.25 | 423 | 652 |

B&C bei gleicher Lücke (Diagnose, festes Limit):

| Stand | Arm | gelöst | Median B&C (s) |
|---|---|--:|--:|
| L0.75 | Netz 2 neu | 11/12 | 18 |
| L0.75 | Netz 2 ohne Attention | 11/12 | 15 |
| L0.75 | U-B | 12/12 | 47 |
| L0.75 | Misch U-B → N2 (1 %) | 12/12 | 22 |
| L1 | Netz 2 neu | 12/12 | 34 |
| L1 | Netz 2 ohne Attention | 12/12 | 31 |
| L1 | U-B | 12/12 | 213 |
| L1 | Misch U-B → N2 (1 %) | 12/12 | 49 |

## Offene ganzzahlige Punkte am Stand (Median über die Instanzen; „+“ = Pool-Kappe erreicht)

| Arm | Stand | offen (Median) | gekappt |
|---|---|--:|--:|
| Netz 2 neu | paper | 7 | 1/12 |
| Netz 2 neu | 0.25 | 52 | 0/12 |
| Netz 2 alt (E* = 3) | paper | 10 | 0/12 |
| Netz 2 alt (E* = 3) | 0.25 | 34 | 0/12 |
| Netz 2 ohne Attention | paper | 7 | 1/12 |
| Netz 2 ohne Attention | 0.25 | 25 | 0/12 |
| Kern-Ridge | paper | 6 | 0/12 |
| Kern-Ridge | 0.25 | 30 | 0/12 |
| SU-A | paper | 2 | 3/12 |
| SU-A | 0.25 | 12 | 0/12 |
| U-B | paper | 1 | 4/12 |
| U-B | 0.25 | 8 | 1/12 |
| Misch U-B → N2 (1 %) | paper | 4 | 1/12 |
| Misch U-B → N2 (1 %) | u0.25k2 | 18 | 0/12 |
| Misch U-B → N2 (2 %) | paper | 4 | 0/12 |
| Misch U-B → N2 (2 %) | u0.25k2 | 20 | 0/12 |
| Misch U-B → N2 (0,5 %) | paper | 2 | 2/12 |
| Misch U-B → N2 (0,5 %) | u0.25k2 | 4 | 0/12 |
| Misch SU-A → N2 (1 %) | paper | 5 | 0/12 |
| Misch SU-A → N2 (1 %) | u0.25k2 | 11 | 0/12 |

