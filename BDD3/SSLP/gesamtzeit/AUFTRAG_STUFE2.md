# Auftrag für Claude auf der WS08: Gesamtzeit bis zum Optimum, Stufe 2 (SSLP, |S| = 50)

Stand 09.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“), soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Frage, Arme, Ablauf und Vorab-Regel: `reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe 2“.
- Code: `gesamtzeit/lauf.py` (Treiber, `--stufe 2`), Branch & Cut aus `kipppunkt/bnc.py`; die Wirte laufen unverändert.

## Ziel

`gesamtzeit.lauf alle --stufe 2` rechnet je Instanz (12 mit |S| = 50) drei Wirtsläufe: NLrb σ 0,1
(`reih_zent_b0.05_s0.1`, Orakel frisch, 4 Suchprozesse je Job), Lbb (`lg`) und RLS ohne Frühabbruch (`cl_regel`),
also 36 Jobs. Jeder Wirt rechnet bis zu seinem eigenen Ende (3.600 s Wirtsuhr), dann Branch & Cut nur an den festen
Schwellen aus Stufe 1 (NLrb 1 %, Lbb und RLS 0,25 %), am Ende (Lbb, RLS) und am Frühabbruch-Stand von RLS.
**Alle 36 Jobs starten gleichzeitig** (gleiche Last für alle Arme); alle 5 min läuft eine kurze Lastprobe
(`lastprobe.jsonl`).

**Dauer etwa 6–10 h** plus etwa 45 min Rauchtest. Belegung: 36 Wirtsprozesse mit 1 Thread und bis zu 12 × 4
Orakel-Suchprozesse. **Nichts anderes daneben starten.**

## Durchgehender Ablauf (Freigabe des Nutzers vom 09.12.2026)

**Alle Phasen laufen ohne Rückfrage nacheinander durch**, von Phase 0 bis Phase 3. Fehler im Ablauf behebst du selbst
nach den Regeln im nächsten Abschnitt und machst dann weiter. Anhalten und melden nur in den dort genannten Fällen.
Den Fortschritt hältst du in `gesamtzeit/laeufe/STAND_STUFE2.md` fest (je Phase: Beginn, Ende, Ergebnis,
Korrekturen).

## Selbstkorrektur bei Fehlern

**Erlaubt (ohne Rückfrage):** Fehler beheben, die den Ablauf stoppen oder den Bericht verhindern (Traceback,
Rückgabe ≠ 0, fehlende Datei, Windows-Besonderheiten wie Pfade, Kodierung, Prozessstart, Dateisperren), und zwar
**nur in `gesamtzeit/lauf.py`**. Die Korrektur darf den Ablauf reparieren, aber nicht ändern, was gemessen wird.

**Nicht erlaubt (dann anhalten und melden):**
- Arme, Instanzen, Schwellen, z*, Zeitlimits, B&C-Limit, Leiterregel, Belegung, Vorab-Regel oder Berichtsgrößen
  ändern;
- Dateien außerhalb von `gesamtzeit/lauf.py` ändern, insbesondere die Wirte (`sslp_wirte/*`, `reihung/*`,
  `mittel_cuts/*`, `netz_sslp/*`) und `kipppunkt/bnc.py`;
- einen Fehler „beheben“, indem ein Arm, ein Stand oder eine Prüfung übersprungen oder abgeschwächt wird (z. B. die
  LP-Prüfung der Stände ≤ 1e-6 oder die Prüfung `n_cuts` = Zeilen im Master);
- ein Fehler, der sich nur so beheben ließe, oder ein Fehler im Wirt, im Orakel oder in Gurobi (Lizenz, Speicher).
  Ausnahme: Bricht ein NLrb-Job mit einem Fehler im Orakel ab (wie in Stufe 1 einmal Gurobi-Status 9 in der λ*-Suche),
  wird er nach dem Ende des Treibers **einmal unverändert** mit `--fortsetzen` nachgerechnet (Entscheidung des
  Nutzers vom 08.12. für diesen Fall); erst ein zweiter Abbruch desselben Jobs wird gemeldet.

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
  `.venv-g10\Scripts\python.exe -c "from gesamtzeit.lauf import S50, STUFE2, Z50; print(len(S50), STUFE2, len(Z50))"`
  muss `12`, `{'reih_zent_b0.05_s0.1': [1.0], 'lg': [0.25, 'ende'], 'cl_regel': [0.25, 'ende', 'frueh']}` und `12`
  ausgeben.
- Läuft noch etwas anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)? Sind fast alle physischen
  Kerne und mindestens 64 GB Speicher frei? **Wenn nicht: anhalten und melden** (das ist kein Codefehler).

### Phase 1: Rauchtest (etwa 45 min)

Aus `BDD3\SSLP`, im selben Fenster:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 2 --instanzen sslp3_50_40_50 --zeit 300 --bnc-limit 300 --label rauch2
```

Bestanden, wenn:
- drei Zeilen „fertig … Rückgabe 0“;
- je Job in `stdout.log` „Master-Zeilen gesichert: …“ und je gerechnetem Stand eine Zeile „Stand … optimal nach … s“
  oder „Limit“ (Limit ist bei 300 s Wurzel normal);
- bei NLrb eine Zeile „Orakel-Cache: … Treffer, 0 Abweichungen, … neu gerechnet“;
- `lastprobe.jsonl` im Rauchordner hat mindestens einen Eintrag und `meta.json` den Schlüssel `jobzeiten`;
- der Bericht `.venv-g10\Scripts\python.exe -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_rauch2` läuft durch
  (Überschrift „Stufe 2“) und zeigt unter „Prüfungen“ die LP-Abweichung ≤ 1e-6 und, falls ein Stand gelöst wurde, die
  Abweichung vom Optimum ≤ 1e-4.

Danach den Ordner `gesamtzeit\laeufe\*_rauch2\` löschen (nicht committen) und **ohne Rückfrage mit Phase 2
weitermachen.**

### Phase 2: Lauf starten und begleiten

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --stufe 2' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: das PowerShell-Fenster (je Job „Start Wurzel …“ und „fertig … Rückgabe …“), `meta.json` (Rückgaben
  fortlaufend), je Job `stdout.log`, `staende.json` und `bnc.jsonl`, dazu `lastprobe.jsonl`.
- **Das Fenster nicht schließen.** Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand,
  kein Neustart.
- Nach etwa 30 min einmal die Last ansehen (Task-Manager): Liegt sie dauerhaft über etwa 50 % aller logischen Kerne
  oder ist der Speicher fast voll, in `STAND_STUFE2.md` und der Schlussmeldung nennen, nicht eingreifen.
- **Job mit Rückgabe ≠ 0:** Die anderen Jobs laufen weiter. **Kein zweiter Treiber, solange der erste läuft.**
  Ursache schon feststellen; wenn erlaubt, korrigieren (Abschnitt oben). Ist der Treiber fertig („Lauf fertig: …“),
  die betroffenen Jobs mit `--fortsetzen` nachrechnen (Befehl unten).
- **Treiber bricht ganz ab** (Fenster zu, Absturz, Stromausfall): einmal ohne Rückfrage mit `--fortsetzen`
  weitermachen; bricht er erneut ab, anhalten und melden.

Fortsetzen (aus `BDD3\SSLP`; Stufe, Instanzen und Arme kommen aus `meta.json`):

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.lauf alle --fortsetzen gesamtzeit\laeufe\<zeit>_stufe2' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Fertige Jobs (`bnc_fertig`) bleiben, gerechnete Stände bleiben; eine Wurzel ohne gültige `cuts.npz` rechnet von vorn
(NLrb aus seinem Orakel-Cache, die alten Ausgaben kommen nach `abgebrochen_<n>/`). In `STAND_STUFE2.md` festhalten:
Zeitpunkt, betroffene Jobs, Ursache, Zeitpunkt der Fortsetzung.

### Phase 3: Rückgabe (sobald alle 36 Jobs Rückgabe 0 haben)

- Den Bericht erzeugen (`.venv-g10\Scripts\python.exe -m gesamtzeit.lauf bericht gesamtzeit\laeufe\<zeit>_stufe2`);
  er schreibt `ERGEBNIS.md` in den Laufordner.
- Committen: den Laufordner `gesamtzeit/laeufe/<zeit>_stufe2/` (ohne `cuts.npz`, die `.gitignore` schließt sie aus; mit
  `orakel_cache.jsonl`, `lastprobe.jsonl` und `ERGEBNIS.md`), `gesamtzeit/laeufe/STAND_STUFE2.md` und, falls
  vorhanden, `gesamtzeit/KORREKTUREN.md`.
- Dem Nutzer melden: Rückgaben, Dauer, Korrekturen, Urteil G1 aus `ERGEBNIS.md`, Commit. **Pushen nach Rückfrage**
  (vorher `git pull`).
- Danach die `cuts.npz` auf der WS08 löschen.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Code-Änderungen nur nach „Selbstkorrektur bei Fehlern“; keine weiteren Rechenläufe außer Rauchtest, Lauf und
  Fortsetzungen.
- Nur die Dateien des Laufs und die Korrekturen committen. Vor jedem Push fragen.
