# Auftrag für Claude auf der WS08: SMRCSP Paket C (S3 NLrb → S4 → Hauptlauf, Orakel vorbereitet)

Stand 23.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Erst beginnen, wenn der Nutzer den Start
freigibt.** Nach der Freigabe in S3 folgen S4 und der Hauptlauf auf T **ohne Halt** (Nutzerentscheid 23.12.: Zustimmung
zum Hauptlauf vorab, unter der Bedingung S3 frei und S4 bestanden). **Paket C rechnet keinen Orakel-Wechsel**, weder
in S3/S4 noch im Hauptlauf; der Hauptlauf hinterlässt alles, damit der Orakel-Wechsel später direkt anschließt
(`paket_c orakel`, nur auf Wort des Nutzers).


## Nachtrag 26.12.2026: Orakel-Potenzialprobe (Teil 1), Nutzerauftrag

SMRCSP bleibt mit dem Befund „S3 halt“ abgeschlossen; offen ist nur, ob NLrb überhaupt Spielraum hat. Dafür misst
`smrcsp.teil1` (gemeinsamer Treiber `netz_sslp.paket_c`, wie FMCND, SNIP, CFL-S) NLrb mit Orakel-λ\* (σ 0,1) gegen
RLS\* auf allen 12 E-Instanzen, 3600 s, mit Paper-Regel und Orakel-Wechsel; Lerndaten werden nicht neu aufgenommen.
Start nur über `BDD3/AUFTRAG_TEIL1_ALLE.md`. Vorab festgelegt: Orakel-Faktor unter beiden Regeln > 0,90 → Potenzial
für Bauform C ausgeschlossen, SMRCSP endgültig geschlossen. Die Abschnitte unten (S3, S4, Hauptlauf) ruhen.

## Grundlagen

- **Plan und Regeln:** `PAKET_PLAN.md` §3 (Teil 2) und §4, Struktur `codex_pakete/STRUKTUR.md` (Pakete A/B/C).
  Teil 1 (Paket A + B) ist bestanden: Klasse **10/20/10/100**, **K = 3**, **RLS\* = lbc** (RstrMIP, K = 10, δ = 0,5,
  α = 1, Frühabbruch, dann B&C), Gate G-SMRCSP bestanden (`ergebnisse/paket/BERICHT_TEIL1.md`).
- **Eingefroren** (nicht ändern): NLrb Bauform C (U-B, `szen0`, Saaten 1–3, Runden-/Epochenregeln, Nachschärfen 913,
  u-Kappe, Modellwahl) über die gemeinsame Kette `..\SSLP\netz_sslp\kette.py`; Wechselregel Paper-Regel (1:1 wie
  RLS\*), Batch β = 0,05; Merkmale `smrcsp/merkmale.py`; Orakel-Normierung α = 1 (wie RLS\*).
- **Code:** Wirt im Nachbau-Kern `smrcsp/wirt.py` (Master und Kopie mit den Nebenbedingungen der ersten Stufe, B&C wie
  `cl_klasse.BendersBnC`), Prüfung [K4] `smrcsp/k4.py`, Training `smrcsp/training.py`, Stufen `smrcsp/paket_c.py`.
- **Mengen** (strikt getrennt, Treiber kennt sie): L = 1001–1012 (Lernen; Prüfmenge Durchgang 1: 1009–1012),
  E = 2001–2012 (Freigabe), T = 3001–3024 (frischer Test, nur im Hauptlauf).
- **Ausgabe:** ein Suite-Ordner, im Folgenden `$S = "ergebnisse\paket_c"`.

**Kurzform** (alle Befehle aus `BDD3\SMRCSP`, vorher in jedem neuen Fenster):
```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$Torch = "..\SSLP\.venv-torch\Scripts\python.exe"
$env:GRB_LICENSE_FILE = "C:\Users\ufvsr\Documents\gurobi.lic"
$env:PYTHONUTF8 = "1"
$S = "ergebnisse\paket_c"
```

**Dauer:** etwa 20–26 h. S3a/b bis 12 h Pfadaufnahme (gleichzeitig y\*, bis 2 h) plus Training etwa 3 h, S3c bis 2 h,
S4 etwa 10 min, Hauptlauf bis 8 h; nach einem gescheiterten S3 zusätzlich Probe ≤ 1 h und erneutes S3 bis 2 h (96 Aufträge, je Wurzel bis zum eigenen Ende ≤ 1 h plus ein B&C am Paper-Stand,
Gesamtzeit je Auftrag ≤ 3600 s Wirtsuhr; 4 Wellen bei `--parallel 24`). Neben diesem Lauf läuft nichts anderes
(Zeitmessung in S3c und im Hauptlauf).

## Nichts löschen

Keine Dateien löschen, insbesondere nie `cuts.npz`, `zustaende.npz`, `orakel_cache.jsonl` oder Trainingsordner.
Ein abgebrochener Schritt wird durch erneuten Start fortgesetzt (fertige Pfade, y\*, Trainingsrunden und Aufträge
werden übersprungen), nicht durch Löschen.

## Selbst entscheiden, Selbstkorrektur, Anhalten

**Erlaubt:** einen Schritt nach Absturz oder Neustart erneut starten; `--parallel` senken, wenn der Speicher knapp
wird (Vermerk in `$S\PROTOKOLL.md`).

**Selbstkorrektur:** nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren), nur in
`smrcsp/paket_c.py` und `smrcsp/training.py` (Anpassungen der Online-Suche nur nach Block 4), je mit `& $G -m pytest -q tests` und Eintrag in `PROTOKOLL.md`;
höchstens 3 Korrekturen je Stufe.

**Nicht erlaubt** (sonst Halt mit Bericht): Wirt, Merkmale, Orakel-Normierung, Bauform, Trainings- oder
Wechselregeln, Schwellen, Mengen, Zeitgrenzen ändern; auf T (3001–3024) anders rechnen als über `paket_c kette` nach
der Freigabe; den Orakel-Schritt (`paket_c orakel`) starten; Ziele nachträglich anpassen. Ausnahme: Anpassungen der
Online-Suche im Rückfall nach Block 4.

**Anhalten und melden** bei jedem `URTEIL … halt` (Ausnahme: das erste `URTEIL S3 halt` führt in Block 4), bei Abweichungen der B&C-Werte zwischen Armen oder wenn eine nicht
erlaubte Änderung nötig wäre.

## Block 0: Stand prüfen (5 min)

1. Nichts anderes läuft: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. `& $G -m pytest -q tests` → alle grün (darunter `tests/test_wirt.py`: Lagrange exakt, Benders gültig, alle
   Masterzeilen von RLS\* und NLrb gültig per Aufzählung, Optimum = EF).
3. `& $Torch -c "import torch, numpy"`.
4. Kurz-[K4] (etwa 2 min): `& $G -m smrcsp.k4 --lokal --aus $S\k4_lokal` → `URTEIL k4 bestanden=ja`.

## Block 1: [K4] auf der Zielklasse (≤ 20 min)

```powershell
& $G -m smrcsp.k4 --aus $S\k4 --saaten 2001 2002 --zeit 600
```
Nachbau-RLS\* gegen C&L-Original `lbc` auf zwei E-Instanzen: LB, Cuts und Unterprobleme je Runde bitgleich, B&C-Wert
gleich (1e-6), wenn beide Bäume gelöst sind (am Zeitlimit nicht vergleichbar). `URTEIL k4 bestanden=ja` → Block 2,
sonst Halt. **Zeit:** Uhr der letzten gemeinsamen Runde aus `k4\<name>\k4.json` (`zeit_original`, `zeit_nachbau`) in
`PROTOKOLL.md`; ist der Nachbau dort mehr als 1,5× langsamer als das Original, Halt mit Bericht (Zeitbezug RLS\*
wäre verzerrt; auf SNIP war der Nachbau etwa 3× langsamer, auf SMRCSP am Mac 0,93–1,03×).

## Block 2: S3a/b Lernpfade, y\*, Training (≤ 15 h)

```powershell
& $G -m smrcsp.training $S --torch-python $Torch --parallel 12
```
- y\* je Lerninstanz: RLS\* + B&C, 7200 s, bester ganzzahliger Punkt mit exakter Gegenprobe (`$S\L_bnc\<name>.json`
  mit Lücke); gleichzeitig die 12 Lernpfade (NLrb mit Orakel σ 0,1, 3600 s Wirtsuhr, höchstens 12 h Wand).
- Danach Packen, Zwilling (online = offline), Training Saaten 1–3, Prüfungen T1/T2/T3/T7 → `$S\modelle.json`.
- `URTEIL S3b ok …` → Block 3; `URTEIL S3b halt …` → Halt mit Bericht (Ursache aus `L_bnc\*.log`,
  `L_pfade\*\stdout.log`, `training_SMRCSP_C\…`).
- In `PROTOKOLL.md`: Zustände je Instanz (`L_daten\packen.json`), Pfadenden, y\*-Lücken, Modellwahl je Saat.

## Block 3: S3c Freigabe → S4 → Hauptlauf (bis etwa 10 h)

```powershell
& $G -m smrcsp.paket_c kette $S --parallel 24
```
Ein Befehl für drei Stufen; fortsetzbar (erneuter Start überspringt fertige Aufträge und ein gültiges Einfrieren).

1. **S3c Freigabe auf E:** 12 E-Instanzen × {RLS\*, NLrb Saat 1}, Paper-Regel (Wurzel stoppt am Paper-Stand bzw. am
   C&L-Frühabbruch), 3600 s, Ziel 0,01 %, verschränkt. Regel (vorab): SGM(NLrb)/SGM(RLS\*) ≤ 0,90 **und** NLrb auf
   ≥ 7/12 schneller **und** gleiche B&C-Werte. `URTEIL S3 frei …` → weiter; `URTEIL S3 halt …` → Bericht mit
   Faktor, Siegen, p (aus `$S\s3.json`) in `PROTOKOLL.md`; der Treiber endet mit `URTEIL KETTE halt` → **Block 4**.
2. **S4 Einfrieren und Rauchtest:** schreibt `$S\HAUPTLAUF_KONFIG.json` (Instanzen T mit Fingerabdruck, Modelle mit
   SHA-256, Konfiguration aller Arme, Code-Hashes, git), rechnet alle 4 Arme auf der ersten E-Instanz im
   Hauptlauf-Modus (300 s), prüft Baumstand, Netzvorschläge und die gespeicherten Stände (`cuts.npz`, `wurzel.json`)
   und setzt `hauptlauf.sha256` → `URTEIL S4 bereit …`.
3. **Hauptlauf auf T** (direkt danach): 24 T-Instanzen × {RLS\*, NLrb Saaten 1–3}, 3600 s, nur **Paper-Regel**.
   Die Wurzel läuft bis zum eigenen Ende (RLS\* ohne Frühabbruch, NLrb ohne Paper-Stopp); der Paper-Stand wird mit
   derselben Regel nachträglich bestimmt und nur dort ein B&C gerechnet (Verlauf bis dorthin bitgleich mit einem Lauf
   mit Stopp). Je Auftrag bleiben `cuts.npz` und `wurzel.json` (alle Phasenenden mit Uhr, Zeilenzahl, LB) für den
   späteren Orakel-Wechsel liegen. Ergebnis `$S\bericht.json` → `URTEIL Hauptlauf ausgewertet …` → **Halt**, Bericht
   an den Nutzer (Faktor, Siege, p je Saat, schlechteste Saat, gleiche Werte).

## Block 4 (nur nach `URTEIL S3 halt`): Rückfall im kleinen Rahmen, dann S3 automatisch erneut

Nutzerentscheid 23.12.: Scheitert S3, werden vorbereitete Anpassungen erst im kleinen Rahmen geprüft. Kommst du zu der
begründeten Vermutung, dass eine Anpassung das Problem behebt, startest du S3 mit ihr **selbst** erneut (ohne
Rückfrage); gibt S3 dann frei, läuft die Kette wie in Block 3 weiter (S4, Hauptlauf auf T).

1. **Ursache eingrenzen** (`$S\s3.json`, `S3_E\*\stdout.log`, `reihung.jsonl`): Wo verliert NLrb gegen RLS\*
   (Wurzelzeit, B&C-Zeit, Zahl der Separationen, Anteil der Suchen mit ‖λ'‖₁ = 0)? Befund in `PROTOKOLL.md`. Die Weiche
   greift nur bei exakt 0 (im Mac-Rauchtest nie): Ist ‖λ'‖₁ = 0 auf E selten, ist `ersatz` kein Kandidat.
2. **Vorbereitete Anpassung** `ersatz` (Weiche der zentrierten Suche, `sslp_wirte/zentriert.py`, im Kern Standard aus):
   Ist ‖λ'‖₁ = 0, fallen ohne Weiche alle Richtungen d̃ = d·S/‖d‖₁ auf 0 und die Suche liefert nur den flachen Cut; mit
   Weiche werden sie mit S_ref = Mittel der ‖d_b‖₁ der Basis skaliert. Probe im Seitenchat (23.12.): SSLP
   gen1_10_30_20 bitgleich (73 Iterationen, LB −166,15000375732785); SMRCSP mit Null-Vorschlag, 600 s Wirtsuhr:
   s1004 LB 302,45 → 304,455 (= RLS\*-Wurzel), aber 430 s statt 113 s bei RLS\*; s1007 381,76 → 382,685 (= RLS\*),
   43 s statt 26 s. Offen: (a) Die Schwelle 1e-12 fängt nur exakte Nullen; ein Netz mit winzigem λ' bleibt hängen.
   (b) Wo λ\* = 0 richtig ist (Durchlauf 1–2), kann die Weiche Zeit kosten.
3. **Probe** (≤ 1 h): `& $G -m smrcsp.paket_c probe $S --variante ersatz --parallel 4` rechnet NLrb Saat 1 mit der
   Variante auf den 4 E-Instanzen mit dem schlechtesten Verhältnis NLrb/RLS\* aus S3 (gleiche Zeitgrenze, RLS\* aus
   S3 übernommen) → `$S\probe_ersatz.json`, `URTEIL probe ersatz … faktor NLrb a -> Variante b`.
4. **Weitere Anpassungen** sind erlaubt, wenn sie (i) nur die Online-Suche betreffen (kein neues Training, Netz,
   Merkmale, Mengen, Zeitgrenzen, Schwellen und Wechselregeln bleiben), (ii) im Kern als Schlüsselwort mit Standard
   aus eingebaut sind (aus = bitgleich, `& $G -m pytest -q tests` und `..\SSLP` grün), (iii) in `paket_c.VARIANTEN`
   unter neuem Namen stehen und (iv) mit Begründung in `PROTOKOLL.md` eingetragen sind. Höchstens 3 Varianten.
5. **Entscheid:** Erneutes S3 nur mit **einer** Variante, wenn ihre Probe die Lücke klar schließt (Faktor der Probe
   deutlich unter dem von NLrb und in Richtung ≤ 0,90, gleiche B&C-Werte) und die Ursache aus Schritt 1 dazu passt.
   Dann ohne Rückfrage:
   ```powershell
   & $G -m smrcsp.paket_c kette $S --variante <name> --parallel 24
   ```
   S3 mit der Variante (`$S\s3_<name>.json`, Regel und Schwelle unverändert; die Probe-Aufträge zählen mit) → bei
   `frei` S4 und Hauptlauf mit derselben Variante (in `HAUPTLAUF_KONFIG.json` eingefroren). **Höchstens ein**
   erneutes S3. Gibt es keine überzeugende Variante oder scheitert auch das erneute S3: **Halt** mit Bericht (Ursache,
   Proben, Faktoren). T bleibt in jedem Fall unberührt, bis S3 freigibt.

**Orakel-Wechsel (nicht Teil dieses Auftrags):** `& $G -m smrcsp.paket_c orakel $S --parallel 24` rechnet ab den
gespeicherten Ständen die B&C an allen übrigen Phasenenden, Kappe = Paper-Gesamtzeit, und schreibt
`bericht_orakel.json`. Start nur auf Wort des Nutzers, nach erfolgreicher Paper-Regel.

## Commit und Push

Nach jedem Block (nur kleine Dateien): `PROTOKOLL.md`, `s3.json`, `HAUPTLAUF_KONFIG.json`, `hauptlauf.sha256`,
`bericht.json`, `s3_*.json`, `probe_*.json`, `modelle.json`, `L_daten\packen.json`, `L_bnc\*.json`, je Auftrag `ergebnis.json` und `wurzel.json`,
die Modelle (`*.npz` aus `modelle.json`). `cuts.npz` bleibt auf der WS08 (gitignore, nie löschen: Grundlage des
Orakel-Schritts). Nachricht: `SMRCSP Paket C: <Block> <Urteil>`.

## Mit dem Mac geprüft (22.12.2026)

Siehe `README.md`, Abschnitt „Paket C“: Tests, [K4] lokal, Skalen- und Label-Check, Datenumfang, Rauchtest aller
Stufen (`SMRCSP_RAUCH=1`, Kleinstklasse 5/5/10/10).
