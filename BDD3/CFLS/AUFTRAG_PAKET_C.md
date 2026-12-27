# Auftrag für Claude auf der WS08: CFL-S Paket C (Potenzialprobe + Training → S3 → S4 → Hauptlauf)

Stand 25.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Erst beginnen, wenn der Nutzer den Start
freigibt.** Danach läuft alles **automatisch durch** wie bei FMCND (Nutzerentscheid 24.12.): Potenzialprobe und
Training parallel, dann S3, S4 und der Hauptlauf auf P und T **ohne Halt**, solange kein Tor hält. **Der
Orakel-Wechsel wird nicht gerechnet**; der Hauptlauf hinterlässt alles, damit er später anschließt
(`cfls.paket_c orakel`, nur auf Wort des Nutzers).

## Zweigeteilt ab 26.12.2026 (Nutzerentscheid; geht allem Folgenden vor)

Paket C läuft ab jetzt immer in zwei Teilen. `gesamt` gibt es nicht mehr.

**Fassung 27.12.2026 (geht vor):** Probe auf 6 Instanzen, je Instanz als Kette RLS\* → Orakel (bis 2× RLS\*-Zeit) → Orakel-Wechsel (bis 3× Bestzeit des anderen Arms, 4 Stände gleichzeitig), 8 Orakel-Prozesse; die Lerndaten laufen nebenbei und werden am Ende der Probe angehalten (Teil 2 setzt fort). Einzelheiten und Start: `BDD3/AUFTRAG_TEIL1_ALLE.md`. Der folgende Absatz beschreibt die Fassung vom 26.12.

**Start ab 26.12.2026:** Teil 1 läuft für alle vier Probleme nacheinander über `BDD3/AUFTRAG_TEIL1_ALLE.md` (Skript `BDD3/teil1_alle.ps1`); der Befehl unten ist nur der Einzelbefehl.

- **Teil 1** (`cfls.paket_c teil1 $S --parallel $P`): Lerndatenaufnahme (EF/y\*, Lernpfade, Packen; kein Netztraining)
  parallel zur Potenzialprobe auf 12 E-Instanzen (alle der Gruppen 101–124, die Gruppe 131–134 bleibt wegen der Orakelkosten draußen). Die Probe wird mit der Paper-Regel **und** dem Orakel-Wechsel ausgewertet
  (`potenzial.json`, `potenzial_orakel.json`). Ein Lernpfad ohne Zustände wird mit `leer.json` vermerkt und
  übersprungen, statt die Kette anzuhalten (Prüfinstanzen dürfen nicht leer sein). Ergebnis `teil1.json` und die
  Zeile `URTEIL TEIL1 fertig: …` → **Halt**, Bericht an den Nutzer (je Instanz beide Zeiten beider Arme, beste
  Stände, leere Lernpfade). Es gibt kein Tor: Der Nutzer entscheidet über Teil 2 und gegebenenfalls Anpassungen.
- **Teil 2** (`cfls.paket_c teil2 $S --torch-python $Torch --parallel $P`, **nur auf Wort des Nutzers**): Netztraining
  Saat 1–3 auf den Lerndaten aus Teil 1, dann S3 → S4 → Hauptlauf wie unten beschrieben (die Tore von S3 und S4
  gelten weiter). Läuft nur, wenn `teil1.json` vorliegt.

Wo unten `gesamt` steht, gilt: Teil 1 = alles bis einschließlich Packen und Potenzialprobe, Teil 2 = der Rest. Das
alte Tor „Potenzial halt vor dem Training“ entfällt.

## Grundlagen

- **Bestanden:** Paket A (`ergebnisse\20261221-211927_paket_a`, `ergebnisse\20261222-112244_s1b_cfls`: **K\* = K3**,
  `bdd3_extensions`, δ₀ = 0,001; Tab. 2 mit BDD3 K3 15/16; Gurobi 10.0.3) und Paket B
  (`ergebnisse\20261223-002712_paket_b_s2`: **RLS\* = R2**, K = 20, δ = 0,5, α = 1, Frühabbruch).
- **Eingefroren** (nicht ändern): NLrb Bauform C (U-B, `szen0`, Saaten 1–3, Trainingsregeln der gemeinsamen Kette
  `..\SSLP\netz_sslp\kette.py`), Paper-Regel, β = 0,05, Merkmale `cfls\merkmale.py`, Wirt `cfls\wirt.py`, BDD3
  (`..\PROX\bdd3_cfls`, Konfiguration K3 aus `cfls\auftrag.py`).
- **NLrb und Lernpfade mit K und δ von RLS\*** (K = 20, δ = 0,5 über `kette.erfassen(konfig=…)`). Vorher lernten die
  Netze auf Pfaden mit K = 10 und liefen online mit K = 10 gegen RLS\* mit K = 20.
- **Code:** Pipeline `cfls\paket_c.py` auf dem gemeinsamen Treiber `..\SSLP\netz_sslp\paket_c.py`, y\* aus
  `cfls\training.py` (Bodur-Orakel bzw. EF 1 h mit Transport-Gegenprobe). S3, S4, Hauptlauf und Orakel-Wechsel aus
  `cfls\stufen.py`/`cfls\wechsel.py` sind entfernt; `cfls.stufen` führt nur noch S0 und S2.
- **Mengen** (vorab fest, Plan §8.1): L = Block 2 (`cap…-b2`, 16, Lernen; Prüfmenge cap101/111/121/131-b2), E = Block 3
  (`-b3`, 16, Probe und Freigabe), P = Block 1 (16, Paper), T = Block 4 (`-b4`, 16, frisch). P und T nur im Hauptlauf.
- **Zeitgrenzen:** Probe und S3 7200 s wie S2, Hauptlauf 10 h wie Tab. 2, Ziel 1 %.

**Kurzform** (alle Befehle aus `BDD3\CFLS`, vorher in jedem neuen Fenster):
```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Torch = "..\SSLP\.venv-torch\Scripts\python.exe"
$env:GRB_LICENSE_FILE = "C:\Users\ufvsr\Documents\gurobi.lic"
$env:PYTHONUTF8 = "1"
```

**Dauer:** etwa 3–4 Tage, grob geschätzt. y\* auf L aus dem Bodur-Orakel (sonst EF bis 1 h). Lernpfade je 3600 s
Wirtsuhr, höchstens 12 h Wand (16 Aufträge). Training etwa 3–6 h. S3 bis 2 h (32 Aufträge). S4 etwa 20 min. Hauptlauf
160 Aufträge (32 Instanzen × {BDD3 K3, RLS\*, NLrb Saaten 1–3}) zu je höchstens 10 h; bei `--parallel 32` sind das
5 Wellen, also bis zu 50 h. Die Potenzialprobe (12 Aufträge, bis 2 h Wirtsuhr) läuft gleich zu Beginn neben der
Lerndatenaufnahme. Neben diesem Lauf läuft nichts anderes (Zeitmessung in Probe, S3 und Hauptlauf).

## Nichts löschen

Keine Dateien löschen, insbesondere nie `cuts.npz`, `zustaende.npz`, `orakel_cache.jsonl`, `staende.json` oder
Trainingsordner. Ein abgebrochener Schritt wird durch erneuten Start desselben Befehls fortgesetzt (fertige Pfade,
y\*, Trainingsrunden und Aufträge werden übersprungen), nicht durch Löschen.

## Selbst entscheiden, Selbstkorrektur, Anhalten

**Erlaubt:** einen Schritt nach Absturz oder Neustart erneut starten; `--parallel` senken, wenn der Speicher knapp
wird (Vermerk in `$S\PROTOKOLL.md`).

**Selbstkorrektur:** nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren), nur in
`cfls\paket_c.py`, `cfls\training.py` und `..\SSLP\netz_sslp\paket_c.py` (Anpassungen der Online-Suche nur nach
Block 3), je mit `& $G -m pytest -q tests` (CFL-S) und `..\SSLP` grün und Eintrag in `PROTOKOLL.md`; höchstens 3
Korrekturen je Stufe.

**Nicht erlaubt** (sonst Halt mit Bericht): Wirt, Merkmale, Bauform, Trainings- oder Wechselregeln, Schwellen, Mengen,
Zeitgrenzen, Probe-Instanzen ändern; auf P oder T anders rechnen als über `paket_c gesamt`/`kette` nach der Freigabe;
den Orakel-Schritt (`paket_c orakel`) starten; Ziele nachträglich anpassen. Ausnahme: Online-Suche im Rückfall (Block 3).

**Anhalten und melden** bei jedem `URTEIL … halt` (Ausnahme: das erste `URTEIL S3 halt` führt in Block 3), bei
unverträglichen Schranken zwischen Armen oder wenn eine nicht erlaubte Änderung nötig wäre.

## Block 0: Stand prüfen (etwa 15 min)

1. Nichts anderes läuft: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. `git pull`, dann `& $G -m pytest -q tests` (CFL-S, darunter `tests\test_paket_c.py`: Stände, B&C aus dem
   Cut-Protokoll mit LP-Prüfung, Orakel-Schritt, Schranken um das EF-Optimum, BDD3-Arm) und in `..\SSLP`
   `& $G -m pytest -q` → alle grün.
3. `& $Torch -c "import torch, numpy"`.
4. Parallelzahl `$P = 32` (S1a lief mit 48 unter hoher Last, S2 mit 16; BDD3 hat je Auftrag ein Speicherlimit von
   8 GB). Bei Speicherknappheit senken. In `PROTOKOLL.md` vermerken.

## Block 1: alles in einem Befehl

```powershell
& $G -m cfls.paket_c anlegen --paket-b ergebnisse\20261223-002712_paket_b_s2
# $S auf den ausgegebenen Ordner setzen (ergebnisse\<zeit>_paket_c)
& $G -m cfls.paket_c teil1 $S --parallel $P
# Halt und Bericht; erst auf Wort des Nutzers:
& $G -m cfls.paket_c teil2 $S --torch-python $Torch --parallel $P
```
`anlegen` liest RLS\* (K, δ) aus `s2.json` nach `eingaben.json`. Fortsetzbar: derselbe `gesamt`-Befehl überspringt
Fertiges. Ablauf und Urteile:

1. **Gleichzeitig zu Beginn:**
   - **Potenzialprobe** auf 6 vorab festgelegten E-Instanzen (cap101, cap104, cap111, cap121, cap122, cap123, alle
     `-b3`; R2 hat sie in S2 gelöst, leicht bis schwer nach der Wandzeit; die Gruppe 131–134 bleibt wegen der
     Orakelkosten der größten Instanzen draußen). Arme: RLS\* und NLrb **mit Orakel** (λ\* gestört mit σ 0,1,
     Orakelzeit nicht auf der Wirtsuhr, 4 Orakel-Prozesse je Auftrag), Paper-Regel, 2 h, Ziel 1 %. Aufträge in
     `$S\S3_E` (die RLS\*-Aufträge zählen in S3 mit). Ergebnis `$S\potenzial.json`,
     `URTEIL Potenzial frei|halt faktor=… siege=…/6`.
   - **Training:** y\* auf L, Lernpfade (NLrb mit Orakel σ 0,1, K = 20, δ = 0,5 wie RLS\*, 3600 s Wirtsuhr),
     Packen, Zwilling, Netze Saaten 1–3 → `$S\modelle.json`.
2. **Tor vor dem Netztraining** (nach dem Packen): Die Kette wartet auf die Probe. Regel (vorab): SGM(Orakel)/SGM(RLS\*)
   ≤ 0,90 und Schranken verträglich. Sonst **Halt**: `URTEIL GESAMT halt` mit „Potenzial … HALT vor dem Training“.
   Bericht an den Nutzer mit `potenzial.json`.
3. **S3 Freigabe auf E:** 16 E-Instanzen × {RLS\*, NLrb Saat 1}, Paper-Regel (Wurzel stoppt am Paper-Stand bzw. am
   C&L-Frühabbruch), 2 h, Ziel 1 %. Regel (vorab, Plan §8): SGM(NLrb)/SGM(RLS\*) ≤ 0,90 **und** NLrb auf ≥ 9/16
   schneller **und** Schranken verträglich (größte LB ≤ kleinste exakt bewertete UB der gelösten Arme).
   `URTEIL S3 frei` → weiter; `URTEIL S3 halt` → Bericht in `PROTOKOLL.md`, Treiber endet mit `URTEIL GESAMT halt` →
   **Block 3**.
4. **S4:** schreibt `$S\HAUPTLAUF_KONFIG.json` (P und T mit Fingerabdruck, Modelle mit SHA-256, alle Aufträge
   vollständig, Code- und Kern-Hashes, git), rechnet alle 5 Arme auf der ersten E-Instanz im Hauptlauf-Modus (600 s,
   Wurzel bis 300 s; BDD3 mit Rauch-Ressourcen), prüft Baumstand, Netzvorschläge und gespeicherte Stände, setzt
   `hauptlauf.sha256` → `URTEIL S4 bereit …`.
5. **Hauptlauf** (direkt danach): 32 Instanzen (P und T) × {BDD3 K3, RLS\*, NLrb Saaten 1–3}, 10 h je Auftrag, nur
   **Paper-Regel**. RLS\* und NLrb: Wurzel bis zum eigenen Ende (RLS\* ohne Frühabbruch, NLrb ohne Paper-Stopp), der
   Paper-Stand wird nachträglich bestimmt und nur dort ein B&C gerechnet. BDD3: eigener Ablauf mit den Paper-Ressourcen
   (`paper_full`). Je Auftrag bleiben `cuts.npz` und `wurzel.json` (bzw. der BDD3-Laufordner) liegen. Ergebnis
   `$S\bericht.json` (je Menge P und T: jede Saat gegen RLS\* und gegen BDD3; maßgeblich die langsamste Saat) →
   `URTEIL Hauptlauf ausgewertet …` → **Halt**, Bericht an den Nutzer.

## Block 3 (nur nach dem ersten `URTEIL S3 halt`): Rückfall im kleinen Rahmen, dann S3 automatisch erneut

Wie bei FMCND und SMRCSP (Nutzerentscheid 23.12.): Kommst du zu der begründeten Vermutung, dass eine vorbereitete
Anpassung das Problem behebt, startest du S3 mit ihr **selbst** erneut; gibt S3 dann frei, läuft die Kette weiter.

1. **Ursache eingrenzen** (`$S\s3.json`, `potenzial.json`, `S3_E\*\stdout.log`, `wurzel.json`): Wo verliert NLrb gegen
   RLS\* (Wurzelzeit, B&C-Zeit, Zahl der Runden, Anteil der Suchen mit ‖λ'‖₁ = 0)? Wie weit liegt Saat 1 hinter dem
   Orakel der Probe? Befund in `PROTOKOLL.md`. Die Weiche `ersatz` greift nur bei exakt 0; ist das auf E selten, ist sie
   kein Kandidat.
2. **Probe** (≤ 2 h): `& $G -m cfls.paket_c probe $S --variante ersatz --parallel 4` → `$S\probe_ersatz.json`.
3. **Weitere Anpassungen** nur unter den Bedingungen von SMRCSP Block 4 (nur Online-Suche, Kern-Schlüsselwort mit
   Standard aus und bitgleich, Eintrag in `netz_sslp.paket_c.VARIANTEN`, Begründung), höchstens 3.
4. **Entscheid:** Nur mit **einer** Variante, deren Probe die Lücke klar schließt, ohne Rückfrage:
   `& $G -m cfls.paket_c kette $S --variante <name> --parallel $P`. **Höchstens ein** erneutes S3. Sonst **Halt** mit
   Bericht. P und T bleiben unberührt, bis S3 freigibt.

**Orakel-Wechsel (nicht Teil dieses Auftrags):** `& $G -m cfls.paket_c orakel $S --parallel $P` rechnet ab den
gespeicherten Ständen von RLS\* und NLrb die B&C an allen übrigen Phasenenden (`bericht_orakel.json`). Start nur auf
Wort des Nutzers.

**Orakel-Wechsel der Potenzialprobe (nicht Teil dieses Auftrags):** `& $G -m cfls.paket_c potenzial_orakel $S --parallel $P`
rechnet B&C an allen gespeicherten Ständen beider Probe-Arme in `S3_E` (RLS\* und Orakel), nimmt je Arm die beste
gelöste Gesamtzeit und schreibt `potenzial_orakel.json` (Zeile `URTEIL Potenzial-Orakel …`). Nur Auswertung, kein
Tor; gleiche Regel wie in FMCND. Start nur auf Wort des Nutzers.

## Commit und Push

Nach jedem Urteil (nur kleine Dateien): `PROTOKOLL.md`, `eingaben.json`, `potenzial.json`, `s3*.json`,
`probe_*.json`, `modelle.json`, `HAUPTLAUF_KONFIG.json`, `hauptlauf.sha256`, `bericht.json`,
`S3_training\L_daten\packen.json`, je Auftrag `ergebnis.json`, `wurzel.json` und `bdd3.json`, die Modelle (`*.npz` aus
`modelle.json`). `cuts.npz` bleibt auf der WS08 (nie löschen). Nachricht: `CFL-S Paket C: <Stufe> <Urteil>`.

## Mit dem Mac geprüft (25.12.2026)

Siehe `README.md`, Abschnitt „Paket C“: Tests und Rauchtest der ganzen Pipeline (`CFLS_RAUCH=1`).
