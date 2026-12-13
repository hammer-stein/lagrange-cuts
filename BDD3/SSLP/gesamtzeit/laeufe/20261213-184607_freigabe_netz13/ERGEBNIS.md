# Freigabelauf Netzverfahren 1–3 (gen-Instanzen, Faltungsmodelle): `20261213-184607_freigabe_netz13`

Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3, Wirt bis 3600 s Wirtsuhr (Orakelzeit nicht gezählt, Vorschlagszeit der Netze und von K37 gezählt), B&C-Limit 3600 s, 12 Instanzen × 5 Arme. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit; nicht gelöst: 7200 s. SGM mit Shift 10 s. Bindend KP 0.5 % für alle Verfahren. Modelle: `netz_sslp\netz13\20261213-150129_netz13`. Regeln: `reihung/PROTOKOLL.md`, „Freigabelauf Netzverfahren 1–3“.

## Gesamtzeit (SGM, s)

| Arm | KP 0.25 % | KP 0.5 % | KP 1 % | gelöst bei 0.5 % | Wirt bis Stand (Median, s) | B&C (Median, s) | Vorschlag / Wirtszeit (Median) |
|---|--:|--:|--:|--:|--:|--:|--:|
| NLrb-Netz 1 GNN | 421 | 410 | 411 | 12/12 | 315 | 19 | 0.22 |
| NLrb-Netz 2 Szenario-Attention | 359 | 360 | 490 | 12/12 | 267 | 38 | 0.01 |
| NLrb-Ridge K37 (Faltungen) | 404 | 406 | 490 | 12/12 | 341 | 18 | 0.19 |
| NLrb-Orakel σ 0,1 | 495 | 373 | 309 | 12/12 | 354 | 7 | – |
| Lbb | 423 | 430 | 742 | 12/12 | 306 | 45 | – |

## Freigabe (Vorab-Regel): Netz / NLrb-Ridge K37 bei KP 0.5 %: SGM-Verhältnis ≤ 0.9 und mindestens 7 von 12 Instanzen schneller

| Netz | SGM-Verhältnis | schneller / langsamer | größtes Einzelverhältnis | Freigabe |
|---|--:|--:|--:|---|
| NLrb-Netz 1 GNN | 1.009 | 5 / 7 | 1.29 | **nein** |
| NLrb-Netz 2 Szenario-Attention | 0.889 | 9 / 3 | 2.17 | **ja** |

## Beschreibend: Verhältnis zu Lbb und zum Orakel σ 0,1 (KP 0.5 %, Form G1)

| Arm | / Lbb | schneller / langsamer | / NLrb-Orakel σ 0,1 | schneller / langsamer |
|---|--:|--:|--:|--:|
| NLrb-Netz 1 GNN | 0.954 | 6 / 6 | 1.096 | 5 / 7 |
| NLrb-Netz 2 Szenario-Attention | 0.841 | 9 / 3 | 0.965 | 9 / 3 |
| NLrb-Ridge K37 (Faltungen) | 0.946 | 7 / 5 | 1.086 | 8 / 4 |
| NLrb-Orakel σ 0,1 | 0.871 | 7 / 5 | – | – |

Prüfungen: Rückgabe 0 in 60/60 Jobs; Optimalwerte der B&C über alle Arme und Stände je Instanz größte relative Spanne 1.4e-08; Lastfaktoren 1.03–1.17.
