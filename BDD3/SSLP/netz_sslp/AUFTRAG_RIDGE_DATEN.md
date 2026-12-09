# Auftrag für Claude auf der WS08: Ridge-Pipeline, Schritt 1 (Trainingsdaten)

Stand 09.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“), soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Plan: `netz_sslp/RIDGE_PLAN.md` (Schritt 1). Verfahren: Kopf von `netz_sslp/ridge_daten.py`; Merkmale
  `netz_sslp/ridge_merkmale.py`, Punkte in N_0,01 und Mastergewinn `netz_sslp/n_eps.py`, Ridge `netz_sslp/ridge.py`.

## Ziel

`netz_sslp.ridge_daten alle` rechnet für alle etwa 9.080 Zustände mit λ*-Label auf gen101–gen112
(`vorversuch_netz/daten_v2`): Merkmale A–D, Startmodell (Ridge auf λ*, außerhalb der Stichprobe), je Zustand λ_c
(Mastergewinn) und das Projektionslabel (Runde 1), dazu die Bewertungsstichprobe (500 Zustände) und `ERGEBNIS.md`.

**Dauer etwa 1,5–2 h** (Probe Mac: 31 MILPs und 22 s je Zustand; 56 CPU-h auf 48 Prozessen) plus etwa 10 min
Rauchtest. Belegung: 48 Prozesse mit je 1 Thread, Startmodell kurz bis etwa 6 GB Speicher. **Nichts anderes
daneben starten** (läuft die Gesamtzeit Stufe 2 noch, erst nach deren Rückgabe beginnen).

## Durchgehender Ablauf

**Alle Phasen laufen ohne Rückfrage nacheinander durch**, Phase 0 bis 3. Fortschritt in
`netz_sslp/ridge_daten/STAND.md` (je Phase: Beginn, Ende, Ergebnis, Korrekturen).

## Selbstkorrektur bei Fehlern

**Erlaubt (ohne Rückfrage):** Fehler beheben, die den Ablauf stoppen oder den Bericht verhindern (Traceback,
Rückgabe ≠ 0, fehlende Datei, Windows-Besonderheiten wie Pfade, Kodierung, Prozessstart, Dateisperren), **nur in
`netz_sslp/ridge_daten.py`, `netz_sslp/n_eps.py`, `netz_sslp/ridge_merkmale.py` und `netz_sslp/ridge.py`**. Die
Korrektur darf den Ablauf reparieren, aber nicht ändern, was berechnet wird.

**Nicht erlaubt (dann anhalten und melden):** Instanzen, Zustände, ε, γ, Zahl der Aufstiege, MILP-Grenzen,
Merkmalsdefinitionen, Faltungen oder Berichtsgrößen ändern; Dateien außerhalb der vier genannten ändern
(insbesondere `sslp_wirte/*`, `vorversuch_netz/*`, `netz_sslp/spann_tests.py`); einen Fehler „beheben“, indem
Zustände übersprungen oder Prüfungen abgeschwächt werden; Fehler in Gurobi (Lizenz, Speicher).

**Je Korrektur:** Ursache am Log (`netz_sslp/ridge_daten/<ordner>/logs/<job>.log`) feststellen, kleinste Änderung,
Eintrag in `netz_sslp/ridge_daten/KORREKTUREN.md` (Zeitpunkt, Phase, Fehler, Ursache, Änderung, warum die Rechnung
unberührt bleibt), lokal committen („Korrektur WS08: …“), nicht pushen. **Höchstens 3 Korrekturen.**

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- Aus `BDD3\SSLP`: `.venv-g10\Scripts\python.exe -m netz_sslp.ridge_daten schaetzen` muss mit
  „9080 Zustände auf 12 Instanzen“ beginnen.
- Läuft noch etwas anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`)? Sind mindestens 48
  physische Kerne und 16 GB Speicher frei? **Wenn nicht: anhalten und melden.**

### Phase 1: Rauchtest (etwa 10 min)

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m netz_sslp.ridge_daten alle --je 4 --teile 1 --parallel 12 --label rauch
```

Bestanden, wenn „Lauf fertig“ ohne Fehlschläge erscheint und `ERGEBNIS.md` im Rauchordner zeigt:
- Rekurs-LP gegen gespeichertes Q^LP ≤ 1e-9, Master-Wiederaufbau ≤ 1e-9;
- h(λ*)/h* Median zwischen 0,99 und 1,01;
- Projektion bestätigt mindestens 0,9 (c0 in N_0,01 + Projektion + Strecke);
- „Box berührt“ 0,000 oder nahe 0.

Danach den Rauchordner löschen (nicht committen) und **ohne Rückfrage mit Phase 2 weitermachen**.

### Phase 2: Lauf

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m netz_sslp.ridge_daten alle --parallel 48 --teile 4' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Ablauf: Stichprobe, Merkmale (12 Jobs, Minuten), Startmodell (ein Prozess, Minuten), MILP-Teil (48 Jobs, je
  Instanz 4 zeitlich zusammenhängende Teile; Fortschritt alle 25 Zustände im Log), Bericht.
- **Das Fenster nicht schließen.** Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf.**
- **Job mit Rückgabe ≠ 0:** Die anderen laufen weiter. Ursache feststellen, wenn erlaubt korrigieren; ist der
  Treiber fertig, mit `--fortsetzen` nachrechnen (rechnet nur fehlende Teile):

```powershell
.venv-g10\Scripts\python.exe -m netz_sslp.ridge_daten alle --fortsetzen netz_sslp\ridge_daten\<zeit> --parallel 48
```

- **Treiber bricht ganz ab:** einmal ohne Rückfrage mit `--fortsetzen` weiter; bricht er erneut ab, anhalten und
  melden.

### Phase 3: Rückgabe

- Alle 48 Teile da und `ERGEBNIS.md` geschrieben (sonst `bericht netz_sslp\ridge_daten\<zeit>`).
- Committen: den Laufordner `netz_sslp/ridge_daten/<zeit>/` (merkmale, start, milp, logs, meta.json,
  stichprobe.json, ERGEBNIS.md; etwa 40 MB), `netz_sslp/ridge_daten/STAND.md` und, falls vorhanden,
  `KORREKTUREN.md`.
- Dem Nutzer melden: Dauer, Fehlschläge, Korrekturen, die Tabelle „Labels je Runde“ aus `ERGEBNIS.md`, Commit.
  **Pushen nach Rückfrage** (vorher `git pull`).

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine weiteren Rechenläufe außer Rauchtest, Lauf und Fortsetzungen.
- Nur die Dateien des Laufs und die Korrekturen committen. Vor jedem Push fragen.
