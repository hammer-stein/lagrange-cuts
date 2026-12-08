# Stand des Laufs Gesamtzeit, Stufe 1 (WS08)

Geführt von Claude auf der WS08 nach `gesamtzeit/AUFTRAG_GESAMTZEIT.md`.

## Phase 0: Stand prüfen

- Beginn und Ende: 07.12.2026, 19:59.
- `git pull`: Stand `33f7948`.
- `ARME`: `reih_zent_b0.05_s0.3`, `nrls_s0.1`, `reih_zent_b0.05_s0.1`, `lg`, `cl_regel`, `cl`; `GITTER` `[0.25, 0.5, 0.75, 1.0, 1.5, 2.0]`; `QUELLE` vorhanden.
- Kein anderer Python-Prozess; 64 physische Kerne bei 1 % Last; 239,9 GB von 255,9 GB Speicher frei.
- Ergebnis: bestanden.

## Phase 1: Rauchtest

- Beginn 07.12.2026, 19:59:14; Ende 20:55:29 (56 min). Ordner `20261207-195914_rauch`, Instanz sslp3_20_100_200, Wurzel und B&C je 300 s.
- Alle 6 Arme mit Rückgabe 0; je Job „Master-Zeilen gesichert“ und eine Zeile je Stand (alle „Limit“, bei 300 s normal).
- Orakel-Cache: NLrb σ 0,1: 51 Treffer, 0 Abweichungen, 0 neu gerechnet; NLrb σ 0,3: 0 Treffer, 0 Abweichungen, 73 neu gerechnet; NRLS σ 0,1: 0 Treffer, 0 Abweichungen, 5 neu gerechnet.
- Bericht läuft durch: LP-Abweichung höchstens 3,72e-16 über 6 Stände; Optimum nicht prüfbar, weil kein Stand gelöst wurde.
- Ergebnis: bestanden, keine Korrekturen. Rauchordner gelöscht.

## Phase 2: Lauf

- Gestartet 07.12.2026, 20:55:47, im eigenen PowerShell-Fenster. Ordner `20261207-205547_gesamtzeit`.
- Nach dem Start: 18 Jobs aktiv (12 × Lbb, je 2 × NLrb σ 0,1, NLrb σ 0,3 und NRLS σ 0,1), 12 Orakel-Caches für NLrb σ 0,1 kopiert, keine Fehler.
- Lastprüfung nach 30 min (21:26): CPU-Last 44 % aller logischen Kerne, 218,0 von 255,9 GB Speicher frei, 86 Python-Prozesse, keine Fehler; 1 Job fertig (Lbb sslp3_50_40_200, Rückgabe 0). Unauffällig, kein Eingriff.
- 08.12.2026, 03:58: **Job NLrb σ 0,1 (`reih_zent_b0.05_s0.1`) / sslp3_50_40_200 mit Rückgabe 1** in der Wurzel (bis dahin 67 Treffer im Cache, 0 Abweichungen, 114 Suchen neu gerechnet). Fehler im Orakel:
  `RuntimeError: Lagrange-Unterproblem s=128: keine Lösung (Status 9)`, ausgelöst in `sslp_wirte/modell.py` (`Szenario.lagrange`), aufgerufen aus `netz_sslp/orakel_labels.py` (`iterlag_separation`) über `reihung/orakel_r.py` (`suche`).
  Status 9 ist das Zeitlimit von Gurobi: Das Budget der Suche lief zwischen der Prüfung `zeit_rest() > 0` und dem MILP ab, sodass das Unterproblem ohne Lösung endete.
  Das ist ein Fehler im Orakel und nach dem Auftrag nicht selbst korrigierbar (nur `gesamtzeit/lauf.py` ist erlaubt). Keine Korrektur, kein zweiter Treiber. Die übrigen Jobs laufen weiter (Stand 04:01: 41 von 72 fertig, die anderen 40 mit Rückgabe 0). Dem Nutzer gemeldet.
- 08.12.2026, 10:00: Entscheidung des Nutzers: den Job **unverändert nachrechnen** (ohne Code-Änderung), mit `--fortsetzen`, sobald der Treiber fertig ist.
- Stand 08.12.2026, 09:57: 47 von 72 fertig. Alle 36 Jobs ohne Orakel sind fertig, Rückgabe 0. Es laufen 6 Orakel-Jobs, 19 warten. Die CPU-Last liegt nur bei etwa 25 %, weil höchstens 6 Orakel-Jobs gleichzeitig laufen dürfen; deshalb wird die geschätzte Dauer von 15–22 h voraussichtlich überschritten.
- 08.12.2026, gegen 17 Uhr: Auf Wunsch des Nutzers wurde ein **Zwischenstand gepusht**, während der Lauf weiterrechnet. Committet sind
  die Ordner der 51 Jobs mit Rückgabe 0 (von 72), außerdem `meta.json` (Stand der Rückgaben) und
  `ZWISCHENSTAND.md`. Den Zwischenstand hat `gesamtzeit.lauf.bericht` nur aus vorhandenen Dateien erzeugt, ohne neue Rechnung. Er hat
  zwei Teile:
  - Teil A: Lbb, RLS (Regel) und RLS (veröffentlicht) auf allen 12 Instanzen.
  - Teil B: alle 6 Arme auf den 3 Instanzen, auf denen alle 6 fertig sind (sslp1_50_40, sslp2_50_40, sslp1_40_50).
  Laufende und wartende Jobs sowie der fehlgeschlagene Job kommen mit dem Ergebnis nach Laufende.
