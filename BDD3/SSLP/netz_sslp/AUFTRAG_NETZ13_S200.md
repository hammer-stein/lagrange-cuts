# Auftrag für Claude auf der WS08: Netz 2 auf |S| = 200 (Endmodelle und bindender Lauf)

Stand 14.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebungen:
  - `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`;
  - `.venv-torch` (torch 2.8.0+cpu, aus Teil 1) nur für das Training.
- Was gemessen wird und welche Regeln vorab gelten: `reihung/PROTOKOLL.md`, Abschnitt „Lauf |S| = 200: Netz 2
  bindend“.

## Ziel

1. **Endmodelle** auf allen 12 gen-Instanzen im Trainingslauf `netz_sslp\netz13\20261213-150129_netz13`:
   - Netz 2 (Szenario-Attention ohne E3);
   - Kern-Ridge (Kostenkontrolle);
   - K37.
2. **Bindender Lauf**, Gesamtzeit Stufe 6 auf den 12 C&L-Instanzen mit |S| = 200:
   - Arme NLrb-Netz 2, NLrb-Ridge Kern, NLrb-Ridge K37 und Lbb;
   - KP 0,5 % bindend;
   - je Job B&C an allen Ständen.

**Dauer etwa 3–6 h** (Endmodelle 20–40 min, Lauf 2–5 h). **Nichts anderes daneben starten.**

## Nichts löschen

**Weder `cuts.npz` noch andere Dateien dieser Läufe löschen**, auch nicht nach dem Push. Das gilt auch für alles unter
`netz_sslp\netz13\` (`daten.npz`, `vorhersagen\` …) und die Rauchordner. Gelöscht wird nur, wenn der Nutzer es
ausdrücklich sagt.

## Durchgehender Ablauf

Alle Phasen laufen ohne Rückfrage nacheinander durch. Den Fortschritt in `netz_sslp/netz13/STAND.md` unter der neuen
Überschrift „|S| = 200“ festhalten, je Phase mit Beginn, Ende, Ergebnis und Korrekturen.

**Selbstkorrektur** nur in `netz_sslp/netz13.py`, `netz13_torch.py`, `netz13_online.py` und `gesamtzeit/lauf.py`:
- **erlaubt:** Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren);
- **nicht erlaubt:**
  - Modelle, Merkmale, Ziele, Epochenregel, Arme, Stände, Limits oder die Regeln ändern;
  - Prüfungen abschwächen;
  - andere Dateien ändern;
- **höchstens 3 Korrekturen**, je ein Eintrag in `netz_sslp/netz13/KORREKTUREN.md`; lokal committen, nicht pushen.

**Anhalten und melden**, wenn eines davon eintritt:
- eine Prüfung scheitert;
- es bräuchte eine nicht erlaubte Änderung;
- es bräuchte mehr als 3 Korrekturen.

## Phase 0: Stand prüfen

`git pull` (bis mindestens zu diesem Auftrag), dann prüfen:
- im Lauf `netz_sslp\netz13\20261213-150129_netz13` liegen `daten.npz` und `vorhersagen\szen_ohne_e3_F0.npz` …
  `_F2.npz`;
- `.venv-torch\Scripts\python.exe -c "import torch; print(torch.__version__)"` läuft;
- es läuft nichts anderes:
  ```powershell
  Get-CimInstance Win32_Process -Filter "Name='python.exe'"
  ```

## Phase 1: Endmodelle (etwa 20–40 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.netz13 endmodelle netz_sslp\netz13\20261213-150129_netz13 --threads 8 --torch-python .venv-torch\Scripts\python.exe
```

Das schreibt in den Trainingslauf:
- `modelle\szen_ohne_e3_alle.npz`, `kern_alle.npz`, `kern_F0–F2.npz`, `k37_alle.npz`;
- `modelle_s200.json` und `ERGEBNIS_S200.md`.

Die bestehenden Faltungsmodelle bleiben unverändert.

**Bestanden**, wenn alle Punkte zutreffen:
- die Ausgabe endet mit „Prüfung numpy (Wirt) gegen torch für Netz 2: … (unter 1e-4).“;
- `modelle_s200.json` nennt genau `szen`, `kern` und `k37`;
- `ERGEBNIS_S200.md` zeigt die Epochen von Netz 2 und σ für Netz 2 und Kern-Ridge.

Dann ohne Rückfrage weiter.

## Phase 2: Rauchtest (etwa 10 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 6 --netz13 netz_sslp\netz13\20261213-150129_netz13 --instanzen sslp1_20_100_200 --zeit 300 --bnc-limit 120 --label rauch_s200
```

**Bestanden**, wenn alle Punkte zutreffen:
- 4 Zeilen „fertig … Rückgabe 0“, für `reih_zent_b0.05_netz_szen`, `…_ridge_kern`, `…_ridge_k37` und `lg`;
- je gelerntem Arm gibt es `vorschlag.json` mit `vorschlaege` > 0;
- `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_rauch_s200` zeigt die Abschnitte „Gesamtzeit“, „Bindend“ und
  „Beschreibend: Verhältnisse je Paar“.

Ein „nicht gelöst“ ist im Rauchtest kein Fehler. Ohne Rückfrage weiter.

## Phase 3: Lauf (etwa 2–5 h)

Die Lizenz wie in Teil 1 und 2 vor `Start-Process` setzen:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 6 --netz13 netz_sslp\netz13\20261213-150129_netz13' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Die Voreinstellungen von `--stufe 6` sind:
- 12 Instanzen mit |S| = 200, 4 Arme, instanzweise verschränkt, alle 48 Jobs zugleich;
- Wirtsuhr 3.600 s, B&C-Limit 3.600 s;
- Label `s200_netz2`.

**Das Fenster nicht schließen.** Die Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**.

Hat ein Job eine Rückgabe ≠ 0, nach dem Ende des Treibers einmal fortsetzen:

```powershell
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 6 --fortsetzen gesamtzeit\laeufe\<zeit>_s200_netz2
```

## Phase 4: Rückgabe

1. `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_s200_netz2` schreibt `ERGEBNIS.md`.
2. Committen:
   - den Gesamtzeitlauf ohne `cuts.npz` (die `.gitignore` schließt sie aus);
   - im Trainingslauf `modelle\*_alle*`, `modelle\kern_F*`, `modelle_s200.json`, `ERGEBNIS_S200.md` und das neue Log
     (die großen Dateien schließt die `.gitignore` aus);
   - `netz_sslp/netz13/STAND.md`;
   - `netz_sslp/netz13/KORREKTUREN.md`, falls vorhanden.
3. Dem Nutzer melden:
   - Rückgaben, Dauer, Korrekturen;
   - aus `ERGEBNIS_S200.md` die Modelle und σ;
   - aus `ERGEBNIS.md` die Tabellen „Gesamtzeit“, „Bindend“ und „Beschreibend“ sowie die Prüfungen.
4. **Pushen nach Rückfrage**, vorher `git pull`.
5. **Nichts löschen** (siehe oben).
