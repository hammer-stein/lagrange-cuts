# Auftrag für Claude auf der WS08: CFL-S – Paket B (RLS-Eichung `S2`)

Stand 22.12.2026. Nach der verbindlichen Dreiteilung (`codex_pakete/STRUKTUR.md`): **Paket B** eicht ausschließlich den RLS-Wirt (`S2`: `R1` mit `K = 10`, `δ = 0,5` vs. `R2` mit `K = 20`, `δ = 0,5`; `α = 1,0` fest) auf den **16 Entwicklungsinstanzen `E`** (`cap101-b3` bis `cap134-b3`, alle 16 Orakel liegen in `BDD3/PROX/daten/orakel.json` vor), prüft jede gelöste Lösung gegen das Orakel (`≤ 1 %`) und friert **`RLS*`** ein. **HALT nach S2.**

## Umfang

- **Instanzen:** 16 Entwicklungsinstanzen `E` (`cap101-b3` … `cap134-b3`, Block 3)
- **Kandidaten:** `R1` (`K = 10`, `δ = 0,5`, Frühabbruch) vs. `R2` (`K = 20`, `δ = 0,5`, Frühabbruch), verschränkt je Instanz
- **Seed:** `0`, Zeitlimit `7.200 s` (2 h) je Auftrag, Ziel `1 %`, 1 Thread je Auftrag → **32 Aufträge insgesamt**
- **Parallelität:** **`P = 16`** (2 Wellen à max. 2 h → **max. 4 h Wandzeit** bei niedriger Last)
- **Wahlregel (`cfls.stufen.s2`):** `R2` nur, wenn `SGM(R2) <= 0,95 · SGM(R1)`; sonst `R1`. Bei UB-Abweichung > 1 % vom Orakel: **HALT**.

## Umgebung

Alle Befehle in PowerShell aus `BDD3\CFLS`:

```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

### Block 0: Kurzprüfung (~2 min)

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'"
& $G -m pytest -o addopts='' -q tests/test_paket_a.py tests/test_wirt.py
```

### Block 1: `S2` anlegen & starten (32 Aufträge, `P = 16`, max. 4 h)

```powershell
$Suite = "ergebnisse\$(Get-Date -Format 'yyyyMMdd-HHmmss')_paket_b_s2"
New-Item -ItemType Directory -Path $Suite -Force | Out-Null
& $G -m cfls.stufen s2 $Suite --parallel 16
& $G -m cfls.stufen bericht $Suite
```

### Block 2: Auswertung & HALT

Nach Abschluss (`URTEIL S2: RLS=R1|R2 sgm_R1=... sgm_R2=...`):
- **HALT (Ende Paket B für CFL-S).** Nur die kompakten Ergebnisdateien (`s2.json`, `HAUPTLAUF.md`, `URTEIL.txt`, `lauf.log` — keine `cuts.npz`, `kern.json` oder `bnc.log`) committen und pushen, dann kurz berichten (`RLS*`, `SGM(R1)` vs. `SGM(R2)`, gelöst/16, ggf. `π₀`-Skalenauffälligkeiten).

## Erlaubt / Nicht erlaubt

- **Erlaubt:** `cfls.stufen s2 $Suite --parallel 16` nach Abbruch einfach erneut aufrufen (überspringt fertige Aufträge automatisch).
- **Nicht erlaubt:** `α` verändern (nur bei massenhaft verworfenen Cuts mit `π₀ ≤ 10⁻⁶` im Bericht melden), `S3`/`S4` starten, Paket-A-Ergebnisse verändern.
