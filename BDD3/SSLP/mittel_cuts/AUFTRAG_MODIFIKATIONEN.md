# Auftrag für Claude auf der WS08: Modifikationen der λ̄-Phase (SSLP, Schritt 3)

Stand 01.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“) und `mittel_cuts/AUFTRAG_BASELINE.md`; Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über
`GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`. Verfahren, Arme und Regeln: `mittel_cuts/PROTOKOLL.md`,
Abschnitt „Schritt 3“. Code: `sslp_wirte/lg.py`, `mittel_cuts/baseline.py`.

## Ziel

Acht Arme, je eine Modifikation der λ̄-Phase auf der sicheren Regel (Einzelheiten im Protokoll):
`lg` (Bezug, Lbb ohne λ̄), `lg_sicher` (λ̄ mit sicherer Regel), `lg_sicher_t0.1` und `lg_sicher_t0.2` (M1: Zeitlimit
je λ̄-MILP), `lg_sicher_b0.1` und `lg_sicher_b0.2` (M4: Batch 10 / 20 %), `lg_sicher_z0.5` (M2: zufällige Hälfte),
`lg_sicher_v0.5` (M3: Hälfte mit größter Vorhersage). Zeitlimit 3.600 s.

Je Instanz laufen alle Arme gleichzeitig. Die 16 Instanzen der Baselines sind in drei Teile geteilt
(`--teil 1/3`: 6 Instanzen, `2/3` und `3/3`: je 5). Ein Teil belegt also höchstens 48 (6 Instanzen × 8 Arme) physische Kerne
(1 Thread je Lauf), Speicher höchstens etwa 1,5 GB je Lauf, Dauer etwa 65–75 min. Die drei Teile laufen
**nacheinander**, gesamt etwa 3,5–4 h.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`; prüfen, dass `mittel_cuts/AUFTRAG_MODIFIKATIONEN.md` vorhanden ist und
  `.venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --help` die Option `--teil` zeigt.
- Läuft noch etwas anderes (Störungslauf, andere Benutzer)? Belegte physische Kerne, freier Speicher. Ein Teil
  braucht seine Kerne plus 4 frei; sonst nicht starten, sondern melden.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, etwa 3 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --instanzen sslp1_20_100_50 --arme lg,lg_sicher,lg_sicher_t0.1,lg_sicher_t0.2,lg_sicher_b0.1,lg_sicher_b0.2,lg_sicher_z0.5,lg_sicher_v0.5 --zeit 120 --label rauch
```

Erwartet: alle Rückgaben 0, je Arm eine Zeile „fertig: …“ in `stdout.log`; alle Arme außer `lg` haben eine Datei
`mittel.jsonl`. Melden: die `stdout.log`-Zeilen. Danach den Rauch-Ordner löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Teil 1, 2, 3 (jeweils nach Freigabe; der nächste erst, wenn der vorige fertig ist)

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft (für Teil 2 und 3 `1/3` und `modif_1`
entsprechend ersetzen):

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --teil 1/3 --arme lg,lg_sicher,lg_sicher_t0.1,lg_sicher_t0.2,lg_sicher_b0.1,lg_sicher_b0.2,lg_sicher_z0.5,lg_sicher_v0.5 --label modif_1' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: „fertig: …“ in den `stdout.log` unter `mittel_cuts\laeufe\<zeit>_modif_<i>\`.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden. Der betroffene Teil muss dann neu.
- Nach jedem Teil: dessen Ordner committen und nach Rückfrage pushen (Phase 3), dann den nächsten Teil starten.
  Teil 2 und 3 dürfen nach Freigabe des Nutzers auch direkt nacheinander laufen, wenn er nicht da ist.

### Phase 3: Rückgabe je Teil

```powershell
git add BDD3/SSLP/mittel_cuts/laeufe/<zeit>_modif_<i>
git commit -m "Modifikationen Szenarienmittel-Cuts IOR, Teil <i>"
git push
```

Melden: Rückgaben, Iterationen und Abbruch je Lauf (aus `stdout.log`), Dauer. Den Bericht erstellt Claude auf dem
Mac (`python -m mittel_cuts.baseline bericht <teil 1> <teil 2> <teil 3>`).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur die Ordner `BDD3/SSLP/mittel_cuts/laeufe/<zeit>_modif_<i>` committen; vor jedem Push fragen.
