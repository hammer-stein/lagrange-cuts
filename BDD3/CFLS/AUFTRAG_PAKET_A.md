# Auftrag für Claude auf der WS08: CFL-S – Paket A (Reproduktion BDD3: S0 + S1)

Stand 20.12.2026. Nach der verbindlichen Dreiteilung (`codex_pakete/STRUKTUR.md`): **Paket A** reproduziert ausschließlich die veröffentlichten Ergebnisse von **Rahmaniani et al. (OR 2020)** (`BDD3` gegen Tab. 1, Tab. 4 und Tab. 2 auf `cap101–134`). **HALT nach S1.** Paket B (RLS-Eichung) und Paket C (NLrb + `S4`) folgen gesondert.

## Grundlagen

- **Plan und Regeln:** `today/plan-cfls-replikation.md` (§§4–5) und `BDD3/CFLS/README.md`.
- **BDD3-Code & Rohdaten:** `BDD3/PROX/bdd3_cfls` und die 16 bitgleichen Bodur-Dateien in `BDD3/PROX/daten/bodur_original` (per `.gitattributes` `-text` unter Windows geschützt; SHA-256-Prüfung beim Laden).
- **Treiber:** `python -m cfls.paket` (rechnet ausschließlich `S1a` `K1–K3` + `S1b` `BDD3 K*` Tab. 2, ohne `S2`).
- **Ausgabe:** `BDD3/CFLS/ergebnisse/<suite>/` mit `meta.json`, `URTEIL.txt`, `wahl.json`, `ERGEBNIS.md`, `lauf.log` und je Auftrag `ergebnis.json` / `status.json`.

## Umgebung

Alle Befehle in PowerShell aus `BDD3\CFLS`:

```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

Gurobi **10.0.3**, **1 Thread** je Auftrag. Neben dem Lauf keine weiteren rechenintensiven Prozesse.

## Ablauf

### Block 0: Stand prüfen (ca. 5 min)
1. Kein anderer Python-Prozess aktiv (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`).
2. Freien Arbeitsspeicher ablesen:
   ```powershell
   $frei = [Math]::Floor((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB)
   ```

### Block 1: S0 Bestand & Tests (ca. 5–10 min)
```powershell
& $G -m pytest -o addopts='' -q tests/test_paket_a.py tests/test_wirt.py
Push-Location ..\PROX
& $G -m pytest -q -m 'not lizenz' --deselect tests/test_00_umgebung.py::test_versionen_eingefroren
Pop-Location
& $G -m cfls.paket anlegen --label paket_a
# $Suite auf den ausgegebenen Suite-Pfad setzen
& $G -m cfls.stufen s0 $Suite --frei-gb $frei
```

| Ergebnis | Weiter |
|---|---|
| Tests grün und `URTEIL S0: … parallel=<P>` | Block 2 mit `$Parallel = <P>` |
| Test rot oder Halt | **Halt**, Bericht |

### Block 2: S1 Replikation BDD3 (`S1a` Tab. 1/4 + `S1b` Tab. 2)
```powershell
& $G -m cfls.paket starten $Suite --parallel $Parallel --fortsetzen
```

Was `cfls.paket starten` automatisch macht:
1. **S1a (Tab. 1 & 4):** `K1`, `K2`, `K3` × 16 Instanzen (`cap101–134`) × 3 Seeds = **144 Aufträge**, `paper_root` (1 h).
2. **Wahlregel `K*`:**
   - Gültig: `BDD3 < BDD1` bei allen 16 Instanzen (Mediane) und mittlere Wurzel-UB-Lücke je Gruppe `<= 1,5 %`.
   - Wahl: `d(K) = Σ |ln(L_K / L_Paper)|`; Vorrang `K2` innerhalb `10 %`, sonst kleinstes `d` (bei `K1 ≈ K3` innerhalb `10 %` gewinnt `K3`).
3. **S1b (Tab. 2):** `BDD3 K*` mit `paper_full` (10 h, Wurzel `<= 5 h`, Ziel `1 %`), **16 Aufträge** (Seed 0).

| Ergebnis | Weiter |
|---|---|
| `URTEIL S1: K*=… d=… tab2=…` | **HALT: Ende Paket A.** Bericht erstellen & kleine Ergebnisdateien committen/pushen (auf Wort des Nutzers) |
| `URTEIL S1: halt …` | **HALT** mit Bericht (`wahl.json`, `ERGEBNIS.md`, fehlgeschlagene Aufträge) |

## Erlaubt / Nicht erlaubt

- **Erlaubt:** Fortsetzen nach Abbruch (`--fortsetzen`), Parallelzahl bei Speicherknappheit senken (protokollieren), rein technische Ablauf-/Pfad-Fixes mit Test.
- **Nicht erlaubt:** Methode, `K1–K3`, Wahlregel, Bodur-Rohdaten, `orakel.json` oder Ergebnisse ändern/löschen; `S2`/`S3`/`S4` starten.

## Abschlussbericht Paket A

Kurz auf Deutsch (in `ERGEBNIS.md` + Abschlussmeldung):
- `K*`, `d(K1–K3)`, Gültigkeitskriterien (a)/(b);
- Tab.-1-/Tab.-4-Vergleich (`BD`, `BDD1`, `BDD3`, Zeit, UB) und Tab.-2-Vergleich (`cap101–134`, gelöste/16);
- Auffälligkeiten (fehlgeschlagene Aufträge, Speicher).
