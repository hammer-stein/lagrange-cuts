# Auftrag für Claude auf der WS08: gestörtes Orakel (SSLP)

Stand 01.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `AUFTRAG_IOR.md` und
`AUFTRAG_ORAKEL_ONLINE.md`; Umgebung `.venv-g10` und Lizenzpfad wie im Lauf vom 30.11. (`GRB_LICENSE_FILE` auf
`C:\Users\ufvsr\Documents\gurobi.lic` setzen). Verfahren im Kopf von `netz_sslp/orakel_online.py`.

## Ziel

Der Orakel-Online-Test vom 30.11. zeigt: Mit exaktem λ* als Vorschlag erreicht C&L die 1-%-Lücke 45 % schneller.
Jetzt: Wie genau muss der Vorschlag sein? Arme je Testinstanz (dieselben vier):
- **cl:** C&L-Nachbau ohne Vorschlag (Bezug im selben Lauf).
- **orakel_s0.1, orakel_s0.25, orakel_s0.5, orakel_s1:** wie der Orakel-Arm, aber λ* gestört mit σ im slog-Raum.

20 Läufe gleichzeitig: 20 Wirte + 16 Orakel-Arme × `--pool` Prozesse (Standard hier 2 → 52 von 64 physischen Kernen).

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

`git pull`; prüfen, dass `orakel_online.py` die Option `--sigma` hat; Last und freie physische Kerne. Vorschlag
für `--pool`: (physische Kerne − 20 Wirte − 4 frei) / 16, abgerundet, mindestens 1.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, wenige Minuten)

Aus `BDD3\SSLP` (Lizenzpfad im selben Fenster gesetzt):

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.orakel_online alle --instanzen sslp1_20_100_50 --zeit 60 --pool 2 --sigma 0.5 --label rauch
```

Erwartet: Rückgaben 0 für `cl` und `orakel_s0.5`; in `orakel_s0.5\sslp1_20_100_50\orakel.jsonl` je Zeile ein Feld
`"huber"` (im Mittel etwa 0,12). Melden: beide `stdout.log`, Zahl der Zeilen und Mittel von `huber` in
`orakel.jsonl`. Danach den Rauch-Ordner löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Volllauf (nach Freigabe)

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m netz_sslp.orakel_online alle --sigma 0.1,0.25,0.5,1 --pool <N> --label stoerung' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Dauer grob 3–6 Stunden: Der Pool je Orakel-Arm ist klein, und gestörte Arme brauchen eher mehr Runden.
- Fortschritt: Zeilen in `orakel.jsonl` je Arm und Instanz, „fertig: …“ in `stdout.log`.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden.

### Phase 3: Rückgabe

```powershell
git add BDD3/SSLP/netz_sslp/orakel_online
git commit -m "Gestoertes Orakel IOR"
git push
```

Vor dem Push fragen. Melden: Rückgaben, Runden und Abbruch je Lauf (aus `stdout.log`), Gesamtdauer. Den Bericht
erstellt Claude auf dem Mac.
