# Auftrag für Claude auf der WS08: Gesamtzeit bis zum Optimum, Stufe 1 (SSLP, |S| = 200)

Stand 07.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“), soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Frage, Arme, Ablauf und Vorab-Regeln: `reihung/PROTOKOLL.md`, Abschnitte „Hauptgröße Gesamtzeit …“ und „Lauf
  Gesamtzeit, Stufe 1“.
- Code: `gesamtzeit/lauf.py` (Treiber), Branch & Cut aus `kipppunkt/bnc.py`; die Wirte laufen unverändert.

## Ziel

`gesamtzeit.lauf alle --instanzen s200` rechnet je Arm und Instanz (6 Arme × 12 Instanzen mit |S| = 200 = 72 Jobs)
erst die Wurzel bis zu ihrem eigenen Ende, dann Branch & Cut ab den Ständen der Abbruchregel (ΔLB je Phase
< 0,25 / 0,5 / 0,75 / 1 / 1,5 / 2 %) und am Ende. Arme: NLrb σ 0,1 (`reih_zent_b0.05_s0.1`, Orakel-Cache aus
`reihung/laeufe/20261205-130106_s200`, wird beim Anlegen kopiert), NLrb σ 0,3 (`reih_zent_b0.05_s0.3`), NRLS σ 0,1
(`nrls_s0.1`), Lbb (`lg`), RLS mit Regel (`cl_regel`), RLS wie veröffentlicht (`cl`). Die drei Orakel-Arme rechnen ab
dem Ende des Caches bzw. von Anfang an neue λ*-Suchen.

**Dauer etwa 15–22 h** plus etwa 1–1,5 h Rauchtest. Belegung: höchstens 6 Orakel-Jobs gleichzeitig mit je bis zu 8
Suchprozessen, daneben höchstens 12 Jobs ohne Orakel, je Prozess 1 Thread (zusammen etwa 60 der 64 physischen
Kerne). **Nichts anderes daneben starten.**

## Neu ab 08.12.2026: Pause für einen anderen Lauf, dann beschleunigt fortsetzen (Nutzerentscheid)

**Dieser Abschnitt geht allem anderen vor.** Der Lauf `gesamtzeit/laeufe/20261207-205547_gesamtzeit` wird jetzt
angehalten. Danach läuft auf der WS08 ein anderer Lauf (eigener Auftrag). Erst wenn der fertig ist, geht dieser Lauf
weiter, mit 10 statt 6 Orakel-Jobs gleichzeitig. Alles ohne Rückfrage, Schritt für Schritt.

**Schritt 1: Pausieren (sofort).**
- `git pull` ist dafür unbedenklich: Die neue Fassung von `gesamtzeit/lauf.py` ändert nur den Wiederanlauf (siehe
  unten), nichts an Wirten, Ständen oder B&C. Neu startende Teilprozesse dürfen sie schon nutzen.
- Den Treiber finden:
  `Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'gesamtzeit.lauf alle' } | Select-Object ProcessId, CommandLine`
- Den Treiber mit allen Teilprozessen beenden (Wurzeln, B&C, Orakel-Suchprozesse): `taskkill /PID <ProcessId> /T /F`.
- Prüfen: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"` zeigt keinen Prozess dieses Laufs mehr. Übrige
  Prozesse aus `.venv-g10` (z. B. verwaiste Orakel-Suchprozesse) ebenfalls mit `taskkill /PID <id> /T /F` beenden.
  Das PowerShell-Fenster des Laufs darf danach geschlossen werden.
- In `gesamtzeit/laeufe/STAND.md` festhalten: Zeitpunkt der Pause, Zahl der Jobs mit `bnc_fertig`, welche Jobs
  gerade liefen.
- Am Laufordner nichts löschen oder verschieben (auch keine `cuts.npz`); nichts committen.

**Schritt 2: der andere Lauf.** Nach seinem eigenen Auftrag. Solange er läuft, diesen Lauf nicht fortsetzen.

**Schritt 3: Fortsetzen, sobald der andere Lauf fertig ist** (alle seine Prozesse beendet, seine Rückgabe erledigt).
Aus `BDD3\SSLP`:

```powershell
git pull
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --fortsetzen gesamtzeit\laeufe\20261207-205547_gesamtzeit --pool-orakel 10 --pool-wirt 2' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Was dabei passiert:
- Jobs mit `bnc_fertig` bleiben unberührt.
- Die bei der Pause laufenden Wurzeln rechnen von vorn. Die Orakel-Arme nehmen ihre Aufrufe bis zur Pause aus dem
  Cache (keine neuen λ*-Suchen bis dorthin); die alten Ausgaben kommen nach `abgebrochen_<n>/`.
- Ein bei der Pause laufender B&C-Stand wird neu gerechnet; fertige Stände (`bnc.jsonl`) bleiben.
- Der Job NLrb σ 0,1 / sslp3_50_40_200 (Rückgabe 1, Orakelfehler) wird **unverändert nachgerechnet**, wie vom
  Nutzer am 08.12. entschieden.
- Je Orakel-Job bleiben es bis zu 8 Suchprozesse; `meta.json` hält die neue Belegung unter `belegungen` fest.
- Neu im Code: Eine beim Stopp halb geschriebene `cuts.npz` zählt als fehlend (Wurzel neu); abgeschnittene Zeilen in
  `bnc.jsonl` und `orakel_cache.jsonl` werden übersprungen; beim Fortsetzen gelten Instanzen und Arme aus
  `meta.json`.

**Dauer nach der Fortsetzung etwa 15 h.** Nach etwa 30 min die Last ansehen: Liegt sie dauerhaft über etwa 50 % aller
logischen Kerne (mehr als die 64 physischen) oder ist der Speicher fast voll, in `STAND.md` und der Schlussmeldung
nennen, nicht eingreifen. Danach weiter wie in Phase 2 und Phase 3 unten. Die Pause zählt nicht als Abbruch im Sinne
von „Treiber bricht ganz ab“; die Regel „einmal ohne Rückfrage fortsetzen“ gilt ab der Fortsetzung neu.

## Durchgehender Ablauf (Freigabe des Nutzers vom 07.12.2026)

**Alle Phasen laufen ohne Rückfrage nacheinander durch**, von Phase 0 bis Phase 3. Fehler im Ablauf behebst du selbst
nach den Regeln im nächsten Abschnitt und machst dann weiter. Anhalten und melden nur in den dort genannten Fällen.
Den Fortschritt hältst du in `gesamtzeit/laeufe/STAND.md` fest (je Phase: Beginn, Ende, Ergebnis, Korrekturen).

## Selbstkorrektur bei Fehlern

**Erlaubt (ohne Rückfrage):** Fehler beheben, die den Ablauf stoppen oder den Bericht verhindern (Traceback,
Rückgabe ≠ 0, fehlende Datei, Windows-Besonderheiten wie Pfade, Kodierung, Prozessstart, Dateisperren), und zwar
**nur in `gesamtzeit/lauf.py`**. Die Korrektur darf den Ablauf reparieren, aber nicht ändern, was gemessen wird.

**Nicht erlaubt (dann anhalten und melden):**
- Arme, Instanzen, Gitter, Zeitlimits, B&C-Limit, Leiterregel, Belegung, Vorab-Regeln oder Berichtsgrößen ändern;
- Dateien außerhalb von `gesamtzeit/lauf.py` ändern, insbesondere die Wirte (`sslp_wirte/*`, `reihung/*`,
  `mittel_cuts/*`, `netz_sslp/*`) und `kipppunkt/bnc.py`;
- einen Fehler „beheben“, indem ein Arm, ein Stand oder eine Prüfung übersprungen oder abgeschwächt wird (z. B. die
  LP-Prüfung der Stände ≤ 1e-6 oder die Prüfung `n_cuts` = Zeilen im Master);
- ein Fehler, der sich nur so beheben ließe, oder ein Fehler im Wirt, im Orakel oder in Gurobi (Lizenz, Speicher).

**Vorgehen je Korrektur:**
1. Ursache am Traceback bzw. `stdout.log` des Jobs feststellen, kleinste Änderung in `gesamtzeit/lauf.py`.
2. In `gesamtzeit/KORREKTUREN.md` eintragen: Zeitpunkt, Phase, Fehler (Traceback-Auszug), Ursache, Änderung, warum
   sie die Messung nicht berührt.
3. Lokal committen (`gesamtzeit/lauf.py` und `gesamtzeit/KORREKTUREN.md`, Nachricht „Korrektur WS08: …“), nicht
   pushen.
4. Im Rauchtest: Rauchtest mit neuem Ordner von vorn (den fehlerhaften Rauchordner löschen). Im großen Lauf: siehe
   Phase 2.

**Höchstens 3 Korrekturen insgesamt.** Tritt danach noch ein Fehler auf: anhalten und melden.

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Aus `BDD3\SSLP`:
  `.venv-g10\Scripts\python.exe -c "from gesamtzeit.lauf import ARME, GITTER, QUELLE; print(ARME, GITTER, QUELLE.exists())"`
  muss die 6 Arme, `[0.25, 0.5, 0.75, 1.0, 1.5, 2.0]` und `True` ausgeben.
- Läuft noch etwas anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)? Sind fast alle physischen
  Kerne und mindestens 64 GB Speicher frei? **Wenn nicht: anhalten und melden** (das ist kein Codefehler).

### Phase 1: Rauchtest (etwa 1–1,5 h)

Aus `BDD3\SSLP`, im selben Fenster:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --instanzen sslp3_20_100_200 --zeit 300 --bnc-limit 300 --pool-orakel 3 --pool-wirt 3 --label rauch
```

Bestanden, wenn:
- sechs Zeilen „fertig … Rückgabe 0“;
- je Job in `stdout.log` „Master-Zeilen gesichert: …“ und je gerechnetem Stand eine Zeile „Stand … optimal nach … s“
  oder „Limit“ (Limit ist bei 300 s Wurzel normal);
- bei den Orakel-Armen eine Zeile „Orakel-Cache: … Treffer, … Abweichungen, … neu gerechnet“;
- der Bericht `.venv-g10\Scripts\python.exe -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_rauch` durchläuft
  und unter „Prüfungen“ die Abweichung vom Optimum ≤ 1e-4 (falls ein Stand gelöst wurde) und die LP-Abweichung ≤ 1e-6
  zeigt.

Meldet NLrb σ 0,1 Abweichungen im Cache, ist das kein Fehler (der Lauf rechnet dann mehr neue λ*-Suchen und dauert
länger); in `STAND.md` und in der Schlussmeldung nennen, weitermachen.

Danach den Ordner `gesamtzeit\laeufe\*_rauch\` löschen (nicht committen) und **ohne Rückfrage mit Phase 2
weitermachen.**

### Phase 2: Lauf starten und begleiten

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --instanzen s200 --label gesamtzeit' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: das PowerShell-Fenster (je Job „Start Wurzel …“ und „fertig … Rückgabe …“), `meta.json` (Rückgaben
  fortlaufend), je Job `stdout.log`, `staende.json` und `bnc.jsonl`.
- **Das Fenster nicht schließen.** Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand,
  kein Neustart.
- Nach etwa 30 min einmal die Last ansehen (Task-Manager): Liegt die CPU-Auslastung dauerhaft bei 100 % aller
  logischen Kerne oder ist der Speicher fast voll, in `STAND.md` und der Schlussmeldung nennen (nicht eingreifen).
- **Job mit Rückgabe ≠ 0:** Die anderen Jobs laufen weiter. **Kein zweiter Treiber, solange der erste läuft** (er
  würde laufende Jobs doppelt starten). Ursache schon feststellen; wenn erlaubt, korrigieren (Abschnitt oben). Ist der
  Treiber fertig („Lauf fertig: …“), die betroffenen Jobs mit `--fortsetzen` nachrechnen (Befehl unten).
- **Treiber bricht ganz ab** (Fenster zu, Absturz, Stromausfall): einmal ohne Rückfrage mit `--fortsetzen`
  weitermachen; bricht er erneut ab, anhalten und melden.

Fortsetzen (aus `BDD3\SSLP`):

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --fortsetzen gesamtzeit\laeufe\<zeit>_gesamtzeit' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Fertige Jobs (`bnc_fertig`) bleiben, gerechnete Stände bleiben; eine Wurzel ohne `cuts.npz` rechnet von vorn
(Orakel-Arme aus ihrem Cache, die alten Ausgaben kommen nach `abgebrochen_<n>/`). In `STAND.md` festhalten:
Zeitpunkt, betroffene Jobs, Ursache, Zeitpunkt der Fortsetzung.

### Phase 3: Rückgabe (sobald alle 72 Jobs Rückgabe 0 haben)

- Den Bericht zur Kontrolle erzeugen (`.venv-g10\Scripts\python.exe -m gesamtzeit.lauf bericht
  gesamtzeit\laeufe\<zeit>_gesamtzeit`); er schreibt `ERGEBNIS.md` in den Laufordner.
- Committen: den Laufordner `gesamtzeit/laeufe/<zeit>_gesamtzeit/` (ohne `cuts.npz`, die `.gitignore` schließt sie
  aus; mit `orakel_cache.jsonl` und `ERGEBNIS.md`), `gesamtzeit/laeufe/STAND.md` und, falls vorhanden,
  `gesamtzeit/KORREKTUREN.md`.
- Dem Nutzer melden: Rückgaben, Dauer, Korrekturen (mit Verweis auf `KORREKTUREN.md`), Cache-Abweichungen, Commit.
  **Pushen nach Rückfrage** (vorher `git pull`).
- Danach die `cuts.npz` auf der WS08 löschen.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Code-Änderungen nur nach „Selbstkorrektur bei Fehlern“; keine weiteren Rechenläufe außer Rauchtest, Lauf und
  Fortsetzungen.
- Nur die Dateien des Laufs und die Korrekturen committen. Vor jedem Push fragen.
