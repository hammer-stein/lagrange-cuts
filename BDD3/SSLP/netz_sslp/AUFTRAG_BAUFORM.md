# Auftrag für Claude auf der WS08: Bauform-Lauf U-B und Schlusslauf

Stand 17.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Sofort beginnen.**

**Grundlagen:**
- **Plan und Regeln:** `netz_sslp/PLAN_BAUFORM.md`, vom Nutzer beschlossen.
- **Verfahren:** im Kopf von `netz_sslp/bauform.py`. Online-Läufe `gesamtzeit/lauf.py`, Stufe 8 und 9. Orakel `gesamtzeit/orakel_staende.py --frisch`.
- **Regeln** wie in `netz_sslp/AUFTRAG_BNC.md` (Nichts löschen, Selbst entscheiden, Selbstkorrektur, Anhalten, Commit, Push), soweit dieser Auftrag nichts anderes sagt.
- **Fortschritt** in `netz_sslp/nacht/STAND_BAUFORM.md`: je Block Beginn, Ende, Ergebnis, Korrekturen.
- **Korrekturen** in `netz_sslp/nacht/KORREKTUREN_BAUFORM.md`.

**Kurzform:**
- `$G` = `.venv-g10\Scripts\python.exe`
- `$B` = `$G -m netz_sslp.bauform`
- `$TP` = `.venv-torch\Scripts\python.exe`
- Alle Befehle aus `BDD3\SSLP`.

**Rauchtest auf dem Mac (17.12.), alles mit Rückgabe 0. Die Rauchordner liegen nicht im Repo.**
- vorbereiten mit `daten_h` (F 35 Spalten);
- Zwilling auf allen 22.797 Lernzuständen, größte Abweichung 4,8e-7;
- Köpfe A–D mit Saat 1, 2 Runden zu 1 Epoche;
- modelle, mit T7 numpy = torch auch für szen0 und Verlauf;
- Stufe 8 auf gen201 (5 Arme, Wirt 120 s);
- Bericht;
- T3 (Saat 1, Nachschärfen auf 20 Zustände gekürzt), Stufe 8 mit `modelle_t3.json`, bericht_t3;
- schluss mit `--t3`;
- Stufe 9 auf gen301 (U-B, RLS, Lbb);
- Orakel `--frisch`;
- Schlussbericht.

**Dauer zusammen etwa 9–12 h.** Die Blöcke laufen nacheinander, nichts läuft parallel zu einem Zeitmesslauf.

## Nichts löschen

Wie in `AUFTRAG_BNC.md`: **weder `cuts.npz` noch andere Dateien löschen**, auch nicht nach dem Push.

## Selbst entscheiden und Selbstkorrektur

**Selbst entscheiden (erlaubt):**
- den Rückfall eines Kopfs auf Durchgang 1 (macht `$B modelle` selbst);
- die Wahl der Bauform nach der vorab festgelegten Regel (macht `$B bericht` selbst, `$B t3` übernimmt sie);
- den Entscheid über T3 nach der vorab festgelegten Regel (macht `$B bericht_t3` selbst, `$B schluss` übernimmt ihn);
- einen abgestürzten Job einmal fortsetzen (`--fortsetzen`).

**Selbstkorrektur:**
- Nur in den Dateien, die der jeweilige Block nennt.
- Nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren).
- Nicht erlaubt: Regeln, Grenzen, Schranken, Epochen, Runden, Saaten, Arme, Instanzen, Limits, Tests ändern.
- Höchstens 3 Korrekturen je Block.

**Anhalten und melden**, wenn eine Prüfung scheitert oder eine nicht erlaubte Änderung nötig wäre.

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. T-Lauf `netz_sslp\nacht\20261216-005905_T\` ist vollständig: `punkte.npz`, `sk.npy`, `zeitprobe.json`, `runden.jsonl`, `cache\` (12 Dateien).
3. `netz_sslp\netz13\20261213-150129_netz13\daten.npz` und `netz_sslp\nlrb_daten\20261210-120044\gen101_20_100_50\zustaende.npz` (und die übrigen 11 Instanzen) liegen vor.
4. Aus Nachtlauf 2 liegen vor:
   - `netz_sslp\nacht\20261216-225824_N2\modelle\szen_8_s3.npz`, `szen_12_s3.npz`, `online\U-B.npz`;
   - `gesamtzeit\laeufe\20261217-000211_nacht2_O\reih_zent_b0.05_netz_szen_U-B\` mit 12 Instanzordnern, je mit `bnc.jsonl` (für die Eichung).
5. `$TP -c "import torch; print(torch.__version__)"` läuft.

## Block 1: Training (etwa 1–2,5 h)

Selbstkorrektur nur in `netz_sslp/bauform.py`, `netz_sslp/hoehe_torch.py`, `netz_sslp/nacht_t.py`.

1. `$B vorbereiten` legt `netz_sslp\nacht\<zeit>_BF` an (unten `<L>`), einschließlich `<L>\daten_h\daten.npz` (F mit 35 Spalten).
2. `$B zwilling <L>` prüft alle Lernzustände.
   - **Prüfung:** Die Ausgabe endet mit „ok“, `<L>\zwilling.json` hat `"ok": true`.
   - Sonst **anhalten und melden**, ohne Korrektur: Dann wären die Online-Eingaben der Arme B und D falsch.
3. `$B koepfe <L> --torch-python $TP --prozesse 60 --threads 2`.
   - 12 Köpfe (A–D × Saaten 1–3) × 2 Durchgänge = 24 Trainings je Runde.
   - 6–20 Runden zu etwa 6–7 min.
   - Ergebnis `<L>\koepfe.json`, `<L>\runden_bf.jsonl`.
4. `$B modelle <L>` erzeugt `<L>\TRAINING_BF.md`, `<L>\training\*.svg`, `<L>\online\modelle.json` (9 Arme) und `<L>\online\befehl.txt`.
5. **Prüfungen:**
   - `TRAINING_BF.md` ist vorhanden, alle 12 Köpfe haben ein Endmodell.
   - Verfehlte Schranken sind **kein** Grund zum Anhalten, weil der Rückfall automatisch läuft. Sie werden aber in `STAND_BAUFORM.md` mit den Zahlen genannt.
6. Rauchtest O (etwa 5 min):
   `$G -m gesamtzeit.lauf alle --stufe 8 --netz13 <L> --zeit 120 --bnc-limit 120 --instanzen gen201_20_100_50 --pool-wirt 12 --label bauform_O_rauch`
   - Erwartet: alle 9 Rückgaben 0, in jedem Ordner `bnc.jsonl` mit `paper`.
7. Commit und Push:
   - `<L>` **ohne** `punkte.npz`, `sk.npy` (Kopien aus dem T-Lauf), `daten_h\` (groß, jederzeit neu erzeugbar) und `cache\`;
   - dazu `STAND_BAUFORM.md`.

## Block 2: Stufe 8 online auf gen201–212 (Zeitmessung, allein, etwa 1,5–2 h)

Selbstkorrektur nur im Abschnitt „Start“ von `gesamtzeit/lauf.py` und in `netz_sslp/netz13_online.py`.

1. Den Befehl aus `<L>\online\befehl.txt` mit `$G` statt `python` im eigenen Fenster starten (9 Arme × 12 Instanzen, `--pool-wirt 60`, Label `bauform_O`). Unten heißt dieser Lauf `<O8>`.
2. **Prüfungen:**
   - alle 108 Rückgaben 0 (`<O8>\meta.json`, „rueckgaben“);
   - `cuts.npz` und `bnc_fertig` in jedem Arm-/Instanzordner.
3. Commit und Push (ohne `cuts.npz`).

## Block 3: Entscheid Stufe 1+2 (wenige Minuten)

Selbstkorrektur nur im Abschnitt „Bericht“ und „Schlusslauf“ von `netz_sslp/bauform.py`.

1. `$B bericht <O8>` erzeugt `<O8>\ERGEBNIS_BAUFORM.md` und `<O8>\ergebnis_bauform.json` (Eichung, Schritt 1 Attention, Schritt 2 Verlauf, gewählte Bauform).
2. In `STAND_BAUFORM.md` festhalten: Eichung (r, g), beide Schritte mit Verhältnis und „schneller“, gewählte Bauform.
3. Commit und Push.

## Block 4: Stufe 3, T3 auf dem Sieger (etwa 1,5–2 h, Online-Teil allein)

Selbstkorrektur nur in `netz_sslp/bauform.py`, `netz_sslp/hoehe_torch.py`, `netz_sslp/nacht_t.py` und im Abschnitt „Start“ von `gesamtzeit/lauf.py`.

1. `$B t3 <O8> --torch-python $TP --prozesse 60 --threads 4`.
   - 3 Modelle (Sieger, Saaten 1–3), 3 Runden: 0 Epochen und Nachschärfen aller Lernzustände, 1 Epoche und Nachschärfen aller Lernzustände, 1 Epoche.
   - Etwa 20–30 min (erster Nachtlauf: 70.000 MILPs in etwa 8,5 min je Runde).
   - Ergebnis `<L>\online\modelle_t3.json` (4 Arme), `<L>\online\befehl_t3.txt`, `<L>\t3_bf.jsonl`, `<L>\t3_pruefziel.json`.
2. Den Befehl aus `<L>\online\befehl_t3.txt` mit `$G` statt `python` im eigenen Fenster starten (48 Jobs, Label `bauform_T3`). Unten heißt dieser Lauf `<O3>`.
3. **Prüfungen:** alle 48 Rückgaben 0; `cuts.npz` und `bnc_fertig` überall.
4. `$B bericht_t3 <O3> --o8 <O8>` erzeugt `<O3>\ERGEBNIS_T3.md` und `<O3>\ergebnis_t3.json` (T3 bleibt oder fällt weg).
5. `$B schluss <O8> --t3 <O3>` erzeugt `<L>\online\modelle_schluss.json` (gewählte Bauform, mit T3 falls es bleibt, Saaten 1–3) und `<L>\online\befehl_schluss.txt`.
6. In `STAND_BAUFORM.md` festhalten: T3-Verhältnis, „schneller“, Entscheid, Arme des Schlusslaufs.
7. Commit und Push (`<L>` wie in Block 1 ohne die großen Dateien; `<O3>` ohne `cuts.npz`).

## Block 5: Schlusslauf online auf gen301–324 (Zeitmessung, allein, etwa 2–2,5 h)

Selbstkorrektur nur im Abschnitt „Start“ von `gesamtzeit/lauf.py` und in `netz_sslp/netz13_online.py`.

1. Den Befehl aus `<L>\online\befehl_schluss.txt` mit `$G` statt `python` im eigenen Fenster starten (gewählte Bauform mit 3 Saaten plus RLS und Lbb, je 24 Instanzen, `--pool-wirt 60`, Label `schluss_O`). Unten heißt dieser Lauf `<O9>`.
2. **Prüfungen:**
   - alle 120 Rückgaben 0;
   - `cuts.npz` und `bnc_fertig` in jedem Arm-/Instanzordner.
3. Commit und Push (ohne `cuts.npz`).

## Block 6: Orakel frisch (allein, etwa 1,5–2,5 h)

Selbstkorrektur nur in `gesamtzeit/orakel_staende.py`.

1. Im eigenen Fenster starten:
   `$G -m gesamtzeit.orakel_staende alle <O9> --frisch --pool 60 --label schluss_orakel`
   Unten heißt dieser Lauf `<OR>`.
2. **Prüfungen** (`<OR>\ERGEBNIS_ORAKEL.md`, Abschnitt „Prüfungen“):
   - Rückgaben ≠ 0: 0;
   - Nachmessung fehlt: 0;
   - Nachmessung nicht gelöst: 0, sonst nennen.
3. Commit und Push.

## Block 7: Schlussbericht (etwa 0,5 h)

Selbstkorrektur nur im Abschnitt „Schlusslauf“ von `netz_sslp/bauform.py`.

1. `$B schluss_bericht <O9> --orakel <OR>` erzeugt `<O9>\ERGEBNIS_SCHLUSS.md` und `<O9>\ergebnis_schluss.json`.
2. `netz_sslp\nacht\BERICHT_BAUFORM.md` schreiben, nur berichten:
   - Training (Schranken, R*, Rückfälle);
   - Zwilling;
   - Stufe 1+2 (Eichung, Entscheid, Kontrolle, Saatenspanne);
   - Stufe 3 (T3: Prüfziel je Runde, Verhältnis, Entscheid);
   - Schlusslauf je Saat und gemittelt, gegen RLS und Lbb, für Paper-Regel und Orakel, mit schlechtester Saat;
   - Last (`lastprobe.jsonl` der Läufe);
   - Abweichungen.
3. Die `cuts.npz` von `<O9>` mit `git add -f` committen (5 Arme × 24 = 120 Dateien). Ist das zusammen über 300 MB, statt dessen nur die drei U-B-Arme committen und den Rest in `STAND_BAUFORM.md` vermerken.
4. Commit und Push.

## Push

Wie in `AUFTRAG_BNC.md`: Die WS08 pusht nach jedem Block selbst, ohne Rückfrage. Erst `git pull --no-rebase --no-edit`, dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern anhalten und melden.
