# Nachtlauf WS08: Stand

Auftrag `netz_sslp/AUFTRAG_NACHT.md`, Plan `netz_sslp/NACHTLAUF_PLAN.md`, Paket 122a868.

## Block 0: Stand prüfen

- Beginn 2026-12-15 19:39, Ende 19:41.
- Keine Python-Prozesse liefen vorher.
- `cuts_ok`: `20261214-133813_s200_netz2` 12/12, `20261213-184607_freigabe_netz13` 12/12.
- `nlrb_daten/20261210-120044/gen1*/zustaende.npz`: 12; `nlrb_labels/20261210-190747`: vorhanden;
  `analyse_funktion/ystern/*.npz`: 12; `netz13/20261213-150129_netz13/modelle/szen_ohne_e3_F0.npz`: vorhanden.
- Ergebnis: bestanden, S1 für beide Quellen. Korrekturen: keine.

## Block S1: Gewinn des Switch und Labels

### S1a, gen12 (`gesamtzeit/laeufe/20261215-193928_s1_gen`)

- Beginn 19:39:28, Ende 19:49:57 (10,5 min), allein auf der WS08.
- 39 gerechnete Stände (plus übernommene der Quelle), Rückgaben 39/39 mit 0; „Lauf fertig“.
- B&C-Optimum gegen z*: größte relative Abweichung 5,2e-16 über 34 Stände (≤ 1e-6). `labels.json` vorhanden.
- **Gewinn des besten Standes:** SGM 280 s gegen KP 0,5 % 360 s, Verhältnis **0,777**. Ohne besseren Stand:
  gen109, gen112; gen110 bester Stand nicht unter T_ref (1,000). Größter Gewinn gen105 (0,315).
- **Beste feste Regel:** KP 0,35 % (SGM 342 s, 0,951, 12/12 gelöst). KP 1 % und 1,5 % 0,972, KP 0,25 % 0,989.
  Alle Lückenregeln 3,0–4,2× (nur 6–7/12 im Limit gelöst, ungelöst = 7.200 s).
- Prüfungen bestanden.

### S1b, |S| = 200 (`gesamtzeit/laeufe/20261215-195015_s1_s200`)

- Beginn 19:50:15, Ende 20:50:22 (60 min), allein auf der WS08, eigenes Fenster.
- 31 gerechnete Stände, Rückgaben 31/31 mit 0; Lauf fertig (`meta.json` mit Ende, `ERGEBNIS.md` geschrieben).
- B&C-Optimum gegen z*: größte relative Abweichung 6,1e-9 über 22 Stände (≤ 1e-6). `labels.json` vorhanden.
- **Gewinn des besten Standes:** SGM 1.844 s gegen KP 0,5 % 2.288 s, Verhältnis **0,806**. Ohne besseren Stand:
  sslp1_40_50 und sslp2_40_50 (kein Stand gelöst), sslp1_50_40 (1,000). Beste Stände meist bei Lücke 1,25–1,5 %;
  sslp2_30_70 (Bezug ungelöst, 7.200 s) wird bei L1,25 in 4.508 s gelöst (0,626).
- **Beste feste Regel:** KP 0,5 % selbst (1,000, 10/12), gleichauf Lücke ≤ 0,25 % (1,000); KP 0,35 % 1,001,
  KP 0,25 % 1,020. Alle anderen Regeln 1,04–1,55.
- Prüfungen bestanden. Ende Block S1 20:51, Korrekturen: keine.

## Blöcke M und T (`netz_sslp/nacht/20261215-205058_T`)

- Beginn 20:50:58. Block Q entfällt laut Auftrag.
- Datenbau: „22797 Zustände, gültig je Punkt [0.907, 0.496, 0.883]“ (wie erwartet), 3 s.
- Zeitprobe: 132 MILPs am Label, Median je m 20: 0,68 s, 30: 1,04 s, 40: 0,85 s, 50: 1,08 s; Mittel 0,97 s.
- Runden: 20:51–21:19 im eigenen Fenster, 6 Runden × 18 Trainings, Rückgaben 0. Nachschärfen 1.500 je Training
  und Runde (Obergrenze der Regel), je Runde 27.000 MILPs in 206–222 s (Median 0,35–0,38 s); neue Cache-Zeilen
  52.461 / 53.761 / 42.056 / 38.752 / 33.491 (Runde 6 ohne Nachschärfen); torch 89–101 s je Runde.
- Bewertung: 21:19–21:22 (666 Zustände × 13 Arme, 94 s), Bericht; T6 Ensemble 21:23–21:27 (SU-A, 4 weitere Saaten
  × 3 Faltungen, je 12 Epochen), zweite Bewertung (14 Arme, 99 s) und Bericht bis 21:29. Rückgaben alle 0.
- **Regel M:** kein Maß mit ρ ≤ −0,7. Bestes Maß G_rel mit ρ = −0,20 zur Gesamtzeit ohne Vorschlag (h_ŷnext −0,18,
  Treffer 1 % −0,19, h Anker −0,02). Leitmaß = Ersatz (mittlerer Wert aus h Anker und G/G(λ*)): **kein Maß sagt
  voraus**. Zur Wirtszeit ohne Vorschlag deutlicher: h_ŷnext −0,53, G_rel −0,47, soft-min −0,45.
- **Regel T:** Sieger SU = **SU-A** (Leitmaß spät −0,374 gegen Netz 2 überwacht −0,814, +54,0 %, 3/3 Faltungen,
  trägt offline: ja); Sieger U = **U-C** (−0,315, +61,3 %, 3/3, trägt offline: ja).
- **T6:** Streuung ↔ Höhenverlust ρ = −0,30 (618 Zustände), nicht kalibriert (Schwelle ρ ≥ 0,3; Vorzeichen
  umgekehrt: größere Streuung, kleinerer Verlust). Gating verschlechtert h Anker −0,057 → −0,276. Ensemble-Mittel
  h Anker −0,035 (SU-A −0,057).
- **Prüfungen:** alle Arme in `ERGEBNIS.md` (7 Bezug, 6 Zellen, ensemble), keine Spalte durchgehend `nan`: ja.
  **λ* am Anker h = 1,000: formal nicht erfüllt**, Tabelle 0,999 (alle) / 0,998 (spät). Nachgerechnet: 618 gültige
  Zustände, Median 1; 601 innerhalb 1e-4, 611 innerhalb 1e-3; darunter 3 Zustände mit kleinem Nenner h* (0,04 / 0,25 /
  0,08, absolute Abweichung ≤ 0,05) mit 0,75 / 0,82 / 0,92; Maximum 1,029 (auf 1 geklemmt). Sieht nach MILP-Toleranz
  an kleinen Nennern aus, nicht nach falscher Zuordnung.
- Korrekturen: keine. **Angehalten vor Block O** (Regel „Prüfung scheitert → anhalten und melden“), 21:31.
