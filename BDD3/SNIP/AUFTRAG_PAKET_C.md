# Auftrag für Claude auf der WS08: SNIP Paket C (Potenzialprobe + Training → S3 → S4 → Hauptlauf)

Stand 25.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Erst beginnen, wenn der Nutzer den Start
freigibt.** Danach läuft alles **automatisch durch** wie bei FMCND (Nutzerentscheid 24.12.): Potenzialprobe und
Training parallel, dann S3, S4 und der Hauptlauf auf P und T **ohne Halt**, solange kein Tor hält. **Der
Orakel-Wechsel wird nicht gerechnet**; der Hauptlauf hinterlässt alles, damit er später anschließt
(`snip_wirt.paket_c orakel`, nur auf Wort des Nutzers).

## Zweigeteilt ab 26.12.2026 (Nutzerentscheid; geht allem Folgenden vor)

Paket C läuft ab jetzt immer in zwei Teilen. `gesamt` gibt es nicht mehr.

**Fassung 27.12.2026 (geht vor):** Probe auf 6 Instanzen, je Instanz als Kette RLS\* → Orakel (bis 2× RLS\*-Zeit) → Orakel-Wechsel (bis 3× Bestzeit des anderen Arms, 4 Stände gleichzeitig), 8 Orakel-Prozesse; die Lerndaten laufen nebenbei und werden am Ende der Probe angehalten (Teil 2 setzt fort). Einzelheiten und Start: `BDD3/AUFTRAG_TEIL1_ALLE.md`. Der folgende Absatz beschreibt die Fassung vom 26.12.

**Start ab 26.12.2026:** Teil 1 läuft für alle vier Probleme nacheinander über `BDD3/AUFTRAG_TEIL1_ALLE.md` (Skript `BDD3/teil1_alle.ps1`); der Befehl unten ist nur der Einzelbefehl.

- **Teil 1** (`snip_wirt.paket_c teil1 $S --parallel $P`): Lerndatenaufnahme (EF/y\*, Lernpfade, Packen; kein Netztraining)
  parallel zur Potenzialprobe auf 12 Instanzen (die 4 E-Instanzen g201–g204 und 8 frische `probe` g205–g212; `teil1` erzeugt sie und trägt sie ins Manifest ein, ohne Bestehendes zu ändern). Die Probe wird mit der Paper-Regel **und** dem Orakel-Wechsel ausgewertet
  (`potenzial.json`, `potenzial_orakel.json`). Ein Lernpfad ohne Zustände wird mit `leer.json` vermerkt und
  übersprungen, statt die Kette anzuhalten (Prüfinstanzen dürfen nicht leer sein). Ergebnis `teil1.json` und die
  Zeile `URTEIL TEIL1 fertig: …` → **Halt**, Bericht an den Nutzer (je Instanz beide Zeiten beider Arme, beste
  Stände, leere Lernpfade). Es gibt kein Tor: Der Nutzer entscheidet über Teil 2 und gegebenenfalls Anpassungen.
- **Teil 2** (`snip_wirt.paket_c teil2 $S --torch-python $Torch --parallel $P`, **nur auf Wort des Nutzers**): Netztraining
  Saat 1–3 auf den Lerndaten aus Teil 1, dann S3 → S4 → Hauptlauf wie unten beschrieben (die Tore von S3 und S4
  gelten weiter). Läuft nur, wenn `teil1.json` vorliegt.

Wo unten `gesamt` steht, gilt: Teil 1 = alles bis einschließlich Packen und Potenzialprobe, Teil 2 = der Rest. Das
alte Tor „Potenzial halt vor dem Training“ entfällt.

**Zeitgrenze ab 26.12.2026: 21 600 s** je Auftrag in Probe, S3 und Hauptlauf (3 × 7200 s, weil der Nachbau etwa
3× langsamer ist als das C&L-Original; damit hat er dasselbe Budget wie C&L mit 7200 s), Lernpfade 10 800 s,
Wandgrenze des Orakel-Arms 24 h. Wo unten 7200 s steht, gilt 21 600 s.

## Grundlagen

- **Bestanden:** Paket A (S0 + S1, C&L-Replikation mit Originalcode, `ergebnisse\20261221-*_cl_*`) und Paket B
  (`ergebnisse\20261222-222324_paket_b_k4`: [K4] alle gemeinsamen Runden bitgleich in 12/12 Paaren; die drei „nein“
  bei lbc 50/70/90 kommen nur daher, dass der Nachbau in 7200 s weniger Runden schafft, siehe unten).
- **RLS\* = LBC** von C&L (Tab. 4/5, im [K4] Runde für Runde geprüft): RstrMIP, K = 10, δ = 0,5, α (pi0Coef) = 0,1,
  tol 1e-6, Frühabbruch, B&C mit MIPGap 1e-4 (`snip_wirt.wirt.konfig_rls`). K = 20 ist die Wurzeleinstellung der
  Tab. 1 (RstrMIP ohne B&C), nicht LBC.
- **Eingefroren** (nicht ändern): NLrb Bauform C (U-B, `szen0`, Saaten 1–3, Trainingsregeln der gemeinsamen Kette
  `..\SSLP\netz_sslp\kette.py`), Paper-Regel, β = 0,05, Merkmale `snip_wirt\merkmale.py`, Wirt `snip_wirt\wirt.py`.
- **NLrb und Lernpfade mit K, δ, α von RLS\*** (K = 10, δ = 0,5 über `kette.erfassen(konfig=…)`, α = 0,1 über
  `orakel_alpha` der Instanz).
- **Code:** Pipeline `snip_wirt\paket_c.py` auf dem gemeinsamen Treiber `..\SSLP\netz_sslp\paket_c.py`. Der alte
  Entwurf (`snip_wirt.paket`, `snip_wirt.training`) ist entfernt.
- **Mengen** (vorab fest, `snip_wirt\generator.py`, 19.12.): L = g101–g112 (12, Lernen; Prüfmenge g109–g112),
  E = g201–g204 (4, Probe und Freigabe), P = die 20 Fokusinstanzen `instance0–4_{30,50,70,90}` (C&L-Daten mit der
  archivierten π̄-Datei wie in der Literatur), T = g301–g308 (8, frisch, berechnetes π̄). P und T nur im Hauptlauf.
- **Zeitgrenze** 7200 s je Auftrag wie C&L (Tab. 4/5), in Probe, S3 und Hauptlauf.

**Bekannte Einschränkung ([K4], Paket B):** Der Nachbau-Wirt braucht auf SNIP etwa 3× so lange wie das C&L-Original
(gleicher Rechner, gleiche Last). Das Profil (Mac, 25.12., `instance0_50`) zeigt 87 % der Wurzelzeit in den
Lagrange-MILPs je Szenario, also im Gurobi-Löser selbst, nicht im Python-Code. Das Modell ist dasselbe wie im Original.
Unterschied: Das Original rechnet in der Gurobi-Standardumgebung (alle Kerne), der Nachbau mit einem Thread je Modell.
Auf dem Mac (8 Kerne, unter Last) ändert die Threadzahl nichts; auf der WS08 ist das ungeklärt. Der Vergleich in
Paket C ist **Wirt gegen Wirt + Netz** (beide Arme auf demselben Nachbau, ein Thread): die Mehrkosten je MILP treffen
beide Arme gleich. Bei 7200 s werden viele RLS\*-Läufe auf P am Zeitlimit enden (Original LBC Ø 2521 s); sie zählen
gedeckelt mit 7200 s.

**Kurzform** (alle Befehle aus `BDD3\SNIP`, vorher in jedem neuen Fenster):
```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Torch = "..\SSLP\.venv-torch\Scripts\python.exe"
$env:GRB_LICENSE_FILE = "C:\Users\ufvsr\Documents\gurobi.lic"
$env:PYTHONUTF8 = "1"
```

**Dauer:** etwa 2–3 Tage, grob geschätzt. Lernpfade je 3600 s Wirtsuhr, höchstens 12 h Wand (12 Aufträge), y\* je
Lerninstanz mit RLS\* + B&C bis 2 h (zertifiziert). Training etwa 3–6 h. S3 bis 2 h. S4 etwa 20 min. Hauptlauf 112
Aufträge (28 Instanzen × {RLS\*, NLrb Saaten 1–3}) zu je höchstens 2 h. Die Wurzel läuft dort bis zum eigenen Ende,
danach folgt der B&C am Paper-Stand. Bei `--parallel 12` sind das etwa 10 Wellen, also bis zu 20 h. Die
Potenzialprobe (8 Aufträge, bis 2 h Wirtsuhr) läuft gleich zu Beginn neben der Lerndatenaufnahme. Neben diesem Lauf
läuft nichts anderes (Zeitmessung in Probe, S3 und Hauptlauf).

## Nichts löschen

Keine Dateien löschen, insbesondere nie `cuts.npz`, `zustaende.npz`, `orakel_cache.jsonl`, `staende.json` oder
Trainingsordner. Ein abgebrochener Schritt wird durch erneuten Start desselben Befehls fortgesetzt (fertige Pfade,
y\*, Trainingsrunden und Aufträge werden übersprungen), nicht durch Löschen.

## Selbst entscheiden, Selbstkorrektur, Anhalten

**Erlaubt:** einen Schritt nach Absturz oder Neustart erneut starten; `--parallel` senken, wenn der Speicher knapp
wird (Vermerk in `$S\PROTOKOLL.md`).

**Selbstkorrektur:** nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren), nur in
`snip_wirt\paket_c.py` und `..\SSLP\netz_sslp\paket_c.py` (Anpassungen der Online-Suche nur nach Block 3), je mit
`& $G -m pytest -q tests\test_paket_c.py` (SNIP) und `..\SSLP` grün und Eintrag in `PROTOKOLL.md`; höchstens 3 Korrekturen je Stufe.

**Nicht erlaubt** (sonst Halt mit Bericht): Wirt, Merkmale, Bauform, Trainings- oder Wechselregeln, Schwellen, Mengen,
Zeitgrenzen, Probe-Instanzen ändern; auf P oder T anders rechnen als über `paket_c gesamt`/`kette` nach der Freigabe;
den Orakel-Schritt (`paket_c orakel`) starten; Ziele nachträglich anpassen. Ausnahme: Online-Suche im Rückfall (Block 3).

**Anhalten und melden** bei jedem `URTEIL … halt` (Ausnahme: das erste `URTEIL S3 halt` führt in Block 3), bei
unverträglichen Schranken zwischen Armen oder wenn eine nicht erlaubte Änderung nötig wäre.

## Block 0: Stand prüfen (etwa 15 min)

1. Nichts anderes läuft: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. `git pull`, dann `& $G -m snip_wirt.bestand` → bestanden (Daten und Gurobi 10.0.3).
3. `& $G -m pytest -q tests\test_paket_c.py` (SNIP: Stände, B&C aus dem Cut-Protokoll mit
   LP-Prüfung, Orakel-Schritt, Schranken um den zertifizierten RLS\*-Wert) und in `..\SSLP` `& $G -m pytest -q` → grün.
4. `& $Torch -c "import torch, numpy"`.
5. Parallelzahl `$P = 12` (wie S1-R1, die Zeitbasis der Replikation). In `PROTOKOLL.md` vermerken.

## Block 1: alles in einem Befehl

```powershell
& $G -m snip_wirt.paket_c anlegen --paket-b ergebnisse\20261222-222324_paket_b_k4
# $S auf den ausgegebenen Ordner setzen (ergebnisse\<zeit>_paket_c)
& $G -m snip_wirt.paket_c teil1 $S --parallel $P
# Halt und Bericht; erst auf Wort des Nutzers:
& $G -m snip_wirt.paket_c teil2 $S --torch-python $Torch --parallel $P
```
`anlegen` prüft den [K4]-Nachweis (alle gemeinsamen Runden bitgleich, `erste_abweichung = None` in allen 12 Paaren).
`gesamt` prüft die frischen Instanzen gegen `daten\frisch\manifest.json` (erzeugt sie, falls sie fehlen).
Fortsetzbar: derselbe `gesamt`-Befehl überspringt Fertiges. Ablauf und Urteile:

1. **Gleichzeitig zu Beginn:**
   - **Potenzialprobe** auf allen 4 E-Instanzen (E hat nur vier). Arme: RLS\* und NLrb **mit Orakel** (λ\* gestört
     mit σ 0,1, Orakelzeit nicht auf der Wirtsuhr, 4 Orakel-Prozesse je Auftrag), Paper-Regel, 2 h. Aufträge in
     `$S\S3_E` (die RLS\*-Aufträge zählen in S3 mit). Ergebnis `$S\potenzial.json`,
     `URTEIL Potenzial frei|halt faktor=… siege=…/4`.
   - **Training:** y\* je Lerninstanz (RLS\* + B&C, 2 h, nur zertifizierte Abschlüsse), Lernpfade (NLrb mit Orakel
     σ 0,1, K = 10, δ = 0,5, α = 0,1 wie RLS\*, 3600 s Wirtsuhr), Packen, Zwilling, Netze Saaten 1–3 → `$S\modelle.json`.
2. **Tor vor dem Netztraining** (nach dem Packen): Die Kette wartet auf die Probe. Regel (vorab): SGM(Orakel)/SGM(RLS\*)
   ≤ 0,90 und Schranken verträglich. Sonst **Halt**: `URTEIL GESAMT halt` mit „Potenzial … HALT vor dem Training“.
   Bericht an den Nutzer mit `potenzial.json` (Zeiten je Instanz, Abbruchgrund, Orakel-Wandzeit).
3. **S3 Freigabe auf E:** 4 E-Instanzen × {RLS\*, NLrb Saat 1}, Paper-Regel (Wurzel stoppt am Paper-Stand bzw. am
   LBC-Frühabbruch), 2 h. Regel (vorab): SGM(NLrb)/SGM(RLS\*) ≤ 0,90 **und** NLrb auf ≥ 3/4 schneller **und** Schranken
   verträglich (größte LB ≤ kleinste UB der gelösten Arme). `URTEIL S3 frei` → weiter; `URTEIL S3 halt` → Bericht in
   `PROTOKOLL.md`, Treiber endet mit `URTEIL GESAMT halt` → **Block 3**.
4. **S4:** schreibt `$S\HAUPTLAUF_KONFIG.json` (P und T mit Fingerabdruck, Modelle mit SHA-256, alle Aufträge
   vollständig, Code- und Kern-Hashes, git), rechnet alle 4 Arme auf der ersten E-Instanz im Hauptlauf-Modus (600 s,
   Wurzel bis 300 s, damit der B&C geprüft wird), prüft Baumstand, Netzvorschläge und gespeicherte Stände, setzt
   `hauptlauf.sha256` → `URTEIL S4 bereit …`.
5. **Hauptlauf** (direkt danach): 28 Instanzen (P und T) × {RLS\*, NLrb Saaten 1–3}, 2 h je Auftrag, nur
   **Paper-Regel**. Wurzel bis zum eigenen Ende (RLS\* ohne Frühabbruch, NLrb ohne Paper-Stopp), der Paper-Stand wird
   mit derselben Regel nachträglich bestimmt und nur dort ein B&C gerechnet. Je Auftrag bleiben `cuts.npz` und
   `wurzel.json` liegen. Ergebnis `$S\bericht.json` (je Menge P und T jede Saat gegen RLS\*; maßgeblich die langsamste
   Saat) → `URTEIL Hauptlauf ausgewertet …` → **Halt**, Bericht an den Nutzer.

## Block 3 (nur nach dem ersten `URTEIL S3 halt`): Rückfall im kleinen Rahmen, dann S3 automatisch erneut

Wie bei FMCND und SMRCSP (Nutzerentscheid 23.12.): Kommst du zu der begründeten Vermutung, dass eine vorbereitete
Anpassung das Problem behebt, startest du S3 mit ihr **selbst** erneut; gibt S3 dann frei, läuft die Kette weiter.

1. **Ursache eingrenzen** (`$S\s3.json`, `potenzial.json`, `S3_E\*\stdout.log`, `wurzel.json`): Wo verliert NLrb gegen
   RLS\* (Wurzelzeit, B&C-Zeit, Zahl der Runden, Anteil der Suchen mit ‖λ'‖₁ = 0)? Wie weit liegt Saat 1 hinter dem
   Orakel der Probe? Befund in `PROTOKOLL.md`. Die Weiche `ersatz` greift nur bei exakt 0; ist das auf E selten, ist sie
   kein Kandidat.
2. **Probe** (≤ 2 h): `& $G -m snip_wirt.paket_c probe $S --variante ersatz --parallel 4` → `$S\probe_ersatz.json`.
3. **Weitere Anpassungen** nur unter den Bedingungen von SMRCSP Block 4 (nur Online-Suche, Kern-Schlüsselwort mit
   Standard aus und bitgleich, Eintrag in `netz_sslp.paket_c.VARIANTEN`, Begründung), höchstens 3.
4. **Entscheid:** Nur mit **einer** Variante, deren Probe die Lücke klar schließt, ohne Rückfrage:
   `& $G -m snip_wirt.paket_c kette $S --variante <name> --parallel $P`. **Höchstens ein** erneutes S3. Sonst **Halt**
   mit Bericht. P und T bleiben unberührt, bis S3 freigibt.

**Orakel-Wechsel (nicht Teil dieses Auftrags):** `& $G -m snip_wirt.paket_c orakel $S --parallel $P` rechnet ab den
gespeicherten Ständen die B&C an allen übrigen Phasenenden (`bericht_orakel.json`). Start nur auf Wort des Nutzers.

**Orakel-Wechsel der Potenzialprobe (nicht Teil dieses Auftrags):** `& $G -m snip_wirt.paket_c potenzial_orakel $S --parallel $P`
rechnet B&C an allen gespeicherten Ständen beider Probe-Arme in `S3_E` (RLS\* und Orakel), nimmt je Arm die beste
gelöste Gesamtzeit und schreibt `potenzial_orakel.json` (Zeile `URTEIL Potenzial-Orakel …`). Nur Auswertung, kein
Tor; gleiche Regel wie in FMCND. Start nur auf Wort des Nutzers.

## Commit und Push

Nach jedem Urteil (nur kleine Dateien): `PROTOKOLL.md`, `eingaben.json`, `potenzial.json`, `s3*.json`,
`probe_*.json`, `modelle.json`, `HAUPTLAUF_KONFIG.json`, `hauptlauf.sha256`, `bericht.json`,
`S3_training\L_daten\packen.json`, je Auftrag `ergebnis.json` und `wurzel.json`, die Modelle (`*.npz` aus
`modelle.json`). `cuts.npz` bleibt auf der WS08 (nie löschen). Nachricht: `SNIP Paket C: <Stufe> <Urteil>`.

## Mit dem Mac geprüft (25.12.2026)

Siehe `README.md`, Abschnitt „Paket C“: Tests und Rauchtest der ganzen Pipeline (`SNIP_RAUCH=1`).
