# Auftrag für Claude auf der WS08: Nachtlauf Netzbau (gestaffelt)

Stand 15.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Plan, Fragen und Regeln: `netz_sslp/NACHTLAUF_PLAN.md`. Dieser Auftrag setzt ihn Block für Block um.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebungen:
  - `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`;
  - `.venv-torch` (torch 2.8.0+cpu) nur für das Training.

## Gestaffelte Lieferung

Die Blöcke kommen nacheinander per `git pull`. Jeder Block hat unten eine Überschrift mit dem Status **bereit** oder
**folgt**.
- Nach jedem Block: `git pull`, dann den nächsten Block mit Status **bereit** ausführen.
- Steht der nächste Block noch auf **folgt**: alle 10 min `git pull`, höchstens 3 h lang. Während des Wartens nichts
  rechnen. Danach anhalten und melden.
- Reihenfolge: 0 → S1 → (M, T, Q) → O → S2 → Zusatz. Ein Block mit Zeitmessung (S1, O) läuft **allein**. Offline-Blöcke
  (M, T, Q) dürfen gemeinsam laufen.

## Nichts löschen

**Weder `cuts.npz` noch andere Dateien löschen**, auch nicht nach dem Push. Das gilt für alle Lauf- und Rauchordner.
Gelöscht wird nur, wenn der Nutzer es ausdrücklich sagt.

## Durchgehender Ablauf und Steuerung

Fortschritt in `netz_sslp/nacht/STAND.md`, je Block mit Beginn, Ende, Ergebnis, angewandter Regel und Korrekturen.

**Selbst entscheiden (erlaubt):**
- die in einem Block ausdrücklich freigegebenen Größen (z. B. Stichproben aus der Zeitprobe);
- Sieger nach den vorab festgelegten Regeln bestimmen und an die Folgeblöcke weitergeben (Eintrag in `STAND.md` mit
  den Zahlen);
- einen Zusatzblock überspringen, wenn der Zeitplan um mehr als 30 min zurückliegt;
- einen abgestürzten Job einmal fortsetzen.

**Selbstkorrektur** nur in den Dateien, die der jeweilige Block nennt:
- **erlaubt:** Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren);
- **nicht erlaubt:** Regeln, Schwellen, Arme, Ziele, Stände, Limits, Prüfungen ändern; neue Zellen oder Arme;
- höchstens 3 Korrekturen je Block, je ein Eintrag in `netz_sslp/nacht/KORREKTUREN.md`.

**Anhalten und melden**, wenn eine Prüfung scheitert, eine nicht erlaubte Änderung nötig wäre oder mehr als 3
Korrekturen in einem Block.

**Commit nach jedem Block** (Laufordner ohne `cuts.npz`, `STAND.md`, `KORREKTUREN.md`), vorher `git pull`.
**Push:** siehe Abschnitt „Push“ am Ende.

## Block 0: Stand prüfen (bereit, etwa 10 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. `cuts.npz` vorhanden und lesbar, je 12:
   - `gesamtzeit\laeufe\20261214-133813_s200_netz2\reih_zent_b0.05_netz_szen\<instanz>\cuts.npz`;
   - `gesamtzeit\laeufe\20261213-184607_freigabe_netz13\reih_zent_b0.05_netz_szen\<instanz>\cuts.npz`.

   Prüfbefehl aus `BDD3\SSLP`:
   ```powershell
   .venv-g10\Scripts\python.exe -c "from pathlib import Path; from gesamtzeit.lauf import cuts_ok; [print(q, sum(cuts_ok(p) for p in Path(q, 'reih_zent_b0.05_netz_szen').iterdir())) for q in ['gesamtzeit/laeufe/20261214-133813_s200_netz2', 'gesamtzeit/laeufe/20261213-184607_freigabe_netz13']]"
   ```
   Erwartet je Zeile `12`.
3. Vorhanden: `netz_sslp\nlrb_daten\20261210-120044\gen1*\zustaende.npz` (12), `netz_sslp\nlrb_labels\20261210-190747`,
   `netz_sslp\analyse_funktion\ystern\*.npz` (12), `netz_sslp\netz13\20261213-150129_netz13\modelle\szen_ohne_e3_F0.npz`.

**Fehlen `cuts.npz`:** S1 für die betroffene Quelle überspringen, in `STAND.md` vermerken, weiter.

## Block S1: Gewinn des Switch und Labels (bereit, Zeitmessung, etwa 1–1,5 h)

Werkzeug `gesamtzeit/switch_staende.py` (Verfahren im Kopf der Datei): B&C an dichten Ständen bis 2 % Lücke aus den
vorhandenen `cuts.npz`, keine neuen Wirtsläufe, B&C-Limit je Stand min(3.600, T_ref − Wirtszeit + 60) s. Selbstkorrektur
nur in `gesamtzeit/switch_staende.py`.

**S1a, gen (einige Minuten):**
```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle gesamtzeit\laeufe\20261213-184607_freigabe_netz13 --arme reih_zent_b0.05_netz_szen --pool 48 --label s1_gen
```

**S1b, |S| = 200 (etwa 1 h), danach im eigenen Fenster:**
```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle gesamtzeit\laeufe\20261214-133813_s200_netz2 --arme reih_zent_b0.05_netz_szen --pool 48 --label s1_s200' -WorkingDirectory <Pfad zu BDD3\SSLP>
```
Das Fenster nicht schließen; abmelden beendet den Lauf. Bei Rückgabe ≠ 0 einmal fortsetzen:
`… -m gesamtzeit.switch_staende alle --fortsetzen gesamtzeit\laeufe\<zeit>_s1_s200`.

**Bestanden**, wenn je Lauf:
- „Lauf fertig“ und in `ERGEBNIS.md` unter „Prüfungen“ alle Rückgaben 0;
- B&C-Optimum gegen z* höchstens 1e-6 relativ;
- `labels.json` vorhanden.

In `STAND.md` je Lauf festhalten: Zahl der Stände, Dauer, „Gewinn des besten Standes“ (Verhältnis) und die beste feste
Regel aus der Tabelle.

## Block M: Maß-Eichung (folgt)

## Block T: Matrix aus Trainingsebenen und Zielen (folgt)

## Block Q: Δ_j und Q̂ (folgt)

## Block O: Online gen12 (folgt)

## Block S2: Switch-Eingaben (folgt)

## Push

**Nutzerentscheid 15.12.2026:** Die WS08 pusht nach jedem Block selbst, ohne Rückfrage: erst `git pull --no-rebase
--no-edit`, dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern anhalten und melden.
