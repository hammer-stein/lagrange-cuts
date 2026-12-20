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
| S3 | Orakelzustände, Trainingspunkte und Bauform C. Online-Eichung auf vier separaten Entwicklungsinstanzen. | Jede der drei Saaten muss mindestens drei von vier Paaren gewinnen und einen Zeitfaktor von höchstens 0,95 erreichen. Ein Trainingsdurchgang mit SSLP-Plateauprüfung ab Runde 6 und höchstens 14 Runden, mit der einmaligen Verlängerung auf 20. Online-Zeitlimit 7200 s je Arm. |
| S4 | Vier Arme auf einer Entwicklungsinstanz im Rauchtest. Alle Aufträge erzeugen mindestens einen Baumstand und alle Modellarme liefern Vorschläge. | Ein Rauchtest mit 300 s je Arm. Bei `URTEIL S4 bereit HALT` ist die Konfiguration eingefroren. |

Für S2 den R1-Suite-Ordner aus S1 einsetzen. `$Parallel` ist die in S1 ermittelte Parallelzahl, höchstens 12 für S2. Im Training bleibt jeweils ein Gurobi-Thread pro Modell gesetzt.

```powershell
& $G -m snip_wirt.k4 suite --original <R1-Suite> --aus "$Paket\K4" --parallel $Parallel
& $G -m snip_wirt.training $Paket --k4 "$Paket\K4\k4.json" --torch-python $T --parallel $Parallel
& $G -m snip_wirt.paket s3 $Paket --modelle "$Paket\modelle.json" --parallel $Parallel
& $G -m snip_wirt.paket s4 $Paket --parallel 4
```

S3 nutzt 12 neu erzeugte Instanzen. Acht liefern die Lernmenge für Durchgang 1, vier dessen Prüfmenge. Durchgang 2 nutzt alle zwölf. Daten und Orakelzustände entstehen pro Instanz mit 3600 s Wirtslimit, der B&C-Trainingspunkt mit 7200 s Solverbudget. Die Orakelzustände verwenden die SNIP-Normierung mit α = 0,1. Das Training nutzt U-B05 und `szen0`, die drei Saaten und die vorhandene Nachschärfung. Die Zeitprobe bestimmt deren Umfang. Abweichende Konfigurationen im Protokoll festhalten. Entwicklung und Haupttest verwenden eigene Instanzsaaten. Alle veröffentlichten Instanzen verwenden die archivierte π̄-Datei. Neu erzeugte Instanzen verwenden ihr jeweils berechnetes π̄.

S4 friert alle vier Arme, die exakten Konfigurationen, das Zeitlimit, Modell-Hashes und die Fingerabdrücke der 28 Testinstanzen ein. Die 20 veröffentlichten und acht frischen Instanzen werden separat ausgewertet. Für die Paper-Regel gilt beim RLS der LBC-Frühabbruch und bei NLrb die entsprechende Phasenregel. Der Orakel-Wechsel misst Baumstarts auf den Kandidatenständen mit dem verbleibenden Budget und minimiert Wurzelzeit plus Baumzeit. Das Zeitlimit zählt als gedeckelter Wert bei ungelösten Läufen. Der Bericht enthält das verschobene geometrische Zeitmittel, Siege, den zweiseitigen Vorzeichentest und die schlechteste Saat.

**Halt nach S4.** Der gesonderte Einstieg `snip_wirt.paket haupt` ist der Hauptlauf. Er erfordert die Startfreigabe des Nutzers.

Im Paketordner `STAND.md` mit Stufe, Laufordner, Urteil und Dauer führen. In `PROTOKOLL.md` Konfiguration, Speicherwerte und technische Korrekturen mit zugehöriger Prüfung vermerken. Die Freigabe zur Übertragung des C&L-Codes sowie Git-Aktionen gelten jeweils nach Nutzerentscheid.
