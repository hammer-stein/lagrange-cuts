# Auftrag für Claude auf dem IOR-Rechner: Orakel-Labels und Spann-Tests (SSLP)

Stand 30.11.2026, geschrieben von Claude auf dem Mac des Nutzers. Dieses Dokument ist dein Auftrag. Die übrigen
Notizen im Repo (`ablauf.md`, `lagrange-cuts-ml-notizen.md` usw.) sind nur Hintergrund; der dort beschriebene
Wechselbetrieb mit ChatGPT, die Wächter und der Status-Block gelten **nicht** für dich und werden nicht verändert.
Die Technik steht in `ORAKEL_LAUF.md` (gleicher Ordner), die Verfahren im Kopf von `orakel_labels.py` und
`spann_tests.py`.

## Ziel

1. **Orakel-Labels λ\*:** Für alle 15.467 erfassten Separationen (20 Trainingsinstanzen, `vorversuch_netz/daten_v2`)
   den (fast) optimalen Lagrange-Cut im ganzen Raum berechnen, wie C&L `IterativeLag` mit Level-Schritt,
   α = 10·‖c‖₁ (Beschluss des Nutzers), δ = 0,001. Befehl: `start_orakel.py alle`.
2. **Spann-Tests:** danach auf einer Stichprobe (25 Separationen je Instanz) prüfen, wie nah λ_prev, λ̄ und die
   C&L-Basis an λ\* herankommen. Befehl: `start_orakel.py spann`.
3. Ergebnisse (`netz_sslp/orakel_labels/`) per Git zurück auf GitHub, damit sie auf dem Mac ausgewertet werden.

Der Code ist fertig und auf dem Mac getestet. Deine Aufgabe ist Einrichten, Messen, Absprechen, Starten, Überwachen.
Keine methodischen Änderungen.

## Ablauf in Phasen. Nach jeder Phase anhalten und mit dem Nutzer absprechen.

### Phase 0: Rechner erfassen (nur lesen, nichts installieren)

Ermitteln und dem Nutzer als kurze Tabelle berichten:
- CPU-Modell, physische Kerne, logische Prozessoren, Taktfrequenz; Arbeitsspeicher (gesamt, frei);
- Windows-Version; freier Platz auf den Laufwerken; wo das Repo liegt;
- aktuelle Auslastung: andere angemeldete Benutzer (`query user`), laufende rechenintensive Prozesse;
- Energieoptionen: Ruhezustand/Standby nach wie vielen Minuten (`powercfg /query` bzw. `powercfg /a`), anstehende
  Windows-Updates oder geplante Neustarts, soweit ohne Administratorrechte sichtbar;
- vorhandene Werkzeuge: Python (`py -0p`), uv, Git, Gurobi (`gurobi_cl --version`, Lizenzdatei `gurobi.lic` in
  `C:\Users\<Name>\`, `C:\gurobi\` oder über `GRB_LICENSE_FILE`).

Dazu ein Vorschlag für die Zahl paralleler Prozesse (jede Einheit rechnet mit 1 Thread; 1–2 Kerne für die Bedienung
frei lassen; physische Kerne zählen, nicht logische) und offene Fragen an den Nutzer. **Dann anhalten.**

### Phase 1: Einrichten und prüfen (nach Freigabe)

Nach `ORAKEL_LAUF.md`, Abschnitt „Einrichten“ (uv, Python 3.11, `.venv-g10` mit gurobipy 10.0.3; ohne
Administratorrechte). Dann der Prüfbefehl aus Abschnitt 1. Erwartet (Mac, Gurobi 10.0.3):
MILPs `[40 35]`, h `[156.29 28.06]`, grund `delta delta`. Zusätzlich das Feld `zeit` ausgeben
(`r['zeit'].round(2)`): auf dem Mac `[1.2 4.51]`, Summe 5,7 s (Apple M1, ein Kern). Daraus den Geschwindigkeitsfaktor
f = (Summe hier) / 5,7 bestimmen (zwei- bis dreimal messen, Median).

Hochrechnung für den Nutzer (Mac-Werte, gemessen an 60 Separationen mit 4 parallelen Prozessen, ±20 %):

| Schritt | CPU-Stunden auf dem Mac | hier: Dauer ≈ CPU-h · f / Zahl paralleler Prozesse |
|---|--:|---|
| Kostenmessung `probe` (3 Varianten × 100) | ≈ 1 | |
| Volllauf `alle` | ≈ 73 | |
| Spann-Tests `spann` (500 Separationen) | ≈ 1,3 | |

Hinweis: Laufen viele Prozesse parallel, wird jeder einzelne meist langsamer (Turbo-Takt, Speicherbandbreite); die
Kostenmessung zeigt das. **Dann anhalten**: Ergebnis des Prüfbefehls, f, Hochrechnung, Vorschlag.

Weichen MILPs oder h deutlich ab (nicht nur Kleinigkeiten durch Gleichstände), nicht weitermachen: wahrscheinlich
falsche Gurobi-Fassung.

### Phase 2: Kostenmessung (nach Freigabe)

`.venv-g10\Scripts\python.exe netz_sslp\start_orakel.py probe --parallel <N>`, danach
`.venv-g10\Scripts\python.exe -m netz_sslp.orakel_labels bericht`. Berichten: Zeit je Separation, Hochrechnung des
Volllaufs mit dem gewählten N, Anteil „zeit“ (Budget 120 s zu knapp?), ob die Hauptvariante δ erreicht. Zum
Vergleich der Mac (60 Separationen, Hauptvariante): alle erreichen δ, MILPs im Mittel 55, Zeit je Separation 15,7 s,
h\*/a_C&L im Median 2,17. **Dann anhalten.**

### Phase 3: Volllauf (nach Freigabe)

`.venv-g10\Scripts\python.exe netz_sslp\start_orakel.py alle --parallel <N>`

- So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft, z. B. in einem eigenen PowerShell-Fenster über
  `Start-Process powershell -ArgumentList '-NoExit', '-Command', '<Befehl>' -WorkingDirectory <SSLP-Ordner>`.
- Fortschritt: `netz_sslp\orakel_labels\alle.log` und die Zahl der Dateien in
  `netz_sslp\orakel_labels\voll_ac10_d0.001\` (rund 160 Einheiten). Nach einem Abbruch denselben Befehl erneut
  starten, fertige Einheiten werden übersprungen.
- Den Nutzer erinnern: Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein
  Neustart.

### Phase 4: Spann-Tests und Rückgabe (nach dem Volllauf)

`.venv-g10\Scripts\python.exe netz_sslp\start_orakel.py spann --parallel <N>`, Bericht in
`netz_sslp\orakel_labels\spann_tests\voll_ac10_d0.001\BERICHT.md`. Dann **nur** den Ordner
`BDD3/SSLP/netz_sslp/orakel_labels` committen und nach Rückfrage pushen (`git add BDD3/SSLP/netz_sslp/orakel_labels`,
`git commit -m "Orakel-Labels IOR"`, `git push`).

## Regeln

- Keine Passwörter, PINs, Tokens oder Lizenzschlüssel eingeben; Anmeldungen (GitHub, Gurobi `grbgetkey`) macht der
  Nutzer selbst.
- Keine Administratorrechte, keine System- oder Energieeinstellungen ändern; Vorschläge dazu an den Nutzer.
- Nur Gurobi 10.0.3 (`.venv-g10`). Gurobi 13 verzerrt C&L RstrMIP auf SSLP.
- Keine Code-Änderungen ohne Rücksprache. Findest du einen Fehler (z. B. Windows-spezifisch), beschreiben, kleinste
  Korrektur vorschlagen, erst nach Freigabe ändern; geänderte Dateien in der Rückmeldung nennen.
- Keine Rechenläufe außer den hier genannten; nichts außerhalb des Repo-Ordners anlegen außer der Python-Umgebung von
  uv; keine fremden Prozesse beenden.
- Ins Repo nur `netz_sslp/orakel_labels` committen; vor jedem Push fragen.
- Antworten an den Nutzer auf Deutsch, kurz, mit den Zahlen.
