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
- **Nutzerentscheid 15.12., 22:08:** „Ja, O starten“ (Abweichung λ* 0,999 hingenommen).

## Block O: Online gen12 (`gesamtzeit/laeufe/20261215-220906_nacht_O`)

- `o_vorbereiten`: Arme Netz 2 überwacht (`szen_ohne_e3_F{f}`), SU-A, U-C (`nacht/20261215-205058_T/modelle/*_szen_F{f}`),
  Lbb. Modellformat der Sieger gegen Netz 2 geprüft (gleiche Schlüssel und Formen).
- Beginn 22:09:06, allein, eigenes Fenster, 4 Arme × 12 Instanzen, `--pool-wirt 48`.

## Wiedereinstieg (Paket 67261af, 22:53)

- Auftrag ergänzt: S1 gilt; Prüfung neu „λ* am Anker ≥ 0,995“; M + T neu in neuem Ordner, dann Q, O neu, S2, Bericht.
- `20261215-205058_T` = **Vorlauf alte Fassung** (Zahlen oben), bleibt stehen. Altes O
  `20261215-220906_nacht_O` (SU-A, U-C der alten Fassung) = **Vorlauf alte Fassung**, bleibt stehen.
- Um 22:53 lief das alte O noch (14/48 Wirtsläufe fertig). **Nutzerentscheid 22:55:** altes O zu Ende rechnen lassen,
  dann M + T neu (O muss allein laufen). Bei Zeitnot gilt die Reihenfolge des Weglassens: T4, dann T3, dann Q2.
- **Nutzerentscheid 22:58:** keine harte Zeitgrenze, Ende gegen 8:30 oder 9 Uhr ist in Ordnung. T4, T3 und Q2 werden
  deshalb nicht wegen der Verschiebung durch das alte O weggelassen.
- Neue Werkzeuge (`nacht_t`, `nacht_q`, `hoehe`, `switch_lernen`, `hoehe_torch`, `nacht_q_torch`) kompilieren.

### Altes O, Ergebnis (Vorlauf alte Fassung, nur beschreibend)

- Ende 00:57:43, 48/48 Rückgaben 0. `o_bericht` → `REGEL_O.md`, `regel_o.json`.
- SGM (KP 0,5 %, Shift 10 s, Kappe 7200 s): Netz 2 überwacht 489 s; **SU-A 798 s (1,618, 7/12 schneller, trägt online:
  nein)**; **U-C 1134 s (2,291, 5/12, nein)**; Lbb 567 s (1,155, 4/12).
- SU-A an der Kappe 7200 s auf gen103, gen105, gen106; U-C auf gen103, gen104, gen105, gen106. Auf den übrigen
  Instanzen sind beide oft schneller als Netz 2 (z. B. gen112 344 / 430 gegen 607 s).
- Zählt nicht für Regel O (alte Fassung); O neu folgt nach M + T neu.

## M und T neu (`netz_sslp/nacht/20261216-005905_T`)

- `vorbereiten`: 22797 Zustände, gültig je Punkt [0,907, 0,496, 0,883] (wie erwartet). `zeitprobe`: Mittel 0,96 s.
- `sstrich` ab 01:00, eigenes Fenster.
- `sstrich` fertig 01:04: S′ ersetzt 19016 von 22797 Labels.
- 01:05: Q1 (`--prozesse 16`) und `runden` (6 Runden, `--prozesse 44 --threads 3`) parallel gestartet, je eigenes Fenster.
- Q1 fertig 01:08: 22797 Zustände, 800567 MILPs in 127 s, bewertet (`q1.npz`). `nacht_q bericht` folgt nach `bewerten`.
- `runden` fertig 01:49 (6 Runden, je 36 Trainings, Runden 1–5 je 32868 MILPs mit 913 Nachschärfen je Training, Runde 6 nur
  Training). `bewerten` 01:55 (666 Zustände × 23 Arme), `bericht` → `ERGEBNIS.md`, `entscheid.json`.
- **Regel M:** kein Maß mit ρ ≤ −0,7; bestes G_rel ρ −0,20 (Gesamtzeit ohne Vorschlag) → **Leitmaß Ersatz** (Mittel aus
  h Anker und G/G(λ*)). Zur Wirtszeit: h_ŷnext −0,53, G_rel −0,47, soft-min −0,45.
- **τ-Wahl je Faltung (F0/F1/F2):** SU B20/B20/B20, U B05/B20/B05, SPU B20/B05/B20.
- **Regel T (Leitmaß spät, Netz 2 überwacht −0,812):** SU = **SU-A** −0,326 (+59,9 %, 3/3, trägt offline: ja);
  U = **U-B** −0,325 (+59,9 %, 3/3, ja); SPU = **SPU-B** −0,432 (+46,7 %, 3/3, ja). Beste Ebene U.
- Zusätze: S′ allein gegen Netz 2 überwacht −1,104 gegen −0,812 (−36,0 %, 0/3, trägt nicht). T6, 4a, T4, T3 folgen.
- **Prüfungen:** Bezugsarme (szen_ohne_e3, k37, gnn, kern, lam_stern, sigma0.1, sigma0.3, sstrich), 12 Zellen und
  SU-B, U-B, SPU-B vorhanden; λ* am Anker 0,999 / 0,998 (≥ 0,995: ja); keine Spalte durchgehend `nan`: ja.

### Q

- `nacht_q bericht` → `ERGEBNIS_Q.md`, `regel_q.json`: Leitmaß spät Kern-Ridge (kern_q1) −0,813, Δ_j exakt
  (kern_delta_q1) −0,769 → **+5,4 %** (Schwelle +5 %) → **Regel Q: Q2 läuft**. Q2 ab 01:57, eigenes Fenster, 16 Prozesse.
- Q2 fertig 01:59, `bericht` erneut. **Q̂-Fehler** (20 % zurückgehaltene exakte Q1-Paare je Instanz): Q_s mittlerer
  relativer Fehler 8,58 %, Korrelation 0,819; Δ_j Korrelation 0,802, Vorzeichen richtig 99,1 %, Fehler / Streuung 2,89.
- **Q2-Arme (Leitmaß spät):** kern_alle −0,813; kern_qhat_delta −0,810 (+0,4 %); kern_qhat_grad −0,782 (+3,8 %);
  grad −1,461 (−79,7 %). Δ_j über Q̂ bringt fast nichts, das exakte Δ_j (Q1) +5,4 %.
- 01:59: `zusatz` (T6, 4a, T4, T3; 6 Runden, 56 Prozesse, 3 Threads) gestartet, eigenes Fenster.

### Zusätze (`zusatz`, 01:59–02:55) und erneute Bewertung

- `zusatz.jsonl`: 6 Runden, 16 Trainings, Runden 1–5 je 24000 MILPs. `t3.jsonl`: 3 Runden, Runden 1–2 je 69848 MILPs.
  `bewerten` erneut 666 Zustände × 32 Arme, `bericht` erneut. Prüfungen weiter erfüllt (λ* 0,999 / 0,998, kein `nan`).
- Regel M, τ-Wahl und Regel T unverändert (SU-A, U-B, SPU-B).

| Frage | Vergleich | Leitmaß spät | Bezug | relativ | Faltungen besser | Schwelle | Ergebnis |
|---|---|--:|--:|--:|--:|--:|---|
| S′ (überwacht) | sstrich gegen Netz 2 überwacht | −1,104 | −0,812 | −36,0 % | 0/3 | 10 % | trägt nicht |
| T3 Ersatzmodell gegen MILP (SU) | SU-Am gegen SU-A | −0,330 | −0,326 | −1,3 % | 2/3 | 5 % | trägt nicht |
| T3 Ersatzmodell gegen MILP (U) | U-Bm gegen U-B | −0,295 | −0,325 | +9,2 % | 2/3 | 5 % | offen |
| Typ 4a Verlauf als Eingabe | U-Bh gegen U-B (T5/GRU ab +3 %) | −0,295 | −0,325 | +9,4 % | 2/3 | 3 % | offen |
| T4 GNN unter Siegerziel (nur F0) | SU-A_gnn gegen SU-A | −0,164 | −0,111 | −47,1 % | 0/1 | 10 % | trägt nicht |

- **T6** (5 Saaten SU-A): Streuung ↔ Höhenverlust ρ = −0,35 (618 Zustände), **nicht kalibriert** (Schwelle ρ ≥ 0,3).
  Gating h Anker −0,013 → −0,261; Ensemble-Mittel h Anker −0,016. MC-Dropout entfällt (Netz 2 ohne Dropout).
- Typ 4a über +3 %: T5/GRU wäre ausgelöst, ist aber nicht in diesem Paket (nichts gestartet).
- Korrekturen M+T und Q: keine.
- Nicht committet (über 100 MB, GitHub-Grenze; bleiben auf der WS08, nichts gelöscht): `daten_h/daten.npz` (181 MB), `sstrich/daten.npz` (164 MB). Beide werden von `zusatz` bzw. `sstrich` neu erzeugt.

## Block O neu (`gesamtzeit/laeufe/20261216-030156_nacht_O`)

- `o_vorbereiten`: Sieger aus `entscheid.json` nach `20261216-005905_T/online` kopiert (SU-A, U-B, SPU-B je F0–F2).
  Arme: Netz 2 überwacht, SU-A, U-B, SPU-B, Lbb; 5 × 12 Wirtsläufe, `--pool-wirt 48`.
- Beginn 03:01:56, allein, eigenes Fenster.
- Ende 06:00:29, 60/60 Rückgaben 0. `o_bericht` → `REGEL_O.md`, `regel_o.json`.

| Arm | SGM (s) | / Netz 2 überwacht | schneller als Netz 2 | trägt online |
|---|--:|--:|--:|---|
| Netz 2 überwacht | 405 | 1,000 | – | – |
| SU-A | 724 | 1,767 | 8/12 | nein |
| U-B | 874 | 2,128 | 4/12 | nein |
| SPU-B | 672 | 1,641 | 5/12 | nein |
| Lbb | 468 | 1,150 | 3/12 | – |

- **Regel O: kein Sieger trägt online** (Schwelle ≤ 0,90 und ≥ 7/12). SU-A ist zwar auf 8/12 schneller, fällt aber auf
  gen103–gen106 an die Kappe 7200 s (Netz 2 dort 794 / 319 / 3201 / 502 s). U-B an der Kappe auf gen104, gen105, gen107;
  SPU-B auf gen103, gen105. Auf den leichten Instanzen (gen108, gen110–gen112) sind alle drei schneller als Netz 2.
- Wie im alten O: Offline-Gewinn (+47 bis +60 % im Leitmaß) überträgt sich nicht auf die Gesamtzeit; Regel M fand kein
  Maß mit ρ ≤ −0,7. `cuts.npz` bleiben stehen (für S2).

## Block S2: Switch-Eingaben

- Dichte Stände der Netz-Arme aus O neu (Netz 2, SU-A, U-B, SPU-B), `--pool 48`, allein, ab 06:02:03 →
  `gesamtzeit/laeufe/20261216-060203_s1_O`.
- **Nicht im Paket:** Ensemble-Streuung als Switch-Eingabe (Zustände der Online-Aufrufe nicht gespeichert), Lücke über Q̂
  als Switch-Eingabe (Q̂ nur offline je Instanz), „Höhe auf |S| = 200“ (keine Zustandsdaten für |S| = 200; bräuchte einen
  eigenen Datenlauf).
- Dichte Stände fertig 07:02:26, 245/245 Rückgaben 0, B&C gegen z* größte Abweichung 2,0e-8 (189 Stände).
  Bester Stand / KP 0,5 % je Arm: Netz 2 0,760 (308 gegen 405 s), SU-A 0,376 (273 gegen 724 s), U-B 0,299 (261 gegen
  874 s), SPU-B 0,427 (287 gegen 672 s). Beste feste Regel: Netz 2 KP 0,35 % (0,931), SU-A KP 0,25 % (0,511, 370 s),
  U-B KP 0,25 % (0,488, 427 s), SPU-B KP 0,25 % (0,716, 481 s). **Der Wechselpunkt verschiebt sich mit dem λ-Kopf nach
  vorn**: mit KP 0,25 % ist SU-A (370 s) knapp schneller als Netz 2 mit seiner besten festen Regel (377 s).
- `switch_lernen` (07:03) → `netz_sslp/nacht/S2_20261216-070306/ERGEBNIS.md`: 13603 Aufrufe, 877 „wechseln“.
  gen: logit 1,825, Baum 1,367, beste feste 0,951, Orakel 0,777. s200: logit 1,000, Baum 1,061, Orakel 0,772.
  Gelernte Regeln schlagen KP 0,5 % nur in „beide“ mit dem Baum (0,930), nie die beste feste Regel.
- **Befund, angehalten:** `switch_lernen.py` bildet die Gruppe als `<lauf>/<instanz>` ohne Arm (Zeile 86). Bei
  `s1_O` mit 4 Armen überschreiben sich je Instanz `t_ref`, bester Stand und feste Regeln; es bleibt der letzte Arm
  (SPU-B: Tabelle s1_O zeigt genau dessen 672 / 287 s), die Aufrufe aller 4 Arme werden aber gegen diese Bezüge gewertet.
  Zahlen `s1_O` und „beide“ in `S2_…/ERGEBNIS.md` darum nicht belastbar (gen und s200 nicht betroffen, je 1 Arm).
  Behebung (Gruppe mit Arm) wäre eine Logikänderung, keine erlaubte Selbstkorrektur → angehalten vor `BERICHT.md`.
- **Nutzerentscheid 16.12.:** „Beheben, neu, Bericht“. Korrektur in `KORREKTUREN.md` (S2, Korrektur 1).
- `switch_lernen` neu (09:59) → `netz_sslp/nacht/S2_20261216-095933/ERGEBNIS.md` (ersetzt `S2_20261216-070306`):

| Teil | KP 0,5 % | beste feste Regel | logit LOIO | Baum LOIO | bester Stand |
|---|--:|--:|--:|--:|--:|
| gen (12) | 360 s | 0,951 (KP 0,35 %) | 1,825 | 1,367 | 0,777 |
| s200 (10) | 1952 s | 1,000 (KP 0,5 %) | 1,000 | 1,061 | 0,772 |
| s1_O (12 × 4 Arme) | 645 s | 0,639 (KP 0,25 %) | 1,433 | 1,141 | 0,437 |
| beide (34 Inst., 70 Inst. × Arm) | 685 s | 0,737 (KP 0,25 %) | 1,351 | 0,962 | 0,524 |

- Gelernte Regeln (logit, Baum) schlagen nirgends die beste feste Regel; der Baum über alles liegt knapp unter KP 0,5 %
  (0,962). Prüfung: s1_O-Bezug 645 s = geometrisches Mittel der Arm-SGM (405, 724, 874, 672); gen, s200 wie zuvor.

## Bericht

- `netz_sslp/nacht/BERICHT.md` geschrieben (nur berichtet, nicht neu gerechnet). Nachtlauf abgeschlossen.
