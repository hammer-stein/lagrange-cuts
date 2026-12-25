# SNIP-Gesamtpaket für die WS08

Ausführungsort ist `BDD3\SNIP`. Gurobi 10.0.3 und NumPy kommen aus der Gurobi-Umgebung von SSLP. Torch kommt aus deren Torch-Umgebung. Die Lizenz muss auf der WS08 bereits eingerichtet sein. Originalcode und Datendateien müssen am in der Replikationsanleitung vorgesehenen lokalen Ort vorliegen.

```powershell
$G = Resolve-Path ..\SSLP\.venv-g10\Scripts\python.exe
$T = Resolve-Path ..\SSLP\.venv-torch\Scripts\python.exe
$env:PYTHONUTF8 = '1'
$Paket = Join-Path (Get-Location) 'ergebnisse\ws08_snip'
```

| Stufe | Eingabe und Maß | Entscheidung und Budget |
|---|---|---|
| S0 | `& $G -m snip_wirt.bestand`. 52 SHA-256-Prüfungen und Gurobi-Version. Speicherprobe mit S1-R0 gemäß Replikationsauftrag. | Nur bei bestandener Prüfung S1. Replikationsauftrag legt Parallelzahl aus R0 fest. |
| S1 | [C&L-Replikationsauftrag](AUFTRAG_CL_REPLIKATION.md), einschließlich R0, R1, R2 und Tab. 5. | Abweichungen gemäß den dortigen Regeln berichten. Bei Modellabweichung anhalten. Richtwert 7–9 h. |
| S2 | K4 gegen die zwölf Aufträge von S1-R1. Schranke, Cuts und Unterprobleme je gemeinsamer vollständiger Runde. | Alle zwölf Paare müssen bestehen. Eine begründete technische Korrektur mit erneuter Prüfung ist zulässig. Rechenlimit je Auftrag wie in S1. |
| S3, S4, Hauptlauf | Seit 25.12.2026 Paket C: [AUFTRAG_PAKET_C.md](AUFTRAG_PAKET_C.md) (`snip_wirt.paket_c`, durchlaufend). | Der alte Entwurf (`snip_wirt.paket`, `snip_wirt.training`) ist entfernt. |

Für S2 den R1-Suite-Ordner aus S1 einsetzen. `$Parallel` ist die in S1 ermittelte Parallelzahl, höchstens 12 für S2. Im Training bleibt jeweils ein Gurobi-Thread pro Modell gesetzt.

```powershell
& $G -m snip_wirt.k4 suite --original <R1-Suite> --aus "$Paket\K4" --parallel $Parallel
```

Im Paketordner `STAND.md` mit Stufe, Laufordner, Urteil und Dauer führen. In `PROTOKOLL.md` Konfiguration, Speicherwerte und technische Korrekturen mit zugehöriger Prüfung vermerken. Die Freigabe zur Übertragung des C&L-Codes sowie Git-Aktionen gelten jeweils nach Nutzerentscheid.
