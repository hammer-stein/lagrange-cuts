# Nachtlauf 2 WS08: Bericht (welches Netz ist am besten, 12 frische Instanzen)

Auftrag `netz_sslp/AUFTRAG_NACHT2.md`, Plan `netz_sslp/PLAN_NACHT2.md` (Regeln vorab). Nur Bericht, keine neuen
Schlüsse. Quellen:
- Training `netz_sslp/nacht/20261216-225824_N2` (`TRAINING.md`, `ueberwacht.json`, `koepfe.json`, Kurven in `training/`);
- O `gesamtzeit/laeufe/20261217-000211_nacht2_O` (`ERGEBNIS_NACHT2.md`, `ergebnis_nacht2.json`, `analyse_offen.json`);
- dichte Stände `gesamtzeit/laeufe/20261217-022203_nacht2_S` (`ERGEBNIS.md`).

Zeiten: Block 1 22:58–00:02, Block 2 00:02–02:20 (2 h 18 min, allein), Block 3 02:22–02:47 (25 min, allein),
Block 4 02:47–02:50. Zusammen etwa 4 h statt 7–8,5 h. Keine Korrektur in irgendeinem Block.

## 1. Training

**Überwachte Netze** (Prüfmaß PRUEF4 = gen101, gen105, gen109, gen110; kleiner ist besser). Alle 6 Saaten endeten durch
Geduld nach 33–39 Epochen; keine erreichte die Höchstzahl 100, kein Neustart mit 200.

| Netz | Saat | E* | Epochen | geglättet bei E* | Ep. 1 | Verlust Ep. 1 → E* |
|---|--:|--:|--:|--:|--:|---|
| Netz 2 neu | 1 | 8 | 33 | 0,1110 | 0,1200 | 0,170 → 0,123 |
| Netz 2 neu | 2 | 9 | 34 | 0,1175 | 0,1255 | 0,171 → 0,118 |
| **Netz 2 neu (gewählt)** | 3 | 14 | 39 | 0,1095 | 0,1223 | 0,164 → 0,115 |
| ohne Attention | 1 | 8 | 33 | 0,1114 | 0,1196 | 0,164 → 0,123 |
| ohne Attention | 2 | 9 | 34 | 0,1153 | 0,1274 | 0,172 → 0,117 |
| **ohne Attention (gewählt)** | 3 | 12 | 37 | 0,1104 | 0,1224 | 0,163 → 0,118 |

| Schranke | Netz 2 neu | ohne Attention |
|---|---|---|
| T1 E* ≥ 15 (berichtet) | **verfehlt** in allen 3 Saaten (8, 9, 14) | **verfehlt** in allen 3 Saaten (8, 9, 12) |
| T2 −5 % (hart) | erfüllt | erfüllt |
| T3 Plateau (hart) | erfüllt (Geduld) | erfüllt (Geduld) |
| T4 Verlust −10 % (hart) | erfüllt | erfüllt |
| T5 Saatenspanne < 10 % | 7,3 % | 4,5 % |
| T6 neu / alte Regel | 0,944 (alte Regel E* 18, 0,1156) | 0,975 (alte Regel E* 18, 0,1129) |
| T7 numpy–torch | 5,4e-7 | 5,3e-7 |

**λ-Köpfe** (Prüfziel Höhe auf PRUEF4, größer ist besser):

| Kopf | Zelle | R* | Abbruch | vor Training | Runde 1 | Runde R* | T1–T3, T7 |
|---|---|--:|---|--:|--:|--:|---|
| SU-A | SU-A | 8 | Plateau | −0,292 | 0,152 | 0,265 | erfüllt (T7 6,0e-7) |
| U-B | U-B05 | 10 | Plateau | −2,371 | −0,290 | −0,235 | erfüllt (T7 9,9e-7) |

- U-B: Das Rundenmittel schwankt stark (−0,290 … −0,188 in Runde 8 … −0,235 in Runde 10); das Plateau-Kriterium endete
  in Runde 10 unterhalb des besten Rundenmittels. Durchgang 2 (alle 12) steigt von −0,109 auf 0,105.
- **Rückfälle: keine.** Alle Arme liefen mit den neu trainierten Modellen; Kürzung nach Abschnitt 5 nicht nötig
  (Block 1 etwa 1 h).

## 2. Hauptvergleich: Paper-Regel (C&L) für alle Arme

Bester Arm: **Misch U-B → N2 (1 %)**, SGM 560 s. Keine zensierte Zeit in irgendeinem Arm (alle B&C gelöst).

| Arm | SGM (s) | / bester | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | Status |
|---|--:|--:|---|--:|--:|---|
| Misch U-B → N2 (1 %) | 560 | 1,000 | – | – | – | bester |
| U-B | 564 | 1,006 | [0,90; 1,14] | 6/12 | 0,515 (1,000) | Kandidat |
| Misch U-B → N2 (2 %) | 567 | 1,012 | [0,99; 1,04] | 7/12 | 0,485 (1,000) | Kandidat |
| Misch U-B → N2 (0,5 %) | 585 | 1,044 | [0,97; 1,13] | 7/12 | 0,339 (1,000) | Kandidat |
| SU-A | 644 | 1,147 | [1,06; 1,24] | 3/12 | 0,008 (0,032) | ausgeschlossen |
| Misch SU-A → N2 (1 %) | 652 | 1,162 | [1,06; 1,28] | 2/12 | 0,005 (0,023) | ausgeschlossen |
| Netz 2 alt (E* = 3) | 653 | 1,163 | [1,07; 1,30] | 2/12 | 0,002 (0,017) | ausgeschlossen |
| Kern-Ridge | 660 | 1,175 | [1,09; 1,27] | 1/12 | 0,001 (0,006) | ausgeschlossen |
| Netz 2 ohne Attention | 679 | 1,208 | [1,08; 1,37] | 3/12 | 0,003 (0,021) | ausgeschlossen |
| Netz 2 neu | 682 | 1,213 | [1,11; 1,33] | 1/12 | 0,000 (0,004) | ausgeschlossen |
| Lbb (Paper-Regel) | 645 | 1,149 | [1,02; 1,32] | – | – | Bezug |
| RLS (veröffentlicht) | 801 | 1,422 | [1,26; 1,61] | – | – | Bezug |

**Kandidaten (nicht signifikant langsamer als der beste Arm):** Misch U-B → N2 (1 %), U-B, Misch U-B → N2 (2 %),
Misch U-B → N2 (0,5 %). Alle vier sind U-B-Arme.

- Median Wirt / B&C / Phase am Paper-Stand: bester Arm 542 s / 3 s / Phase 10; U-B 615 s / 3 s / 12; Netz 2 neu
  651 s / 3 s / 12. Das B&C ist am Paper-Stand bei allen Armen klein (Median 2–7 s); der Unterschied liegt in der
  Wirtszeit bis zum Feuern der Regel.
- **Gegen RLS:** alle 10 NLrb-Arme schneller, 0,703 (bester Arm) bis 0,853 (Netz 2 neu), 10–11/12, p ≤ 0,016.
- **Gegen Lbb (Paper-Regel, 645 s):** die U-B-Arme 0,871–0,909 (bester Arm 9/12, p 0,052; U-B 0,876, 8/12, p 0,204),
  alle anderen 0,998–1,056, keiner signifikant.
- RLS: eigener veröffentlichter Frühabbruch (`frueh_index`, 5 Einträge der Schrankenliste ≈ 2,5 Runden), Phase des Stands
  im Median 18, Wirt 800 s.

## 3. Nebenvergleich: KP 0,25 % (Mischformen u0.25k2)

Bester Arm: **U-B**, SGM 340 s. Keine zensierte Zeit.

| Arm | SGM (s) | / bester | schneller als bester | p Wilcoxon (Holm) | Status |
|---|--:|--:|--:|--:|---|
| U-B | 340 | 1,000 | – | – | bester |
| Misch U-B → N2 (1 %) | 342 | 1,008 | 5/12 | 0,285 (0,285) | Kandidat |
| Misch U-B → N2 (2 %) | 368 | 1,083 | 3/12 | 0,046 (0,106) | Kandidat |
| Misch U-B → N2 (0,5 %) | 381 | 1,119 | 2/12 | 0,032 (0,106) | Kandidat |
| Misch SU-A → N2 (1 %) | 423 | 1,238 | 2/12 | 0,021 (0,106) | Kandidat |
| SU-A | 428 | 1,252 | 0/12 | 0,000 (0,002) | ausgeschlossen |
| Kern-Ridge | 436 | 1,275 | 2/12 | 0,021 (0,106) | Kandidat |
| Netz 2 alt (E* = 3) | 452 | 1,322 | 1/12 | 0,013 (0,094) | Kandidat |
| Netz 2 neu | 454 | 1,329 | 2/12 | 0,008 (0,064) | Kandidat |
| Netz 2 ohne Attention | 479 | 1,399 | 1/12 | 0,013 (0,094) | Kandidat |
| Lbb (wie veröffentlicht, B&C am Ende) | 796 | 2,305 | – | – | Bezug |
| RLS (veröffentlicht) | 801 | 2,320 | – | – | Bezug |

- Alle Arme gegen RLS 0,431–0,603 und gegen Lbb (wie veröffentlicht) 0,434–0,607, je 11–12/12, p ≤ 0,034.
- Haupt- und Nebenvergleich wählen **verschiedene beste Arme** (Misch U-B → N2 1 % / U-B; Abstand im Nebenvergleich
  1,008). Vorab festgelegt: der Hauptvergleich gilt; ausgewiesen, nicht aufgelöst.
- Im Nebenvergleich ist das B&C von U-B am KP-Stand klein (Median 8 s, Wirt 273 s); auf gen12 (BNCP) war es dort im
  Mittel 344–390 s.

## 4. Bezüge RLS und Lbb

| Bezug | Stand | SGM (s) | Median Wirt / B&C (s) | Phase |
|---|---|--:|---|--:|
| RLS (veröffentlicht) | eigener Frühabbruch | 801 | 800 / 3 | 18 |
| Lbb | Paper-Regel (5 volle Durchläufe) | 645 | 701 / 3 | 14 |
| Lbb | wie veröffentlicht (Ende, kein Frühabbruch) | 796 | 861 / 3 | 13 |

## 5. Zuschreibungen (Hauptvergleich, beschreibend)

| Vergleich | SGM-Verhältnis | schneller | p (zweiseitig) |
|---|--:|--:|--:|
| Training neu / alt (Netz 2 neu gegen Netz 2 alt) | 1,043 | 6/12 | 0,424 |
| Attention: ohne / mit (Arm 3 gegen Arm 1) | 0,996 | 7/12 | 0,850 |

Weder das neue Training noch die Attention zeigen einen messbaren Effekt auf die Gesamtzeit.

## 6. Mischformen

- Übergabe in 12/12 Instanzen bei allen vier Mischformen (`vorschlag.json` → `umgeschaltet` überall vorhanden).
- Übergabephase: U-B → N2 (2 %) immer Phase 3 (80–157 s); U-B → N2 (1 %) Phase 3–4 (80–193 s); U-B → N2 (0,5 %)
  Phase 4–6 (121–335 s); SU-A → N2 (1 %) Phase 5–6 (83–172 s).
- **Paper-Stand nah an der Übergabe** (< 2 Netz-2-Phasen): in keiner Instanz. Kleinster Abstand Paper-Stand −
  Übergabe: U-B → N2 (1 %) 4, (2 %) 5, (0,5 %) 4, SU-A → N2 7 Phasen.

## 7. Dichte Stände (beschreibend, Regelwahl im Nachhinein auf denselben Instanzen)

388/388 Rückgaben 0, z*-Abweichung höchstens 3,3e-8. T_ref = Paper-Stand aus O (`--t-ref-ziel paper`).

| Arm | beste Regel (streng) | SGM | Paper (O) |
|---|---|--:|--:|
| Netz 2 neu | KP 0,25 | 577 | 682 |
| Netz 2 alt (E* = 3) | KP 0,25 | 563 | 653 |
| Netz 2 ohne Attention | KP 0,25 | 479 | 679 |
| Kern-Ridge | KP 0,15 | 497 | 660 |
| SU-A | KP 0,25 | 428 | 644 |
| U-B | KP 0,25 | 340 | 564 |
| Misch U-B → N2 (1 %) | KP 0,25 | 338 | 560 |
| Misch U-B → N2 (2 %) | u0.35k2 | 356 | 567 |
| Misch U-B → N2 (0,5 %) | KP 0,25 | 356 | 585 |
| Misch SU-A → N2 (1 %) | KP 0,25 | 423 | 652 |

B&C bei gleicher Lücke (Diagnose, Limit 1.800 s), Median:

| Lücke | Netz 2 neu | ohne Attention | U-B | Misch U-B → N2 (1 %) |
|---|--:|--:|--:|--:|
| L0,75 | 18 s (11/12) | 15 s (11/12) | 47 s (12/12) | 22 s (12/12) |
| L1 | 34 s (12/12) | 31 s (12/12) | 213 s (12/12) | 49 s (12/12) |

Bei gleicher Lücke bleibt das B&C von U-B langsamer als das von Netz 2 (L1: 6,3 ×); die Mischform 1 % liegt dazwischen
(L1: 1,4 × Netz 2).

## 8. Offene ganzzahlige Punkte (Median über die Instanzen)

| Arm | Paper-Stand | KP-Stand (0,25 bzw. u0.25k2) |
|---|--:|--:|
| Netz 2 neu | 7 (1/12 gekappt) | 52 |
| Netz 2 alt (E* = 3) | 10 | 34 |
| Netz 2 ohne Attention | 7 (1/12 gekappt) | 25 |
| Kern-Ridge | 6 | 30 |
| SU-A | 2 (3/12 gekappt) | 12 |
| U-B | 1 (4/12 gekappt) | 8 (1/12 gekappt) |
| Misch U-B → N2 (1 %) | 4 (1/12 gekappt) | 18 |
| Misch U-B → N2 (2 %) | 4 | 20 |
| Misch U-B → N2 (0,5 %) | 2 (2/12 gekappt) | 4 |
| Misch SU-A → N2 (1 %) | 5 | 11 |

„Gekappt“ = Pool-Kappe erreicht, der Median ist dort eine untere Grenze.

## 9. Abweichungen vom Plan und Auffälligkeiten

- Keine Korrektur, kein Rückfall, keine Kürzung; alle 12 Arme liefen.
- Laufzeit etwa 4 h statt 7–8,5 h: O 2 h 18 min statt 3–3,5 h, dichte Stände 25 min statt 1,5–2 h.
- T1 (E* ≥ 15) in allen 6 Saaten der überwachten Netze verfehlt (nur berichtet).
- `ERGEBNIS.md` der dichten Stände beschriftet T_ref im Kopf und in den Spalten als „KP 0,5 %“, gerechnet wurde mit
  `--t-ref-ziel paper` (die Zeile „Paper (C&L)“ hat dort das Verhältnis 1,000). Nur Beschriftung, nicht geändert.
- Konsolenlogs von Block 1 bis 4 liegen unter `nacht/20261216-225824_N2/konsole_*` bzw. `gesamtzeit/laeufe/konsole_nacht2_*.log`.
