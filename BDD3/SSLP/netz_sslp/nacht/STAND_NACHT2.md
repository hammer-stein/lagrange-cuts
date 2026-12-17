# Nachtlauf 2 WS08: Stand

Auftrag `netz_sslp/AUFTRAG_NACHT2.md` (Paket f274573, gepullt 16.12.), Plan `netz_sslp/PLAN_NACHT2.md`. Korrekturen in
`KORREKTUREN_NACHT2.md`.

## Block 0: Stand

- `git pull` 355c3cd → f274573. Kein python.exe läuft.
- T-Lauf `nacht/20261216-005905_T`: `punkte.npz`, `sk.npy`, `zeitprobe.json`, `runden.jsonl`, `cache` 12 Dateien.
- `netz13/20261213-150129_netz13`: `daten.npz`, `modelle/szen_ohne_e3_alle.npz`, `modelle/kern_alle.npz`.
- torch 2.8.0+cpu.
- **Bestanden.**

## Block 1: Training (`netz_sslp/nacht/20261216-225824_N2`)

- `vorbereiten` 22:58. `ueberwacht` 22:58–23:12 (14 Prozesse, `--threads 4`), `koepfe` 23:30–23:57 (`--prozesse 56
  --threads 4`), `modelle` 23:57. Block 1 deutlich unter 3 h: **keine Kürzung**, alle 12 Arme.
- **Überwacht** (Prüfmaß PRUEF4, kleiner besser): alle Saaten endeten durch Geduld (33–39 Epochen, Höchstzahl 100,
  kein Neustart mit 200). Gewählt je Netz Saat 3.

| Netz | gewählte Saat | E* | geglättet bei E* | alte Regel (E* 18) | T6 | T5 Spanne | T7 |
|---|--:|--:|--:|--:|--:|--:|--:|
| Netz 2 neu | 3 | 14 | 0,1095 | 0,1156 | 0,944 | 7,3 % | 5,4e-7 |
| Netz 2 ohne Attention | 3 | 12 | 0,1104 | 0,1129 | 0,975 | 4,5 % | 5,3e-7 |

  - **T1 verfehlt in allen 6 Saaten** (E* 8, 9, 14 bzw. 8, 9, 12 < 15; nur berichtet). T2–T4, T7 erfüllt, T5 und T6
    erfüllt.
- **λ-Köpfe** (Prüfziel PRUEF4, größer besser): SU-A R* 8 (Plateau), vor Training −0,292 → Runde 1 0,152 → R* 0,265;
  U-B (U-B05) R* 10 (Plateau), vor Training −2,371 → Runde 1 −0,290 → R* −0,235 (bestes Rundenmittel −0,188 in Runde 8).
  T1–T3, T7 erfüllt (T7 6,0e-7 bzw. 9,9e-7).
- **Rückfälle: keine.** Alle Arme mit den neu trainierten Modellen (`online/modelle.json`).
- **Rauchtest O** (`gesamtzeit/laeufe/20261216-235715_nacht2_O_rauch`, gen201, 120 s, B&C-Limit 120 s, Pool 12),
  23:57–00:01: 12/12 Rückgaben 0; `staende.json` überall mit `paper`, NLrb-Arme zusätzlich `0.25`, Mischformen
  `u0.25k2`, Lbb `ende`. Rauchordner nicht im Repo (bleibt stehen).
- Prüfungen bestanden: `TRAINING.md` vorhanden, jedes Netz hat eine gewählte Saat, alle Saaten ≥ 30 Epochen.
- Korrekturen Block 1: keine. Ende Block 1 00:02.

## Block 2: O online gen201–212 (`gesamtzeit/laeufe/20261217-000211_nacht2_O`)

- Befehl aus `online/befehl.txt` (Stufe 7, 12 Arme × 12 Instanzen, `--pool-wirt 60`, Label `nacht2_O`) mit
  `.venv-g10\Scripts\python.exe`, eigenes Fenster, allein. Beginn 00:02:11.
- Ende 02:19:53 (2 h 18 min). **Prüfungen bestanden:** 144/144 Rückgaben 0 (`meta.json`); `cuts.npz` und `bnc_fertig`
  in allen 144 Arm-/Instanzordnern; Mischformen: `vorschlag.json` mit `umgeschaltet` in allen 4 × 12 Ordnern
  (Übergabe in Phase 3–6, 80–335 s). Keine Datei > 90 MB. Korrekturen Block 2: keine.

## Block 3: Dichte Stände (`gesamtzeit/laeufe/20261217-022203_nacht2_S`)

- Befehl aus `nacht2 befehl_s` (10 NLrb-Arme, Ziele KP {0,1; 0,15; 0,25; 0,35; 0,5} %, paper, u{…}k{1,2,3},
  `--t-ref-ziel paper`, Diagnose L0,75/L1 für Netz 2 neu, ohne Attention, U-B, Misch U-B → N2 1 %, Limit 1.800 s,
  Pool 60, Label `nacht2_S`) mit `.venv-g10\Scripts\python.exe`, eigenes Fenster, allein. Beginn 02:22:03.
- Ende 02:47:07 (25 min, deutlich unter der Schätzung). **Prüfungen bestanden:** 388/388 Rückgaben 0 (`meta.json`);
  z* einig, größte relative Abweichung B&C-Optimum gegen z* 3,3e-8 über 348 Stände. Keine Datei > 90 MB.
- Hinweis (nicht korrigiert, stoppt nichts): Kopf und Spaltenüberschriften von `ERGEBNIS.md` nennen T_ref „KP 0,5 %“,
  gerechnet wurde mit `--t-ref-ziel paper` (Zeile „Paper (C&L)“ = 1,000). Nur Beschriftung in `switch_staende.py`.
- Korrekturen Block 3: keine.

## Block 4: Offene Punkte und Bericht

- `analyse_offen` 02:47–02:48 (10 NLrb-Arme, Stände paper, 0.25, u0.25k2, 56 Prozesse) → `<O>/analyse_offen.json`.
- `nacht2 bericht` 02:48 → `<O>/ERGEBNIS_NACHT2.md`, `<O>/ergebnis_nacht2.json`; Bericht `nacht/BERICHT_NACHT2.md`.
- **Hauptvergleich (Paper-Regel):** bester Arm Misch U-B → N2 (1 %), SGM 560 s; Kandidaten U-B (1,006), Misch 2 %
  (1,012), Misch 0,5 % (1,044); alle übrigen signifikant langsamer (Holm ≤ 0,032). Gegen RLS 0,703, gegen Lbb (Paper)
  0,871 (p 0,052).
- **Nebenvergleich (KP 0,25 %):** bester Arm U-B, SGM 340 s; nur SU-A ausgeschlossen. Haupt- und Nebenvergleich wählen
  verschiedene beste Arme; der Hauptvergleich gilt.
- `cuts.npz` der Arme Netz 2 neu, U-B und der vier Mischformen mit `git add -f` (72 Dateien). Korrekturen Block 4: keine.
- **Paket abgeschlossen.** Alle `cuts.npz` bleiben stehen.
