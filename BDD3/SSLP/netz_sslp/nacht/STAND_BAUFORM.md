# Stand Bauform-Lauf U-B (WS08)

Auftrag `netz_sslp/AUFTRAG_BAUFORM.md`, Plan `netz_sslp/PLAN_BAUFORM.md`, Paket 3ef59cd.

## Block 0: Stand prüfen

- Beginn 17.12.2026 18:19, Ende 18:20. **Bestanden.**
- Keine python.exe lief.
- T-Lauf `20261216-005905_T`: punkte.npz, sk.npy, zeitprobe.json, runden.jsonl vorhanden, cache 12 Dateien.
- `netz13/20261213-150129_netz13/daten.npz` vorhanden; `nlrb_daten/20261210-120044`: zustaende.npz für gen101–112 (12).
- Nachtlauf 2: `modelle/szen_8_s3.npz`, `modelle/szen_12_s3.npz`, `online/U-B.npz` vorhanden;
  O-Lauf `20261217-000211_nacht2_O/reih_zent_b0.05_netz_szen_U-B` 12 Instanzordner, alle mit bnc.jsonl.
- torch 2.8.0+cpu in .venv-torch.
- Korrekturen: keine.

## Block 1: Training

- Beginn 18:20, Ende 20:01. **Bestanden.** Laufordner `netz_sslp/nacht/20261217-182012_BF` (`<L>`).
- vorbereiten: Cache und Punkte aus `20261216-005905_T`, `daten_h` F (22797, 50, 35).
- Zwilling: 22.797 Zustände, Grenze 1e-4, größte Abweichung d_prev 4,8e-7, c_runde 8,8e-8, e7 1,5e-8, h 4,8e-7
  → `"ok": true`.
- koepfe (`--prozesse 60 --threads 2`) 18:21–19:56, Rückgabe 0: 8 Runden (Runde 1–6 je etwa 13–14 min, 24 Trainings;
  Runde 7: 14, Runde 8: 4 Trainings). Alle 12 Köpfe Abbruch „plateau“, R* 6–8.
- modelle: alle 12 Köpfe T1, T2, T3 erfüllt, T7 numpy = torch ≤ 2,0e-6 (n 913); **kein Rückfall**, alle Endmodelle
  aus Durchgang 2. Keine verfehlten Schranken. Prüfziel Runde R* (Durchgang 1, PRUEF4):
  A −0,173 / −0,269 / −0,216; B −0,177 / −0,100 / −0,086; C −0,161 / −0,230 / −0,216; D −0,140 / −0,106 / −0,151
  (Saaten 1 / 2 / 3). `online/modelle.json` 9 Arme (A–D Saaten 1, 2 und A_alt).
- Rauchtest O `gesamtzeit/laeufe/20261217-195624_bauform_O_rauch` (gen201, Wirt 120 s, B&C 120 s): 9/9 Rückgabe 0,
  jeder Ordner hat `bnc.jsonl` mit `paper`.
- Nicht committet: `<L>/punkte.npz`, `<L>/sk.npy`, `<L>/daten_h/`, `<L>/cache/`.
- Korrekturen: keine. (Mein erster Start von koepfe öffnete wegen eines Quotierungsfehlers im Startskript nur eine
  Python-Konsole; nach etwa 30 s beendet und richtig gestartet. Kein Eingriff in Paketdateien.)

## Block 2: Stufe 8 online gen201–212

- Beginn 20:01, Ende 21:49 (allein, eigenes Fenster). **Bestanden.** Lauf `gesamtzeit/laeufe/20261217-200127_bauform_O`
  (`<O8>`), Befehl aus `<L>/online/befehl.txt` mit `.venv-g10`.
- 9 Arme × 12 Instanzen = 108 Jobs, alle Rückgabe 0 (`meta.json`, „rueckgaben“); `cuts.npz` und `bnc_fertig` in allen
  108 Arm-/Instanzordnern.
- `cuts.npz` nicht committet (bleiben liegen). Korrekturen: keine.

## Block 3: Entscheid Stufe 1+2

- Beginn 21:51, Ende 21:52. `bauform bericht <O8>` Rückgabe 0 → `<O8>/ERGEBNIS_BAUFORM.md`, `<O8>/ergebnis_bauform.json`.
  Rückgaben ≠ 0: 0 von 108, zensiert 0.
- **Eichung:** A_alt jetzt 535 s, in Nachtlauf 2 564 s → 0,949, **r = 5,1 %**, **g = max(3 %, r) = 5,1 %**.
- SGM (Paper-Regel, Shift 10 s): A 535 s, B 554 s, C 560 s, D 573 s, A_alt 535 s.
- **Schritt 1 Attention:** C / A = 1,047 ≤ 1,051, schneller 4/12 (je Saat 1,106 / 0,990) → **Attention fällt weg**, Sieger C.
- **Schritt 2 Verlauf** auf C: D / C = 1,023 (Grenze ≤ 0,949 und ≥ 7/12), schneller 8/12 (je Saat 0,957 / 1,093)
  → **Verlauf fällt weg**.
- Kontrolle B / A = 1,036, schneller 5/12 (nur berichtet).
- **Gewählte Bauform: C (ohne Attention, ohne Verlauf).**
- Korrekturen: keine.

## Block 4: Stufe 3, T3 auf dem Sieger C

- Beginn 21:50, Ende 23:09. **Bestanden.**
- `bauform t3 <O8> --prozesse 60 --threads 4` 21:50–22:07, Rückgabe 0: Runde 1 (0 Epochen + Nachschärfen aller
  Lernzustände, 62.064 MILPs, 475 s), Runde 2 (1 Epoche + Nachschärfen, 62.064 MILPs, 469 s), Runde 3 (1 Epoche).
  Prüfziel je Runde: C1T3 0,0957 → 0,0221 → 0,0179; C2T3 0,0592 → 0,1159 → 0,1315; C3T3 0,0547 → 0,1054 → 0,0962.
  `<L>/online/modelle_t3.json` 4 Arme (UB_C1, UB_C1T3, UB_C2, UB_C2T3).
- Online `gesamtzeit/laeufe/20261217-220745_bauform_T3` (`<O3>`, allein, eigenes Fenster) 22:07–23:08: 48/48 Rückgabe 0,
  `cuts.npz` und `bnc_fertig` in allen 48 Ordnern.
- `bericht_t3`: mit T3 / ohne T3 = **0,986**, schneller **6/12** (je Saat 0,956 / 1,018), Grenze ≤ 0,949 und ≥ 7/12
  → **T3 fällt weg** (kürzeres Training bleibt).
- `schluss`: Arme des Schlusslaufs **UB_C1, UB_C2, UB_C3** (C ohne T3, Saaten 1–3) + RLS (cl) + Lbb (lg);
  `<L>/online/modelle_schluss.json`, `<L>/online/befehl_schluss.txt`.
- Korrekturen: keine.

## Block 5: Schlusslauf online gen301–324

- Beginn 17.12. 23:09, Ende 18.12. 01:22 (allein, eigenes Fenster). **Bestanden.** Lauf
  `gesamtzeit/laeufe/20261217-230904_schluss_O` (`<O9>`), Befehl aus `<L>/online/befehl_schluss.txt` mit `.venv-g10`.
- Arme UB_C1, UB_C2, UB_C3, cl (RLS), lg (Lbb) × 24 Instanzen = 120 Jobs, alle Rückgabe 0; `cuts.npz` und `bnc_fertig`
  in allen 120 Ordnern.
- `cuts.npz` nicht committet (bleiben für Block 6 und 7). Korrekturen: keine.

## Block 6: Orakel frisch

- Beginn 01:22, Ende 05:28 (allein, eigenes Fenster; länger als geschätzt). Lauf
  `gesamtzeit/laeufe/20261218-012238_schluss_orakel` (`<OR>`), `--frisch --pool 60`. 6.618 Phasenenden offen vor Kappung.
- **Prüfungen** (`<OR>/ERGEBNIS_ORAKEL.md`):
  - Rückgaben ≠ 0: **0** von 2.101 ✓;
  - Nachmessung fehlt: **0** ✓;
  - Nachmessung nicht gelöst: **9** → laut Auftrag zu nennen (kein Halt).
- **Die 9 Paare:** UB_C1 gen309; UB_C2 gen302, gen303, gen309; UB_C3 gen302, gen303, gen309; Lbb gen302, gen303.
  RLS hat keins.
  - Bei ihnen wurde **kein** Kandidat in der ersten Messung gelöst (alle B&C mit Status 9, Zeitlimit), auch der
    Paper-Stand nicht. Darum gibt es keinen Orakel-Stand und keine Nachmessung; `ergebnisse` setzt T1 = T2 = Kappe 7.200 s
    (zensiert).
  - Ursache: Die Anfangskappe (1,5 × übernommener Wert aus `<O9>`) war zu knapp, weil das B&C im Orakel-Lauf auf diesen
    schweren Instanzen deutlich langsamer lief als im Schlusslauf. Paper-Stand, B&C in `<O9>` → Limit im Orakel-Lauf
    (nicht gelöst): UB_C1 gen309 230 → 733 s; UB_C2 gen302 207 → 585, gen303 214 → 590, gen309 321 → 813;
    UB_C3 gen302 333 → 786, gen303 216 → 635, gen309 215 → 719; Lbb gen302 570 → 1.055, gen303 261 → 653 s.
    Also mindestens 1,9–3,4-mal so lang.
  - Nicht korrigiert: Kappe und `FRISCH_ABSTAND` sind Grenzen, ihre Änderung ist laut Auftrag nicht erlaubt.
  - Folge: Die Orakel-SGM von UB_C2, UB_C3 (je 3 Instanzen) und Lbb (2) und UB_C1 (1) sind durch zensierte 7.200 s
    nach oben verzerrt. Die Paper-Regel (Hauptmaß) ist davon nicht betroffen.
- Orakel (Nachmessung, SGM): UB_C1 487 s, UB_C3 579, UB_C2 584, RLS 654, Lbb 708.
- Korrekturen: keine.

## Block 7: Schlussbericht

- Beginn 05:29, Ende 05:40. `bauform schluss_bericht <O9> --orakel <OR>` Rückgabe 0 → `<O9>/ERGEBNIS_SCHLUSS.md`,
  `<O9>/ergebnis_schluss.json`.
- Paper-Regel (Mittel der Saaten): U-B (C) / RLS 0,764 (22/24, p 0,000), / Lbb 0,889 (19/24, p 0,001); schlechteste
  Saat Saat 3 vorn gegen beide (0,778; 0,906), signifikant.
- Orakel (Nachmessung, 9 Paare zensiert, siehe Block 6): / RLS 0,838, / Lbb 0,774; schlechteste Saat Saat 2 vorn gegen
  beide (0,892; 0,824), signifikant.
- `netz_sslp/nacht/BERICHT_BAUFORM.md` geschrieben.
- Alle 120 `cuts.npz` von `<O9>` mit `git add -f` committet (29 MB).
- Korrekturen: keine. **Paket abgeschlossen.**
