# Paket BNC, Block O und dichte Stände: `20261216-150826_bncp_O`

Dichte Stände `20261216-174542_bncp_S`. Gesamtzeit = Wirt + B&C, SGM Shift 10 s, Kappe 7200 s. Zensierte Stände als Intervall [Wirt + Limit, Kappe]; „SGM“ unten / oben. Regel und Verfahren im Kopf von `netz_sslp/nacht_bnc.py`.

## Feste Regeln je Arm (SGM in s, unten / oben; zensiert / fehlend)

| Arm | KP 0.05 % | KP 0.1 % | KP 0.15 % | KP 0.25 % | KP 0.35 % | KP 0.5 % | Paper |
|---|--:|--:|--:|--:|--:|--:|--:|
| Netz 2 | 449 / 1168 (4/0) | 490 / 1076 (2/2) | 478 / 1049 (2/2) | 422 / 536 (0/2) | 413 / 682 (0/3) | 444 / 733 (0/3) | 521 / 1699 (5/0) |
| U-B | 418 / 919 (3/0) | 385 / 856 (3/0) | 351 / 598 (2/0) | 375 | 454 | 853 / 1140 (1/3) | 483 / 1318 (4/0) |
| U-B+RKMp | 457 / 977 (3/0) | 397 / 877 (3/0) | 357 / 640 (2/0) | 404 | 816 (0/1) | 1231 / 1644 (1/3) | 504 / 1702 (5/0) |

## Regel (vorab): beste feste KP-Regel ≤ 0,90 × Netz 2 mit dessen bester, ≥ 7/12 schneller

Netz 2: beste Regel unten KP 0.35 % (413 s), oben KP 0.25 % (536 s). Die Regelwahl je Arm geschieht im Nachhinein auf denselben 12 Instanzen (Auswahl aus 6 Regeln); ein Gewinn gilt erst nach Bestätigung auf frischen Instanzen.

| Arm | streng: Regel | / Netz 2 | schneller | günstig: Regel | / Netz 2 | schneller | Ergebnis |
|---|---|--:|--:|---|--:|--:|---|
| U-B | KP 0.25 % | 0.907 | 8/12 | KP 0.15 % | 0.654 | 6/12 | Bezug (trägt nicht) |
| U-B+RKMp | KP 0.25 % | 0.977 | 7/12 | KP 0.15 % | 0.666 | 5/12 | trägt nicht |

Paper-Regel (C&L) je Arm, beschreibend: Netz 2 521–1699 s, U-B 483–1318 s, U-B+RKMp 504–1702 s.

## Diagnose: B&C bei gleicher Lücke (festes Limit 1800 s)

| Stand | Arm | gelöst | SGM Wirt (s) | SGM B&C (s, ≥ bei Limit) | Median B&C / U-B | Median B&C / Netz 2 |
|---|---|--:|--:|--:|--:|--:|
| L0.75 | Netz 2 | 11/12 | 448 | 21 | 0.35 (11) | 1.00 (11) |
| L0.75 | U-B | 12/12 | 250 | 50 | 1.00 (12) | 2.90 (11) |
| L0.75 | U-B+RKMp | 12/12 | 267 | 49 | 0.92 (12) | 2.12 (11) |
| L1 | Netz 2 | 11/12 | 305 | 36 | 0.32 (10) | 1.00 (11) |
| L1 | U-B | 11/12 | 185 | ≥ 103 | 1.00 (11) | 3.22 (10) |
| L1 | U-B+RKMp | 12/12 | 200 | 113 | 1.33 (11) | 3.52 (11) |
