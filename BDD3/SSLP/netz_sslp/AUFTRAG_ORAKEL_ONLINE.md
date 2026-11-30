# Auftrag für Claude auf der WS08: Orakel-Online-Test (SSLP)

Stand 30.11.2026, geschrieben von Claude auf dem Mac des Nutzers. Dieses Dokument ist dein Auftrag. Es gelten dieselben
Regeln wie im vorigen Auftrag (`AUFTRAG_IOR.md`, Abschnitt „Regeln“); die Umgebung `.venv-g10` (Gurobi 10.0.3) ist
schon eingerichtet. Verfahren und Messgrößen stehen im Kopf von `netz_sslp/orakel_online.py`.

## Ziel

Trägt unser Konzept, wenn der Vorschlag perfekt ist? Zwei Arme je Testinstanz (sslp1_20_100_50, sslp2_30_70_50,
sslp3_40_50_50, sslp1_50_40_50), sonst alles gleich (C&L-Nachbau RstrMIP, K = 10, δ = 0,5, α = 1, earlyTmn,
Zeitlimit 3.600 s Wirtszeit):
- **cl:** C&L-Nachbau ohne Vorschlag.
- **orakel:** derselbe Wirt, aber je Separation erstes MILP bei λ* und λ* als 11. Richtung im Such-LP. λ* wird online
  wie die Orakel-Labels gerechnet, zu Beginn jeder Runde für alle Szenarien parallel in einem Pool. Die Orakelzeit
  zählt nicht zur Wirtszeit.

Alle 8 Läufe laufen gleichzeitig. Jeder Orakel-Arm hat einen Pool von `--pool` Prozessen. Belegte Kerne also
8 + 4 · pool (Standard 12 → 56).

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`, dann prüfen, dass `BDD3/SSLP/netz_sslp/orakel_online.py` und die vier Testinstanzen unter
  `BDD3/SSLP/daten/chen_luedtke/Instances/sslp/` vorhanden sind.
- **Physische** Kerne und logische Prozessoren, aktuelle Last, andere angemeldete Benutzer.
- Vorschlag für `--pool`: (physische Kerne − 8 Wirte − 4 frei) / 4, abgerundet, höchstens 12. Wichtig: Jeder Prozess
  braucht einen eigenen physischen Kern, sonst bremst der Pool die Wirte und verzerrt die Wirtszeit.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, wenige Minuten)

Aus `BDD3\SSLP`:

```powershell
.venv-g10\Scripts\python.exe -m netz_sslp.orakel_online alle --instanzen sslp1_20_100_50 --zeit 60 --pool 6 --label rauch
```

Erwartet (Mac, Gurobi 10.0.3): beide Rückgaben 0; in `netz_sslp\orakel_online\<zeit>_rauch\cl\sslp1_20_100_50\ergebnis.json`
ist die Schranke nach Runde 1 `-1167.773562079` (`verlauf[0].lb`, auf dem Mac bitgenau); im Orakel-Arm gibt es eine Datei
`orakel.jsonl` mit einer Zeile je Separation (auf dem Mac 35 in 60 s Wirtszeit, alle mit `"orakel_grund": "delta"`).
Melden: die beiden `stdout.log`, die Schranke nach Runde 1, die Zahl der Zeilen in `orakel.jsonl` und „s je MILP“ beider
Arme (`verlauf[-1].unter / verlauf[-1].n_unter`). Danach den Ordner `<zeit>_rauch` löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Volllauf (nach Freigabe)

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft:

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m netz_sslp.orakel_online alle --pool <N>' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Dauer grob 1–3 Stunden (C&L-Arm endet meist nach 8–25 min durch den Frühabbruch; der Orakel-Arm braucht je Runde
  1–2 min Wandzeit für λ*).
- Fortschritt: Zeilen in `orakel.jsonl` je Instanz, Ende je Lauf in `stdout.log` („fertig: …“).
- Den Nutzer erinnern: Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden (der ganze Lauf muss dann neu, weil beide Arme
  gleichzeitig laufen sollen).

### Phase 3: Rückgabe (nach dem Volllauf)

Nur den Ordner des Volllaufs committen und nach Rückfrage pushen:

```powershell
git add BDD3/SSLP/netz_sslp/orakel_online
git commit -m "Orakel-Online-Test IOR"
git push
```

Den Bericht erstellt Claude auf dem Mac (`orakel_online bericht`, braucht die C&L-Ergebnisdateien, die nicht im Repo
sind). Du meldest nur: Rückgaben, Runden und Abbruch je Lauf (aus `stdout.log`), Gesamtdauer.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur den Ordner `BDD3/SSLP/netz_sslp/orakel_online` committen; vor jedem Push fragen.
