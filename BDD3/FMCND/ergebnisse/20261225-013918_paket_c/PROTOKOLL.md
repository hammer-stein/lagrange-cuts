# FMCND Paket C – Protokoll WS08

## Block 0 (25.12.2026, 01:28–01:39)

- Auftrag 497023d5 gepullt; Start auf Wort des Nutzers („starte, wenn es den neuen Lauf gibt, alles am Stück“).
- Kein anderer python.exe-Prozess lief.
- `fmcnd.holen`: 140/140 Dateien mit richtigem SHA-256. `fmcnd.paket bestand` → `URTEIL S0-bestand: ok`
  (Gurobi 10.0.3, numpy 2.4.6, Python 3.11.18).
- `pytest -q tests` (FMCND): 62 passed (31,7 s).
- `..\SSLP`: `pytest -q` → „no tests ran“ (Rückgabe 5). `BDD3/SSLP/tests` und `pytest.ini` stehen nicht im Repo
  (Positivliste in `.gitignore`), auf der WS08 gibt es dort keine Tests. Kein Fehlschlag, nur vermerkt.
- `.venv-torch`: torch 2.8.0+cpu, numpy importierbar.
- Speichermessung `ergebnisse\20261225-012907_speicher` (frei 238 GiB): Spitzen BDD3 K3 189 MiB, RLS R1 215 MiB,
  EF 257 MiB → `URTEIL S0: ok parallel=60`. Laut Auftrag gedeckelt: **P = 48**.
- Suite angelegt: `ergebnisse\20261225-013918_paket_c`.

## Block 1

- `fmcnd.paket_c gesamt` über `fluss.ps1` im eigenen Fenster; Konsole `konsole_gesamt.log`, Rückgabe in
  `konsole_gesamt.log.rc`, Ablauf in `fluss.log`.
