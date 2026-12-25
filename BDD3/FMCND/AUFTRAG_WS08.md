# FMCND-Gesamtpaket auf WS08

Ausführen aus `BDD3\FMCND`. Verwende Python aus `BDD3\SSLP\.venv-g10` mit Gurobi 10.0.3 und eine zweite Python-Umgebung mit PyTorch für S3. Gurobi läuft mit einem Thread je Auftrag. Setze `PYTHONUTF8=1` und `GRB_LICENSE_FILE` auf die lokale Lizenzdatei. Protokolliere Beginn, Ende, Rückgaben und Unterbrechungen in `STAND_WS08.md`. Die Suite schreibt Urteile in `URTEIL.txt`.

## Stufen und Entscheidungen

| Stufe | Eingaben und Verfahren | Entscheidung | Budget |
|---|---|---|---|
| S0 | BCompose-Daten mit eingefrorenem SHA-256, Tests, Speichermessung auf E | Fehlende Datei, falscher Hash, fehlgeschlagener Test oder fehlende Speichermessung führt zum Halt. Sonst Parallelzahl aus dem gemessenen Maximum übernehmen. | Etwa 15 min plus Download |
| S1 | EF, K1–K3 auf P mit drei Seeds, anschließend BD und BDD3 auf r04/r05/r07 | K1–K3 gegen Tab. 1 nach der Regel in `paket.py` bewerten. G-FMCND muss bestehen. Tab. 2 separat protokollieren. | EF je 4 h auf P und 2 h auf E, Wurzel je 1 h, Gesamtlauf je 10 h |
| S2 | RLS K=10 und K=20 auf E | K=20 gewinnt bei SGM höchstens 95 % von K=10. Referenzprüfung und vollständige Auftragsergebnisse sind Voraussetzung. | Je 2 h, eine Runde |
| S3 | EF-Referenzen und Orakelspuren auf L, U-B Bauform C mit Saaten 1–3, Online-Vergleich auf E | Zwilling und T2/T7 müssen bestehen. Für jede Saat muss das verschobene Zeitverhältnis höchstens 0,90 betragen. Mindestens 11/20 E-Instanzen müssen schneller sein. | EF je 2 h, 600 s Wirtsuhr je Lernspur, 6–20 Trainingsrunden, Online-Vergleich je 2 h |
| S4 | Rauchtest auf erster E-Instanz mit BDD3, RLS und drei NLrb-Saaten sowie Wiederholung der Wurzelstände | Fünf erfolgreiche Aufträge pro Block. Danach Prüfsumme der Hauptlaufkonfiguration ausgeben und auf Freigabe warten. | 600 s je Paper-Auftrag. Für den Orakel-Rauchtest fallen zusätzliche B&C-Messungen an. |

P, L, E und T sind in `fmcnd/paket.py` festgelegt. T verwendet andere Szenariodateien derselben Grundnetze. Nur S4 legt Aufträge für den späteren Vergleich auf P und T fest. Die S3-Validierung verwendet sechs zurückgehaltene Fälle aus L, einen je Grundnetz.

```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
& $G -m fmcnd.holen
& $G -m fmcnd.paket bestand
& $G -m pytest -q
& $G -m fmcnd.paket speicher --frei-gb <freier-GiB-Wert>
& $G -m fmcnd.paket anlegen
& $G -m fmcnd.paket starten $Suite --parallel $Parallel
```

Setze `$Suite` auf den von `anlegen` ausgegebenen Ordner. Prüfe nach jedem Block das Urteil. Ein Aufruf mit `--fortsetzen` überspringt beendete S1/S2-Aufträge. In S3 werden fertige Einzelaufträge wiederverwendet. Nach erfolgreichem Training wird das Modellmanifest wiederverwendet. Bei einem Abbruch während des Trainings den angelegten Trainingsordner und seine Protokolle zuerst prüfen.

## Teil 2 (S3, S4, Hauptlauf)

Seit 24.12.2026 nach `AUFTRAG_PAKET_C.md` (`fmcnd.paket_c gesamt`: Potenzialprobe und Training parallel, S3, S4 und
Hauptlauf durchlaufend). Die Zeilen S3/S4 der Tabelle oben beschreiben den alten Entwurf (`fmcnd.stufen`, entfernt).
