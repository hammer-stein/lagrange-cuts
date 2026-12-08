# Zwischenstand Gesamtzeit, Stufe 1 (`20261207-205547_gesamtzeit`)

**Vorläufig.** Der Lauf rechnet noch: 51 von 72 Jobs mit Rückgabe 0, 1 mit Fehler (wird nachgerechnet), der Rest läuft oder wartet. Erzeugt mit `gesamtzeit.lauf.bericht` auf Teilmengen; nichts neu gerechnet. Die „gewählten Schwellen“ und die Urteile der Vorab-Regeln gelten nur für die jeweilige Teilmenge, das Ergebnis ist `ERGEBNIS.md` nach Laufende. Die Zeilen „Optimum des B&C gegen z*“ und „LP-Wert der Stände“
unter „Prüfungen“ zählen in beiden Teilen alle bis jetzt gerechneten Stände (auch die der übrigen Jobs). Committet sind
nur die Ordner der fertigen Jobs; laufende, wartende und der fehlgeschlagene Job folgen mit dem Ergebnis.

Rückgaben je Instanz (Arme in der Reihenfolge `reih_zent_b0.05_s0.3`, `nrls_s0.1`, `reih_zent_b0.05_s0.1`, `lg`, `cl_regel`, `cl`; 0 = fertig, 1 = Fehler, · = läuft oder wartet):

```
sslp1_50_40_200   0 0 0 0 0 0
sslp2_50_40_200   0 0 0 0 0 0
sslp3_50_40_200   0 0 1 0 0 0
sslp1_40_50_200   0 0 0 0 0 0
sslp2_40_50_200   · 0 0 0 0 0
sslp3_40_50_200   · 0 0 0 0 0
sslp1_30_70_200   · · · 0 0 0
sslp2_30_70_200   · · · 0 0 0
sslp3_30_70_200   · · · 0 0 0
sslp1_20_100_200  · · · 0 0 0
sslp2_20_100_200  · · · 0 0 0
sslp3_20_100_200  · · · 0 0 0
```

# Teil A: Arme, die auf allen 12 Instanzen fertig sind


Lauf `20261207-205547_gesamtzeit`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Wirt bis 3600 s Wirtsuhr (Orakelzeit nicht gezählt), B&C-Limit 3600 s, 12 Instanzen × 3 Arme. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau). Nicht gelöst, übersprungen oder fehlend: 7200 s. SGM mit Shift 10 s. Abbruchregel: erste Phase mit ΔLB < g (Phase = |S| bearbeitete Szenarien bzw. eine RLS-Runde). Regeln: `reihung/PROTOKOLL.md`.

### Gesamtzeit je Schwelle (SGM, s; gelöst)

| Arm | 0.25 % | 0.5 % | 0.75 % | 1 % | 1.5 % | 2 % | Ende | beste Schwelle | Spanne max/min |
|---|--:|--:|--:|--:|--:|--:|--:|---|--:|
| Lbb | 2412 (9) | 2710 (8) | 3054 (7) | 3242 (6) | 4050 (5) | 4789 (4) | 2969 (10) | 0.25 % | 1.99 |
| RLS (Regel) | 2771 (12) | 2924 (10) | 3732 (8) | 5029 (4) | 5560 (2) | 6135 (1) | 3526 (12) | 0.25 % | 2.21 |
| RLS (veröffentlicht) | – | – | – | – | – | – | 3668 (11) | Ende | 1.00 |

RLS (veröffentlicht) zählt nur am eigenen Ende (Frühabbruch nach C&L).

### Vorab-Regeln

| Regel | Vergleich | Schwellen | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|---|--:|--:|--:|---|
| RLS Regel gegen veröff. (beschreibend) | RLS (Regel) / RLS (veröffentlicht) | 0.25 % / Ende | 0.756 | 12 / 0 | 0.95 | – |
| Lbb Regel gegen ohne (beschreibend) | Lbb / Lbb | 0.25 % / Ende | 0.813 | 8 / 2 | 1.46 | – |

G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25. Stufe 1 wählt die Schwellen auf denselben Instanzen, auf denen sie misst; belastbar ist Stufe 2 (|S| = 50).

### Stand je Schwelle (Median über Instanzen)

| Arm | Schwelle | Phase | Lücke | Wirt (s) | B&C (s, gelöste) | Knoten | gelöst |
|---|---|--:|--:|--:|--:|--:|--:|
| Lbb | 0.25 % | 8 | 0.83 | 1561 | 176 | 1085 | 9/12 |
| Lbb | 0.5 % | 7 | 1.20 | 1297 | 275 | 1510 | 8/12 |
| Lbb | 0.75 % | 6 | 1.47 | 1196 | 361 | 2119 | 7/12 |
| Lbb | 1 % | 6 | 1.78 | 1054 | 494 | 2489 | 6/12 |
| Lbb | 1.5 % | 5 | 2.41 | 843 | 1229 | 3531 | 5/12 |
| Lbb | 2 % | 4 | 2.87 | 604 | 1877 | 4988 | 4/12 |
| Lbb | Ende | – | 0.54 | 2528 | 40 | 364 | 10/12 |
| RLS (Regel) | 0.25 % | 14 | 1.00 | 2577 | 284 | 1359 | 12/12 |
| RLS (Regel) | 0.5 % | 11 | 1.54 | 1961 | 399 | 2098 | 10/12 |
| RLS (Regel) | 0.75 % | 10 | 2.40 | 1808 | 595 | 2678 | 8/12 |
| RLS (Regel) | 1 % | 9 | 3.94 | 1261 | 657 | 3680 | 4/12 |
| RLS (Regel) | 1.5 % | 1 | 34.56 | 115 | 327 | 1706 | 2/12 |
| RLS (Regel) | 2 % | 1 | 34.56 | 115 | 161 | 1806 | 1/12 |
| RLS (Regel) | Ende | 15 | 0.56 | 3600 | 73 | 348 | 12/12 |
| RLS (veröffentlicht) | Ende | – | 0.74 | 3600 | 141 | 577 | 11/12 |

### Gesamtzeit je Instanz an der besten Schwelle (s; * = nicht gelöst)

| Arm (Schwelle) | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Lbb (0.25 %) | 1896 | 2619 | 1165 | 7200* | 7200* | 1778 | 2186 | 7200* | 1566 | 901 | 1226 | 2636 |
| RLS (Regel) (0.25 %) | 3066 | 4007 | 2074 | 3728 | 6205 | 2822 | 2717 | 4201 | 2373 | 1285 | 1583 | 2224 |
| RLS (veröffentlicht) (Ende) | 3817 | 4219 | 3222 | 4171 | 7200* | 3612 | 3858 | 5887 | 3641 | 2194 | 2211 | 2622 |

### Wirte

| Arm | sslp1_50_40_200 | sslp2_50_40_200 | sslp3_50_40_200 | sslp1_40_50_200 | sslp2_40_50_200 | sslp3_40_50_200 | sslp1_30_70_200 | sslp2_30_70_200 | sslp3_30_70_200 | sslp1_20_100_200 | sslp2_20_100_200 | sslp3_20_100_200 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lbb | 452 / kein_cut / 2768 | 307 / zeit / 3603 | 191 / kein_cut / 1620 | 318 / kein_cut / 2342 | 361 / kein_cut / 2688 | 289 / zeit / 3600 | 377 / kein_cut / 2756 | 389 / kein_cut / 3203 | 488 / kein_cut / 2369 | 397 / kein_cut / 1614 | 235 / kein_cut / 1268 | 327 / kein_cut / 1691 |
| RLS (Regel) | 20 / zeit / 3600 | 13 / zeit / 3600 | 19 / kein_cut / 3243 | 16 / zeit / 3605 | 18 / zeit / 3600 | 17 / zeit / 3600 | 22 / zeit / 3622 | 18 / zeit / 3608 | 21 / zeit / 3600 | 24 / kein_cut / 2249 | 25 / kein_cut / 1976 | 28 / kein_cut / 2858 |
| RLS (veröffentlicht) | 17 / zeit / 3611 | 12 / zeit / 3600 | 14 / frueh / 3218 | 14 / zeit / 3600 | 14 / zeit / 3600 | 14 / zeit / 3600 | 15 / zeit / 3600 | 14 / zeit / 3600 | 16 / zeit / 3600 | 15 / frueh / 2184 | 15 / frueh / 2146 | 15 / frueh / 2481 |

Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).

### Prüfungen und Orakel

- Optimum des B&C gegen z*: größte relative Abweichung 6.43e-09 über 166 gelöste Stände.
- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung 1.86e-11 über 190 Stände.
- Rückgaben: 36 von 36 mit 0.

### Für Stufe 2 (|S| = 50) gewählte Schwellen

- Lbb: 0.25 %
- RLS (Regel): 0.25 %
- RLS (veröffentlicht): Ende

# Teil B: alle 6 Arme auf den Instanzen, auf denen alle fertig sind


Lauf `20261207-205547_gesamtzeit`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Wirt bis 3600 s Wirtsuhr (Orakelzeit nicht gezählt), B&C-Limit 3600 s, 3 Instanzen × 6 Arme. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau). Nicht gelöst, übersprungen oder fehlend: 7200 s. SGM mit Shift 10 s. Abbruchregel: erste Phase mit ΔLB < g (Phase = |S| bearbeitete Szenarien bzw. eine RLS-Runde). Regeln: `reihung/PROTOKOLL.md`.

### Gesamtzeit je Schwelle (SGM, s; gelöst)

| Arm | 0.25 % | 0.5 % | 0.75 % | 1 % | 1.5 % | 2 % | Ende | beste Schwelle | Spanne max/min |
|---|--:|--:|--:|--:|--:|--:|--:|---|--:|
| NLrb σ 0,3 | 2839 (3) | 2650 (3) | 2474 (3) | 2586 (3) | 2555 (3) | 3087 (2) | 3657 (3) | 0.75 % | 1.48 |
| NRLS σ 0,1 | 3716 (3) | 3408 (3) | 2446 (3) | 3513 (2) | 3110 (2) | 3016 (2) | 3716 (3) | 0.75 % | 1.52 |
| NLrb | 2978 (3) | 2188 (3) | 1822 (3) | 1822 (3) | 1481 (3) | 1481 (3) | 3693 (3) | 1.5 % | 2.49 |
| Lbb | 3296 (2) | 2950 (2) | 2950 (2) | 3372 (2) | 3501 (2) | 5125 (1) | 3817 (3) | 0.5 % | 1.74 |
| RLS (Regel) | 3578 (3) | 3250 (3) | 3108 (3) | 4516 (2) | 7200 (0) | 7200 (0) | 3802 (3) | 0.75 % | 2.32 |
| RLS (veröffentlicht) | – | – | – | – | – | – | 4065 (3) | Ende | 1.00 |

RLS (veröffentlicht) zählt nur am eigenen Ende (Frühabbruch nach C&L).

### Vorab-Regeln

| Regel | Vergleich | Schwellen | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|---|--:|--:|--:|---|
| G1 (beste Schwelle) | NLrb / Lbb | 1.5 % / 0.5 % | 0.504 | 3 / 0 | 0.66 | erfüllt |
| G1 (Schwelle 1 %) | NLrb / Lbb | 1 % / 1 % | 0.542 | 3 / 0 | 0.73 | erfüllt |
| σ 0,3 gegen Lbb (beschreibend) | NLrb σ 0,3 / Lbb | 0.75 % / 0.5 % | 0.839 | 1 / 2 | 1.27 | – |
| σ 0,3 gegen NLrb (beschreibend) | NLrb σ 0,3 / NLrb | 0.75 % / 1.5 % | 1.666 | 0 / 3 | 1.92 | – |
| NRLS gegen RLS (beschreibend) | NRLS σ 0,1 / RLS (Regel) | 0.75 % / 0.75 % | 0.788 | 2 / 1 | 1.03 | – |
| NLrb gegen NRLS (beschreibend) | NLrb / NRLS σ 0,1 | 1.5 % / 0.75 % | 0.607 | 2 / 1 | 1.07 | – |
| NLrb gegen RLS veröff. (beschreibend) | NLrb / RLS (veröffentlicht) | 1.5 % / Ende | 0.366 | 3 / 0 | 0.53 | – |
| RLS Regel gegen veröff. (beschreibend) | RLS (Regel) / RLS (veröffentlicht) | 0.75 % / Ende | 0.765 | 3 / 0 | 0.85 | – |
| Lbb Regel gegen ohne (beschreibend) | Lbb / Lbb | 0.5 % / Ende | 0.774 | 2 / 1 | 1.35 | – |

G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25. Stufe 1 wählt die Schwellen auf denselben Instanzen, auf denen sie misst; belastbar ist Stufe 2 (|S| = 50).

### Stand je Schwelle (Median über Instanzen)

| Arm | Schwelle | Phase | Lücke | Wirt (s) | B&C (s, gelöste) | Knoten | gelöst |
|---|---|--:|--:|--:|--:|--:|--:|
| NLrb σ 0,3 | 0.25 % | 10 | 1.36 | 2555 | 120 | 518 | 3/3 |
| NLrb σ 0,3 | 0.5 % | 9 | 1.57 | 2336 | 174 | 817 | 3/3 |
| NLrb σ 0,3 | 0.75 % | 8 | 1.92 | 2018 | 239 | 1277 | 3/3 |
| NLrb σ 0,3 | 1 % | 7 | 2.48 | 1701 | 335 | 2092 | 3/3 |
| NLrb σ 0,3 | 1.5 % | 6 | 3.34 | 1316 | 647 | 3459 | 3/3 |
| NLrb σ 0,3 | 2 % | 6 | 3.39 | 1316 | 645 | 3230 | 2/3 |
| NLrb σ 0,3 | Ende | – | 0.96 | 3600 | 164 | 513 | 3/3 |
| NRLS σ 0,1 | 0.25 % | 12 | 0.53 | 3600 | 84 | 196 | 3/3 |
| NRLS σ 0,1 | 0.5 % | 11 | 0.68 | 3324 | 114 | 241 | 3/3 |
| NRLS σ 0,1 | 0.75 % | 7 | 3.83 | 1382 | 684 | 2183 | 3/3 |
| NRLS σ 0,1 | 1 % | 4 | 7.05 | 520 | 1412 | 2673 | 2/3 |
| NRLS σ 0,1 | 1.5 % | 4 | 7.05 | 520 | 1521 | 3063 | 2/3 |
| NRLS σ 0,1 | 2 % | 4 | 7.05 | 520 | 1569 | 3356 | 2/3 |
| NRLS σ 0,1 | Ende | 12 | 0.53 | 3600 | 84 | 196 | 3/3 |
| NLrb | 0.25 % | 8 | 0.43 | 2862 | 53 | 134 | 3/3 |
| NLrb | 0.5 % | 6 | 0.86 | 2082 | 65 | 184 | 3/3 |
| NLrb | 0.75 % | 5 | 1.28 | 1581 | 119 | 280 | 3/3 |
| NLrb | 1 % | 5 | 1.28 | 1581 | 119 | 280 | 3/3 |
| NLrb | 1.5 % | 4 | 2.03 | 1116 | 161 | 440 | 3/3 |
| NLrb | 2 % | 4 | 2.03 | 1116 | 161 | 440 | 3/3 |
| NLrb | Ende | – | 0.27 | 3600 | 62 | 155 | 3/3 |
| Lbb | 0.25 % | 9 | 1.53 | 1615 | 211 | 742 | 2/3 |
| Lbb | 0.5 % | 7 | 2.11 | 1349 | 275 | 1456 | 2/3 |
| Lbb | 0.75 % | 7 | 2.11 | 1262 | 275 | 1456 | 2/3 |
| Lbb | 1 % | 6 | 2.54 | 1143 | 934 | 2936 | 2/3 |
| Lbb | 1.5 % | 6 | 2.54 | 1055 | 1235 | 3694 | 2/3 |
| Lbb | 2 % | 4 | 4.72 | 690 | 1229 | 3857 | 1/3 |
| Lbb | Ende | – | 1.11 | 2768 | 113 | 406 | 3/3 |
| RLS (Regel) | 0.25 % | 15 | 1.54 | 3425 | 303 | 1147 | 3/3 |
| RLS (Regel) | 0.5 % | 13 | 1.85 | 2701 | 406 | 2512 | 3/3 |
| RLS (Regel) | 0.75 % | 12 | 2.47 | 2458 | 577 | 2170 | 3/3 |
| RLS (Regel) | 1 % | 11 | 3.15 | 2133 | 1059 | 4371 | 2/3 |
| RLS (Regel) | 1.5 % | 9 | 5.01 | 1149 | – | – | 0/3 |
| RLS (Regel) | 2 % | 5 | 15.52 | 361 | – | – | 0/3 |
| RLS (Regel) | Ende | 15 | 1.54 | 3600 | 303 | 1147 | 3/3 |
| RLS (veröffentlicht) | Ende | – | 2.06 | 3600 | 571 | 1873 | 3/3 |

### Gesamtzeit je Instanz an der besten Schwelle (s; * = nicht gelöst)

| Arm (Schwelle) | sslp1_50_40_200 | sslp2_50_40_200 | sslp1_40_50_200 |
|---|--:|--:|--:|
| NLrb σ 0,3 (0.75 %) | 2195 | 2466 | 2796 |
| NRLS σ 0,1 (0.75 %) | 2849 | 2485 | 2066 |
| NLrb (1.5 %) | 1136 | 1291 | 2213 |
| Lbb (0.5 %) | 1719 | 2071 | 7200* |
| RLS (Regel) (0.75 %) | 2756 | 3587 | 3035 |
| RLS (veröffentlicht) (Ende) | 3817 | 4219 | 4171 |

### Wirte

| Arm | sslp1_50_40_200 | sslp2_50_40_200 | sslp1_40_50_200 |
|---|---|---|---|
| NLrb σ 0,3 | 274 / wand / 3282 | 260 / zeit / 3600 | 360 / zeit / 3600 |
| NRLS σ 0,1 | 12 / zeit / 3600 | 11 / zeit / 3600 | 12 / zeit / 3600 |
| NLrb | 203 / zeit / 3600 | 199 / zeit / 3600 | 227 / zeit / 3600 |
| Lbb | 452 / kein_cut / 2768 | 307 / zeit / 3603 | 318 / kein_cut / 2342 |
| RLS (Regel) | 20 / zeit / 3600 | 13 / zeit / 3600 | 16 / zeit / 3605 |
| RLS (veröffentlicht) | 17 / zeit / 3611 | 12 / zeit / 3600 | 14 / zeit / 3600 |

Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).

### Prüfungen und Orakel

- Optimum des B&C gegen z*: größte relative Abweichung 6.43e-09 über 166 gelöste Stände.
- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung 1.86e-11 über 190 Stände.
- Rückgaben: 18 von 18 mit 0.
- NLrb σ 0,3: 19550 Orakelsuchen im Cache, 196 CPU-h; Cache-Abweichungen: keine.
- NRLS σ 0,1: 6982 Orakelsuchen im Cache, 65 CPU-h; Cache-Abweichungen: keine.
- NLrb: 12960 Orakelsuchen im Cache, 130 CPU-h; Cache-Abweichungen: keine.

### Für Stufe 2 (|S| = 50) gewählte Schwellen

- NLrb σ 0,3: 0.75 %
- NRLS σ 0,1: 0.75 %
- NLrb: 1.5 %
- Lbb: 0.5 %
- RLS (Regel): 0.75 %
- RLS (veröffentlicht): Ende
