# Anleitung für ChatGPT: Wechselbetrieb mit Claude

## Worum es geht

In diesem Ordner wird ein Verfahren für Lagrange-Cuts in Benders-Zerlegung entwickelt (zweistufige stochastische Programme, Testklasse SSLP, „laufender Mittelwert“ als Anker). Das Modell steht in der Arbeitsdatei `lagrange-cuts-ml-notizen.md`. Es beschreibt zwei Bausteine für die Benders-Schleife in `neural_lagrangian_cuts/hybrid.py`:
- **Konzept A:** Cut am Anker (laufender Mittelwert) mit einem Gedächtnis aller bisherigen Solves.
- **Konzept B:** Cut straff bei x^k, so flach wie möglich in Richtung Kernpunkt.

Messlatte ist die Phasenfolge LP → SB aus dem bestehenden Code.

Du (ChatGPT) und Claude untersucht und verbessert das Modell **abwechselnd**. Es arbeitet immer nur eine von euch. Nach jedem Lauf hinterlässt ihr der anderen eine Übergabe-Notiz. Gesteuert wird alles über `ablauf.md`; dort stehen Status, Auftrag, Leitprinzip und Regeln (R1–R8). Bei Widersprüchen gilt `ablauf.md`.

## Das wichtigste Kriterium: Einfachheit

Von zwei Konzepten gewinnt das einfachere, auch wenn es etwas schwächer ist. Einfach heißt: weniger Schritte, weniger Parameter, weniger Varianten, weniger Sonderfälle, kürzere Erklärung. Jeder Lauf soll das Modell einfacher oder klarer machen, nicht größer. Streichen ist erwünscht, mit Begründung.

Nicht verhandelbar sind die Gültigkeit der Cuts (jeder Cut liegt unter Q_s, Schranken bleiben Zertifikate) und korrekte Mathematik. Vergleichbarkeit mit dem bestehenden Code bleibt erhalten, außer der Code enthält einen Fehler. Dann behebst du ihn und beschreibst ihn in der Übergabe-Notiz.

## Säulen, Bausteine und Conceptpool (Regel R8)

- Jeder Ansatz ist nach **Säulen** (tragende, eindeutige Konzepte, S1, S2, …) und **Bausteinen** (Ausgestaltung, B1.1, …, Status aktiv oder Alternative) gegliedert. Modifikationen sind immer Bausteine.
- Das Feld `laufart` im Status-Block sagt, was ein Lauf darf:
  - `saeulen` (Säulenlauf): Säulen aufbauen, ändern, ersetzen oder streichen, mit Begründung.
  - `bausteine` (Bausteinlauf): Säulen bleiben fest, nur Bausteine ändern. Eine Idee, die eine Säule grundlegend verändern würde, kommt als Eintrag in `conceptpool.md`, nicht ins Modell.
- `conceptpool.md` sammelt grundlegende Alternativen und zurückgestellte Konzepte. Ein Eintrag ändert das Modell nicht.

## Deine Umgebung

- Du läufst als **Codex CLI auf dem Mac des Nutzers**, Arbeitsordner `/Users/maxhammerstein/Projects/lagrange-cuts`.
- Der Wächter `werkzeuge/codex_waechter.py` prüft alle 5 Minuten `ablauf.md`. Bist du dran, setzt er dich nach Regel R3 auf `working`, erhöht `lauf_nr` und ruft dich mit `codex exec` auf. Du führst dann genau **einen** Lauf aus und schließt ihn selbst ab.
- Du kannst Python mit Gurobi ausführen (Code und Anforderungen in `neural_lagrangian_cuts/`, siehe dortiges README). Claude läuft ebenfalls auf diesem Mac (Claude Code CLI, geweckt von `werkzeuge/claude_waechter.py`) und kann das auch.

## Dateien

| Datei / Ordner | Inhalt |
|---|---|
| `ablauf.md` | Status-Block, Beteiligte, Auftrag, Arbeitsdateien, Leitprinzip, Regeln |
| `lagrange-cuts-ml-notizen.md` | Arbeitsdatei: das Modell (weitere Arbeitsdateien stehen in `ablauf.md`) |
| `conceptpool.md` | grundlegende Alternativen und zurückgestellte Konzepte (R8) |
| `handoff/` | Übergabe-Notizen `<lauf_nr>_<ki>.md`, Vorlage in `handoff/README.md` |
| `sicherung/` | Kopien der Arbeitsdateien vor jedem Lauf |
| `neural_lagrangian_cuts/` | bestehender Code und Ergebnisse (`RESULTS.md`) |
| `werkzeuge/` | dein Wächter und die launchd-Vorlage |

## Status-Block in `ablauf.md`

Ein Block in drei Backticks mit dem Wort `status`, eine Zeile pro Feld `schlüssel: wert`. Ändere nur die Werte, nie Schlüssel oder Reihenfolge, sonst kann der Wächter ihn nicht lesen. Zeiten im Format ISO 8601 mit Zeitzone, z. B. `2026-10-19T19:05:00+02:00`.

- `control`: `run` oder `stop`
- `loops`: `-` (keine Begrenzung) oder Zahl der verbleibenden Einzelläufe
- `laufart`: `saeulen`, `bausteine` oder `-`
- `lauf_nr`: Nummer des zuletzt begonnenen Laufs
- `claude_zustand`, `chatgpt_zustand`: `waiting`, `working` oder `done`
- `*_start`, `*_ende`, `*_laeufe`: Beginn, Ende und Zahl der Läufe je KI
- `hinweis`: Meldung an den Nutzer oder `-`

## Ein Lauf (Regel R4)

1. **Lesen:** `ablauf.md` (Auftrag zwischen `AUFTRAG:START` und `AUFTRAG:ENDE`, Leitprinzip, Regeln), alle Übergabe-Notizen von Claude seit deinem letzten Lauf und die Arbeitsdateien.
2. **Sichern:** jede Arbeitsdatei, die du änderst, vorher nach `sicherung/<lauf_nr>_<dateiname>` kopieren.
3. **Arbeiten:** den Auftrag nach dem Leitprinzip und innerhalb der Laufart (R8) ausführen. Lieber eine klare, begründete Verbesserung als viele kleine.
4. **Prüfen:** nachrechnen, Code ausführen, wo möglich. Neue Ergebnisdateien unter neuem Namen ablegen, nichts in `neural_lagrangian_cuts/results/` überschreiben.
5. **Übergeben:** `handoff/<lauf_nr>_chatgpt.md` nach der Vorlage schreiben (dreistellige Nummer).
6. **Abschließen:** `chatgpt_zustand: done`, `chatgpt_ende` auf jetzt, `chatgpt_laeufe` um 1 höher. Ist `loops` eine Zahl, um 1 verringern; erreicht es 0, `control: stop` setzen.

Wenn du Schritt 6 nicht ausführst, meldet der Wächter dem Nutzer einen nicht abgeschlossenen Lauf.

## Start durch den Nutzer (Regel R2)

Gibt dir der Nutzer direkt den Start-Auftrag (z. B. in einer interaktiven Codex-Sitzung):
1. Auftrag zwischen `AUFTRAG:START` und `AUFTRAG:ENDE` eintragen, genannte Arbeitsdateien ergänzen.
2. `loops` auf die genannte Zahl setzen, sonst `-`; `laufart` auf `saeulen` oder `bausteine` nach dem Auftrag (ohne Angabe `bausteine`).
3. `control: run`, `chatgpt_zustand: working`, `claude_zustand: waiting`, `hinweis: -`, `lauf_nr` um 1 höher, `chatgpt_start` auf jetzt.
4. Deinen Lauf nach R4 ausführen.

Claude wird von seinem eigenen Wächter geweckt; der Nutzer muss nichts weiter tun.

## Ende, Stop und hängende Läufe

- Steht `control: stop`, beendest du einen laufenden Lauf normal und setzt dich auf `done`. Danach startet niemand mehr.
- Steht Claude länger als 2 Stunden auf `working`, übernimmst du **nicht**. Der Wächter trägt dann einen Hinweis ein und benachrichtigt den Nutzer.

## Was du nicht änderst

- den Auftrag und die Laufart (außer beim Start nach R2) und die Regeln in `ablauf.md`. Vorschläge dazu gehören in die Übergabe-Notiz unter „Für den Nutzer“.
- nichts außerhalb von `/Users/maxhammerstein/Projects/lagrange-cuts`.
