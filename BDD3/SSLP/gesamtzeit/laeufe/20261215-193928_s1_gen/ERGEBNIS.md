# Block S1: Gewinn des Wechsels Wurzel → B&C: `20261215-193928_s1_gen`

Quelle `gesamtzeit\laeufe\20261213-184607_freigabe_netz13`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3. Stände bis 2 % Lücke, B&C-Limit min(3600, T_ref − Wirtszeit + 60) s; T_ref = Gesamtzeit der Quelle bei KP 0,5 %. Nicht gelöst: 7200 s. SGM mit Shift 10 s. Beschreibend. Verfahren im Kopf von `gesamtzeit/switch_staende.py`.

## reih_zent_b0.05_netz_szen

| Instanz | T_ref (KP 0,5 %) | bester Stand | Lücke dort | Wirt + B&C | bester / T_ref |
|---|--:|---|--:|--:|--:|
| gen101_20_100_50 | 229 | 0.75, L0.75 | 0.75 % | 151 + 38 | 0.823 |
| gen102_20_100_50 | 175 | L0.75 | 0.73 % | 120 + 45 | 0.944 |
| gen103_20_100_50 | 536 | L1 | 1.00 % | 292 + 110 | 0.751 |
| gen104_30_70_50 | 312 | L1.25 | 1.25 % | 251 + 53 | 0.974 |
| gen105_30_70_50 | 2010 | 0.25, 0.35 | 1.09 % | 534 + 99 | 0.315 |
| gen106_30_70_50 | 421 | L1.5 | 1.49 % | 320 + 72 | 0.932 |
| gen107_40_50_50 | 300 | 0.75 | 1.57 % | 242 + 14 | 0.853 |
| gen108_40_50_50 | 171 | L1.5 | 1.50 % | 95 + 16 | 0.653 |
| gen109_40_50_50 | 495 | – | – | – | 1 |
| gen110_50_40_50 | 336 | 0.25 | 1.01 % | 537 + 7 | 1.000 |
| gen111_50_40_50 | 216 | L1.5 | 1.47 % | 105 + 6 | 0.514 |
| gen112_50_40_50 | 426 | – | – | – | 1 |

**Gewinn des besten Standes:** SGM bester 280 s gegen KP 0,5 % 360 s, Verhältnis 0.777.

Feste Regeln über alle Instanzen (SGM; fehlender Stand = Bezug KP 0,5 %):

| Regel | SGM (s) | / KP 0,5 % | gelöst |
|---|--:|--:|--:|
| KP 0.25 % | 356 | 0.989 | 12/12 |
| KP 0.35 % | 342 | 0.951 | 12/12 |
| KP 0.5 % | 360 | 1.000 | 12/12 |
| KP 0.75 % | 418 | 1.161 | 11/12 |
| KP 1 % | 350 | 0.972 | 12/12 |
| KP 1.5 % | 350 | 0.972 | 12/12 |
| Lücke ≤ 1.5 % | 1425 | 3.961 | 6/12 |
| Lücke ≤ 1.25 % | 1078 | 2.995 | 7/12 |
| Lücke ≤ 1 % | 1082 | 3.006 | 7/12 |
| Lücke ≤ 0.75 % | 1493 | 4.148 | 6/12 |
| Lücke ≤ 0.5 % | 1285 | 3.571 | 7/12 |
| Lücke ≤ 0.35 % | 1367 | 3.800 | 7/12 |
| Lücke ≤ 0.25 % | 1515 | 4.210 | 7/12 |

## Prüfungen

- Rückgaben: 39 von 39 mit 0 (geplant 39).
- B&C-Optimum gegen z*: größte relative Abweichung 5.2e-16 über 34 Stände.
