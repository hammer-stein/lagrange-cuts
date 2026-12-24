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

## Block 2: S3a/b Lernpfade, y\*, Training: `URTEIL S3b ok`

Gestartet 23.12. 12:39 über `fluss.ps1` (eigenes Fenster, Lizenz vor Start-Process gesetzt), `smrcsp.training
--parallel 12`, Ende 24.12. 02:34 (13:55 h), rc 0. Danach startet `fluss.ps1` Block 3 selbst (automatischer Fluss auf
Nutzerwort). Konsole `konsole_block2.log`, Trainingsordner `20261224-012734_SMRCSP_C`.

```
URTEIL S3b ok …\ergebnisse\paket_c\modelle.json (1, 2, 3)
```

Lernpfade (NLrb mit Orakel σ 0,1), y\* (RLS\* + B&C, 7200 s) und Zustände je Instanz (`L_daten\packen.json`,
`L_pfade\*\fertig.json`, `L_bnc\*.json`):

| Inst. | Zustände | max\|u\| | Anteil u=0 | Pfad-LB | Iter. | Pfadende | Wirtszeit s | Wand s | y\*-Wert | y\*-Lücke | optimal | B&C s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s1001 | 690 | 0.32 | 1.00 | 205.6440 | 49 | kein_cut | 48 | 106 | 205.6500 | -1.4e-16 | ja | 27 |
| s1002 | 8903 | 22.23 | 0.51 | 337.9502 | 494 | kein_cut | 610 | 13550 | 338.8600 | 1.0e-04 | ja | 2298 |
| s1003 | 1105 | 0.53 | 0.98 | 236.0133 | 63 | kein_cut | 81 | 194 | 236.0200 | -1.2e-16 | ja | 29 |
| s1004 | 1855 | 17.96 | 0.68 | 324.6413 | 181 | wand | 1632 | 45235 | 333.1900 | 7.9e-02 | nein | 7208 |
| s1005 | 1775 | 0.48 | 0.91 | 250.1200 | 97 | kein_cut | 83 | 221 | 250.1200 | 1.1e-10 | ja | 23 |
| s1006 | 10072 | 23.89 | 0.50 | 283.9227 | 693 | wand | 1387 | 43736 | 284.3900 | 2.7e-02 | nein | 7201 |
| s1007 | 5142 | 21.94 | 0.60 | 386.1327 | 325 | kein_cut | 344 | 11959 | 386.7400 | 8.1e-06 | ja | 421 |
| s1008 | 3190 | 19.80 | 0.74 | 264.9563 | 232 | kein_cut | 189 | 1878 | 265.1200 | -4.3e-11 | ja | 45 |
| s1009 | 1290 | 0.89 | 0.96 | 269.7600 | 68 | kein_cut | 99 | 230 | 269.7600 | -1.5e-10 | ja | 22 |
| s1010 | 1040 | 0.87 | 0.98 | 330.5000 | 54 | kein_cut | 94 | 225 | 330.5000 | 3.4e-16 | ja | 29 |
| s1011 | 2050 | 21.50 | 0.65 | 259.2146 | 201 | wand | 1225 | 46099 | 263.3200 | 6.3e-02 | nein | 7208 |
| s1012 | 12439 | 24.00 | 0.62 | 279.6933 | 704 | kein_cut | 1751 | 24447 | 280.0600 | 1.2e-02 | nein | 7204 |

Gesamt 49 551 Zustände, 0 verworfen, M = 85. Drei Pfade (s1004, s1006, s1011) enden an der Wandgrenze. Bei vier y\*
schließt das B&C in 7200 s nicht (s1004 7,9 %, s1006 2,7 %, s1011 6,3 %, s1012 1,2 %), dort gilt der beste
ganzzahlige Punkt mit Gegenprobe (wie im Auftrag vorgesehen). Zwilling (4000 Zustände): größte Abweichung 9,4e-07 →
ok. Training 6 Runden je Saat (Plateau), Nachschärfen 913.

Modellwahl je Saat (`modelle.json`, Bauform C, U-B05 szen0):

| Saat | Modell | Durchgang | T1 | T2 | T3 | T7 | Kopf m\* |
|---|---|---|---|---|---|---|---|
| 1 | `U-B05_szen0_F-1_s1.npz` | 1 | ja | nein | ja | ja | -2.003 |
| 2 | `U-B05_szen0_F-2_s2.npz` | 2 | ja | ja | ja | ja | -1.788 |
| 3 | `U-B05_szen0_F-1_s3.npz` | 1 | ja | nein | ja | ja | -2.008 |

Saaten 1 und 3 nehmen Durchgang 1, weil T2 nicht hält (Regel der Kette). Weiter mit Block 3 (läuft seit 24.12. 02:34).

## Block 3: S3c Freigabe auf E: `URTEIL S3 halt`

`smrcsp.paket_c kette $S --parallel 24` (über `fluss.ps1`), 24.12. 02:34–03:34, rc 1 (`RuntimeError: S3 nicht frei`,
gewollt).

```
URTEIL S3 halt faktor=3.917 siege=0/12 p=0.016 werte_ungleich=0
URTEIL KETTE halt
```

`s3.json`: SGM(NLrb Saat 1) = 1410,1 s, SGM(RLS\*) = 360,0 s, Faktor 3,917 (Regel ≤ 0,90), Siege 0/12 (Regel ≥ 7),
Niederlagen 7, 5 Gleichstände (beide am Limit 3600 s), p = 0,0156, B&C-Werte nirgends ungleich. S4 und Hauptlauf nicht
gerechnet, T unberührt.

## Block 4: Rückfall: kein Kandidat → HALT

### 4.1 Ursache

Paper-Stand je Instanz (`S3_E\*\ergebnis.json`; * = B&C am Zeitlimit):

| Inst. | Wurzel RLS\* s | Wurzel NLrb s | × | LB RLS\* | LB NLrb | B&C RLS\* s | B&C NLrb s | gesamt RLS\* | gesamt NLrb |
|---|---|---|---|---|---|---|---|---|---|
| s2001 | 61 | 555 | 9.1 | 208.91 | 212.85 | 3543* | 3050* | 3604 | 3604 |
| s2002 | 25 | 48 | 1.9 | 354.64 | 296.99 | 632 | 3553* | 657 | 3601 |
| s2003 | 20 | 182 | 9.2 | 369.34 | 344.16 | 3583* | 3418* | 3603 | 3601 |
| s2004 | 18 | 353 | 19.4 | 247.89 | 246.64 | 8 | 14 | 26 | 367 |
| s2005 | 19 | 93 | 4.9 | 202.01 | 201.96 | 2 | 7 | 21 | 99 |
| s2006 | 9 | 189 | 20.7 | 215.30 | 214.45 | 2 | 10 | 11 | 198 |
| s2007 | 131 | 303 | 2.3 | 333.27 | 311.29 | 3471* | 3301* | 3602 | 3604 |
| s2008 | 15 | 212 | 14.0 | 295.04 | 291.92 | 5 | 1822 | 20 | 2034 |
| s2009 | 17 | 338 | 19.9 | 267.60 | 264.47 | 3584* | 3263* | 3601 | 3601 |
| s2010 | 52 | 580 | 11.2 | 298.64 | 293.81 | 3548* | 3022* | 3600 | 3602 |
| s2011 | 43 | 453 | 10.6 | 235.96 | 235.96 | 34 | 18 | 77 | 471 |
| s2012 | 31 | 305 | 9.8 | 252.68 | 248.89 | 228 | 3296* | 259 | 3601 |

- **Wurzelzeit:** NLrb braucht in der Wurzel 1,9–20,7× (Median ≈ 10×) so lange wie RLS\*. RLS\* schließt die Lücke
  fast ganz in der ersten RstrMIP-Runde über alle 100 Szenarien (s2004: LP 195,89 → 247,67 in 15 s, Paper-Stand nach
  3 Runden/18 s). NLrb braucht ≈ 100–160 Runden mit Batches von κ = 5 Szenarien und erreicht am Paper-Stand auf 10/12
  eine schwächere Schranke (gleich auf s2011, stärker nur auf s2001, wo RLS\* früh abbricht).
- **B&C:** Wegen der schwächeren Wurzel ist das B&C auf s2002, s2008 und s2012 deutlich länger (gelöst bei RLS\*, bei
  NLrb 1822 s bzw. am Limit). Auf den 5 Instanzen, die bei beiden am Limit enden, gibt es keinen Sieg.
- **Separationen und ‖λ'‖₁ = 0:** Die NLrb-Wurzel habe ich auf s2004, s2005, s2006 und s2008 mit Zähler nachgerechnet
  (`block4_diagnose\diag_null.py`, nur lesend, Kern unverändert; Verlauf identisch zu S3, z. B. s2004 LB 246,6372,
  525 Cuts). Je Instanz 900–1400 zentrierte Separationen, gesamt 4460, davon mit ‖λ'‖₁ = 0: **0** (auch ≤ 1e-3: 0).
  Nur 23–46 % der Separationen liefern einen Cut. Die Wurzelzeit liegt fast ganz in den Unterproblemen (s2004: 243
  von 267 s, 2496 Unterprobleme; Vorschlag des Netzes 5,3 s, Reihung 1,3 s). Zusammenfassungen in
  `block4_diagnose\s*_zusammenfassung.json`.

### 4.2/4.3 Variante `ersatz`: kein Kandidat, Probe nicht gerechnet

Die Weiche greift nur bei ‖λ'‖₁ ≤ 1e-12. Das kommt auf E in 0 von 4460 Suchen vor, also wäre der Lauf mit `ersatz`
bitgleich zum Lauf ohne Weiche. Nach Auftrag (4.1: „Ist ‖λ'‖₁ = 0 auf E selten, ist `ersatz` kein Kandidat“) habe ich
die Probe deshalb nicht gerechnet.

### 4.4/4.5 Entscheid: Halt

Die Lücke ist strukturell: Bei gleicher Wechselregel (Paper-Regel, β = 0,05, beide eingefroren) braucht NLrb pro
Schrankengewinn ein Vielfaches an Unterproblemen von RLS\*. Die Vorschläge des Netzes treffen zu selten (Cut-Anteil
23–46 %), um eine RstrMIP-Runde über alle Szenarien einzuholen. Um den Faktor 3,9 auf ≤ 0,90 zu bringen, müsste die
Wurzel etwa 4–5× schneller werden. Mit einer Anpassung nur der Online-Suche, die Netz, Training, Batchgröße und
Wechselregel unverändert lässt, sehe ich keine begründete Aussicht darauf. Deshalb gibt es keine Variante und kein
erneutes S3. Halt mit Bericht an den Nutzer. T (3001–3024) bleibt unberührt, nichts gelöscht (`cuts.npz` der
S3-Aufträge liegen auf der WS08).
