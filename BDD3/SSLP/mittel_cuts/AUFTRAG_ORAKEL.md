# Auftrag für Claude auf der WS08: Orakel-PoC λ̄ gegen λ* (SSLP, Szenarienmittel-Cuts Schritt 4)

Stand 02.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“) und `mittel_cuts/AUFTRAG_BASELINE.md`; Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über
`GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`. Verfahren, Arme und Regeln: `mittel_cuts/PROTOKOLL.md`,
Abschnitt „Schritt 4“. Code: `sslp_wirte/lg.py`, `mittel_cuts/orakel.py`, `mittel_cuts/baseline.py`,
`netz_sslp/orakel_labels.py` (`iterlag_separation`, Parameter `start`).

## Ziel

Drei Arme: `lg` (Bezug, Lbb), `lg_sicher_v0.5_b0.2` (λ̄-Arm) und `lg_sicher_v0.5_b0.2_o` (Orakel-Arm: λ* bei
angehaltener Uhr, Cut-MILP bei λ* auf der Uhr). Zeitlimit 3.600 s Wirtszeit.

Je Instanz laufen alle Arme gleichzeitig; der Orakel-Arm hat einen eigenen Pool von 10 Prozessen. Die 16 Instanzen
sind in vier Teile zu je 4 Instanzen geteilt (`--teil 1/4` … `4/4`). Ein Teil belegt also höchstens 4 × (3 + 10) =
52 Prozesse, je einer pro physischem Kern. Speicher höchstens etwa 1,5 GB je Wirt, die Pool-Prozesse deutlich weniger.
`lg` und der λ̄-Arm enden nach höchstens 1 h; der Orakel-Arm braucht dazu die Orakelzeit (Wirtsuhr steht), geschätzt
0,5–2 h. Dauer je Teil also etwa 1,5–3 h, die vier Teile **nacheinander**, gesamt etwa 6–10 h.

**Nicht gleichzeitig mit dem Online-Lauf der zentrierten Suche** (`netz_sslp/AUFTRAG_ZENTRIERT_ONLINE.md`, bis zu
64 Prozesse): Beide brauchen den Großteil der Kerne. Welcher zuerst läuft, entscheidet der Nutzer.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

- `git pull`; prüfen, dass `mittel_cuts/AUFTRAG_ORAKEL.md` vorhanden ist und
  `.venv-g10\Scripts\python.exe -c "from mittel_cuts.baseline import konfig; print(konfig('lg_sicher_v0.5_b0.2_o', 1))"`
  eine Konfiguration mit `'orakel': True` ausgibt.
- Läuft noch etwas anderes (zentrierte Suche, andere Benutzer)? Belegte physische Kerne, freier Speicher. Ein Teil
  braucht 52 Kerne plus 4 frei; sonst nicht starten, sondern melden.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, etwa 5 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --instanzen sslp1_20_100_50 --arme lg,lg_sicher_v0.5_b0.2,lg_sicher_v0.5_b0.2_o --zeit 120 --pool 4 --label rauch
```

Erwartet: alle Rückgaben 0, je Arm eine Zeile „fertig: …“ in `stdout.log`; die Wandzeit des Orakel-Arms liegt über
seiner Zeit (Orakelzeit); `lg_sicher_v0.5_b0.2_o\...\mittel.jsonl` enthält Einträge `"orakel"`. Melden: die
`stdout.log`-Zeilen. Danach den Rauch-Ordner löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Teil 1 bis 4 (jeweils nach Freigabe; der nächste erst, wenn der vorige fertig ist)

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft (für Teil 2–4 `1/4` und `orakel_1`
entsprechend ersetzen):

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.baseline alle --teil 1/4 --arme lg,lg_sicher_v0.5_b0.2,lg_sicher_v0.5_b0.2_o --pool 10 --label orakel_1' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: „fertig: …“ in den `stdout.log` unter `mittel_cuts\laeufe\<zeit>_orakel_<i>\`; beim Orakel-Arm
  wächst `mittel.jsonl` je λ̄-Phase.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden. Der betroffene Teil muss dann neu.
- Nach jedem Teil: dessen Ordner committen und nach Rückfrage pushen (Phase 3), dann den nächsten Teil starten.
  Die Teile dürfen nach Freigabe des Nutzers auch direkt nacheinander laufen, wenn er nicht da ist.

### Phase 3: Rückgabe je Teil

```powershell
git add BDD3/SSLP/mittel_cuts/laeufe/<zeit>_orakel_<i>
git commit -m "Orakel-PoC Szenarienmittel-Cuts IOR, Teil <i>"
git push
```

Melden: Rückgaben, Iterationen, Abbruch und Wandzeit je Lauf (aus `stdout.log`), Dauer. Den Bericht erstellt Claude
auf dem Mac (`python -m mittel_cuts.baseline bericht <teil 1> … <teil 4>`); nach Teil 1 kann der Nutzer eine
Zwischenauswertung anfordern.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur die Ordner `BDD3/SSLP/mittel_cuts/laeufe/<zeit>_orakel_<i>` committen; vor jedem Push fragen.
