# Auftrag für Claude auf der WS08: Nachtlauf Netzbau (gestaffelt)

Stand 15.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Plan, Fragen und Regeln: `netz_sslp/NACHTLAUF_PLAN.md`. Dieser Auftrag setzt ihn Block für Block um.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebungen:
  - `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`;
  - `.venv-torch` (torch 2.8.0+cpu) nur für das Training.

## Gestaffelte Lieferung

**Stand 15.12. abends: M, T, Q, O und S2 werden auf dem Mac noch ergänzt. Bis sie wieder auf bereit stehen, nach S1
warten (alle 10 min `git pull`, höchstens 3 h).**


Die Blöcke kommen nacheinander per `git pull`. Jeder Block hat unten eine Überschrift mit dem Status **bereit** oder
**folgt**.
- Nach jedem Block: `git pull`, dann den nächsten Block mit Status **bereit** ausführen.
- Steht der nächste Block noch auf **folgt**: alle 10 min `git pull`, höchstens 3 h lang. Während des Wartens nichts
  rechnen. Danach anhalten und melden.
- Reihenfolge: 0 → S1 → (M, T) → O → S2 → Zusatz (Q entfällt, siehe unten). Ein Block mit Zeitmessung (S1, O) läuft **allein**. Offline-Blöcke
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

## Blöcke M und T: Maß-Eichung und Trainingsmatrix (folgt, wird um T3, τ/κ, Typ 4a und T4 ergänzt)

M und T teilen sich Werkzeug und Bewertung: `netz_sslp/nacht_t.py` (Treiber, `.venv-g10`), `netz_sslp/hoehe.py`
(exakte Höhen, Gurobi) und `netz_sslp/hoehe_torch.py` (Training, `.venv-torch`). Verfahren, Ziele und Regeln stehen in
den Dateiköpfen. Selbstkorrektur nur in diesen drei Dateien.

**Abweichungen vom Plan (Entscheid Mac, 15.12., mit Grund):**
- Eine Zelle je Ebene und Ziel: τ = 0,1 und κ = 0,5 fest statt innerer Wahl (halbiert die Trainings; die Wahl von τ
  ändert die Rangfolge der Ziele kaum, die Frage ist „trägt es überhaupt“).
- B+p entfällt: der Kernpunkt braucht je Zustand ein eigenes Orakel (nicht billig).
- S′ entfällt: die Frage „Label verrauscht?“ beantwortet die Ebene U (ganz ohne Label) direkter.
- Typ 4a und T5 (GRU) entfallen: λ der letzten Cuts und ΔLB stecken schon in den Merkmalsfamilien D und E7.
- MC-Dropout entfällt: Netz 2 hat kein Dropout; T6 nur mit 5 Saaten.
- Die Anker sind fast immer fraktional (LP-Master). Nenner der relativen Höhe am Anker ist deshalb die Orakelhöhe h*,
  an ŷ_next die Orakelhöhe des nächsten Zustands; gültig ist ein Punkt nur mit Nenner > 1e-4 · |Q|.

Alle Befehle aus `BDD3\SSLP`, vorher `$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"`.
`$T` = der von Schritt 1 ausgegebene Ordner `netz_sslp\nacht\<zeit>_T`.

1. **Datenbau (wenige Minuten):**
   ```powershell
   .venv-g10\Scripts\python.exe -m netz_sslp.nacht_t vorbereiten --prozesse 56
   ```
   Erwartet: „22797 Zustände, gültig je Punkt [≈0,9, ≈0,5, ≈0,88]“.
2. **Zeitprobe (etwa 1 min):** `.venv-g10\Scripts\python.exe -m netz_sslp.nacht_t zeitprobe $T --prozesse 56`
3. **Runden (etwa 1–1,5 h):** 6 Zellen (SU-A, SU-B, SU-C, U-A, U-B, U-C) × 3 Faltungen = 18 Trainings je Runde,
   dazwischen Nachschärfen mit exakten MILPs. Die Zahl je Training setzt das Werkzeug aus der Zeitprobe (Budget
   3.600 s Wandzeit insgesamt, 200–1.500). Im eigenen Fenster:
   ```powershell
   Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m netz_sslp.nacht_t runden <T> --torch-python .venv-torch\Scripts\python.exe --runden 6 --prozesse 56 --threads 3 *> <T>\runden.log' -WorkingDirectory <Pfad zu BDD3\SSLP>
   ```
   Fortsetzen nach Absturz: derselbe Befehl (fertige Runden stehen in `runden.jsonl`).
4. **Bewertung M + T (etwa 20–40 min):**
   `.venv-g10\Scripts\python.exe -m netz_sslp.nacht_t bewerten $T --torch-python .venv-torch\Scripts\python.exe --prozesse 56`,
   dann `… nacht_t bericht $T`. Ergebnis in `$T\ERGEBNIS.md` und `$T\entscheid.json`: Leitmaß nach Regel M, Sieger je
   Ebene und „trägt offline“ nach Regel T.
5. **T6 Ensemble (etwa 15 min):** `… nacht_t ensemble $T --torch-python .venv-torch\Scripts\python.exe --prozesse 56`,
   dann Schritt 4 noch einmal (bewerten, bericht). Der Bericht bekommt den Abschnitt „T6“.

**Bestanden**, wenn `ERGEBNIS.md` alle Arme enthält (Bezug: szen_ohne_e3, k37, gnn, kern, lam_stern, sigma0.1, sigma0.3;
6 Zellen; ensemble), λ* am Anker h = 1,000 hat und keine Spalte durchgehend `nan` ist. In `STAND.md`: Leitmaß mit ρ,
Sieger SU und U mit Wert, relativ zu Netz 2 und „trägt offline“, Kalibrierung ρ.

## Block Q: Δ_j und Q̂ (folgt, wird doch gebaut)

Entscheid Mac 15.12.: Die Anker sind in 96–100 % der Zustände fraktional (LP-Master, heute gemessen). Das exakte Δ_j
(Anlage j am Anker umkippen) ist dort nicht definiert, die Torregel Q (Q2 nur nach Q1) kann also nicht greifen. Δ_j aus
Q̂ an fraktionalen Punkten ist eine Bauentscheidung für morgen. Nach M und T direkt weiter mit O.

## Block O: Online gen12 (folgt)

Erst nach M und T (braucht `$T\entscheid.json`). Selbstkorrektur nur in `netz_sslp/nacht_t.py` und im Abschnitt
„Nachtlauf Block O“ von `gesamtzeit/lauf.py`.

1. `.venv-g10\Scripts\python.exe -m netz_sslp.nacht_t o_vorbereiten $T` schreibt `$T\online\modelle.json` und gibt
   den Befehl aus (auch in `$T\online\befehl.txt`). Arme: Netz 2 überwacht, Sieger SU, Sieger U, Lbb, je mit den
   Faltungsmodellen wie im Freigabelauf. Die Sieger stehen auch dann im Lauf, wenn sie offline nicht tragen.
2. Den ausgegebenen Befehl mit `.venv-g10\Scripts\python.exe` im eigenen Fenster starten (Start-Process wie in S1).
3. Danach `… nacht_t o_bericht gesamtzeit\laeufe\<zeit>_nacht_O` → `REGEL_O.md`.

**Regel O (Nutzer 15.12.):** Ein Arm trägt online, wenn Arm / Netz 2 überwacht ≤ 0,90 (SGM, Gesamtzeit KP 0,5 %) und
≥ 7/12 schneller. `cuts.npz` bleiben stehen (für S2).

## Block S2: Switch-Eingaben (folgt)

Selbstkorrektur nur in `gesamtzeit/switch_lernen.py` und `gesamtzeit/switch_staende.py`.
1. **Dichte Stände der Online-Sieger aus O** (Zeitmessung, läuft allein, etwa 30 min): je Arm aus O, der nicht Lbb ist,
   ```powershell
   .venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle gesamtzeit\laeufe\<zeit>_nacht_O --arme <netz-arme aus O, kommagetrennt> --pool 48 --label s1_O
   ```
2. **Gelernte Regel** (offline, wenige Minuten) über alle S1-Läufe:
   ```powershell
   .venv-g10\Scripts\python.exe -m gesamtzeit.switch_lernen gesamtzeit\laeufe\<zeit>_s1_gen gesamtzeit\laeufe\<zeit>_s1_s200 gesamtzeit\laeufe\<zeit>_s1_O
   ```
   Ergebnis `netz_sslp\nacht\S2_<zeit>\ERGEBNIS.md`: logistische Regression und Baum (leave-one-instance-out) gegen
   KP 0,5 %, die beste feste Regel und den besten Stand. Beschreibend, keine Regel.

In `STAND.md`: je Quelle das Verhältnis gelernt / KP 0,5 % und gelernt / bester Stand.

## Zusatz (nach S2, nur bei Zeit, in dieser Reihenfolge)

- T4 GNN: entfällt als eigener Block (braucht eine GNN-Fassung des Höhentrainings, morgen).
- Bericht: `netz_sslp\nacht\BERICHT.md` mit je Block 3–5 Sätzen und den Kernzahlen aus `STAND.md`.

## Push

**Nutzerentscheid 15.12.2026:** Die WS08 pusht nach jedem Block selbst, ohne Rückfrage: erst `git pull --no-rebase
--no-edit`, dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern anhalten und melden.
