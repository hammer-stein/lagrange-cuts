# Ablauf: Claude und ChatGPT im Wechsel

Claude und ChatGPT untersuchen und verbessern abwechselnd das Modell in den Arbeitsdateien. Jeder Ansatz ist nach **Säulen** und **Bausteinen** gegliedert; ein Lauf ist entweder ein **Säulenlauf** oder ein **Bausteinlauf** (Regel R8). Grundlegende Alternativen und zurückgestellte Ideen sammelt `conceptpool.md`. Immer arbeitet nur eine der beiden KIs. Nach jedem Lauf hinterlässt sie der anderen eine Übergabe-Notiz im Ordner `handoff/`. Gesteuert wird alles über diese Datei.

---

## Status

Maschinenlesbar. Nur die Werte hinter dem Doppelpunkt ändern, Schlüssel und Reihenfolge nicht.

```status
control: run
loops: -
laufart: bausteine
lauf_nr: 35
claude_zustand: waiting
claude_start: 2026-11-03T15:26:23+01:00
claude_ende: 2026-11-03T15:34:30+01:00
claude_laeufe: 17
chatgpt_zustand: done
chatgpt_start: 2026-11-23T09:15:17+01:00
chatgpt_ende: 2026-11-23T19:08:51+01:00
chatgpt_laeufe: 17
hinweis: -
```

| Feld | Werte | Bedeutung |
|---|---|---|
| control | `run` / `stop` | `run`: Der Wechsel läuft. `stop`: Die arbeitende KI beendet ihren Lauf, danach startet keine mehr. |
| loops | `-` oder Zahl | `-`: keine Begrenzung. Zahl: verbleibende Läufe insgesamt (einzelne Läufe, nicht Paare). |
| laufart | `saeulen` / `bausteine` / `-` | Art der aktuellen Läufe (R8); gesetzt beim Start nach R2 |
| lauf_nr | Zahl | fortlaufende Nummer des letzten begonnenen Laufs, auch für die Dateinamen der Übergabe-Notizen |
| *_zustand | `waiting` / `working` / `done` | Zustand der jeweiligen KI |
| *_start, *_ende | Zeitpunkt (ISO 8601 mit Zeitzone) oder `-` | Beginn und Ende des letzten Laufs |
| *_laeufe | Zahl | Zahl der abgeschlossenen Läufe |
| hinweis | Text oder `-` | Meldung an den Nutzer, z. B. bei einem hängenden Lauf |

## Beteiligte

| | Claude | ChatGPT |
|---|---|---|
| Produkt | Claude Code CLI auf diesem Mac | Codex CLI auf diesem Mac |
| Modell | claude-opus-5-5 (konfiguriert) | *(eintragen)* |
| Wie die KI merkt, dass sie dran ist | `werkzeuge/claude_waechter.py`, alle 5 Minuten per launchd | `werkzeuge/codex_waechter.py`, alle 5 Minuten per launchd |
| Tests mit Gurobi | ja, auf dem Mac | ja, auf dem Mac |

---

## Auftrag

Wird von der KI eingetragen, der der Nutzer den Start-Auftrag gibt. Ändern darf ihn nur der Nutzer (direkt oder über eine KI). Jeder Lauf führt genau diesen Auftrag aus.

<!-- AUFTRAG:START -->
Rahmaniani et al., The Benders Dual Decomposition Method: detaillierter Abgleich des Originalpapers mit den Implementierungen BDD3 für CFL-S und SNIP. Alle belegbaren Abweichungen identifizieren, SNIP-Replikationslücke untersuchen, ausführlich nach Originalcode auf GitHub und anderen Quellen suchen. Ergebnisse mit Paperstellen, Codezeilen, Prüfungen und verbleibenden Unklarheiten dokumentieren.
Nutzerpräzisierung im laufenden Audit: Analyse und Dokumentation fortsetzen, noch nichts am Code ändern. Vorübergehende Codekorrekturen aus Lauf 035 wurden zurückgenommen; auch Folgeläufe dürfen sie ohne neuen Nutzerauftrag nicht anwenden.
<!-- AUFTRAG:ENDE -->

**Arbeitsdateien** (die Dateien, an denen gearbeitet wird; neue dürfen dazukommen, siehe Regeln):

<!-- DATEIEN:START -->
- `BDD3/PROX/bdd3_cfls/`, `BDD3/SNIP/`, `bdd3-cfls-spezifikation.md` (Prüfgegenstand)
- `PDFs/Rahmaniani-BendersDualDecomposition-2020.pdf`, `tmp/bdd3_schritt1/paper-cirrelt-2019-27.pdf` (Paper)
- `BDD3/rahmaniani-audit-20261123.md` (Prüfbericht)
- `tmp/rahmaniani_audit_035/` (Prüfskripte und neue Ergebnisse)
<!-- DATEIEN:ENDE -->

---

## Leitprinzip: Einfachheit

Das wichtigste Kriterium ist **Einfachheit**. Von zwei Konzepten gewinnt das einfachere, auch wenn es etwas schwächer ist.

- **Einfach heißt:** weniger Schritte, weniger Parameter, weniger Varianten, weniger Sonderfälle, kürzere Erklärung.
- **Jeder Lauf soll das Modell einfacher oder klarer machen**, nicht größer. Ein neuer Baustein braucht eine Begründung, warum es ohne ihn nicht geht. Wer etwas hinzufügt, prüft, ob dafür etwas anderes wegfallen kann.
- **Streichen ist erlaubt und erwünscht**, mit Begründung in der Übergabe-Notiz.
- **Im Bausteinlauf heißt Einfachheit:** Bausteine vereinfachen, nicht Säulen umbauen. Eine einfachere Idee, die eine Säule ändern würde, kommt in `conceptpool.md` (R8).
- **Nicht verhandelbar:**
  - Gültigkeit der Cuts. Jeder Cut muss unter Q_s liegen, Schranken müssen Zertifikate bleiben.
  - Korrektheit der Mathematik.
- **Vergleichbarkeit mit dem bestehenden Code** (`neural_lagrangian_cuts`) bleibt erhalten, **außer** der bestehende Code enthält einen Fehler. Dann wird der Fehler behoben, und die Übergabe-Notiz beschreibt ihn und seine Folgen für frühere Ergebnisse.

---

## Regeln

### R1 Wer arbeitet

Es arbeitet immer nur eine KI. Eine KI beginnt nur dann einen Lauf, wenn alle drei Bedingungen gelten:
- `control: run`
- der eigene Zustand ist `waiting`
- der Zustand der anderen KI ist `done`

### R2 Start durch den Nutzer

Der Nutzer gibt einer KI den Start-Auftrag. Diese KI:
1. trägt den Auftrag zwischen `AUFTRAG:START` und `AUFTRAG:ENDE` ein und, falls genannt, die Arbeitsdateien,
2. setzt `loops` auf die genannte Zahl, sonst auf `-`, und `laufart` auf `saeulen` oder `bausteine` nach dem Auftrag (ohne Angabe: `bausteine`),
3. setzt `control: run`, den eigenen Zustand auf `working`, den der anderen auf `waiting` und `hinweis: -`,
4. beginnt sofort ihren Lauf (R4). Danach übernehmen die beiden Wächter das Wecken.

### R3 Übernahme

Sieht eine wartende KI die Bedingungen aus R1 erfüllt, setzt sie zuerst
- den eigenen Zustand auf `working` und den der anderen auf `waiting`,
- `lauf_nr` um 1 höher und den eigenen Start auf die aktuelle Zeit,

und beginnt dann ihren Lauf.

### R4 Ein Lauf

1. **Lesen:** diese Datei (Auftrag, Leitprinzip, Regeln), alle Übergabe-Notizen der anderen KI seit dem eigenen letzten Lauf und die Arbeitsdateien.
2. **Sichern:** Jede Arbeitsdatei, die geändert wird, vorher nach `sicherung/<lauf_nr>_<dateiname>` kopieren.
3. **Arbeiten:** den Auftrag nach dem Leitprinzip und innerhalb der Laufart (R8) ausführen. Lieber eine klare, begründete Verbesserung als viele kleine.
4. **Prüfen:** Rechnungen nachrechnen, Code ausführen, wenn möglich. Was die KI selbst nicht ausführen kann (z. B. Claude ohne Gurobi), kommt als Bitte in die Übergabe-Notiz.
5. **Übergeben:** Notiz `handoff/<lauf_nr>_<ki>.md` nach der Vorlage in `handoff/README.md` schreiben (dreistellige Nummer, z. B. `004_chatgpt.md`).
6. **Abschließen:** eigenen Zustand auf `done`, eigenes Ende auf die aktuelle Zeit, eigene Läufe um 1 höher. Ist `loops` eine Zahl, um 1 verringern. Erreicht `loops` dabei 0, `control: stop` setzen.

### R5 Ende

- Steht `control: stop`, beendet die arbeitende KI ihren laufenden Lauf normal (R4 vollständig) und setzt sich auf `done`. Die andere startet nicht mehr.
- Endzustand: Die zuletzt arbeitende KI steht auf `done`, die andere auf `waiting`.
- Beide Wächter laufen weiter, tun aber nichts.

### R6 Hängende Läufe

Steht eine KI länger als **2 Stunden** auf `working` (gerechnet ab ihrem Start), übernimmt die andere **nicht**. Sie trägt stattdessen eine Meldung in `hinweis` ein und benachrichtigt den Nutzer (der Wächter per macOS-Mitteilung). Der Nutzer entscheidet, wie es weitergeht.

### R7 Was erlaubt ist

- Arbeitsdateien ändern, neue Arbeitsdateien anlegen (z. B. zum neuronalen Netz) und unter „Arbeitsdateien“ eintragen.
- Code schreiben und Tests ausführen, auch im Ordner `neural_lagrangian_cuts`. Bestehende Ergebnisdateien in `results/` nicht überschreiben, neue Ergebnisse unter neuem Namen ablegen.
- Nicht ändern: den Auftrag und die Laufart (außer beim Start nach R2) und diese Regeln. Vorschläge dazu gehören in die Übergabe-Notiz an den Nutzer.
- Nichts außerhalb von `Projects/lagrange-cuts` verändern.

### R8 Säulen, Bausteine und Conceptpool

- **Säule:** ein tragendes, eindeutiges Konzept eines Ansatzes. Fällt es weg, ist es ein anderer Ansatz.
- **Baustein:** jede Ausgestaltung einer Säule: Schritte, Formeln, Parameter, Varianten, Alternativen. **Modifikationen sind immer Bausteine.** Eine neue Säule entsteht nur, wenn ein eigenständiges Konzept hinzukommt.
- **Gliederung:** Jede Datei, die einen Ansatz beschreibt (z. B. `lagrange-cuts-ml-notizen.md`), beginnt mit einer Übersicht der Säulen (S1, S2, …). Je Säule folgen die Säulenaussage und ihre Bausteine (B1.1, B1.2, …) mit Status **aktiv** oder **Alternative**. Testpläne, Ergebnisse und offene Fragen stehen getrennt und sind keine Säulen.
- **Säulenlauf** (`laufart: saeulen`): Säulen dürfen aufgebaut, verändert, ersetzt oder gestrichen werden. Jede Änderung an einer Säule wird in der Übergabe-Notiz begründet. Geprüfte, aber nicht übernommene Alternativen kommen in `conceptpool.md`.
- **Bausteinlauf** (`laufart: bausteine`): Säulen sind fest. Nur Bausteine werden geändert, ergänzt, gestrichen oder zwischen aktiv und Alternative getauscht. Würde eine Idee eine Säule grundlegend verändern, wird sie **nicht** umgesetzt, sondern als Eintrag in `conceptpool.md` abgelegt und in der Übergabe-Notiz erwähnt.
- **Conceptpool:** `conceptpool.md` sammelt grundlegende Alternativen und Konzepte, die erst später interessant werden, nach der Vorlage dort. Ein Eintrag ändert das Modell nicht. Übernommen wird ein Konzept nur in einem Säulenlauf.

---

## Ordner

| Ordner | Inhalt |
|---|---|
| `conceptpool.md` | Sammlung grundlegender Alternativen und zurückgestellter Konzepte (R8) |
| `expose/` | Exposé als LaTeX zum aktuellen Modell (A mit Warmstart-Bundle, B mit Reparatur) |
| `handoff/` | Übergabe-Notizen, eine pro Lauf; Vorlage in `handoff/README.md` |
| `sicherung/` | Kopien der Arbeitsdateien vor jedem Lauf |
| `werkzeuge/` | Wächter `claude_waechter.py` und `codex_waechter.py` mit je einer launchd-Datei |
| `AGENTS.md` | Anleitung für ChatGPT (wird von Codex automatisch gelesen) |
| `CLAUDE.md` | Anleitung für Claude (wird von Claude Code automatisch gelesen, verweist auf `AGENTS.md`) |
