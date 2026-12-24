# Automatischer Fluss Paket C (WS08): Block 2 -> bei "URTEIL S3b ok" Block 3 (kette).
# GRB_LICENSE_FILE und PYTHONUTF8 erbt das Fenster von der startenden Shell.
Set-Location C:\Users\ufvsr\Documents\lagrange-cuts\BDD3\SMRCSP
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Torch = "..\SSLP\.venv-torch\Scripts\python.exe"
$S = "ergebnisse\paket_c"

"start block2 $(Get-Date -Format s) lic=$env:GRB_LICENSE_FILE" | Out-File -Encoding utf8 "$S\fluss.log"
cmd /c "$G -m smrcsp.training $S --torch-python $Torch --parallel 12 > $S\konsole_block2.log 2>&1"
$rc = $LASTEXITCODE
"$rc" | Out-File -Encoding ascii "$S\konsole_block2.log.rc"
"ende block2 $(Get-Date -Format s) rc=$rc" | Out-File -Append -Encoding utf8 "$S\fluss.log"

if (-not (Select-String -Path "$S\konsole_block2.log" -Pattern '^URTEIL S3b ok' -Quiet)) {
    "halt nach block2" | Out-File -Append -Encoding utf8 "$S\fluss.log"
    exit 1
}

"start block3 $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 "$S\fluss.log"
cmd /c "$G -m smrcsp.paket_c kette $S --parallel 24 > $S\konsole_block3.log 2>&1"
$rc = $LASTEXITCODE
"$rc" | Out-File -Encoding ascii "$S\konsole_block3.log.rc"
"ende block3 $(Get-Date -Format s) rc=$rc" | Out-File -Append -Encoding utf8 "$S\fluss.log"
