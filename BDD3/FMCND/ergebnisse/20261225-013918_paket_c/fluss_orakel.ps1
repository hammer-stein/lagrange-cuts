# Orakel-Wechsel der Potenzialprobe (Nutzerauftrag 26.12.2026, Commit 5dbcf1e6), WS08.
# GRB_LICENSE_FILE und PYTHONUTF8 erbt das Fenster von der startenden Shell.
Set-Location C:\Users\ufvsr\Documents\lagrange-cuts\BDD3\FMCND
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$S = "ergebnisse\20261225-013918_paket_c"

"start potenzial_orakel $(Get-Date -Format s) lic=$env:GRB_LICENSE_FILE" | Out-File -Encoding utf8 "$S\fluss_orakel.log"
cmd /c "$G -m fmcnd.paket_c potenzial_orakel $S --parallel 12 > $S\konsole_potenzial_orakel.log 2>&1"
$rc = $LASTEXITCODE
"$rc" | Out-File -Encoding ascii "$S\konsole_potenzial_orakel.log.rc"
"ende potenzial_orakel $(Get-Date -Format s) rc=$rc" | Out-File -Append -Encoding utf8 "$S\fluss_orakel.log"
