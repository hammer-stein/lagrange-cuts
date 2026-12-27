# Auftrag für Claude auf der WS08: FMCND Paket C (Potenzialprobe + Training → S3 → S4 → Hauptlauf)

Stand 24.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Erst beginnen, wenn der Nutzer den Start
freigibt.** Danach läuft alles **automatisch durch** (Nutzerentscheid 24.12.): Potenzialprobe und Training parallel,
dann S3, S4 und der Hauptlauf auf P und T **ohne Halt**, solange kein Tor hält. **Der Orakel-Wechsel wird nicht
gerechnet**; der Hauptlauf hinterlässt alles, damit er später anschließt (`fmcnd.paket_c orakel`, nur auf Wort des
Nutzers). Die Potenzialprobe (NLrb mit dem Orakel-λ\* statt Netz) ist Teil des Auftrags.

## Zweigeteilt ab 26.12.2026 (Nutzerentscheid; geht allem Folgenden vor)

Paket C läuft ab jetzt immer in zwei Teilen. `gesamt` gibt es nicht mehr.

**Fassung 27.12.2026 (geht vor):** Probe auf 6 Instanzen, je Instanz als Kette RLS\* → Orakel (bis 2× RLS\*-Zeit) → Orakel-Wechsel (bis 3× Bestzeit des anderen Arms, 4 Stände gleichzeitig), 8 Orakel-Prozesse; die Lerndaten laufen nebenbei und werden am Ende der Probe angehalten (Teil 2 setzt fort). Einzelheiten und Start: `BDD3/AUFTRAG_TEIL1_ALLE.md`. Der folgende Absatz beschreibt die Fassung vom 26.12.

**Start ab 26.12.2026:** Teil 1 läuft für alle vier Probleme nacheinander über `BDD3/AUFTRAG_TEIL1_ALLE.md` (Skript `BDD3/teil1_alle.ps1`); der Befehl unten ist nur der Einzelbefehl.

- **Teil 1** (`fmcnd.paket_c teil1 $S --parallel $P`): Lerndatenaufnahme (EF/y\*, Lernpfade, Packen; kein Netztraining)
  parallel zur Potenzialprobe auf 12 E-Instanzen (je Netz 3: die 6 der ersten Probe und r04.3, r04.9, r05.5, r05.9, r07.1, r08.9). Die Probe wird mit der Paper-Regel **und** dem Orakel-Wechsel ausgewertet
  (`potenzial.json`, `potenzial_orakel.json`). Ein Lernpfad ohne Zustände wird mit `leer.json` vermerkt und
  übersprungen, statt die Kette anzuhalten (Prüfinstanzen dürfen nicht leer sein). Ergebnis `teil1.json` und die
  Zeile `URTEIL TEIL1 fertig: …` → **Halt**, Bericht an den Nutzer (je Instanz beide Zeiten beider Arme, beste
  Stände, leere Lernpfade). Es gibt kein Tor: Der Nutzer entscheidet über Teil 2 und gegebenenfalls Anpassungen.
- **Teil 2** (`fmcnd.paket_c teil2 $S --torch-python $Torch --parallel $P`, **nur auf Wort des Nutzers**): Netztraining
  Saat 1–3 auf den Lerndaten aus Teil 1, dann S3 → S4 → Hauptlauf wie unten beschrieben (die Tore von S3 und S4
  gelten weiter). Läuft nur, wenn `teil1.json` vorliegt.

Wo unten `gesamt` steht, gilt: Teil 1 = alles bis einschließlich Packen und Potenzialprobe, Teil 2 = der Rest. Das
alte Tor „Potenzial halt vor dem Training“ entfällt.

**Laufende Suite `ergebnisse\20261225-013918_paket_c`:** Die Probe (6 Instanzen) ist fertig; `teil1` schreibt nur `teil1.json` (siehe `BDD3/AUFTRAG_TEIL1_ALLE.md`, Block 0: das laufende `teil1` vom 27.12. vorher mit dem Prozessbaum anhalten).

## Grundlagen

- **Bestanden:** Paket A (`ergebnisse\20261222-010548_paket_a`: EF 50/50, **K\* = K3**, Gate G-FMCND, Tab. 2 BDD3
  15/15) und Paket B (`ergebnisse\20261223-042632_paket_b_s2`: **RLS\* = R2**, K = 20, δ = 0,5, α = 1, Frühabbruch).
- **Eingefroren** (nicht ändern): NLrb Bauform C (U-B, `szen0`, Saaten 1–3, Trainingsregeln der gemeinsamen Kette
  `..\SSLP\netz_sslp\kette.py`), Paper-Regel, β = 0,05, Merkmale `fmcnd\merkmale.py`, Wirt `fmcnd\rls_wirt.py`
  (Zulässigkeits-Cuts in Wurzel und Baum), BDD3 `fmcnd\algorithmus.py`.
- **Code:** Pipeline `fmcnd\paket_c.py` auf dem gemeinsamen Treiber `..\SSLP\netz_sslp\paket_c.py` (verallgemeinerter
  SMRCSP-Treiber), Training `fmcnd\training.py`. Die Lernpfade rechnen mit K und δ von RLS\* (wie NLrb online).
- **Mengen** (vorab fest, `fmcnd\paket.py`): L = r04–r09 c0.4/c0.6 s32 (60, Lernen; Prüfmenge die sechs `.9-c0.6`),
  E = r04/r05/r07/r08 c0.2 s16 (20, Probe und Freigabe), P = r04–r09 c0 s16 (30, Paper), T = r04–r09 c0.8 s16
  (30, frisch). P und T nur im Hauptlauf.

**Kurzform** (alle Befehle aus `BDD3\FMCND`, vorher in jedem neuen Fenster):
```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Torch = "..\SSLP\.venv-torch\Scripts\python.exe"
$env:GRB_LICENSE_FILE = "C:\Users\ufvsr\Documents\gurobi.lic"
$env:PYTHONUTF8 = "1"
```

**Dauer:** etwa 2–4 Tage, grob geschätzt. EF auf L bis 2 h je Instanz (60 Aufträge). Lernpfade je 3600 s Wirtsuhr,
höchstens 12 h Wand (60 Aufträge). Training etwa 3–6 h. S3 bis 2 h. S4 etwa 15 min. Hauptlauf 300 Aufträge zu je höchstens 10 h. Die Wurzel läuft dort bis zum eigenen Ende, danach folgt der B&C am Paper-Stand. Bei
`--parallel 48` sind das etwa 7 Wellen. Die Potenzialprobe (12 Aufträge, bis 2 h Wirtsuhr) läuft gleich zu Beginn
neben der Lerndatenaufnahme und ist lange vor dem Netztraining fertig. Neben diesem Lauf läuft nichts anderes
(Zeitmessung in Probe, S3 und Hauptlauf).

## Nichts löschen

Keine Dateien löschen, insbesondere nie `cuts.npz`, `zustaende.npz`, `orakel_cache.jsonl`, `staende.json` oder
Trainingsordner. Ein abgebrochener Schritt wird durch erneuten Start desselben Befehls fortgesetzt (fertige EF, Pfade,
y\*, Trainingsrunden und Aufträge werden übersprungen), nicht durch Löschen.

## Selbst entscheiden, Selbstkorrektur, Anhalten

**Erlaubt:** einen Schritt nach Absturz oder Neustart erneut starten; `--parallel` senken, wenn der Speicher knapp
wird (Vermerk in `$S\PROTOKOLL.md`).

**Selbstkorrektur:** nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren), nur in
`fmcnd\paket_c.py`, `fmcnd\training.py` und `..\SSLP\netz_sslp\paket_c.py` (Anpassungen der Online-Suche nur nach
Block 3), je mit `& $G -m pytest -q tests` (FMCND) und `..\SSLP` grün und Eintrag in `PROTOKOLL.md`; höchstens 3
Korrekturen je Stufe.

**Nicht erlaubt** (sonst Halt mit Bericht): Wirt, Merkmale, Bauform, Trainings- oder Wechselregeln, Schwellen, Mengen,
Zeitgrenzen, Probe-Instanzen ändern; auf P oder T anders rechnen als über `paket_c gesamt`/`kette` nach der Freigabe;
den Orakel-Schritt (`paket_c orakel`) starten; Ziele nachträglich anpassen. Ausnahme: Online-Suche im Rückfall (Block 3).

**Anhalten und melden** bei jedem `URTEIL … halt` (Ausnahme: das erste `URTEIL S3 halt` führt in Block 3), bei
unverträglichen Schranken zwischen Armen oder wenn eine nicht erlaubte Änderung nötig wäre.

## Block 0: Stand prüfen (etwa 20 min)

1. Nichts anderes läuft: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. `git pull`, dann `& $G -m fmcnd.holen` und `& $G -m fmcnd.paket bestand` → `URTEIL S0-bestand: ok`.
3. `& $G -m pytest -q tests` (FMCND, darunter `tests\test_paket_c.py`: Stände, B&C aus dem Cut-Protokoll mit
   LP-Prüfung, Orakel-Schritt, Schranken um das EF-Optimum) und in `..\SSLP` `& $G -m pytest -q` → alle grün.
4. `& $Torch -c "import torch, numpy"`.
5. Parallelzahl wie in Paket A aus der Speichermessung (`& $G -m fmcnd.paket speicher --frei-gb <frei>` →
   `URTEIL S0: ok parallel=<P>`), höchstens 48 (Kerne für die Orakel-Pools der Probe). `$P` in `PROTOKOLL.md`.

## Block 1: alles in einem Befehl

```powershell
& $G -m fmcnd.paket_c anlegen --paket-a ergebnisse\20261222-010548_paket_a --paket-b ergebnisse\20261223-042632_paket_b_s2
# $S auf den ausgegebenen Ordner setzen (ergebnisse\<zeit>_paket_c)
& $G -m fmcnd.paket_c teil1 $S --parallel $P
# Halt und Bericht; erst auf Wort des Nutzers:
& $G -m fmcnd.paket_c teil2 $S --torch-python $Torch --parallel $P
```
Fortsetzbar: derselbe `gesamt`-Befehl überspringt Fertiges. Ablauf und Urteile:

1. **Gleichzeitig zu Beginn:**
   - **Potenzialprobe** auf 6 vorab festgelegten E-Instanzen (r04.5, r05.3, r07.5, r07.7, r08.3, r08.7, alle
     c0.2-s16; R2 hat sie in S2 alle gelöst, 300–3.800 s). Arme: RLS\* und NLrb **mit Orakel** (λ\* gestört mit
     σ 0,1, Orakelzeit nicht auf der Wirtsuhr, 4 Orakel-Prozesse je Auftrag), Paper-Regel, 2 h, Ziel 1 %. Aufträge in
     `$S\S3_E` (die RLS\*-Aufträge zählen in S3 mit). Ergebnis `$S\potenzial.json`,
     `URTEIL Potenzial frei|halt faktor=… siege=…/6`.
   - **Training:** EF-Referenzen auf L (2 h, y\*), Lernpfade (NLrb mit Orakel σ 0,1, K = 20, δ = 0,5 wie RLS\*,
     3600 s Wirtsuhr), y\* mit exaktem Rekurs, Packen, Zwilling, Netze Saaten 1–3 mit T1/T2/T3/T7 →
     `$S\modelle.json`.
2. **Tor vor dem Netztraining** (nach dem Packen): Die Kette wartet auf die Probe. Regel (vorab): SGM(Orakel)/SGM(RLS\*)
   ≤ 0,90 und Schranken verträglich. Sonst **Halt**: `URTEIL GESAMT halt` mit „Potenzial … HALT vor dem Training“.
   Bericht an den Nutzer mit `potenzial.json` (Zeiten je Instanz, Abbruchgrund, Orakel-Wandzeit).
3. **S3 Freigabe auf E:** 20 E-Instanzen × {RLS\*, NLrb Saat 1}, Paper-Regel (Wurzel stoppt am Paper-Stand bzw. am
   C&L-Frühabbruch), 2 h, Ziel 1 %. Regel (vorab): SGM(NLrb)/SGM(RLS\*) ≤ 0,90 **und** NLrb auf ≥ 12/20 schneller
   **und** Schranken verträglich (größte LB ≤ kleinste exakt bewertete UB der gelösten Arme). `URTEIL S3 frei` →
   weiter; `URTEIL S3 halt` → Bericht in `PROTOKOLL.md`, Treiber endet mit `URTEIL GESAMT halt` → **Block 3**.
4. **S4:** schreibt `$S\HAUPTLAUF_KONFIG.json` (P und T mit Fingerabdruck, Modelle mit SHA-256, alle Aufträge
   vollständig, Code- und Kern-Hashes, git), rechnet alle 5 Arme auf der ersten E-Instanz im Hauptlauf-Modus (600 s),
   prüft Baumstand, Netzvorschläge und gespeicherte Stände, setzt `hauptlauf.sha256` → `URTEIL S4 bereit …`.
5. **Hauptlauf** (direkt danach): 60 Instanzen (P und T) × {BDD3 K3, RLS\*, NLrb Saaten 1–3}, 10 h je Auftrag, nur
   **Paper-Regel**. RLS\* und NLrb: Wurzel bis zum eigenen Ende (RLS\* ohne Frühabbruch, NLrb ohne Paper-Stopp), der
   Paper-Stand wird mit derselben Regel nachträglich bestimmt und nur dort ein B&C gerechnet. BDD3: eigener Ablauf
   (Wurzel bis 5 h, eigener Baum). Je Auftrag bleiben `cuts.npz` und `wurzel.json` (bzw. `staende.json` bei BDD3)
   liegen. Ergebnis `$S\bericht.json` (je Menge P und T: jede Saat gegen RLS\* und gegen BDD3; maßgeblich die
   langsamste Saat) → `URTEIL Hauptlauf ausgewertet …` → **Halt**, Bericht an den Nutzer.

## Korrektur 25.12.2026: Orakel der Potenzialprobe (Nutzerauftrag „korrigieren“, Befund `PROBLEM_POTENZIAL.md`)

Ursache: Auf FMCND liegt der Anker oft außerhalb der konvexen Hülle der zulässigen Entwürfe. Das Lagrange-Dual ist
dann unbeschränkt, und die λ\*-Suche mit α = 10·‖c‖₁ endet mit π0 → 0 (kein λ\*) oder mit λ\* bis 1e11. Das erklärt
die Antworten ohne π, die LB weit unter RLS\* und den Absturz (Start der nächsten Suche am riesigen λ\*, NaN/Inf).
Korrektur in `..\SSLP\reihung\orakel_r.py`, nur im Orakel-Arm (`paket_c.einzel`, `ersatz=True`):
- Ein λ\* jenseits der u-Kappe (max|slog(λ\*·sk)| > 8) zählt nicht. Das Orakel sucht dann im Restbudget noch einmal
  mit α = 1 (Normierung von RLS\*).
- Ein Gurobi-Fehler in einer Suche zählt wie „kein λ\*“ (Grund `fehler: …`), statt den Auftrag abstürzen zu lassen.
- Pool-Fehler kommen jetzt mit Rückverfolgung an. `vorschlaege` in `ergebnis.json` zählt die gelieferten λ'
  (vorher immer 0).
Lernpfade (`nlrb_daten`, ohne Ersatz) und SSLP bleiben bitgleich. Laufende und fertige Lernpfade bleiben gültig.

Vorgehen in der laufenden Suite `ergebnisse\20261225-013918_paket_c`:
1. `gesamt` mit dem ganzen Prozessbaum beenden (Fenster von `fluss.ps1` und alle python.exe dieser Suite).
2. Die alten Orakel-Aufträge **verschieben, nicht löschen**: `S3_E\<instanz>__orakel` (alle 6) nach
   `S3_E_orakel_alt\` in derselben Suite. RLS\*-Aufträge bleiben liegen.
3. `git pull --ff-only`, `pytest -q tests` (FMCND).
4. `fluss.ps1` neu starten. Fertige EF, Lernpfade und RLS\*-Aufträge werden übersprungen, unterbrochene Lernpfade
   antworten aus ihrem `orakel_cache.jsonl`. Die 6 Orakel-Aufträge rechnen neu.
5. Im PROTOKOLL vermerken: Uhrzeit von Abbruch und Neustart, Commit, verschobene Ordner.

## Orakel-Wechsel der Potenzialprobe (Nutzerauftrag 26.12.2026)

Anlass: `URTEIL Potenzial halt faktor=1.957` in `ergebnisse\20261225-013918_paket_c`. NLrb mit Orakel erreicht die
Paper-Schranke von RLS\* auf 4/6 Instanzen 2–5× schneller, läuft nach der Paper-Regel aber weit in den teuren
Nachlauf. Die neue Stufe rechnet B&C an allen gespeicherten Ständen beider Probe-Arme (RLS\* und Orakel) und nimmt je
Arm die beste gelöste Gesamtzeit. Das ist dieselbe Regel wie beim Orakel-Wechsel nach dem Hauptlauf. Die Stände
werden jetzt absteigend abgearbeitet; das ändert kein Ergebnis, spart aber viel Rechenzeit.

1. `git pull --ff-only`, `pytest -q tests` (FMCND).
2. In `BDD3\FMCND`:
   `..\SSLP\.venv-g10\Scripts\python.exe -m fmcnd.paket_c potenzial_orakel ergebnisse\20261225-013918_paket_c --parallel 12`
   (12 Aufträge, je einer pro Prozess; braucht die `cuts.npz` der 12 Aufträge in `S3_E`, die alten Ordner in
   `S3_E_orakel_alt` bleiben unberührt). Dauer grob 1–6 h.
3. Ergebnis `potenzial_orakel.json` und die Zeile `URTEIL Potenzial-Orakel …`. Im PROTOKOLL je Instanz eintragen:
   beste Zeit und Stand je Arm, dazu der Faktor neben dem Paper-Faktor 1,957. Commit und Push von PROTOKOLL,
   `potenzial_orakel.json` und je Auftrag `orakel.json` (keine `cuts.npz`, keine `baum_*.log`).
4. Danach **Halt** und Bericht an den Nutzer. Kein Neustart von `gesamt`: Die beiden leeren Lernpfade (r05.7, r08.7
   c0.4-s32) sind noch offen und werden getrennt entschieden.

## Block 3 (nur nach dem ersten `URTEIL S3 halt`): Rückfall im kleinen Rahmen, dann S3 automatisch erneut

Wie bei SMRCSP (Nutzerentscheid 23.12.): Kommst du zu der begründeten Vermutung, dass eine vorbereitete Anpassung das
Problem behebt, startest du S3 mit ihr **selbst** erneut; gibt S3 dann frei, läuft die Kette weiter (S4, Hauptlauf).

1. **Ursache eingrenzen** (`$S\s3.json`, `potenzial.json`, `S3_E\*\stdout.log`, `wurzel.json`): Wo verliert NLrb gegen
   RLS\* (Wurzelzeit, B&C-Zeit, Zahl der Runden, Anteil der Suchen mit ‖λ'‖₁ = 0)? Wie weit liegt Saat 1 hinter dem
   Orakel der Probe? Befund in `PROTOKOLL.md`. Die Weiche `ersatz` greift nur bei exakt 0; ist das auf E selten, ist sie
   kein Kandidat.
2. **Probe** (≤ 2 h): `& $G -m fmcnd.paket_c probe $S --variante ersatz --parallel 4` (4 E-Instanzen mit dem
   schlechtesten Verhältnis aus S3) → `$S\probe_ersatz.json`.
3. **Weitere Anpassungen** nur unter den Bedingungen von SMRCSP Block 4 (nur Online-Suche, Kern-Schlüsselwort mit
   Standard aus und bitgleich, Eintrag in `netz_sslp.paket_c.VARIANTEN`, Begründung), höchstens 3.
4. **Entscheid:** Nur mit **einer** Variante, deren Probe die Lücke klar schließt, ohne Rückfrage:
   `& $G -m fmcnd.paket_c kette $S --variante <name> --parallel $P` (S3 mit Variante → bei `frei` S4 und Hauptlauf).
   **Höchstens ein** erneutes S3. Sonst **Halt** mit Bericht. P und T bleiben unberührt, bis S3 freigibt.

**Orakel-Wechsel (nicht Teil dieses Auftrags):** `& $G -m fmcnd.paket_c orakel $S --parallel $P` rechnet ab den
gespeicherten Ständen von RLS\* und NLrb die B&C an allen übrigen Phasenenden, Kappe = Paper-Gesamtzeit
(`bericht_orakel.json`). Start nur auf Wort des Nutzers.

## Commit und Push

Nach jedem Urteil (nur kleine Dateien): `PROTOKOLL.md`, `eingaben.json`, `potenzial.json`, `s3*.json`,
`probe_*.json`, `modelle.json`, `HAUPTLAUF_KONFIG.json`, `hauptlauf.sha256`, `bericht.json`,
`S3_training\L_daten\packen.json`, je Auftrag `ergebnis.json` und `wurzel.json`, die Modelle (`*.npz` aus
`modelle.json`). `cuts.npz` bleibt auf der WS08 (nie löschen: Grundlage des Orakel-Schritts). Nachricht:
`FMCND Paket C: <Stufe> <Urteil>`.

## Mit dem Mac geprüft (24.12.2026)

Siehe `README.md`, Abschnitt „Paket C“: Tests und Rauchtest der ganzen Pipeline (`FMCND_RAUCH=1`).
