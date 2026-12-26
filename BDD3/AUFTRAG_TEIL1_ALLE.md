# Auftrag für Claude auf der WS08: Teil 1 aller vier Probleme nacheinander (FMCND, SMRCSP, CFL-S, SNIP)

Stand 26.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Erst beginnen, wenn der Nutzer den Start
freigibt.** Dieser Auftrag geht den Abschnitten „Block 1“ der vier `AUFTRAG_PAKET_C.md` vor. Für Grundlagen, Regeln,
„Nichts löschen“ und „Commit und Push“ gelten die Aufträge der Probleme weiter.

## Worum es geht

Nutzerentscheid 26.12.2026: Paket C ist ab jetzt immer zweigeteilt. **Teil 1** = Lerndatenaufnahme und
Orakel-Potenzialprobe: NLrb mit dem Orakel-λ\* (σ 0,1, Orakelzeit nicht auf der Wirtsuhr) gegen RLS\* auf 12
Instanzen, ausgewertet mit der Paper-Regel **und** dem Orakel-Wechsel. Teil 1 läuft für alle vier Probleme
**nacheinander**, damit sich die Zeitmessungen der Probleme nicht gegenseitig stören. Danach sieht der Nutzer alle
Ergebnisse an, passt gegebenenfalls an und entscheidet je Problem über **Teil 2** (Netztraining, S3, S4, Hauptlauf).
**Teil 2 startest du nicht.**

| Reihenfolge | Problem | Befehl (Ordner) | Probe | Lerndaten | Dauer grob |
|---|---|---|---|---|---|
| 1 | FMCND | `fmcnd.paket_c teil1` (`BDD3\FMCND`), laufende Suite `ergebnisse\20261225-013918_paket_c`, P = 48 | 12 E (6 fertig, 6 neu), 2 h | 58/60 fertig, 2 leere Pfade ein letzter Versuch | 14–16 h |
| 2 | SMRCSP | `smrcsp.teil1 teil1` (`BDD3\SMRCSP`), neue Suite, P = 12 | alle 12 E (2001–2012), 1 h | liegen aus Paket C vor (nicht neu) | 4–12 h |
| 3 | CFL-S | `cfls.paket_c teil1` (`BDD3\CFLS`), neue Suite, P = 32 | 12 E (Gruppen 101–124), 2 h | y\*, 16 Lernpfade (3600 s Wirtsuhr) | 12–16 h |
| 4 | SNIP | `snip_wirt.paket_c teil1` (`BDD3\SNIP`), neue Suite, P = 12 | g201–g204 + 8 neue `probe` g205–g212, **21 600 s** | y\* (RLS\* + B&C), 12 Lernpfade (10 800 s) | 1–2 Tage |

Insgesamt etwa 3–4 Tage. Die kürzeren Probleme laufen zuerst, damit der Nutzer früh Ergebnisse sieht.
Neben diesem Lauf läuft nichts anderes.

## Block 0: Stand prüfen (etwa 30 min)

1. `git pull --ff-only`. Das FMCND-`potenzial_orakel` (`fluss_orakel.ps1`) läuft weiter und wird **nicht** beendet:
   Der Pull ändert nur Python-Dateien, die laufende Prozesse schon geladen haben. Neue Aufträge dieses Laufs starten
   erst nach dessen Ende.
2. Tests in jedem Problemordner mit `$G -m pytest -q tests` (FMCND, SMRCSP, CFLS, SNIP) und in `..\SSLP` → grün.
   Ohne `GRB_LICENSE_FILE` in der Prüfshell scheitern Tests an der Lizenz.
3. Suiten anlegen. Das legt nur Ordner und `eingaben.json` an:
   ```powershell
   cd BDD3\SMRCSP; & $G -m smrcsp.teil1 anlegen                                                   # → $Smrcsp
   cd ..\CFLS;   & $G -m cfls.paket_c anlegen --paket-b ergebnisse\20261223-002712_paket_b_s2       # → $Cfls
   cd ..\SNIP;   & $G -m snip_wirt.paket_c anlegen --paket-b ergebnisse\20261222-222324_paket_b_k4  # → $Snip
   ```
   Jeder Befehl gibt den Suite-Ordner aus. Trage im Skript die relativen Pfade `ergebnisse\<zeit>_…` ein.
4. In `BDD3\PROTOKOLL_TEIL1.md` vermerken: Pull-Commit, Testergebnisse, die drei Suiten, Startzeit.

## Block 1: Start (ein Fenster, läuft ohne Halt bis „alle fertig“)

```powershell
cd C:\Users\ufvsr\Documents\lagrange-cuts\BDD3
Start-Process powershell -ArgumentList "-NoExit", "-File", "teil1_alle.ps1", "-Smrcsp", "<SMRCSP-Suite>",
    "-Cfls", "<CFL-S-Suite>", "-Snip", "<SNIP-Suite>"
```

`teil1_alle.ps1` wartet, bis in `FMCND\ergebnisse\20261225-013918_paket_c\fluss_orakel.log` die Zeile
`ende potenzial_orakel` steht. Danach rechnet es nacheinander FMCND, SMRCSP, CFL-S und SNIP, jeweils `teil1`. Ablauf
und Fehler stehen in `BDD3\teil1_alle.log`, die Konsole je Problem in `<suite>\konsole_teil1.log` mit Rückgabe in
`konsole_teil1.log.rc`. Teil 1 ist fortsetzbar: Fertige Aufträge, Lernpfade und Pfade mit `leer.json` werden
übersprungen. Nach einem Abbruch des Fensters startest du dasselbe Skript mit denselben Suiten neu.

Ergebnis je Problem: `<suite>\teil1.json`, `potenzial.json`, `potenzial_orakel.json` und die Zeile
`URTEIL TEIL1 fertig: Lernpfade … (leer …), Potenzial Paper faktor=… siege=…/12, Orakel-Wechsel faktor=… siege=…/12 p=…`.

## Begleiten, Fehler, Commit

- **Nach jedem `ende <Problem>`** in `teil1_alle.log`:
  - Ergebnis in `PROTOKOLL_TEIL1.md` eintragen. Je Instanz gehören dazu: RLS\* und Orakel unter Paper-Regel und
    Orakel-Wechsel, bester Stand (Wurzel-/Baumzeit), Orakel-Wandzeit, leere Lernpfade.
  - Kleine Dateien committen und pushen (Nachricht `<Problem> Teil 1: <URTEIL-Zeile>`): `teil1.json`,
    `potenzial*.json`, `eingaben.json`, je Probe-Auftrag `auftrag.json`, `ergebnis.json`, `wurzel.json`,
    `orakel.json`, `packen.json` der Lerndaten, `leer.json`, die Konsolen.
  - `cuts.npz`, `zustaende.npz` und Orakel-Caches bleiben auf der WS08 (nie löschen).
  - Das Skript läuft dabei weiter.
- **Fehler** (`rc ≠ 0`):
  - Das Skript macht mit dem nächsten Problem weiter.
  - Du grenzt die Ursache ein und hältst sie in `PROTOKOLL_TEIL1.md` fest.
  - Ist es ein klarer Programmfehler, gilt die Selbstkorrektur des jeweiligen `AUFTRAG_PAKET_C.md`: Code, keine
    Regeln, Zeitgrenzen oder Instanzen. Dann behebst du ihn, testest, committest und rechnest **nach** dem Ende der
    Kette `teil1` für dieses Problem allein nach (fortsetzbar). So stört der Nachlauf die Zeitmessung der anderen
    Probleme nicht.
  - Sonst bleibt das Problem stehen, mit Bericht.
- **Leere Lernpfade** sind kein Fehler. Sie werden vermerkt und gemeldet. Eine leere Prüfinstanz (`Prüfinstanzen ohne
  Lernpfad`) hält dagegen das Problem an.

## Abschluss

Nach `alle fertig`: Bericht an den Nutzer mit einer Tabelle je Problem. Sie enthält Paper-Faktor, Siege, p,
Orakel-Wechsel-Faktor, Siege, p, die Lernpfade (davon leer), Auffälligkeiten (Orakel-Wandzeit, Zeitlimits,
unverträgliche Schranken) und die vorab festgelegten Lesarten:
- **SMRCSP:** Ist der Orakel-Faktor unter beiden Regeln > 0,90, ist das Potenzial für Bauform C ausgeschlossen
  (Nutzerentscheid 26.12.).
- **Alle:** Die Schwelle 0,90 dient nur zur Information. Über Teil 2 entscheidet der Nutzer.

Dann **Halt**. Teil 2 nur auf Wort des Nutzers.
