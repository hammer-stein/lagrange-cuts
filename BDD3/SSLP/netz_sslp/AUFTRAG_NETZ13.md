# Auftrag für Claude auf der WS08: Netzverfahren 1–3, Training und Freigabelauf

Stand 13.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Training mit torch in einer **eigenen** Umgebung `.venv-torch`; `.venv-g10` bleibt unverändert.
- Was gemessen wird und welche Regeln vorab gelten: `reihung/PROTOKOLL.md`, Abschnitt „Freigabelauf Netzverfahren
  1–3“. Hintergrund: `netz_sslp/NETZ13_LUECKEN.md`.

## Ziel

1. **Offline:** drei Netze je Faltung F0–F2 trainieren und das K37-Bezugsmodell je Faltung anpassen, dazu den
   Offline-Bericht schreiben. Die Netze sind GNN, Szenario-Attention und Unrolling, Netz 1 und 2 je mit und ohne E3.
   Daten sind die NLrb-Zustände aus `netz_sslp/nlrb_daten/20261210-120044` und die Labels aus
   `netz_sslp/nlrb_labels/20261210-190747`, beide im Repo.
2. **Online:** der Freigabelauf, Gesamtzeit Stufe 5 auf den 12 gen-Instanzen (|S| = 50) mit 6 Armen: Netz 1, 2, 3,
   K37 mit Faltungen, Orakel σ 0,1 und Lbb. Alle Arme laufen unter KP 0,5 %, je Job folgt B&C an allen Ständen.

**Dauer etwa 7–11 h** (offline 2–4 h, online 4–7 h). **Nichts anderes daneben starten.**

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

**Bestanden**, wenn die Ausgabe mit „Lauf fertig“ endet und die Prüfung unter 1e-4 liegt. Dann ohne Rückfrage weiter.

## Phase 4: Rauchtest online (etwa 15–30 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 5 --netz13 netz_sslp\netz13\<zeit>_netz13 --instanzen gen101_20_100_50 --zeit 300 --bnc-limit 120 --label rauch_netz13
```

**Bestanden**, wenn alle diese Punkte zutreffen:
- 6 Zeilen „fertig … Rückgabe 0“;
- je Netz-Arm gibt es `vorschlag.json` mit `vorschlaege` > 0;
- `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_rauch_netz13` zeigt die Abschnitte „Gesamtzeit“ und
  „Freigabe“.

Der Orakel-Arm ist der langsamste. Ein „nicht gelöst“ im Rauchtest ist kein Fehler. Ohne Rückfrage weiter.

## Phase 5: Freigabelauf (etwa 4–7 h)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 5 --netz13 netz_sslp\netz13\<zeit>_netz13' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Die Voreinstellungen von `--stufe 5` sind:
- 12 gen-Instanzen, die Arme in der Reihenfolge Netz 1, 2, 3, K37, Orakel σ 0,1, Lbb;
- Wirtsuhr 3.600 s, B&C-Limit 3.600 s;
- 48 Wirt-Jobs zugleich, dazu 6 Orakel-Jobs mit je 1 Orakel-Prozess;
- Label `freigabe_netz13`.

Der Orakel-Arm übernimmt den Orakel-Cache aus `nlrb_daten`.

**Das Fenster nicht schließen.** Die Verbindung zu trennen ist in Ordnung, **abmelden beendet den Lauf**.

Hat ein Job eine Rückgabe ≠ 0, nach dem Ende des Treibers einmal fortsetzen:

```powershell
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 5 --fortsetzen gesamtzeit\laeufe\<zeit>_freigabe_netz13
```

## Phase 6: Rückgabe

1. `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_freigabe_netz13` schreibt `ERGEBNIS.md`.
2. Committen. Die großen Dateien schließt die `.gitignore` aus.
   - den Netzlauf `netz_sslp\netz13\<zeit>_netz13` (Modelle, Berichte, Logs);
   - den Gesamtzeitlauf ohne `cuts.npz`;
   - `netz_sslp/netz13/STAND.md`;
   - `netz_sslp/netz13/KORREKTUREN.md`, falls vorhanden.
3. Dem Nutzer melden:
   - Rückgaben, Dauer, torch-Version, Korrekturen;
   - aus dem Netz-`ERGEBNIS.md`: die σ-Tabelle und die E3-Wahl;
   - aus dem Gesamtzeit-`ERGEBNIS.md`: die Tabellen „Gesamtzeit“, „Freigabe“ und „Beschreibend“, dazu die Prüfungen.
4. **Pushen nach Rückfrage**, vorher `git pull`.
5. **Nichts löschen** (siehe oben).
