# Auftrag für Claude auf der WS08: Vergleichslauf σ = 0,3 und A2 (Reihungsverfahren, SSLP)

Stand 04.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“). Verfahren und Regeln: `reihung/PROTOKOLL.md`, Abschnitt „Vergleichslauf“.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Code: `reihung/wirt.py`, `reihung/lauf.py` (neu: `--ziel`, `verlauf.jsonl` je Iteration, Rückgaben fortlaufend in
  `meta.json`).

## Ziel

4 Arme (`lg`, `reih_zent_b0.05_s0.1`, `reih_zent_b0.05_s0.3`, `reih_rls_b0.05_s0.1`) × 4 Testinstanzen gleichzeitig,
neue Arme enden bei 1 %. **Dauer etwa 3–3,5 h.** Belegung: 16 Wirte, bis zu 144 Orakel-Prozesse, die aber nur bei der
Erneuerung der Reihung alle zugleich rechnen; im Mittel etwa 30–40 rechnende Prozesse.

## Phasen

### Phase 0: Aufräumen und Stand prüfen

1. **Nachläufe stoppen (Nutzerentscheid 04.12.):** Von den 8 Nachläufen aus `STAND.md` werden die 3 Kombinationen
   der neuen Arme abgebrochen: `reih_zent_b0.05_s0.3/sslp1_50_40_50`, `reih_rls_b0.05_s0.1/sslp2_30_70_50`,
   `reih_rls_b0.05_s0.1/sslp1_50_40_50`. Prozess je Kombination finden und mit allen Kindprozessen beenden:
   ```powershell
   Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*reih_rls_b0.05_s0.1*' -or $_.CommandLine -like '*reih_zent_b0.05_s0.3*' } | Select-Object ProcessId, CommandLine
   taskkill /PID <pid> /T /F
   ```
   **Die 4b-Nachläufe (`lg_sicher_v0.5_b0.2_oa_s0.1`, `_oa_s0.3`) laufen weiter**, nicht anfassen.
2. In `reihung/laeufe/20261203-232550_reihung/STAND.md` vermerken: diese 3 Kombinationen am 04.12. gestoppt, ersetzt
   durch den Vergleichslauf. Die im Hauptlauf fertigen Instanzen dieser beiden Arme bleiben im Ordner und werden mit
   Teil 2 committet.
3. `git pull`. Aus `BDD3\SSLP`:
   `.venv-g10\Scripts\python.exe -m reihung.lauf alle --help` muss die Option `--ziel` zeigen.

### Phase 1: Rauchtest (etwa 6–10 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m reihung.lauf alle --instanzen sslp1_20_100_50 --arme lg,reih_zent_b0.05_s0.1,reih_zent_b0.05_s0.3,reih_rls_b0.05_s0.1 --zeit 60 --pool 4 --wand 300 --ziel 1 --label rauch
```

Erwartet: 4 × Rückgabe 0; in `meta.json` stehen die 4 Rückgaben und `"ziel_luecke": 1.0`; je neuem Arm gibt es
`verlauf.jsonl` mit einer Zeile je Iteration. Danach `reihung\laeufe\*_rauch\` löschen. **Wenn der Rauchtest so
aussieht, ohne Rückfrage mit Phase 2 weitermachen.**

### Phase 2: Lauf starten

Die Lizenzvariable **im aufrufenden Fenster** setzen, das neue Fenster erbt sie (siehe Fehlstart in `STAND.md`):

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m reihung.lauf alle --arme lg,reih_zent_b0.05_s0.1,reih_zent_b0.05_s0.3,reih_rls_b0.05_s0.1 --ziel 1 --pool 12 --label vergleich' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Nach 1–2 min prüfen, dass in `reihung\laeufe\*_vergleich\<arm>\<instanz>\stdout.log` kein Lizenzfehler steht und
  `verlauf.jsonl` wächst.
- **Das neue Fenster nicht schließen**; Verbindung trennen ist in Ordnung, abmelden beendet den Lauf.
- Fortschritt: `meta.json` (`rueckgaben` füllt sich fortlaufend) und `verlauf.jsonl` je Arm (Schranke `lb` je
  Iteration).

### Phase 3: Rückgabe

Sobald alle 16 Rückgaben in `meta.json` stehen: nur den Laufordner `reihung/laeufe/<zeit>_vergleich/` committen und
dem Nutzer melden (Rückgaben, Dauer, Commit). Pushen nach Rückfrage. Bricht der Lauf ab: Teilstände trotzdem
committen (die `verlauf.jsonl` sind auswertbar) und melden.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache und keine weiteren Rechenläufe außer den weiterlaufenden 4b-Nachläufen.
- Nur die Dateien des Laufs committen. Vor jedem Push fragen.
