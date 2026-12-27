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

## Neustart nach Korrektur a229f116 (25.12.2026)

- 12:20:36 Korrektur a229f116 gepullt (`reihung\orakel_r.py` Ersatzsuche α = 1 bei λ\* jenseits der u-Kappe,
  Gurobi-Fehler = kein λ\*; `netz_sslp\paket_c.py` Orakel-Arm `ersatz=True`; Vorgehen in `AUFTRAG_PAKET_C.md`).
- 12:20:51 `gesamt` mit ganzem Prozessbaum beendet (`taskkill /T` auf das `fluss.ps1`-Fenster, PID 30260); danach
  kein python.exe der Suite mehr. Stand beim Abbruch: EF 60/60, Lernpfade 29/60 fertig.
- Verschoben (nicht gelöscht): `S3_E\<instanz>__orakel` (alle 6) → `S3_E_orakel_alt\`. RLS\*-Aufträge bleiben.
  Alte Konsole und Ablauf umbenannt: `konsole_gesamt_1.log`, `fluss_1.log` (`fluss.ps1` überschreibt sonst).
- `git pull --ff-only` (a229f116), `pytest -q tests` (FMCND): 62 passed.
- 12:21:40 `fluss.ps1` neu gestartet (PID 29628), `--parallel 48`. EF übersprungen, Orakel-Aufträge rechnen neu.
- 12:26 Zwischenstand Orakel-Cache: r04.5 48/56 Antworten mit λ\*, r05.3 27/27, r07.5 24/24, r07.7 18/22,
  r08.7 15/17 (fast alle über Ersatz); 2 abgefangene Gurobi-Fehler (r04.5), kein Absturz.

## URTEIL Potenzial halt (25./26.12.2026)

`URTEIL Potenzial halt faktor=1.957 siege=2/6 unvertraeglich=0` (`potenzial.json`). SGM Orakel 2512 s gegen RLS\*
1283 s, Regel ≤ 0,90. Orakel löst 5/6 (RLS\* 6/6). Schranken verträglich.

| Instanz | RLS\* (s) | Orakel (s) | Abbruch Orakel | Paper-Runde Orakel (RLS\*) | Vorschläge | Orakelzeit (s) | Wand (s) |
|---|---:|---:|---|---:|---:|---:|---:|
| r04.5 | 251 | 409 | paper | 411 (31) | 724 | 13 490 | 13 902 |
| r05.3 | 2168 | 6464 | paper | 442 (36) | 860 | 6 781 | 13 254 |
| r07.5 | 557 | 4862 | paper | 456 (29) | 881 | 20 605 | 25 476 |
| r07.7 | 2616 | **1040** | wand | 420 (39) | 796 | 42 218 | 43 262 |
| r08.3 | 1805 | 7200 | zeit | 283 (30) | 548 | 5 977 | 13 945 |
| r08.7 | 3039 | **2563** | wand | 426 (35) | 787 | 41 087 | 43 657 |

- Mit der Korrektur liefert das Orakel Vorschläge (548–881 je Auftrag, kein Absturz), aber der NLrb-Arm braucht
  bis zum Paper-Stand 283–456 Runden gegen 29–39 bei RLS\*. Die Wurzel dominiert (z. B. r05.3 6238 von 6464 s).
- Folge laut Auftrag: Das Tor vor dem Netztraining hält (nach dem Packen) → `URTEIL GESAMT halt`, Bericht an den
  Nutzer. Lernpfade beim Urteil 57/60; der Treiber läuft bis zum Tor selbst weiter und endet dort.

## URTEIL GESAMT halt (26.12.2026 00:34, rc 1)

Der Treiber endet **nicht am Tor**, sondern schon vorher in `kette.erfassen`: `RuntimeError: Lernpfad ohne Zustände`.
Zwei Lernpfade liefern in beiden Läufen und in jedem der zwei Versuche keinen Zustand (zusammen je 4 Abbrüche):

- `S3_training\L_pfade\r05.7-c0.4-s32` und `r08.7-c0.4-s32`: `fmcnd.rls_wirt.OrakelZeitlimit: Lagrange-Unterproblem
  s=…: Zeitlimit ohne Lösung` (`rls_wirt.py:155` ← `reihung\wirt.py:113` `sz.lagrange(inst.c, 1.0, zeit_rest())`, die
  erste Lagrange-Runde vor jedem Zustand). Jeder Versuch dauert etwa 1 h, die Wirtsuhr von 3600 s geht also schon in
  der ersten Runde auf. Wechselnde Szenarien (s = 0, 1, 5, 7, 26, 29) halten das Zeitlimit.
- Der Wirt wirft hier `OrakelZeitlimit`, `nlrb_daten.pfad_job` fängt das nicht ab. Die Korrektur läge in `reihung\`,
  `fmcnd\rls_wirt.py` oder `netz_sslp\nlrb_daten.py`, alle außerhalb der erlaubten Selbstkorrektur.
- Stand: EF 60/60, Lernpfade 58/60, Packen und Netztraining nicht gelaufen, kein `modelle.json`. S3, S4 und der
  Hauptlauf sind nicht gestartet, P und T unberührt.
- Auch ohne diesen Abbruch hätte das Tor gehalten (`URTEIL Potenzial halt`, Faktor 1,957).

Kein Neustart ohne Nutzerentscheid. Nichts gelöscht.

## Orakel-Wechsel der Potenzialprobe (Nutzerauftrag 26.12.2026, Commit 5dbcf1e6)

- 18:50 `git pull` (fast-forward 7069a465 → 5dbcf1e6). `pytest -q tests` (FMCND): 62 bestanden. (Ohne
  `GRB_LICENSE_FILE` in der Prüfshell scheitern 17 Tests an der Lizenz; mit gesetzter Variable alle grün.)
- 18:53:27 Start `fmcnd.paket_c potenzial_orakel ergebnisse\20261225-013918_paket_c --parallel 12` über
  `fluss_orakel.ps1` (Konsole `konsole_potenzial_orakel.log`). Alle 12 Aufträge in `S3_E` haben `cuts.npz`;
  `S3_E_orakel_alt` bleibt unberührt. Die Stände laufen absteigend (r04.5 RLS\*: baum_30, 29, … zuerst).

## Teil 1 auf dieser Suite (Auftrag `BDD3/AUFTRAG_TEIL1_ALLE.md`, 26.12.2026)

- 20:12:53 `teil1_alle.ps1` gestartet. Es wartet auf `ende potenzial_orakel` und rechnet dann `fmcnd.paket_c teil1`
  auf dieser Suite (Konsole `konsole_teil1.log`).
- **Berichtigung zum GESAMT halt:** Nur 30/60 Lernpfade haben `zustaende.npz`. 28 sind „fertig“ mit 0 Zuständen
  (Wirtsuhr aufgebraucht), 2 ohne `fertig.json` (OrakelZeitlimit). Der Halt nannte zuerst `r05.3-c0.4-s32` (Rückgabe
  0). Einzelheiten und Folgen in `BDD3/PROTOKOLL_TEIL1.md`.

## URTEIL Potenzial-Orakel frei (27.12.2026 06:00, rc 0)

`URTEIL Potenzial-Orakel frei faktor=0.419 siege=5/6 p=0.219 unvertraeglich=0`. Gelaufen von 26.12. 18:53 bis 27.12.
06:00 (11,1 h, `--parallel 12`). Mit Orakel-Wechsel (bester gelöster Stand je Arm): SGM 156 s (NLrb mit Orakel) gegen
372 s (RLS\*), **Faktor 0,419**. Unter der Paper-Regel war es 2512 s gegen 1283 s, Faktor 1,957, Siege 2/6.

| Instanz | RLS\* Paper (s) | RLS\* bester: Zeit (Stand; Wurzel + Baum) | Orakel Paper (s) | Orakel bester: Zeit (Stand; Wurzel + Baum) |
|---|---:|---|---:|---|
| r04.5 | 251 | 62 (3; 26 + 36) | 409 | **22** (47; 12 + 10) |
| r05.3 | 2168 | 1630 (22; 753 + 877) | 6464 | **435** (189; 338 + 97) |
| r07.5 | 557 | 452 (25; 345 + 107) | 4862 | **87** (125; 58 + 29) |
| r07.7 | 2616 | 144 (1; 96 + 48) | 1040 | **83** (31; 29 + 54) |
| r08.3 | 1805 | 743 (15; 683 + 60) | 7200 (zeit) | **289** (94; 224 + 64) |
| r08.7 | 3039 | **487** (−1; 28 + 460) | 2563 | 541 (−1; 22 + 520) |

- Stand −1 = der LP-Stand vor der ersten Runde (bei r08.7 in beiden Armen am besten).
- Die besten Orakel-Stände liegen weit vor dem Paper-Stand (31–189 Runden gegen 283–456). Der teure Nachlauf der
  Paper-Regel war also die Ursache des Faktors 1,957.
- Sicherung vor `teil1` (das `potenzial*.json` mit 12 Instanzen neu schreibt): `potenzial_6.json`,
  `potenzial_orakel_6.json`.
