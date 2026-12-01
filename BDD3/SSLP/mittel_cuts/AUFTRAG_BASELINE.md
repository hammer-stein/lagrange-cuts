# Auftrag für Claude auf der WS08: Baselines Szenarienmittel-Cuts (SSLP)

Stand 01.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“); Umgebung `.venv-g10` (Gurobi 10.0.3) und Lizenzpfad wie in den Läufen vom 30.11. (`GRB_LICENSE_FILE` auf
`C:\Users\ufvsr\Documents\gurobi.lic` setzen). Verfahren, Festlegungen und Regeln stehen in `mittel_cuts/PROTOKOLL.md`,
der Code in `sslp_wirte/lg.py` (neu) und `mittel_cuts/baseline.py`.

## Ziel

Drei Arme auf 16 Instanzen (4 mit |S| = 50, 12 mit |S| = 200), Zeitlimit 3.600 s, in zwei Wellen zu je
8 Instanzen × 3 Arme = 24 Läufen; innerhalb einer Welle laufen alle gleichzeitig:
- **cl:** C&L-Nachbau (RstrMIP K = 10, δ = 0,5, Frühabbruch), wie bisher.
- **lg:** Luo & Gao, Batch 5 %, ε = 0.
- **lg_mittel:** wie lg, dazu Cuts mit mittlerer Steigung λ̄ für die ungelösten Szenarien.

Jeder Lauf rechnet mit 1 Thread. Eine Welle belegt also 24 physische Kerne, Speicher grob 0,5–1,5 GB je Lauf
(höchstens etwa 25 GB). Dauer je Welle etwa 65–75 min.

**Entscheidung vom 01.12.2026, 13:30 (Antwort auf `netz_sslp/orakel_online/ANFRAGE_BASELINES_WS08.md`):** Die
Baselines laufen **parallel zum Lauf mit gestörtem Orakel**, aber in zwei Wellen, damit die Gesamtlast nie über das
Niveau steigt, unter dem dessen cl-Arme liefen (≈ 52 physische Kerne):
- **Welle A sofort** (`--welle A`): die 4 Testinstanzen mit |S| = 50 und ihre 4 Schwestern mit |S| = 200. Mit dem
  Störungslauf (≈ 25 Kerne, fallend) zusammen ≈ 49 Kerne.
- **Welle B** (`--welle B`, die übrigen 8 Instanzen mit |S| = 200), sobald Welle A fertig ist **und** der
  Störungslauf höchstens 28 physische Kerne belegt (gesamt dann ≤ 52). Sonst warten.
- Warum das reicht: Verglichen wird je Instanz zwischen den drei Armen, und die drei Arme einer Instanz laufen immer
  gleichzeitig unter derselben Last. Die Last darf sich zwischen den Wellen unterscheiden.
- Im Störungslauf sind die cl-Arme schon fertig. Mehr Last bremst also nur noch die Orakel-Arme, und mit ≈ 49 Kernen
  laufen sie unter etwa der Last, unter der cl gemessen wurde. Prüfgröße dort bleibt „s je MILP“.
- Die C&L-Wiederholungen aus der Anfrage (Option B, Zeitrauschen) laufen jetzt **nicht**; darüber wird nach den
  Baselines entschieden.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`; prüfen, dass `BDD3/SSLP/sslp_wirte/lg.py`, `BDD3/SSLP/mittel_cuts/baseline.py` und die 16 Instanzen
  unter `BDD3/SSLP/daten/chen_luedtke/Instances/sslp/` vorhanden sind (4 Testinstanzen `_50`, dazu alle 12 `_200`).
- Belegung durch den Störungslauf (physische Kerne, wie in `NOTIZ_POOL.md` gemessen), freier Arbeitsspeicher
  (mindestens 30 GB je Welle), andere angemeldete Benutzer. Welle A startet nur, wenn der Störungslauf höchstens
  28 physische Kerne belegt.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, etwa 3 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --instanzen sslp1_20_100_50 --zeit 120 --label rauch
```

Erwartet: drei Rückgaben 0. In `mittel_cuts\laeufe\<zeit>_rauch\<arm>\sslp1_20_100_50\stdout.log` je eine Zeile
„fertig: …“. Zum Vergleich der Mac bei 240 s (Zahlen weichen hier ab, die WS08 rechnet etwas andere Bahnen):
cl 12 Runden, lg 270 Iterationen, lg_mittel 30 Iterationen. Bei 120 s etwa die Hälfte. `lg_mittel` hat eine Datei
`mittel.jsonl` mit einer Zeile je Iteration. Melden: die drei `stdout.log`, die Zahl der Zeilen in `mittel.jsonl`.
Danach den Rauch-Ordner löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Welle A (nach Freigabe)

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft:

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --welle A --label baseline_A' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

### Phase 2b: Welle B (nach Ende von Welle A, wenn der Störungslauf ≤ 28 physische Kerne belegt)

Vorher Belegung prüfen und dem Nutzer melden; Start nach Freigabe:

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --welle B --label baseline_B' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Für beide Wellen gilt:

- Fortschritt: „fertig: …“ in den `stdout.log` unter `mittel_cuts\laeufe\<zeit>_baseline\`; `cl` endet oft früher
  (Frühabbruch), `lg` und `lg_mittel` meist erst am Zeitlimit.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden. Die betroffene Welle muss dann neu, weil die Arme
  einer Instanz gleichzeitig laufen sollen.

### Phase 3: Rückgabe

Je Welle nach ihrem Ende ihren Ordner committen und nach Rückfrage pushen (Welle A darf vor Welle B zurück, getrennt
vom Commit „Gestoertes Orakel IOR“):

```powershell
git add BDD3/SSLP/mittel_cuts/laeufe/<zeit>_baseline_A
git commit -m "Baselines Szenarienmittel-Cuts IOR, Welle A"
git push
```

Für Welle B entsprechend (`<zeit>_baseline_B`, Commit „…, Welle B“). Melden: Rückgaben, Runden bzw. Iterationen und Abbruch je Lauf (aus `stdout.log`), Gesamtdauer. Den Bericht erstellt
Claude auf dem Mac (`python -m mittel_cuts.baseline bericht <lauf A> <lauf B>`, braucht die C&L-Ergebnisdateien, die nicht im
Repo sind).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur den Ordner `BDD3/SSLP/mittel_cuts/laeufe` committen; vor jedem Push fragen.
