# Endmodelle für den Lauf auf |S| = 200

Lauf `20261213-150129_netz13`, 2026-12-14 13:30, 181 s. Alle Modelle auf den 12 gen-Instanzen; Regeln `reihung/PROTOKOLL.md`, „Lauf |S| = 200“.

| Modell | Eingaben | Ziel | α / Epochen |
|---|---|---|--:|
| Netz 2 Szenario-Attention | Kern A–D + E7 | λ* | 3 Epochen |
| Kern-Ridge (Kostenkontrolle) | Kern A–D + E7 | λ* | α 10000 |
| K37 | Kern + E3 + E7 | λ_c | α 10000 |

σ zu λ* außerhalb der Stichprobe (Faltungsmodelle, Runde alle / 1 / 2–3 / ≥ 4):

- Netz 2 ohne E3: 0.365 / 0.279 / 0.235 / 0.383
- Kern-Ridge: 0.362 / 0.329 / 0.254 / 0.375

Prüfung numpy (Wirt) gegen torch für Netz 2: größte Abweichung 4.4e-07 (unter 1e-4).
