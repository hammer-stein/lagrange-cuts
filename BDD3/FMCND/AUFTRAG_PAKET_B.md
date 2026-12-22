# Auftrag für Claude auf der WS08: FMCND – Paket B (RLS-Eichung `S2`)

Stand 22.12.2026. Nach der verbindlichen Dreiteilung (`codex_pakete/STRUKTUR.md`): Paket A (`S0` + `S1`: EF 50/50 optimal, `K* = K3`, Gate `G-FMCND` bestanden, Tab. 2 BDD3 `15/15`) ist vollständig abgeschlossen. **Paket B** eicht ausschließlich den RLS-Wirt (`S2`: `R1` mit `K = 10`, `δ = 0,5` vs. `R2` mit `K = 20`, `δ = 0,5`; `α = 1,0` fest) auf den **20 Entwicklungsinstanzen `E`** (`r04, r05, r07, r08`, Korrelation `0.2`, `16` Szenarien), prüft jede gelöste Lösung gegen die bewiesenen EF-Optima aus Paket A und friert **`RLS*`** ein. **HALT nach S2.**

## Umfang

- **Instanzen:** 20 Entwicklungsinstanzen `E` (`r04/05/07/08.{1,3,5,7,9}-c0.2-s16`)
- **Kandidaten:** `R1` (`K = 10`, `δ = 0,5`, Frühabbruch) vs. `R2` (`K = 20`, `δ = 0,5`, Frühabbruch), verschränkt je Instanz
- **Seed:** `0`, Zeitlimit `7.200 s` (2 h) je Auftrag, Ziel `1 %`, 1 Thread je Auftrag → **40 Aufträge insgesamt**
- **Parallelität:** **`P = 20`** (2 Wellen à max. 2 h → **max. 4 h Wandzeit** bei niedriger Last)
- **Wahlregel (`regel_s2`):** `R2` nur, wenn `SGM(R2) <= 0,95 · SGM(R1)`; sonst `R1`. Bei UB-Abweichung gegen EF-Optima: **HALT**.

## Umgebung

Alle Befehle in PowerShell aus `BDD3\FMCND`:

```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

### Block 0: Kurzprüfung (~2 min)

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'"
& $G -m pytest -o addopts='' -q tests/test_paket_a.py tests/test_rls_wirt.py
```

### Block 1: `S2` anlegen & starten (40 Aufträge, `P = 20`, max. 4 h)

```powershell
& $G -m fmcnd.paket anlegen --label paket_b_s2 --saaten 0
# $Suite auf den ausgegebenen Suite-Pfad setzen (z. B. ergebnisse\20261222-..._paket_b_s2)
# $EfSuite zeigt auf die fertige Paket-A-Suite mit den 50 bewiesenen EF-Optima:
$EfSuite = "ergebnisse\20261222-010548_paket_a"
& $G -m fmcnd.paket starten $Suite --nur-s2 --ef-suite $EfSuite --parallel 20 --fortsetzen
```

### Block 2: Auswertung & HALT

Nach Abschluss (`URTEIL S2: RLS=R1|R2 sgm_R1=... sgm_R2=...`):
- **HALT (Ende Paket B für FMCND).** Nur die kompakten Ergebnisdateien (`meta.json`, `wahl_s2.json`, `ERGEBNIS.md`, `URTEIL.txt`, `lauf.log` — keine `cuts.npz` oder `bnc.log`) committen und pushen, dann kurz berichten (`RLS*`, `SGM(R1)` vs. `SGM(R2)`, gelöst/20, ggf. `π₀`-Skalenauffälligkeiten).

## Erlaubt / Nicht erlaubt

- **Erlaubt:** `--fortsetzen` nach Abbruch.
- **Nicht erlaubt:** `α` verändern (nur bei massenhaft verworfenen Cuts mit `π₀ ≤ 10⁻⁶` im Bericht melden), `S3`/`S4` starten, Paket-A-Ergebnisse verändern.
