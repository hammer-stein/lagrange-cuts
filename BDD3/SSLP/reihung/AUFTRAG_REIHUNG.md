# Auftrag für Claude auf der WS08: Reihungsverfahren mit Orakel und Schritt 4b Teil A (SSLP)

Stand 03.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“).
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Verfahren, Arme und Regeln: `reihung/PROTOKOLL.md`.
- Code: `reihung/wirt.py`, `reihung/orakel_r.py`, `reihung/lauf.py`; die Bezugs- und 4b-Arme laufen über
  `mittel_cuts/baseline.py` und `sslp_wirte/lg.py` (unverändert).
- **Dieser Lauf ersetzt `mittel_cuts/AUFTRAG_ORAKEL_ALLE.md` (4b) vorerst.** Dessen Teil A läuft hier mit, Teil B ist
  zurückgestellt (Nutzerentscheid 03.12.). `mittel_cuts.nacht_4b` also **nicht** starten.

## Ziel

Ein Lauf ohne Zwischenfreigabe; der Nutzer hat ihn vorab freigegeben. `reihung.lauf alle` rechnet die 4 Testinstanzen
mit je 13 Armen, alle gleichzeitig, 3.600 s Wirtsuhr; die Orakel-Arme rechnen λ* bei angehaltener Uhr.

**Dauer etwa 10–12 h** (kritischer Pfad: neue Arme auf sslp1_50_40_50; neue Arme enden spätestens nach 12 h
Wandzeit, die übrigen nach 3.600 s Wirtsuhr bzw. am Ende ihres Orakels, Schätzung für 4b dort etwa 6–10 h).
Belegung: 52 Wirte (davon die meisten wartend), bis zu 56 Orakel-Prozesse der neuen Arme (meist rechnen nur 1–2 je
Arm, alle nur bei der Erneuerung der Reihung) und 30 der 4b-Arme; anfangs also etwa 85–90 rechnende Prozesse, später
um 70. Die Überbelegung hat der Nutzer in Kauf genommen.

**Nichts anderes daneben starten.**

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Aus `BDD3\SSLP`: `.venv-g10\Scripts\python.exe -c "from reihung.lauf import ARME, konfig; print(len(ARME), konfig('reih_zent_b0.05_s0.1', 1))"`
  muss `13` und eine Konfiguration mit `'reihung': True, 'suche': 'zentriert', 'beta': 0.05, 'orakel_sigma': 0.1`
  ausgeben.
- Läuft noch etwas anderes? Sind fast alle physischen Kerne frei und mindestens 48 GB Speicher frei? Wenn nicht:
  nicht starten, sondern melden.

### Phase 1: Rauchtest (etwa 15–25 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m reihung.lauf alle --instanzen sslp1_20_100_50 --zeit 120 --pool 2 --label rauch
```

Erwartet:
- Alle 13 Arme mit Rückgabe 0 (letzte Ausgabezeilen; `meta.json` im Laufordner `reihung\laeufe\*_rauch\`).
- In `reih_zent_b0.05_s0.1\sslp1_20_100_50\stdout.log` steht „fertig: LB …“.

Danach den Ordner `reihung\laeufe\*_rauch\` löschen (nicht committen).

**Wenn der Rauchtest so aussieht, ohne Rückfrage mit Phase 2 weitermachen.** Bei einem Fehler nicht starten, sondern
melden.

### Phase 2: Lauf starten

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft:

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m reihung.lauf alle' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: das PowerShell-Fenster (je fertigem Arm eine Zeile mit Rückgabe) und die `stdout.log` je Arm.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Arm ab, laufen die anderen weiter. Nicht selbst neu starten, sondern melden.
- Nach etwa 30 min einmal die Last ansehen (Task-Manager): Liegt die CPU-Auslastung dauerhaft bei 100 % aller
  logischen Kerne, dem Nutzer melden (nicht eingreifen).

### Phase 3: Rückgabe

- Sobald alle 52 Arme fertig sind: den Laufordner `reihung/laeufe/<zeit>_reihung/` committen (nur ihn) und dem Nutzer
  melden (Rückgaben, Dauer, Commit). Pushen nach Rückfrage.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache und keine weiteren Rechenläufe.
- Nur die Dateien des Laufs committen. Vor jedem Push fragen.
