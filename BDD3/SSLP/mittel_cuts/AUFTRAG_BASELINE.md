# Auftrag für Claude auf der WS08: Baselines Szenarienmittel-Cuts (SSLP)

Stand 01.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“); Umgebung `.venv-g10` (Gurobi 10.0.3) und Lizenzpfad wie in den Läufen vom 30.11. (`GRB_LICENSE_FILE` auf
`C:\Users\ufvsr\Documents\gurobi.lic` setzen). Verfahren, Festlegungen und Regeln stehen in `mittel_cuts/PROTOKOLL.md`,
der Code in `sslp_wirte/lg.py` (neu) und `mittel_cuts/baseline.py`.

## Ziel

Drei Arme auf 16 Instanzen (4 mit |S| = 50, 12 mit |S| = 200), Zeitlimit 3.600 s, alle 48 Läufe gleichzeitig:
- **cl:** C&L-Nachbau (RstrMIP K = 10, δ = 0,5, Frühabbruch), wie bisher.
- **lg:** Luo & Gao, Batch 5 %, ε = 0.
- **lg_mittel:** wie lg, dazu Cuts mit mittlerer Steigung λ̄ für die ungelösten Szenarien.

Jeder Lauf rechnet mit 1 Thread. Belegt werden also 48 physische Kerne, Speicher grob 0,5–1,5 GB je Lauf
(höchstens etwa 50 GB). Dauer etwa 65–75 min.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`; prüfen, dass `BDD3/SSLP/sslp_wirte/lg.py`, `BDD3/SSLP/mittel_cuts/baseline.py` und die 16 Instanzen
  unter `BDD3/SSLP/daten/chen_luedtke/Instances/sslp/` vorhanden sind (4 Testinstanzen `_50`, dazu alle 12 `_200`).
- **Läuft noch der Lauf mit gestörtem Orakel** (`netz_sslp/AUFTRAG_ORAKEL_STOERUNG.md`, belegt etwa 52 Kerne)? Dann
  nicht starten, sondern melden: Beide zusammen überbuchen die 64 physischen Kerne und verfälschen die Zeiten beider
  Läufe. Der Baseline-Lauf startet erst, wenn der andere fertig ist.
- Freie physische Kerne (mindestens 52 nötig: 48 Läufe + 4 frei), freier Arbeitsspeicher (mindestens 55 GB),
  andere angemeldete Benutzer.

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

### Phase 2: Volllauf (nach Freigabe)

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft:

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --label baseline' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: „fertig: …“ in den `stdout.log` unter `mittel_cuts\laeufe\<zeit>_baseline\`; `cl` endet oft früher
  (Frühabbruch), `lg` und `lg_mittel` meist erst am Zeitlimit.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden. Der ganze Lauf muss dann neu, weil alle Arme
  gleichzeitig laufen sollen.

### Phase 3: Rückgabe

Nur den Ordner des Volllaufs committen und nach Rückfrage pushen:

```powershell
git add BDD3/SSLP/mittel_cuts/laeufe
git commit -m "Baselines Szenarienmittel-Cuts IOR"
git push
```

Melden: Rückgaben, Runden bzw. Iterationen und Abbruch je Lauf (aus `stdout.log`), Gesamtdauer. Den Bericht erstellt
Claude auf dem Mac (`python -m mittel_cuts.baseline bericht <lauf>`, braucht die C&L-Ergebnisdateien, die nicht im
Repo sind).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur den Ordner `BDD3/SSLP/mittel_cuts/laeufe` committen; vor jedem Push fragen.
