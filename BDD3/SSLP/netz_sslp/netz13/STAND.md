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
