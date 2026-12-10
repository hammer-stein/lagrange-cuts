# Gesamtzeit bis zum Optimum, Stufe 2 (|S| = 50): Ergebnis `20261209-130727_stufe2`

Lauf `20261209-130727_stufe2`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, 12 Instanzen. Wirt bis 3600 s Wirtsuhr (NLrb ohne Orakelzeit), B&C-Limit 3600 s, Leiterregel. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau); nicht gelöst oder übersprungen: 7200 s. SGM mit Shift 10 s. Feste Schwellen aus Stufe 1 (KP*); RLS wie veröffentlicht = Stand des C&L-Frühabbruchs auf dem Pfad von RLS mit Regel (bzw. Ende). Regeln: `reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe 2“.

## Gesamtzeit je Verfahren

| Verfahren | SGM (s) | gelöst | Lücke beim Abbruch (Median) | Wirt (s, Median) | B&C (s, Median gelöste) |
|---|--:|--:|--:|--:|--:|
| NLrb σ 0,1 (1 %) | 362 | 12/12 | 1.72 % | 339 | 60 |
| Lbb mit Regel (0,25 %) | 571 | 12/12 | 0.80 % | 491 | 33 |
| Lbb ohne Regel | 924 | 12/12 | 0.39 % | 903 | 5 |
| RLS mit Regel (0,25 %) | 806 | 12/12 | 1.02 % | 886 | 44 |
| RLS ohne Regel | 1904 | 12/12 | 0.22 % | 1946 | 2 |
| RLS wie veröffentlicht | 1036 | 12/12 | 0.53 % | 1192 | 11 |

## Vorab-Regel und Vergleiche

| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|--:|--:|--:|---|
| **G1 (bindend)** | NLrb σ 0,1 (1 %) / Lbb mit Regel (0,25 %) | 0.641 | 12 / 0 | 0.95 | **erfüllt** |
| beschreibend | NLrb σ 0,1 (1 %) / RLS mit Regel (0,25 %) | 0.456 | 12 / 0 | 0.79 | – |
| beschreibend | NLrb σ 0,1 (1 %) / RLS wie veröffentlicht | 0.356 | 12 / 0 | 0.68 | – |
| beschreibend | NLrb σ 0,1 (1 %) / Lbb ohne Regel | 0.398 | 12 / 0 | 0.77 | – |
| beschreibend | NLrb σ 0,1 (1 %) / RLS ohne Regel | 0.195 | 12 / 0 | 0.44 | – |
| Regel gegen ohne | Lbb mit Regel (0,25 %) / Lbb ohne Regel | 0.622 | 11 / 1 | 1.46 | – |
| Regel gegen ohne | RLS mit Regel (0,25 %) / RLS ohne Regel | 0.426 | 12 / 0 | 0.63 | – |
| Regel gegen veröffentlicht | RLS mit Regel (0,25 %) / RLS wie veröffentlicht | 0.780 | 12 / 0 | 0.92 | – |

G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzelverhältnis (t_a + 10) / (t_b + 10) > 1,25.

## Gesamtzeit je Instanz (s; * = nicht gelöst)

| Verfahren | sslp1_50_40_50 | sslp2_50_40_50 | sslp3_50_40_50 | sslp1_40_50_50 | sslp2_40_50_50 | sslp3_40_50_50 | sslp1_30_70_50 | sslp2_30_70_50 | sslp3_30_70_50 | sslp1_20_100_50 | sslp2_20_100_50 | sslp3_20_100_50 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| NLrb σ 0,1 (1 %) | 429 | 413 | 409 | 412 | 580 | 349 | 262 | 557 | 321 | 186 | 261 | 366 |
| Lbb mit Regel (0,25 %) | 784 | 856 | 430 | 676 | 2077 | 447 | 399 | 1009 | 560 | 243 | 290 | 401 |
| Lbb ohne Regel | 3237 | 1627 | 537 | 1108 | 1418 | 700 | 766 | 1180 | 1146 | 432 | 410 | 668 |
| RLS mit Regel (0,25 %) | 1709 | 1322 | 831 | 1034 | 1109 | 1083 | 477 | 1033 | 842 | 401 | 411 | 463 |
| RLS ohne Regel | 4083 | 3739 | 3698 | 3701 | 2390 | 1947 | 1001 | 1960 | 1647 | 1283 | 654 | 848 |
| RLS wie veröffentlicht | 4083 | 1630 | 1017 | 1248 | 1313 | 1318 | 593 | 1280 | 1196 | 465 | 446 | 541 |

## Wirte

| Arm | sslp1_50_40_50 | sslp2_50_40_50 | sslp3_50_40_50 | sslp1_40_50_50 | sslp2_40_50_50 | sslp3_40_50_50 | sslp1_30_70_50 | sslp2_30_70_50 | sslp3_30_70_50 | sslp1_20_100_50 | sslp2_20_100_50 | sslp3_20_100_50 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NLrb | 370 / kein_cut / 2057 | 353 / kein_cut / 1734 | 280 / kein_cut / 1177 | 340 / kein_cut / 1553 | 389 / kein_cut / 1915 | 219 / kein_cut / 833 | 383 / kein_cut / 1358 | 402 / kein_cut / 1862 | 326 / kein_cut / 1223 | 325 / kein_cut / 746 | 430 / kein_cut / 1135 | 430 / kein_cut / 1283 |
| Lbb | 547 / kein_cut / 3230 | 471 / kein_cut / 1621 | 233 / kein_cut / 536 | 469 / kein_cut / 1051 | 429 / kein_cut / 1150 | 278 / kein_cut / 700 | 429 / kein_cut / 755 | 463 / kein_cut / 1154 | 500 / kein_cut / 1145 | 346 / kein_cut / 431 | 310 / kein_cut / 405 | 429 / kein_cut / 665 |
| RLS (Regel) | 25 / zeit / 4057 | 29 / zeit / 3736 | 39 / zeit / 3698 | 40 / zeit / 3666 | 54 / kein_cut / 2311 | 27 / kein_cut / 1947 | 38 / kein_cut / 999 | 47 / kein_cut / 1944 | 26 / kein_cut / 1647 | 41 / kein_cut / 1283 | 33 / kein_cut / 652 | 35 / kein_cut / 846 |

Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).

## Last (Lastprobe alle 5 min, feste Rechenarbeit auf 1 Kern)

- NLrb: Lastfaktor geometrisch 1.01 (0.98–1.02; 1 = Median aller Proben, größer = langsamer).
- Lbb: Lastfaktor geometrisch 1.05 (1.03–1.06; 1 = Median aller Proben, größer = langsamer).
- RLS (Regel): Lastfaktor geometrisch 1.04 (1.03–1.05; 1 = Median aller Proben, größer = langsamer).

Empfindlichkeit (nicht vorab geregelt): gelöste Gesamtzeiten durch den Lastfaktor ihres Jobs:

| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |
|---|---|--:|--:|--:|---|
| G1 lastbereinigt | NLrb σ 0,1 (1 %) / Lbb mit Regel (0,25 %) | 0.664 | 12 / 0 | 0.99 | – |

## Prüfungen und Orakel

- Optimum des B&C gegen z*: größte relative Abweichung 1.04e-08 über 71 gelöste Stände.
- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung 9.54e-13 über 71 Stände.
- Rückgaben: 36 von 36 mit 0.
- NLrb: 27058 Orakelsuchen, 126 CPU-h.

## Einordnung (Claude, Mac, 10.12.2026)

- **G1 ist erfüllt, deutlicher als in Stufe 1:** NLrb σ 0,1 / Lbb 0,641 (Stufe 1, |S| = 200: 0,701 vorläufig),
  12 / 0, schlechtestes Einzel 0,95 (sslp3_50_40_50: 409 gegen 430 s). Lastbereinigt 0,664; die Last war diesmal
  gleich verteilt (Lastfaktoren 0,98–1,06), das verschränkte Starten hat gewirkt.
- **Nicht von der Kalibrierung getragen:** Auf den 8 für NLrb frischen Instanzen liegt das Verhältnis bei etwa 0,63,
  auf den 4 Kalibrierinstanzen bei etwa 0,65 (Nachrechnung aus der Tabelle, beschreibend).
- **Am knappsten bei den kleinen Instanzen:** 20_100 etwa 0,86 (Einzel 0,77–0,91), 40_50 etwa 0,51. Dort sind auch
  die Gesamtzeiten am kürzesten (186–401 s).
- **Woher der Vorsprung kommt:** NLrb bricht bei 1,72 % Lücke ab (Median) und braucht im Median 339 s Wirt + 60 s
  B&C; Lbb bricht bei 0,80 % ab und braucht 491 s + 33 s. NLrb erreicht die Abbruchschwelle also schneller und
  gibt mehr an den B&C ab, der dafür kaum länger braucht.
- **Gegen RLS:** mit Regel 0,456, wie veröffentlicht 0,356, beide 12 / 0. Die Abbruchregel allein macht RLS
  schneller als veröffentlicht (0,780, 12 / 0); RLS ohne Regel läuft auf 4 Instanzen ins Zeitlimit des Wirts.
- **Einschränkung, entscheidend für das Netz:** NLrb σ 0,1 rechnet mit λ*, das mit σ 0,1 gestört ist (Orakel,
  126 CPU-h außerhalb der Wirtsuhr). Der Lauf belegt also das Potential mit einem Vorschlag dieser Güte, nicht ein
  Netz. In Stufe 1 war der Vorsprung mit σ 0,3 weg (σ 0,3 / Lbb 0,990). Die Offline-Netze (`netz_sslp/netz_lernbar`,
  `netz_sslp/entartung`) liegen umgerechnet bei etwa σ 0,2–0,25.
