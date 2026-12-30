# lagrange-cuts (Arbeitskopie für Läufe auf der WS08)

Privates Repo. Es enthält nicht das ganze Projekt, sondern nur, was die aktuellen Läufe auf der IOR-Arbeitsstation
`ior-sop-ws08` (WS08) brauchen, plus die Projektnotizen. Was ins Repo darf, regelt die Positivliste in `.gitignore`.

**Aktueller Gesamtstand und feste Regeln: [`PROJEKT_STAND.md`](PROJEKT_STAND.md)** (Einstieg für neue Threads; der
Abschnitt „Aktuelle Läufe“ unten ist der Stand vom Dezember und nur noch Historie).

## Ablauf für jeden WS08-Lauf

1. **Vorbereiten (Mac):** Alles für den Lauf zusammenstellen, also Code, Daten, Anleitung und einen Auftrag für Claude
   auf der WS08 mit Phasen und Halt zur Absprache. Dann in `.gitignore` freigeben und pushen.
2. **Holen und starten (WS08):** `git pull`, Auftrag lesen, Phase für Phase nach Freigabe des Nutzers.
3. **Zurück (WS08 → Mac):** Nur die Ergebnisse des Laufs committen und nach Rückfrage pushen; auf dem Mac `git pull`
   und auswerten.
4. **Aufräumen (Mac):** Was kein Folgeschritt mehr braucht, aus dem Repo nehmen (`git rm --cached`, lokal bleibt es).

**Regel für alle neuen Läufe (Nutzerentscheid 04.12.2026): Meilensteine zum Wiederanlauf.** Jeder lange Lauf sichert
regelmäßig einen Zwischenstand, aus dem er nach einem Abbruch an dieser Stelle weiterlaufen kann, statt von vorn zu
beginnen, und dokumentiert ausreichend, um Teilstände auswerten zu können. Anlass: Der Reihungslauf
`20261203-232550_reihung` brach nach 11,2 h ab; 8 von 52 Kombinationen mussten von vorn gerechnet werden, weil die
Wirte nur Kennzahlen protokollieren, keinen Zustand (siehe `STAND.md` dort). Mindestens nötig:
- **Zwischenstand je Meilenstein** (z. B. alle N Iterationen oder alle 15–30 min Wandzeit), atomar geschrieben (erst
  temporär, dann umbenennen): Master mit allen Lagrange- und Benders-Cuts (Koeffizienten, Achsenabschnitte), inneres
  Modell je Szenario (Historie), λ*/λ'-Cache des Orakels, λ̄, Zähler, Uhren (Wirtsuhr, Orakelzeit, Wandzeit), Verlauf
  bisher, Zustand der Batches/Reihung und ggf. Zufallszustände.
- **Fortsetzen** per Schalter (z. B. `--fortsetzen <ordner>`), der ab dem letzten Meilenstein weiterrechnet und die
  Uhren fortschreibt; Protokolldateien werden fortgesetzt, nicht gelöscht.
- **Laufende Dokumentation:** untere Schranke und Uhren je Iteration in die Verlaufsdatei (nicht erst am Ende in
  `ergebnis.json`), `stdout` ungepuffert; der Treiber schreibt Rückgaben fortlaufend in `meta.json`, nicht erst am
  Ende.
- **Rauchtest des Wiederanlaufs** in jedem Auftrag: Lauf nach einigen Meilensteinen abbrechen, fortsetzen, prüfen,
  dass der Pfad derselbe ist wie ohne Abbruch.

## Aktuelle Läufe

1. **NLrb (Reihungsverfahren) mit Orakel und Schritt 4b Teil A (SSLP, ein Lauf ohne Zwischenfreigabe):** Auftrag
   `BDD3/SSLP/reihung/AUFTRAG_REIHUNG.md`, Protokoll `BDD3/SSLP/reihung/PROTOKOLL.md`. Belegt fast alle Kerne,
   nichts daneben starten. **Ersetzt vorerst den 4b-Nachtlauf:** dessen Teil A läuft hier mit.
   **Stand 04.12.2026:** Teil 1 im Repo (9 vollständige Arme, `reihung/laeufe/20261203-232550_reihung/STAND.md`). Alle
   Nachläufe werden beendet (Nutzerentscheid 04.12.); Reihenfolge auf der WS08:
2. **Zuerst: Vergleichslauf σ = 0,3 und A2 (etwa 3–3,5 h):** Auftrag `BDD3/SSLP/reihung/AUFTRAG_VERGLEICH.md`, Protokoll
   `BDD3/SSLP/reihung/PROTOKOLL.md` (Abschnitt „Vergleichslauf“). Phase 0 beendet alles, was auf der WS08 läuft.
   **Danach:** Neulauf Schritt 4b Teil A (4 Testinstanzen × 5 Arme), **fertig 05.12.2026**: Auswertung
   `BDD3/SSLP/mittel_cuts/AUSWERTUNG_ORAKEL_ALLE.md` (O1-Zwischenstand 0,574 erfüllt, S1 nicht erfüllt: NLbb verliert
   bei σ = 0,1 den ganzen Gewinn).
3. **NLrb auf den 12 Instanzen mit |S| = 200 (etwa 15–25 h, mit Wiederanlauf):** Auftrag
   `BDD3/SSLP/reihung/AUFTRAG_S200.md`, Protokoll `BDD3/SSLP/reihung/PROTOKOLL.md` (Abschnitt „Lauf |S| = 200“).
   Belegt bis zu 116 Prozesse, nichts daneben starten. **Fertig 06.12.2026** (Ergebnis im Protokoll).
4. **Kipppunkt Wurzel → Branch & Cut (etwa 6–12 h, mit Wiederanlauf):** Auftrag
   `BDD3/SSLP/kipppunkt/AUFTRAG_KIPPPUNKT.md`, Protokoll `BDD3/SSLP/kipppunkt/PROTOKOLL.md`. RLS, Lbb und NLrb auf den
   12 Instanzen mit |S| = 200, B&C ab den Ständen bei 10 / 5 / 3 / 2 / 1,5 / 1 % und am Ende der Wurzel. Höchstens
   18 Jobs gleichzeitig, nichts daneben starten. **Fertig 07.12.2026** (Ergebnis im Protokoll).
5. **Gesamtzeit bis zum Optimum, Stufe 1 (Fertig 09.12.2026, 33 h; Ergebnis im Protokoll):** Auftrag
   `BDD3/SSLP/gesamtzeit/AUFTRAG_GESAMTZEIT.md`, Protokoll `BDD3/SSLP/reihung/PROTOKOLL.md` (Abschnitte „Hauptgröße
   Gesamtzeit …“ und „Lauf Gesamtzeit, Stufe 1“). 6 Arme auf den 12 Instanzen mit |S| = 200, Wurzel bis zum eigenen
   Ende, B&C ab den Ständen der Abbruchregel. Etwa 60 Prozesse, nichts daneben starten. Läuft vom Rauchtest bis zur
   Rückgabe ohne Zwischenfreigabe, mit Selbstkorrektur von Ablauffehlern (nur `gesamtzeit/lauf.py`). **Ab 08.12.:
   pausieren, anderen Lauf rechnen, dann mit 10 Orakel-Jobs fortsetzen** (Abschnitt „Neu ab 08.12.2026“ im Auftrag).
6. **Gesamtzeit bis zum Optimum, Stufe 2 (etwa 6–10 h, mit Wiederanlauf):** Auftrag
   `BDD3/SSLP/gesamtzeit/AUFTRAG_STUFE2.md`, Protokoll `BDD3/SSLP/reihung/PROTOKOLL.md` (Abschnitt „Lauf Gesamtzeit,
   Stufe 2“). NLrb σ 0,1, Lbb und RLS auf den 12 Instanzen mit |S| = 50, feste Schwellen aus Stufe 1, alle 36 Jobs
   zugleich. Läuft vom Rauchtest bis zur Rückgabe ohne Zwischenfreigabe, mit Selbstkorrektur (nur `gesamtzeit/lauf.py`).
7. **Zurückgestellt:** Orakel für alle, Teil B (12 Instanzen mit |S| = 200; `mittel_cuts.nacht_4b --mit-b`). Nicht
   starten, bis der Nutzer es freigibt.

Frühere Läufe: Orakel-PoC Schritt 4 (`BDD3/SSLP/mittel_cuts/AUFTRAG_ORAKEL.md`), zentrierte Suche online (`BDD3/SSLP/netz_sslp/AUFTRAG_ZENTRIERT_ONLINE.md`), Kontrolle M4 und Kombination M3 + M4 (`BDD3/SSLP/mittel_cuts/AUFTRAG_KOMBINATION.md`), Startpunkt der λ̄-MILPs (`BDD3/SSLP/mittel_cuts/AUFTRAG_STARTPUNKT.md`), Modifikationen der λ̄-Phase (`BDD3/SSLP/mittel_cuts/AUFTRAG_MODIFIKATIONEN.md`), Baselines Szenarienmittel-Cuts (`BDD3/SSLP/mittel_cuts/AUFTRAG_BASELINE.md`), gestörtes Orakel (`BDD3/SSLP/netz_sslp/AUFTRAG_ORAKEL_STOERUNG.md`), Orakel-Labels und Spann-Tests (`BDD3/SSLP/netz_sslp/AUFTRAG_IOR.md`), Orakel-Online-Test
(`BDD3/SSLP/netz_sslp/AUFTRAG_ORAKEL_ONLINE.md`). Die Orakel-Labels (`BDD3/SSLP/netz_sslp/orakel_labels/`) bleiben im
Repo, weil auf ihnen Netze trainiert und getestet werden.

Fremdes Material steht unter dem Recht seiner Urheber und ist nur für den eigenen Gebrauch hier. Das betrifft die
20 SSLP-Instanzen von Chen & Luedtke.
