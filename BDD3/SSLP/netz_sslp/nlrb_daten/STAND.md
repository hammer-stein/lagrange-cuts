# Stand Ridge-Pipeline Schritt 1b (NLrb-Daten), WS08

Auftrag: `netz_sslp/AUFTRAG_NLRB_DATEN.md` (Paket 9e9206f).

## Phase 0: Stand prüfen
- Beginn/Ende: 2026-12-10 11:22
- `git pull`: cc07c0c → 9e9206f (Fast-forward).
- Kein python.exe aktiv; 64 physische Kerne, 241,8 von 255,9 GB frei, Last 4 %.
- Ergebnis: bestanden.

## Phase 1: Rauchtest
- Beginn: 2026-12-10 11:22
- Ende: 2026-12-10 12:00 (Dauer 0,6 h statt der geschätzten 20 min; die Orakelzeit zählt nicht zur Wirtsuhr).
- Ergebnis: bestanden. „Lauf fertig“, beide Rückgaben 0.
  - gen101_20_100_50: 292 Zustände, h* > 0 1,00, Master-Prüfung 2,5e-16, 925 s.
  - gen110_50_40_50: 182 Zustände, h* > 0 1,00, Master-Prüfung 3,8e-16, 2245 s.
- Rauchordner `20261210-112301_rauch` gelöscht. Korrekturen: keine.
- Hinweis: Der erste Startversuch nutzte einen falschen venv-Pfad (Repo-Wurzel statt BDD3/SSLP) und lief nicht an. Das war ein Bedienfehler, keine Korrektur am Code.

## Phase 2: Lauf
- Beginn: 2026-12-10 12:00
- Lauf: `20261210-120044`, Start 12:00:44, PowerShell-Fenster mit Start-Process, GRB_LICENSE_FILE vorher gesetzt.
- Ende: 2026-12-10 18:25 (Dauer 6,4 h). Alle 12 Instanzen mit Rückgabe 0 und Abbruch `kein_cut`; keine erreichte 3.600 s Wirtsuhr oder 12 h Wandzeit.
- Fortsetzungen: keine nötig. Korrekturen: keine.
- Zustände insgesamt: 22.797 (1.032–3.298 je Instanz). Master-Prüfung max. rel. 1,4e-11. Anteil h* > 0 zwischen 0,82 und 1,00.

## Phase 3: Rückgabe
- `ERGEBNIS.md` vom Treiber im Laufordner geschrieben.
- Committet: Laufordner (je Instanz zustaende.npz, fertig.json, stdout.log, verlauf.jsonl, reihung.jsonl, orakel_cache.jsonl, auftrag.json; dazu meta.json, ERGEBNIS.md) und diese Datei. Lokal, nicht gepusht.
