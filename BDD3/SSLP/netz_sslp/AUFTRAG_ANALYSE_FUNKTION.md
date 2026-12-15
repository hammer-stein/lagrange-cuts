# WS08 · Funktionsanalyse der Lagrange-Multiplikatoren in SSLP

Erst nach Abschluss des bindenden Netz-2-Laufs auf |S| = 200 starten. Der Auftrag verwendet die gen101–gen112-Daten mit |S| = 50 und den gespeicherten Freigabelauf vom 13.12. Keine weiteren Rechenläufe gleichzeitig starten. Kein Commit oder Push ohne Nutzerfreigabe. Die großen Rohdaten, die Modellzwischendaten und sämtliche `cuts.npz` bleiben auf dem Rechner erhalten.

## Messung

- L1 spielt das normierte Produktionsorakel mit ursprünglicher Historie und warmem Start erneut ab. Je Zustand werden die MILP-Punkte als Paare aus Anlagenkopie und Rekurswert erfasst. Der Vergleich mit dem ursprünglichen Cache ist eine Reproduzierbarkeitsdiagnose. Danach wird die unnormierte Cuthöhe abzüglich des gespeicherten θ separat mit unteren und oberen Schranken maximiert.
- L2 projiziert das obere Schnittebenenmodell auf die einzelnen Anlagen. Relative Niveaus ε ∈ {0, 0,001, 0,01, 0,05} verwenden `h − ε max(|h|,1)`. Boxen basieren auf der zertifizierten unteren Schranke für h*. Das LP-Niveau liegt um die numerische Höhentoleranz `max(1e-6, 1e-8 |h|)` tiefer. Die gespeicherte Höhenspanne zeigt die verbleibende numerische Unsicherheit. Die L2-Box bei ε=0 muss die zertifizierte unnormierte Lösung enthalten.
- L3 separiert die Boxendpunkte auf 1.000 geschichteten Zuständen bei ε=0 und ε=0,01 und prüft, dass die Boxen innerhalb von L2 liegen. Auf derselben Stichprobe liefert jedes Modell eine direkte MILP-Höhenprüfung und einen Status je Niveau. Der Bericht weist numerisch offene Fälle separat aus.
- L4 nutzt pro Instanz ihr Faltungsmodell. Für Szenario-Attention werden auch im Rauchtest die vollständigen erfassten Gruppen als Eingabe verwendet. Die ungerundeten Vorhersagen des Trainingslaufs prüfen die NumPy-Rechnung und σ je Runde mit Toleranz 1e-4. Kern-Ridge verwendet die Faltungsmodelle aus der Endmodellphase. Der Mac kann die deterministische Ridge-Anpassung bei fehlenden Faltungsdateien in einem neuen Arbeitsordner wiederholen.
- L5 nimmt einen gemeinsamen, gespeicherten optimal gemeldeten B&C-Punkt je gen-Instanz aus dem Freigabelauf. Die absolute B&C-Restlücke wird aufgezeichnet. Am binären Punkt ist das Maximum der unnormierten Cuthöhe der Rekurswert Qₛ(y*). Je Anlage entsteht die endliche Boxgrenze aus dem Rekurswert beim Umlegen genau dieser Anlage. Die andere Grenze folgt aus dem Normalenkegel. L5 verwendet θ=0 und ε ∈ {0, 0,01}.
- L6 vergleicht den historischen Cache mit je einer normierten Wiederholung ab der LP-Wahl und ab Null. L7 zeichnet 2D-Schnitte mit den übrigen Koordinaten beim unnormierten Optimum. L8 variiert eine Ankerkoordinate bei weiterhin ganzzahligem Szenario-MILP. L9 variiert Erlöse q und Fixkosten c getrennt um bis zu 1 % bei festem Anker.
- L10 rechnet mit `θ ≥ (rhs − bᵀy*)/a` für `a>0` und dem Multiplikator `−b/a`. Für den Bezug zur B&C-Zeit gilt der gespeicherte KP-Stand 0,5 %. Ist kein solcher Stand vorhanden, erhält dieser Job keinen KP-Zeitwert. Der relative Höhenverlust wird durch `max(|Qₛ(y*)|,1)` geteilt; der Boxabstand verwendet für den θ-freien Online-Vergleich dieselbe u-Skala wie L5.

## Phase 0 · Voraussetzungen und unveränderte Eingaben

Alle Befehle aus `BDD3\SSLP` ausführen. Gurobi 10.0.3 aus `.venv-g10` verwenden. Der Lizenzpfad entspricht dem Netz-2-Auftrag. Für den Bericht einen Python-Interpreter mit NumPy und Matplotlib ≥ 3.8 bereitstellen. Er benötigt keine Gurobi-Lizenz.

```powershell
$env:GRB_LICENSE_FILE = 'C:\Users\ufvsr\Documents\gurobi.lic'
$env:PYTHONDONTWRITEBYTECODE = '1'
$G10 = (Resolve-Path '.venv-g10\Scripts\python.exe').Path
$PlotPython = $G10
$Modell = 'netz_sslp\netz13\20261213-150129_netz13'
$Freigabe = 'gesamtzeit\laeufe\20261213-184607_freigabe_netz13'
$Aus = 'netz_sslp\analyse_funktion'
$M = 'netz_sslp.analyse_funktion'

& $G10 -c "import gurobipy as g; assert g.gurobi.version()[0] == 10"
if ($LASTEXITCODE) { throw 'Gurobi 10 fehlt' }
& $PlotPython -c "import numpy, matplotlib"
if ($LASTEXITCODE) { throw 'Für $PlotPython einen vorhandenen Python mit NumPy und Matplotlib wählen' }

$Cuts = Get-ChildItem -LiteralPath $Freigabe -Recurse -Filter cuts.npz
if (@($Cuts).Count -ne 60) { throw "Erwartet: 60 Freigabe-Cutdateien, gefunden: $(@($Cuts).Count)" }
foreach ($f in 0..2) {
    $Erforderlich = @("$Modell\unroll_F$f.npz", "$Modell\modelle\kern_F$f.npz")
    foreach ($n in 'k37','gnn','gnn_ohne_e3','szen','szen_ohne_e3','szen0','unroll','kern') {
        $Erforderlich += ("$Modell\modelle\{0}_F{1}.npz" -f $n, $f),
                        ("$Modell\vorhersagen\{0}_F{1}.npz" -f $n, $f)
    }
    foreach ($P in $Erforderlich) {
        if (-not (Test-Path -LiteralPath $P)) { throw "Trainingsartefakt fehlt: $P" }
    }
}
```

Wenn die Plotbibliothek in einem anderen Interpreter liegt, `$PlotPython` vor der Prüfung auf dessen absoluten Pfad setzen. Fehlende Trainingsartefakte aus dem abgeschlossenen Trainings- bzw. Endmodelllauf bereitstellen. Keine neuen Modellläufe als Ersatz starten.

## Phase 1 · Rauchtest auf WS08

Der Mac-Rauchtest nutzt die lokalen Rauch-Cuts. Auf WS08 verwendet derselbe reduzierte Analyseumfang die vollständigen Freigabe-Cuts für gen101.

```powershell
$Rauch = Join-Path $Aus '_rauch_ws08'
& $G10 -m $M alle --rauch --inst gen101 --max-zustaende 50 --prozesse 12 --aus $Rauch --modellordner $Modell --online-lauf $Freigabe --optima-lauf $Freigabe --referenz-pflicht --ohne-bericht
if ($LASTEXITCODE) { throw 'WS08-Rauchtest fehlgeschlagen' }
& $PlotPython -m netz_sslp.analyse_funktion_bilder --aus $Rauch
if ($LASTEXITCODE) { throw 'WS08-Rauchbericht fehlgeschlagen' }
```

Bestanden, wenn alle Modi Ergebnisse haben, die L2- und L3-Prüfungen durchlaufen, alle L4-Referenzen geprüft sind und der Rauchbericht die Abschnitte 1–8 mit Bildern enthält. Offene direkte Mitgliedschaftsfälle und protokollierte Cache-Abweichungen in L1 sind Ergebnisse. Bei fehlenden Pflichtdaten oder einem Zertifizierungsfehler anhalten.

**Laufzeit nach dem Mac-Rauchtest:** Die zehn Rechenmodi brauchten zusammen 8 min 10 s mit vier Prozessen. L1 lag bei 9,32 Prozesssekunden je Zustand (50 Zustände), L2 bei 0,20 s (50) und L3 einschließlich direkter Modellprüfungen bei 40,18 s (6). Der erstmalige lokale L4-Datenaufbau mit Vorhersagen brauchte 3 min 25 s. Auf 60 gleich schnelle, ausgelastete Worker hochgerechnet ergeben L1–L3 rund 71 min. L8 ergibt mit 41 Punkten je Anlage, drei Zuständen und zwei Workern grob 17 min. Daraus folgt eine optimistische Hochrechnung von rund 1,5 h für den Hauptlauf. Für WS08 vorerst 3–4 h reservieren, da der Mac-Test nur die 20-Anlagen-Instanz abdeckt und die Laufzeiten der MILPs streuen. Nach Phase 1 die Schätzung anhand der gemessenen WS08-Zeiten prüfen.

## Phase 2 · Hauptlauf

Die Befehle in derselben PowerShell ausführen. Die gemeinsame Konfiguration sorgt dafür, dass jeder Modus beim Wiederanlauf dieselben Eingaben und dieselbe Zustandsauswahl verwendet. Zuerst L1, L2, L4 und L3. Danach laufen unabhängige Modi mit gemeinsam höchstens 60 Worker-Prozessen. L10 folgt L5.

```powershell
$Basis = @('--aus', $Aus, '--modellordner', $Modell, '--online-lauf', $Freigabe,
           '--optima-lauf', $Freigabe, '--referenz-pflicht')
foreach ($Modus in @('orakel', 'boxen_oben', 'modelle', 'boxen_exakt')) {
    & $G10 -m $M $Modus @Basis --prozesse 60
    if ($LASTEXITCODE) { throw "Phase fehlgeschlagen: $Modus" }
}
$Parallel = [ordered]@{ ystern=18; rauschen=36; schnitt2d=2; treppe=2; glatt=2 }
$Jobs = foreach ($Modus in $Parallel.Keys) {
    $Log = Join-Path $Aus $Modus
    New-Item -ItemType Directory -Force $Log | Out-Null
    Start-Process -FilePath $G10 -ArgumentList (@('-m', $M, $Modus) + $Basis + @('--prozesse', "$($Parallel[$Modus])")) `
        -RedirectStandardOutput (Join-Path $Log 'stdout.log') `
        -RedirectStandardError (Join-Path $Log 'stderr.log') -PassThru
}
$Fehlgeschlagen = @()
foreach ($Job in $Jobs) {
    $Job.WaitForExit()
    if ($Job.ExitCode -ne 0) { $Fehlgeschlagen += $Job.Id }
}
if ($Fehlgeschlagen.Count) { throw "Fehlgeschlagene Teilprozesse: $Fehlgeschlagen" }
& $G10 -m $M online @Basis
if ($LASTEXITCODE) { throw 'L10 fehlgeschlagen' }
& $PlotPython -m netz_sslp.analyse_funktion_bilder --aus $Aus
if ($LASTEXITCODE) { throw 'Bericht fehlgeschlagen' }
```

Alternativ führt `alle` die gleichen Modi mit einem Worker-Pool nach dem anderen aus. Die Prüfungen und Ergebnisformate sind identisch.

Fortschritt je Modus in `fortschritt.jsonl` und bei Parallelphasen zusätzlich in `stdout.log` und `stderr.log` nachsehen. Fehlgeschlagene Modi mit denselben Parametern einzeln neu starten. Fertige Zustandsdateien werden übersprungen. Höchstens drei lokale Korrekturen bei Ablaufabbrüchen, jede mit Fehler, Änderung und erneutem Prüfresultat protokollieren. Bei mathematischen Prüfungsfehlern, unzertifizierten Boxendpunkten oder nötigen Änderungen an Eingaben, Daten, Prüfgrenzen oder Methoden anhalten und berichten. Keine laufenden Teilprozesse doppelt starten.

### Wiederanlauf nach einem L1-Abbruch

Nach `git pull --ff-only` Phase 2 mit derselben Konfiguration und demselben `--aus` fortsetzen. Der Wiederanlauf verwendet die vorhandenen L1-Dateien weiter und berechnet die offenen Zustände.

Bei widersprüchlichen Höhenschranken prüft der Code verdächtige Rekurswerte nach und löst den Höhen-LP einmal neu. Die Ebenen werden an einer binären Ecke formuliert. Eine lineare Korrektur in der Zielfunktion verlegt die Höhenmessung zurück an den ursprünglichen Anker. Die Zertifikatstoleranz bleibt gleich. Ein erneuter Widerspruch stoppt den Lauf. Der gemeldete Widerspruch wurde am Mac für denselben Zustand nachgestellt. Der Ersatz-LP lieferte eine Höhenspanne unter 1e-6 und L2 berechnete daraus die Boxen.

Beim Schrittlimit nutzt der Wiederholungsversuch die Würfelfläche des Ankers. Koordinaten, die auf 0 oder 1 liegen, werden auf diesen Wert fixiert. Jede konvexe Darstellung des Ankers verwendet dort ausschließlich übereinstimmende Kopien. Die so berechnete obere Höhenschranke gilt deshalb für das vollständige Problem. Die gefundene Steigung wird auf das vollständige Szenario übertragen, und ein MILP prüft ihre untere Höhenschranke mit der bisherigen Toleranz. Am Zustand `gen111_50_40_50/990` ergab dieser Weg nach einem erzwungenen Schrittlimit auf dem Mac ein geschlossenes Intervall bei rund 0,0010568691. L2 berechnete die vier Boxen für alle 50 Anlagen.

## Phase 3 · Übergabe

- Melden, wie viele Zustände je Phase vollständig sind und welche numerischen Fälle offen sind.
- Verdichtete Boxen, Kennzahlen, PNGs und `BERICHT.md` nach Nutzerfreigabe übernehmen. L1-Mitschriften, einzelne Zustandsdateien, Vorhersagearrays, Zwischenrelaxationen sowie die Online-Cuts bleiben lokal erhalten.
- Zum Neubau des Berichts auf dem Mac die ignorierten Eingaben des Analyseordners separat übertragen. Ein Git-Checkout mit den verdichteten Boxen und PNGs allein reicht hierfür nicht.
- Die Folgerungen für das nächste Netzkonzept erst anhand des vollständigen Berichts formulieren.

## Mac-Rauchtest nach Startfreigabe

Aus `BDD3/SSLP` die etwa 50 gen101-Zustände mit vier Einzelthread-Prozessen und den vorhandenen Mac-Rauch-Cuts durchrechnen. Dafür vorläufig 20–30 min einplanen, mit Reserve für stark streuende MILP-Zeiten. Das Plot-Skript auf diesem Mac mit dem vorhandenen Matplotlib-Python aufrufen.

```sh
export PYTHONDONTWRITEBYTECODE=1
analyse_aus=netz_sslp/analyse_funktion/_rauch_mac
.venv-g10/bin/python -m netz_sslp.analyse_funktion alle --rauch --prozesse 4 --aus "$analyse_aus" --ohne-bericht
MPLCONFIGDIR="$analyse_aus/.matplotlib" /opt/anaconda3/bin/python3 -m netz_sslp.analyse_funktion_bilder --aus "$analyse_aus"
```

In der Mac-Fassung werden fehlende Vergleichsdateien des vollständigen WS08-Trainings in L4 und fehlende Online-Arme im Bericht ausgewiesen. Die ungerundete Pflichtprüfung mit den vollständigen Trainingsartefakten bleibt Teil von Phase 1 auf WS08.
