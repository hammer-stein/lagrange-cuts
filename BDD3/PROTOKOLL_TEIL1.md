# Protokoll Teil 1 aller vier Probleme (WS08, Auftrag `BDD3/AUFTRAG_TEIL1_ALLE.md`)

## Block 0 (26.12.2026)

- **Pull:** 20:0x `git pull` fast-forward c0f88496 → 93f37349 (a513e282, bf6880ea, 93f37349). Das laufende FMCND-
  `potenzial_orakel` (`fluss_orakel.ps1`, Start 18:53:27) läuft weiter. Seine 12 Orakel-Aufträge liefen beim Pull
  schon alle (6/12 `orakel.json` fertig), sie haben den alten Code geladen.
- **Tests** (mit `GRB_LICENSE_FILE`):
  - FMCND: 62 bestanden, 1 gescheitert. `test_leerer_lernpfad_wird_vermerkt_und_uebersprungen` ruft
    `python="/usr/bin/false"` auf, einen Mac-Pfad, den es unter Windows nicht gibt (`FileNotFoundError`). Dieselbe
    Prüfung mit Gits `false.exe` besteht (leer.json, Überspringen, Ausnahme ohne `leer_ok`). Kein Codefehler.
  - SMRCSP 68 bestanden, CFLS alle bestanden, SNIP 5 bestanden.
  - SSLP: „no tests ran“, weil `BDD3/SSLP/tests` nicht im Repo liegt (wie am 25.12.).
- **Anschluss an den laufenden FMCND-Lauf geprüft** (Trockenlauf mit dem neuen Code):
  - Die 12 vorhandenen Probe-Aufträge in `S3_E` (6 Instanzen × RLS\*/Orakel): `auftrag.json` ist gleich dem, was der
    neue Code erzeugt. Sie werden übersprungen, ebenso ihre `orakel.json` aus dem laufenden `potenzial_orakel`.
    6 neue Instanzen (r04.3, r04.9, r05.5, r05.9, r07.1, r08.9) rechnen neu.
  - `teil1_alle.ps1` wartet auf `ende potenzial_orakel` in `fluss_orakel.log`. Diese Zeile schreibt
    `fluss_orakel.ps1` am Ende.
  - **Befund Lernpfade:** Nicht 58, sondern nur **30 von 60** Lernpfaden haben `zustaende.npz`. 28 Pfade sind
    „fertig“ mit `zustaende: 0` (`abbruch: zeit`, Wirtsuhr 3600 s aufgebraucht, nie ein Zustand gesichert), 2 Pfade
    (r05.7-c0.4, r08.7-c0.4) ohne `fertig.json` (OrakelZeitlimit). Der alte `GESAMT halt` nannte als erstes
    `r05.3-c0.4-s32: Lernpfad ohne Zustände (Rückgabe 0)`. Das ist einer der 28, nicht einer der zwei
    OrakelZeitlimit-Pfade (Berichtigung meines Berichts vom 26.12.).
  - Folge für `fmcnd.paket_c teil1`: Die 30 Pfade ohne Zustände rechnen je zweimal neu (parallel zur Probe). Bleiben
    sie leer, bekommen sie `leer.json`. Darunter sind 4 der 6 Prüfinstanzen (`*.9-c0.6-s32`: r06.9, r07.9, r08.9,
    r09.9). Dann endet FMCND erwartbar mit `Prüfinstanzen ohne Lernpfad` (rc ≠ 0), aber erst nach der Probe:
    `potenzial.json` und `potenzial_orakel.json` mit 12 Instanzen entstehen trotzdem, `teil1.json` nicht. Die Kette
    geht dann zu SMRCSP weiter.
- **Suiten:**
  - SMRCSP `ergebnisse\20261226-201214_teil1`
  - CFL-S `ergebnisse\20261226-201214_paket_c`
  - SNIP `ergebnisse\20261226-201242_paket_c`
- **Selbstkorrektur SNIP 1/3** (`snip_wirt\paket_c.py`, `k4_pruefen`): `anlegen` brach mit „Vollständiger bestandener
  K4-Nachweis aus Paket B erforderlich“ ab. Der Code verlangte `ok = true` in allen 12 Paaren. `AUFTRAG_PAKET_C.md`
  (SNIP) definiert den Nachweis als `erste_abweichung = None` in allen 12 Paaren (lbc 50/70/90 sind nur kürzer). Die
  Prüfung folgt jetzt dem Auftrag (zusätzlich `gemeinsam > 0`). `tests\test_paket_c.py` 5 bestanden.
- **Start:** 20:12:53 `teil1_alle.ps1` (PID 39168, eigenes Fenster), „warte auf FMCND potenzial_orakel“.

## Neuer Gesamtplan (Auftrag vom 27.12.2026, Commits 99e7bddb, 687fed73)

### Block 0 (27.12.2026)

- **Pull** vor dem Anhalten (Nutzer: „pull update des gesamtplans“): fast-forward → 687fed73. Die laufenden Prozesse
  hatten den alten Code geladen. Bis zum Anhalten startete kein neuer Unterprozess.
- **Angehalten** 10:00:31: `taskkill /PID 39168 /T /F` (Fenster `teil1_alle.ps1` mit FMCND-`teil1`, PIDs 28952 und
  40980 im Baum). Danach lief kein `python.exe` mehr.
  - Abgebrochen wurden die Orakel-Aufträge r05.5 und r08.9 (`c0.2-s16__orakel`, ohne `ergebnis.json`). r04.9 Orakel
    war kurz vorher fertig geworden. Die RLS\*-Aufträge der 6 gestrichenen Instanzen waren fertig. Für sie lief noch
    kein Orakel-Wechsel. Alles bleibt liegen.
  - FMCND-Lernpfade nach dem Abbruch: **30 mit `zustaende.npz`, 30 mit `leer.json`**. Alle 30 Nachläufe waren schon
    beendet. Wieder 0 Zustände, auch bei regulärem Ende (`kein_cut`, z. B. r06.7-c0.4: 111 Runden, 1031
    Orakel-Aufrufe). Die `leer.json` bleiben, die Klärung macht der Mac vor Teil 2.
- **Tests** (mit `GRB_LICENSE_FILE`):
  - FMCND 66 bestanden, SMRCSP 68 bestanden, CFLS alle bestanden.
  - SNIP: 3 bestanden, 2 gescheitert. `test_rls_hauptlauf_auftrag_staende_und_orakel[k1_2, k2_3]`: Der neue
    `stand_job` läuft als eigener Prozess und lädt die Instanz von der Platte (`daten\frisch\k1\nonint_k1.txt`). Der
    Test erzeugt `k1`/`k2` aber nur in `tmp_path` und ersetzt `laden` per monkeypatch, und das sieht der Unterprozess
    nicht.
  - Das ist ein Fehler im Testaufbau, nicht im Lauf: Die echten Instanzen liegen auf der Platte. Gegenprobe mit
    `WECHSEL_POOL = 1` (Stände im eigenen Prozess): 5/5 bestanden.
- **Suiten:**
  - SMRCSP `ergebnisse\20261227-100402_teil1`
  - CFL-S `ergebnisse\20261227-100402_paket_c`
  - SNIP `ergebnisse\20261227-100402_paket_c`
  - Die Suiten vom 26.12. bleiben unbenutzt liegen.

### Block 1

- 10:04:09 `teil1_alle.ps1` gestartet (PID 39720).
- **FMCND** 10:04:10, rc 0: `URTEIL TEIL1 fertig: Lerndaten nicht gestartet, Potenzial Paper faktor=1.957
  siege=2/6, Orakel-Wechsel faktor=0.419 siege=5/6 p=0.219`. Es wurde nichts neu gerechnet, nur aus den 6 fertigen
  Instanzen ausgewertet. Die Tabelle je Instanz steht im FMCND-PROTOKOLL (Abschnitt „URTEIL Potenzial-Orakel frei“).
  Kein Wert ist zensiert, weil die Probe ohne Kappen lief.
- **SMRCSP** gestartet 10:04:10.
- **SMRCSP** fertig 19:28:39, rc 0, Laufzeit 9 h 24 min:
  `URTEIL TEIL1 fertig: Lerndaten nicht gestartet, Potenzial Paper faktor=0.719 siege=2/6, Orakel-Wechsel
  faktor=0.837 siege=2/6 p=1.000`
  - Lerndaten „nicht gestartet“ ist so gewollt. `smrcsp/teil1.py` ruft `teil1(w, suite, None)` auf, die Lerndaten
    liegen aus Paket C vor (S3b 24.12.: 49 551 Zustände aus 12 Lernpfaden).
  - Statistik:
    - Paper: SGM 247,7 gegen 344,4, 2 Siege, 3 Niederlagen, gelöst 3 gegen 4.
    - Orakel-Wechsel: SGM 184,6 gegen 220,7, 2 Siege, 3 Niederlagen, gelöst 5 gegen 3.
  - Keine unverträglichen Schranken.
  - Lesart laut Auftrag: Der Orakel-Faktor liegt unter beiden Regeln **nicht** über 0,90 (0,719 bzw. 0,837). Damit
    greift „kein Potenzial für Bauform C“ nicht. p = 1,000, die Siege sind nicht abgesichert.

  | Instanz | RLS\* Paper | Orakel Paper | zens. | RLS\* Wechsel (bester Stand, Wurzel/Baum) | Orakel Wechsel (bester Stand, Wurzel/Baum) | zens. | Wand Orakel |
  |---|---|---|---|---|---|---|---|
  | s2004 | 18 | 35 (Grenze 2× = 35) | Orakel ja | 18 (Stand 3, 13/5) | 34 (Stand 39, 24/10) | nein | 51 |
  | s2011 | 53 | 107 (Grenze 2× = 107) | Orakel ja | 50 (Stand 0, 26/24) | 80 (Stand 39, 56/25) | nein | 149 |
  | s2012 | 178 | 199 | nein | 83 (Stand 0, 16/66) | 95 (Stand 79, 84/12) | nein | 675 |
  | s2002 | 452 | 65 | nein | 99 (Kappe 3 × 33) | 33 (Stand 99, 27/6) | RLS\* ja | 142 |
  | s2001 | 3600 (ungelöst, Lücke 1,9 %) | 973 | nein | 2489 (Kappe 3 × 830) | 830 (Stand 297, 570/260) | RLS\* ja | 9436 |
  | s2007 | 3600 (ungelöst, Lücke 6,5 %) | 3600 (ungelöst, Lücke 0,8 %) | nein | 3600 (kein Stand gelöst) | 3600 (kein Stand gelöst) | nein | 9691 |

  - Zensierte Zeiten: Paper 2 (Orakel s2004, s2011), Orakel-Wechsel 2 (RLS\* s2002, s2001).
  - Auffälligkeiten:
    - Bei den schweren Instanzen (s2001, s2002) gewinnt das Orakel deutlich. Bei den leichten verliert es knapp.
    - s2007 bleibt in beiden Armen ungelöst. Der Orakel-Arm endet mit kleinerer Lücke (0,8 % gegen 6,5 %).
    - Die Orakel-Wandzeit ist bei s2001 und s2007 rund 2,6 h, davon 8455 s bzw. 6079 s Orakelzeit.
- **CFL-S** gestartet 19:28:39.

### Zwischenstand 28.12.2026, 10:48 (auf Nutzerwunsch, CFL-S läuft noch)

| Problem | Stand | Paper (Orakel/RLS\*) | Orakel-Wechsel | Lesart |
|---|---|---|---|---|
| FMCND | fertig | 1,957, 2/6 | 0,419, 5/6, p 0,219 | Orakel hilft nur über den Stand-Wechsel |
| SMRCSP | fertig | 0,719, 2/6 | 0,837, 2/6, p 1,000 | Gewinn nur auf den schweren s2001/s2002; nicht über 0,90 |
| CFL-S | läuft (Orakel-Wechsel cap121–123) | vorläufig klar über 1 | vorläufig klar über 1 | Orakel verliert jede fertige Instanz |
| SNIP | wartet | – | – | – |

**CFL-S je Instanz** (B&C-Zeiten in s, vorläufig; das URTEIL kommt vom Code):

| Instanz | RLS\* Paper | Orakel Paper (Grenze 2×) | RLS\* Wechsel (bester Stand) | Orakel Wechsel (Kappe) | Wand Orakel |
|---|---|---|---|---|---|
| cap101 | 530 | zensiert (> 1060) | 433 (Stand 10) | kein Stand gelöst (< 1591) | 5755 |
| cap104 | 726 | 1249 | 330 (Stand 6) | 775 (Stand 380) | 6257 |
| cap111 | 3363 | zensiert (> 6725) | 1302 (Stand 7) | kein Stand gelöst (< 10 088) | 15 469 |
| cap121 | 3615 | zensiert (> 7200) | wartet auf Orakel-Bestzeit | 22/23 Stände fertig, keiner gelöst | 17 307 |
| cap122 | 4024 | zensiert (> 7200) | 9/13 Stände fertig | kein Stand gelöst (< 12 072) | 15 616 |
| cap123 | 4325 | zensiert (> 7200) | 7/11 Stände fertig | kein Stand gelöst (< 12 975) | 17 033 |

- Bei den 4 großen Instanzen löst der Orakel-Arm in seiner Grenze nichts. Die Wandzeit je Orakel-Lauf liegt bei 4,3–4,8 h
  und besteht zum größten Teil aus Orakel-Aufrufen.
- **CFL-S-Lerndaten:** 15 Lernpfade angelegt. cap101–cap104-b2 sind fertig mit 857–1011 Runden. Alle schreiben
  `zustaende.npz`, keiner hat `leer.json`. Das FMCND-Problem mit 0 Zuständen tritt hier nicht auf.
- **Ende CFL-S:** voraussichtlich 28.12. gegen Mittag bis frühen Nachmittag. Danach startet SNIP automatisch.
