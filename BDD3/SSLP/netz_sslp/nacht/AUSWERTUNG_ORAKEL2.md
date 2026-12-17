# Auswertung Orakel-Wechsel zu Nachtlauf 2 (Mac, 17.12.)

Quellen:
- Orakel-Lauf `gesamtzeit/laeufe/20261217-133401_nacht2_orakel` mit `ERGEBNIS_ORAKEL.md`; Bericht der WS08 in `nacht/BERICHT_ORAKEL2.md`.
- O-Lauf `…_nacht2_O` und dichte Stände `…_nacht2_S`.

Nachrechnung mit `gesamtzeit/orakel_staende.ergebnisse` und `gesamtzeit/lauf.staende`.

## 1. Lauf

- 1.171 Jobs (1.027 erste Messungen und 144 Nachmessungen), alle mit Rückgabe 0.
- Jede Nachmessung ist vorhanden und gelöst.
- Laufzeit 1 h 21 min (Pool 60). Korrekturen: keine.
- Last (Median der Lastprobe): Orakel-Lauf 1,93 s, O-Lauf 2,22 s, S-Lauf 1,98 s.

## 2. Alle Arme: Paper-Regel gegen Orakel-Wechsel

Erläuterungen zur Tabelle:
- Werte sind SGM (Shift 10 s) über gen201–212. Das Verhältnis ist das SGM-Verhältnis.
- „x/12“ zählt die Instanzen, in denen der Arm schneller ist. p ist der Wilcoxon-Test, zweiseitig, auf log(t + 10).
- Die Paper-Regel gilt für alle Verfahren. Für RLS ist das sein eigener veröffentlichter Frühabbruch.
- **Orakel:** Nachmessung des Stands, der unter allen Phasenenden am schnellsten war.

| Arm | Paper | / RLS | / Lbb | Orakel | / RLS | / Lbb | Orakel / Paper |
|---|--:|--:|--:|--:|--:|--:|--:|
| Misch U-B → N2 (0,5 %) | 585 | 0,731 (11/12, p 0,001) | 0,907 (7/12, p 0,27) | **294** | 0,566 (11/12, p 0,001) | 0,692 (11/12, p 0,002) | 0,50 |
| Misch U-B → N2 (2 %) | 567 | 0,708 (11/12, p 0,001) | 0,879 (9/12, p 0,064) | 295 | 0,568 (12/12, p 0,000) | 0,695 (11/12, p 0,002) | 0,52 |
| U-B | 564 | 0,704 (11/12, p 0,003) | 0,874 (8/12, p 0,20) | 295 | 0,569 (11/12, p 0,001) | 0,696 (10/12, p 0,003) | 0,52 |
| Misch U-B → N2 (1 %) | **560** | 0,699 (11/12, p 0,001) | 0,869 (9/12, p 0,052) | 299 | 0,576 (12/12, p 0,000) | 0,705 (11/12, p 0,002) | 0,53 |
| Misch SU-A → N2 (1 %) | 652 | 0,814 (11/12, p 0,001) | 1,011 (4/12, p 0,47) | 320 | 0,617 (12/12, p 0,000) | 0,755 (10/12, p 0,007) | 0,49 |
| SU-A | 644 | 0,804 (10/12, p 0,012) | 0,998 (5/12, p 0,68) | 365 | 0,702 (11/12, p 0,001) | 0,859 (10/12, p 0,027) | 0,57 |
| Kern-Ridge | 660 | 0,824 (11/12, p 0,002) | 1,023 (6/12, p 0,57) | 388 | 0,748 (12/12, p 0,000) | 0,915 (9/12, p 0,092) | 0,59 |
| Netz 2 ohne Attention | 679 | 0,848 (10/12, p 0,016) | 1,053 (5/12, p 0,34) | 390 | 0,751 (12/12, p 0,000) | 0,919 (8/12, p 0,064) | 0,57 |
| Netz 2 alt (E* = 3) | 653 | 0,816 (11/12, p 0,001) | 1,013 (5/12, p 0,73) | 395 | 0,762 (11/12, p 0,001) | 0,932 (9/12, p 0,092) | 0,60 |
| Netz 2 neu | 682 | 0,851 (11/12, p 0,001) | 1,057 (4/12, p 0,13) | 397 | 0,765 (11/12, p 0,001) | 0,936 (8/12, p 0,11) | 0,58 |
| **Lbb** | 645 | | | 424 | | | 0,66 |
| **RLS** | 801 | | | 519 | | | 0,65 |

Phase (Median), Paper / Orakel:

| Gruppe | Paper | Orakel |
|---|---|---|
| U-B-Arme | 10–12 | 5–6 |
| Netz-2-Arme | 12 | 6 |
| Lbb | 14 | 8 |
| RLS (Runden) | 18 | 12 |

Gegen den jeweils besten Arm (Wilcoxon einseitig, Holm, wie in `BERICHT_ORAKEL2.md`):

| Regel | bester Arm | Kandidaten | ausgeschlossen |
|---|---|---|---|
| Paper | Misch 1 % (560 s) | U-B, Misch 2 %, Misch 0,5 % | SU-A, Misch SU-A, Kern-Ridge und alle Netz-2-Arme |
| Orakel | Misch 0,5 % (294 s) | Misch 2 %, U-B, Misch 1 %, Misch SU-A | SU-A, Kern-Ridge und alle Netz-2-Arme |

### 2.1 Was die Tabelle sagt

- **Die vier U-B-Arme liegen unter beiden Regeln vorn** und sind untereinander nicht unterscheidbar. Abstand höchstens 4,5 % (Paper) bzw. 1,8 % (Orakel).
- **Gegen RLS** sind alle Arme unter beiden Regeln schneller. U-B-Arme: 0,70–0,73 (Paper), 0,57–0,58 (Orakel).
- **Gegen Lbb** hängt das Ergebnis an der Regel:

  | Arme | Paper | Orakel |
  |---|---|---|
  | U-B-Arme | 0,87–0,91, nicht signifikant (bestes p 0,052) | 0,69–0,71, alle signifikant (p ≤ 0,003) |
  | Netz-2-Arme | ≥ 1 | 0,92–0,94, nicht signifikant |

- **Warum der Abstand zu Lbb unter der Paper-Regel klein ist:** Die Paper-Regel lässt die U-B-Arme im Median etwa 5–6 Phasen über ihren besten Stand hinauslaufen, Lbb ebenfalls etwa 6. Bei NLrb kostet diese Überlaufzeit mehr Anteil an der Gesamtzeit: Orakel / Paper ist 0,50–0,53 bei den U-B-Armen, bei Lbb 0,66.

## 3. Prüfung der Nachmessung: 2./1. hängt an der Herkunft der ersten Messung

Die erste Messung des Orakel-Stands stammt aus einer von drei Quellen:
- O-Lauf (übernommen),
- S-Lauf (übernommen),
- Orakel-Lauf (neu gerechnet).

Das Verhältnis Nachmessung / erste Messung trennt sich deutlich nach dieser Quelle:

| Herkunft der ersten Messung | Stände | 2./1. gesamt (geo.) | 2./1. nur B&C (geo.) |
|---|--:|--:|--:|
| O-Lauf | 37 | 1,122 | 2,10 |
| S-Lauf | 35 | 1,011 | 1,15 |
| Orakel-Lauf (neu) | 72 | 0,993 | 1,01 |

Die Herkunft ist je Verfahren verschieden verteilt:
- RLS und Lbb: 11/12 neu gerechnet.
- U-B-Arme: 3–5 Stände aus O, 3–6 aus S.

Bei den neu gerechneten Ständen sind die beiden Messungen gleich (0,99). Auch einen Gewinnerfluch gibt es kaum: Im Median liegt kein anderer Kandidat innerhalb von 5 % des Minimums.

Die höheren 2./1. der NLrb-Arme (1,02–1,05 gegen RLS 1,015 und Lbb 0,991) sind darum ein Effekt der Herkunft. Im O-Lauf liefen die B&C schneller, obwohl die Lastprobe dort höher lag.

Folgen:
- Zwei Aussagen der WS08-Berichte treffen nicht zu:
  - Die Verschiebung „trifft alle Verfahren gleich“ (Kopf von `ERGEBNIS_ORAKEL.md`).
  - „Ein Teil des Orakel-Vorteils der NLrb-Arme geht bei der Nachmessung zurück“ (`BERICHT_ORAKEL2.md`).
- **Der Vergleich in der Orakel-Spalte bleibt fair.** Alle Nachmessungen liefen gemeinsam, unter gleichen Bedingungen.
- **Die Auswahl des Stands ist bei Armen mit vielen O-Ständen eher zu ihrem Nachteil verzerrt.**
  - Ein O-Stand wirkt zu schnell und verdrängt womöglich einen tatsächlich besseren Stand.
  - Die Kappe T_best − Wirt war für diese Arme zu eng.
  - Das betrifft vor allem die NLrb-Arme. Der Orakel-Vorteil gegen RLS und Lbb ist also eher unterschätzt.
- **Für spätere Orakel-Läufe:** Die übernommenen O- und S-Messungen sollten nur als Kappe dienen, nicht als Wahl. Dann stammt die erste Messung für alle Verfahren aus demselben Lauf. Den Code habe ich nicht geändert.

Offen bleibt, warum der O-Lauf schneller misst. Die Threads sind überall 1. Denkbar sind unterschiedlich viele gleichzeitige B&C-Prozesse und damit ein anderer Takt oder Cache-Druck.

## 4. Folgerung

- **Unter dem Orakel-Wechsel trennen sich zwei Gruppen klar:**
  - U-B-Arme: 294–299 s, untereinander nicht unterscheidbar.
  - Netz-2-Arme, Kern-Ridge und SU-A: 365–397 s, alle gegen den besten Arm ausgeschlossen.
  - Misch SU-A → N2 liegt dazwischen (320 s, Kandidat).
  - Damit ist die Entscheidung „U-B allein“ bestätigt.
- **Gegen Lbb trennen die Regeln:**
  - Mit der Paper-Regel ist U-B nicht gesichert schneller (0,874, p 0,20).
  - Mit dem Orakel-Wechsel ist U-B um etwa 30 % schneller (0,696, 10/12, p 0,003).
  - Die Lücke zwischen beiden ist genau die Forschungsfrage nach einer Wechselregel nahe am Orakel.
- **Gegen RLS ist U-B unter beiden Regeln klar schneller:** 0,70 (Paper) bzw. 0,57 (Orakel), mit p ≤ 0,003.
