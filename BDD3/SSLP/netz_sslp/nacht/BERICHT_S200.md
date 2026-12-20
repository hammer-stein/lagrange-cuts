# Bericht |S|=200-Lauf U-B (WS08, 18.–20.12.2026)

Auftrag `netz_sslp/AUFTRAG_S200.md` (Paket f6ddd253, Block 3 überarbeitet 7b4afa05), Stand `nacht/STAND_S200.md`.
Nur Bericht, keine Bewertung. Zahlen aus `netz_sslp.s200_ub bericht`:
- `<O10>` = `gesamtzeit/laeufe/20261218-163912_s200_ub` (Online, 18.12. 16:39–19:02), Bericht `<O10>/ERGEBNIS_S200.md`
  und `<O10>/ergebnis_s200.json`;
- `<OR>` = `gesamtzeit/laeufe/20261219-211952_s200_orakel` (Orakel mit Wirts-Nachlauf, Saat 1, 19.12. 21:19 – 20.12.
  08:20), Bericht `<OR>/ERGEBNIS_ORAKEL.md`.

SGM mit Shift 10 s, 12 Instanzen sslp*_200, „Mittel“ = je Instanz geometrisches Mittel der 3 Saaten, p = exakter
Wilcoxon zweiseitig. Nicht gelöst = 10.800 s (zensiert).

## 1. Ende des Wirts je Arm (`<O10>`, 96/96 Rückgabe 0)

| Arm | paper | kein_cut | zeit | frueh |
|---|--:|--:|--:|--:|
| A1 | 11 | 1 | 0 | – |
| A2 | 12 | 0 | 0 | – |
| A3 | 12 | 0 | 0 | – |
| C1 | 11 | 1 | 0 | – |
| C2 | 11 | 1 | 0 | – |
| C3 | 12 | 0 | 0 | – |
| Lbb | 11 | 1 | 0 | – |
| RLS | – | – | 1 | 11 |

- U-B und Lbb: 80-mal Stopp am Paper-Stand, 4-mal vorher von selbst fertig, nie am Wirtslimit.
- RLS: 11-mal Frühabbruch, einmal Wirtslimit 7.200 s (sslp2_50_40_200).
- Zensierte Zeiten (B&C am Paper-Stand nicht in 3.600 s gelöst): 13.

## 2. Paper-Regel (Hauptmaß)

| | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|
| A Saat 1 | 3.251 | 0,699 | 9/12 | 0,042 | 0,787 | 6/12 | 0,105 |
| A Saat 2 | 3.396 | 0,730 | 10/12 | 0,021 | 0,822 | 7/12 | 0,123 |
| A Saat 3 | 3.395 | 0,730 | 9/12 | 0,052 | 0,822 | 8/12 | 0,037 |
| **A Mittel** | 3.347 | **0,720** | 9/12 | 0,034 | **0,810** | 7/12 | 0,067 |
| C Saat 1 | 3.375 | 0,725 | 9/12 | 0,077 | 0,817 | 6/12 | 0,131 |
| C Saat 2 | 3.356 | 0,721 | 9/12 | 0,110 | 0,812 | 6/12 | 0,232 |
| C Saat 3 | 3.324 | 0,715 | 9/12 | 0,064 | 0,805 | 6/12 | 0,084 |
| **C Mittel** | 3.351 | **0,721** | 9/12 | 0,064 | **0,811** | 6/12 | 0,131 |

RLS 4.655 s, Lbb 4.134 s, Lbb / RLS 0,888.

Schlechteste Saat:
- A gegen RLS: Saat 2, 0,730 (10/12, p 0,021); A gegen Lbb: Saat 2, 0,822 (7/12, p 0,123).
- C gegen RLS: Saat 1, 0,725 (9/12, p 0,077); C gegen Lbb: Saat 1, 0,817 (6/12, p 0,131).

Alle 13 Zensuren liegen auf sslp1_40_50_200 und sslp2_40_50_200 (Tabelle „Je Instanz“ in `ERGEBNIS_S200.md`).

## 3. A gegen C (beschreibend)

| C / A | Verhältnis | C schneller |
|---|--:|--:|
| Saat 1 | 1,038 | 2/12 |
| Saat 2 | 0,988 | 3/12 |
| Saat 3 | 0,979 | 4/12 |
| Mittel | 1,001 | 3/12 (p 0,413) |

Bezug: Grenze g = 5,1 % aus der Eichung des Bauform-Laufs (|S| = 50).

## 4. Orakel mit Wirts-Nachlauf (Saat 1, `<OR>`)

Paper-Stand zuerst in diesem Lauf gelöst (Kappe = Paper-Wert), danach Wirt je Paar neu mit Restbudget = B&C-Zeit am
Paper-Stand (ungelöst: bis 7.200 s), Kandidaten auch nach dem Paper-Stand. Berichtet wird die Nachmessung des
Orakel-Stands.

| Arm | Orakel (s) | Paper im Orakel-Lauf (s) | Orakel / Paper | / RLS | schneller | p | / Lbb | schneller | p | B&C-Faktor (Median) |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| A1 | 1.654 | 2.335 | 0,710 | 0,739 | 10/12 | 0,176 | 0,671 | 10/12 | 0,002 | 0,72 |
| C1 | 1.557 | 2.235 | 0,698 | 0,696 | 10/12 | 0,042 | 0,632 | 10/12 | 0,002 | 0,74 |
| RLS | 2.241 | 3.011 | 0,745 | – | – | – | 0,908 | 3/12 | 0,677 | 0,81 |
| Lbb | 2.470 | 3.000 | 0,824 | 1,101 | 9/12 | 0,677 | – | – | – | 0,69 |

B&C-Faktor = B&C am Paper-Stand im Orakel-Lauf / im Online-Lauf (gleiche Knoten). Im Orakel-Lauf war das B&C also
schneller als online (Median 0,69–0,81), anders als im Bauform-Lauf (etwa 2×).

Prüfungen (`ERGEBNIS_ORAKEL.md`, `meta.json`):
- Rückgaben ≠ 0: 0 von 944 (darin 48 Nachläufe).
- `nachlauf_gleich`: 47 von 48. Abweichend RLS sslp2_50_40_200: Online lief der Wirt bis 7.200 s (Paper-Stand =
  Endstand, 8.260 Zeilen). Im Nachlauf griff das Frühabbruch-Kriterium bei 5.566 s, Ende bei 6.113 s mit 8.449
  Zeilen. Der Paper-Stand wurde dort neu gerechnet, die alte Messung liegt als `vor_bnc_8260.jsonl` daneben.
- Nachmessung fehlt: 0. Nachmessung nicht gelöst: 5.
- Paper-Stand nicht in 3.600 s gelöst: 6 (A1 sslp1_40_50 und sslp2_40_50, C1 sslp2_40_50, Lbb sslp1_40_50,
  sslp2_40_50 und sslp2_30_70).
- Nicht gerechnet, weil die Wirtszeit die Kappe schon erreicht hatte: 6 Kandidaten (5 × RLS, 1 × Lbb).

## 5. Last (`lastprobe.jsonl`, Sekunden der Lastprobe)

| Lauf | Proben | Median | kleinster | größter |
|---|--:|--:|--:|--:|
| `<O10>` Online | 29 | 2,02 | 1,66 | 2,31 |
| `<OR>` Orakel | 131 | 1,95 | 1,66 | 2,98 |

## 6. Abweichungen

- **Korrektur 1** (Block 1, `gesamtzeit/orakel_staende.py`): Endet der Wirt vor der Regel („zeit“), liegt der
  Paper-Stand nicht auf einem Phasenende; `--paper-zuerst` brach dann ab. Er wird seither als zusätzlicher Kandidat
  angehängt. Im überarbeiteten Block 3 ist das in `_staende_aus` genauso enthalten.
- Der Rauchtest dauerte knapp 3 h statt 10 min: Die Paper-Stände waren bei 120 s Wirtszeit ungelöst und liefen im
  Orakel mit dem vollen Limit 3.600 s.
- Pause zwischen Block 2 (Ende 18.12. 19:02) und Block 3: Block 2 wurde am 19.12. um 13:15 geprüft und gepusht, Block 3
  in der überarbeiteten Fassung (Wirts-Nachlauf, 6–9 h statt 3–6 h) auf Anweisung des Nutzers am 19.12. 21:19
  gestartet.
- `nachlauf_gleich` 47 statt 48 (Abschnitt 4).
- `cuts.npz` von `<O10>`: 96 Dateien, zusammen 48 MB (< 300 MB), alle mit `git add -f` committet. `cuts.npz` der
  Nachläufe in `<OR>` (48 Dateien, 26,5 MB) nicht committet. Nichts gelöscht.
