# Auftrag für Claude auf der WS08: Kontrolle M4 und Kombination M3 + M4 (SSLP, Folgelauf nach Schritt 3)

Stand 02.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“) und `mittel_cuts/AUFTRAG_BASELINE.md`; Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über
`GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`. Verfahren, Arme und Regeln: `mittel_cuts/PROTOKOLL.md`,
Abschnitt „Folgelauf: Kontrolle M4 und Kombination M3 + M4“. Code: `sslp_wirte/lg.py`, `mittel_cuts/baseline.py`.

## Ziel

Acht Arme (Einzelheiten im Protokoll): `lg` (Bezug, Lbb mit Batch 5 %), `lg_b0.1` und `lg_b0.2` (Kontrolle: Lbb
mit Batch 10 / 20 % ohne λ̄), `lg_sicher_b0.1` und `lg_sicher_b0.2` (M4 wie in Schritt 3), `lg_sicher_v0.5` (M3 wie
in Schritt 3), `lg_sicher_v0.5_b0.1` und `lg_sicher_v0.5_b0.2` (Kombination M3 + M4). Zeitlimit 3.600 s.

**Nachtrag 02.12.2026 nach Teil 1 (Beschluss des Nutzers):** Teil 2 und 3 entfallen in dieser Form. Stattdessen
läuft **ein verkürzter Teil 2** mit den 10 übrigen Instanzen und nur 4 Armen, siehe Phase 2b. Läuft Teil 2 schon
(8 Arme, `--teil 2/3`), ihn zu Ende laufen lassen und melden; dann nicht Phase 2b, sondern Teil 3 wie geplant.
Begründung im Protokoll, Abschnitt „Nachtrag nach Teil 1“.

Je Instanz laufen alle Arme gleichzeitig. Die 16 Instanzen der Baselines sind in drei Teile geteilt
(`--teil 1/3`: 6 Instanzen, `2/3` und `3/3`: je 5). Ein Teil belegt also höchstens 48 (6 Instanzen × 8 Arme) physische Kerne
(1 Thread je Lauf), Speicher höchstens etwa 1,5 GB je Lauf, Dauer etwa 65–75 min. Die drei Teile laufen
**nacheinander**, gesamt etwa 3,5–4 h.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`; prüfen, dass `mittel_cuts/AUFTRAG_KOMBINATION.md` vorhanden ist und
  `.venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --help` die Option `--teil` zeigt und
  `.venv-g10\Scripts\python.exe -c "from mittel_cuts.baseline import konfig; print(konfig('lg_sicher_v0.5_b0.2', 1))"`
  eine Konfiguration mit `'beta': 0.2` und `'mittel_anteil': 0.5` ausgibt.
- Läuft noch etwas anderes (Störungslauf, andere Benutzer)? Belegte physische Kerne, freier Speicher. Ein Teil
  braucht seine Kerne plus 4 frei; sonst nicht starten, sondern melden.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, etwa 3 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --instanzen sslp1_20_100_50 --arme lg,lg_b0.1,lg_b0.2,lg_sicher_b0.1,lg_sicher_b0.2,lg_sicher_v0.5,lg_sicher_v0.5_b0.1,lg_sicher_v0.5_b0.2 --zeit 120 --label rauch
```

Erwartet: alle Rückgaben 0, je Arm eine Zeile „fertig: …“ in `stdout.log`; die fünf `lg_sicher*`-Arme haben eine Datei
`mittel.jsonl`. Melden: die `stdout.log`-Zeilen. Danach den Rauch-Ordner löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Teil 1, 2, 3 (jeweils nach Freigabe; der nächste erst, wenn der vorige fertig ist)

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft (für Teil 2 und 3 `1/3` und `komb_1`
entsprechend ersetzen):

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --teil 1/3 --arme lg,lg_b0.1,lg_b0.2,lg_sicher_b0.1,lg_sicher_b0.2,lg_sicher_v0.5,lg_sicher_v0.5_b0.1,lg_sicher_v0.5_b0.2 --label komb_1' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: „fertig: …“ in den `stdout.log` unter `mittel_cuts\laeufe\<zeit>_komb_<i>\`.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden. Der betroffene Teil muss dann neu.
- Nach jedem Teil: dessen Ordner committen und nach Rückfrage pushen (Phase 3), dann den nächsten Teil starten.
  Teil 2 und 3 dürfen nach Freigabe des Nutzers auch direkt nacheinander laufen, wenn er nicht da ist.

### Phase 2b: verkürzter Teil 2 (ersetzt Teil 2 und 3; nach Freigabe)

10 Instanzen × 4 Arme = 40 physische Kerne, Dauer etwa 65–75 min. Vorher wie in Phase 0 prüfen: 40 Kerne plus 4 frei.

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --instanzen sslp2_30_70_50,sslp3_40_50_50,sslp1_20_100_200,sslp2_20_100_200,sslp1_30_70_200,sslp2_30_70_200,sslp1_40_50_200,sslp2_40_50_200,sslp1_50_40_200,sslp2_50_40_200 --arme lg,lg_b0.2,lg_sicher_v0.5,lg_sicher_v0.5_b0.2 --label komb_2' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

Sonst wie Phase 2 (Fortschritt, nicht abmelden, Abbrüche melden). Rückgabe wie Phase 3 mit `<zeit>_komb_2`.

### Phase 3: Rückgabe je Teil

```powershell
git add BDD3/SSLP/mittel_cuts/laeufe/<zeit>_komb_<i>
git commit -m "Kontrolle M4 und M3+M4 IOR, Teil <i>"
git push
```

Melden: Rückgaben, Iterationen und Abbruch je Lauf (aus `stdout.log`), Dauer. Den Bericht erstellt Claude auf dem
Mac (`python -m mittel_cuts.baseline bericht <teil 1> <teil 2> <teil 3>`).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur die Ordner `BDD3/SSLP/mittel_cuts/laeufe/<zeit>_komb_<i>` committen; vor jedem Push fragen.
