# Auftrag für Claude auf der WS08: Offline-Filter zentrierte Suche (SSLP, Stufe 1)

Stand 02.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `AUFTRAG_IOR.md` und den
Orakel-Aufträgen; Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenzpfad wie zuletzt (`GRB_LICENSE_FILE` auf
`C:\Users\ufvsr\Documents\gurobi.lic` setzen). Verfahren und Vorab-Regel im Kopf von `netz_sslp/zentriert.py` und
`netz_sslp/zentriert_offline.py`.

## Ziel

Offline, ohne Master: Je Separation der Stichprobe aus den Spann-Tests v2 (20 Instanzen × 25, ohne die 4
Testinstanzen; Daten `vorversuch_netz/daten_v2`, Labels `orakel_labels/voll_ac10_d0.001`, beides im Repo) laufen
17 Arme: B10 (RLS ohne Vorschlag) und je σ ∈ {0; 0,1; 0,3; 0,5} der bisherige Start-Ansatz sowie die zentrierten
Varianten Z1, Z2, Z3. Der Bericht entscheidet nach der Vorab-Regel, ob und mit welcher Variante Stufe 2 (Online-Lauf,
eigenes Paket) folgt. Den Bericht erstellt Claude auf dem Mac.

Kosten auf dem Mac: rund 12 s je Separation für alle 17 Arme, also etwa 1,7 CPU-h insgesamt. Mit 20 parallelen
Prozessen (je ein Kern, eine Instanz) auf der WS08 grob 15–30 min.

## Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Stand prüfen (nur lesen)

`git pull`; prüfen, dass `netz_sslp/zentriert.py` und `netz_sslp/zentriert_offline.py` da sind. **Läuft noch ein
anderer Rechenlauf**: melden; dieser Lauf braucht nur 20 Kerne und darf parallel laufen, wenn insgesamt höchstens
≈ 56 physische Kerne belegt sind. Last und freie physische Kerne melden.

**Dann anhalten.**

### Phase 1: Rauchtest (nach Freigabe, wenige Minuten)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.zentriert_offline alle --instanzen gen101_20_100_50 --je-instanz 2 --parallel 1 --ziel netz_sslp\orakel_labels\zentriert_rauch
```

Erwartet: Zeile „gen101_20_100_50: … s“ ohne „FEHLER“, danach ein Bericht mit 2 Separationen; bei σ = 0 haben alle
Arme außer B10 q = 1,00 und 1 MILP (am Mac so). Melden: Laufzeit und die Tabelle „Vorab-Regel“. Danach den Ordner
`netz_sslp\orakel_labels\zentriert_rauch` löschen (nicht committen).

**Dann anhalten.**

### Phase 2: Volllauf (nach Freigabe)

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m netz_sslp.zentriert_offline alle --parallel 20' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Ausgabe: `netz_sslp\orakel_labels\zentriert\voll_ac10_d0.001\<instanz>.npz` und `BERICHT.md`.
- Abgebrochene Instanzen werden beim erneuten Aufruf derselben Zeile nachgeholt (fertige werden übersprungen). Nur
  nach Rücksprache neu starten.

### Phase 3: Rückgabe

```powershell
git add BDD3/SSLP/netz_sslp/orakel_labels/zentriert
git commit -m "Offline-Filter zentrierte Suche IOR"
git push
```

Vor dem Push fragen. Melden: Laufzeit je Instanz (aus der Konsolenausgabe), Gesamtdauer, etwaige „FEHLER“-Zeilen.

## Regeln (zusätzlich)

- Keine Code-Änderungen ohne Rücksprache; keine weiteren Rechenläufe.
- Nur den Ordner `BDD3/SSLP/netz_sslp/orakel_labels/zentriert` committen; vor jedem Push fragen.
