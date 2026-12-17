# Orakel-Wechsel Nachtlauf 2 WS08: Bericht

Auftrag `netz_sslp/AUFTRAG_ORAKEL_NACHT2.md`. Nur Bericht aus `gesamtzeit/laeufe/20261217-133401_nacht2_orakel/ERGEBNIS_ORAKEL.md`
(dazu `meta.json`, `lastprobe.jsonl`). Quelle O-Lauf `20261217-000211_nacht2_O`, dichte Stände `20261217-022203_nacht2_S`.

Orakel = je Verfahren und Instanz der Stand mit der kleinsten Gesamtzeit (Wirt + B&C, erste Messung) unter allen
Phasenenden; berichtet wird die **Nachmessung** desselben Stands. SGM mit Shift 10 s.

## Prüfungen und Laufzeit

- Rückgaben ≠ 0: 0 von 1.171 Jobs (1.027 erste Messungen + 144 Nachmessungen); Nachmessung fehlt: 0; Nachmessung nicht
  gelöst: 0. Korrekturen: keine.
- Laufzeit 13:34:01–14:54:40 (1 h 21 min, Pool 60, allein), innerhalb der Schätzung 0,5–1,5 h.
- Last (`lastprobe.jsonl`, 16 Proben): 1,73–2,22 s, Median 1,93 s. Zum Vergleich O-Lauf 1,69–2,43 s (Median 2,22 s),
  dichte Stände 1,72–2,01 s (Median 1,98 s).

## Orakel je Verfahren

| Arm | Orakel (Nachmessung) | 1. Messung | 2./1. (SGM) | 2./1. je Instanz | Paper-Regel | Orakel / Paper | Phase Orakel / Paper (Median) | Lücke am Orakel-Stand (Median) | Kandidaten / gerechnet |
|---|--:|--:|--:|---|--:|--:|---|--:|---|
| Misch U-B → N2 (0,5 %) | 294 | 285 | 1,031 | 0,92–1,17 | 585 | 0,510 | 6 / 11 | 0,68 % | 927 / 49 |
| Misch U-B → N2 (2 %) | 295 | 281 | 1,046 | 1,00–1,14 | 567 | 0,528 | 5 / 10 | 0,78 % | 1.098 / 47 |
| U-B | 295 | 282 | 1,047 | 0,89–1,25 | 564 | 0,532 | 6 / 12 | 0,66 % | 807 / 56 |
| Misch U-B → N2 (1 %) | 299 | 284 | 1,052 | 1,00–1,15 | 560 | 0,542 | 5 / 10 | 0,92 % | 1.033 / 46 |
| Misch SU-A → N2 (1 %) | 320 | 319 | 1,004 | 0,89–1,17 | 652 | 0,499 | 7 / 13 | 1,29 % | 1.116 / 95 |
| SU-A | 365 | 353 | 1,032 | 0,93–1,21 | 644 | 0,573 | 9 / 15 | 0,74 % | 1.069 / 102 |
| Kern-Ridge | 388 | 370 | 1,047 | 0,90–1,21 | 660 | 0,594 | 6 / 12 | 1,26 % | 962 / 66 |
| Netz 2 ohne Attention | 390 | 382 | 1,019 | 0,93–1,19 | 679 | 0,581 | 6 / 12 | 1,65 % | 1.064 / 67 |
| Netz 2 alt (E* = 3) | 395 | 386 | 1,024 | 0,93–1,18 | 653 | 0,611 | 6 / 12 | 1,21 % | 1.115 / 67 |
| Netz 2 neu | 397 | 382 | 1,038 | 0,92–1,23 | 682 | 0,588 | 6 / 12 | 1,32 % | 1.078 / 72 |
| Lbb | 424 | 428 | 0,991 | 0,94–1,11 | 645 | 0,663 | 8 / 14 | 1,19 % | 298 / 158 |
| RLS (veröffentlicht) | 519 | 511 | 1,015 | 0,95–1,17 | 801 | 0,652 | 12 / 18 | 1,99 % | 214 / 202 |

Der Orakel-Stand liegt bei allen Verfahren im Median etwa 5–6 Phasen vor dem Paper-Stand und halbiert die Gesamtzeit
der NLrb-Arme ungefähr (Orakel / Paper 0,499–0,611); bei RLS und Lbb ist die Ersparnis kleiner (0,652 bzw. 0,663).

## Vergleich mit Orakel-Wechsel (Nachmessung)

Bester Arm: **Misch U-B → N2 (0,5 %)**, SGM 294 s.

| Arm | SGM (s) | / bester | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | Status |
|---|--:|--:|---|--:|--:|---|
| Misch U-B → N2 (0,5 %) | 294 | 1,000 | – | – | – | bester |
| Misch U-B → N2 (2 %) | 295 | 1,003 | [0,96; 1,05] | 7/12 | 0,485 (1,000) | Kandidat |
| U-B | 295 | 1,005 | [0,93; 1,09] | 6/12 | 0,604 (1,000) | Kandidat |
| Misch U-B → N2 (1 %) | 299 | 1,017 | [0,97; 1,07] | 5/12 | 0,339 (1,000) | Kandidat |
| Misch SU-A → N2 (1 %) | 320 | 1,087 | [0,98; 1,20] | 4/12 | 0,065 (0,259) | Kandidat |
| SU-A | 365 | 1,233 | [1,10; 1,42] | 1/12 | 0,000 (0,004) | ausgeschlossen |
| Kern-Ridge | 388 | 1,311 | [1,15; 1,50] | 1/12 | 0,001 (0,005) | ausgeschlossen |
| Netz 2 ohne Attention | 390 | 1,317 | [1,14; 1,53] | 2/12 | 0,002 (0,015) | ausgeschlossen |
| Netz 2 alt (E* = 3) | 395 | 1,335 | [1,18; 1,52] | 1/12 | 0,000 (0,004) | ausgeschlossen |
| Netz 2 neu | 397 | 1,340 | [1,16; 1,55] | 2/12 | 0,003 (0,017) | ausgeschlossen |
| Lbb | 424 | 1,430 | [1,21; 1,69] | 1/12 | – | Bezug |
| RLS (veröffentlicht) | 519 | 1,742 | [1,51; 1,98] | 1/12 | – | Bezug |

- **Kandidaten:** die drei U-B-Mischformen, U-B und Misch SU-A → N2 (1 %).
- **Ausgeschlossen:** SU-A, Kern-Ridge, Netz 2 ohne Attention, Netz 2 alt, Netz 2 neu.
- Gegen die Paper-Regel (bester Arm dort Misch U-B → N2 1 %, Kandidaten U-B, Misch 2 %, Misch 0,5 %): Die vier
  U-B-Arme bleiben vorn, die Reihenfolge unter ihnen wechselt (Abstände ≤ 1,7 %). Neu Kandidat ist Misch SU-A → N2
  (1 %), unter der Paper-Regel ausgeschlossen (Holm 0,023, jetzt 0,259).

## Gegen RLS und Lbb: Paper-Regel und Orakel nebeneinander

SGM-Verhältnis Arm / Bezug; „schneller“ und p (Wilcoxon zweiseitig) für das Orakel.

| Arm | / RLS Paper | / RLS Orakel | schneller | p | / Lbb Paper | / Lbb Orakel | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Misch U-B → N2 (0,5 %) | 0,734 | 0,574 | 11/12 | 0,001 | 0,909 | 0,699 | 11/12 | 0,002 |
| Misch U-B → N2 (2 %) | 0,712 | 0,576 | 12/12 | 0,000 | 0,881 | 0,702 | 11/12 | 0,002 |
| U-B | 0,708 | 0,577 | 11/12 | 0,001 | 0,876 | 0,703 | 10/12 | 0,003 |
| Misch U-B → N2 (1 %) | 0,703 | 0,584 | 12/12 | 0,000 | 0,871 | 0,712 | 11/12 | 0,002 |
| Misch SU-A → N2 (1 %) | 0,817 | 0,624 | 12/12 | 0,000 | 1,011 | 0,761 | 10/12 | 0,007 |
| SU-A | 0,806 | 0,708 | 11/12 | 0,001 | 0,998 | 0,863 | 10/12 | 0,027 |
| Kern-Ridge | 0,826 | 0,752 | 12/12 | 0,000 | 1,023 | 0,917 | 9/12 | 0,092 |
| Netz 2 ohne Attention | 0,849 | 0,756 | 12/12 | 0,000 | 1,052 | 0,921 | 8/12 | 0,064 |
| Netz 2 alt (E* = 3) | 0,818 | 0,766 | 11/12 | 0,001 | 1,013 | 0,934 | 9/12 | 0,092 |
| Netz 2 neu | 0,853 | 0,769 | 11/12 | 0,001 | 1,056 | 0,937 | 8/12 | 0,110 |

- Gegen RLS sind alle Arme mit beiden Methoden schneller (Orakel 0,574–0,769, 11–12/12).
- Gegen Lbb: Unter der Paper-Regel ist kein Arm signifikant schneller. Mit Orakel sind die vier U-B-Arme, Misch SU-A → N2
  und SU-A signifikant schneller (p ≤ 0,027); die Netz-2-Arme und Kern-Ridge nicht (0,917–0,937, p 0,064–0,110).

## Auffälligkeiten

- **2./1. zwischen den Verfahren:** NLrb-Arme 1,004–1,052, die U-B-Arme mit 1,031–1,052 am oberen Ende; RLS 1,015, Lbb
  0,991 (als einziges unter 1). RLS und Lbb haben 214 bzw. 298 Kandidaten (fast alle gerechnet), die NLrb-Arme
  807–1.116. Ein Teil des Orakel-Vorteils der NLrb-Arme gegenüber den Bezügen geht also bei der Nachmessung zurück
  (laut Kopf von `ERGEBNIS_ORAKEL.md` liefen die Nachmessungen gemeinsam am Ende, bei meist geringerer Last).
- **Größte Einzelabweichungen 2./1.:** U-B gen203 255 → 318 (1,25), Netz 2 neu gen207 421 → 518 (1,23), Kern-Ridge
  gen201 627 → 758 (1,21), SU-A gen203 257 → 310 (1,21); auf gen201 liegt die Nachmessung bei allen 12 Verfahren
  6–21 % über der ersten Messung.
- **Lücke am Orakel-Stand:** RLS 1,99 % im Median, Netz 2 ohne Attention 1,65 %, Netz 2 neu 1,32 %, Misch SU-A → N2
  1,29 %; die U-B-Arme liegen mit 0,66–0,92 % am niedrigsten.
- **Phase am Orakel-Stand:** U-B-Mischformen auf gen211 schon in Phase 3 (97 s). SU-A wählt die spätesten Stände
  der NLrb-Arme (Median Phase 9).
