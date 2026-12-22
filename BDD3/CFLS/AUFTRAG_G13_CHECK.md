# Auftrag für Claude auf der WS08: CFL-S – 1-h-Check Gurobi 13 & geringe Last (`K1` vs. `K3`)

Stand 22.12.2026. Kurzes Diagnosepaket (~1 Stunde Wandzeit), um auf **8 repräsentativen Instanzen** (2 je Gruppe) unter **Gurobi 13** und **niedriger Last (`P = 16`)** zwei Fragen direkt zu klären:
1. Erreichen wir mit Gurobi 13 + niedriger Last wieder die Paper-Nähe des früheren G13-Laufs?
2. Ist **`K1`** (damalige Konfiguration: `core+E2`, `δ₀ = 0,001`, ohne E3) oder **`K3`** (identisch + `E3`, `MIPGap = 0,5 %`) besser?

## Umfang

- **Instanzen (8, 2 je Gruppe):** `cap101`, `cap103`, `cap112`, `cap113`, `cap122`, `cap123`, `cap132`, `cap134`
- **Konfigurationen (2):** `K1` (`core+E2`, `δ₀ = 0,001`), `K3` (`bdd3_extensions`, `δ₀ = 0,001`)
- **Seed:** `0` → **16 Aufträge insgesamt**, `paper_root` (`3.600 s` Wurzelbudget, 1 Thread je Auftrag)
- **Parallelität:** **`P = 16`** (12,5 % der 128 logischen Kerne → **1 Welle ≈ 1 Stunde**)

## Umgebung (Gurobi 13)

Alle Befehle in PowerShell aus `BDD3\CFLS`:

```powershell
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

### Block 0: Gurobi-13-venv prüfen / anlegen (~2 min)

1. Prüfen, ob kein anderer `python.exe`-Prozess läuft (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`).
2. Falls `..\PROX\.venv-g13\Scripts\python.exe` noch nicht existiert, einmalig anlegen:
   ```powershell
   python -m venv ..\PROX\.venv-g13
   $G13 = "..\PROX\.venv-g13\Scripts\python.exe"
   & $G13 -m pip install -U pip
   & $G13 -m pip install "gurobipy==13.0.1" numpy pytest
   ```
   *(Falls `gurobipy==13.0.1` nicht mehr auf PyPI liegt oder eine andere 13.x-Lizenz aktiv ist, die passende `gurobipy>=13,<14` installieren und die genaue Version im Bericht nennen.)*
3. Lizenz- und Pakettest:
   ```powershell
   $G13 = "..\PROX\.venv-g13\Scripts\python.exe"
   & $G13 -c "import gurobipy as gp; m = gp.Model(); print('Gurobi', gp.gurobi.version())"
   & $G13 -m pytest -o addopts='' -q tests/test_paket_a.py
   ```
   - Bei Lizenzfehler für Gurobi 13: **HALT** und melden.

### Block 1: Lauf anlegen & starten (~1 h, 1 Welle bei `P = 16`)

```powershell
$G13 = "..\PROX\.venv-g13\Scripts\python.exe"
& $G13 -m cfls.paket anlegen --label g13_check8 --saaten 0 --konfigs K1 K3 --gurobi-major 13 `
  --instanzen cap101 cap103 cap112 cap113 cap122 cap123 cap132 cap134
# $Suite auf den ausgegebenen Suite-Pfad setzen (z. B. ergebnisse\20261222-..._g13_check8)
& $G13 -m cfls.paket starten $Suite --parallel 16 --nur-a --fortsetzen
```

### Block 2: Auswertung & HALT

Nach Abschluss (`URTEIL S1a: fertig 16/16 (nur Stufe A, ERGEBNIS.md)`):
- `ERGEBNIS.md` enthält sowohl die Gruppenmittel (2/4 je Gruppe gegen Paper Tab. 1/4) als auch die Einzelinstanz-Tabellen für `K1` und `K3`.
- **HALT.** Nur die kompakten Ergebnisdateien (`meta.json`, `ERGEBNIS.md`, `URTEIL.txt`, `wahl.json`, `lauf.log` — keine `lauf/`-Logs) committen und pushen, dann kurz berichten (`K1` vs. `K3` und Vergleich gegen den G10-`P=48`-Lauf).

## Erlaubt / Nicht erlaubt

- **Erlaubt:** `--fortsetzen` nach Abbruch, andere `13.x`-Version falls `13.0.1` nicht verfügbar.
- **Nicht erlaubt:** Parallelität über `16` erhöhen, `S1b`/`S2`/`S3`/`S4` starten, bestehende G10-Ergebnisse verändern.
