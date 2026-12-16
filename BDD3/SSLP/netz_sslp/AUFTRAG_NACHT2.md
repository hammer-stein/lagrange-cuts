# Auftrag für Claude auf der WS08: Nachtlauf 2 (welches Netz ist am besten, 12 frische Instanzen)

Stand 16.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Sofort beginnen.**
- Plan und Regeln: `netz_sslp/PLAN_NACHT2.md` (vom Nutzer abgestimmt, Abschnitt 8). Verfahren im Kopf von
  `netz_sslp/nacht2.py`, überwachtes Training in `netz_sslp/nacht2_torch.py`, Online-Lauf `gesamtzeit/lauf.py` Stufe 7.
- Regeln wie in `netz_sslp/AUFTRAG_BNC.md` (Nichts löschen, Selbst entscheiden, Selbstkorrektur, Anhalten, Commit,
  Push), soweit dieser Auftrag nichts anderes sagt. Fortschritt in `netz_sslp/nacht/STAND_NACHT2.md` (je Block Beginn,
  Ende, Ergebnis, Korrekturen), Korrekturen in `netz_sslp/nacht/KORREKTUREN_NACHT2.md`.
- Kurzform: `$G` = `.venv-g10\Scripts\python.exe`, `$N` = `$G -m netz_sslp.nacht2`, `$TP` = `.venv-torch\Scripts\python.exe`.
  Alle Befehle aus `BDD3\SSLP`.

Rauchtest auf dem Mac (16.12.): vorbereiten; überwacht mit 1 Saat und 2–4 Epochen (auch der Neustart nach T3);
Köpfe mit 3 Runden zu 1 Epoche; modelle (Schranken, Rückfall, `TRAINING.md`, SVG); Stufe 7 mit allen 12 Armen auf gen201
(40 s Wurzel, Rückgabe 0 nach der Korrektur in `sslp_wirte/zentriert.py`); B&C an Paper- und KP-Stand ohne Leiterregel,
dichte Stände mit `--t-ref-ziel paper`, offene Punkte und Bericht auf einer Kopie der BNCP-Pfade. Die Rauchordner liegen
nicht im Repo.

Dauer zusammen etwa 7–8,5 h: Training 2–2,5 h, O 3–3,5 h (allein), dichte Stände 1,5–2 h (allein), Rest 0,5 h.

## Nichts löschen

Wie in `AUFTRAG_BNC.md`: **weder `cuts.npz` noch andere Dateien löschen**, auch nicht nach dem Push. Verworfene
Versuche benennt `nacht2.py` selbst um (Endung `_max100`), es löscht nichts.

## Selbst entscheiden und Selbstkorrektur

**Selbst entscheiden (erlaubt):**
- die Rückfälle aus Plan Abschnitt 4 (macht `$N modelle` selbst);
- die Kürzung aus Plan Abschnitt 5: Dauert Block 1 länger als 3 h, vor Block 2 in `<L>\online\modelle.json` erst
  `szen_SU-A-N2`, dann `szen_U-B-N2u05` entfernen (Vermerk in `STAND_NACHT2.md`);
- einen abgestürzten Job einmal fortsetzen (`--fortsetzen`).

**Selbstkorrektur** nur in den Dateien, die der jeweilige Block nennt, und nur für Fehler, die den Ablauf stoppen
(Traceback, Pfade, Kodierung, Dateisperren). **Nicht erlaubt:** Regeln, Schranken, Epochen, Runden, Arme, Stände,
Limits, Tests ändern. Höchstens 3 Korrekturen je Block. **Anhalten und melden**, wenn eine Prüfung scheitert oder eine
nicht erlaubte Änderung nötig wäre.

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. T-Lauf `netz_sslp\nacht\20261216-005905_T\`: `punkte.npz`, `sk.npy`, `zeitprobe.json`, `runden.jsonl`, `cache\`
   (12 Dateien).
3. `netz_sslp\netz13\20261213-150129_netz13\`: `daten.npz`, `modelle\szen_ohne_e3_alle.npz`, `modelle\kern_alle.npz`.
4. `$TP -c "import torch; print(torch.__version__)"` läuft.

## Block 1: Training (etwa 2–2,5 h)

Selbstkorrektur nur in `netz_sslp/nacht2.py`, `netz_sslp/nacht2_torch.py`, `netz_sslp/hoehe_torch.py`,
`netz_sslp/nacht_t.py`.
1. `$N vorbereiten` → `netz_sslp\nacht\<zeit>_N2` (unten `<L>`).
2. `$N ueberwacht <L> --torch-python $TP --threads 4` (45–75 min; 14 Prozesse: je Netz 3 Saaten × {Prüfen, Zwilling auf
   12} + alte Regel). Endet eine Saat an der Höchstzahl (100), startet das Programm sie einmal mit 200 neu.
   Ergebnis `<L>\ueberwacht.json`, Ausgabe je Netz mit E*, Schranken T1–T7.
3. `$N koepfe <L> --torch-python $TP --prozesse 56 --threads 4` (6–14 Runden zu etwa 4–5 min; SU-A und U-B05, je
   Durchgang 1 und 2). Ergebnis `<L>\koepfe.json`, `<L>\runden_n2.jsonl`.
4. `$N modelle <L>` → `<L>\TRAINING.md`, `<L>\training\*.svg`, `<L>\online\modelle.json`, `<L>\online\befehl.txt`.
5. **Prüfungen:** `TRAINING.md` vorhanden; in `ueberwacht.json` hat jedes Netz eine gewählte Saat; jede Saat hat
   mindestens 30 Epochen gelaufen (Spalte „Epochen“), außer sie endete an der Höchstzahl. Verfehlte Schranken sind
   **kein** Grund zum Anhalten (Rückfall läuft automatisch), aber in `STAND_NACHT2.md` mit den Zahlen zu nennen.
6. Rauchtest O (etwa 5 min):
   `$G -m gesamtzeit.lauf alle --stufe 7 --netz13 <L> --zeit 120 --bnc-limit 120 --instanzen gen201_20_100_50 --pool-wirt 12 --label nacht2_O_rauch`
   → alle Rückgaben 0, in jedem Ordner `staende.json` mit `paper` (und `0.25` bzw. `u0.25k2`, Lbb `ende`).
7. Commit und Push: `<L>` **ohne** `punkte.npz` und `sk.npy` (Kopien aus dem T-Lauf) und ohne `vorhersagen\`;
   `STAND_NACHT2.md`.

## Block 2: O online auf gen201–212 (Zeitmessung, allein, etwa 3–3,5 h)

Selbstkorrektur nur im Abschnitt „Start“ von `gesamtzeit/lauf.py` und in `netz_sslp/netz13_online.py`.
1. Den Befehl aus `<L>\online\befehl.txt` mit `$G` statt `python` im eigenen Fenster starten (Stufe 7: 12 Arme × 12
   Instanzen, `--pool-wirt 60`, Label `nacht2_O`). Unten `<O>` = `gesamtzeit\laeufe\<zeit>_nacht2_O`.
2. **Prüfungen:** alle 144 Rückgaben 0 (`<O>\meta.json`, „rueckgaben“); `cuts.npz` und `bnc_fertig` in jedem
   Arm-/Instanzordner; Mischformen: `vorschlag.json` mit `umgeschaltet` (fehlt es, ist das kein Fehler, der Bericht
   vermerkt es).
3. Commit und Push (ohne `cuts.npz`).

## Block 3: Dichte Stände (beschreibend, allein, etwa 1,5–2 h)

Selbstkorrektur nur in `gesamtzeit/switch_staende.py`.
1. `$N befehl_s <O>` gibt den Befehl aus; ihn mit `$G` statt `python` starten (Label `nacht2_S`). Unten `<S>`.
2. **Prüfungen:** alle Rückgaben 0; z* einig (bricht sonst selbst ab).
3. Commit und Push.

## Block 4: Offene Punkte und Bericht (etwa 0,5 h)

Selbstkorrektur nur in `netz_sslp/analyse_offen.py` und im Abschnitt „Bericht“ von `netz_sslp/nacht2.py`.
1. `$G -m netz_sslp.analyse_offen <O> <O> --arme <alle Arme aus <O>\meta.json außer cl und lg, kommagetrennt> --staende paper,0.25,u0.25k2 --prozesse 56`
   → `<O>\analyse_offen.json`.
2. `$N bericht <O> --s <S> --offen <O>\analyse_offen.json` → `<O>\ERGEBNIS_NACHT2.md`, `<O>\ergebnis_nacht2.json`.
3. `netz_sslp\nacht\BERICHT_NACHT2.md`, nur berichten: Training (Schranken je Modell aus `TRAINING.md`, gewählte Saaten,
   E*, R*, Rückfälle); Hauptvergleich (Paper-Regel): bester Arm und alle Kandidaten mit SGM, Verhältnis, Tests;
   Nebenvergleich (KP 0,25 %); Bezüge RLS und Lbb (beide Lbb-Stände); Zuschreibungen (Training neu/alt, Attention);
   Mischformen (Übergaben, Paper-Stand nah an der Übergabe); dichte Stände; offene Punkte; Abweichungen vom Plan.
4. `cuts.npz` der Arme Netz 2 neu, U-B und der vier Mischformen mit `git add -f` committen (72 Dateien, etwa 20 MB),
   dazu `analyse_offen.json`. Commit und Push.

## Push

Wie in `AUFTRAG_BNC.md`: Die WS08 pusht nach jedem Block selbst, ohne Rückfrage: erst `git pull --no-rebase --no-edit`,
dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern anhalten und melden.
