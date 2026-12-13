# Auftrag für Claude auf der WS08: Netzverfahren 1–3, Teil 1 (Training, dann Halt)

Stand 13.12.2026, geschrieben von Claude auf dem Mac des Nutzers.

> **Hinweis zum laufenden Lauf:** Die WS08 rechnet seit dem 13.12. nach der ersten Fassung dieses Auftrags (Commit
> `22e958b`). Dort folgten auf das Training ohne Halt der Online-Rauchtest und der Freigabelauf. Den Halt nach dem
> Training hat der Nutzer der WS08-Sitzung während Phase 3 direkt mitgeteilt; diese Fassung hält ihn fest.
> Mit dem Code aus `22e958b` schreibt Phase 3 eine automatische E3-Wahl in `wahl.json` und `modelle.json`. Sie gilt
> nicht: Teil 2 rechnet Empfehlung und Prüfung mit `netz13 pruefen` neu, dann entscheidet der Nutzer.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Training mit torch in einer **eigenen** Umgebung `.venv-torch`; `.venv-g10` bleibt unverändert.
- Was gemessen wird und welche Regeln vorab gelten: `reihung/PROTOKOLL.md`, Abschnitt „Freigabelauf Netzverfahren
  1–3“. Hintergrund: `netz_sslp/NETZ13_LUECKEN.md`.

## Ziel

**Dieser Auftrag umfasst nur Teil 1, das Training. Danach anhalten** (Nutzerentscheid 13.12.2026). Der Nutzer
entscheidet nach Sicht der Ergebnisse, ob die Netze mit oder ohne E3 online gehen und welche Netze mitlaufen. Den
Online-Lauf (Teil 2) gibt es als eigenen Auftrag erst danach. **Kein `gesamtzeit.lauf --stufe 5` starten.**

1. **Offline:** drei Netze je Faltung F0–F2 trainieren und das K37-Bezugsmodell je Faltung anpassen, dazu den
   Offline-Bericht schreiben. Die Netze sind GNN, Szenario-Attention und Unrolling, Netz 1 und 2 je mit und ohne E3.
   Daten sind die NLrb-Zustände aus `netz_sslp/nlrb_daten/20261210-120044` und die Labels aus
   `netz_sslp/nlrb_labels/20261210-190747`, beide im Repo.
2. **Später, Teil 2 (nicht in diesem Auftrag):** der Freigabelauf, Gesamtzeit Stufe 5 auf den 12 gen-Instanzen.

**Dauer etwa 2,5–4,5 h. Nichts anderes daneben starten.**

## Nichts löschen

**Weder `cuts.npz` noch andere Dateien dieser Läufe löschen**, auch nicht nach dem Push. Das gilt auch für
`daten.npz`, `vorhersagen/`, `zwischen/`, `unroll_F*.npz` und die Rauchordner. Diese Dateien sind nicht im Repo und
werden für Nachrechnungen gebraucht. Gelöscht wird nur, wenn der Nutzer es ausdrücklich sagt.

## Durchgehender Ablauf

Alle Phasen laufen ohne Rückfrage nacheinander durch. Den Fortschritt in `netz_sslp/netz13/STAND.md` festhalten, je
Phase mit Beginn, Ende, Ergebnis und Korrekturen.

**Selbstkorrektur** nur in `netz_sslp/netz13.py`, `netz13_torch.py`, `netz13_online.py` und `gesamtzeit/lauf.py`:
- **erlaubt:** Fehler beheben, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren, Speicher);
- **nicht erlaubt:**
  - Netze, Epochen, Lernrate, Merkmale, Faltungen oder Arme ändern;
  - Stände, Limits, die E3-Regel oder die Freigaberegel ändern;
  - Prüfungen abschwächen;
  - andere Dateien ändern;
- **höchstens 3 Korrekturen**, je ein Eintrag in `netz_sslp/netz13/KORREKTUREN.md`; lokal committen, nicht pushen.

**Anhalten und melden** in diesen Fällen:
- eine Prüfung scheitert (numpy gegen torch über 1e-4);
- es bräuchte eine nicht erlaubte Änderung;
- es bräuchte mehr als 3 Korrekturen.

## Phase 0: Stand prüfen

`git pull`, dann prüfen:
- es gibt noch keinen Ordner `netz_sslp\netz13\*_netz13` (sonst melden statt neu starten);
- die Daten sind vorhanden:
  - `netz_sslp\nlrb_daten\20261210-120044\gen101_20_100_50\zustaende.npz`, ebenso für alle 12 Instanzen;
  - `netz_sslp\nlrb_labels\20261210-190747\meta.json` und `teile\`;
- es läuft nichts anderes:
  ```powershell
  Get-CimInstance Win32_Process -Filter "Name='python.exe'"
  ```

**Anhalten und melden**, wenn etwas fehlt oder etwas anderes läuft.

## Phase 1: torch-Umgebung (etwa 5 min)

Aus `BDD3\SSLP`, mit demselben Basis-Python wie `.venv-g10` (Zeile `home` in `.venv-g10\pyvenv.cfg`):

```powershell
$basis = ((Get-Content .venv-g10\pyvenv.cfg | Select-String '^home').Line -split '=', 2)[1].Trim()
& "$basis\python.exe" -m venv .venv-torch
.venv-torch\Scripts\python.exe -m pip install numpy==2.4.6
.venv-torch\Scripts\python.exe -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
.venv-torch\Scripts\python.exe -c "import torch, numpy; print(torch.__version__, numpy.__version__, torch.get_num_threads())"
```

Gibt es torch 2.15.0 für Windows nicht, die neueste 2.x-CPU-Fassung nehmen und die Version in `STAND.md` notieren.
Ein Abweichen der numpy-Version ist erlaubt, wenn pip es verlangt; auch das notieren.

## Phase 2: Rauchtest offline (etwa 5 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.netz13 alle --label rauch --je 30 --epochen 2 --parallel 36 --threads 2 --torch-python .venv-torch\Scripts\python.exe
```

**Bestanden**, wenn alle diese Punkte zutreffen:
- die letzte Zeile lautet „Lauf fertig: …“;
- `ERGEBNIS.md` im Rauchordner hat 7 Modellzeilen;
- „Prüfung numpy (Wirt) gegen torch“ steht mit „(alle unter 1e-4)“.

Die σ-Werte des Rauchtests sind bedeutungslos. Ohne Rückfrage weitermachen.

## Phase 3: Training (etwa 2–4 h)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m netz_sslp.netz13 alle --label netz13 --parallel 56 --threads 4 --torch-python .venv-torch\Scripts\python.exe' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Der Lauf geht in dieser Reihenfolge vor:
1. Daten aufbereiten und K37 je Faltung anpassen (wenige Minuten);
2. 36 Jobs Zwischenrelaxation (je Instanz und Faltung, 1 Thread);
3. 18 Trainings, je 4 Threads, 14 zugleich;
4. E3-Wahl, Prüfung numpy gegen torch, `ERGEBNIS.md` und `modelle.json`.

Den Fortschritt zeigen das Fenster („fertig: …“) und `logs\`.

Bricht der Lauf ab (z. B. Rückgabe ≠ 0 eines Jobs), einmal fortsetzen. Fertige Teile bleiben dabei erhalten:

```powershell
.venv-g10\Scripts\python.exe -m netz_sslp.netz13 alle --fortsetzen netz_sslp\netz13\<zeit>_netz13 --parallel 56 --threads 4 --torch-python .venv-torch\Scripts\python.exe
```

**Bestanden**, wenn die Ausgabe mit „Lauf fertig“ endet und die Prüfung unter 1e-4 liegt.

## Phase 4: Rückgabe und Halt

1. Committen. Die großen Dateien (`daten.npz`, `vorhersagen\`, `zwischen\`, `unroll_F*.npz`) schließt die
   `.gitignore` aus:
   - den Netzlauf `netz_sslp\netz13\<zeit>_netz13` (Modelle, `ERGEBNIS.md`, `wahl.json`, `pruefung.json`,
     `meta.json`, Logs);
   - `netz_sslp/netz13/STAND.md`;
   - `netz_sslp/netz13/KORREKTUREN.md`, falls vorhanden.
2. Dem Nutzer melden:
   - Rückgaben, Dauer, torch-Version, Korrekturen;
   - aus `ERGEBNIS.md` die σ-Tabelle, die E3-Empfehlung, die Prüfung, die Zeit der Zwischenrelaxation und die Epochen.
3. **Pushen nach Rückfrage**, vorher `git pull`.
4. **Dann anhalten.** Nicht `netz13 waehlen` aufrufen und keinen Online-Lauf starten. Das kommt mit Teil 2.
5. **Nichts löschen** (siehe oben). Auch der Rauchordner aus Phase 2 bleibt liegen.
