# Block S1: Gewinn des Wechsels Wurzel → B&C: `20261215-195015_s1_s200`

Quelle `gesamtzeit\laeufe\20261214-133813_s200_netz2`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3. Stände bis 2 % Lücke, B&C-Limit min(3600, T_ref − Wirtszeit + 60) s; T_ref = Gesamtzeit der Quelle bei KP 0,5 %. Nicht gelöst: 7200 s. SGM mit Shift 10 s. Beschreibend. Verfahren im Kopf von `gesamtzeit/switch_staende.py`.

## reih_zent_b0.05_netz_szen

| Instanz | T_ref (KP 0,5 %) | bester Stand | Lücke dort | Wirt + B&C | bester / T_ref |
|---|--:|---|--:|--:|--:|
| sslp1_50_40_200 | 2576 | 0.25 | 1.87 % | 1754 + 1009 | 1.000 |
| sslp2_50_40_200 | 2013 | L1.5 | 1.49 % | 1301 + 346 | 0.818 |
| sslp3_50_40_200 | 1072 | L1.5 | 1.47 % | 579 + 20 | 0.559 |
| sslp1_40_50_200 | 3537 | – | – | – | 1 |
| sslp2_40_50_200 | 7200 | – | – | – | 1 |
| sslp3_40_50_200 | 1317 | L1.5 | 1.50 % | 763 + 175 | 0.711 |
| sslp1_30_70_200 | 2556 | L1.5 | 1.49 % | 1106 + 783 | 0.739 |
| sslp2_30_70_200 | 7200 | L1.25 | 1.25 % | 2504 + 2004 | 0.626 |
| sslp3_30_70_200 | 1706 | L1.25 | 1.22 % | 1204 + 303 | 0.883 |
| sslp1_20_100_200 | 801 | L0.75 | 0.75 % | 523 + 247 | 0.962 |
| sslp2_20_100_200 | 1278 | L1 | 0.99 % | 638 + 497 | 0.888 |
| sslp3_20_100_200 | 3391 | L0.75 | 0.75 % | 1669 + 563 | 0.658 |

**Gewinn des besten Standes:** SGM bester 1844 s gegen KP 0,5 % 2288 s, Verhältnis 0.806.

Feste Regeln über alle Instanzen (SGM; fehlender Stand = Bezug KP 0,5 %):

| Regel | SGM (s) | / KP 0,5 % | gelöst |
|---|--:|--:|--:|
| KP 0.25 % | 2334 | 1.020 | 10/12 |
| KP 0.35 % | 2290 | 1.001 | 10/12 |
| KP 0.5 % | 2288 | 1.000 | 10/12 |
| KP 0.75 % | 2389 | 1.044 | 10/12 |
| KP 1 % | 2770 | 1.211 | 9/12 |
| KP 1.5 % | 2633 | 1.151 | 9/12 |
| Lücke ≤ 1.5 % | 3244 | 1.418 | 6/12 |
| Lücke ≤ 1.25 % | 2778 | 1.214 | 9/12 |
| Lücke ≤ 1 % | 3253 | 1.422 | 7/12 |
| Lücke ≤ 0.75 % | 2767 | 1.210 | 8/12 |
| Lücke ≤ 0.5 % | 3556 | 1.554 | 7/12 |
| Lücke ≤ 0.35 % | 2747 | 1.201 | 9/12 |
| Lücke ≤ 0.25 % | 2288 | 1.000 | 10/12 |

## Prüfungen

- Rückgaben: 31 von 31 mit 0 (geplant 31).
- B&C-Optimum gegen z*: größte relative Abweichung 6.1e-09 über 22 Stände.
