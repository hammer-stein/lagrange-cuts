# Auftrag für Claude auf der WS08: CFL-S – Paket A Abschluss (`S1b` Tab. 2, `K* = K3`, Gurobi 13)

Stand 22.12.2026. Nach dem bestandenen 1-h-G13-Check (`20261222-095927_g13_check8`: `K3` gewinnt 8/8 gegen `K1`, LB `2,09 %`, UB `0,64 %`) ist **`K* = K3`** (`δ₀ = 0,001`, `bdd3_extensions` mit E3 `MIPGap = 0,5 %`) als BDD3-Konfiguration auf CFL-S festgelegt.

Dieser Lauf schließt **Paket A** von CFL-S vollständig ab, indem **Stufe B (`S1b`: Tab. 2, Gesamtlauf mit Branch-and-Cut)** auf allen 16 Bodur-Instanzen unter **Gurobi 13** und niedriger Last (`P = 16`) gerechnet wird.

## Umfang

- **Instanzen:** alle 16 (`cap101–134`)
- **Verfahren:** `BDD3 K3` (`paper_full`: max. `10 h` gesamt, Wurzel `≤ 5 h`, Ziel `1 %`, `SoftMemLimit = 8 GB`, 1 Thread je Auftrag)
- **Seed:** `0` → **16 Aufträge insgesamt**
- **Parallelität:** **`P = 16`** (1 Welle → max. **10 Stunden** Wandzeit; die Gruppen `101–124` sind deutlich früher fertig)

## Umgebung (Gurobi 13)

Alle Befehle in PowerShell aus `BDD3\CFLS`:

```powershell
$G13 = "..\PROX\.venv-g13\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

### Block 0: Kurzprüfung (~1 min)

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'"
& $G13 -m pytest -o addopts='' -q tests/test_paket_a.py
```

### Block 1: `S1b` anlegen & starten (1 Welle, `P = 16`, max. 10 h)

```powershell
& $G13 -m cfls.paket anlegen --label s1b_g13_k3 --saaten 0 --konfigs K3 --gurobi-major 13 --instanzen alle
# $Suite auf den ausgegebenen Suite-Pfad setzen (z. B. ergebnisse\20261222-..._s1b_g13_k3)
& $G13 -m cfls.paket starten $Suite --parallel 16 --nur-b --wahl K3 --fortsetzen
```

### Block 2: Auswertung & HALT

Nach Abschluss (`URTEIL S1b: K*=K3 tab2=<X>/16`):
- `ERGEBNIS.md` enthält Gruppenmittel gegen Rahmaniani Tab. 2 (`101–104` bis `131–134`) sowie alle 16 Einzelinstanzen (Status, Zeit, Endlücke, LB-/UB-Orakellücke, gelöst).
- **HALT (Ende Paket A für CFL-S).** Nur die kompakten Ergebnisdateien (`meta.json`, `ERGEBNIS.md`, `URTEIL.txt`, `lauf.log` — keine `lauf/`-Logs) committen und pushen, dann kurz berichten (`gelöst/16`, Gruppenzeiten vs. Paper Tab. 2, Auffälligkeiten).

## Erlaubt / Nicht erlaubt

- **Erlaubt:** `--fortsetzen` nach Abbruch.
- **Nicht erlaubt:** Parallelität über `16` erhöhen, `S2`/`S3`/`S4` starten, bestehende Ergebnisse überschreiben.
