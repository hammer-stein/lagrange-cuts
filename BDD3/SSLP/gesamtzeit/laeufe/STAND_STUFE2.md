# Stand Gesamtzeit Stufe 2 auf der WS08

Auftrag: `gesamtzeit/AUFTRAG_STUFE2.md` (Paket 6ac11ab).

## Phase 0: Stand prüfen

- Am 09.12.2026 bestanden.
- `git pull` ergab 6ac11ab.
- Die Prüfzeile gab `12 {'reih_zent_b0.05_s0.1': [1.0], 'lg': [0.25, 'ende'], 'cl_regel': [0.25, 'ende', 'frueh']} 12` aus.
- Kein anderer python.exe lief.
- Die WS08 hat 64 physische und 128 logische Kerne bei etwa 3 % Last.
- Frei waren 238,6 GB von 255,9 GB Speicher.

## Phase 1: Rauchtest

- Beginn 09.12.2026 11:05 (sslp3_50_40_50, --zeit 300 --bnc-limit 300, Label rauch2).
- Stand 12:36:
  - Lbb und RLS sind fertig, beide mit Rückgabe 0.
  - NLrb steht nach 100 Runden bei 204 s Wirtsuhr, gegenüber 5.311 s Wandzeit und 5.107 s Orakelzeit. Die Orakelzeit zählt laut Protokoll nicht zur Wirtsuhr, der Job läuft also normal.
  - Er braucht aber deutlich länger als die angesetzten 45 min.
- Ende 13:07: bestanden, keine Korrekturen.
  - Alle drei Jobs liefen mit Rückgabe 0. Jeder schrieb „Master-Zeilen gesichert“ und meldete seinen Stand als optimal.
    - NLrb: 1 s bei 1 %.
    - Lbb: 1 s bei 0,25 %.
    - RLS: 11 s für den gemeinsamen Stand [0,25 %, Ende, Frühabbruch].
  - Orakel-Cache: 0 Treffer, 0 Abweichungen, 134 neu gerechnet.
  - `lastprobe.jsonl` hat 25 Einträge, `meta.json` enthält `jobzeiten`.
  - Der Bericht läuft durch und trägt die Überschrift „Stufe 2“.
    - Die LP-Abweichung beträgt höchstens 3,6e-16, die Abweichung vom Optimum höchstens 6,2e-9.
- Der NLrb-Job brauchte etwa 2 h Wandzeit für 300 s Wirtsuhr, davon war fast alles Orakelzeit. Im Volllauf ist NLrb daher vermutlich der Engpass, möglicherweise bis an die 12-h-Grenze der Wandzeit.
- Den Rauchordner `20261209-110546_rauch2` habe ich gelöscht.

## Phase 2: Lauf

- Start 09.12.2026 13:07:27, Ordner `gesamtzeit/laeufe/20261209-130727_stufe2`, Start-Process mit GRB_LICENSE_FILE aus der startenden Shell; alle 36 Jobordner sofort angelegt.
- 13:09: 122 Python-Prozesse laufen, darunter alle 48 Orakel-Suchprozesse (12 × 4).
- Lastprüfung 13:38 (31 min nach dem Start):
  - Die CPU-Last liegt im Mittel bei 33 % aller logischen Kerne (28–39 %), frei sind 229,6 GB von 255,9 GB Speicher. Beides liegt unter der Meldeschwelle.
  - 15 Jobs sind fertig, alle mit Rückgabe 0: 11 von Lbb, 4 von RLS. Kein Job hat einen Traceback.
  - NLrb steht nach 31 min Wandzeit erst bei 49–139 s Wirtsuhr. Bei diesem Tempo greift bei mehreren NLrb-Jobs vermutlich die Wandzeitgrenze von 12 h (`WAND_MAX`), also gegen 01:07, bevor sie 3.600 s Wirtsuhr erreichen. Danach folgt der B&C mit höchstens 1 h.
- Stand 14:59: 25 von 36 Jobs sind fertig, alle mit Rückgabe 0.
  - Lbb und RLS sind mit je 12 von 12 Jobs fertig, alle 59 ihrer Stände sind optimal gelöst.
  - Von NLrb ist 1 von 12 Jobs fertig: sslp1_20_100_50 mit Abbruch kein_cut bei 746 s Wirtsuhr nach 5.460 s Wandzeit.
  - Die übrigen 11 NLrb-Jobs stehen nach rund 6.700 s Wandzeit bei 196–883 s Wirtsuhr.
- Stand 17:58: 31 von 36 Jobs sind fertig, alle mit Rückgabe 0. Kein Job hat einen Traceback.
  - Von NLrb sind 7 von 12 Jobs fertig. Alle endeten mit kein_cut, bei 746–1.358 s Wirtsuhr und 1,5–4,6 h Wandzeit, und alle Stände bei 1 % sind optimal gelöst.
  - Die übrigen 5 NLrb-Jobs stehen nach etwa 4,8 h Wandzeit bei 952–1.532 s Wirtsuhr.
- Stand 21:48: 35 von 36 Jobs sind fertig, alle mit Rückgabe 0. Offen ist nur noch NLrb sslp1_50_40_50: 357 Runden, 1.865 s Wirtsuhr nach 8,7 h Wandzeit. Endet er nicht vorher mit kein_cut, greift die 12-h-Grenze gegen 01:07.
- 09.12. 22:08: Der Nutzer hat den Push der Stufe-2-Ergebnisse freigegeben. Paket 8ad47c8 (Ridge-Daten) ist gezogen und startet direkt nach Stufe 2.
- Ende 09.12.2026 gegen 22:15: Der Treiber meldete „Lauf fertig“, alle 36 Jobs haben Rückgabe 0. Die Laufzeit betrug etwa 9 h.
  - Der letzte Job, NLrb sslp1_50_40_50, endete mit kein_cut bei 2.057 s Wirtsuhr nach 9,1 h Wandzeit.
  - Alle NLrb-Jobs endeten mit kein_cut, die 12-h-Grenze der Wandzeit griff nie.
- Korrekturen: keine. Nachrechnungen: keine.
- Die Last blieb unter der Meldeschwelle: 33 % der logischen Kerne nach 30 min, Lastfaktoren 0,98–1,06.

## Phase 3: Rückgabe

- Der Bericht `ERGEBNIS.md` ist erzeugt.
- **G1 ist erfüllt:** Das SGM-Verhältnis von NLrb σ 0,1 (1 %) zu Lbb mit Regel (0,25 %) beträgt 0,641. NLrb ist auf 12 von 12 Instanzen schneller, das schlechteste Einzelverhältnis ist 0,95. Lastbereinigt beträgt das Verhältnis 0,664.
- Prüfungen:
  - 71 Stände sind gelöst, die größte Abweichung von z* beträgt 1,0e-8, die LP-Abweichung höchstens 9,5e-13.
  - Die Orakel-Caches haben 0 Abweichungen.
- Push vom Nutzer am 09.12. freigegeben.
