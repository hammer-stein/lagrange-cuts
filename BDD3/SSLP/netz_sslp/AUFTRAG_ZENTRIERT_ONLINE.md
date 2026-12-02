# Auftrag für Claude auf der WS08: zentrierte Suche online (SSLP, Stufe 2)

Stand 02.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `AUFTRAG_IOR.md` und den
Orakel-Aufträgen; Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenzpfad wie zuletzt (`GRB_LICENSE_FILE` auf
`C:\Users\ufvsr\Documents\gurobi.lic` setzen). Verfahren und Vorab-Regel im Kopf von `netz_sslp/orakel_online.py`
(Abschnitt „Zentrierte Suche“) und `sslp_wirte/zentriert.py`.

## Ziel

Stufe 1 (Offline-Filter, Commit 5be6bec) hat die Variante Z3 ausgewählt: Such-LP zentriert um den Vorschlag λ', mit
Umzentrieren auf den besten Punkt und λ' als eigener Richtung. Jetzt online, gepaart in **einem** Lauf gegen den
bisherigen Ansatz (λ' als erstes MILP und 11. Richtung). σ = 0,3 statt 0,5 (Beschluss des Nutzers 02.12.2026; bei
0,5 ist Z3 offline in Runde 1–3 deutlich schwächer als RLS ohne Vorschlag). Arme je Testinstanz (dieselben vier):
- **cl:** RLS-Nachbau ohne Vorschlag.
- **orakel, orakel_s0.1, orakel_s0.3:** bisheriger Ansatz mit λ* exakt bzw. gestört (σ im slog-Raum wie am 01.12.).
- **zentriert, zentriert_s0.1, zentriert_s0.3:** zentrierte Suche Z3 mit demselben λ'.

28 Läufe gleichzeitig: 28 Wirte + 24 Orakel-Arme × `--pool 2` Prozesse. Die Wirte warten meist auf λ*; im Lauf vom
01.12. (20 Wirte, Pool 2) waren gleichzeitig nur ≈ 25 Kerne voll belegt.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

`git pull`; prüfen, dass `sslp_wirte/zentriert.py` da ist und `orakel_online.py` bei `--art` die Werte
`start,zentriert` kennt. **Läuft noch ein anderer Rechenlauf**: nicht starten, sondern melden (die Wirtszeit soll
nicht unter Parallellast leiden). Sonst Last und freie physische Kerne melden.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, wenige Minuten)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.orakel_online alle --instanzen sslp1_20_100_50 --zeit 60 --pool 2 --sigma 0 --art start,zentriert --label rauch
```

Erwartet: Rückgaben 0 für `cl`, `orakel` und `zentriert`; in `zentriert\sslp1_20_100_50\auftrag.json` steht
`"vorschlag_modus": "zentriert"`; `zentriert\sslp1_20_100_50\orakel.jsonl` hat je Zeile die Felder `"n_umz"` und
`"h_start"` (am Mac in Runde 1 meist `"milps": 1` und `"start_behalten": true`). Melden: die drei `stdout.log` und die
Zahl der Zeilen in beiden `orakel.jsonl`. Danach den Rauch-Ordner löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Volllauf (nach Freigabe)

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m netz_sslp.orakel_online alle --sigma 0,0.1,0.3 --art start,zentriert --pool 2 --label zentriert' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Dauer grob 5–7 Stunden (Lauf vom 01.12. mit Pool 2: bis 5,7 h).
- Fortschritt: Zeilen in `orakel.jsonl` je Arm und Instanz, „fertig: …“ in `stdout.log`.
- Während des Laufs **keine weiteren Rechenläufe** starten.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein Lauf ab: nicht selbst neu starten, sondern melden (der ganze Lauf muss dann neu, weil alle Arme
  gleichzeitig laufen sollen).

### Phase 3: Rückgabe

```powershell
git add BDD3/SSLP/netz_sslp/orakel_online
git commit -m "Zentrierte Suche online IOR"
git push
```

Vor dem Push fragen. Melden: Rückgaben, Runden und Abbruch je Lauf (aus `stdout.log`), Gesamtdauer, „s je MILP“ von
cl (Kontrolle der Last, erwartet 0,18–0,31 s). Den Bericht mit der Vorab-Regel Stufe 2 erstellt Claude auf dem Mac.

## Regeln (zusätzlich)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur den Ordner `BDD3/SSLP/netz_sslp/orakel_online` committen; vor jedem Push fragen.
