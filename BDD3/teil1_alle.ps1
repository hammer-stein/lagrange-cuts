# Teil 1 aller vier Probleme nacheinander (Nutzerauftrag 26.12.2026), WS08. Auftrag: BDD3\AUFTRAG_TEIL1_ALLE.md
# Reihenfolge: FMCND (wartet auf das laufende potenzial_orakel) -> SMRCSP -> CFL-S -> SNIP (kuerzeste zuerst).
# Jedes Problem endet mit "URTEIL TEIL1 ..." und Halt; ein Fehler haelt nur dieses Problem an, die Kette laeuft weiter.
# GRB_LICENSE_FILE und PYTHONUTF8 erbt das Fenster von der startenden Shell.
param(
    [Parameter(Mandatory = $true)][string]$Smrcsp,     # ergebnisse\<zeit>_teil1      (smrcsp.teil1 anlegen)
    [Parameter(Mandatory = $true)][string]$Cfls,       # ergebnisse\<zeit>_paket_c    (cfls.paket_c anlegen)
    [Parameter(Mandatory = $true)][string]$Snip,       # ergebnisse\<zeit>_paket_c    (snip_wirt.paket_c anlegen)
    [string]$Fmcnd = "ergebnisse\20261225-013918_paket_c",
    [int]$PFmcnd = 48, [int]$PSmrcsp = 12, [int]$PCfls = 32, [int]$PSnip = 12
)
$Wurzel = "C:\Users\ufvsr\Documents\lagrange-cuts\BDD3"
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Log = "$Wurzel\teil1_alle.log"

function Teil1($problem, $modul, $suite, $parallel) {
    Set-Location "$Wurzel\$problem"
    "start $problem $(Get-Date -Format s) suite=$suite parallel=$parallel lic=$env:GRB_LICENSE_FILE" |
        Out-File -Append -Encoding utf8 $Log
    cmd /c "$G -m $modul teil1 $suite --parallel $parallel > $suite\konsole_teil1.log 2>&1"
    $rc = $LASTEXITCODE
    "$rc" | Out-File -Encoding ascii "$suite\konsole_teil1.log.rc"
    "ende $problem $(Get-Date -Format s) rc=$rc" | Out-File -Append -Encoding utf8 $Log
}

# FMCND: erst das laufende potenzial_orakel (fluss_orakel.ps1) zu Ende laufen lassen
$fl = "$Wurzel\FMCND\$Fmcnd\fluss_orakel.log"
"warte auf FMCND potenzial_orakel $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $Log
while (-not (Select-String -Path $fl -Pattern "ende potenzial_orakel" -Quiet)) { Start-Sleep -Seconds 300 }

Teil1 "FMCND" "fmcnd.paket_c" $Fmcnd $PFmcnd
Teil1 "SMRCSP" "smrcsp.teil1" $Smrcsp $PSmrcsp
Teil1 "CFLS" "cfls.paket_c" $Cfls $PCfls
Teil1 "SNIP" "snip_wirt.paket_c" $Snip $PSnip
"alle fertig $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $Log
