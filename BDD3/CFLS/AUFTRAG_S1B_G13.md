# Auftrag für Claude auf der WS08: CFL-S – Vorab-Check G10 vs. G13 + Paket A Abschluss (`S1b` Tab. 2, `K* = K3`)

Stand 22.12.2026. **`K* = K3`** (`δ₀ = 0,001`, `bdd3_extensions` mit E3 `MIPGap = 0,5 %`) ist festgelegt. Da im bisherigen Vergleich Gurobi-Version (`10.0.3` vs. `13.0.1`) und Parallelität (`P = 48` vs. `P = 16`) vermischt waren, läuft vor `S1b` ein sauberer, verschränkter **1-h-Vorab-Check G10 vs. G13 bei exakt gleicher Last (`P = 16`)**, gefolgt von einer festen Entscheidungsregel und dem automatischen Start von **`S1b` (Tab. 2, 16 Instanzen, `P = 16`)** mit dem Gewinner.

## Ablauf & Entscheidungsregel

1. **Phase 1 — Vorab-Check G10 vs. G13 (1 Welle ≈ 1 h, `P = 16`):**
   - **8 Instanzen** (2 je Gruppe): `cap101, cap103, cap112, cap113, cap122, cap123, cap132, cap134`
   - **`K3`**, Seed `0`, `paper_root` (`3.600 s`, 1 Thread)
   - **Verschränkt:** `8 × G10 + 8 × G13` = **16 Aufträge gleichzeitig** bei `P = 16` → exakt dieselbe Maschinenlast.
2. **Entscheidungsregel (`cfls.s1b_g10_g13.entscheide_g10_g13`):**
   - **Standard ist `G10`** (konsistent mit den anderen Problemen und dem Hauptlauf).
   - `G13` gewinnt eine Instanz, wenn `LB_G13 < LB_G10 − 0,05 pp` oder (`|LB_G13 − LB_G10| ≤ 0,05 pp` und `Zeit_G13 ≤ 0,90 · Zeit_G10`).
   - **`G13` wird nur gewählt, wenn ALLE drei Bedingungen gelten:**
     1. `G13` gewinnt mindestens **6 von 8** Instanzen,
     2. mittlere LB-Lücke mind. **0,25 pp besser** (`Ø LB_G10 − Ø LB_G13 ≥ 0,25 pp`),
     3. keine UB-Verschlechterung (`Ø UB_G13 ≤ Ø UB_G10 + 0,10 pp`).
   - Sonst bleibt es bei **Standard `G10`**.
   - Ergebnis steht in `VERGLEICH_G10_G13.md`, `vergleich_g10_g13.json` und `URTEIL.txt`.
3. **Phase 2 — `S1b` Tab. 2 (1 Welle, max. 10 h, `P = 16`, automatisch mit dem Gewinner):**
   - **Alle 16 Instanzen (`cap101–134`)**, `BDD3 K3`, `paper_full` (`10 h` gesamt, Wurzel `≤ 5 h`, Ziel `1 %`, `SoftMemLimit = 8 GB`, 1 Thread), Seed `0`.

## Umgebung

Alle Befehle in PowerShell aus `BDD3\CFLS`:

```powershell
$G10 = "..\SSLP\.venv-g10\Scripts\python.exe"
$G13 = "..\PROX\.venv-g13\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

### Block 0: Kurzprüfung (~1 min)

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'"
& $G10 -c "import gurobipy as gp; print('G10:', gp.gurobi.version())"
& $G13 -c "import gurobipy as gp; print('G13:', gp.gurobi.version())"
& $G10 -m pytest -o addopts='' -q tests/test_paket_a.py
```

### Block 1: Anlegen & durchlaufen lassen (Phase 1 ~1 h + Phase 2 max. 10 h)

```powershell
& $G10 -m cfls.s1b_g10_g13 anlegen --label s1b_cfls --python-g10 $G10 --python-g13 $G13
# $Suite auf den ausgegebenen Suite-Pfad setzen (z. B. ergebnisse\20261222-..._s1b_cfls)
& $G10 -m cfls.s1b_g10_g13 starten $Suite --parallel 16 --fortsetzen
```

### Block 2: Auswertung & HALT

Nach Abschluss (`URTEIL G10_VS_G13: …` und `URTEIL S1b: solver=G10|G13 K*=K3 tab2=<X>/16`):
- **HALT (Ende Paket A für CFL-S).** Nur die kompakten Ergebnisdateien (`meta.json`, `VERGLEICH_G10_G13.md`, `vergleich_g10_g13.json`, `ERGEBNIS.md`, `URTEIL.txt`, `lauf.log` — keine `lauf/`-Logs) committen und pushen, dann kurz berichten:
  1. G10-vs.-G13-Entscheidung (`VERGLEICH_G10_G13.md`),
  2. Tab.-2-Ergebnisse (`gelöst/16`, Gruppenzeiten vs. Paper Tab. 2, Auffälligkeiten).

## Erlaubt / Nicht erlaubt

- **Erlaubt:** `--fortsetzen` nach Abbruch.
- **Nicht erlaubt:** Parallelität über `16` erhöhen, Entscheidungsregel ändern, `S2`/`S3`/`S4` starten, bestehende Ergebnisse überschreiben.
