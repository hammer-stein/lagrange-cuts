# Lauf 20261203-232550_reihung: Stand 04.12.2026 (Teil 1 von 2)

Geschrieben von Claude auf der WS08.

## Ablauf

- **Rauchtest** (03.12., 22:28–23:20): 13/13 Arme Rückgabe 0, „fertig: LB …“ vorhanden. Dauer 52 min statt der
  geschätzten 15–25 min.
- **Fehlstart** (03.12., 23:20): Alle 52 Arme brachen nach 1 s ab (`GurobiError: License expired 2024-10-28`). Ursache
  ist der Startbefehl aus `AUFTRAG_REIHUNG.md`: Windows PowerShell 5.1 entfernt bei `Start-Process -ArgumentList` die
  doppelten Anführungszeichen, `$env:GRB_LICENSE_FILE` wurde im neuen Fenster nicht gesetzt. Korrektur: die Variable
  vorher im aufrufenden Fenster setzen, das neue Fenster erbt sie. Fehlordner gelöscht.
- **Hauptlauf** (Start 03.12., 23:25:50): Alle 52 Kombinationen gleichzeitig. Last nach 30 min: 62 % Prozessorzeit
  (78,8 % „Processor Utility“), 223 GB frei.
- **Abbruch** (04.12., etwa 10:33–10:36, nach 11,1–11,2 h): Alle Prozesse endeten gleichzeitig. Kein Neustart, keine
  Abmeldung, keine Fehler- oder Absturzeinträge; das Konsolenfenster des Laufs war weg. Wahrscheinlich wurde das
  Fenster geschlossen. `meta.json` hat daher weder `ende` noch `rueckgaben`.
- Bis dahin fertig: 44 von 52 Kombinationen, darunter **9 der 13 Arme vollständig** (alle 4 Instanzen).

## In diesem Commit (Teil 1)

`meta.json` und die 9 vollständigen Arme mit je 4 Instanzen:
cl, lg, lg_sicher_v0.5_b0.2, reih_zent_b0.05_s0, reih_zent_b0.05_s0.1, reih_zent_b0.1_s0.1, reih_zent_b0.2_s0.1,
zykl_zent_b0.05_s0.1, lg_sicher_v0.5_b0.2_oa.

## Noch offen (Teil 2)

| Arm | fertig im Hauptlauf | Nachlauf |
|---|---|---|
| reih_zent_b0.05_s0.3 | sslp1_20_100, sslp2_30_70, sslp3_40_50 | sslp1_50_40 |
| reih_rls_b0.05_s0.1 | sslp1_20_100, sslp3_40_50 | sslp2_30_70, sslp1_50_40 |
| lg_sicher_v0.5_b0.2_oa_s0.1 | sslp1_20_100, sslp3_40_50 | sslp2_30_70, sslp1_50_40 |
| lg_sicher_v0.5_b0.2_oa_s0.3 | sslp3_40_50 | sslp1_20_100, sslp2_30_70, sslp1_50_40 |

Die 8 abgebrochenen Kombinationen ließen sich nicht fortsetzen: Beide Wirte (`reihung/wirt.py`, `sslp_wirte/lg.py`)
schreiben keinen Zwischenstand, und `reihung.jsonl`/`mittel.jsonl` enthalten nur Kennzahlen (keine Cuts, keine
λ-Vektoren, keine untere Schranke; die steht erst am Ende in `ergebnis.json`). Sie rechnen deshalb seit 04.12., 11:04
**von vorn** neu, in denselben Ordnern mit derselben `auftrag.json` (`python -m reihung.lauf _einzel <ordner>`, alle 8
gleichzeitig, sonst nichts auf der WS08). Teilstände des Hauptlaufs je Kombination in `abgebrochen_20261204/`,
Rückgaben in `nachlauf.json`. Der Nachlauf läuft unter deutlich geringerer Last (16 % Prozessorzeit nach 25 min).

**Pfad identisch:** In den ersten 3–75 Iterationen je Kombination stimmen Auswahl, Cut ja/nein, λ* gefunden und h*
mit dem Hauptlauf exakt überein. Das Verfahren ist offenbar deterministisch; der Nachlauf liefert also denselben Lauf,
nur die Wandzeiten unterscheiden sich. Erwartetes Ende: 04.12. etwa 23 Uhr (neue Arme an der 12-h-Grenze) bis 2 Uhr
(4b-Arme, ohne Zeitgrenze).

## Teil 2 (04.12.2026, nachmittags): Nachläufe beendet

Auf Nutzerentscheid (Auftrag `reihung/AUFTRAG_VERGLEICH.md`, Phase 0) wurden alle 8 Nachläufe am 04.12. um 13:51
beendet (`taskkill /T` auf den Starter, danach keine `python.exe` mehr). Sie werden ersetzt durch den Vergleichslauf
(neue Arme `reih_zent_b0.05_s0.3`, `reih_rls_b0.05_s0.1`, mit `lg` und Hauptarm unter gleicher Last) und den
4b-Neulauf (Arme `lg_sicher_v0.5_b0.2_oa_s0.1`, `_oa_s0.3`, Auftrag der NLbb-Sitzung).

**In Teil 2 committet:** die im Hauptlauf fertigen Instanzen der 4 unvollständigen Arme, nur als Vergleich der
MILP-Zahlen: `reih_zent_b0.05_s0.3` (sslp1_20_100, sslp2_30_70, sslp3_40_50), `reih_rls_b0.05_s0.1` (sslp1_20_100,
sslp3_40_50), `lg_sicher_v0.5_b0.2_oa_s0.1` (sslp1_20_100, sslp3_40_50), `lg_sicher_v0.5_b0.2_oa_s0.3` (sslp3_40_50).

**Nicht committet** (nur lokal auf der WS08): die 8 abgebrochenen Kombinationen mit `abgebrochen_20261204/`
(Hauptlauf) und `nachlauf_beendet_20261204/` (beendeter Nachlauf) sowie `nachlauf.json` (ohne Ende und Rückgaben).

## Konsequenz (Nutzerentscheid 04.12.2026)

Ab jetzt baut jeder Lauf **Meilensteine** ein: regelmäßig gesicherte Zwischenstände, aus denen er nach einem Abbruch
weiterlaufen kann, und ausreichend laufende Dokumentation (Schranke je Iteration, ungepufferte Ausgabe, fortlaufende
Rückgaben). Einzelheiten in `README.md` (Abschnitt „Regel für alle neuen Läufe“).
