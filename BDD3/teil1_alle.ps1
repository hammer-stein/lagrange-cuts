# Teil 1 aller vier Probleme nacheinander (Nutzerauftrag 26./27.12.2026), WS08. Auftrag: BDD3\AUFTRAG_TEIL1_ALLE.md
# Reihenfolge: FMCND (Probe fertig, nur teil1.json) -> SMRCSP -> CFL-S -> SNIP (kuerzeste zuerst).
# Je Problem: Orakel-Probe auf 6 Instanzen; die Lerndatenaufnahme laeuft daneben mit $PDaten Lernpfaden und wird am
# Ende der Probe angehalten (Teil 2 setzt sie fort). Ein Fehler haelt nur dieses Problem an, die Kette laeuft weiter.
# GRB_LICENSE_FILE und PYTHONUTF8 erbt das Fenster von der startenden Shell.
param(
    [Parameter(Mandatory = $true)][string]$Smrcsp,     # ergebnisse\<zeit>_teil1      (smrcsp.teil1 anlegen)
    [Parameter(Mandatory = $true)][string]$Cfls,       # ergebnisse\<zeit>_paket_c    (cfls.paket_c anlegen)
    [Parameter(Mandatory = $true)][string]$Snip,       # ergebnisse\<zeit>_paket_c    (snip_wirt.paket_c anlegen)
    [string]$Fmcnd = "ergebnisse\20261225-013918_paket_c",
    [int]$PDaten = 4
)
$Wurzel = "C:\Users\ufvsr\Documents\lagrange-cuts\BDD3"
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Log = "$Wurzel\teil1_alle.log"

function Teil1($problem, $modul, $suite) {
    Set-Location "$Wurzel\$problem"
    "start $problem $(Get-Date -Format s) suite=$suite daten=$PDaten lic=$env:GRB_LICENSE_FILE" |
        Out-File -Append -Encoding utf8 $Log
    cmd /c "$G -m $modul teil1 $suite --parallel $PDaten > $suite\konsole_teil1.log 2>&1"
    $rc = $LASTEXITCODE
    "$rc" | Out-File -Encoding ascii "$suite\konsole_teil1.log.rc"
    "ende $problem $(Get-Date -Format s) rc=$rc" | Out-File -Append -Encoding utf8 $Log
}

Teil1 "FMCND" "fmcnd.paket_c" $Fmcnd
Teil1 "SMRCSP" "smrcsp.teil1" $Smrcsp
Teil1 "CFLS" "cfls.paket_c" $Cfls
Teil1 "SNIP" "snip_wirt.paket_c" $Snip
"alle fertig $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $Log
