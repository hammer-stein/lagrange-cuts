# Auftrag für Claude auf der WS08: Ridge-Pipeline, Schritt 1b (Zustände aus NLrb-Pfaden)

Stand 10.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“), soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Plan: `netz_sslp/RIDGE_PLAN.md` (Schritt 1b). Verfahren: Kopf von `netz_sslp/nlrb_daten.py`.

## Ziel

`netz_sslp.nlrb_daten alle` rechnet NLrb σ 0,1 (`reih_zent_b0.05_s0.1`, wie Gesamtzeit Stufe 2) auf den 12 erzeugten
Instanzen gen101–gen112, Wirt bis zum eigenen Ende (kein_cut, 3.600 s Wirtsuhr oder 12 h Wandzeit), und schreibt bei
jedem Orakelaufruf den Zustand mit (λ*, h*, Merkmale, inneres Modell, Master-Stand). Kein MILP-Teil.

**Dauer etwa 7–10 h** (Stufe 2 auf den C&L-Instanzen gleicher Größe: 1,5–9,1 h je Instanz) plus etwa 20 min
Rauchtest. Belegung: 12 Wirtsprozesse und 12 × 4 Orakel-Suchprozesse. **Nichts anderes daneben starten.**

## Durchgehender Ablauf

**Alle Phasen laufen ohne Rückfrage nacheinander durch**, Phase 0 bis 3. Fortschritt in
`netz_sslp/nlrb_daten/STAND.md` (je Phase: Beginn, Ende, Ergebnis, Korrekturen).

## Selbstkorrektur bei Fehlern

**Erlaubt (ohne Rückfrage):** Fehler beheben, die den Ablauf stoppen oder den Bericht verhindern (Traceback,
Rückgabe ≠ 0, fehlende Datei, Windows-Besonderheiten wie Pfade, Kodierung, Prozessstart, Dateisperren), **nur in
`netz_sslp/nlrb_daten.py`**. Die Korrektur darf den Ablauf reparieren, aber nicht ändern, was gerechnet oder
mitgeschrieben wird.

**Nicht erlaubt (dann anhalten und melden):** Arm, Instanzen, Zeitgrenzen, Orakel-Pool oder mitgeschriebene Größen
ändern; Dateien außerhalb von `netz_sslp/nlrb_daten.py` ändern (insbesondere `reihung/*`, `sslp_wirte/*`,
`netz_sslp/ridge_merkmale.py`, `netz_sslp/n_eps.py`); Fehler im Wirt, im Orakel oder in Gurobi (Lizenz, Speicher).
Ausnahme: Bricht ein Job mit einem Fehler im Orakel ab (z. B. Gurobi-Status 9 in der λ*-Suche), wird er nach dem Ende
des Treibers **einmal unverändert** mit `--fortsetzen` nachgerechnet; erst ein zweiter Abbruch wird gemeldet.

**Je Korrektur:** Ursache am `stdout.log` des Jobs feststellen, kleinste Änderung, Eintrag in
`netz_sslp/nlrb_daten/KORREKTUREN.md`, lokal committen („Korrektur WS08: …“), nicht pushen. **Höchstens 3
Korrekturen.**

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Läuft noch etwas anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)? Sind mindestens 60
  physische Kerne und 32 GB Speicher frei? **Wenn nicht: anhalten und melden.**

### Phase 1: Rauchtest (etwa 20 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.nlrb_daten alle --instanzen gen101_20_100_50,gen110_50_40_50 --zeit 60 --label rauch
```

Bestanden, wenn „Lauf fertig“ erscheint, beide Rückgaben 0 sind und `ERGEBNIS.md` im Rauchordner je Instanz
Zustände > 0, „h* > 0“ nahe 1 und eine Master-Prüfung ≤ 1e-9 zeigt. Danach den Rauchordner löschen (nicht
committen) und **ohne Rückfrage mit Phase 2 weitermachen**.

### Phase 2: Lauf

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m netz_sslp.nlrb_daten alle' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt: je Instanz `stdout.log`, `verlauf.jsonl` (eine Zeile je Iteration) und `zustaende.npz` (alle 200
  Zustände gesichert).
- **Das Fenster nicht schließen.** Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf.**
- **Job mit Rückgabe ≠ 0 oder Treiber bricht ab:** Die anderen laufen weiter; nach dem Ende des Treibers einmal
  ohne Rückfrage fortsetzen (fertige Instanzen bleiben, abgebrochene rechnen aus ihrem Orakel-Cache neu, der Pfad ist
  deterministisch):

```powershell
.venv-g10\Scripts\python.exe -m netz_sslp.nlrb_daten alle --fortsetzen netz_sslp\nlrb_daten\<zeit>
```

### Phase 3: Rückgabe

- `ERGEBNIS.md` steht im Laufordner (sonst `bericht netz_sslp\nlrb_daten\<zeit>`).
- Committen: den Laufordner `netz_sslp/nlrb_daten/<zeit>/` (je Instanz `zustaende.npz`, `fertig.json`,
  `stdout.log`, `verlauf.jsonl`, `reihung.jsonl`, `orakel_cache.jsonl`, `auftrag.json`; dazu `meta.json`,
  `ERGEBNIS.md`), `netz_sslp/nlrb_daten/STAND.md` und, falls vorhanden, `KORREKTUREN.md`.
- Dem Nutzer melden: Dauer, Rückgaben, Korrekturen, Tabelle aus `ERGEBNIS.md`, Commit. **Pushen nach Rückfrage**
  (vorher `git pull`).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine weiteren Rechenläufe außer Rauchtest, Lauf und Fortsetzungen.
- Nur die Dateien des Laufs und die Korrekturen committen. Vor jedem Push fragen.
