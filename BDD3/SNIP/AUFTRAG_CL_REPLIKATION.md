# Auftrag für Claude auf der WS08: SNIP, Replikation von Chen & Luedtke (RLS) mit ihrem Originalcode

Stand 18.12.2026, geschrieben von Claude auf dem Mac des Nutzers.

## Grundlagen

- **Plan, Konfiguration, Zielwerte und Regel:** `today/plan-snip-replikation.md` (Abschnitte 1–3).
  - Die Stufen stehen fest in `BDD3/SNIP/repro_cl/lauf.py` (`STUFEN`).
  - Die Regel steht fest in `BDD3/SNIP/repro_cl/vergleich.py` (`_regel`).
- **Code:** C&L-Originalcode in `BDD3/SSLP/daten/chen_luedtke/*.py`, unverändert.
  - Einzige Reparatur ist [C1] in `repro_cl/auftrag.py`: `BendersCuts` wird in der veröffentlichten Fassung nicht
    angelegt, aber auch nie gelesen. Die Reparatur ist daher verhaltensneutral.
- **Umgebung:** `.venv-g10` (Gurobi 10.0.3).
  - Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`. Die Variable vor jedem Start im Fenster
    setzen.
- **Befehle:** alle aus `BDD3\SNIP`. Kurzform: `$G` = `..\SSLP\.venv-g10\Scripts\python.exe`.
- **Instanzen:** die 20 Fokusinstanzen (snipno 3, b ∈ {30, 50, 70, 90}, Instanzen 0–4) aus
  `daten\chen_luedtke\Instances_SNIP`. π̄ kommt wie bei C&L aus `psi_reformat.txt`.
  - Je Auftrag legt der Läufer `Instances\SNIP` an: als Verweis, oder als Kopie, wenn Windows keinen Verweis erlaubt.
- **Prüfung auf dem Mac (18.12.):**
  - Code und Daten laden in einem Jobordner (9,6 s, 374 MB nach dem Aufbau).
  - `vergleich.py --paper` rechnet Tab. 1 und die BBC-Werte von Tab. 4/5 exakt aus den C&L-Dateien nach.
  - Die Regel wurde an künstlichen Suiten aus den C&L-Dateien geprüft.
  - Die Codepfade RstrMIP, Frühabbruch und B&C sind auf SNIP **noch nie gelaufen**. Block 1 ist deshalb der erste
    echte Rauchtest.

**Dauer zusammen etwa 7–9 h:**

| Block | Inhalt | Dauer |
|---|---|---|
| 1 | R0 | ≈ 20 min |
| 2 | R1 | ≈ 2–2,5 h |
| 3 | R2 | ≈ 2–2,5 h |
| 4 | Tab. 5 | ≈ 1,5–4 h |
| 5 | Bericht | – |

Die Blöcke laufen nacheinander. Alle messen Zeit und laufen **allein**: Neben ihnen läuft nichts anderes auf der WS08.

## Nichts löschen

**Keine Dateien löschen**, auch nicht nach dem Push. Das gilt für alle Lauf- und Rauchordner. Gelöscht wird nur, wenn
der Nutzer es ausdrücklich sagt.

## Ablauf und Steuerung

**Fortschritt** in `BDD3\SNIP\ergebnisse\STAND_CL.md`. Je Block festhalten:
- Beginn und Ende;
- Suite-Ordner;
- die Zeile `URTEIL …` aus `vergleich.py`;
- Rückgaben;
- höchster Speicher;
- Korrekturen.

Reihenfolge: 0 → 1 → 2 → 3 → 4 → 5.

**Selbst entscheiden (erlaubt):**
- Abgebrochene Aufträge einer Suite einmal fortsetzen: `$G repro_cl\lauf.py --fortsetzen <suite> --parallel <n>`.
  Alte Dateien kommen dabei nach `abgebrochen_<n>`.
- Die Parallelzahl von Block 3 nach der Speicherregel in Block 1 wählen.

**Selbstkorrektur:**
- **erlaubt:**
  - Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren), nur in `repro_cl\*.py`.
  - Ein weiterer Fehler im C&L-Code darf **nur** wie [C1] behoben werden: als Zusatz in `repro_cl\auftrag.py`,
    nachweislich verhaltensneutral (z. B. ein fehlendes Feld, das nirgends gelesen wird). Den Nachweis mit `grep` in
    `KORREKTUREN_CL.md` festhalten.
- **nicht erlaubt:**
  - die Dateien unter `BDD3\SSLP\daten\chen_luedtke\` ändern;
  - Stufen, Verfahren, Parameter, Zeitlimits, Threads, Instanzen, Regeln oder Toleranzen ändern.
- Höchstens 3 Korrekturen je Block, je ein Eintrag in `BDD3\SNIP\ergebnisse\KORREKTUREN_CL.md`.

**Anhalten und melden:**
- wenn eine Prüfung scheitert, die „Halt“ sagt;
- wenn eine nicht erlaubte Änderung nötig wäre;
- wenn ein C&L-Fehler nicht verhaltensneutral zu beheben ist;
- bei mehr als 3 Korrekturen in einem Block.

**Commit nach jedem Block:**
- Suite-Ordner (ohne `Instances`-Kopien, die `.gitignore` ausschließt), `STAND_CL.md`, `KORREKTUREN_CL.md`.
- Dateien über 90 MB nicht committen, aber in `STAND_CL.md` nennen.
- Vorher `git pull --no-rebase --no-edit`. Push siehe Abschnitt „Push“.

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. Freier Arbeitsspeicher: `Get-CimInstance Win32_OperatingSystem | Select FreePhysicalMemory` (Wert in KB). Den Wert
   in `STAND_CL.md` eintragen.
3. `$G repro_cl\vergleich.py --paper` gibt die Tabelle aus.
   - In der Spalte „aus den Dateien“ müssen stehen: 22.1 / 34.2 / 28.0, 0.8 / 5.9 / 3.0, 20/20, 163, 116 und 9/20,
     4534.
   - Sonst **Halt**: Dann fehlen C&L-Dateien.
4. `$G repro_cl\lauf.py --liste` nennt die Stufen r0 (3), r1 (12), r2 (60) und tab5 (20).

## Block 1: R0, Rauchtest (etwa 20 min)

Selbstkorrektur nur in `repro_cl\*.py`.

1. `$G repro_cl\lauf.py --stufe r0 --parallel 3`. Das sind BBC auf instance0_30 und instance0_50 sowie RstrMIP K = 20
   auf instance0_50 mit 900 s.
2. `$G repro_cl\vergleich.py ergebnisse\<R0-Suite>`.
3. **Prüfungen:**
   - 3 Rückgaben 0;
   - `URTEIL stufe=r0 bestanden=True`, d. h. LP-Schranke und Optimum treffen die C&L-Dateien. Sonst **Halt**.
4. **Befund festhalten:**
   - Zeit je RstrMIP-Runde gegen C&L (Zeile „erste Runden“; C&L: Runde 1 nach 361 s);
   - BBC-Zeiten gegen C&L (72 s bzw. 165 s);
   - höchster Speicher.
5. **Speicherregel für Block 3:**
   - S = 3 × höchster Speicher aus R0. Der Faktor 3 deckt das Wachstum des Masters über 60 min.
   - Parallelzahl P = min(60, ⌊0,8 · freier Speicher / S⌋).
   - P und die Rechnung in `STAND_CL.md` eintragen.
6. Commit und Push.

## Block 2: R1, je Budget instance0 (allein, etwa 2–2,5 h)

Selbstkorrektur nur in `repro_cl\*.py`.

1. Im eigenen Fenster starten: `$G repro_cl\lauf.py --stufe r1 --parallel 12`. Das sind 12 Aufträge:
   instance0_{30,50,70,90} × {bbc, rstrmip20, lbc}.
2. `$G repro_cl\vergleich.py ergebnisse\<R1-Suite>`.
3. **Prüfungen:**
   - 12 Rückgaben 0 (bei Abbruch einmal `--fortsetzen`);
   - (a) erfüllt, sonst **Halt**: Dann ist das Modell verschieden.
4. **(b) oder (c) verfehlt:** kein Halt. Den Befund festhalten:
   - welche Instanzen über der Schwelle liegen (`URTEIL`, `vergleich.json` → `urteil`);
   - die ersten Runden gegen C&L.
   Keine Parameter ändern.
5. Commit und Push.

## Block 3: R2, alle 20 Instanzen (allein, etwa 2–2,5 h)

Selbstkorrektur nur in `repro_cl\*.py`.

1. Im eigenen Fenster starten: `$G repro_cl\lauf.py --stufe r2 --parallel <P aus Block 1>`.
   - Das sind 60 Aufträge: 20 Instanzen × {bbc, rstrmip20, lbc}.
   - instance0 läuft hier bewusst noch einmal mit, damit alle 20 unter derselben Last messen.
2. `$G repro_cl\vergleich.py ergebnisse\<R2-Suite>`.
3. **Prüfungen:**
   - 60 Rückgaben 0 (einmal `--fortsetzen` erlaubt);
   - (a) erfüllt, sonst **Halt**.
   - (b) und (c) nur berichten.
4. Commit und Push.

## Block 4: Tab. 5, BBC ohne Presolve und Cuts (allein, etwa 1,5–4 h)

Selbstkorrektur nur in `repro_cl\*.py`.

1. Im eigenen Fenster starten: `$G repro_cl\lauf.py --stufe tab5 --parallel 20`.
   - Das sind 20 Aufträge `bbc5`: erst BBC wie in Tab. 4, dann derselbe B&C ohne Presolve und Cuts.
   - Je Lauf bis zu 2 × 7200 s.
2. `$G repro_cl\vergleich.py ergebnisse\<Tab5-Suite>`.
3. **Prüfungen:**
   - 20 Rückgaben 0;
   - `URTEIL stufe=tab5 bestanden=True`, sonst **Halt**.
   - Zahl gelöster Läufe ohne Presolve/Cuts nur berichten (C&L 9/20).
4. Commit und Push.

## Block 5: Bericht

`BDD3\SNIP\ergebnisse\BERICHT_CL.md` schreiben, nur berichten:
- **Je Stufe:** Suite, Rückgaben, URTEIL, Speicher, Dauer.
- **Tab. 1:** min / max / Ø eigen gegen Paper (0,8 / 5,9 / 3,0 %), dazu die Instanzen über der Schwelle.
- **Tab. 4:**
  - BBC: gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten gegen 20/20, 163, 116, 3348;
  - LBC gegen 20/20, 2333, 71, 1231;
  - Verhältnis LBC/BBC gegen 14,3.
- **Tab. 5:** BBC gegen 9/20 und ≥ 4534 s B&C; LBC gegen 20/20.
- **R1 gegen R2 auf instance0:** dieselben Aufträge unter verschiedener Last (Zeitfaktor).
- **Abweichungen und Korrekturen,** auch [C1].

Commit und Push.

## Push

Wie bei den bisherigen WS08-Paketen: Die WS08 pusht nach jedem Block selbst, ohne Rückfrage. Erst
`git pull --no-rebase --no-edit`, dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern
anhalten und melden.
