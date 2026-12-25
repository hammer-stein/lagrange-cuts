# CFL-S auf der WS08

Führe S0 bis S4 aus. Der Vergleich umfasst BDD3 nach Rahmaniani et al., RLS nach Chen & Luedtke und NLrb in Bauform C mit Trainingssaaten 1–3. Verwende Gurobi 10.0.3 und einen Solverthread je Vergleichsauftrag. Maß, Entscheidungsregeln und Instanzlisten stehen im Plan (§8). [CFL-S-Replikationsplan](../../today/plan-cfls-replikation.md#8-ws08-gesamtpaket-s0s4-19122026-vorab-festgelegt)

## Umgebung und Rauchtraining

In PowerShell aus `BDD3\CFLS`. Die Lizenzdatei gehört außerhalb des Workspace. Setze `GRB_LICENSE_FILE` auf ihren lokalen Pfad, falls die vorhandene Installation das voraussetzt. Verwende die Torch-Umgebung der WS08.

```powershell
$env:PYTHONUTF8 = '1'
$G = '..\SSLP\.venv-g10\Scripts\python.exe'
$Torch = '..\SSLP\.venv-torch\Scripts\python.exe'
& $G -c "import gurobipy; assert gurobipy.gurobi.version() == (10,0,3)"
& $Torch -c "import torch, numpy"
& $G -m pytest -o addopts='' -q
Push-Location ..\PROX
& $G -m pytest -q -m 'not lizenz' --deselect tests/test_00_umgebung.py::test_versionen_eingefroren
Pop-Location
& $G -m cfls.paket anlegen --label ws08
```

Setze `$S` auf den ausgegebenen Suite-Pfad. Prüfe freien RAM und freien Plattenplatz, bevor du lange Aufträge startest. Schließe konkurrierende Rechenläufe für die Zeitmessung aus. Ein synthetischer Test prüft Datenerfassung, Punkte, Training, Cache-Nachschärfen und Torch-/NumPy-Abgleich. Plane dafür einige Minuten ein.

```powershell
& $G -m cfls.training $S --torch-python $Torch --rauch --parallel 2 --threads 1
```

## S0 bis S2 (S3 bis Hauptlauf: Paket C)

| Stufe | Maß und Folge | Budget |
|---|---|---|
| S0 | SHA, Daten und nachgewiesene Optima für P, E und T. Erfasst die Speicherspitzen und schreibt die Parallelzahl in `s0.json`. Fehlt ein Nachweis oder eine gültige Speicherprobe, halte an. | Eine Referenzrechnung je fehlendem Optimum mit 1 h Limit. Drei Speicherproben mit 600 s Zielbudget. |
| S1 | K1–K3 nach Wurzellücke wählen. Gültige Wahl führt zur Tab.-2-Probe mit Seed 0. Unter 14 gelösten Fällen wird die Abweichung berichtet. Ohne gültige Wahl oder bei unvollständiger Tab.-2-Probe halte an. | 144 Wurzelaufträge mit 1 h und 16 Gesamtaufträge mit 10 h Limit. |
| S2 | RLS mit K = 10 und K = 20 auf E. K = 20 gewinnt ab 5 % SGM-Vorsprung. Halt bei fehlenden Aufträgen oder fehlerhafter Referenzprüfung. | 32 Aufträge mit 2 h Limit, eine Runde. |
| S3, S4, Hauptlauf | Seit 25.12.2026 Paket C: [AUFTRAG_PAKET_C.md](AUFTRAG_PAKET_C.md) (`cfls.paket_c`, durchlaufend). Der alte Entwurf (`cfls.stufen s3/s4/hauptlauf/wechsel`, `cfls.wechsel`) ist entfernt. | siehe dort |

```powershell
$frei = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
& $G -m cfls.stufen s0 $S --frei-gb $frei
$P = (Get-Content "$S\s0.json" -Raw | ConvertFrom-Json).parallel
& $G -m cfls.paket starten $S --parallel $P --fortsetzen
& $G -m cfls.stufen s2 $S --parallel $P
```

Führe Befehle einzeln aus. Prüfe nach jeder Stufe Rückgabecode und letzte `URTEIL`-Zeile. Trage Zeiten, Dateipfade und Fehler in `STAND.md` der Suite ein. Bei technischen Fehlern sind getestete Korrekturen und ein Wiederanlauf innerhalb des Budgets zulässig. Die Instanzmengen, Maße und Grenzen sind eingefroren. Bewahre Logs, Cache und `cuts.npz` auf.

Commits und Pushes erfolgen nur nach Nutzerfreigabe. Lizenzdateien, virtuelle Umgebungen und große Laufartefakte bleiben lokal.
