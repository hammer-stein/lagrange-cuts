# Auftrag für Claude auf der WS08: SMRCSP Paket C (S3 NLrb + S4 Hauptlauf vorbereitet → HALT)

Stand 22.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Erst beginnen, wenn der Nutzer den Start
freigibt.** Das Paket endet mit einem **Halt nach S4**; der Hauptlauf startet nur auf das Wort des Nutzers.

## Grundlagen

- **Plan und Regeln:** `PAKET_PLAN.md` §3 (Teil 2) und §4, Struktur `codex_pakete/STRUKTUR.md` (Pakete A/B/C).
  Teil 1 (Paket A + B) ist bestanden: Klasse **10/20/10/100**, **K = 3**, **RLS\* = lbc** (RstrMIP, K = 10, δ = 0,5,
  α = 1, Frühabbruch, dann B&C), Gate G-SMRCSP bestanden (`ergebnisse/paket/BERICHT_TEIL1.md`).
- **Eingefroren** (nicht ändern): NLrb Bauform C (U-B, `szen0`, Saaten 1–3, Runden-/Epochenregeln, Nachschärfen 913,
  u-Kappe, Modellwahl) über die gemeinsame Kette `..\SSLP\netz_sslp\kette.py`; Wechselregeln (Paper-Regel 1:1 wie
  RLS\*, Orakel-Wechsel), Batch β = 0,05; Merkmale `smrcsp/merkmale.py`; Orakel-Normierung α = 1 (wie RLS\*).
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

**Dauer:** etwa 15–18 h. S3a/b bis 12 h Pfadaufnahme (gleichzeitig y\*, bis 2 h) plus Training etwa 3 h, S3c etwa
1–2 h, S4 bis etwa 1 h (Orakel-Wechsel: ein B&C je Phasenende). Neben diesem Lauf läuft nichts anderes (Zeitmessung in S3c).

## Nichts löschen

Keine Dateien löschen, insbesondere nie `cuts.npz`, `zustaende.npz`, `orakel_cache.jsonl` oder Trainingsordner.
Ein abgebrochener Schritt wird durch erneuten Start fortgesetzt (fertige Pfade, y\*, Trainingsrunden und Aufträge
werden übersprungen), nicht durch Löschen.

## Selbst entscheiden, Selbstkorrektur, Anhalten

**Erlaubt:** einen Schritt nach Absturz oder Neustart erneut starten; `--parallel` senken, wenn der Speicher knapp
wird (Vermerk in `$S\PROTOKOLL.md`).

**Selbstkorrektur:** nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren), nur in
`smrcsp/paket_c.py` und `smrcsp/training.py`, je mit `& $G -m pytest -q tests` und Eintrag in `PROTOKOLL.md`;
höchstens 3 Korrekturen je Stufe.

**Nicht erlaubt** (sonst Halt mit Bericht): Wirt, Merkmale, Orakel-Normierung, Bauform, Trainings- oder
Wechselregeln, Schwellen, Mengen, Zeitgrenzen ändern; auf T (3001–3024) rechnen; Ziele
nachträglich anpassen.

**Anhalten und melden** bei jedem `URTEIL … halt`, bei Abweichungen der B&C-Werte zwischen Armen oder wenn eine nicht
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
gleich (1e-6). `URTEIL k4 bestanden=ja` → Block 2, sonst Halt.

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

## Block 3: S3c Freigabe auf E (≤ 2 h)

```powershell
& $G -m smrcsp.paket_c s3 $S --parallel 24
```
- 12 E-Instanzen × {RLS\*, NLrb Saat 1}, Paper-Regel, 3600 s, Ziel 0,01 %, verschränkt.
- Regel (vorab): SGM(NLrb)/SGM(RLS\*) ≤ 0,90 **und** NLrb auf ≥ 7/12 schneller **und** gleiche B&C-Werte.

| Ergebnis | Weiter |
|---|---|
| `URTEIL S3 frei …` | Block 4 |
| `URTEIL S3 halt …` | Halt, Bericht mit Faktor, Siegen, p (aus `$S\s3.json`) |

## Block 4: S4 Einfrieren und Rauchtest (≤ 1 h) → HALT

```powershell
& $G -m smrcsp.paket_c s4 $S --parallel 4
```
- Schreibt `$S\HAUPTLAUF_KONFIG.json` (Instanzen T mit Fingerabdruck, Modelle mit SHA-256, Konfiguration aller Arme,
  Code-Hashes, git), rechnet den Rauchtest (alle 4 Arme auf der ersten E-Instanz, 300 s, mit Orakel-Wechsel) und setzt
  `hauptlauf.sha256`.
- `URTEIL S4 bereit … HALT` → **Halt.** Bericht an den Nutzer. Der Hauptlauf (`paket_c haupt $S`) startet nur auf
  sein Wort.

## Commit und Push

Nach jedem Block (nur kleine Dateien): `PROTOKOLL.md`, `s3.json`, `HAUPTLAUF_KONFIG.json`, `hauptlauf.sha256`,
`modelle.json`, `L_daten\packen.json`, `L_bnc\*.json`, je Auftrag `ergebnis.json`, die Modelle (`*.npz` aus
`modelle.json`). Nachricht: `SMRCSP Paket C: <Block> <Urteil>`.

## Mit dem Mac geprüft (22.12.2026)

Siehe `README.md`, Abschnitt „Paket C“: Tests, [K4] lokal, Skalen- und Label-Check, Datenumfang, Rauchtest aller
Stufen (`SMRCSP_RAUCH=1`, Kleinstklasse 5/5/10/10).
