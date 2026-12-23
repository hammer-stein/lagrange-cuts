# Protokoll SMRCSP Paket C (WS08)

Gestartet 2026-12-23 auf Nutzerwort („Pull das neue Paket und starte“), Stand e36194b2.

## Block 0: Stand prüfen: bestanden

- Kein anderer python.exe-Prozess, C: 1,75 TB frei.
- `pytest -q tests`: 67 passed (92,7 s).
- `.venv-torch`: torch 2.8.0+cpu, numpy 2.4.6.
- Kurz-[K4] `--lokal` (`k4_lokal`): `URTEIL k4 bestanden=ja smrcsp_4_6_8_8_k3_s3=ja(2) smrcsp_5_5_10_10_k3_s1=ja(6)
  smrcsp_5_5_10_10_k3_s2=ja(3)`.

## Block 1: [K4] auf der Zielklasse: HALT

`smrcsp.k4 --aus $S\k4 --saaten 2001 2002 --zeit 600`, Dauer 34:38 min (Vorgabe ≤ 20 min), rc 0.

```
URTEIL k4 bestanden=nein smrcsp_10_20_10_100_k3_s2001=nein(5) smrcsp_10_20_10_100_k3_s2002=ja(5)
```

| Instanz | Runden gleich | erste Abweichung | B&C Original | B&C Nachbau |
|---|---|---|---|---|
| s2001 | 5/5 (LB, Cuts, Unterprobleme bitgleich) | keine | 218,59 (Zeitlimit, Lücke 3,07 %, Schranke 211,88) | 216,808 (ub_exakt 217,12, Gesamtzeit 602 s) |
| s2002 | 5/5 | keine | 357,88 (optimal, 0,0096 %, 421 s) | 357,88 |

Befund: Die RstrMIP-Wurzel ist auf beiden Instanzen bitgleich (letzte Runde LB 208,9072, 408 Cuts, 382
Unterprobleme, Frühabbruch nach ≈ 39 s). Auf s2001 erreicht das B&C in 600 s weder im Original noch im Nachbau das
Optimum; die Werte sind die besten bis zum Zeitlimit gefundenen Lösungen und hängen vom Zeitpunkt ab. Der Nachbau
findet eine bessere Lösung (216,81 < 218,59), also kein Hinweis auf ungültige Cuts, aber der Vergleich auf 1e-6 kann
so nicht bestehen.

Nach Auftrag (Block 1: „sonst Halt“; Zeitgrenzen nicht ändern) halte ich hier an. Entscheid des Nutzers nötig, z. B.
[K4] auf s2001 mit längerer B&C-Zeit wiederholen oder den Befund (Runden bitgleich, B&C am Zeitlimit) als bestanden
werten. Block 2 ist nicht gestartet.
