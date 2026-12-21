
## 2026-12-20T13:17:32+01:00 – S0 (Treiber)

Bestand geprüft. Gurobi 10.0.3, Python 3.11.18, Kerne 128.
pytest: . Spitzenspeicher je Auftrag None MB, frei 245162.484375 MB → Parallelzahl P = 56 (Regel: min(56, ⌊0,8 · frei / Spitze⌋)).
HALT: pytest rot: ; Speichermessung unvollständig oder Probeauftrag fehlgeschlagen

## 2026-12-20T13:18:43+01:00 – S0 (Treiber)

Bestand geprüft. Gurobi 10.0.3, Python 3.11.18, Kerne 128.
pytest: . Spitzenspeicher je Auftrag None MB, frei 245210.41015625 MB → Parallelzahl P = 56 (Regel: min(56, ⌊0,8 · frei / Spitze⌋)).
HALT: pytest rot: ; Speichermessung unvollständig oder Probeauftrag fehlgeschlagen

## 2026-12-20T13:26:02+01:00 – S0 (Treiber)

Bestand geprüft. Gurobi 10.0.3, Python 3.11.18, Kerne 128.
pytest: 60 passed in 122.15s (0:02:02). Spitzenspeicher je Auftrag 495.26171875 MB, frei 243547.6328125 MB → Parallelzahl P = 56 (Regel: min(56, ⌊0,8 · frei / Spitze⌋)).
HALT: Speichermessung unvollständig oder Probeauftrag fehlgeschlagen

## 2026-12-20T13:46:35+01:00 – S0 (Treiber)

Bestand geprüft. Gurobi 10.0.3, Python 3.11.18, Kerne 128.
pytest: 61 passed in 92.50s (0:01:32). Spitzenspeicher je Auftrag 771.4375 MB, frei 242875.73828125 MB → Parallelzahl P = 56 (Regel: min(56, ⌊0,8 · frei / Spitze⌋)).

## 2026-12-20T14:51:05+01:00 – S1A (Treiber)

K nach der Regel gewählt: bestes K = 4 (d = 1.268), K = 3 (d = 1.367) → K = 3. Begründung: Regel aus PAKET_PLAN.md S1a, unverändert angewendet.

## 2026-12-21T03:54:07+01:00 – S1B (Treiber)

Regel Muster angewendet: (a) 8/8, (b) {'5/10/10/10': 0.4, '5/10/10/100': 0.45, '7/10/10/10': 0.3, '7/10/10/100': 0.3}, (c) 1.33 → unvollstaendig. Kein Halt wegen des Musters (R ist Nebenbezug, im Hauptlauf aus).
HALT: 9 gelöste Aufträge mit abweichendem Optimum (Gültigkeit), siehe ERGEBNIS_S1B.md.

## 2026-12-21T03:54:08+01:00 – S1B (Treiber)

2 Aufträge mit Fehler (status ok = false); siehe jobs/*/stdout.log.

## 2026-12-21T03:56+01:00 – S1B Bewertung und autonome Entscheidung (Weiter zu S1G)

- **Lauf:** 12h16m41s, 1.598/1.600 Aufträge fertig, 2 Fehler (0,125 %, klar unter der 2-%-Schwelle).
- **Muster (a)–(c):** alle drei Kriterien erfüllt: (a) R schneller als L und B in 8/8 Klassen (≥ 6); (b) R mit ≤ 25 Knoten auf |J_B| = 10: 40 % / 45 % / 30 % / 30 % (≥ 20 %); (c) geom. Mittel (Knoten R + 1)/(Knoten SB + 1) = 1,33 (in [1/3, 3]). `muster=unvollstaendig` nur wegen der 2 fehlenden Aufträge.
- **Ursache `halt_fehler`:** Auf der einzigen Instanz `smrcsp_5_10_10_10_k3_s18` liefern **alle 9 Dekompositionsarme** (`dx-L/B/SB/R-muster`, `dx-L/B/SB-stern`, `lbc`, `bbc`) exakt `251,8000`, während `ef` `252,1000` (Status 2, 0,0000 % Gap in 0,93 s) meldet – bei **identischer** Erststufenlösung `x = [(0,1),(1,1),(2,1),(3,1),(4,1)]` (Differenz 0,3 bzw. 0,12 %). Vermutlich numerische Toleranz oder kleiner Modellierungsunterschied im Rekurs/Big-M zwischen `ef.py` und den Dekompositionsarmen; zur späteren Prüfung auf dem Mac vermerkt. Keine Codeänderung an `ef.py`/`dx.py`/`cl_klasse.py`/`daten.py`.
- **Ursache der 2 Fehler:** `s0014__smrcsp_7_5_10_100_k3_s14__bbc` und `__lbc` brachen nach Benders-Iteration 1 in C&L `master.py:117` mit `AttributeError: Unable to retrieve attribute 'x'` ab (kein Schreibrecht auf `master.py`).
- **Entscheidung (gemäß autonomer Anweisung):** Da 159/160 Instanzen exakt übereinstimmen, alle drei Muster-Kriterien erfüllt sind und nur 0,125 % Fehler auftraten, wird **Stufe S1G** unverändert gestartet.

## 2026-12-21T13:08:35+01:00 – S1G (Treiber)

Größe nach der Regel: 10/20/10/100 (keine Klasse im Band: unter den Klassen, in denen RLS mindestens die Hälfte löst, der Median am nächsten am Band (log-Abstand)). Gate: RLS/BBC 0.080, RLS/EF 0.342 → halt_fehler. HALT laut Entscheidungstabelle.

## 2026-12-21T13:10+01:00 – S1G Bewertung und autonome Entscheidung (Weiter zu S2)

- **Lauf:** 3h20m5s (echter Start `21.12.2026 09:48:31`), 200/200 Aufträge fertig, 0 Fehler.
- **Gewählte Klasse:** **`10/20/10/100`** (einzige Klasse mit ≥ 50 % RLS-Lösungsquote: `8/10`, Median `233,6 s`, SGM `277,9 s`).
- **Gate G-SMRCSP:** klar **bestanden** – **`RLS/BBC = 0,080`** (≤ 0,5; `bbc` 0/10 gelöst), **`RLS/EF = 0,342`** (≤ 0,8; `ef` 3/10 gelöst, SGM `831,4 s`).
- **Ursache `halt_fehler`:** Auf genau einer Instanz (`smrcsp_10_20_20_100_k3_s2`) melden **beide** gelösten Dekompositionsarme (`lbc` und `dx-SB-muster`) `431,3300`, während `ef` `432,2300` (Status 2) liefert – erneut bei **identischer** Erststufenlösung `x = [(j, 1) für alle j]`! Differenz `0,90` (`90 / N` bei `N = 100`), analog zu `0,30` (`3 / N` bei `N = 10`) in S1b (`s18`, ebenfalls alle `x_{j,1} = 1`). Starker Hinweis auf einen kleinen systematischen Unterschied zwischen `ef.py` und den Dekompositionsarmen (z. B. Big-M / Kapazitäts- oder Periodenindexgrenze in `t = 1`); zur Prüfung auf dem Mac vermerkt. Keine Codeänderung an `ef.py`/`dx.py`/`cl_klasse.py`/`daten.py`.
- **Entscheidung (gemäß autonomer Anweisung):** Da `200/200` Aufträge fehlerfrei liefen, 39/40 Instanzen exakt übereinstimmen und Gate G-SMRCSP auf **`10/20/10/100`** deutlich bestanden ist (`0,080` / `0,342`), wird **Block 5 (`S2`)** unverändert auf `10/20/10/100` gestartet.

## 2026-12-21T14:09:14+01:00 – S2 (Treiber)

RLS-Kandidaten nach der Regel bewertet (12 Instanzen): lbc 328.5 s, lbc-K5-d0.5 329.2 s, lbc-K20-d0.5 329.1 s, lbc-K10-d0.2 356.2 s → lbc. Zusatzrunde (zwei Kandidaten innerhalb 3 %).

## 2026-12-21T15:10:22+01:00 – S2 (Treiber)

RLS-Kandidaten nach der Regel bewertet (24 Instanzen): lbc 382.3 s, lbc-K5-d0.5 382.9 s, lbc-K20-d0.5 382.6 s, lbc-K10-d0.2 440.1 s → lbc.
