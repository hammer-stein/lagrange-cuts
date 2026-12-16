# Auftrag für Claude auf der WS08: Paket BNC (λ-Köpfe mit B&C-Punkten)

Stand 16.12.2026, geschrieben von Claude auf dem Mac des Nutzers.
- Plan, Entscheidungen und Regel: `netz_sslp/PLAN_BNC_PUNKTE.md` (Abschnitt 6: vom Nutzer abgestimmt). Verfahren und
  Regel im Kopf von `netz_sslp/nacht_bnc.py`.
- Regeln wie in `netz_sslp/AUFTRAG_IOR.md`, Abschnitt „Regeln“, soweit dieser Auftrag nichts anderes sagt.
- Umgebungen:
  - `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`;
  - `.venv-torch` nur für das Training.
- Alle Befehle aus `BDD3\SSLP`. Kurzform: `$G` = `.venv-g10\Scripts\python.exe -m netz_sslp.nacht_bnc`,
  `$TP` = `.venv-torch\Scripts\python.exe`.

Rauchtest auf dem Mac (16.12.): alle Schritte auf gen101 mit kleinen Größen (Punkte, 2 Runden, Bewertung von 20
Zuständen, Bericht, O mit 120 s Wurzel und B&C, dichte Stände, Regel). Die Mischform schaltete dort in Phase 3 um, genau an
der Phase, die auch die Stände rechnen. Die Rauchordner (`*_rauch`) liegen nicht im Repo.

Dauer zusammen etwa 5–5,5 h: offline etwa 1 h, O etwa 2,5–3 h (allein), dichte Stände etwa 1,5 h (allein), Bericht.

## Nichts löschen

**Weder `cuts.npz` noch andere Dateien löschen**, auch nicht nach dem Push. Das gilt für alle Lauf- und Rauchordner.
Gelöscht wird nur, wenn der Nutzer es ausdrücklich sagt.

## Ablauf und Steuerung

Fortschritt in `netz_sslp/nacht/STAND_BNC.md`, je Block mit Beginn, Ende, Ergebnis, angewandter Regel und Korrekturen.
Reihenfolge: 0 → 1 → 2 → 3 → 4. Die Blöcke 2 und 3 messen Zeit und laufen **allein** (nichts anderes auf der WS08).

**Selbst entscheiden (erlaubt):** den Vorfilter nach der Regel in Block 1 anwenden (U-B+RKM online oder nicht); einen
abgestürzten Job einmal fortsetzen (`--fortsetzen`).

**Selbstkorrektur** nur in den Dateien, die der jeweilige Block nennt:
- **erlaubt:** Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren);
- **nicht erlaubt:** Regeln, Schwellen, Arme, Ziele, Stände, Limits, Punkte, Prüfungen ändern; neue Zellen oder Arme;
- höchstens 3 Korrekturen je Block, je ein Eintrag in `netz_sslp/nacht/KORREKTUREN_BNC.md`.

**Anhalten und melden**, wenn eine Prüfung scheitert, eine nicht erlaubte Änderung nötig wäre oder mehr als 3
Korrekturen in einem Block.

**Commit nach jedem Block** (Laufordner ohne `cuts.npz` und ohne Dateien über 90 MB, `STAND_BNC.md`,
`KORREKTUREN_BNC.md`), vorher `git pull --no-rebase --no-edit`. **Push:** siehe Abschnitt „Push“ am Ende.

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. T-Lauf des Nachtlaufs vollständig, `netz_sslp\nacht\20261216-005905_T\`: `meta.json`, `entscheid.json`,
   `runden.jsonl`, `zeitprobe.json`, `punkte.npz`, `sk.npy`, `q1.npz`, `cache\` (12 Dateien),
   `modelle\U-B05_szen_F0.npz`, `modelle\U-B20_szen_F1.npz`, `modelle\U-B05_szen_F2.npz`,
   `online\U-B_F0.npz` bis `online\U-B_F2.npz`. Der Datenordner aus `meta.json` („daten“) hat `daten.npz`.
3. `cuts.npz` des alten O-Laufs für Lbb vorhanden und lesbar (12):
   ```powershell
   .venv-g10\Scripts\python.exe -c "from pathlib import Path; from gesamtzeit.lauf import cuts_ok; print(sum(cuts_ok(p) for p in Path('gesamtzeit/laeufe/20261216-030156_nacht_O/lg').iterdir()))"
   ```
4. `$TP -c "import torch; print(torch.__version__)"` läuft.

## Block 1: Offline, Zelle U-B+RKM und Vorfilter (etwa 1 h)

Selbstkorrektur nur in `netz_sslp/nacht_bnc.py`, `netz_sslp/hoehe.py` (Abschnitt „B&C-Punkte“) und
`netz_sslp/hoehe_torch.py`.
1. `$G vorbereiten` → Laufordner `netz_sslp\nacht\<zeit>_BNC` (unten `<B>`). Kopiert Punkte, Q1, Cache und die U-B-Modelle
   aus dem T-Lauf; U-B je Faltung muss `{0: U-B05, 1: U-B20, 2: U-B05}` sein (sonst anhalten).
2. `$G punkte <B> --prozesse 56` (etwa 5 min: 231 Master-MIPs, rund 58.000 Rekurs-MILPs): B&C-Punkte R, K, M je Zustand, Master-MIPs je (Instanz, Runde),
   exakte Werte in den Cache. **Prüfungen** (in `<B>\punkte_bnc.json`): kein Abbruch „θ̂_s(q) > Q_s(q)“ (prüft das
   Programm selbst); jedes Master-MIP hat mindestens eine Lösung (`loesungen` ≥ 1 in `je_runde`); jeder Punkttyp hat
   einen Anteil gültiger Punkte > 0.
3. `$G runden <B> --torch-python $TP --prozesse 56 --threads 16` (etwa 30–40 min): 6 Runden, 3 Trainings (Faltungen) je
   Runde, Nachschärfen 913 je Training und Runde wie im T-Lauf.
4. `$G bewerten <B> --torch-python $TP --prozesse 56` (etwa 5 min).
5. `$G bericht <B>` → `<B>\ERGEBNIS.md`, `<B>\vorfilter.json`, `<B>\online\befehl.txt`.

**Vorfilter (vorab, Plan Abschnitt 4):** U-B+RKM geht online, wenn ihr Leitmaß (spät) höchstens 10 % hinter U-B liegt
(relativ ≥ −10 %). Das Programm entscheidet und schreibt die Arme in `befehl.txt`; fällt der Vorfilter, läuft O mit 4
Armen. Ergebnis in `STAND_BNC.md` mit den Zahlen.

## Block 2: O online gen12 (Zeitmessung, allein, etwa 2,5–3 h)

Selbstkorrektur nur in `netz_sslp/netz13_online.py` (Mischform), `reihung/wirt.py` (nur der Haken `iteration`) und im
Abschnitt „Start“ von `gesamtzeit/lauf.py`.
1. Den Befehl aus `<B>\online\befehl.txt` mit `.venv-g10\Scripts\python.exe` statt `python` im eigenen Fenster starten.
   Arme: Netz 2, U-B, U-B+RKM (nur nach Vorfilter), Mischform U-B → Netz 2 (Arm `…_szen_U-B-N2`, Umschaltung bei
   LB-Anstieg je Phase < 1 %), RLS veröffentlicht (Arm `cl`, C&L-Frühabbruch, B&C an seinem Ende). Alle 60 (48) Jobs
   laufen zugleich, instanzweise verschränkt.
2. **Prüfungen:** alle Rückgaben 0 (`meta.json`, `rueckgaben`); `cuts.npz` in jedem Arm-/Instanzordner; je Instanz der
   Mischform in `vorschlag.json` ein Eintrag `umgeschaltet` (Phase, Wirtsuhr) oder `null` (nie unter 1 % gefallen, dann
   in `STAND_BNC.md` vermerken, kein Fehler).

`cuts.npz` bleiben stehen (für Block 3).

## Block 3: Dichte Stände (Zeitmessung, allein, etwa 1,5 h)

Selbstkorrektur nur in `gesamtzeit/switch_staende.py`. Beide Läufe zugleich starten (zusammen 60 Prozesse), je im eigenen
Fenster. `<O>` = `gesamtzeit\laeufe\<zeit>_bnc_O`, Arme aus `<O>\meta.json`; `<NLRB>` = die NLrb-Arme daraus (alle
außer `cl`), kommagetrennt.
1. Neue Arme und RLS:
   ```powershell
   .venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle <O> --arme <alle Arme aus O> --ziele 0.05,0.1,0.15,0.25,0.35,0.5,paper --t-ref-arme <NLRB> --diagnose L0.75,L1 --diagnose-arme <NLRB> --diagnose-limit 1800 --pool 50 --label bnc_S
   ```
2. Lbb auf dem alten O-Lauf (`cuts.npz` liegen dort):
   ```powershell
   .venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle gesamtzeit\laeufe\20261216-030156_nacht_O --arme lg --ziele 0.05,0.1,0.15,0.25,0.35,0.5,paper --pool 10 --label bnc_S_lg
   ```
3. **Prüfungen:** alle Rückgaben 0; je Lauf `ERGEBNIS.md` geschrieben; „B&C-Optimum gegen z*“ dort ≤ 1e-6.

Was die Stände bedeuten (Kopf von `switch_staende.py`): KP-Menge und Paper-Regel (C&L: Anstieg über 5 Phasen < 1 % des
Gesamtanstiegs seit der LP-Schranke) als Wechselregeln. B&C-Limit je Stand min(3600, T_cap − Wirtszeit + 60) s mit
gemeinsamem T_cap je Instanz = größte Gesamtzeit bei KP 0,5 % unter den NLrb-Armen (Lbb und RLS: eigenes T_ref).
Diagnose-Stände L0,75 und L1 mit festem Limit 1.800 s nur für die NLrb-Arme. Stände, die der O-Lauf nach der
Leiterregel übersprungen hat, werden neu gerechnet.

## Block 4: Regel und Bericht

1. `$G regel <O> gesamtzeit\laeufe\<zeit>_bnc_S gesamtzeit\laeufe\<zeit>_bnc_S_lg` → `<O>\REGEL_BNC.md`,
   `<O>\regel_bnc.json`.
2. `netz_sslp\nacht\BERICHT_BNC.md`, nur berichten, nicht neu rechnen:
   - Vorfilter (Block 1) mit den Maßen, auch Höhe an den M-Punkten;
   - Regel je neuem Arm (U-B+RKM, Mischform): „trägt / offen (zensiert) / trägt nicht“ mit beste Regel, Verhältnis,
     Anzahl schneller, streng und günstig; die Regelwahl im Nachhinein ausweisen;
   - Diagnose: B&C-Zeit bei gleicher Lücke (L0,75, L1) gegen U-B und Netz 2;
   - beschreibend: Paper-Regel je Arm, RLS veröffentlicht (Gesamtzeit am Ende), Lbb (alter O-Lauf, andere Last),
     Umschaltpunkte der Mischform;
   - Folgerung nach Plan: Trägt ein Arm, folgt die Bestätigung auf frischen Instanzen in einem eigenen Lauf.

## Push

Wie beim Nachtlauf (Nutzerentscheid 15.12.2026): Die WS08 pusht nach jedem Block selbst, ohne Rückfrage: erst
`git pull --no-rebase --no-edit`, dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern
anhalten und melden.
