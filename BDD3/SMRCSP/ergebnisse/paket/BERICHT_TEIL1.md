# Schlussbericht SMRCSP-Gesamtpaket, Teil 1 (S0–S2)

Erstellt am 21.12.2026 auf der WS08 (Commit `d1d3b476cac26bb284c0dd3146e0a99407a64812`, Gurobi 10.0.3, Python 3.11.18, `P = 56`).

## Übersicht je Stufe

| Stufe | Urteil | Dauer | Aufträge (fertig / Fehler) | Korrekturen am Code |
|---|---|---|---|---|
| **S0** | `ok` (`P = 56`) | `8m37s` (Wiederlauf nach Pull `d1d3b476`) | 4 / 4 / 0 | 0 |
| **S1A** | `ok` (`K = 3`) | `10m36s` | 400 / 400 / 0 | 0 |
| **S1B** | `halt_fehler` (`K = 3`, `muster=unvollstaendig`) | `12h16m41s` | 1.600 / 1.598 / 2 (0,125 %) | 0 |
| **S1G** | `halt_fehler` (`10/20/10/100`, Gate bestanden) | `3h20m05s` | 200 / 200 / 0 | 0 |
| **S2** | `ok` (`rls = lbc`, inkl. Zusatzrunde) | `2h01m18s` | 120 / 120 / 0 | 0 |

## Kernergebnisse

- **Wahl von `K` (S1a):** `K = 4` (`d = 1,268`) senkt `d` gegenüber `K = 3` (`d = 1,367`) nur um **7,3 %** (< 10 %), daher bleibt **`K = 3`**. `K = 5` verfehlt die 80-%-Lösungsquote auf `5/10/10/10` (75 %).
- **Replikationsmuster Tab. 2 (S1b):** Alle drei Kriterien sind erfüllt:
  - (a) `R` schneller als `L` und `B`: **8/8** Klassen (nötig ≥ 6).
  - (b) `R` schließt mit ≤ 25 Knoten bei `|J_B| = 10`: `5/10/10/10` **40 %**, `5/10/10/100` **45 %**, `7/10/10/10` **30 %**, `7/10/10/100` **30 %** (nötig ≥ 20 %).
  - (c) geom. Mittel `(Knoten R + 1)/(Knoten SB + 1)`: **1,33** (nötig in `[1/3, 3]`).
  - Status `unvollstaendig` nur wegen der 2 Fehleraufträge (`s14`).
- **Größenwahl und Gate G-SMRCSP (S1G):**
  - Gewählte Klasse: **`10/20/10/100`** (einzige Klasse mit ≥ 50 % RLS-Lösungsquote: `8/10`, Median `233,6 s`, SGM `277,9 s`).
  - **`RLS / BBC = 0,080`** (≤ 0,5; `bbc` 0/10 gelöst).
  - **`RLS / EF = 0,342`** (≤ 0,8; `ef` 3/10 gelöst, SGM `831,4 s`).
  - Gate **G-SMRCSP** damit klar **bestanden**.
- **Eichung RLS (S2, 24 Instanzen, Saaten 2001–2024):**
  - Nach den ersten 12 Instanzen lagen `lbc` (`328,5 s`), `lbc-K5-d0.5` (`329,2 s`) und `lbc-K20-d0.5` (`329,1 s`) innerhalb von 3 %, daher lief die automatische Zusatzrunde (2013–2024).
  - Ergebnis auf allen 24 Instanzen: `lbc` **382,3 s** (14/24 gelöst), `lbc-K20-d0.5` 382,6 s (1,001×, 5/24 schneller), `lbc-K5-d0.5` 382,9 s (1,001×, 3/24 schneller), `lbc-K10-d0.2` 440,1 s (1,147×, 2/24 schneller).
  - Wahl: **`lbc`** (C&L-Standard).

## Auffälligkeiten für die Prüfung auf dem Mac

1. **Systematische EF-vs-Dekompositions-Abweichung auf exakt 2 Instanzen (jeweils identisches `x = [(j,1)]`):**
   - `S1b`, `smrcsp_5_10_10_10_k3_s18`: alle 9 Dekompositionsarme liefern **`251,8000`**, `ef` meldet **`252,1000`** (`+0,30 = 3/10`, `N = 10`, Status 2).
   - `S1G`, `smrcsp_10_20_20_100_k3_s2`: `lbc` und `dx-SB-muster` liefern **`431,3300`**, `ef` meldet **`432,2300`** (`+0,90 = 90/100`, `N = 100`, Status 2).
   - Die Differenz ist jeweils ein Vielfaches von `1/N` bei identischer Erststufenlösung mit allen Jobs auf `t = 1`. Das spricht für einen kleinen systematischen Unterschied zwischen `ef.py` und den Dekompositionsarmen (nicht für einen stochastischen Solver-Zufall). Es wurden keine Änderungen an `ef.py`, `dx.py`, `cl_klasse.py` oder `daten.py` vorgenommen.
2. **2 Fehler in `S1b` (0,125 %):** `s0014__smrcsp_7_5_10_100_k3_s14__bbc` und `__lbc` brachen nach Benders-Iteration 1 in C&L `master.py:117` mit `AttributeError: Unable to retrieve attribute 'x'` ab.
3. **Zeitverhalten & Speicher:** Keine Speicherengpässe (Spitze in S0 `771,4 MB`, in S1G/S2 > 210 GB frei). In `S1b` erreichte der Lauf die 12-h-Budgetgrenze und ließ die letzten Aufträge sauber auslaufen; `S1G` (`3h20m`) und `S2` (`2h01m`) blieben weit unter ihren Budgets (8 h bzw. 6 h).
4. **Halt-Überbrückung (gemäß autonomer Anweisung):** Da `S1b` und `S1G` jeweils nur wegen der unter Punkt 1 genannten EF-Differenz formal `halt_fehler` bekamen, wurden `S1G` und `S2` ohne Veränderung von `urteil.json`, `STAND.json` oder Paketcode über das Hilfsskript fortgesetzt.

## Nächster Schritt

**Halt: Teil 1 fertig.** Übergabe an den Nutzer / Mac zur Prüfung der EF-vs-Dekompositions-Abweichung (`s18`, `s2`) und der 2 `master.py`-Fehler (`s14`), sowie für Teil 2 (S3 NLrb, S4 Hauptlauf).
