# Auftrag für Claude auf der WS08: Netzverfahren 1–3, Teil 2 (Entscheid umsetzen, Freigabelauf)

Stand 13.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- torch wird nicht mehr gebraucht.
- Grundlage:
  - Teil 1 (`netz_sslp/AUFTRAG_NETZ13.md`), Lauf `netz_sslp\netz13\20261213-150129_netz13`;
  - Regeln in `reihung/PROTOKOLL.md`, Abschnitt „Freigabelauf Netzverfahren 1–3“, mit dem Entscheid beim Halt.

## Entscheid des Nutzers (13.12.2026)

- Netz 1 (GNN) **mit E3**, Netz 2 (Szenario-Attention) **ohne E3**.
- Netz 3 (Unrolling) geht **nicht online**.
- Der Freigabelauf hat 5 Arme: Netz 1, Netz 2, K37 mit Faltungen, Orakel σ 0,1 und Lbb.

## Ziel

1. Prüfung und Empfehlung für alle Modelle des Trainingslaufs neu rechnen (mit dem Code ab `445c9df`).
2. Den Entscheid eintragen.
3. Den Freigabelauf rechnen: Gesamtzeit Stufe 5 auf den 12 gen-Instanzen (|S| = 50), KP 0,5 % bindend, je Job B&C
   an allen Ständen.

**Dauer etwa 4–7 h. Nichts anderes daneben starten.**

## Nichts löschen

**Weder `cuts.npz` noch andere Dateien dieser Läufe löschen**, auch nicht nach dem Push. Das gilt auch für alles unter
`netz_sslp\netz13\` (`daten.npz`, `vorhersagen\`, `zwischen\`, `unroll_F*.npz`, die Rauchordner). Gelöscht wird
nur, wenn der Nutzer es ausdrücklich sagt.

## Durchgehender Ablauf

Alle Phasen laufen ohne Rückfrage nacheinander durch. Fortschritt in `netz_sslp/netz13/STAND.md` unter einer neuen
Überschrift „Teil 2“, je Phase Beginn, Ende, Ergebnis und Korrekturen.

**Selbstkorrektur** nur in `netz_sslp/netz13.py`, `netz13_online.py` und `gesamtzeit/lauf.py`:
- **erlaubt:** Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren);
- **nicht erlaubt:**
  - Modelle, E3, Arme, Stände, Limits oder die Freigaberegel ändern;
  - Prüfungen abschwächen;
  - andere Dateien ändern;
- **höchstens 3 Korrekturen**, je ein Eintrag in `netz_sslp/netz13/KORREKTUREN.md`; lokal committen, nicht pushen.

**Anhalten und melden**, wenn eines davon eintritt:
- eine Prüfung scheitert;
- die neu gerechnete Empfehlung weicht vom Entscheid oben ab;
- es bräuchte eine nicht erlaubte Änderung oder mehr als 3 Korrekturen.

## Phase 0: Stand prüfen

`git pull` (bis mindestens zu diesem Auftrag), dann prüfen:
- im Lauf `netz_sslp\netz13\20261213-150129_netz13` liegen `daten.npz`, `vorhersagen\` (21 Dateien) und
  `modelle\gnn_F0.npz` … `szen_ohne_e3_F2.npz`;
- es läuft nichts anderes:
  ```powershell
  Get-CimInstance Win32_Process -Filter "Name='python.exe'"
  ```

## Phase 1: Prüfung neu und Entscheid eintragen (etwa 5 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.netz13 pruefen netz_sslp\netz13\20261213-150129_netz13
```

Das benennt die automatische Wahl aus Teil 1 in `wahl_automatisch.json` und `modelle_automatisch.json` um. Gelöscht
wird dabei nichts.

**Bestanden**, wenn beide Punkte zutreffen:
- „Prüfung numpy (Wirt) gegen torch“ nennt 6 Modelle und endet mit „(alle unter 1e-4)“;
- die Empfehlung lautet gnn **mit E3**, szen **ohne E3**.

Dann:

```powershell
.venv-g10\Scripts\python.exe -m netz_sslp.netz13 waehlen netz_sslp\netz13\20261213-150129_netz13 --gnn mit --szen ohne --netze gnn,szen --grund "Nutzerentscheid 13.12.2026 beim Halt: Empfehlung der Vorab-Regel übernommen; Unrolling nicht online (offline -0,5 % gegen K37, Vorschlag etwa 17 x teurer)"
```

**Bestanden**, wenn beide Punkte zutreffen:
- `modelle.json` enthält genau `gnn` (`gnn_F{f}.npz`), `szen` (`szen_ohne_e3_F{f}.npz`) und `k37`;
- `ERGEBNIS.md` nennt den Entscheid.

## Phase 2: Rauchtest online (etwa 15–40 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 5 --netz13 netz_sslp\netz13\20261213-150129_netz13 --instanzen gen101_20_100_50 --zeit 300 --bnc-limit 120 --label rauch_netz13
```

**Bestanden**, wenn alle Punkte zutreffen:
- 5 Zeilen „fertig … Rückgabe 0“, für die Arme `reih_zent_b0.05_netz_gnn`, `…_netz_szen`, `…_ridge_k37`, `…_s0.1`
  und `lg`;
- je Netz-Arm gibt es `vorschlag.json` mit `vorschlaege` > 0;
- `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_rauch_netz13` zeigt die Abschnitte „Gesamtzeit“ und
  „Freigabe“.

Der Orakel-Arm ist der langsamste. Ein „nicht gelöst“ ist im Rauchtest kein Fehler. Ohne Rückfrage weiter.

## Phase 3: Freigabelauf (etwa 4–7 h)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 5 --netz13 netz_sslp\netz13\20261213-150129_netz13' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Hat sich in Teil 1 gezeigt, dass `$env:` im `-Command` nicht greift, die Lizenz wie dort vor `Start-Process` setzen.

Die Voreinstellungen von `--stufe 5` sind:
- 12 gen-Instanzen, die 5 Arme laut Entscheid, instanzweise verschränkt;
- Wirtsuhr 3.600 s, B&C-Limit 3.600 s;
- 48 Wirt-Jobs zugleich (= alle 4 Wirt-Arme × 12), dazu 6 Orakel-Jobs mit je 1 Orakel-Prozess;
- Label `freigabe_netz13`.

**Das Fenster nicht schließen.** Die Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**.

Hat ein Job eine Rückgabe ≠ 0, nach dem Ende des Treibers einmal fortsetzen:

```powershell
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 5 --fortsetzen gesamtzeit\laeufe\<zeit>_freigabe_netz13
```

## Phase 4: Rückgabe

1. `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_freigabe_netz13` schreibt `ERGEBNIS.md`.
2. Committen:
   - den Gesamtzeitlauf ohne `cuts.npz` (die `.gitignore` schließt sie aus);
   - im Netzlauf `wahl.json`, `modelle.json`, `*_automatisch.json`, `pruefung.json` und `ERGEBNIS.md`;
   - `netz_sslp/netz13/STAND.md`;
   - `netz_sslp/netz13/KORREKTUREN.md`, falls vorhanden.
3. Dem Nutzer melden:
   - Rückgaben, Dauer, Korrekturen;
   - aus `ERGEBNIS.md` die Tabellen „Gesamtzeit“, „Freigabe“ und „Beschreibend“ sowie die Prüfungen.
4. **Pushen nach Rückfrage**, vorher `git pull`.
5. **Nichts löschen** (siehe oben).
