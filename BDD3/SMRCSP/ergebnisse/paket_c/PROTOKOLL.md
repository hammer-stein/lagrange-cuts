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

## Block 1 nach korrigierter [K4]-Regel (3202acae): bestanden

Nutzerentscheid 23.12.2026: Block 1 nicht neu rechnen, sondern die vorhandenen `k4\*\k4.json` nach der korrigierten
Regel auswerten. Die Regel stammt aus 3202acae, `k4.vergleichen`: B&C-Werte werden nur verglichen, wenn beide Bäume
gelöst sind, und ist der Nachbau in der letzten gemeinsamen Runde mehr als 1,5× langsamer als das Original, folgt Halt.
Die Original-Seite wurde neu aus `original\Results\*_BnC.txt` gelesen (`k4.lesen` mit `bnc_optimal`). Die
Nachbau-Seite stammt aus dem gespeicherten `k4.json`. Ergebnis in `k4\k4_auswertung_regel_3202acae.json`.

```
URTEIL k4 bestanden=ja smrcsp_10_20_10_100_k3_s2001=ja(5) smrcsp_10_20_10_100_k3_s2002=ja(5)
```

| Instanz | Runden | B&C | Uhr letzte gemeinsame Runde (Orig → Nachbau) | Faktor je Runde |
|---|---|---|---|---|
| s2001 | 5/5 bitgleich | nicht verglichen, weil das Original am Zeitlimit endete (Lücke 3,07 %) | 39,61 s → 38,12 s (0,962×) | 0,956–0,964 |
| s2002 | 5/5 bitgleich | verglichen, beide gelöst (Original-Lücke 0,0096 %, Nachbau nach 424 s), gleich 357,88 | 16,28 s → 15,53 s (0,954×) | 0,910–0,954 |

Begründung: Auf s2001 ist der B&C-Wert des Originals am Zeitlimit nur der beste gefundene Punkt, der des Nachbaus der
Masterwert. Diese Werte lassen sich nicht vergleichen. Daher stammte das alte „nein“ aus der Regel, nicht aus dem
Nachbau. Die Wurzel ist auf beiden Instanzen bitgleich. Der Nachbau braucht 0,95–0,96× der Zeit des Originals und liegt
damit unter der Grenze von 1,5×, sodass der Zeitbezug zu RLS\* nicht verzerrt ist. Block 1 bestanden → Block 2.
Automatischer Fluss ab hier auf Nutzerwort.
