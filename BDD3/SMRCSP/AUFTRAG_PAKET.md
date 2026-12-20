# Auftrag für Claude auf der WS08: SMRCSP-Gesamtpaket, Teil 1 (S0 bis S2)

Stand 19.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Sofort beginnen**, sobald der Nutzer den Start
freigibt. Teil 1 endet mit einem **Halt nach S2**. Teil 2 (S3 NLrb, S4 Hauptlauf) kommt später per Pull.

## Grundlagen

- **Plan und Regeln:** `BDD3/SMRCSP/PAKET_PLAN.md`, Abschnitte 0–2 und 4. Die dort genannten Regeln sind vorab
  festgelegt und werden vom Treiber angewendet. Du änderst sie nicht.
- **Treiber:** `smrcsp/paket.py`. Er legt die Aufträge an, führt sie aus (fertige werden übersprungen, Abbruch und
  Neustart jederzeit möglich), wertet aus und schreibt je Stufe `ERGEBNIS_<STUFE>.md`, `urteil.json` und eine Zeile
  `URTEIL <STUFE> …`.
- **Hintergrund:** `README.md` (Nachbau Deng & Xie, R0), `today/plan-smrcsp-dx-rls-nlrb.md` §1.
- **Ausgabe:** `BDD3/SMRCSP/ergebnisse/paket/` mit `STAND.md`, `STAND.json`, `PROTOKOLL.md` und je Stufe einem Ordner
  (`s0`, `s1a`, `s1b`, `s1g`, `s2`).
- **Arme:**
  - Deng & Xie: L, B, SB, R (`dx-<Arm>-<Lesart>`, Nachbau `smrcsp/dx.py`);
  - RLS (`lbc`) und BBC (`bbc`) mit dem C&L-Originalcode (`smrcsp/cl_klasse.py`);
  - erweiterte Form (`ef`).

**Kurzform:**
- Python-Umgebung mit Gurobi 10.0.3, NumPy und pytest.
- Alle Befehle aus `BDD3\SMRCSP`, vorher in jedem neuen Fenster:
  ```powershell
  $G = "..\SSLP\.venv-g10\Scripts\python.exe"
  $env:GRB_LICENSE_FILE = "C:\Users\ufvsr\Documents\gurobi.lic"
  $env:PYTHONUTF8 = "1"
  ```

**Dauer:** zusammen etwa 12–22 h bei rund 50 parallelen Aufträgen (S0 10 min, S1a ≤ 2 h, S1b ≤ 12 h, S1G ≤ 8 h,
S2 ≤ 6 h; die Budgets sind Obergrenzen, danach startet der Treiber keine neuen Aufträge mehr und wertet aus, was fertig
ist). Neben diesem Lauf läuft nichts anderes (Zeitmessung).

## Nichts löschen

Keine Dateien löschen, auch nicht nach dem Push: keine Aufträge, Logs, Instanzen oder Ergebnisse. Ein abgebrochener
Auftrag wird durch erneuten Start der Stufe fortgesetzt, nicht durch Löschen.

## Selbst entscheiden, Selbstkorrektur, Anhalten

**Selbst entscheiden (erlaubt):**
- eine Stufe nach einem Absturz oder Neustart des Rechners erneut starten (fertige Aufträge werden übersprungen);
- die Parallelzahl senken, wenn der Arbeitsspeicher knapp wird (`--parallel`), und das in `PROTOKOLL.md` vermerken;
- unter den vorab gelisteten Werten wählen: Das tut der Treiber selbst (K in S1a, Klasse in S1G, RLS-Kandidat in S2,
  Zusatzrunde in S2). Du prüfst, ob seine Entscheidung zur Regel in `PAKET_PLAN.md` passt.

**Selbstkorrektur:**
- Nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren), und nur in `smrcsp/paket.py`,
  `smrcsp/lauf.py` und `smrcsp/auftrag.py`.
- Jede Korrektur mit Test (`& $G -m pytest -q tests/test_paket.py`) und Eintrag in `PROTOKOLL.md`.
- Höchstens 3 Korrekturen je Stufe.

**Nicht erlaubt** (sonst Halt mit Bericht):
- Methode, Gültigkeit der Cuts, Regeln, Schwellen, Kandidatenlisten, Saaten, Zeitgrenzen oder Budgets ändern;
- auf Saaten ≥ 3001 rechnen (Testinstanzen von Teil 2);
- `smrcsp/dx.py`, `smrcsp/cl_klasse.py`, `smrcsp/ef.py`, `smrcsp/daten.py` oder den C&L-Code ändern;
- Ziele nachträglich anpassen.

**Anhalten und melden**, wenn eine Stufe ein Urteil `halt…` hat, mehr als 2 % der Aufträge einer Stufe mit Fehler
enden oder eine nicht erlaubte Änderung nötig wäre.

## Protokoll und Stand

- Der Treiber schreibt jede seiner Entscheidungen mit Begründung in `ergebnisse/paket/PROTOKOLL.md` und den Stand in
  `STAND.md`.
- Du ergänzt in `PROTOKOLL.md` je Stufe: Beginn, Ende, Auffälligkeiten, deine Prüfung der Treiber-Entscheidung,
  Korrekturen.
- **Commit und Push nach jeder Stufe** (nur kleine Dateien; die `.gitignore` lässt nur sie durch):
  `STAND.*`, `PROTOKOLL.md`, `ERGEBNIS_*.md`, `urteil.json`, `s0/bestand.json`, `s0/pytest.txt` und je Auftrag
  `ergebnis.json` und `status.json`. Logs, Instanzen und `stdout.log` bleiben lokal.
  Nachricht: `SMRCSP Paket Teil 1: <Stufe> <Urteil>`.

## Block 0: Stand prüfen (etwa 5 min)

Das Paket in der vorhandenen Projektkopie bereitstellen, dann:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. Freier Arbeitsspeicher: `Get-CimInstance Win32_OperatingSystem | Select FreePhysicalMemory` (KB).
3. Der C&L-Originalcode liegt nach `git pull` vor: `..\SSLP\daten\chen_luedtke\master.py`
   (SHA-256 `e38f27ca267818fd1227ad5d44c6fe0ea0877743e6466c44bc9c6ff89300c2d5`, bitgleich per `.gitattributes`).
   Fehlt er, **Halt** (S0 hält dann ohnehin).

Nach `git pull` liegen alle Paketdateien, die Ignore-Regeln für die Ergebnisübertragung und der C&L-Originalcode
vollständig in der Projektkopie vor (ein separater ZIP-Transfer ist nicht mehr nötig). Prüfe die Python-Umgebung,
die Gurobi-Lizenz und `master.py` und verwende anschließend das Arbeitsverzeichnis `BDD3\SMRCSP`.

## Block 1: S0 Bestand (etwa 10 min)

```powershell
& $G -m smrcsp.paket s0
```
- Prüft Code-Hashes, Umgebung (Gurobi 10.0.x), `pytest` (alle grün), misst den Spitzenspeicher von 4 Probeaufträgen
  (EF und RLS auf 15/20/20/200, 300 s) und setzt die Parallelzahl P = min(56, ⌊0,8 · frei / Spitze⌋).
- Hinweis zum Zeitlimit in `cl_klasse.py`: Endet ein Szenario-Unterproblem in `IterRstrLag` genau am Zeitlimit ohne
  gefundene Lösung (`IP Status 9`, `SolCount == 0`), beendet `cl_klasse.lauf` die Wurzelphase sauber mit den bis dahin
  zertifizierten Master-Cuts und übergibt an `BendersBnC` (kein `AttributeError` auf `.x`). Bereits fertige
  EF-Probeaufträge in `ergebnisse\paket\s0\probe` werden beim Neustart von `paket s0` automatisch übernommen; nichts
  löschen.

| Ergebnis | Weiter |
|---|---|
| `URTEIL S0 ok P=…` | Block 2 |
| `URTEIL S0 halt` | Halt, Bericht (Grund in `STAND.md`) |

## Block 2: S1a Wahl von K (≤ 2 h)

```powershell
& $G -m smrcsp.paket s1a
```
- EF für K ∈ {1, …, 5} auf den 4 Klassen von Tab. 2 mit N = 10, Saaten 1–20, 600 s.
- Regel: d(K) = Σ |log(Median EF-Optimum / Tab. 2)|; nur K mit ≥ 80 % gelöst; K = 3 bleibt, solange das beste K d
  nicht um mehr als 10 % senkt.

| Ergebnis | Weiter |
|---|---|
| `URTEIL S1A ok K=…` | Block 3 mit diesem K (der Treiber liest es aus `STAND.json`) |
| `URTEIL S1A halt_daten` | Halt mit Bericht. Kein K erreicht die Lösungsquote. |

## Block 3: S1b Arme auf Tab. 2 (≤ 12 h)

```powershell
& $G -m smrcsp.paket s1b
```
- 8 Klassen × 20 Saaten × 10 Verfahren (L, B, SB in „Muster D&X“ und „L* für alle“, R, RLS, BBC, EF), 3.600 s,
  saat-weise verschränkt.
- Regel Muster (a)–(c) wie in `PAKET_PLAN.md` S1. Das Muster entscheidet **keinen** Halt.
- Prüfung der Gültigkeit: Jeder gelöste Auftrag trifft das Optimum der EF (bzw. den Bestwert) auf 0,01 %.

| Ergebnis | Weiter |
|---|---|
| `URTEIL S1B ok muster=getroffen` oder `muster=nicht_getroffen` bzw. `muster=unvollstaendig` | Block 4 |
| `URTEIL S1B halt_fehler` | Halt: abweichende Optima (Liste in `ERGEBNIS_S1B.md`), nichts korrigieren |

## Block 4: S1G Größenwahl und Gate G-SMRCSP (≤ 8 h)

```powershell
& $G -m smrcsp.paket s1g
```
- Klassen 10/10/10/100, 10/20/10/100, 10/20/20/100, 15/20/20/200 (\|J\|/\|J_B\|/T/N), Saaten 1–10, 3.600 s; RLS,
  BBC, EF, L und SB („Muster D&X“).
- Größe: erste Klasse der Liste mit Median der RLS-Zeit in [300, 3.000] s; es zählen nur Klassen, in denen RLS
  mindestens die Hälfte der Saaten löst. Sonst unter diesen die Klasse am nächsten am Band; löst RLS nirgends die
  Hälfte: `halt_daten`.

| Ergebnis | Weiter |
|---|---|
| `URTEIL S1G ok … gate=bestanden` (RLS/BBC ≤ 0,5 und RLS/EF ≤ 0,8) | Block 5 |
| `URTEIL S1G halt_ef` | Halt: Gurobi auf der EF ist nicht langsamer als RLS. Der Nutzer entscheidet |
| `URTEIL S1G halt_bbc` | Halt: RLS ist kein klarer Fortschritt gegen BBC. Der Nutzer entscheidet |
| `URTEIL S1G halt_fehler` oder `halt_daten` | Halt mit Bericht |

## Block 5: S2 Eichung RLS (≤ 6 h)

```powershell
& $G -m smrcsp.paket s2
```
- Entwicklungsinstanzen der gewählten Klasse, Saaten 2001–2012; Kandidaten `lbc` (C&L-Standard: RstrMIP, K = 10,
  δ = 0,5, Frühabbruch, dann B&C), `lbc-K5-d0.5`, `lbc-K20-d0.5`, `lbc-K10-d0.2`; EF für die Optimumsprüfung.
- Regel: Standard bleibt, solange kein Kandidat das Maß (SGM der Gesamtzeit) um mehr als 10 % senkt und dabei auf
  mindestens 8 von 12 Instanzen schneller ist. Liegen die zwei besten innerhalb von 3 %, rechnet der Treiber selbst
  eine Zusatzrunde (Saaten 2013–2024) im Restbudget und entscheidet auf allen 24.

| Ergebnis | Weiter |
|---|---|
| `URTEIL S2 ok rls=…` | **Halt: Teil 1 fertig.** Bericht an den Nutzer |
| `URTEIL S2 halt_fehler` | Halt mit Fehlerbericht |
| `URTEIL S2 halt_daten` | Halt mit Bericht. Der gepaarte Vergleich ist unvollständig. |

## Schlussbericht Teil 1

In `ergebnisse/paket/BERICHT_TEIL1.md` (kurz, auf Deutsch):
- je Stufe Urteil, Dauer, Zahl der Aufträge (fertig, Fehler), Korrekturen;
- K, Muster (a)–(c) mit Zahlen, gewählte Klasse und Gate-Quotienten, gewählter RLS-Kandidat;
- Auffälligkeiten (z. B. viele Aufträge am Zeitlimit, Speicher);
- danach Commit und Push wie oben.

## Mit dem Mac geprüft (19.12.2026)

- `pytest` in `BDD3/SMRCSP`: alle Tests grün, darunter `tests/test_paket.py` (jede Zeile der Entscheidungstabellen auf
  künstlichen Ergebnissen).
- Rauchtest `paket alle --rauch --ohne-gate` (Kleinform aller Stufen, 30 min): alle Stufen mit Rückgabe 0, kein
  Auftrag mit Fehler; Einzelheiten in `README.md`, Abschnitt „WS08-Paket“.
