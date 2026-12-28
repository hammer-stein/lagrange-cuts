# Auftrag für Claude auf der WS08: SNIP Teil 1 anhalten, Orakel-Prüfung aller vier Probleme (28.12.2026)

Geschrieben von Claude auf dem Mac des Nutzers. Dieser Auftrag geht `AUFTRAG_TEIL1_ALLE.md` samt Nachtrag vor. Für
„Nichts löschen“ und „Commit und Push“ gelten die bisherigen Aufträge weiter. Der Nutzer hat beides beschlossen: SNIP
Teil 1 abbrechen, Orakel-Prüfung starten.

## Warum

Eine Diagnose auf dem Mac (cap104-b3, `CFLS/diagnose_wurzel.py`) zeigt, dass das λ\*-Orakel auf CFL-S nicht
funktioniert:
- An der LP-Wurzel gibt schon die Benders-Steigung eine Verletzung von 5–8·10⁵. Das Orakel liefert −4·10⁶ bis
  −3·10⁷ oder ≈ 0.
- Im NLrb-Lauf mit σ = 0 hatten über 95 % der Orakel-Antworten eine negative Verletzung h. Für ein echtes λ\* ist das
  unmöglich, denn max h ≥ 0 gilt immer.
- NLrb mit σ = 0 kam auf 2,16 % Wurzellücke, also schlechter als mit σ 0,1 (0,71 %). Lbb ohne Orakel kam auf 0,14 %
  und war damit schneller als RLS\*.
- Damit ist die CFL-S-Potenzialprobe nicht aussagekräftig.
- Verdacht: α = 10·‖c‖₁ macht π0 = 1/(‖λ‖₁ + α) so klein (CFL-S ~5·10⁻⁸), dass Such-LP und Projektions-QP es nicht mehr
  auflösen.

Vorprüfung mit diesem Skript auf dem Mac (je 1 Instanz, kürzere Runden):
- CFL-S cap104-b3: **untauglich**, nur 1 von 16 bewertbaren Antworten ok, π0 ≈ 1,6·10⁻⁷.
- FMCND r04.5: tauglich (20/20, π0 ≈ 9·10⁻⁷).
- SMRCSP s2004: tauglich (10/10, π0 ≈ 1).
- SNIP: nur die Rauch-Instanz k13_4, tauglich (9/9). Die frischen E-Instanzen liegen nur auf der WS08.

Ob FMCND, SMRCSP und SNIP auf den schweren Instanzen und nach den RLS\*-Runden betroffen sind, ist offen. Das klärt diese Prüfung, bevor irgendein Orakel-Ergebnis zählt.
Der SNIP-Lauf wird abgebrochen, weil er dasselbe Orakel nutzt.

## Block A: SNIP Teil 1 anhalten (etwa 15 min)

1. Lerndaten zuerst sauber anhalten:
   - Pausenmarke `SNIP\ergebnisse\20261227-100402_paket_c\daten.pause` anlegen.
   - Inhalt: `{"zeit": "<jetzt>", "grund": "SNIP Teil 1 auf Nutzerwunsch beendet (Orakel-Prüfung)"}`.
2. Dann das SNIP-`teil1` mit dem ganzen Prozessbaum beenden (Fenster PID 38896, `taskkill /PID <pid> /T /F`). Prüfen,
   dass kein `python.exe` mehr läuft.
3. Nichts löschen und nichts verschieben.
4. In `PROTOKOLL_TEIL1.md` festhalten:
   - Zeitpunkt;
   - Stand je Probe-Auftrag (fertig/angefangen, ob `wurzel.json` da ist);
   - ob `wurzeln.json` schon geschrieben war;
   - Lerndaten: Pfade mit `zustaende.npz` und die Zahl der `leer.json` (es sollten 0 sein).
5. Die kleinen Dateien wie bisher committen und pushen, Nachricht `SNIP Teil 1 auf Nutzerwunsch beendet (Zwischenstand)`.

## Block B: Orakel-Prüfung (etwa 1–2 h)

1. `git pull --ff-only`.
2. Tests mit `GRB_LICENSE_FILE`:
   - In SNIP und FMCND: `$G -m pytest -q tests`. Der SNIP-Test mit dem `stand_job`-Unterprozess rechnet jetzt im
     Testprozess (`WECHSEL_POOL = 1` im Fixture). Seine beiden Fehlschläge vom 28.12. sollten weg sein.
   - In SSLP: `PYTHONPATH=. $G -m pytest -q tests`, falls der Ordner `tests` dort liegt.
3. Start aus `BDD3\SSLP` in einem eigenen Fenster:
   ```powershell
   cmd /c "$G -m netz_sslp.orakel_pruefung alle --parallel 8 > ..\ORAKEL_PRUEFUNG\konsole.log 2>&1"
   ```
   (Den Ordner `BDD3\ORAKEL_PRUEFUNG` vorher anlegen, falls er fehlt.)
   - Das sind 8 Aufträge: je Problem 2 Instanzen.
     - FMCND: r04.5, r07.7.
     - SMRCSP: s2004, s2001.
     - CFL-S: cap104-b3, cap121-b3.
     - SNIP: g201_50, g204_30.
   - Je Auftrag prüft das Skript 2 Wurzelstände (LP-Start, nach 600 s RLS\*), je Stand 10 Szenarien.
   - Ergebnis in `BDD3\ORAKEL_PRUEFUNG\<zeit>\`: je Auftrag `<problem>__<instanz>.json` und `.log`, `bericht.json`,
     `BERICHT.md`, dazu die Zeile `URTEIL ORAKEL-PRUEFUNG fmcnd=… smrcsp=… cfls=… snip=…`.
4. Den ganzen Ordner `ORAKEL_PRUEFUNG\<zeit>\` committen und pushen, Nachricht `Orakel-Prüfung: <URTEIL-Zeile>`. Die
   Dateien sind klein.

## Lesart (vorab festgelegt)

- Für jedes Szenario werden das Orakel-λ\* und zwei Bezüge verglichen: die Benders-Steigung und die Steigung des bei x̂
  bindenden Cuts. Verglichen wird im Maß, das das Orakel selbst maximiert: n(λ) = h(λ)/(‖λ‖₁ + α).
- Die Antwort des Orakels heißt:
  - **ok**, wenn n(λ\*) ≥ 0,99 · Bezug;
  - **falsch**, wenn h(λ\*) < 0;
  - **kein**, wenn es kein λ\* liefert.
- **Tauglich** ist ein Problem, wenn mindestens 90 % der Antworten mit LP-Start ok sind. Sonst ist es **untauglich**,
  und die Orakel-Ergebnisse dieses Problems aus Teil 1 zählen nicht.

## Bericht und Halt

Dem Nutzer berichten:
- die Tabelle aus `BERICHT.md`;
- je Problem den Median von π0 und die häufigsten Abbruchgründe (`grund`);
- Auffälligkeiten (Fehlerzeilen, Laufzeit).

Dann **Halt**. Keine Korrektur am Orakel auf der WS08, die baut der Mac nach der Entscheidung des Nutzers.
