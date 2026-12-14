# Stand Netzverfahren 1–3 (WS08)

Auftrag `netz_sslp/AUFTRAG_NETZ13.md`, Paket 22e958b.

## Phase 0: Stand prüfen
- Beginn/Ende: 2026-12-13 14:52
- Ergebnis: bestanden. 12/12 `zustaende.npz` in `nlrb_daten/20261210-120044`, `nlrb_labels/20261210-190747/meta.json` und `teile/` (180 Dateien) vorhanden; kein python.exe aktiv.
- Korrekturen: keine

## Phase 1: torch-Umgebung
- Beginn: 2026-12-13 14:52
- Ende: 2026-12-13 15:00
- Ergebnis: `.venv-torch` aus demselben Basis-Python wie `.venv-g10` (uv cpython-3.11). **torch 2.8.0+cpu** statt 2.15.0, numpy 2.4.6, 64 Threads.
  - torch 2.15.0+cpu ließ sich installieren, lädt aber nicht: `torch_cpu.dll` braucht `VCRUNTIME140_THREADS.dll` und `torch_python.dll` braucht `MSVCP140_ATOMIC_WAIT.dll`, beide fehlen in der VC++-Laufzeit der WS08 (WinError 126).
  - 2.14.1, 2.13.0, 2.12.1, 2.11.0, 2.10.0, 2.9.1: `c10.dll` scheitert bei der Initialisierung (WinError 1114).
  - 2.8.0 ist die neueste 2.x-CPU-Fassung, die lädt und rechnet. Die neuere VC++-Laufzeit zu installieren bräuchte Adminrechte (nach den Regeln nicht erlaubt); Vorschlag an den Nutzer.
  - `netz13_torch.py` nutzt nur `torch` und `torch.nn`, nichts, was erst nach 2.8 kam.
- Korrekturen: keine (Umgebung, kein Code)

## Phase 2: Rauchtest offline
- Beginn: 2026-12-13 15:00
- Ende: 2026-12-13 15:01
- Ergebnis: bestanden (`netz_sslp/netz13/20261213-150001_rauch`): Rückgabe 0, „Lauf fertig“, 7 Modellzeilen, Prüfung numpy gegen torch höchstens 2,9e-07 (alle unter 1e-4). Zwischenrelaxation Median 478 ms.
- Korrekturen: keine

## Phase 3: Training
- Beginn: 2026-12-13 15:01
- Start 15:01 im eigenen Fenster (GRB_LICENSE_FILE vor Start-Process gesetzt, nicht im -Command). Daten und K37 bis 15:07, 36 Zwischenrelaxationen bis 15:39, 18 Trainings 15:39–17:20 (GNN zuletzt).
- Ende: 2026-12-13 17:20, Dauer 2,3 h
- Ergebnis: bestanden (`netz_sslp/netz13/20261213-150129_netz13`): „Lauf fertig“, 36/36 Zwischenrelaxationen und 18/18 Trainings fertig, kein Traceback. Prüfung numpy gegen torch höchstens 4,4e-07 (alle unter 1e-4). Zwischenrelaxation Median 396 ms, 90-%-Quantil 793 ms.
- E3-Wahl laut Lauf (gnn mit E3, szen ohne E3) gilt **nicht**: Der Nutzer entscheidet sie nach Prüfung neu (Anweisung vom 13.12.); `wahl.json`/`modelle.json` werden dafür nicht verwendet.
- Korrekturen: keine
- Konsolenausgabe: `netz_sslp/netz13/konsole_netz13.log` (UTF-16, nicht committet)

## Phase 4 und 5
Nicht gestartet: Der Nutzer hat am 13.12. angewiesen, nach Phase 3 anzuhalten.

# Teil 2 (Auftrag `netz_sslp/AUFTRAG_NETZ13_TEIL2.md`, Paket 7c617e3)

## Phase 0: Stand prüfen
- Beginn/Ende: 2026-12-13 18:38
- Ergebnis: bestanden. `daten.npz`, `vorhersagen/` (21 Dateien) und alle `modelle/gnn*`/`szen*` vorhanden; kein python.exe aktiv.
- Korrekturen: keine

## Phase 1: Prüfung neu und Entscheid eintragen
- Beginn/Ende: 2026-12-13 18:38
- Ergebnis: bestanden. `netz13 pruefen`: Prüfung numpy gegen torch für 6 Modelle, höchstens 8,6e-07 (gnn_ohne_e3), alle unter 1e-4. Empfehlung gnn mit E3, szen ohne E3, gleich dem Entscheid. Automatische Wahl umbenannt in `wahl_automatisch.json`/`modelle_automatisch.json`. `netz13 waehlen`: `modelle.json` enthält genau gnn (`gnn_F{f}`), szen (`szen_ohne_e3_F{f}`) und k37; `ERGEBNIS.md` nennt den Entscheid.
- Korrekturen: keine

## Phase 2: Rauchtest online
- Beginn: 2026-12-13 18:38
- Ende: 2026-12-13 18:45
- Ergebnis: bestanden (`gesamtzeit/laeufe/20261213-183832_rauch_netz13`): 5/5 „fertig … Rückgabe 0“ (netz_gnn, netz_szen, ridge_k37, s0.1, lg); `vorschlaege` gnn 776, szen 868 (k37 686); Bericht zeigt „Gesamtzeit“ und „Freigabe“. Alle 5 Arme bei KP 0,5 % gelöst; Optimalwerte über Arme gleich.
- Korrekturen: keine

## Phase 3: Freigabelauf
- Beginn: 2026-12-13 18:46 (GRB_LICENSE_FILE vor Start-Process gesetzt, nicht im -Command)
- Fenster PID 30312, Lauf `gesamtzeit/laeufe/20261213-184607_freigabe_netz13`, Konsole `gesamtzeit/laeufe/konsole_freigabe_netz13.log` (UTF-16, nicht committet).
- Ende: 2026-12-13 21:13, Dauer 2,5 h
- Ergebnis: „Lauf fertig“, Rückgabe 0 in 60/60 Jobs, kein Fortsetzen nötig. Alle 5 Arme 12/12 gelöst bei KP 0,5 %. Optimalwerte über Arme und Stände: Spanne 1,4e-08; Lastfaktoren 1,03–1,17.
- Freigabe (Netz / K37, KP 0,5 %): GNN 1,009, 5/7 → **nein**; Szenario-Attention 0,889, 9/3 → **ja**.
- Korrekturen: keine

## Phase 4: Rückgabe
- 2026-12-13 21:15: `gesamtzeit.lauf bericht` → `ERGEBNIS.md`; Commit lokal, Push nach Rückfrage.

# |S| = 200 (Auftrag `netz_sslp/AUFTRAG_NETZ13_S200.md`, Paket 32dc97d)

## Phase 0: Stand prüfen
- Beginn/Ende: 2026-12-14 13:27
- Ergebnis: bestanden. `daten.npz` und `vorhersagen/szen_ohne_e3_F0–F2.npz` vorhanden; torch 2.8.0+cpu lädt; kein python.exe aktiv.
- Korrekturen: keine

## Phase 1: Endmodelle
- Beginn: 2026-12-14 13:27
- Ende: 2026-12-14 13:30 (181 s)
- Ergebnis: bestanden. Ausgabe endet mit „Prüfung numpy (Wirt) gegen torch für Netz 2: größte Abweichung 4.4e-07 (unter 1e-4).“; `modelle_s200.json` nennt genau szen, kern, k37; `ERGEBNIS_S200.md` zeigt Epochen Netz 2 (3; Minimum des Prüfverlaufs 0,0254 nach Epoche 3, Regel 9 Lern-/3 Prüfinstanzen) und σ (Netz 2 0,365, Kern-Ridge 0,362). Ridge: Kern α 10000, K37 α 10000.
- Korrekturen: keine

## Phase 2: Rauchtest
- Beginn: 2026-12-14 13:33
- Ende: 2026-12-14 13:38
- Ergebnis: bestanden (`gesamtzeit/laeufe/20261214-133045_rauch_s200`): 4/4 „fertig … Rückgabe 0“ (netz_szen, ridge_kern, ridge_k37, lg); `vorschlaege` szen 1490, kern 1560, k37 1420; Bericht zeigt „Gesamtzeit“, „Bindend“ und „Beschreibend: Verhältnisse je Paar“.
- Korrekturen: keine

## Phase 3: Lauf
- Beginn: 2026-12-14 13:39 (GRB_LICENSE_FILE vor Start-Process gesetzt)
- Fenster PID 18732, Lauf `gesamtzeit/laeufe/20261214-133813_s200_netz2`, Konsole `gesamtzeit/laeufe/konsole_s200_netz2.log` (UTF-16, nicht committet).
- Ende: 2026-12-14 17:11, Dauer 3,5 h
- Ergebnis: „Lauf fertig“, Rückgabe 0 in 48/48 Jobs, kein Fortsetzen nötig. Gelöst bei KP 0,5 %: Netz 2 10/12, Kern 9/12, K37 9/12, Lbb 8/12. Spanne Optimalwerte 4,9e-09; Lastfaktoren 0,99–1,05.
- Bindend: G1 Netz 2 / Lbb 0,737, 9/1, größtes Einzel 1,06 → **erfüllt**; kein Schaden; Zuschreibung Netz 2 / Kern 0,921, 5/5 → **kein Beitrag der Architektur nachgewiesen**.
- Korrekturen: keine

## Phase 4: Rückgabe
- 2026-12-14 17:13: `gesamtzeit.lauf bericht` → `ERGEBNIS.md`; Commit lokal, Push nach Rückfrage.
