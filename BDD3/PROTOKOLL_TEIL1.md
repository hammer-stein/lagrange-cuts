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

## Nachtrag 28.12.2026 (Commit 236814f0): CFL-S anhalten, SNIP allein starten

### Block A: CFL-S angehalten

- **Pull** 236814f0 (fast-forward). Danach wurde die Pausenmarke `daten.pause` um 11:13:48 angelegt (Grund „CFL-S Teil 1 auf Nutzerwunsch beendet“).
- **Beendet** 11:13:53: `taskkill /PID 39720 /T /F`. Das betraf das Fenster `teil1_alle.ps1` und darunter CFL-S-`teil1` (cmd 40724, python
  13572/22220) mit der Lerndatenaufnahme (35108/19120) und allen Orakel- und Stand-Aufträgen. Danach lief kein `python.exe` mehr.
  Die Kette ist damit zu Ende, SNIP startet einzeln (Block B).
- Es gibt kein `teil1.json` für CFL-S, und `konsole_teil1.log` ist leer. Nichts wurde gelöscht oder verschoben.
- **Gerechnete Stände** (`stand_*_ergebnis.json` / angelegte `stand_*.json`):
  - Vollständig: cap101 Orakel 20/20, RLS\* 14/14; cap104 34/34, 13/13; cap111 21/21, 15/15; cap121 Orakel 23/23;
    cap122 Orakel 21/21; cap123 Orakel 22/22.
  - Abgebrochen:
    - cap121 RLS\* 6/10, offen 4–7. Die Stände 8–13 und −1–3 waren noch nicht angelegt.
    - cap122 RLS\* 11/15, offen 0–3, −1 noch nicht angelegt.
    - cap123 RLS\* 11/15, offen 0–3, −1 noch nicht angelegt.
  - Die beste RLS\*-Wechselzeit bisher: cap121 noch keine, cap122 1920 s (Stand 9), cap123 2117 s (Stand 9).
    Der Orakel-Arm hat bei cap111–cap123 keinen Stand unter seiner Kappe gelöst.
- **Lerndaten:** 16 Lernpfade, alle mit `zustaende.npz`, **0 `leer.json`**.
  - Fertig sind 12 Pfade (`fertig.json`): cap101–104-b2 mit 857–1011 Runden, cap111–114-b2 mit 84–255 Runden und
    cap121–124-b2 mit 138–268 Runden.
  - Beim Anhalten unterbrochen wurden 4 Pfade: cap131-b2 (97 Runden), cap132-b2 (97), cap133-b2 (108) und cap134-b2 (37).
    Teil 2 setzt sie fort.

### Block B: SNIP allein gestartet

- `git pull --ff-only`: bereits aktuell (f7080aec).
- **Tests** (mit `GRB_LICENSE_FILE`):
  - FMCND: 67 bestanden.
  - SNIP: 3 bestanden, 2 gescheitert, `test_rls_hauptlauf_auftrag_staende_und_orakel[k1_2, k2_3]`. Die Ursache ist
    dieselbe wie am 27.12.: Der `stand_job`-Unterprozess sucht `daten\frisch\k1\nonint_k1.txt`, und den
    monkeypatch sieht er nicht.
  - Gegenprobe mit `WECHSEL_POOL = 1`: Beide Tests bestehen. Dafür scheitert dann `test_konfigurationen`. Er prüft neu
    `WECHSEL_POOL == 4`, das Scheitern kommt also nur von der Gegenprobe selbst. Ein Fehler im Lauf ist das nicht.
- **Suite** `ergebnisse\20261227-100402_paket_c`: Sie enthielt nur `eingaben.json` und wird weiterverwendet.
- **Start** 11:15:57 aus `BDD3\SNIP` in einem eigenen Fenster (PID 38896):
  `teil1 ergebnisse\20261227-100402_paket_c --parallel 4`, Rückgabe in `konsole_teil1.log.rc`.
  - Die Zeile `start SNIP … (allein, 28.12.)` steht in `teil1_alle.log`.
  - Es laufen 4 RLS\*-Aufträge (g201_50, g202_70, g203_90, g204_30) und die Lerndaten mit 4 Lernpfaden (g101–g104).

## Auftrag Orakel-Prüfung (Commit 593e9697): SNIP Teil 1 angehalten

### Zwischenbericht Wurzeln (00:08:10, kurz vor dem Anhalten)

`wurzeln.json` und die Zeile `ZWISCHENBERICHT WURZELN fertig` lagen um 00:08:10 vor. Mein Wächter hatte sie nicht
erkannt, weil `konsole_teil1.log` in UTF-16 geschrieben ist (cmd-Umleitung).

Die Lücke ist am Wurzelende gemessen, zur besten bekannten oberen Schranke. Zeiten in s.

| Instanz | RLS\* Paper | gelöst | Lücke Wurzel | Orakel Paper | gelöst | Lücke Wurzel | Wand Orakel |
|---|---|---|---|---|---|---|---|
| g201_50 | 2676 | ja | 0,99 % | > 4014 (Grenze 1,5×) | nein (zensiert) | 2,73 % | 30 471 |
| g202_70 | 2077 | ja | 2,57 % | > 3116 | nein (zensiert) | 5,74 % | 11 554 |
| g203_90 | 2744 | ja | 1,60 % | > 4116 | nein (zensiert) | 5,04 % | 42 819 |
| g204_30 | 1053 | ja | 0,36 % | > 1580 | nein (zensiert) | 1,80 % | 12 411 |

- Die Orakel-Wurzel endet auf allen 4 Instanzen unter RLS\*, ihre Lücke ist 2–4× so groß. Das gleicht dem Bild bei CFL-S.
- Im Orakel-Wechsel (fertig nur für g201, g202 und g204) ist in beiden Armen der LP-Stand −1 am besten:
  - RLS\* gegen Orakel: 77 gegen 95 s, 116 gegen 122 s und 43 gegen 57 s.
  - Der Stand ist in beiden Armen derselbe. Der Wechsel unterscheidet hier also nichts.

### Block A (29.12.2026)

- **Pausenmarke** `daten.pause` um 00:14:29 angelegt.
- **Beendet** 00:14:34: `taskkill /PID 38896 /T /F` (Fenster, cmd 25944, teil1 32688/12020, daten 33876/22284 und
  alle Aufträge). Danach lief kein `python.exe` mehr. Nichts wurde gelöscht oder verschoben. Ein `teil1.json` gibt es
  nicht, weil der Lauf angehalten wurde.
- **Stand je Probe-Auftrag:**
  - Alle 8 Aufträge haben `ergebnis.json` und `wurzel.json`.
  - Der Orakel-Wechsel ist fertig für g201, g202 und g204 (beide Arme).
  - g203: Der Orakel-Arm hatte 4 Stände angelegt (62, 82, 103, 124), keiner davon fertig. Der RLS\*-Arm hatte noch
    keinen Stand angelegt.
- **Lerndaten:** 0 `leer.json`.
  - g101_50, g102_70 und g104_30 sind fertig mit 26, 27 und 32 Runden, alle mit `zustaende.npz`.
  - g103_90 wurde nach 21 Runden unterbrochen, `zustaende.npz` ist vorhanden.
  - g105_50, g106_70 und g107_90 waren gerade angelegt (nur `auftrag.json`) und haben noch keine Runde.

### Block B: Orakel-Prüfung gestartet

- `git pull --ff-only`: bereits aktuell.
- **Tests** (mit `GRB_LICENSE_FILE`): SNIP 5 bestanden, die beiden Fehler vom 28.12. sind weg. FMCND 67 bestanden.
  SSLP hat keinen Ordner `tests`.
- **Start** 00:16:11 aus `BDD3\SSLP` in einem eigenen Fenster (PID 25944):
  `netz_sslp.orakel_pruefung alle --parallel 8 > ..\ORAKEL_PRUEFUNG\konsole.log`.
  - Ergebnisordner `ORAKEL_PRUEFUNG\20261229-001612`.
  - Alle 8 Aufträge sind angelaufen. SMRCSP s2004 war nach weniger als 30 s fertig.
- **Fertig** 00:38. Alle 8 Aufträge haben Rückgabe 0, keine Fehlerzeilen:
  `URTEIL ORAKEL-PRUEFUNG cfls=untauglich(0.00) fmcnd=tauglich(0.97) smrcsp=tauglich(1.00) snip=tauglich(1.00)`
  - Die Konsole ist wieder in UTF-16 geschrieben.
  - `konsole.log.rc` wurde nicht geschrieben. Das Fenster (PID 25944) steht noch offen, es läuft kein Python mehr.

  | Problem | LP-Start ok/schwach/falsch/kein/ohne | Cache-Start ok/schwach/falsch/kein/ohne | π0 Median | α | Häufigster `grund` (LP-Start) | Urteil |
  |---|---|---|---|---|---|---|
  | CFL-S | 0/13/19/0/8 | 13/17/1/0/9 | 1,7·10⁻⁷ | 3,7–6·10⁶ | `ersatz_ub_klein` 18, `ersatz_delta` 12, `gleich` 10 | untauglich |
  | FMCND | 29/0/0/1/10 | 30/0/0/0/10 | 3,2·10⁻⁶ | 3·10⁵–1,2·10⁶ | `ersatz_delta` 30, `ersatz_gleich` 10 | tauglich |
  | SMRCSP | 27/0/0/0/13 | 27/0/0/0/13 | 1,0 (Stand B 0,06) | 1 | `delta` 40 | tauglich |
  | SNIP | 27/0/0/0/13 | 27/0/0/0/13 | 3,0 | 0,1 | `delta` 40 | tauglich |

- **Auffälligkeiten:**
  - **CFL-S:** Mit LP-Start ist keine Antwort ok, weder an der LP-Wurzel (A: 7 falsch, 13 schwach) noch nach 600 s
    RLS\* (B: 12 falsch, 8 ohne). Das bestätigt die Mac-Diagnose (π0 ≈ 10⁻⁷). Mit Cache-Start sind 13 Antworten ok,
    aber das zählt nicht.
  - **FMCND r07.7:** In den 600 s kam RLS\* auf 0 Runden. Stand B entspricht dort also praktisch der LP-Wurzel.
    Die einzige `kein`-Antwort liegt in Stand B.
  - **SNIP:** In 600 s nur 2–3 RLS\*-Runden. Mit 1211–1342 s Wandzeit sind das die längsten Aufträge, neben FMCND
    r07.7 mit 1349 s.
  - **SMRCSP und SNIP:** Nach den RLS\*-Runden ist ein großer Teil der Szenarien `ohne` (13 bzw. 8 von 20 in
    Stand B), es gibt dort also keine Verletzung mehr.
  - Bei SNIP ist das Orakel tauglich. Dass NLrb dort im Teil 1 verliert, liegt also nicht an falschen Orakel-Antworten.
- **Halt** laut Auftrag. Am Orakel wird auf der WS08 nichts korrigiert.

## Auftrag ORAKEL_SKALENFREI (1cd378e0), 29.12.2026

- Tests vorab: FMCND 67, SMRCSP 68, CFLS 25, SNIP 5 bestanden. SSLP hat keinen Ordner `tests`.
- **Block 1** (Orakel-Prüfung skalenfrei) gestartet um 10:44:24. Das Fenster hat PID 27948, der Ordner ist
  `ORAKEL_PRUEFUNG\20261229-104424`, das Protokoll `konsole_skalenfrei.log`.
- **Block 3** (Wurzel-Diagnose SNIP g204_30) gestartet um 10:44:24. Das Fenster hat PID 16552, der Ordner ist
  `WURZEL_DIAGNOSE\20261229-104424_snip_g204_30`. Der alte Orakel-Cache (15 MB) wurde in den Orakel-Arm kopiert.
- Block 2 (CFL-S Teil 1 neu) wartet auf das Urteil von Block 1.

### Block 1: Ergebnis (11:17)

- `URTEIL ORAKEL-PRUEFUNG cfls=tauglich(1.00) fmcnd=tauglich(0.97) smrcsp=tauglich(1.00) snip=tauglich(1.00)`. Alle 8 Aufträge endeten mit rc 0, nach 33 min.

  | Problem | LP-Start ok/schwach/falsch/kein/ohne | Cache-Start | π0 Median | Abbruchgründe (LP-Start) | n/n_Benders Median (ok) |
  |---|---|---|---|---|---|
  | CFL-S | 30/0/0/0/10 | 30/0/0/0/10 | 1,7·10⁻⁷ | `delta` 28, `gleich` 9, `zeit` 3 | 2,6 |
  | FMCND | 29/0/0/1/10 | 28/0/0/2/10 | 3,2·10⁻⁶ | `ersatz_delta` 38, `zeit` 1, `ersatz_gleich` 1 | 24 |
  | SMRCSP | 27/0/0/0/13 | 27/0/0/0/13 | 1,0 | `delta` 40 | 38 |
  | SNIP | 25/0/0/0/15 | 25/0/0/0/15 | 3,0 | `delta` 38, `qp` 1, `gleich` 1 | 1,0 |

- **CFL-S:** Keine Antwort ist mehr `falsch` oder `schwach`. `ersatz_ub_klein` kommt nicht mehr vor, der Hauptweg mit
  ρ = κ·π0 trägt. π0 ist weiter in den alten Einheiten angegeben, der Wert ist also unverändert. 3 Antworten liefen in
  die 120-s-Grenze (`zeit`) und waren trotzdem ok.
- **SNIP:** Jetzt sind 15 statt 13 Antworten `ohne`; die h-Toleranz ist gröber.
- Block 2 wurde deshalb um 11:17:56 gestartet: Suite `CFLS\ergebnisse\20261229-111752_teil1_skalenfrei`,
  Fenster-PID 13204, `--parallel 0`.

### Block 3: Ergebnis (12:08)

- `URTEIL WURZEL-DIAGNOSE orakel: 1580s unter 95% master 0% MILPs/Sz 2.95, rls: 923s unter 89% master 0% MILPs/Sz 3.38`.
  Beide Arme endeten mit rc 0.
- **Orakel-Arm:**
  - 82 Iterationen, LB 0,198218, 3797 Cuts, 5383 Szenario-MILPs.
  - Abbruch an der Zeitgrenze, 1580 s Wirtszeit bei 5061 s Wandzeit.
  - Cache: 59 Treffer, 0 Abweichungen, 23 neu.
- **RLS\*:** 10 Iterationen, Abbruch `frueh`, 923 s Wirtszeit, LB 0,199353, 4117 Cuts, 5944 Szenario-MILPs.
- **Wofür die Wirtszeit draufgeht:** fast nur für die Szenario-MILPs (`unter`, 95 % beim Orakel-Arm, 89 % bei RLS\*).
  Master, Benders und Reihung kosten je höchstens 1–4 %.
- **Je Iteration:** Beim Orakel-Arm bleibt die Wirtszeit in allen Vierteln bei etwa 17–21 s. Ein Anstieg auf 50 s
  wie in Teil 1 tritt hier nicht auf. Langsamer werden nur die MILPs (0,23 → 0,30 s je MILP) und die Kosten je Cut
  (0,78 → 1,36 s), weil weniger Cuts entstehen und der LB-Gewinn je Viertel sinkt (0,028 → 0,0013).
- `reihung.jsonl` hat 0,3 MB und ist mit committet. `orakel_cache.jsonl` (21 MB) bleibt lokal.

### Block 2: Zwischenbericht Wurzeln CFL-S skalenfrei (30.12. 00:24)

`ZWISCHENBERICHT WURZELN fertig`, Werte aus `wurzeln.json`. Zeiten sind Wirtszeit, die Orakelzeit ist nicht enthalten.

| Instanz | RLS\* Zeit | RLS\* Lücke | Orakel Zeit | Orakel Lücke | Orakel Abbruch | Orakel Wand | Orakelzeit |
|---|---|---|---|---|---|---|---|
| cap101-b3 | 386 s | 0,45 % | 579 s | 0,02 % | paper | 16795 s | 16190 s |
| cap104-b3 | 493 s | 0,02 % | 497 s | 0,00 % | paper | 6602 s | 6081 s |
| cap111-b3 | 2465 s | 0,03 % | 1773 s | 0,17 % | wand | 43416 s | 41583 s |
| cap121-b3 | 2449 s | 0,09 % | 2183 s | 0,04 % | wand | 43316 s | 41052 s |
| cap122-b3 | 2965 s | 0,10 % | 3172 s | 0,03 % | wand | 43405 s | 40152 s |
| cap123-b3 | 3444 s | 0,10 % | 3348 s | 0,04 % | wand | 43583 s | 40139 s |

- Bei 5 von 6 Instanzen hat der Orakel-Arm an der Wurzel die kleinere Lücke, bei 4 davon in ähnlicher Wirtszeit.
  Ausnahme ist cap111-b3: dort ist RLS\* besser (0,03 % gegen 0,17 %).
- Der Orakel-Arm braucht sehr viel Wandzeit. Bei 4 Instanzen endete er an der Wandgrenze von etwa 12 h. Die
  Orakelzeit macht dabei 92–97 % der Wandzeit aus.
- Zum Vergleich auf cap104-b3 die Mac-Diagnose: Lbb 0,14 %, RLS\* 0,02 %, das alte Orakel σ 0,1 0,71 %. Jetzt erreicht
  das Orakel 0,00 %.

### Block 2: Ergebnis CFL-S Teil 1 skalenfrei (30.12. 02:06)

`URTEIL TEIL1 fertig: Lerndaten nicht gestartet, Potenzial Paper faktor=1.000 siege=3/6, Orakel-Wechsel faktor=0.415 siege=6/6 p=0.031`.
Der Lauf endete mit rc 0, Laufzeit 14,8 h.

Zeiten in s Wirtszeit (Wurzel + Baum, ohne Orakel). Beim Wechsel steht der beste Stand in Klammern.

| Instanz | Paper RLS\* | Paper Orakel | Wechsel RLS\* | Wechsel Orakel | Wurzellücke RLS\*/Orakel | Orakel Wand | Orakelzeit |
|---|---|---|---|---|---|---|---|
| cap101-b3 | 386 | 579 | 312 (10) | 206 (104) | 0,45 / 0,02 % | 16795 | 16190 |
| cap104-b3 | 493 | 497 | 225 (6) | 91 (62) | 0,02 / 0,00 % | 6602 | 6081 |
| cap111-b3 | 2465 | 1773 | 946 (7) | 437 (83) | 0,03 / 0,17 % | 43416 | 41583 |
| cap121-b3 | 2449 | 2183 | ≥ 993 (zensiert) | 331 (83) | 0,09 / 0,04 % | 43316 | 41052 |
| cap122-b3 | 2965 | 3172 | 1404 (9) | 475 (83) | 0,10 / 0,03 % | 43405 | 40152 |
| cap123-b3 | 3444 | 3348 | 1663 (9) | 606 (83) | 0,10 / 0,04 % | 43583 | 40139 |

- **Lesart:** Unter der Paper-Regel liegt der Faktor bei 1,00, unter dem Orakel-Wechsel bei 0,415. Das ist unter
  0,90, das Potenzial von Bauform C auf CFL-S ist also **offen**. Es sind 6 Siege von 6, p = 0,031, keine
  Unverträglichkeit.
- **Auffälligkeiten:**
  - Im Wechsel ist der beste Orakel-Stand früh: bei 4 Instanzen Stand 83, also etwa 1/3 bis 1/2 der Wurzel. Die
    Wurzelzeiten liegen dort bei 87–492 s, bei RLS\* bei 220–1530 s. Der Gewinn kommt also aus einer früh
    abgebrochenen, aber guten Orakel-Wurzel.
  - cap121-b3: RLS\* lief im Wechsel in die Kappe von 993 s (3 × 331 s) und ist zensiert.
  - cap111-b3: Das Orakel hat an der Endwurzel die größere Lücke, gewinnt im Wechsel aber trotzdem (437 s gegen 946 s).
  - Die Orakelzeit liegt pro Instanz bei 1,7–11,6 h. Der Orakel-Arm hat 4-mal die Wandgrenze von etwa 12 h erreicht.
- **Committet:** 329 kleine Dateien. `cuts.npz` und `orakel_cache.jsonl` bleiben lokal.
- **Halt** laut Auftrag: kein Teil 2, keine Lerndaten, keine Änderung an Orakel oder NLrb.

## Auftrag SIGMA_SNIP (7f16a8a8), 30.12.2026

- Tests vorab: FMCND 67, SMRCSP 68, CFLS 25, SNIP 5 bestanden.
- σ-Test SNIP g204_30 gestartet um 09:03:40. Fenster-PID 9296, Ordner `WURZEL_DIAGNOSE\20261230-090340_sigma_snip_g204_30`.
  Zwei Arme laufen, `orakel_s0` und `orakel_s0.03`. Protokoll `konsole_sigma.log`.

### σ-Test: Ergebnis (30.12. 14:24)

`URTEIL WURZEL-DIAGNOSE orakel_s0: LB 0.200066 nach 1594s (LB@1000s 0.200066), orakel_s0.03: LB 0.199404 nach 1594s (LB@1000s 0.198601), 20261229-104424_snip_g204_30:orakel: LB 0.198218 nach 1596s (LB@1000s 0.19626), 20261229-104424_snip_g204_30:rls: LB 0.199353 nach 938s (LB@1000s 0.199353)`

Beide Arme endeten mit rc 0. Wandzeit: σ 0 9217 s, σ 0,03 19198 s.

| Arm | LB 250 s | 500 s | 750 s | 1000 s | 1250 s | 1500 s | Ende |
|---|---|---|---|---|---|---|---|
| σ 0 | 0,199473 | 0,200066 | 0,200066 | 0,200066 | 0,200066 | 0,200066 | 0,200066 (1594 s) |
| σ 0,03 | 0,195997 | 0,197723 | 0,198183 | 0,198601 | 0,198978 | 0,199290 | 0,199404 (1594 s) |
| σ 0,1 (29.12.) | 0,190520 | 0,192853 | 0,194846 | 0,196260 | 0,197252 | 0,197958 | 0,198218 (1596 s) |
| RLS\* (29.12.) | 0,163567 | 0,192475 | 0,197748 | 0,199353 | – | – | 0,199353 (938 s) |

- **Lesart:**
  - σ 0 erreicht 0,199353 schon nach etwa 212 s Wirtszeit (Aufbau 14 s und Runde 14 nach 198 s), also weit vor
    938 s. Der Verlust von NLrb auf SNIP liegt damit **an der Genauigkeit des Vorschlags**.
  - σ 0,03 erreicht 0,199353 erst zwischen 1500 und 1594 s, also nach RLS\*. Ein Netz müsste demnach genauer sein
    als σ 0,03.
- **Zentrierte Suche je Viertel** (Anteil der Vorschläge ohne Verletzung, Schritte, Cut-Quote):
  - σ 0: 10 % / 1 / 90 % → 15 % / 1 / 88 % → 87 % / 1 / 20 % → 100 % / 1 / 3 %.
  - σ 0,03: 15 % / 1 / 95 % → 46 % / 2 / 94 % → 67 % / 3 / 84 % → 80 % / 3 / 69 %.
  - σ 0,1: 29 % / 1 / 96 % → 58 % / 3 / 92 % → 78 % / 3 / 82 % → 88 % / 3 / 64 %.
- **Zeitanteile:** Bei allen Orakel-Armen gehen 94–95 % der Zeit in die Szenario-MILPs (`unter`). Master,
  Benders, Basis-MIP und Reihung kosten je höchstens 1–3 %.
- **Cache:** σ 0: 1 Treffer, 1 Abweichung, 112 neu. σ 0,03: 1 Treffer, 1 Abweichung, 81 neu.
- **Auffälligkeiten:**
  - σ 0 ist ab etwa 500 s konvergiert. In der zweiten Hälfte finden 87–100 % der Vorschläge keine Verletzung
    mehr, der LB-Gewinn liegt unter 10⁻⁷. Die Paper-Regel hält den Arm trotzdem nicht an, er läuft bis 1580 s
    weiter. Im letzten Viertel kosten 41 Cuts 820 s (20 s je Cut).
  - Bei σ 0 sinken die MILPs je Szenario von 2,4 auf 1,15, aber ein MILP dauert länger (0,23 → 0,47 s).
  - Die Orakelzeit dominiert die Wandzeit, bei σ 0,03 sind es 5,3 h.
- Gepusht ist alles außer `orakel_cache.jsonl`. `reihung.jsonl` hat 0,36 und 0,30 MB und ist dabei.
- Der Ordner vom 29.12. ist unverändert. **Halt.**

## CFL-S Teil 2, Block 1: Lerndaten und Training (30./31.12.2026)

Suite `CFLS/ergebnisse/20261230-211317_teil2`, Auftrag `AUFTRAG_CFLS_TEIL2.md`. Einzelheiten stehen in `PROTOKOLL.md` der Suite.

- **Ergebnis:** 16 Optima, 16 vollständige Lernpfade, 62.172 Zustände, Netze Saat 1 bis 3. Rückgabe 0, 30.12. 21:13 bis
  31.12. 15:26.
- **Abstürze:** Die λ\*-Suche brach bei cap113-b2, cap121-b2 und cap134-b2 mit „keine Lösung (Status 9)“ ab. Die Korrektur
  (ac5d8240, vom Nutzer freigegeben) beendet dann nur die Suche. cap121-b2 und cap113-b2 liefen nach dem letzten Neustart mit
  der Korrektur, cap134-b2 und alle übrigen Pfade mit der alten Fassung.
- **Block 2** läuft seit 31.12. 15:28 mit Stand ac5d8240.
- Nicht gepusht: alle `.npz` (auch die Modelle), `sk.npy`, `orakel_cache.jsonl`, `reihung.jsonl` und die Gurobi-Logs in
  `L_ef` (Lizenzzeilen). Sie bleiben auf der WS08.
