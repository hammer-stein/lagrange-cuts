# Auftrag für Claude auf der WS08: NLrb auf den 12 Instanzen mit |S| = 200 (SSLP)

Stand 05.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“).
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Verfahren, Arme, Regeln, Staffelung und Wiederanlauf: `reihung/PROTOKOLL.md`, Abschnitt „Lauf |S| = 200“.
- Code: `reihung/lauf.py` (Treiber), `reihung/wirt.py`, `reihung/orakel_r.py`; RLS und Lbb über
  `mittel_cuts/baseline.py`.

## Ziel

Ein Lauf ohne Zwischenfreigabe; der Nutzer hat ihn vorab freigegeben. `reihung.lauf alle --instanzen s200` rechnet die
12 Instanzen mit |S| = 200 mit je 5 Armen (`cl`, `lg`, `reih_zent_b0.05_s0`, `reih_zent_b0.05_s0.1`,
`zykl_zent_b0.05_s0.1`). Höchstens 4 Instanzen laufen gleichzeitig, je Instanz alle 5 Arme zusammen; die nächste
Instanz startet, sobald eine fertig ist. NLrb-Arme enden bei 1 % Lücke oder 12 h Wandzeit, alle Arme spätestens nach
3.600 s Wirtsuhr.

**Dauer etwa 15–25 h.** Belegung: bis zu 4 × (5 Wirte + 3 × 8 Orakel) = 116 Prozesse, davon höchstens 96 Orakelsuchen
gleichzeitig. **Nichts anderes daneben starten.**

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Aus `BDD3\SSLP`:
  `.venv-g10\Scripts\python.exe -c "from reihung.lauf import S200, ARME_200, konfig; print(len(S200), ARME_200, konfig('zykl_zent_b0.05_s0.1', 1))"`
  muss `12`, die 5 Arme und eine Konfiguration mit `'reihung': False, 'suche': 'zentriert', 'beta': 0.05` ausgeben.
- Läuft noch etwas anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)? Sind fast alle physischen
  Kerne frei und mindestens 64 GB Speicher frei? Wenn nicht: nicht starten, sondern melden.

### Phase 1: Rauchtest mit Wiederanlauf (etwa 45–60 min)

Aus `BDD3\SSLP`, im selben Fenster:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m reihung.lauf alle --instanzen sslp3_20_100_200 --arme lg,reih_zent_b0.05_s0.1,zykl_zent_b0.05_s0.1 --zeit 300 --wand 1200 --pool 8 --ziel 1 --rauch-abbruch 3 --label rauch
```

Die Wirtsuhr von 300 s ist nötig, weil der Aufbau des inneren Modells (ein MILP je Szenario, 200 Szenarien) unter
kürzeren Grenzen abbricht; die NLrb-Arme enden nach 20 min Wandzeit.

Erwartet: `lg` mit Rückgabe 0; die beiden NLrb-Arme brechen nach 3 Orakelaufrufen ab (Rückgabe ungleich 0, in
`stdout.log` „Rauchtest: Abbruch nach 3 neu gerechneten Orakelaufrufen“). Dann fortsetzen (Ordnername aus der ersten
Ausgabezeile):

```powershell
.venv-g10\Scripts\python.exe -m reihung.lauf alle --fortsetzen reihung\laeufe\<zeit>_rauch
```

Erwartet:
- Beide NLrb-Arme mit Rückgabe 0; in ihrer `stdout.log` nach „=== Fortsetzung“: „Wiederanlauf: 3 Orakelaufrufe im
  Cache“ und am Ende „Orakel-Cache: 3 Treffer, 0 Abweichungen, … neu gerechnet“ und „fertig: LB …“.
- Der Pfad ist derselbe. Prüfen:

  ```powershell
  .venv-g10\Scripts\python.exe -c "import json,glob; [print(d, (lambda a,b: a==b[:len(a)])([json.loads(l)['lb'] for l in open(d+'/abgebrochen_1/verlauf.jsonl')], [json.loads(l)['lb'] for l in open(d+'/verlauf.jsonl')])) for d in glob.glob('reihung/laeufe/*_rauch/*_zent_*/sslp3_20_100_200')]"
  ```

  muss für beide Arme `True` ausgeben (die Schranken des abgebrochenen Versuchs sind der Anfang der Schranken nach dem
  Fortsetzen). Hat der abgebrochene Versuch noch keine Zeile in `verlauf.jsonl`, ist das ebenfalls `True`; dann
  zählt die Zeile „0 Abweichungen“.

Danach den Ordner `reihung\laeufe\*_rauch\` löschen (nicht committen).

**Wenn der Rauchtest so aussieht, ohne Rückfrage mit Phase 2 weitermachen.** Bei einem Fehler nicht starten, sondern
melden.

### Phase 2: Lauf starten

Damit die Lizenz sicher ankommt, die Variable im aufrufenden Fenster setzen und dann starten (das neue Fenster erbt
sie):

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m reihung.lauf alle --instanzen s200 --label s200' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: das PowerShell-Fenster (je gestarteter Instanz eine Zeile „Start …“, je fertigem Arm eine Zeile mit
  Rückgabe), `meta.json` (Rückgaben fortlaufend) und je Arm `stdout.log` und `verlauf.jsonl`.
- **Das Fenster nicht schließen.** Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand,
  kein Neustart.
- Bricht ein Arm ab, laufen die anderen weiter. Nicht selbst neu starten, sondern melden.
- Nach etwa 30 min einmal die Last ansehen (Task-Manager): Liegt die CPU-Auslastung dauerhaft bei 100 % aller logischen
  Kerne, dem Nutzer melden (nicht eingreifen).

### Wenn der Lauf abbricht (Fenster zu, Neustart, Stromausfall)

Nicht von vorn starten. Erst dem Nutzer melden; nach seiner Freigabe aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m reihung.lauf alle --fortsetzen reihung\laeufe\<zeit>_s200' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Fertige Arme (mit `ergebnis.json`) bleiben, die übrigen rechnen von vorn; das Orakel antwortet aus dem Cache, verloren
geht nur die Wirtszeit. In `STAND.md` im Laufordner festhalten: Zeitpunkt des Abbruchs, betroffene Arme, Zeitpunkt der
Fortsetzung, und je Arm die Zeile „Orakel-Cache: … Treffer, … Abweichungen“ (Abweichungen müssen 0 sein).

### Phase 3: Rückgabe

- Sobald alle 60 Arme fertig sind: den Laufordner `reihung/laeufe/<zeit>_s200/` committen (nur ihn, mit
  `orakel_cache.jsonl`, etwa 100 MB; die Caches sind zugleich λ*-Labels) und dem Nutzer melden (Rückgaben, Dauer,
  Commit). Pushen nach Rückfrage.
- Den Bericht erzeugt der Nutzer auf dem Mac (`python -m reihung.lauf bericht reihung/laeufe/<zeit>_s200`); die WS08 hat
  die C&L-Dateien für z* nicht.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache und keine weiteren Rechenläufe.
- Nur die Dateien des Laufs committen. Vor jedem Push fragen.
