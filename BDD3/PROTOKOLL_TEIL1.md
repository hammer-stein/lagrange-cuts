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
