# Auftrag für Claude auf der WS08: |S|=200-Lauf U-B (A und C) gegen RLS und Lbb

Stand 18.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Sofort beginnen.**

## Grundlagen

- **Konzept und Entscheide:** `netz_sslp/KONZEPT_S200_UB.md`, Abschnitt 7 (Entscheide des Nutzers 18.12.).
- **Online-Lauf:** `gesamtzeit/lauf.py`, Stufe 10.
  - Arme: U-B A (mit Attention) und C (ohne), je Saaten 1–3, dazu RLS (veröffentlicht) und Lbb.
  - Instanzen: die 12 sslp*_200.
  - Wirtslimit 7.200 s, aber der Wirt **endet am Paper-Stand** (`sslp_wirte/paper_stopp.py`); RLS endet an seinem
    eigenen Frühabbruch.
  - B&C nur am Paper-Stand, Limit 3.600 s.
- **Orakel:** `gesamtzeit/orakel_staende.py --paper-zuerst`, nur Saat 1 (A1, C1, RLS, Lbb).
  - Zuerst wird für jedes Paar der Paper-Stand in diesem Lauf gelöst, danach die übrigen Phasenenden.
  - Kappe = Paper-Wert. Nichts wird über die Kappe hinaus gerechnet.
- **Bericht:** `netz_sslp/s200_ub.py`.
- **Regeln** wie in `netz_sslp/AUFTRAG_BNC.md` (Nichts löschen, Selbst entscheiden, Selbstkorrektur, Anhalten, Commit,
  Push), soweit dieser Auftrag nichts anderes sagt.
- **Fortschritt** in `netz_sslp/nacht/STAND_S200.md`: je Block Beginn, Ende, Ergebnis, Korrekturen.

**Kurzform:**
- `$G` = `.venv-g10\Scripts\python.exe`
- `<L>` = `netz_sslp\nacht\20261217-182012_BF`
- Alle Befehle aus `BDD3\SSLP`.

**Rauchtest auf dem Mac (18.12.), alles mit Rückgabe 0. Die Rauchordner liegen nicht im Repo.**
- U-B A3, B3, C3, D3, C3T3 und A_alt auf `sslp1_20_100_200` (Wirt 180 s): Die Modelle laufen bei |S| = 200 ohne
  Änderung.
- Der Stopp am Paper-Stand feuert auf allen 252 vorhandenen Verläufen (Schlusslauf, Bauform-Lauf, |S| = 200 vom 14.12.)
  genau dort, wo die Paper-Regel hinterher wechseln würde.
- Kette Stufe 10 → Orakel `--paper-zuerst` → Bericht auf `gen301_20_100_50` (A1, C1, RLS, Lbb):
  - Der Wirt endete bei C1 und Lbb am Paper-Stand (Abbruch „paper“), A1 war vorher von selbst fertig („kein_cut“),
    RLS endete an seinem Frühabbruch.
  - Im Orakel wurden zuerst die 4 Paper-Stände mit vollem Limit gelöst, danach nur Kandidaten mit Limit
    Kappe − Wirtszeit (15–66 s). Es gab keine Kandidaten nach dem Paper-Stand.

**Dauer zusammen etwa 7–10 h.** Die Blöcke laufen nacheinander. Neben einem Zeitmesslauf läuft nichts anderes.

## Nichts löschen

Wie in `AUFTRAG_BNC.md`: **weder `cuts.npz` noch andere Dateien löschen**, auch nicht nach dem Push.

## Selbst entscheiden und Selbstkorrektur

**Selbst entscheiden (erlaubt):**
- einen abgestürzten Job einmal fortsetzen (`--fortsetzen`);
- den Wirtspool von 60 auf 48 senken, wenn Block 0 weniger als 192 GB freien Arbeitsspeicher zeigt. Das in
  `STAND_S200.md` vermerken.

**Selbstkorrektur:**
- Nur in den Dateien, die der jeweilige Block nennt.
- Nur für Fehler, die den Ablauf stoppen (Traceback, Pfade, Kodierung, Dateisperren).
- Nicht erlaubt: Regeln, Grenzen, Limits, Saaten, Arme, Instanzen, den Paper-Stopp oder die Kappe ändern.
- Höchstens 3 Korrekturen je Block.

**Anhalten und melden**, wenn eine Prüfung scheitert oder eine nicht erlaubte Änderung nötig wäre.

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. Freier Arbeitsspeicher: `Get-CimInstance Win32_OperatingSystem | Select FreePhysicalMemory` (Wert in KB).
3. Die Modelle `<L>\online\UB_A1.npz` … `UB_A3.npz`, `UB_C1.npz` … `UB_C3.npz` und `<L>\online\modelle_s200.json`
   (6 Arme) liegen vor.
4. Instanzen und z\* für alle 12:
   `$G -c "from reihung.lauf import S200; from gesamtzeit.lauf import z_stern; print([(n, z_stern(n)) for n in S200])"`
   gibt 12 Paare ohne Fehler aus.

## Block 1: Rauchtest (etwa 10 min)

Selbstkorrektur nur im Abschnitt „Start“ von `gesamtzeit/lauf.py`, in `gesamtzeit/orakel_staende.py` und in
`netz_sslp/s200_ub.py`.

1. Online:
   `$G -m gesamtzeit.lauf alle --stufe 10 --netz13 <L> --zeit 120 --bnc-limit 120 --instanzen sslp1_20_100_200 --arme reih_zent_b0.05_netz_UB_A1,reih_zent_b0.05_netz_UB_C1,cl,lg --pool-wirt 4 --label s200_ub_rauch`
   - Erwartet: 4 Rückgaben 0, in jedem Ordner `bnc.jsonl` mit `paper`.
2. Orakel auf diesem Rauchlauf:
   `$G -m gesamtzeit.orakel_staende alle <Rauchlauf> --paper-zuerst --pool 8 --label s200_orakel_rauch`
   - Erwartet: Rückgaben 0, `ERGEBNIS_ORAKEL.md` mit der Zeile „Paper-Stand zuerst“.
3. `$G -m netz_sslp.s200_ub bericht <Rauchlauf> --orakel <Orakel-Rauchlauf>` läuft ohne Fehler.
4. Ergebnis in `STAND_S200.md` festhalten. Kein Commit der Rauchordner.

## Block 2: Online-Lauf (Zeitmessung, allein, etwa 3,5–4,5 h)

Selbstkorrektur nur im Abschnitt „Start“ von `gesamtzeit/lauf.py`, in `netz_sslp/netz13_online.py` und
`sslp_wirte/paper_stopp.py`.

1. Im eigenen Fenster starten:
   `$G -m gesamtzeit.lauf alle --stufe 10 --netz13 <L> --pool-wirt 60`
   - 8 Arme × 12 Instanzen = 96 Jobs, Wirtslimit 7.200 s (Vorgabe der Stufe), Label `s200_ub`.
   - Unten heißt dieser Lauf `<O10>`.
2. **Prüfungen:**
   - alle 96 Rückgaben 0 (`<O10>\meta.json`, „rueckgaben“);
   - `cuts.npz` und `bnc_fertig` in jedem Arm-/Instanzordner;
   - in `ergebnis.json` jedes U-B- und Lbb-Laufs ist `abbruch` gleich „paper“ (Stopp am Paper-Stand), „kein_cut“ (Wirt
     vor der Regel von selbst fertig) oder „zeit“ (Wirtslimit vor der Regel). Die Anzahl je Arm in `STAND_S200.md`
     nennen (sie steht auch im Bericht).
3. Commit und Push (ohne `cuts.npz`).

## Block 3: Orakel mit Wirts-Nachlauf, nur Saat 1 (allein, etwa 6–9 h)

Neu seit 19.12. (`KONZEPT_S200_UB.md` Abschnitt 7, Entscheid 6): Der Wirt wird je Paar neu gerechnet und läuft nach der
Wechselregel noch so lange, wie das B&C am Paper-Stand dauerte. Kandidaten gibt es dadurch auch nach dem Paper-Stand.
Vorher pullen (`git -c http.version=HTTP/1.1 pull`).

Selbstkorrektur nur in `gesamtzeit/orakel_staende.py`.

1. Im eigenen Fenster starten:
   `$G -m gesamtzeit.orakel_staende alle <O10> --paper-zuerst --nachlauf --arme reih_zent_b0.05_netz_UB_A1,reih_zent_b0.05_netz_UB_C1,cl,lg --pool 60 --label s200_orakel`
   - Unten heißt dieser Lauf `<OR>`.
   - Ablauf im Log: zuerst 48 Paper-Stände („fertig …“), dann 48 Nachläufe („fertig Nachlauf …“), dann die Kandidaten
     und die Nachmessung.
   - Nach Abbruch fortsetzen mit `--fortsetzen <OR>`; fertige Nachläufe (`<OR>\<arm>\<inst>\wirt\cuts.npz`) werden
     nicht neu gerechnet.
2. **Prüfungen** (`<OR>\ERGEBNIS_ORAKEL.md`, Abschnitt „Prüfungen“, und `<OR>\meta.json`):
   - Rückgaben ≠ 0: 0, auch für die Nachläufe (Schlüssel `…/wirt`);
   - `nachlauf_gleich` in `meta.json`: soll 48 sein (Nachlauf bis zum Paper-Stand gleich Block 2). Weniger: Anzahl und
     Paare nennen, kein Halt;
   - Nachmessung fehlt: 0;
   - Nachmessung nicht gelöst und Paper-Stand nicht gelöst: Anzahl nennen (kein Halt).
3. Commit und Push (ohne `cuts.npz` der Nachläufe; Größe nennen).

## Block 4: Bericht (etwa 0,5 h)

Selbstkorrektur nur in `netz_sslp/s200_ub.py`.

1. `$G -m netz_sslp.s200_ub bericht <O10> --orakel <OR>` erzeugt `<O10>\ERGEBNIS_S200.md` und
   `<O10>\ergebnis_s200.json`.
2. `netz_sslp\nacht\BERICHT_S200.md` schreiben, nur berichten:
   - Ende des Wirts je Arm (paper / zeit / RLS-Frühabbruch);
   - Paper-Regel je Bauform, je Saat und gemittelt, gegen RLS und Lbb, mit schlechtester Saat;
   - A gegen C;
   - Orakel (Saat 1) mit Paper-Wert im Orakel-Lauf und B&C-Faktor;
   - Last (`lastprobe.jsonl` der Läufe);
   - Abweichungen.
3. Die `cuts.npz` von `<O10>` mit `git add -f` committen (96 Dateien). Sind sie zusammen über 300 MB, statt dessen nur
   die Arme des Orakels (A1, C1, RLS, Lbb) committen und den Rest in `STAND_S200.md` vermerken.
4. Commit und Push.

## Push

Wie in `AUFTRAG_BNC.md`: Die WS08 pusht nach jedem Block selbst, ohne Rückfrage. Erst `git pull --no-rebase --no-edit`,
dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern anhalten und melden.
