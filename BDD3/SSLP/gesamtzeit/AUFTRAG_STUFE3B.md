# Auftrag für Claude auf der WS08: Gesamtzeit Stufe 3b (Wiederholung mit allen Ständen)

Stand 11.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Was der Lauf misst und welche Regeln vorab gelten: `reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe 3b“.

## Ziel

48 Jobs zugleich, 12 Instanzen mit |S| = 50 und je vier Arme:
- NLrb-Ridge NLrb-K37 (bindend);
- NLrb-Ridge NLrb-K7;
- Lbb;
- RLS.

Je Job:
- der Wirt bis 3.600 s Wirtsuhr;
- danach Branch & Cut an allen Ständen, mit der Diagnose „Stütze am Optimum“.

Die Modelle sind schon im Repo (`netz_sslp/ridge_online/20261210-190747_nlrb_k37` und `…_nlrb_k7`). Labels und
Modelle werden **nicht** neu gerechnet.

**Dauer etwa 2,5–3,5 h. Nichts anderes daneben starten.**

## Nichts löschen

**Weder `cuts.npz` noch andere Dateien dieses Laufs löschen**, auch nicht nach dem Push. Sie sind nicht im Repo und
werden für spätere Nachrechnungen gebraucht. Gelöscht wird nur, wenn der Nutzer es ausdrücklich sagt.

## Durchgehender Ablauf

Alle Phasen laufen ohne Rückfrage nacheinander durch. Fortschritt steht in `gesamtzeit/laeufe/STAND_STUFE3B.md`: je
Phase Beginn, Ende, Ergebnis und Korrekturen.

**Selbstkorrektur** wie in `gesamtzeit/AUFTRAG_STUFE2.md`, aber nur in `gesamtzeit/lauf.py`:
- erlaubt: Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren);
- nicht erlaubt: Arme, Stände, Limits, Leiterregel, Vorab-Regeln, Diagnose oder Prüfungen ändern; andere Dateien
  ändern;
- höchstens 3 Korrekturen, je ein Eintrag in `gesamtzeit/KORREKTUREN.md`; lokal committen, nicht pushen.

## Phase 0: Stand prüfen

`git pull`, dann prüfen:
- `gesamtzeit\x_stern_s50.json` ist vorhanden;
- beide Modelle sind vorhanden: `netz_sslp\ridge_online\20261210-190747_nlrb_k37\modell.npz` und `…_nlrb_k7\modell.npz`;
- es läuft nichts anderes, Prüfung mit
  ```powershell
  Get-CimInstance Win32_Process -Filter "Name='python.exe'"
  ```

**Anhalten und melden**, wenn etwas fehlt oder etwas anderes läuft.

## Phase 1: Rauchtest (etwa 8 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 4 --instanzen sslp3_50_40_50 --zeit 300 --bnc-limit 120 --label rauch_s3b
```

**Bestanden**, wenn alle diese Punkte zutreffen:
- 4 Zeilen „fertig … Rückgabe 0“;
- je Job in `stdout.log` Zeilen der Form „Stand … optimal nach … s, … Knoten, Lücke bei x* … %, Nachbarn offen …“;
- `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_rauch_s3b` zeigt die Abschnitte „Alle Stände“, „Gleiche
  Lücke“ und „Stütze am Optimum“;
- unter „Prüfungen“ ist die LP-Abweichung ≤ 1e-6;
- „B&C-Lösung = x*“ gilt auf allen gelösten Ständen.

Danach **nur den Rauchordner** `gesamtzeit\laeufe\*_rauch_s3b\` löschen und **ohne Rückfrage mit Phase 2
weitermachen.**

## Phase 2: Lauf

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 4' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Die Voreinstellungen von `--stufe 4` sind:
- Arme in dieser Reihenfolge: K37 (bindend), K7, Lbb, RLS;
- 48 Jobs zugleich;
- Wirtsuhr 3.600 s, B&C-Limit 3.600 s;
- Label `stufe3b`.

Fortschritt verfolgen:
- im Fenster die Zeilen „fertig … Rückgabe …“;
- `meta.json`;
- je Job `stdout.log` und `bnc.jsonl`;
- `lastprobe.jsonl`.

**Das Fenster nicht schließen.** Die Verbindung zu trennen ist in Ordnung, **abmelden beendet den Lauf**.

Hat ein Job eine Rückgabe ≠ 0 oder bricht der Treiber ab: nach dem Ende des Treibers einmal fortsetzen. Fertige
Wirte und Stände bleiben dabei erhalten.

```powershell
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --fortsetzen gesamtzeit\laeufe\<zeit>_stufe3b
```

## Phase 3: Rückgabe

1. `… -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_stufe3b` schreibt `ERGEBNIS.md` in den Laufordner.
2. Committen:
   - den Laufordner, außer `cuts.npz` (die `.gitignore` schließt sie aus);
   - `gesamtzeit/laeufe/STAND_STUFE3B.md`;
   - `gesamtzeit/KORREKTUREN.md`, falls vorhanden.
3. Dem Nutzer melden:
   - Rückgaben, Dauer, Korrekturen;
   - aus `ERGEBNIS.md`: die Tabelle „Gesamtzeit je Verfahren“, die Zeilen G1 und Schaden, „Alle Stände“, „Gleiche
     Lücke“ und „Stütze am Optimum“.
4. **Pushen nach Rückfrage**, vorher `git pull`.
5. **Nichts löschen** (siehe oben).
