# Ridge-Pipeline, Schritt 1b: Zustände aus NLrb-Pfaden

Lauf `20261210-120044`, ior-sop-ws08 (Windows-10-10.0.26300-SP0), Arm `reih_zent_b0.05_s0.1`, Wirt bis 3600 s Wirtsuhr, Orakel-Pool 4 je Instanz, Dauer 6.4 h. Verfahren im Kopf von `netz_sslp/nlrb_daten.py`.

| Instanz | Rückgabe | Abbruch | Wirtszeit (s) | Wandzeit (h) | Iterationen | Durchläufe | Zustände | davon Runde ≥ 4 | h* > 0 | Master-Prüfung (max rel.) |
|---|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|
| gen101_20_100_50 | 0 | kein_cut | 700 | 1.4 | 284 | 13 | 1332 | 0.78 | 0.86 | 4.0e-16 |
| gen102_20_100_50 | 0 | kein_cut | 572 | 1.2 | 247 | 11 | 1032 | 0.72 | 0.94 | 6.5e-16 |
| gen103_20_100_50 | 0 | kein_cut | 1304 | 2.5 | 435 | 33 | 3298 | 0.91 | 1.00 | 3.9e-16 |
| gen104_30_70_50 | 0 | kein_cut | 1337 | 4.2 | 359 | 22 | 2211 | 0.87 | 0.94 | 4.0e-16 |
| gen105_30_70_50 | 0 | kein_cut | 2006 | 6.2 | 402 | 28 | 2794 | 0.89 | 1.00 | 8.1e-16 |
| gen106_30_70_50 | 0 | kein_cut | 1186 | 4.0 | 329 | 20 | 2030 | 0.86 | 1.00 | 7.4e-16 |
| gen107_40_50_50 | 0 | kein_cut | 1119 | 3.6 | 295 | 15 | 1441 | 0.80 | 0.91 | 1.4e-11 |
| gen108_40_50_50 | 0 | kein_cut | 711 | 2.3 | 253 | 16 | 1559 | 0.81 | 0.82 | 9.1e-12 |
| gen109_40_50_50 | 0 | kein_cut | 1451 | 5.4 | 310 | 22 | 2152 | 0.86 | 1.00 | 5.9e-16 |
| gen110_50_40_50 | 0 | kein_cut | 1386 | 5.2 | 336 | 16 | 1602 | 0.82 | 0.94 | 8.1e-16 |
| gen111_50_40_50 | 0 | kein_cut | 784 | 3.8 | 219 | 11 | 1054 | 0.72 | 0.87 | 4.0e-16 |
| gen112_50_40_50 | 0 | kein_cut | 1626 | 6.4 | 312 | 24 | 2292 | 0.87 | 1.00 | 1.0e-15 |

Zustände insgesamt: 22797. Master-Prüfung: Master-LP aus den ersten `n_master` Zeilen des Cut-Protokolls gegen den beim Anker gespeicherten Zielwert (Stichprobe je Instanz).
