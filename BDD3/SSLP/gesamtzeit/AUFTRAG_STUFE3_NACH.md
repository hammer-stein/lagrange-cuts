# Auftrag für Claude auf der WS08: Stufe 3, B&C an weiteren Ständen nachrechnen (beschreibend)

**Nicht mehr ausführbar (11.12.2026):** Die `cuts.npz` von Stufe 3 sind gelöscht. Ersatz: `gesamtzeit/AUFTRAG_STUFE3B.md`.

Stand 11.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“), soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Verfahren: Kopf von `gesamtzeit/nachbnc.py`. Anlass und Einordnung: `reihung/PROTOKOLL.md`, Abschnitt „Stufe 3,
  Nachrechnung des B&C an weiteren Ständen“.

## Ziel

`gesamtzeit.nachbnc alle` liest die Wirtsläufe des Stufe-3-Laufs `gesamtzeit/laeufe/20261210-211649_stufe3_ridge`
(Master-Zeilen `cuts.npz`, Verläufe) und rechnet den Branch & Cut an weiteren Ständen, **ohne neuen Wirtslauf**.

- **Wirtsläufe:** die drei Ridge-Arme und Lbb, 4 × 12 = 48 Jobs.
- **Stände je Wirtslauf:**
  - Abbruchregel mit KP 0,25 / 0,5 / 0,75 / 1 / 1,5 / 2 % und Ende;
  - erster Stand mit Lücke zu z* ≤ 1 / 0,5 / 0,25 %;
  - gleiche Stände werden zusammengefasst, das sind 4–9 je Job.
- **B&C:** 1 Thread, Limit 3.600 s, Leiterregel.

**Dauer etwa 1–2,5 h.** Lange dauern nur Stände mit großer Lücke bei den Ridge-Armen; in Stufe 3 brauchte der B&C am
1-%-Stand bis zu 3.600 s. Alle 48 Jobs starten zugleich. **Nichts anderes daneben starten.**

## Voraussetzung: `cuts.npz` des Stufe-3-Laufs

Der Lauf braucht die `cuts.npz` unter `gesamtzeit\laeufe\20261210-211649_stufe3_ridge\<arm>\<instanz>\`. Sie sind
nicht im Repo, sondern liegen nur auf der WS08. **Sind sie gelöscht, ist dieser Auftrag nicht ausführbar: anhalten
und melden.** Dann müsste der Wirt neu laufen; das ist ein eigener Auftrag.

## Durchgehender Ablauf

Alle Phasen laufen ohne Rückfrage nacheinander durch. Fortschritt in `gesamtzeit/laeufe/STAND_STUFE3_NACH.md` (je
Phase: Beginn, Ende, Ergebnis, Korrekturen).

**Selbstkorrektur** wie in `gesamtzeit/AUFTRAG_STUFE2.md`, aber nur in `gesamtzeit/nachbnc.py`:
- Erlaubt sind Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren).
- Nicht erlaubt: Stände, Limits, Leiterregel oder Prüfungen ändern; andere Dateien ändern.
- Höchstens 3 Korrekturen, je ein Eintrag in `gesamtzeit/KORREKTUREN.md`, lokal committen, nicht pushen.

## Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Aus `BDD3\SSLP` die `cuts.npz` zählen:

```powershell
(Get-ChildItem gesamtzeit\laeufe\20261210-211649_stufe3_ridge -Recurse -Filter cuts.npz | Where-Object { $_.Directory.Parent.Name -match 'ridge|^lg$' }).Count
```

  Das muss `48` ergeben.
- Läuft noch etwas anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)?

**Anhalten und melden**, wenn weniger als 48 `cuts.npz` da sind oder etwas anderes läuft.

## Phase 1: Rauchtest (etwa 5 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.nachbnc alle gesamtzeit\laeufe\20261210-211649_stufe3_ridge --instanzen sslp3_50_40_50 --bnc-limit 60 --label rauch_nach
```

Bestanden, wenn:
- vier Zeilen „fertig … Rückgabe 0“ erscheinen;
- je Job in `stdout.log` Zeilen „Stand … optimal nach … s“ oder „Limit“ stehen;
- `ERGEBNIS.md` im Rauchordner unter „Prüfungen“ eine LP-Abweichung ≤ 1e-6 zeigt.

Danach den Rauchordner `gesamtzeit\laeufe\*_rauch_nach\` löschen und **ohne Rückfrage mit Phase 2 weitermachen.**
Der Rauchtest liest die Quelle nur; sie bleibt unverändert.

## Phase 2: Lauf

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.nachbnc alle gesamtzeit\laeufe\20261210-211649_stufe3_ridge' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: Fenster („fertig … Rückgabe …“), `meta.json`, je Job `stdout.log` und `bnc.jsonl`, `lastprobe.jsonl`.
- **Das Fenster nicht schließen.** Die Verbindung zu trennen ist in Ordnung, **abmelden beendet den Lauf**.
- Job mit Rückgabe ≠ 0 oder Abbruch des Treibers: nach dem Ende des Treibers einmal fortsetzen. Fertige Stände
  bleiben dabei erhalten.

```powershell
.venv-g10\Scripts\python.exe -m gesamtzeit.nachbnc alle --fortsetzen gesamtzeit\laeufe\<zeit>_stufe3_nach
```

## Phase 3: Rückgabe

- `ERGEBNIS.md` steht im Laufordner (sonst `… gesamtzeit.nachbnc bericht gesamtzeit\laeufe\<zeit>_stufe3_nach`).
- Committen: den Laufordner `gesamtzeit/laeufe/<zeit>_stufe3_nach/` und `gesamtzeit/laeufe/STAND_STUFE3_NACH.md`, dazu
  falls vorhanden `gesamtzeit/KORREKTUREN.md`.
- Dem Nutzer melden: Rückgaben, Dauer, Korrekturen und die drei Tabellen aus `ERGEBNIS.md` (Regel-Stände, gegen Lbb,
  gleiche Lücke). **Pushen nach Rückfrage** (vorher `git pull`).
- **Die `cuts.npz` von Stufe 3 nicht löschen**, bis der Nutzer es sagt.
