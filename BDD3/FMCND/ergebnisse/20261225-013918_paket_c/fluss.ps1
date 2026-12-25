# Block 1 FMCND Paket C (WS08): gesamt in einem Befehl.
# GRB_LICENSE_FILE und PYTHONUTF8 erbt das Fenster von der startenden Shell.
Set-Location C:\Users\ufvsr\Documents\lagrange-cuts\BDD3\FMCND
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Torch = "..\SSLP\.venv-torch\Scripts\python.exe"
$S = "ergebnisse\20261225-013918_paket_c"

"start gesamt $(Get-Date -Format s) lic=$env:GRB_LICENSE_FILE" | Out-File -Encoding utf8 "$S\fluss.log"
cmd /c "$G -m fmcnd.paket_c gesamt $S --torch-python $Torch --parallel 48 > $S\konsole_gesamt.log 2>&1"
$rc = $LASTEXITCODE
"$rc" | Out-File -Encoding ascii "$S\konsole_gesamt.log.rc"
"ende gesamt $(Get-Date -Format s) rc=$rc" | Out-File -Append -Encoding utf8 "$S\fluss.log"
