# Auftrag für Claude auf der WS08: Nachtlauf Netzbau (gestaffelt)

Stand 15.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Plan, Fragen und Regeln: `netz_sslp/NACHTLAUF_PLAN.md`. Dieser Auftrag setzt ihn Block für Block um.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebungen:
  - `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`;
  - `.venv-torch` (torch 2.8.0+cpu) nur für das Training.

## Gestaffelte Lieferung

**Stand 15.12. etwa 23 Uhr: alles bereit. Zuerst den Abschnitt „Wiedereinstieg“ lesen.**


Die Blöcke kommen nacheinander per `git pull`. Jeder Block hat unten eine Überschrift mit dem Status **bereit** oder
**folgt**.
- Nach jedem Block: `git pull`, dann den nächsten Block mit Status **bereit** ausführen.
- Steht der nächste Block noch auf **folgt**: alle 10 min `git pull`, höchstens 3 h lang. Während des Wartens nichts
  rechnen. Danach anhalten und melden.
- Reihenfolge: 0 → S1 → (M, T, Q) → O → S2 → Bericht. Ein Block mit Zeitmessung (S1, O) läuft **allein**. Offline-Blöcke
  (M, T, Q) dürfen gemeinsam laufen.

## Nichts löschen

**Weder `cuts.npz` noch andere Dateien löschen**, auch nicht nach dem Push. Das gilt für alle Lauf- und Rauchordner.
Gelöscht wird nur, wenn der Nutzer es ausdrücklich sagt.

## Durchgehender Ablauf und Steuerung

Fortschritt in `netz_sslp/nacht/STAND.md`, je Block mit Beginn, Ende, Ergebnis, angewandter Regel und Korrekturen.

**Selbst entscheiden (erlaubt):**
- die in einem Block ausdrücklich freigegebenen Größen (z. B. Stichproben aus der Zeitprobe);
- Sieger nach den vorab festgelegten Regeln bestimmen und an die Folgeblöcke weitergeben (Eintrag in `STAND.md` mit
  den Zahlen);
- einen Zusatzblock überspringen, wenn der Zeitplan um mehr als 30 min zurückliegt;
- einen abgestürzten Job einmal fortsetzen.

**Selbstkorrektur** nur in den Dateien, die der jeweilige Block nennt:
- **erlaubt:** Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren);
- **nicht erlaubt:** Regeln, Schwellen, Arme, Ziele, Stände, Limits, Prüfungen ändern; neue Zellen oder Arme;
- höchstens 3 Korrekturen je Block, je ein Eintrag in `netz_sslp/nacht/KORREKTUREN.md`.

**Anhalten und melden**, wenn eine Prüfung scheitert, eine nicht erlaubte Änderung nötig wäre oder mehr als 3
Korrekturen in einem Block.

**Commit nach jedem Block** (Laufordner ohne `cuts.npz`, `STAND.md`, `KORREKTUREN.md`), vorher `git pull`.
**Push:** siehe Abschnitt „Push“ am Ende.

## Block 0: Stand prüfen (bereit, etwa 10 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. `cuts.npz` vorhanden und lesbar, je 12:
   - `gesamtzeit\laeufe\20261214-133813_s200_netz2\reih_zent_b0.05_netz_szen\<instanz>\cuts.npz`;
   - `gesamtzeit\laeufe\20261213-184607_freigabe_netz13\reih_zent_b0.05_netz_szen\<instanz>\cuts.npz`.

   Prüfbefehl aus `BDD3\SSLP`:
   ```powershell
   .venv-g10\Scripts\python.exe -c "from pathlib import Path; from gesamtzeit.lauf import cuts_ok; [print(q, sum(cuts_ok(p) for p in Path(q, 'reih_zent_b0.05_netz_szen').iterdir())) for q in ['gesamtzeit/laeufe/20261214-133813_s200_netz2', 'gesamtzeit/laeufe/20261213-184607_freigabe_netz13']]"
   ```
   Erwartet je Zeile `12`.
3. Vorhanden: `netz_sslp\nlrb_daten\20261210-120044\gen1*\zustaende.npz` (12), `netz_sslp\nlrb_labels\20261210-190747`,
   `netz_sslp\analyse_funktion\ystern\*.npz` (12), `netz_sslp\netz13\20261213-150129_netz13\modelle\szen_ohne_e3_F0.npz`.

**Fehlen `cuts.npz`:** S1 für die betroffene Quelle überspringen, in `STAND.md` vermerken, weiter.

## Block S1: Gewinn des Switch und Labels (bereit, Zeitmessung, etwa 1–1,5 h)

Werkzeug `gesamtzeit/switch_staende.py` (Verfahren im Kopf der Datei): B&C an dichten Ständen bis 2 % Lücke aus den
vorhandenen `cuts.npz`, keine neuen Wirtsläufe, B&C-Limit je Stand min(3.600, T_ref − Wirtszeit + 60) s. Selbstkorrektur
nur in `gesamtzeit/switch_staende.py`.

**S1a, gen (einige Minuten):**
```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle gesamtzeit\laeufe\20261213-184607_freigabe_netz13 --arme reih_zent_b0.05_netz_szen --pool 48 --label s1_gen
```

**S1b, |S| = 200 (etwa 1 h), danach im eigenen Fenster:**
```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle gesamtzeit\laeufe\20261214-133813_s200_netz2 --arme reih_zent_b0.05_netz_szen --pool 48 --label s1_s200' -WorkingDirectory <Pfad zu BDD3\SSLP>
```
Das Fenster nicht schließen; abmelden beendet den Lauf. Bei Rückgabe ≠ 0 einmal fortsetzen:
`… -m gesamtzeit.switch_staende alle --fortsetzen gesamtzeit\laeufe\<zeit>_s1_s200`.

**Bestanden**, wenn je Lauf:
- „Lauf fertig“ und in `ERGEBNIS.md` unter „Prüfungen“ alle Rückgaben 0;
- B&C-Optimum gegen z* höchstens 1e-6 relativ;
- `labels.json` vorhanden.

In `STAND.md` je Lauf festhalten: Zahl der Stände, Dauer, „Gewinn des besten Standes“ (Verhältnis) und die beste feste
Regel aus der Tabelle.

## Wiedereinstieg nach der Ergänzung (Stand 15.12., etwa 23 Uhr)

Das Paket für M, T, Q, O und S2 wurde auf dem Mac vervollständigt (Plan `NACHTLAUF_PLAN.md`, jetzt mit τ/κ-Varianten,
S′, T3, Typ 4a, T4, Q1/Q2 und S2 je Aufruf). Zuerst `git pull`.

**Stand der WS08 laut `STAND.md` (21:31):** S1 fertig (beide Läufe), M und T mit der alten Fassung (76fe32a) fertig in
`netz_sslp\nacht\20261215-205058_T`, angehalten vor O wegen der Prüfung „λ* am Anker = 1,000“ (0,999). Die Prüfung war
zu streng: an Zuständen mit kleinem Nenner h* reicht die MILP-Toleranz für Abweichungen um 0,1–0,25; die Ursache ist
richtig erkannt. **Neue Schwelle: λ* am Anker ≥ 0,995 (alle Zustände).**

Weiter geht es so:
- **S1 nicht wiederholen**, gilt so.
- Der alte Ordner `20261215-205058_T` bleibt stehen (nicht löschen), in `STAND.md` als „Vorlauf alte Fassung“ mit
  seinen Zahlen. **M + T neu** in einem neuen Ordner (Zellnamen, Ziele und Prüfmaß haben sich geändert; die alten
  Modelle sind nicht weiterverwendbar).
- Danach Q, O (mit den neuen Siegern), S2, Bericht wie unten.

Falls eine WS08 diesen Auftrag in einem anderen Zustand vorfindet:

| Was die WS08 schon hat | Was sie jetzt tut |
|---|---|
| S1 läuft noch | S1 zu Ende rechnen, dann M + T + Q |
| M/T mit der alten Fassung läuft noch | Prozesse von `nacht_t` / `hoehe_torch` beenden, Ordner stehen lassen und vermerken, M + T neu |
| O mit der alten Fassung begonnen oder fertig | stehen lassen und vermerken; **O neu** nach M + T (Sieger der neuen Regel T), S2 danach |

Neu zu rechnen ist also immer: M + T (neuer Ordner), Q, O, S2. Weiter gerechnet wird ab S1. Wird die Zeit knapp, gilt
diese Reihenfolge des Weglassens: erst T4, dann T3, dann Q2. M, T-Hauptmatrix, O und S2 nie weglassen.

**Zeitplan ab Wiedereinstieg (WS08, grob):** M + T etwa 3,5–4 h (parallel Q etwa 1 h) → O etwa 2,5 h allein → S2 etwa
1 h → Bericht. Endet etwa 7,5 h nach dem Start von T.

## Blöcke M und T: Maß-Eichung und Trainingsmatrix (bereit, offline)

Werkzeuge: `netz_sslp/nacht_t.py` (Treiber, `.venv-g10`), `netz_sslp/hoehe.py` (exakte Höhen), `netz_sslp/hoehe_torch.py`
(Training, `.venv-torch`). Verfahren, Ziele und Regeln in den Dateiköpfen. Selbstkorrektur nur in diesen drei Dateien.

**Umfang gegenüber dem Plan:**
- Zellen: SU und U je A, B05, B20, C03, C10; dazu SPU-B05, SPU-B20 (S′U-B). B: τ 0,05 / 0,2 mit innerer Wahl je Faltung
  auf den inneren Prüfinstanzen (gemeinsames Prüfmaß soft-min τ 0,1). C: κ 0,3 / 1 als eigene Zellen, τ 0,1.
- S′: je Zustand das λ kleinster Norm mit Ersatzhöhe ≥ 0,99 · h* (QP über den Cache), darauf Netz 2 überwacht
  („S′ allein“, Arm `sstrich`), dann die SPU-Zellen.
- T3: Sieger SU und U, Kopie des Modells, dann 2 Epochen, vor jeder Epoche exaktes MILP an allen Lernzuständen.
- Typ 4a: beste Zelle mit λ des vorletzten Cuts und dem ΔLB der vorletzten/drittletzten Runde als Eingabe (Zellen
  `…h`). Der Bericht sagt, ob T5 (GRU) ausgelöst wäre (+3 %); T5 selbst wird nicht gebaut.
- T4: SU-Sieger als GNN, nur F0. T6: 5 Saaten des SU-Siegers mit Kalibrierung. MC-Dropout entfällt (Netz 2 ohne Dropout).
- M: Online-Zeiten nur aus dem Freigabelauf (Stufen 2/3 liefen auf anderen Instanzen); q nach Z3 entfällt (Schritt 0).

Alle Befehle aus `BDD3\SSLP`, vorher `$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"`; `$G` steht für
`.venv-g10\Scripts\python.exe -m netz_sslp.nacht_t`, `$PY` für `.venv-torch\Scripts\python.exe`. Lange Schritte im eigenen
Fenster (Start-Process wie in S1, Ausgabe nach `<T>\<schritt>.log`).

1. `$G vorbereiten --prozesse 56` (Minuten) → gibt `<T>` aus. Erwartet „22797 Zustände, gültig je Punkt [≈0,91, ≈0,50, ≈0,88]“.
2. `$G zeitprobe <T> --prozesse 56` (etwa 1 min).
3. `$G sstrich <T> --torch-python $PY --prozesse 56` (etwa 20 min): S′-Labels, dann 3 Trainings.
4. **Q1 parallel starten** (siehe Block Q, `--prozesse 16`), danach T mit `--prozesse 44`.
5. `$G runden <T> --torch-python $PY --runden 6 --prozesse 44 --threads 3` (etwa 1,5 h). Fortsetzen nach Absturz:
   derselbe Befehl (fertige Runden in `runden.jsonl`).
6. `$G bewerten <T> --torch-python $PY --prozesse 56`, dann `$G bericht <T>` → `ERGEBNIS.md`, `entscheid.json`
   (Leitmaß nach Regel M, Sieger je Ebene, trägt offline).
7. `$G zusatz <T> --torch-python $PY --runden 6 --prozesse 56 --threads 3` (etwa 1,5–2 h): T6, Typ 4a, T4 gemeinsam,
   danach T3. Fortsetzen: derselbe Befehl (`zusatz.jsonl`, `t3.jsonl`). Bei Zeitnot `--teile T6,4a,T3` (ohne T4) oder
   `--teile T6,4a`.
8. Noch einmal `$G bewerten …` und `$G bericht <T>` (jetzt mit Zusätzen und T6).

**Bestanden**, wenn `ERGEBNIS.md` die Bezugsarme (szen_ohne_e3, k37, gnn, kern, lam_stern, sigma0.1, sigma0.3, sstrich),
die Zellen und die zusammengesetzten Arme `SU-B`, `U-B`, `SPU-B` enthält, λ* am Anker h ≥ 0,995 hat und keine Spalte
durchgehend `nan` ist. In `STAND.md`: Leitmaß mit ρ, τ-Wahl je Faltung, Sieger je Ebene mit Wert, relativ zu Netz 2 und
„trägt offline“, die Zeilen der Tabelle „Zusätze“, Kalibrierung ρ.

## Block Q: Δ_j und Q̂ (bereit, offline, parallel zu T)

Werkzeug `netz_sslp/nacht_q.py` (`.venv-g10`) und `netz_sslp/nacht_q_torch.py` (`.venv-torch`), Verfahren im Kopf. Läuft
im T-Ordner. Selbstkorrektur nur in diesen beiden Dateien.
1. Nach Schritt 3 von T: `.venv-g10\Scripts\python.exe -m netz_sslp.nacht_q q1 <T> --prozesse 16` (etwa 1 h; exakte Δ_j
   am gerundeten Anker, dann Ridge mit/ohne Δ_j, exakt bewertet).
2. Nach Schritt 6 von T (Leitmaß steht): `… nacht_q bericht <T>` → `ERGEBNIS_Q.md`, `regel_q.json`.
3. **Regel Q:** Steht in `regel_q.json` `"q2": true`, dann `… nacht_q q2 <T> --torch-python $PY --prozesse 16`, danach
   `… nacht_q bericht <T>`. Sonst Q2 nicht rechnen (der Bericht nennt den Grund).

In `STAND.md`: Δ_j exakt relativ zu Kern-Ridge, Regel Q, falls Q2: Q̂-Fehler (Q_s, Δ_j) und die Arme kern_qhat_delta,
kern_qhat_grad, grad gegen kern_alle.

## Block O: Online gen12 (bereit, Zeitmessung, läuft allein, etwa 2,5 h)

Erst nach T Schritt 8 und wenn Q nicht mehr rechnet. Selbstkorrektur nur in `netz_sslp/nacht_t.py` und im Abschnitt
„Nachtlauf Block O“ von `gesamtzeit/lauf.py`.
1. `$G o_vorbereiten <T>` kopiert die Sieger je Ebene (SU, U, SPU; bei B mit der inneren τ-Wahl je Faltung) nach
   `<T>\online\` und gibt den Befehl aus (auch `<T>\online\befehl.txt`). Arme: Netz 2 überwacht, die Sieger, Lbb. Sieger
   laufen auch dann, wenn sie offline nicht tragen.
2. Den Befehl mit `.venv-g10\Scripts\python.exe` statt `python` im eigenen Fenster starten.
3. Danach `$G o_bericht gesamtzeit\laeufe\<zeit>_nacht_O` → `REGEL_O.md`.

**Regel O (Nutzer 15.12.):** Ein Arm trägt online, wenn Arm / Netz 2 überwacht ≤ 0,90 (SGM, Gesamtzeit KP 0,5 %) und
≥ 7/12 schneller. `cuts.npz` bleiben stehen (für S2).

## Block S2: Switch-Eingaben (bereit, nach O)

Selbstkorrektur nur in `gesamtzeit/switch_lernen.py` und `gesamtzeit/switch_staende.py`.
1. **Dichte Stände der Online-Arme aus O** (Zeitmessung, allein, etwa 30 min): alle Netz-Arme aus O,
   ```powershell
   .venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle gesamtzeit\laeufe\<zeit>_nacht_O --arme <netz-arme aus O, kommagetrennt> --pool 48 --label s1_O
   ```
2. **Gelernte Regel** (Minuten), über alle S1-Läufe:
   ```powershell
   .venv-g10\Scripts\python.exe -m gesamtzeit.switch_lernen gesamtzeit\laeufe\<zeit>_s1_gen gesamtzeit\laeufe\<zeit>_s1_s200 gesamtzeit\laeufe\<zeit>_s1_O
   ```
   Ergebnis `netz_sslp\nacht\S2_<zeit>\ERGEBNIS.md`: Labels je Aufruf (log-lineare Interpolation zwischen den Ständen),
   logistische Regression und Baum (leave-one-instance-out) gegen KP 0,5 %, die beste feste Regel und den besten Stand.
   Außerdem zeigt `s1_O` je Netz-Arm den besten Stand: verschiebt sich der Wechselpunkt mit dem λ-Kopf?

**Nicht im Paket** (in `STAND.md` so vermerken): Ensemble-Streuung als Switch-Eingabe (Zustände der Online-Aufrufe
nicht gespeichert), Lücke über Q̂ als Switch-Eingabe (Q̂ nur offline je Instanz), „Höhe auf |S| = 200“ (keine
Zustandsdaten für |S| = 200; bräuchte einen eigenen Datenlauf).

## Bericht (am Ende)

`netz_sslp\nacht\BERICHT.md` nach Plan: Tabelle je Frage aus „Was geklärt werden soll“ (`NACHTLAUF_PLAN.md`) mit
„trägt / trägt nicht / offen“ und den Kernzahlen (aus `ERGEBNIS.md`, `ERGEBNIS_Q.md`, `REGEL_O.md`, S1/S2), dann ein
Bauvorschlag für das Netz (Ebenen, Ziel, Punkte, Eingaben, Switch-Eingaben), streng aus den Regeln abgeleitet. Nur
berichten, nicht neu rechnen.

## Push

**Nutzerentscheid 15.12.2026:** Die WS08 pusht nach jedem Block selbst, ohne Rückfrage: erst `git pull --no-rebase
--no-edit`, dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern anhalten und melden.
