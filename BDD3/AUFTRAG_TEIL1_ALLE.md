# Auftrag für Claude auf der WS08: Teil 1 aller vier Probleme nacheinander (FMCND, SMRCSP, CFL-S, SNIP)

**Geht allem vor (30.12.2026): `AUFTRAG_CFLS_TEIL2.md` – CFL-S Teil 2. Erledigt: `AUFTRAG_SIGMA_SNIP.md` (30.12.), `AUFTRAG_ORAKEL_PRUEFUNG.md` (28./29.12.), `AUFTRAG_ORAKEL_SKALENFREI.md` (29./30.12.).**

**Nachtrag 28.12.2026 am Ende dieser Datei: geht für CFL-S und SNIP vor (CFL-S anhalten, SNIP sofort mit verkürzter Probe).**

Stand 27.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Er ersetzt die Fassung vom 26.12. und beantwortet
`NUTZERAUFTRAG_20261227_PROBE6.md`. **Erst beginnen, wenn der Nutzer den Start freigibt.** Dieser Auftrag geht den
Abschnitten „Block 1“ der vier `AUFTRAG_PAKET_C.md` vor. Für Grundlagen, „Nichts löschen“ und „Commit und Push“
gelten die Aufträge der Probleme weiter.

## Worum es geht

Paket C ist zweigeteilt (Nutzerentscheid 26.12.2026). **Teil 1** ist die Orakel-Potenzialprobe: NLrb mit dem
Orakel-λ\* (σ 0,1, Orakelzeit nicht auf der Wirtsuhr) gegen RLS\*, ausgewertet mit der Paper-Regel **und** dem
Orakel-Wechsel. Die Probe hat 6 Instanzen je Problem (Nutzerentscheid 27.12.: „6 Instanzen bei FMCND reichen aus“).
Die Orakel-Läufe der vier Probleme laufen **bündig nacheinander**. Danach sieht der Nutzer alle Ergebnisse an und
entscheidet je Problem über **Teil 2**. **Teil 2 startest du nicht.**

Neu am 27.12. (Nutzerauftrag „Laufzeit der Orakel-Läufe auf das Nötigste“):
- **Ablauf je Instanz:** RLS\* (Paper-Regel), dann der Orakel-Arm, dann direkt der Orakel-Wechsel (erst Orakel, dann
  RLS\*). Die 6 Instanzen laufen gleichzeitig.
- **Hebel 1:** Der Orakel-Arm läuft höchstens bis 2 × RLS\*-Zeit (Paper-Regel) auf der Wirtsuhr. Was länger braucht,
  zählt als 2× (zensiert, Feld `zensiert` in `potenzial.json`).
- **Hebel 2:** 8 statt 4 Orakel-Prozesse je Orakel-Auftrag. Das ändert keine Ergebnisse, nur die Wandzeit.
- **Hebel 3:** Im Orakel-Wechsel rechnet der B&C eines Arms nur bis 3 × der Bestzeit des anderen Arms. Darüber zählt
  die Zeit als zensiert (`kappe` in `orakel.json`).
  - Je Auftrag rechnen 4 Stände gleichzeitig (`stand_job`, Dateien `stand_<i>.json/.log/_ergebnis.json`).
  - Das Minimum hängt davon nicht ab.
- **Lerndaten:** Sie laufen nur noch nebenbei mit 4 Lernpfaden und werden am Ende der Probe angehalten. Dafür gibt es
  die Pausenmarke `daten.pause`: Kein neuer Lernpfad startet, ein abgebrochener bekommt **kein** `leer.json`. Dann
  wird der Prozessbaum beendet. Teil 2 setzt die Aufnahme fort.
- **FMCND** ist fertig gerechnet (ohne die Hebel, die Aufträge bleiben gleich): Paper 1,957 (2/6), Orakel-Wechsel
  0,419 (5/6, p 0,219). `teil1` schreibt daraus nur `teil1.json` und startet keine Lerndaten.

| Reihenfolge | Problem | Probe (6) | Grenze RLS\* | Dauer grob |
|---|---|---|---|---|
| 1 | FMCND | r04.5, r05.3, r07.5, r07.7, r08.3, r08.7 (c0.2-s16), fertig | 7200 s | Minuten |
| 2 | SMRCSP | 2004, 2011 (leicht), 2012, 2002 (mittel), 2001, 2007 (am Limit in S3) | 3600 s | 3–8 h |
| 3 | CFL-S | cap101, cap104, cap111, cap121, cap122, cap123 (-b3) | 7200 s | 4–10 h |
| 4 | SNIP | g201–g204 (E) + g205, g206 (Menge `probe`) | 21 600 s | 1–1,5 Tage |

Neben diesem Lauf läuft nichts anderes. Kernbudget: 6 Orakel-Aufträge × (1 + 8) + 4 Lernpfade × 2 ≈ 62 Prozesse bei
64 physischen Kernen.

## Block 0: Anhalten, Stand holen, prüfen (etwa 30 min)

1. **Laufendes anhalten**, mit dem ganzen Prozessbaum:
   - das Fenster von `teil1_alle.ps1` (PID 39168) und
   - das darin laufende FMCND-`teil1` samt allen `python.exe` dieser Suite (Probe-Aufträge der 6 gestrichenen
     Instanzen und Lernpfade), z. B. `taskkill /PID <pid> /T /F`.

   Dann prüfen, dass kein `python.exe` mehr läuft. Die angefangenen Aufträge der 6 gestrichenen Instanzen und alle
   Lernpfad-Ordner bleiben liegen (nicht löschen, nicht verschieben). Die Probe liest nur die 6 gültigen Instanzen.
   Teil 2 setzt die Lernpfade fort.
2. In `PROTOKOLL_TEIL1.md` vermerken: Zeitpunkt, welche Aufträge abgebrochen wurden, wie viele Lernpfade
   `zustaende.npz` haben und wie viele `leer.json` (FMCND, Stand nach dem Abbruch).
   - Die `leer.json` vom 26./27.12. bleiben vorerst. Ob sie berechtigt sind, klärt der Mac vor Teil 2. Verdacht: Das
     Mitschreiben in `netz_sslp/nlrb_daten.py` sichert bei FMCND keine Zustände.
3. `git pull --ff-only`.
4. Tests in jedem Problemordner mit `$G -m pytest -q tests` (FMCND, SMRCSP, CFLS, SNIP), mit `GRB_LICENSE_FILE`.
   - Der FMCND-Test für leere Lernpfade läuft jetzt auch unter Windows.
   - Neu in FMCND: die Pause beendet den Prozessbaum (unter Windows über `taskkill /T`), dazu die Zensur im
     Orakel-Wechsel.
5. **Neue Suiten anlegen.** Die Suiten vom 26.12. sind leer und bleiben unbenutzt liegen, weil ihre `eingaben.json`
   die alten Probe-Mengen nennt:
   ```powershell
   cd BDD3\SMRCSP; & $G -m smrcsp.teil1 anlegen                                                   # → $Smrcsp
   cd ..\CFLS;   & $G -m cfls.paket_c anlegen --paket-b ergebnisse\20261223-002712_paket_b_s2       # → $Cfls
   cd ..\SNIP;   & $G -m snip_wirt.paket_c anlegen --paket-b ergebnisse\20261222-222324_paket_b_k4  # → $Snip
   ```
   SNIP erzeugt beim ersten `teil1` die Menge `probe` (g205–g212) und trägt sie ins Manifest ein, ohne Bestehendes zu
   ändern. Von dieser Menge nutzt die Probe nur g205 und g206.

## Block 1: Start (ein Fenster, läuft ohne Halt bis „alle fertig“)

```powershell
cd C:\Users\ufvsr\Documents\lagrange-cuts\BDD3
Start-Process powershell -ArgumentList "-NoExit", "-File", "teil1_alle.ps1", "-Smrcsp", "<SMRCSP-Suite>",
    "-Cfls", "<CFL-S-Suite>", "-Snip", "<SNIP-Suite>"
```

`teil1_alle.ps1` rechnet nacheinander FMCND, SMRCSP, CFL-S und SNIP, jeweils `teil1 <suite> --parallel 4`. Die 4 ist
die Zahl der Lernpfade nebenbei. Protokoll in `BDD3\teil1_alle.log`, Konsole je Problem in
`<suite>\konsole_teil1.log` (Rückgabe in `.rc`), Lerndaten in `<suite>\konsole_daten.log`. Alles ist fortsetzbar:
Nach einem Abbruch startest du dasselbe Skript mit denselben Suiten neu. Fertige Aufträge und Stände werden
übersprungen, eine angefangene Lerndatenaufnahme läuft weiter.

Ergebnis je Problem: `<suite>\teil1.json`, `potenzial.json`, `potenzial_orakel.json` und die Zeile
`URTEIL TEIL1 fertig: Lerndaten <pausiert|fertig|nicht gestartet>, Potenzial Paper faktor=… siege=…/6,
Orakel-Wechsel faktor=… siege=…/6 p=…`.

## Begleiten, Fehler, Commit

- **Nach jedem `ende <Problem>`** in `teil1_alle.log`:
  - Ergebnis in `PROTOKOLL_TEIL1.md` eintragen. Je Instanz: RLS\* und Orakel unter Paper-Regel und Orakel-Wechsel,
    zensiert ja/nein, bester Stand (Wurzel-/Baumzeit), Wandzeit des Orakel-Arms.
  - Kleine Dateien committen und pushen (Nachricht `<Problem> Teil 1: <URTEIL-Zeile>`): `teil1.json`,
    `potenzial*.json`, `eingaben.json`, `daten.pause`, je Probe-Auftrag `auftrag.json`, `ergebnis.json`,
    `wurzel.json`, `orakel.json`, `wechsel.json`, die Konsolen.
  - `cuts.npz`, `zustaende.npz` und Orakel-Caches bleiben auf der WS08 (nie löschen).
- **Fehler** (`rc ≠ 0`):
  - Das Skript macht mit dem nächsten Problem weiter.
  - Du grenzt die Ursache ein und hältst sie in `PROTOKOLL_TEIL1.md` fest.
  - Bei einem klaren Programmfehler gilt die Selbstkorrektur des jeweiligen `AUFTRAG_PAKET_C.md` (nur Code, keine
    Regeln, Zeitgrenzen, Kappen oder Instanzen). Dann `teil1` für dieses Problem **nach** dem Ende der Kette allein
    nachrechnen.
- **Lerndaten:** Ein `zustand: fehler` in `teil1.json` hält die Probe nicht an. Melde ihn mit `konsole_daten.log`.

## Abschluss

Nach `alle fertig`: Bericht an den Nutzer mit einer Tabelle je Problem.
- **Inhalt:** Paper-Faktor, Siege, p; Orakel-Wechsel-Faktor, Siege, p; Zahl der zensierten Zeiten; Lerndatenstand;
  Auffälligkeiten (Orakel-Wandzeit, Zeitlimits, unverträgliche Schranken).
- **Vorab festgelegte Lesarten:**
  - **SMRCSP:** Orakel-Faktor unter beiden Regeln > 0,90 → Potenzial für Bauform C ausgeschlossen.
  - **Alle:** 0,90 nur zur Information, über Teil 2 entscheidet der Nutzer.

Dann **Halt**. Teil 2 (Lerndaten fertig, Training, S3, S4, Hauptlauf) nur auf Wort des Nutzers.


---

## Nachtrag: Auftrag für Claude auf der WS08: CFL-S anhalten, SNIP Teil 1 sofort starten (28.12.2026)

Geschrieben von Claude auf dem Mac des Nutzers. Ergänzt `AUFTRAG_TEIL1_ALLE.md` und geht ihm für CFL-S und SNIP vor.
Für „Nichts löschen“ und „Commit und Push“ gelten die bisherigen Aufträge weiter.

### Warum

- **CFL-S:** Der Nutzer zieht die nötigen Schlüsse schon aus dem Zwischenstand vom 28.12., 10:48. Der Orakel-Arm
  verliert jede fertige Instanz, seine Wurzel bleibt bei 0,7–1,9 % Lücke stehen, RLS* bei 0,02–0,45 %. Der Rest des
  Orakel-Wechsels ändert daran nichts mehr.
- **SNIP** startet sofort, mit verkürzter Probe:
  - nur die 4 E-Instanzen g201–g204, ohne g205/g206;
  - 12 statt 8 Orakel-Prozesse, bei gleicher Kernlast (4 × 13 = 52);
  - Kappen enger: Orakel-Arm bis 1,5× der RLS*-Zeit (vorher 2×), Orakel-Wechsel bis 2× der Bestzeit des anderen Arms
    (vorher 3×). Niederlagen zählen nur bis zur Kappe. Der Faktor ist damit eine untere Schranke: Liegt er über 0,90,
    gibt es sicher kein Potenzial; liegt er darunter, ist die Frage offen.
  - **Neu: Zwischenbericht nach den Wurzeln.** Sobald beide Arme aller 4 Instanzen ihre Wurzel samt B&C am Paper-Stand
    haben, schreibt `teil1` die Datei `<suite>\wurzeln.json` und die Zeile `ZWISCHENBERICHT WURZELN fertig: …` in
    `konsole_teil1.log`. Darin stehen je Stand Zeit, Zahl der Cuts, LB und Lücke zur besten bekannten oberen Schranke.
    Der Orakel-Wechsel läuft danach weiter.

### Block A: CFL-S anhalten (etwa 15 min)

1. **Lerndaten zuerst sauber anhalten**: die Pausenmarke `CFLS\ergebnisse\20261227-100402_paket_c\daten.pause` anlegen,
   Inhalt `{"zeit": "<jetzt>", "grund": "CFL-S Teil 1 auf Nutzerwunsch beendet"}`. So schreibt kein abgebrochener
   Lernpfad ein `leer.json`.
2. Dann das Fenster von `teil1_alle.ps1` und das CFL-S-`teil1` samt Prozessbaum beenden, mit `taskkill /PID <pid> /T /F`.
   Prüfen, dass kein `python.exe` mehr läuft.
3. Nichts löschen, nichts verschieben. Die angefangenen Orakel-Wechsel (Stände von cap121–123) bleiben liegen.
   `teil1.json` gibt es für CFL-S nicht, weil der Lauf vor dem Ende angehalten wurde.
4. In `PROTOKOLL_TEIL1.md` festhalten:
   - den Zeitpunkt;
   - welche Stände gerechnet waren (je Auftrag `stand_*_ergebnis.json`);
   - den Lerndatenstand: Pfade mit `zustaende.npz`, wie viele `leer.json` (es sollten 0 sein).
5. Die kleinen Dateien wie bisher committen und pushen, Nachricht `CFL-S Teil 1 auf Nutzerwunsch beendet (Zwischenstand)`:
   je Auftrag `auftrag.json`, `ergebnis.json`, `wurzel.json`, `wechsel.json`, `stand_*.json`, `stand_*_ergebnis.json`,
   dazu `daten.pause` und die Konsolen.

### Block B: Stand holen, SNIP starten

1. `git pull --ff-only`, dann die Tests in SNIP und FMCND (`$G -m pytest -q tests`).
2. Die SNIP-Suite `ergebnisse\20261227-100402_paket_c` weiterverwenden.
   - Ihre `eingaben.json` nennt keine Probe-Menge.
   - Laut Protokoll ist dort noch nichts gerechnet. Liegen doch Aufträge darin, die Suite nicht verwenden: neue anlegen mit
     `& $G -m snip_wirt.paket_c anlegen --paket-b ergebnisse\20261222-222324_paket_b_k4`.
3. Start aus `BDD3\SNIP`, in einem eigenen Fenster:
   ```powershell
   cmd /c "$G -m snip_wirt.paket_c teil1 <suite> --parallel 4 > <suite>\konsole_teil1.log 2>&1"
   ```
   In `teil1_alle.log` die Zeile `start SNIP <zeit> suite=<suite> (allein, 28.12.)` ergänzen.

### Zwischenbericht (Pflicht)

Sobald `ZWISCHENBERICHT WURZELN fertig` in `konsole_teil1.log` steht:
1. `wurzeln.json` und je Probe-Auftrag `auftrag.json`, `ergebnis.json`, `wurzel.json` committen und pushen, Nachricht
   `SNIP Teil 1: Zwischenbericht Wurzeln`.
2. Dem Nutzer berichten, mit einer Tabelle je Instanz:
   - RLS* und Orakel: Paper-Zeit, gelöst ja/nein, Lücke am Wurzelende, Wandzeit des Orakel-Arms;
   - ob die Orakel-Wurzel über alle Stände unter RLS* liegt (wie bei CFL-S).
3. **Weiterlaufen lassen**, bis der Nutzer anders entscheidet. Bricht er ab, gilt Block A sinngemäß für SNIP.

### Abschluss

Nach `URTEIL TEIL1 fertig`: wie im bisherigen Auftrag eintragen, committen, berichten. Dann **Halt**. Teil 2 nur auf
Wort des Nutzers.
