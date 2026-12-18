# Auswertung Bauform-Lauf U-B und Schlusslauf (Mac, 18.12.2026)

Grundlage: WS08-Lauf 17.12. 18:19 – 18.12. 05:34 (Commits 35df918 bis f32542f), Bericht `nacht/BERICHT_BAUFORM.md`,
Plan `netz_sslp/PLAN_BAUFORM.md`. Alle Blöcke bestanden, keine Korrektur an Paketdateien, alle Rückgaben 0.

## 1. Entscheide (Paper-Regel, vorab festgelegt)

| Stufe | Vergleich | Verhältnis | schneller | Grenze | Ergebnis |
|---|---|--:|--:|---|---|
| Eichung | A_alt jetzt / Nachtlauf 2 | 0,949 | – | g = max(3 %, r) | g = 5,1 % |
| 1 Attention | C / A | 1,047 | 4/12 | ≤ 1,051 | Attention fällt weg |
| 2 Verlauf | D / C | 1,023 | 8/12 | ≤ 0,949 und ≥ 7/12 | Verlauf fällt weg |
| 3 T3 | C mit T3 / ohne T3 | 0,986 | 6/12 | ≤ 0,949 und ≥ 7/12 | T3 fällt weg |

**Gewählte Bauform: C = U-B ohne Attention, ohne Verlauf, ohne T3.** Das ist die einfachste der geprüften Formen.

- Schritt 1 war knapp: A war im SGM 4,7 % schneller, das liegt nur knapp innerhalb der Eichgrenze. Nach dem Leitprinzip
  gewinnt die einfachere Form. Die Nachmessung mit Saat 3 (Abschnitt 5) zeigt: Der Vorsprung hing an Saat 1.
- C hatte in Stufe 1+2 die größte Saatenspanne (1,125). Im Schlusslauf liegen die drei Saaten dagegen eng beieinander
  (647–673 s, Spanne 1,04).
- Der Verlauf (Typ 4a) hebt das Prüfziel im Training, bringt online aber nichts (D / C 1,023, B / A 1,036).

## 2. Schlusslauf, Paper-Regel (Hauptergebnis)

24 frische Instanzen gen301–324, C mit Saaten 1–3 gegen RLS und Lbb, nichts zensiert. Auf dem Mac aus den `bnc.jsonl`
nachgerechnet, alle Zahlen stimmen mit `ERGEBNIS_SCHLUSS.md` überein.

| U-B (C) | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|
| Saat 1 | 662 | 0,766 | 22/24 | < 0,001 | 0,891 | 16/24 | 0,010 |
| Saat 2 | 647 | 0,749 | 23/24 | < 0,001 | 0,872 | 19/24 | < 0,001 |
| Saat 3 | 673 | 0,778 | 21/24 | < 0,001 | 0,906 | 17/24 | 0,021 |
| **Mittel** | **660** | **0,764** | **22/24** | **< 0,001** | **0,889** | **19/24** | **0,001** |

RLS 864 s, Lbb 743 s. **Auch die schlechteste Saat (Saat 3) liegt gegen beide Bezüge signifikant vorn**, damit ist die
Bedingung des Plans für eine Aussage im Paper erfüllt.

Zum Vergleich gegen Lbb nach der Paper-Regel:
- Nachtlauf 2 (gen201–212, 12 Instanzen): 0,874, p 0,20.
- Jetzt (24 frische Instanzen): 0,889, p 0,001.

Der Effekt ist also gleich groß geblieben; erst die größere Stichprobe macht ihn signifikant.

## 3. Orakel: die berichteten Zahlen sind verzerrt

### 3.1 Befund: B&C läuft im Orakel-Lauf etwa doppelt so lang

Am Paper-Stand liefen dieselben B&C in beiden Läufen. Es ist dieselbe Funktion, single-threaded, mit **bitgleicher
Knotenzahl** in allen 105 gelösten Paaren. Trotzdem brauchten sie im Orakel-Lauf deutlich länger:

| Arm | Paare | Orakel-Lauf / Schlusslauf (geo) | Median | Spanne |
|---|--:|--:|--:|---|
| C1 | 23 | 2,09 | 2,18 | 1,02–3,07 |
| C2 | 21 | 2,10 | 2,24 | 0,94–2,99 |
| C3 | 19 | 1,95 | 1,92 | 1,00–2,81 |
| RLS | 24 | 2,02 | 2,03 | 1,39–2,72 |
| Lbb | 18 | 1,77 | 1,95 | 0,47–2,58 |

- Große B&C (≥ 50 s im Schlusslauf) brauchen im Median das 2,6-Fache, kleine (5–50 s) das 2,1-Fache.
- Weil die Rechnung gleich ist, kann es nur an den Bedingungen liegen. Vermutlich ist es die Last aus 60 gleichzeitigen
  B&C (Speicher, Cache). Die Lastprobe zeigt das nicht (Median 2,02 gegen 1,96 s).
- Das ist auch die Erklärung für den Herkunftsbefund in `AUSWERTUNG_ORAKEL2.md` Abschnitt 3: Dort brauchte das B&C im
  Orakel-Lauf 2,10-mal so lang wie im O-Lauf. Es ist kein Rauschen, sondern ein fester Unterschied der Rechenbedingungen.

### 3.2 Folgen für das Orakel

Das Orakel setzt Wirtszeit aus dem Schlusslauf und B&C-Zeit aus dem Orakel-Lauf zusammen. Die B&C-Zeit zählt dabei
doppelt. Das hat drei Folgen:

1. **9 Paare ohne Orakel-Stand** (C1 gen309; C2, C3 je gen302, 303, 309; Lbb gen302, 303). Die Kappe von 1,5 × Paper-Wert
   reichte nicht, um den Paper-Stand selbst neu zu lösen. Diese Paare wurden mit 7.200 s gewertet.
2. **32 Paare mit Orakel > Paper.** Das ist nach der Definition unmöglich, denn der Paper-Stand ist selbst ein Kandidat.
3. Die scheinbare Saatenspanne im Orakel (C1 487, C2 584, C3 579 s) kommt fast ganz von den zensierten Paaren.

### 3.3 Reparatur und Empfindlichkeit

| Orakel-Variante | C Mittel / RLS | schneller | / Lbb | schneller | Orakel / Paper C · RLS · Lbb |
|---|--:|--:|--:|--:|---|
| berichtet (Nachmessung, 9 Paare 7.200 s) | 0,838 | 18/24 | 0,774 | 22/24 | 0,74–0,90 · 0,76 · 0,95 |
| min(Nachmessung, Paper-Stand aus dem Schlusslauf) | **0,680** | 23/24 | **0,765** | 23/24 | 0,65–0,68 · 0,75 · 0,77 |
| B&C des Orakel-Laufs durch den Faktor am Paper-Stand geteilt | 0,680 | 21/24 | 0,751 | 22/24 | 0,63–0,66 · 0,72 · 0,76 |

Zu den Varianten:
- **Zweite Zeile:** Sie stellt nur die Definition wieder her (Orakel ≤ Paper) und ist konservativ, weil alle übrigen
  Kandidaten weiter mit dem langsamen B&C zählen. Alle p < 0,001. Die Saaten liegen jetzt eng: 441, 439, 437 s.
- **Dritte Zeile:** Sie ist nur eine Näherung. 115 im Orakel-Lauf ungelöste Kandidaten könnten nach der Umrechnung
  sogar noch besser sein. Das würde das Orakel weiter senken, aber für alle Arme.

**Gegen RLS** ist das Ergebnis unter dem Orakel robust: U-B ≈ 0,68 in beiden Reparaturen.

**Gegen Lbb** zeigen alle drei Varianten etwa 0,75–0,77.

Der Abstand zu Lbb wird unter dem Orakel größer als unter der Paper-Regel (0,889). Das passt zu Nachtlauf 2
(Orakel 0,696 gegen Paper 0,874).

## 4. Folgerungen

1. **Hauptergebnis (Paper-Regel):** NLrb mit U-B-Vorschlag (Bauform C) ist auf 24 frischen Instanzen
   - 24 % schneller als RLS (0,764, 22/24),
   - 11 % schneller als Lbb (0,889, 19/24),
   - beides signifikant und für jede der drei Saaten.

   Die Entscheide der Stufen und das Hauptergebnis hängen nicht am Orakel-Befund, weil Wirt und B&C dort im selben Lauf
   gemessen sind.
2. **Orakel nicht in der berichteten Form verwenden.** Für das Paper gilt die zweite Zeile von 3.3 (min mit Paper-Stand)
   als konservative Fassung, mit dem Hinweis auf die Messbedingungen.
3. **Für künftige Orakel-Läufe:** Das B&C des Orakels muss unter denselben Bedingungen laufen wie das B&C des Online-Laufs.
   Dafür gibt es drei Wege:
   - mit kleinerem Pool;
   - mit dem Paper-Stand als Kandidat ohne Kappe, sodass er immer im selben Lauf gelöst wird;
   - B&C-Zeiten nur innerhalb eines Laufs vergleichen.

   Die Anfangskappe von 1,5 × reicht bei einem Faktor um 2 nicht.

## 5. Nachmessung Saat 3 (WS08 18.12., Lauf `gesamtzeit/laeufe/20261218-102934_bauform_S3`)

Der Nutzer hat diese Nachmessung im Nebenchat beauftragt, weil sich die Saaten 1 und 2 in jedem Vergleich widersprachen.
- Paket cbb3460 (`netz_sslp/saat3.py`, `AUFTRAG_SAAT3.md`), Ergebnis 153c141 (`ERGEBNIS_SAAT3.md`, `nacht/STAND_SAAT3.md`).
- 72/72 Rückgaben 0.
- Paper-Regel, gen201–212. Je Instanz das geometrische Mittel der 3 Saaten, SGM mit Shift 10 s.
- Saat 3 aller Arme lief gemeinsam in einem Lauf; die Saaten 1 und 2 stammen aus Stufe 1+2 bzw. Stufe 3.

| Vergleich | Saat 1 | Saat 2 | Saat 3 | 3 Saaten | schneller | 3 Saaten lastbereinigt |
|---|--:|--:|--:|--:|--:|--:|
| Attention weg (C / A) | 1,106 | 0,990 | 0,954 | 1,015 | 5/12 | 1,015 |
| Verlauf auf C (D / C) | 0,957 | 1,093 | 0,971 | 1,005 | 8/12 | 1,005 |
| Verlauf auf A (B / A, Kontrolle) | 1,045 | 1,027 | 0,997 | 1,023 | 6/12 | 1,022 |
| T3 auf C (mit / ohne) | 0,956 | 1,018 | 1,079 | 1,016 | 5/12 | 1,016 |

- **Alle vier Vergleiche sind Gleichstand** (1,005–1,023), deutlich innerhalb von g = 5,1 %. Bauform C ist damit mit
  3 Saaten bestätigt.
- Die Erweiterungen sind nach der vorab festgelegten Einfachheitsregel verworfen, aber nicht signifikant widerlegt.
  Fürs Paper etwa: „kein messbarer Gewinn (1,005–1,023 auf 12 Instanzen × 3 Saaten), daher die einfachste Form“.
- **Last:** A_alt lief in diesem Lauf 30 % langsamer als in Stufe 1+2 (Faktor 1,301). Verglichen wird je Saat nur
  innerhalb eines Laufs. Die Lastbereinigung ändert die Verhältnisse um höchstens 0,001.
- Die Klasse 50_40 streut stark:
  - T3 verliert dort auf allen drei Instanzen (gen210 1,41, gen211 1,59, gen212 1,29).
  - Der Verlauf verliert auf gen210 (1,10) und gen211 (1,29) und gewinnt auf gen212 (0,89).
  - Der Nachteil von D in Stufe 1+2 kam vor allem aus 50_40: D stoppte auf gen210 später, nach 14 statt 12 Phasen.
    Bei C2 auf gen211 war es ein Glücksfall, dass es schon nach 6 Phasen stoppte.

Auf dem Mac geprüft: Die Tabelle stimmt mit `ERGEBNIS_SAAT3.md` überein. Die Angaben zu 50_40 stammen aus dem Nebenchat
und sind hier nicht nachgerechnet.
