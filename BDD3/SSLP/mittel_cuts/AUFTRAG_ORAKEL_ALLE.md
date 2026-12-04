# Auftrag für Claude auf der WS08: Neulauf Schritt 4b Teil A (SSLP, Szenarienmittel-Cuts, Orakel für alle)

Stand 04.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“) und `mittel_cuts/AUFTRAG_BASELINE.md`; dazu die README-Regel „Meilensteine zum Wiederanlauf“ (umgesetzt
über einen Orakel-Cache, siehe Protokoll).
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Verfahren, Arme und Regeln: `mittel_cuts/PROTOKOLL.md`, Abschnitt „Schritt 4b“ mit „Nachtrag 04.12.2026“.
- Code: `sslp_wirte/lg.py`, `mittel_cuts/orakel.py` (Cache), `mittel_cuts/baseline.py`,
  `mittel_cuts/nacht_4b.py`.

**Erst starten, wenn der Vergleichslauf des Reihungsverfahrens (`reihung/AUFTRAG_VERGLEICH.md`) fertig ist und auf der
WS08 nichts anderes läuft** (Nutzerentscheid 04.12.: erst Vergleichslauf, dann dieser Lauf). Der Nutzer hat den Lauf
vorab freigegeben; nach einem erfolgreichen Rauchtest ohne Rückfrage starten.

## Ziel

Teil A von Schritt 4b neu: die 4 Testinstanzen × 5 Arme (`lg`, λ̄-Arm `lg_sicher_v0.5_b0.2`, Orakel für alle mit
σ = 0 / 0,1 / 0,3). Je Instanz starten alle 5 Arme gleichzeitig, die 4 Instanzen ebenfalls gleichzeitig. Orakel-Pools
7 / 6 / 4 / 3 je Orakel-Arm, zusammen etwa 60 Prozesse plus anfangs 8 Wirte. Geschätzte Dauer **etwa 2–4 h**:
- σ = 0 brauchte im Reihungslauf je Instanz 2,6–9,2 CPU-h Orakel;
- die σ-Arme brauchen vermutlich mehr Iterationen.

Danach schreibt der Treiber den Bericht `mittel_cuts/laeufe/ERGEBNIS_o4b_teilA.md` und committet **lokal**.
**Teil B nicht starten** (zurückgestellt bis zur Freigabe durch den Nutzer; der Standardaufruf rechnet nur Teil A).

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- `.venv-g10\Scripts\python.exe -c "from mittel_cuts.baseline import konfig; print(konfig('lg_sicher_v0.5_b0.2_oa_s0.1', 1))"`
  muss `'orakel_auswahl': 'alle'` und `'orakel_sigma': 0.1` enthalten.
- Ist der Vergleichslauf fertig und läuft nichts anderes? Sind fast alle physischen Kerne frei und mindestens 32 GB
  Speicher frei? Sonst nicht starten, sondern melden.

### Phase 1: Rauchtest mit Wiederanlauf (etwa 15–30 min)

Aus `BDD3\SSLP`, im selben Fenster nacheinander:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m mittel_cuts.nacht_4b --instanzen-a sslp1_20_100_50 --zeit 120 --pool-a 4 --kein-commit --praefix rauch4b --rauch-abbruch 2
.venv-g10\Scripts\python.exe -m mittel_cuts.nacht_4b --instanzen-a sslp1_20_100_50 --zeit 120 --pool-a 4 --kein-commit --praefix rauch4b --fortsetzen
```

Erwartet:
- Nach dem ersten Befehl: Die 3 Orakel-Arme haben eine Rückgabe ≠ 0 („Rauchtest: Abbruch nach 2 neu gerechneten
  Orakelaufrufen“ in `stdout.log`), je eine `orakel_cache.jsonl` mit 2 Zeilen. `lg` und der λ̄-Arm haben Rückgabe 0.
- Nach dem zweiten Befehl:
  - Im Log stehen „Fortsetzen sslp1_20_100_50“ und „Teil A fertig“ ohne „FEHLER“.
  - In `meta.json` des Ordners `*_rauch4b_A_sslp1_20_100_50` haben alle 5 Arme die Rückgabe 0.
  - In `stdout.log` jedes Orakel-Arms stehen „Wiederanlauf: 2 Orakelaufrufe im Cache“ und
    „Orakel-Cache: 2 Treffer, 0 Abweichungen, …“. **0 Abweichungen** belegt, dass der Pfad derselbe ist.
  - `verlauf.jsonl` hat lückenlose Runden ohne Doppel.
  - `ERGEBNIS_rauch4b_teilA.md` ist geschrieben.

Danach alle `*rauch4b*`-Ordner und -Dateien in `mittel_cuts\laeufe\` löschen (nicht committen).

### Phase 2: Lauf starten

Die Lizenzvariable **im aufrufenden Fenster** setzen. Das neue Fenster erbt sie; über `-ArgumentList` geht sie unter
PowerShell 5.1 verloren (Fehlstart vom 03.12.).

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m mittel_cuts.nacht_4b' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Nach 1–2 min prüfen:
  - In `mittel_cuts\laeufe\*_o4b_A_*\<arm>\<instanz>\stdout.log` steht kein Lizenzfehler.
  - `verlauf.jsonl` wächst bei `lg` und beim λ̄-Arm.
  - Die Orakel-Arme schreiben erst nach ihrer ersten Orakelphase.
- Fortschritt steht im Treiber-Log `mittel_cuts\laeufe\<zeit>_o4b_treiber.log`, in den Rückgaben in
  `meta.json` je Instanz und in `verlauf.jsonl` je Arm.
- **Das Konsolenfenster des Laufs nicht schließen.** Verbindung trennen ist in Ordnung; abmelden, Ruhezustand oder
  Neustart beenden den Lauf.
- **Nach einem Abbruch:** denselben Startbefehl mit `--fortsetzen` am Ende (in der `-Command`-Zeichenkette). Fertige
  Arme werden übersprungen. Die übrigen rechnen von vorn, nehmen aber alle bisherigen Orakelantworten aus dem Cache;
  verloren geht nur die Wirtszeit (≤ 1 h je Arm). Dem Nutzer melden, dazu die Zeilen „Orakel-Cache: …“ (es müssen
  0 Abweichungen sein).
- Die Dateien `orakel_cache.jsonl` mit committen; sie sind zugleich λ*-Labels.

### Phase 3: Rückgabe

- Sobald im Log „Teil A fertig und lokal committet“ steht, dem Nutzer melden: Rückgaben, Dauer, Commit. Pushen nur
  nach seiner Rückfrage.
- Schlägt der Commit des Treibers fehl (steht im Log), von Hand committen: die Ordner `mittel_cuts/laeufe/*_o4b_A_*`,
  `ERGEBNIS_o4b_teilA.md` und das Treiber-Log.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache und keine weiteren Rechenläufe. Teil B (`--mit-b`) nicht starten.
- Nur die Dateien des Laufs committen. Vor jedem Push fragen.
