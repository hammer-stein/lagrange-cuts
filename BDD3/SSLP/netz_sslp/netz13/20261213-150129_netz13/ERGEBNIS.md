# Netzverfahren 1–3: Faltungsmodelle und Offline-Bericht

Lauf `20261213-150129_netz13`, ior-sop-ws08 (Windows-10-10.0.26300-SP0), 22797 NLrb-Zustände aus `netz_sslp/nlrb_daten/20261210-120044`. Verfahren im Kopf von `netz_sslp/netz13.py`, Netze in `netz_sslp/netz13_np.py`.

## σ zu λ* (slog-Maß, außerhalb der Stichprobe: je Instanz das Modell der Faltung, in der sie Test war)

| Modell | alle | Runde 1 | Runde 2–3 | Runde ≥ 4 | Lernfehler |
|---|--:|--:|--:|--:|--:|
| K37 (Ridge, Ziel λ_c; Start von unroll) | 0.365 | 0.332 | 0.255 | 0.378 | 0.340 |
| 1 GNN mit E3 | 0.353 | 0.257 | 0.222 | 0.371 | 0.327 |
| 1 GNN ohne E3 | 0.381 | 0.268 | 0.240 | 0.401 | 0.333 |
| 2 Szenario-Attention mit E3 | 0.358 | 0.266 | 0.231 | 0.376 | 0.327 |
| 2 Szenario-Attention ohne E3 | 0.365 | 0.279 | 0.235 | 0.383 | 0.334 |
| Kontrolle: Attention nur über Anlagen (DeepSets), mit E3 | 0.359 | 0.278 | 0.226 | 0.376 | 0.329 |
| 3 Unrolling (1 Schritt ab K37) | 0.359 | 0.287 | 0.241 | 0.376 | 0.325 |

## E3 (Empfehlung nach der Vorab-Regel: mit E3 nur bei σ Runde ≥ 4 ≤ 0.95 × ohne)

- gnn: mit E3 0.371, ohne 0.401 → Empfehlung **mit E3**; Entscheid **mit E3**
- szen: mit E3 0.376, ohne 0.383 → Empfehlung **ohne E3**; Entscheid **ohne E3**
- Entscheid Nutzer: Netze gnn, szen (2026-12-13T18:38:22): Nutzerentscheid 13.12.2026 beim Halt: Empfehlung der Vorab-Regel übernommen; Unrolling nicht online (offline -0,5 % gegen K37, Vorschlag etwa 17 x teurer)

Prüfung numpy (Wirt) gegen torch, größte Abweichung in slog: gnn 3.4e-07, gnn_ohne_e3 8.6e-07, szen 5.3e-07, szen_ohne_e3 4.4e-07, szen0 4.9e-07, unroll 2.1e-07 (alle unter 1e-4).
Zwischenrelaxation: Median 396 ms, 90-%-Quantil 793 ms je Auswertung.

Epochen (beste auf den Prüfinstanzen): gnn_F0 5, gnn_F1 6, gnn_F2 9, gnn_ohne_e3_F0 6, gnn_ohne_e3_F1 8, gnn_ohne_e3_F2 9, szen0_F0 15, szen0_F1 20, szen0_F2 17, szen_F0 15, szen_F1 27, szen_F2 17, szen_ohne_e3_F0 9, szen_ohne_e3_F1 24, szen_ohne_e3_F2 24, unroll_F0 2, unroll_F1 2, unroll_F2 16.
