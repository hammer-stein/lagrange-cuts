# Auftrag für Claude auf der WS08: SNIP – Paket B (`[K4]`-Pfadabgleich)

Stand 22.12.2026. Nach der verbindlichen Dreiteilung (`codex_pakete/STRUKTUR.md`): Paket A (`S0` + `S1`: C&L-Replikation R0/R1/R2/Tab. 5) ist vollständig bestanden. Auf SNIP entfällt die RLS-Eichung (Paperwerte C&L: `K = 20`, `δ = 0,5`, `α = 0,1`, Frühabbruch); **Paket B** ist der **`[K4]`-Pfadabgleich** unseres Nachbaus (`snip_wirt`) gegen die 12 Original-Läufe aus **`S1-R1`** (`ergebnisse\20261221-170932_cl_r1`). **HALT nach `[K4]`.**

## Umfang

- **Original-Referenz:** `ergebnisse\20261221-170932_cl_r1` (12 Aufträge: `instance0_{30,50,70,90}` × `{bbc, rstrmip20, lbc}`)
- **Prüfregel (`snip_wirt.k4`):** je gemeinsamer vollständiger Iteration/Runde bitgleiche LB, Cut-Anzahl und Unterproblem-Anzahl; B&C-Wert auf `1e-6` relativ gleich.
- **Parallelität:** **`P = 12`** (1 Welle → **~1 Stunde Wandzeit**)

## Umgebung

Alle Befehle in PowerShell aus `BDD3\SNIP`:

```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

### Block 0: Kurzprüfung (~1 min)

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'"
& $G -m snip_wirt.k4 lokal
```
- Muss `URTEIL k4 bestanden=ja bbc=ja(1) lbc=ja(1)` liefern.

### Block 1: `[K4]`-Suite gegen `S1-R1` (12 Paare, `P = 12`, ~1 h)

```powershell
$Aus = "ergebnisse\$(Get-Date -Format 'yyyyMMdd-HHmmss')_paket_b_k4"
& $G -m snip_wirt.k4 suite --original ergebnisse\20261221-170932_cl_r1 --aus $Aus --parallel 12
```

### Block 2: Auswertung & HALT

Nach Abschluss (`URTEIL k4 bestanden=ja|nein ...`):
- **HALT (Ende Paket B für SNIP).** Nur die kompakten Ergebnisdateien (`k4.json`, `k4.md` — keine `bnc.log` oder `cuts.npz`) committen und pushen, dann kurz berichten (`bestanden`, gemeinsame Runden je Paar, ggf. erste Abweichung).

## Erlaubt / Nicht erlaubt

- **Erlaubt:** Fortsetzen durch erneuten Aufruf derselben Zeile (fertige `k4_nachbau.json` werden automatisch übersprungen).
- **Nicht erlaubt:** C&L-Originaldateien oder `S1`-Ergebnisse ändern; `S3`/`S4` starten.
