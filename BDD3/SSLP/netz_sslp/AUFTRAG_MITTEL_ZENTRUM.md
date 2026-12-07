# Auftrag für Claude auf der WS08: NRLS ohne Netz, zentrierte Suche um λ̄ gegen RLS (SSLP)

Stand 07.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `AUFTRAG_IOR.md` (Abschnitt „Regeln“);
Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
Verfahren, Arme und Vorab-Regel stehen im Kopf von `netz_sslp/mittel_zentrum.py`.

## Ziel

Zwei Arme auf allen 24 Instanzen von Chen & Luedtke (je 12 mit |S| = 50 und |S| = 200), alle 48 Läufe gleichzeitig:
- **cl:** RLS-Nachbau ohne Vorschlag.
- **mittel:** derselbe Wirt, aber jede Separation ist die zentrierte Suche Z3 um λ̄ (Mittel der letzten
  Lagrange-Cut-Steigungen der anderen Szenarien). Kein Orakel, kein Netz, kein Pool.

Je Lauf 1 Thread, Zeitlimit 3.600 s Wirtsuhr. 48 Prozesse, also höchstens einer je physischem Kern; die Wirtszeit
bleibt unverfälscht. **Dauer etwa 1–1,5 Stunden.** Am Mac geprüft (Rauchtest, 2 Instanzen × 2 Arme, 120 s): alle
Rückgaben 0, Protokoll und Bericht vollständig.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Aus `BDD3\SSLP`:
  `.venv-g10\Scripts\python.exe -c "from netz_sslp.mittel_zentrum import GRUPPEN, konfig; print(len(GRUPPEN['alle']), konfig('mittel', 3600))"`
  muss `24` und eine Konfiguration mit `'vorschlag_modus': 'zentriert'` ausgeben.
- Läuft noch ein anderer Rechenlauf (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)? Dann **nicht
  starten**, sondern melden; die Wirtszeit soll nicht unter Parallellast leiden. Sonst Last, freie physische Kerne und
  freien Speicher melden (mindestens 48 freie physische Kerne und 32 GB Speicher nötig).

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, etwa 6 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.mittel_zentrum alle --instanzen sslp1_20_100_50,sslp3_20_100_200 --zeit 300 --label rauch
```

(300 s, weil der Aufbau des inneren Modells bei |S| = 200 unter kürzeren Grenzen abbricht.)

Erwartet:
- Vier Zeilen „Rückgabe 0“; in jeder `stdout.log` „fertig: LB …“.
- `mittel\<instanz>\separationen.jsonl` hat viele Zeilen; die erste mit `"zusatz": false, "n_andere": 0`, ab der
  zweiten fast nur `"zusatz": true` mit den Feldern `"h_start"` und `"n_umz"`.
- `cl\<instanz>` hat keine `separationen.jsonl`.

Melden: die vier `stdout.log` und die Zeilenzahl beider `separationen.jsonl`. Danach den Rauch-Ordner
`netz_sslp\mittel_zentrum\<zeit>_rauch` löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Volllauf (nach Freigabe)

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m netz_sslp.mittel_zentrum alle --instanzen alle --parallel 48 --label mittel' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: Zeilen „Rückgabe …“ im Fenster, „fertig: …“ in den `stdout.log`.
- Während des Laufs **keine weiteren Rechenläufe** starten.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden (alle Läufe sollen gleichzeitig laufen).

### Phase 3: Rückgabe

```powershell
git add BDD3/SSLP/netz_sslp/mittel_zentrum
git commit -m "NRLS ohne Netz: zentrierte Suche um λ̄ gegen RLS, 24 Instanzen, WS08"
git push
```

Vor dem Push fragen. Melden: Rückgaben, Runden und Abbruch je Lauf (aus `stdout.log`), Gesamtdauer. Den Bericht mit
der Vorab-Regel erstellt Claude auf dem Mac (die C&L-Dateien `_BnC.txt` mit z* liegen nur dort).

## Regeln (zusätzlich)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur den Ordner `BDD3/SSLP/netz_sslp/mittel_zentrum` committen; vor jedem Push fragen.
