# Auftrag für Claude auf der WS08: CFL-S Teil 2 (30.12.2026)

Geschrieben von Claude auf dem Mac. Der Nutzer will, dass die vorbereiteten Läufe direkt auf der WS08 starten
(30.12.2026). Dieser Auftrag geht den früheren vor. Für „Nichts löschen“, „Selbstkorrektur“ und „Commit und Push“ gilt
`CFLS\AUFTRAG_PAKET_C.md` weiter. FMCND Teil 2 startet nicht.

**Entscheide des Nutzers (30.12.2026):**
- Die Wurzel endet nicht bei 1 %, für kein Verfahren; die Läufe folgen der Paper-Regel. Die Zeit bis 1 % Lücke wird nur
  mitgeschrieben.
- S3 wird nach dem **Orakel-Wechsel** beurteilt, ohne Schwelle zum Bestehen: Es geht weiter, außer die Ergebnisse sind
  klar schlecht. „Klar schlecht“ ist hier festgelegt als Faktor NLrb/RLS\* **über 1,5** im Orakel-Wechsel
  (`S3_SCHLECHT` in `CFLS\cfls\paket_c.py`). Die 1,5 ist ein Vorschlag von Claude, der Nutzer kann sie ändern.

| Block | Inhalt | Dauer (grob) | Last |
|---|---|---|---|
| 0 | Prüfen, Tests | 10 min | 1 Prozess |
| 1 | Lerndaten und Training | 15–20 h | bis 64 Prozesse |
| 2 | S3 → Orakel-Wechsel → S4 → Hauptlauf | S3 bis 2 h, Wechsel etwa 2–6 h (geschätzt), S4 20 min, Hauptlauf bis 50 h | 32 Prozesse |

## Neu im Code

- **Zeit bis 1 % Lücke (T1)**, zweites Maß neben der Paper-Regel (Nutzerentscheid 30.12.), `SSLP\netz_sslp\eins_prozent.py`:
  - Obere Schranke: je Instanz ein fester Bezug für alle Arme, nämlich die kleinste exakt bewertete obere Schranke
    irgendeines Arms. NLrb und RLS\* werden also gegen dieselbe Zahl gemessen.
  - T1 ist der erste Zeitpunkt auf der Uhr des Arms (Wurzel bis zum Paper-Stand, dann B&C) mit LB innerhalb 1 % davon.
  - S3, Hauptlauf und Probe schreiben T1 selbst (`eins_prozent*.json`, Zeile `ZEIT BIS 1 % …`). Kein Tor.
- **Lernpfade CFL-S** mit 3 statt 1 Orakel-Prozess. Das ändert keine λ\*, die Pfade kommen in der Wandzeit weiter.
- **y\*** wird vor den Lernpfaden gerechnet, damit ein fehlendes Optimum sofort anhält.

## Block 0: Prüfen (etwa 10 min)

```powershell
cd C:\Users\ufvsr\Documents\lagrange-cuts\BDD3\CFLS
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Torch = "..\SSLP\.venv-torch\Scripts\python.exe"
$env:GRB_LICENSE_FILE = "C:\Users\ufvsr\Documents\gurobi.lic"
$env:PYTHONUTF8 = "1"
Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='gurobi_cl.exe'" | Select ProcessId, CreationDate, CommandLine
Get-CimInstance Win32_Processor | Select LoadPercentage
Get-CimInstance Win32_OperatingSystem | Select FreePhysicalMemory
Get-PSDrive C | Select Free
git status --short
git pull --ff-only   # vor Block 2 noch einmal, falls Block 1 schon mit 65fe7d4e gestartet ist
Test-Path .\cfls\paket_c.py, ..\SSLP\netz_sslp\eins_prozent.py
```
- Läuft schon etwas, nichts beenden: dem Nutzer melden. Beide Blöcke brauchen den Rechner allein.
- Scheitert `git pull --ff-only`, nichts verwerfen und nichts zurücksetzen, sondern melden.
- Tests: `& $G -m pytest -q tests` in `CFLS`, `SMRCSP`, `FMCND` und `SNIP`;
  `& $Torch -c "import torch, numpy"`. Ein Fehler hält an.

## Block 1: Lerndaten und Training

Neue Suite, damit in S3 alle RLS\*- und NLrb-Aufträge verschränkt unter derselben Last laufen (die RLS\*-Zeiten aus
Teil 1 stammen von einem anderen Lauf). Teil 1 wird nur als erledigt übernommen:
```powershell
& $G -m cfls.paket_c anlegen --paket-b ergebnisse\20261223-002712_paket_b_s2 --label teil2
$S = "ergebnisse\<ausgegebener Ordner>"
Copy-Item ergebnisse\20261229-111752_teil1_skalenfrei\teil1.json $S\teil1.json
Start-Process cmd -ArgumentList "/c $G -m cfls.paket_c training $S --torch-python $Torch --parallel 32 > $S\konsole_training.log 2>&1" -WorkingDirectory $PWD
```
`GRB_LICENSE_FILE` und `PYTHONUTF8` müssen schon in der startenden Shell gesetzt sein (Block 0); `Start-Process` vererbt
sie. Der eigene Prozess hängt nicht an der Claude-Sitzung. Ablauf:
1. y\* für 16 Lerninstanzen, 8 zugleich, je höchstens 1 h (cap101-b2 liegt schon vor).
2. 16 Lernpfade zugleich, je 1 + 3 Prozesse, 3600 s Wirtsuhr, höchstens 12 h Wand.
3. Packen und Netze Saat 1–3.

Fertig, wenn `$S\modelle.json` da ist. Ein Abbruch wird mit demselben Befehl fortgesetzt.

## Block 2: S3 → S4 → Hauptlauf (direkt nach Block 1)

```powershell
Start-Process cmd -ArgumentList "/c $G -m cfls.paket_c teil2 $S --torch-python $Torch --parallel 32 > $S\konsole_teil2.log 2>&1" -WorkingDirectory $PWD
```
- `teil2` überspringt das fertige Training. S3 rechnet 16 E-Instanzen × {RLS\*, NLrb Saat 1} zu höchstens 2 h.
- Danach rechnet `teil2` für beide Arme den Orakel-Wechsel ab den gespeicherten Ständen (8 Aufträge × 4 B&C zugleich).
- `URTEIL S3 frei Orakel-Wechsel …` führt ohne Halt über S4 in den Hauptlauf (160 Aufträge zu höchstens 10 h). Die
  Zeile `S3 Paper-Regel (Auskunft)` hält nie an. Beide Statistiken stehen in `s3.json`.
- `URTEIL S3 halt` kommt nur bei Faktor über 1,5 oder unverträglichen Schranken: anhalten und berichten, mit
  Orakel-Wechsel, Paper-Faktor und T1. Den Rückfall (Block 3 in `AUFTRAG_PAKET_C.md`) nicht selbst starten.

**Neue Wechselregel:** S4 und Hauptlauf brauchen sie nicht vorher. Im Hauptlauf läuft jede Wurzel bis zu ihrem eigenen
Ende, und Zeit, LB und Cuts jedes Phasenendes bleiben liegen. Eine Regel, die an einem Phasenende wechselt und nur
diese Größen nutzt, lässt sich danach mit B&C ab ihrem Stand nachrechnen. Das gilt nicht für Regeln, die in der Wurzel
zusätzlich rechnen oder andere Größen brauchen. Die Regel muss schriftlich feststehen, **bevor** jemand die Ergebnisse
des Hauptlaufs ansieht, sonst wäre sie auf den Testinstanzen gewählt. S3 und Teil 1 dürfen zum Entwickeln dienen.

## Commit und Bericht

Nach jedem Block die kleinen Dateien committen und pushen, sofern der Nutzer Pushes auf der WS08 weiter zulässt
(Nachricht `CFL-S Teil 2: <Stufe> <Urteil>`), und den Eintrag in `PROTOKOLL_TEIL1.md` ergänzen. `cuts.npz`,
`zustaende.npz` und `orakel_cache.jsonl` bleiben auf der WS08 und werden nie gelöscht.
