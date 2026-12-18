# Bericht Bauform-Lauf U-B und Schlusslauf (WS08, 17./18.12.2026)

Auftrag `netz_sslp/AUFTRAG_BAUFORM.md`, Plan `netz_sslp/PLAN_BAUFORM.md`, Paket 3ef59cd. Ablauf und Zeiten je Block in
`nacht/STAND_BAUFORM.md`. Dieser Bericht gibt nur wieder, was die Programme ausgegeben haben, und rechnet nichts neu.

Läufe:
- Training `<L>` = `netz_sslp/nacht/20261217-182012_BF` (`TRAINING_BF.md`)
- Stufe 1+2 `<O8>` = `gesamtzeit/laeufe/20261217-200127_bauform_O` (`ERGEBNIS_BAUFORM.md`)
- Stufe 3 `<O3>` = `gesamtzeit/laeufe/20261217-220745_bauform_T3` (`ERGEBNIS_T3.md`)
- Schlusslauf `<O9>` = `gesamtzeit/laeufe/20261217-230904_schluss_O` (`ERGEBNIS_SCHLUSS.md`)
- Orakel `<OR>` = `gesamtzeit/laeufe/20261218-012238_schluss_orakel` (`ERGEBNIS_ORAKEL.md`)

## 1. Zwilling

22.797 Lernzustände, Grenze 1e-4. Größte Abweichungen:

| Größe | Abweichung |
|---|--:|
| d_prev | 4,8e-7 |
| c_runde | 8,8e-8 |
| e7 | 1,5e-8 |
| h (Verlaufsspalten) | 4,8e-7 |

Ergebnis **bestanden** (`"ok": true`). Anteil der Zustände mit vorletztem Cut 0,90, mit LB-Anstieg der vorletzten Runde
0,90, der drittletzten 0,85. Das deckt sich mit dem Rauchtest auf dem Mac.

## 2. Training

8 Runden, 18:21–19:56. Runden 1–6 je etwa 13–14 min mit 24 Trainings, Runde 7 mit 14 Trainings, Runde 8 mit 4.
Alle 12 Köpfe endeten mit „plateau“.

| Kopf | R* | Prüfziel Runde 1 | Prüfziel Runde R* | T1 | T2 | T3 | T7 | Endmodell |
|---|--:|--:|--:|---|---|---|--:|---|
| A1 | 6 | −0,277 | −0,173 | ja | ja | ja | 5,4e-7 | Durchgang 2 |
| A2 | 7 | −0,328 | −0,269 | ja | ja | ja | 8,6e-7 | Durchgang 2 |
| A3 | 8 | −0,323 | −0,216 | ja | ja | ja | 9,2e-7 | Durchgang 2 |
| B1 | 6 | −0,188 | −0,177 | ja | ja | ja | 7,4e-7 | Durchgang 2 |
| B2 | 7 | −0,172 | −0,100 | ja | ja | ja | 6,4e-7 | Durchgang 2 |
| B3 | 6 | −0,165 | −0,086 | ja | ja | ja | 7,6e-7 | Durchgang 2 |
| C1 | 6 | −0,277 | −0,161 | ja | ja | ja | 6,7e-7 | Durchgang 2 |
| C2 | 7 | −0,308 | −0,230 | ja | ja | ja | 1,2e-6 | Durchgang 2 |
| C3 | 7 | −0,271 | −0,216 | ja | ja | ja | 5,5e-7 | Durchgang 2 |
| D1 | 6 | −0,172 | −0,140 | ja | ja | ja | 5,7e-7 | Durchgang 2 |
| D2 | 7 | −0,171 | −0,106 | ja | ja | ja | 7,1e-7 | Durchgang 2 |
| D3 | 8 | −0,186 | −0,151 | ja | ja | ja | 2,0e-6 | Durchgang 2 |

- **Rückfälle:** keine. Alle Köpfe erfüllen die harten Schranken T2 und T7.
- Die berichteten Schranken T1 (R* ≥ 6) und T3 (Plateau) erfüllen ebenfalls alle Köpfe.
- Auf PRUEF4 haben die Varianten mit Verlauf (B, D) ein höheres Prüfziel als die ohne (A, C).
- Rauchtest O (gen201, 9 Arme): 9/9 mit Rückgabe 0.

## 3. Stufe 1+2 (Paper-Regel, gen201–212, 108 Jobs, alle Rückgabe 0, nichts zensiert)

- **Eichung:** A_alt (U-B aus Nachtlauf 2) jetzt 535 s, in Nachtlauf 2 564 s → 0,949, also **r = 5,1 %**.
  Daraus **g = max(3 %, r) = 5,1 %**.

| Variante | SGM (s) | Saat 1 | Saat 2 | Saatenspanne (größte / kleinste) |
|---|--:|--:|--:|--:|
| A: mit Attention, ohne Verlauf | 535 | 537 | 533 | 1,007 |
| B: mit Attention, mit Verlauf | 554 | 561 | 548 | 1,024 |
| C: ohne Attention, ohne Verlauf | 560 | 594 | 528 | 1,125 |
| D: ohne Attention, mit Verlauf | 573 | 568 | 577 | 1,016 |
| A_alt | 535 | – | – | – |

| Schritt | Vergleich | Verhältnis | schneller | je Saat | Grenze | Ergebnis |
|---|---|--:|--:|---|---|---|
| 1 Attention | C / A | 1,047 | 4/12 | 1,106 / 0,990 | ≤ 1,051 | Attention fällt weg |
| 2 Verlauf | D / C | 1,023 | 8/12 | 0,957 / 1,093 | ≤ 0,949 und ≥ 7/12 | Verlauf fällt weg |
| Kontrolle | B / A | 1,036 | 5/12 | 1,045 / 1,027 | – | nur berichtet |

- **Gewählte Bauform: C (ohne Attention, ohne Verlauf).**
- Nach der Regel „bei Gleichstand gewinnt die einfachere Form“ fällt die Attention weg, obwohl C im SGM 4,7 % hinter A
  liegt und nur 4/12 Instanzen schneller ist. Der Grund: Diese Differenz liegt innerhalb der Eichgrenze g.
- C hat die größte Saatenspanne (1,125) der vier Varianten.
- Der Verlauf bringt in der Paper-Regel online keinen Gewinn, weder auf C (D / C 1,023) noch auf A (B / A 1,036).
  Das gilt, obwohl er im Training das Prüfziel verbessert.

## 4. Stufe 3: T3 auf C (gen201–212, 48 Jobs, alle Rückgabe 0)

- T3-Training 21:50–22:07:
  - Runde 1: 0 Epochen + Nachschärfen, 62.064 MILPs, 475 s.
  - Runde 2: 1 Epoche + Nachschärfen, 62.064 MILPs, 469 s.
  - Runde 3: 1 Epoche.

| Modell | Prüfziel Runde 1 | Runde 2 | Runde 3 |
|---|--:|--:|--:|
| C1T3 | 0,0957 | 0,0221 | 0,0179 |
| C2T3 | 0,0592 | 0,1159 | 0,1315 |
| C3T3 | 0,0547 | 0,1054 | 0,0962 |

- Online: mit T3 / ohne T3 = **0,986**, schneller **6/12**, je Saat 0,956 / 1,018. Die Grenze verlangt ≤ 0,949 und
  ≥ 7/12, also **fällt T3 weg**.
- C1T3 verliert im T3-Training an Prüfziel (0,096 → 0,018); C2T3 und C3T3 gewinnen.

## 5. Schlusslauf (gen301–324, C Saaten 1–3 gegen RLS und Lbb, 120 Jobs, alle Rückgabe 0)

### Paper-Regel (Hauptmaß, nichts zensiert)

| U-B (C) | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|
| Saat 1 | 662 | 0,766 | 22/24 | 0,000 | 0,891 | 16/24 | 0,010 |
| Saat 2 | 647 | 0,749 | 23/24 | 0,000 | 0,872 | 19/24 | 0,000 |
| Saat 3 | 673 | 0,778 | 21/24 | 0,000 | 0,906 | 17/24 | 0,021 |
| Mittel | 660 | 0,764 | 22/24 | 0,000 | 0,889 | 19/24 | 0,001 |
| RLS | 864 | | | | 1,164 | | |
| Lbb | 743 | | | | | | |

- Gegen RLS: Die schlechteste Saat ist Saat 3 mit 0,778 (21/24, p 0,000). **Sie liegt vorn, signifikant.**
- Gegen Lbb: Die schlechteste Saat ist Saat 3 mit 0,906 (17/24, p 0,021). **Sie liegt vorn, signifikant.**

### Orakel (Nachmessung; 9 Paare zensiert, siehe Abschnitt 7)

| U-B (C) | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|
| Saat 1 | 487 | 0,744 | 21/24 | 0,000 | 0,687 | 23/24 | 0,000 |
| Saat 2 | 584 | 0,892 | 18/24 | 0,039 | 0,824 | 19/24 | 0,001 |
| Saat 3 | 579 | 0,885 | 17/24 | 0,042 | 0,818 | 20/24 | 0,001 |
| Mittel | 548 | 0,838 | 18/24 | 0,034 | 0,774 | 22/24 | 0,000 |
| RLS | 654 | | | | 0,923 | | |
| Lbb | 708 | | | | | | |

- Gegen RLS: Die schlechteste Saat ist Saat 2 mit 0,892 (18/24, p 0,039). Sie liegt vorn, signifikant.
- Gegen Lbb: Die schlechteste Saat ist Saat 2 mit 0,824 (19/24, p 0,001). Sie liegt vorn, signifikant.
- 2./1. (Nachmessung zu erster Messung, SGM) aus `ERGEBNIS_ORAKEL.md`: UB_C1 0,947, UB_C2 0,967, UB_C3 0,960,
  RLS 0,947, Lbb 0,924.
- Orakel / Paper: UB_C1 0,740, UB_C2 0,903, UB_C3 0,863, RLS 0,760, Lbb 0,955.

## 6. Last (`lastprobe.jsonl`, Sekunden der Lastprobe, Median / größter Wert)

| Lauf | Proben | Median | größter Wert |
|---|--:|--:|--:|
| `<O8>` Stufe 1+2 | 22 | 2,16 | 3,10 |
| `<O3>` Stufe 3 | 13 | 1,95 | 2,12 |
| `<O9>` Schlusslauf | 27 | 1,96 | 3,28 |
| `<OR>` Orakel | 49 | 2,02 | 2,30 |

## 7. Abweichungen

1. **Orakel: 9 Paare ohne Orakel-Stand.** Betroffen sind UB_C1 gen309; UB_C2 und UB_C3 je gen302, gen303, gen309;
   Lbb gen302, gen303. RLS ist nicht betroffen.
   - Bei diesen Paaren hat kein Kandidat seine erste Messung innerhalb der Kappe gelöst, auch der Paper-Stand nicht.
     Die Anfangskappe ist 1,5 × der übernommene Wert aus `<O9>`.
   - Das B&C lief auf diesen Instanzen im Orakel-Lauf mindestens 1,9- bis 3,4-mal so lang wie im Schlusslauf. Ein
     Beispiel: Lbb gen302 am Paper-Stand brauchte in `<O9>` 570 s und war im Orakel-Lauf nach 1.055 s nicht gelöst.
     Die Zahlen für alle Paare stehen in `STAND_BAUFORM.md`, Block 6.
   - Die Lastprobe zeigt dabei keinen höheren Wert als im Schlusslauf.
   - `ergebnisse` setzt solche Paare auf 7.200 s (zensiert). Damit sind die Orakel-SGM von UB_C2, UB_C3 (je 3 Paare),
     Lbb (2) und UB_C1 (1) nach oben verzerrt; RLS nicht.
   - Nicht korrigiert, weil Kappe und `FRISCH_ABSTAND` Grenzen sind.
   - Die Paper-Regel ist davon nicht berührt.
   - Die Prüfung „Nachmessung nicht gelöst“ meldet 9. Sie zählt diese Paare mit, obwohl bei ihnen keine Nachmessung
     gerechnet wurde.
2. **Dauer:** Training (8 Runden à 13–14 min statt 6–7 min) und Orakel (4 h 06 min statt 1,5–2,5 h) liefen länger als
   geschätzt. Gesamt 17.12. 18:19 bis 18.12. 05:34.
3. **Korrekturen an Paketdateien:** keine. Beim ersten Start von `koepfe` hat mein Startskript den Befehl falsch
   quotiert. Es öffnete sich nur eine Python-Konsole; nach etwa 30 s beendet und richtig gestartet.
4. `cuts.npz` von `<O9>` sind alle 120 committet (zusammen 29 MB, unter 300 MB).
