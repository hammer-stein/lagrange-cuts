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
