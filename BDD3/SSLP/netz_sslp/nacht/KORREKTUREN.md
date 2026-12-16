# Nachtlauf WS08: Korrekturen

Je Korrektur: Block, Datei, Fehler, Änderung. Höchstens 3 je Block.

## S2, Korrektur 1 (16.12., auf Nutzerentscheid, keine Selbstkorrektur)

- Datei: `gesamtzeit/switch_lernen.py`, Funktion `daten` und `loio`.
- Fehler: Bewertungsgruppe `<lauf>/<instanz>` ohne Arm. Bei `s1_O` (4 Arme) überschrieben sich je Instanz `t_ref`,
  bester Stand und feste Regeln (es blieb SPU-B); die Aufrufe aller Arme wurden gegen diese Bezüge gewertet.
- Änderung: Bewertungseinheit `<lauf>/<arm>/<instanz>`; Auslassgruppe für leave-one-instance-out bleibt die ganze
  Instanz `<lauf>/<instanz>` (alle Arme zugleich ausgelassen, kein Durchsickern über Arme). Kopfzeile zählt Instanzen
  und Instanz × Arm. Regeln, Schwellen, Merkmale unverändert. Ergebnisse gen und s200 unverändert (je 1 Arm).
- Nutzer 16.12.: „Beheben, neu, Bericht“. Altes Ergebnis `S2_20261216-070306` bleibt als fehlerhaft stehen.