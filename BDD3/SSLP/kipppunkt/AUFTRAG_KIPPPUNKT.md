# Auftrag für Claude auf der WS08: Kipppunkt Wurzel → Branch & Cut (SSLP, |S| = 200)

Stand 07.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“).
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Frage, Arme, Ablauf, Hauptgröße und Auswertung: `kipppunkt/PROTOKOLL.md`.
- Code: `kipppunkt/lauf.py` (Treiber), `kipppunkt/bnc.py` (Branch & Cut wie C&L); die Wirte laufen unverändert über
  `reihung.lauf.einzellauf`.

## Ziel

Ein Lauf ohne Zwischenfreigabe; der Nutzer hat ihn vorab freigegeben. `kipppunkt.lauf alle --instanzen s200` rechnet je
Arm (RLS `cl`, Lbb `lg`, NLrb `reih_zent_b0.05_s0.1`) und Instanz (12 mit |S| = 200) erst die Wurzel wie im Lauf
`reihung/laeufe/20261205-130106_s200`, dann Branch & Cut ab den Ständen bei 10 / 5 / 3 / 2 / 1,5 / 1 % Lücke und am
Ende der Wurzel. NLrb nimmt den Orakel-Cache jenes Laufs (wird beim Anlegen in den neuen Laufordner kopiert); es
sollten also keine neuen Orakelsuchen nötig sein.

**Dauer etwa 6–12 h** (Wurzeln bis 1 h, Branch & Cut je Stand bis 1 h, Leiterregel). Belegung: höchstens 18 Jobs
gleichzeitig, je Job ein Prozess mit 1 Thread; nur wenn der Pfad von NLrb abweicht, startet dessen Orakel bis zu 8
Suchprozesse. **Nichts anderes daneben starten.**

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Aus `BDD3\SSLP`:
  `.venv-g10\Scripts\python.exe -c "from kipppunkt.lauf import ARME, LUECKEN, QUELLE; print(ARME, LUECKEN, QUELLE.exists())"`
  muss die 3 Arme, `[10.0, 5.0, 3.0, 2.0, 1.5, 1.0]` und `True` ausgeben (der Lauf |S| = 200 mit den Caches liegt im
  Repo).
- Läuft noch etwas anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)? Sind mindestens 20 physische
  Kerne und 64 GB Speicher frei? Wenn nicht: nicht starten, sondern melden.

### Phase 1: Rauchtest (etwa 30–45 min)

Aus `BDD3\SSLP`, im selben Fenster:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m kipppunkt.lauf alle --instanzen sslp3_20_100_200 --zeit 900 --bnc-limit 300 --pool 3 --label rauch
```

Erwartet:
- Drei Zeilen „fertig … Rückgabe 0“.
- In `kipppunkt\laeufe\<zeit>_rauch\reih_zent_b0.05_s0.1\sslp3_20_100_200\stdout.log` die Zeile
  „Orakel-Cache: … Treffer, 0 Abweichungen, 0 neu gerechnet“ (der Pfad ist derselbe wie im Lauf |S| = 200), dann
  „Master-Zeilen gesichert: …“ und je Stand eine Zeile „Stand … optimal nach … s“ oder „Limit“.
- Bericht: `.venv-g10\Scripts\python.exe -m kipppunkt.lauf bericht kipppunkt\laeufe\<zeit>_rauch` läuft durch; unter
  „Prüfungen“ ist die Abweichung vom Optimum ≤ 1e-4 und die LP-Abweichung ≤ 1e-6.

Danach den Ordner `kipppunkt\laeufe\*_rauch\` löschen (nicht committen).

**Wenn der Rauchtest so aussieht, ohne Rückfrage mit Phase 2 weitermachen.** Bei einem Fehler, oder wenn NLrb
Abweichungen im Cache meldet, nicht starten, sondern melden.

### Phase 2: Lauf starten

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m kipppunkt.lauf alle --instanzen s200 --label kipppunkt' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: das PowerShell-Fenster (je Job „Start Wurzel …“ und „fertig … Rückgabe …“), `meta.json` (Rückgaben
  fortlaufend), je Job `stdout.log` und `bnc.jsonl`.
- **Das Fenster nicht schließen.** Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand,
  kein Neustart.
- Bricht ein Job ab, laufen die anderen weiter. Nicht selbst neu starten, sondern melden.
- NLrb auf sslp1_40_50_200 und sslp2_40_50_200 endete im Lauf |S| = 200 an der Wirtsuhr; dort kann das Orakel am Ende
  einige Aufrufe neu rechnen (Abweichung im Cache nur in den letzten Iterationen). Das ist erwartet und kein Grund
  zum Eingreifen; in der Meldung nennen.

### Wenn der Lauf abbricht

Nicht von vorn starten. Erst dem Nutzer melden; nach seiner Freigabe aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m kipppunkt.lauf alle --fortsetzen kipppunkt\laeufe\<zeit>_kipppunkt' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Fertige Jobs bleiben, gerechnete Stände bleiben; eine Wurzel ohne `cuts.npz` rechnet von vorn (NLrb aus dem Cache). In
`STAND.md` im Laufordner festhalten: Zeitpunkt des Abbruchs, betroffene Jobs, Zeitpunkt der Fortsetzung.

### Phase 3: Rückgabe

- Sobald alle 36 Jobs fertig sind: den Laufordner `kipppunkt/laeufe/<zeit>_kipppunkt/` committen (ohne `cuts.npz`,
  die `.gitignore` schließt sie aus; mit `orakel_cache.jsonl`) und dem Nutzer melden (Rückgaben, Dauer, Commit).
  Pushen nach Rückfrage.
- Den Bericht erzeugt der Nutzer auf dem Mac (`python -m kipppunkt.lauf bericht kipppunkt/laeufe/<zeit>_kipppunkt`).
- Danach die `cuts.npz` auf der WS08 löschen (etwa 1–3 GB).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache und keine weiteren Rechenläufe.
- Nur die Dateien des Laufs committen. Vor jedem Push fragen.
