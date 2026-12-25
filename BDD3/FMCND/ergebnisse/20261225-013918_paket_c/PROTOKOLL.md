# FMCND Paket C – Protokoll WS08

## Block 0 (25.12.2026, 01:28–01:39)

- Auftrag 497023d5 gepullt; Start auf Wort des Nutzers („starte, wenn es den neuen Lauf gibt, alles am Stück“).
- Kein anderer python.exe-Prozess lief.
- `fmcnd.holen`: 140/140 Dateien mit richtigem SHA-256. `fmcnd.paket bestand` → `URTEIL S0-bestand: ok`
  (Gurobi 10.0.3, numpy 2.4.6, Python 3.11.18).
- `pytest -q tests` (FMCND): 62 passed (31,7 s).
- `..\SSLP`: `pytest -q` → „no tests ran“ (Rückgabe 5). `BDD3/SSLP/tests` und `pytest.ini` stehen nicht im Repo
  (Positivliste in `.gitignore`), auf der WS08 gibt es dort keine Tests. Kein Fehlschlag, nur vermerkt.
- `.venv-torch`: torch 2.8.0+cpu, numpy importierbar.
- Speichermessung `ergebnisse\20261225-012907_speicher` (frei 238 GiB): Spitzen BDD3 K3 189 MiB, RLS R1 215 MiB,
  EF 257 MiB → `URTEIL S0: ok parallel=60`. Laut Auftrag gedeckelt: **P = 48**.
- Suite angelegt: `ergebnisse\20261225-013918_paket_c`.

## Block 1

- `fmcnd.paket_c gesamt` über `fluss.ps1` im eigenen Fenster; Konsole `konsole_gesamt.log`, Rückgabe in
  `konsole_gesamt.log.rc`, Ablauf in `fluss.log`.
- 25.12. 10:20: überarbeitetes Paket abcbd4af gepullt (nur `..\SSLP\netz_sslp\hoehe.py`: entartete Nenner bei
  max|U*| > 8 ungültig, + README). `hoehe` wird erst im Netztraining geladen (`kette.trainieren` → `bauform`/`nacht_t`),
  der laufende `gesamt` stand noch in den Lernpfaden (EF 60/60 fertig, Pfade etwa 28/60 fertig). Lauf daher **nicht neu
  gestartet**: das Training nimmt die neue Fassung beim Import. Tests nicht erneut gerechnet (Zeitmessung läuft).
- **Potenzialprobe gestört:** Orakel-Arm `r04.5-c0.2-s16__orakel` und `r07.7-c0.2-s16__orakel` in beiden Versuchen
  abgestürzt: im Orakel-Unterprozess `gurobipy.GurobiError: Element 0 of a double array is Nan or Inf`, beim
  Zurückgeben dann `TypeError: cannot pickle 'PyCapsule' object` (`reihung\orakel_r.py:112` ← `reihung\wirt.py:136`).
  `r05.3`, `r08.3`, `r08.7` (orakel): leeres `stdout.log`, kein Prozess, kein `ergebnis.json`. `r07.5` (orakel) läuft
  seit 01:39. RLS\*-Arm 6/6 fertig. Folge: `potenzial()` wirft nach dem letzten Auftrag, das Tor vor dem Netztraining
  meldet „Potenzialprobe fehlgeschlagen“ → `URTEIL GESAMT halt`. Korrektur liegt in `reihung\` (nicht erlaubt) →
  gemeldet, Nutzer entscheidet.
- **Berichtigung 11:40:** `r05.3`, `r08.3`, `r08.7` (orakel) sind fertig (`ergebnis.json` 04:32 bzw. später), nicht
  ohne Ergebnis. Alle drei enden an der Wirtsuhr 7200 s ohne Paper-B&C, 0 Vorschläge. Einzelheiten in
  `PROBLEM_POTENZIAL.md`.
