# Stand Gesamtzeit Stufe 3b, WS08

Auftrag: `gesamtzeit/AUFTRAG_STUFE3B.md` (Paket 849f86a).

## Phase 0: Stand prüfen
- Beginn/Ende: 2026-12-11 15:09
- `git pull`: bcd5c94 → 849f86a.
- `x_stern_s50.json`, Modelle NLrb-K37 und NLrb-K7 vorhanden; kein python.exe aktiv; 242 GB frei.
- Ergebnis: bestanden.

## Phase 1: Rauchtest
- Beginn: 2026-12-11 15:09
- Ende: 2026-12-11 15:17. Lauf `20261211-150955_rauch_s3b`, sslp3_50_40_50, Wirt 300 s, B&C-Limit 120 s.
- Ergebnis: bestanden. 4× „fertig … Rückgabe 0“, Stand-Zeilen je Job (ein RLS-Stand mit Limit 120 s). Der Bericht enthält „Alle Stände“, „Gleiche Lücke“ und „Stütze am Optimum“. LP-Abweichung 5,4e-16; B&C-Lösung = x* auf 20/20 gelösten Ständen.
- Hinweis: `bericht` bricht beim Ausgeben in eine Pipe mit UnicodeEncodeError (cp1252, Zeichen ≤) ab. ERGEBNIS.md wird trotzdem vollständig geschrieben. Mit PYTHONIOENCODING=utf-8 gibt es keinen Fehler; der Code bleibt unverändert.
- Rauchordner gelöscht. Korrekturen: keine.

## Phase 2: Lauf
- Beginn: 2026-12-11 15:17
- Lauf `20261211-151741_stufe3b`, Start 15:17:41 (PowerShell-Fenster mit Start-Process; GRB_LICENSE_FILE und PYTHONIOENCODING=utf-8 vorher gesetzt).
- Ende: 2026-12-11 18:31 (Dauer 3,2 h). 48/48 Jobs mit Rückgabe 0; keine Fortsetzung nötig. Korrekturen: keine.

## Phase 3: Rückgabe
- `bericht` (mit PYTHONIOENCODING=utf-8) hat ERGEBNIS.md geschrieben.
- G1 (NLrb-K37 1 % / Lbb mit Regel 0,25 %): 1,383, 7/5, schlechtestes Einzel 6,02 → nicht erfüllt. Schaden: ja (> 1,00).
- Prüfungen: B&C-Optimum gegen z* ≤ 2,2e-8 (300 Stände), LP gegen Schranke ≤ 9,5e-13 (327 Stände), B&C-Lösung = x* 300/300.
- Committet: Laufordner ohne cuts.npz und diese Datei. Lokal, nicht gepusht. Nichts gelöscht.
