# Auftrag für Claude auf der WS08: Startpunkt der λ̄-MILPs (SSLP, Folgelauf nach Schritt 3)

Stand 02.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“) und `mittel_cuts/AUFTRAG_MODIFIKATIONEN.md`; Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über
`GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`. Verfahren, Arme und Regeln: `mittel_cuts/PROTOKOLL.md`,
Abschnitt „Folgelauf: Startpunkt der λ̄-MILPs“. Code: `sslp_wirte/lg.py`, `sslp_wirte/modell.py`,
`mittel_cuts/baseline.py`.

## Ziel

Vier Arme auf der Grundlage „sichere Regel allein“: `lg` (Bezug, Lbb), `lg_sicher` (S0: wie in Schritt 3, ein
gemeinsames Modell je Szenario für Separation und λ̄-MILPs), `lg_sicher_g` (S1: eigenes Modell für die λ̄-MILPs),
`lg_sicher_gs` (S2: wie S1, dazu MIP-Start aus dem inneren Modell). Zeitlimit 3.600 s.

Je Instanz laufen alle Arme gleichzeitig. Die 16 Instanzen der Baselines sind in zwei Teile geteilt (`--teil 1/2` und
`2/2`, je 8 Instanzen). Ein Teil belegt also höchstens 32 (8 Instanzen × 4 Arme) physische Kerne (1 Thread je Lauf),
Speicher höchstens etwa 1,5 GB je Lauf, Dauer etwa 65–75 min. Die zwei Teile laufen **nacheinander**, gesamt etwa
2,5 h.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`; prüfen, dass `mittel_cuts/AUFTRAG_STARTPUNKT.md` vorhanden ist und
  `.venv-g10\Scripts\python.exe -c "from mittel_cuts.baseline import konfig; print(konfig('lg_sicher_gs', 1))"`
  eine Konfiguration mit `'mittel_modell': 'start'` ausgibt.
- Läuft noch etwas anderes (Störungslauf, andere Benutzer)? Belegte physische Kerne, freier Speicher. Ein Teil
  braucht seine Kerne plus 4 frei; sonst nicht starten, sondern melden.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, etwa 3 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --instanzen sslp1_20_100_50 --arme lg,lg_sicher,lg_sicher_g,lg_sicher_gs --zeit 120 --label rauch
```

Erwartet: alle Rückgaben 0, je Arm eine Zeile „fertig: …“ in `stdout.log`; die drei `lg_sicher*`-Arme haben eine Datei
`mittel.jsonl`. Melden: die `stdout.log`-Zeilen. Danach den Rauch-Ordner löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Teil 1 und 2 (jeweils nach Freigabe; Teil 2 erst, wenn Teil 1 fertig ist)

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft (für Teil 2 `1/2` und `start_1` ersetzen):

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --teil 1/2 --arme lg,lg_sicher,lg_sicher_g,lg_sicher_gs --label start_1' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: „fertig: …“ in den `stdout.log` unter `mittel_cuts\laeufe\<zeit>_start_<i>\`.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden. Der betroffene Teil muss dann neu.
- Nach Teil 1: dessen Ordner committen und nach Rückfrage pushen (Phase 3), dann Teil 2 starten. Teil 2 darf nach
  Freigabe des Nutzers auch direkt nach Teil 1 laufen, wenn er nicht da ist.

### Phase 3: Rückgabe je Teil

```powershell
git add BDD3/SSLP/mittel_cuts/laeufe/<zeit>_start_<i>
git commit -m "Startpunkt λ̄-MILPs IOR, Teil <i>"
git push
```

Melden: Rückgaben, Iterationen und Abbruch je Lauf (aus `stdout.log`), Dauer. Den Bericht erstellt Claude auf dem
Mac (`python -m mittel_cuts.baseline bericht <teil 1> <teil 2>`).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur die Ordner `BDD3/SSLP/mittel_cuts/laeufe/<zeit>_start_<i>` committen; vor jedem Push fragen.
