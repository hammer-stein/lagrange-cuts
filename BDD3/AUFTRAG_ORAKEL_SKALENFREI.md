# Auftrag für Claude auf der WS08: skalenfreies Orakel prüfen, CFL-S-Probe neu, SNIP-Wurzeldiagnose (29.12.2026)

Geschrieben von Claude auf dem Mac des Nutzers. Der Nutzer hat alle drei Blöcke beschlossen. Dieser Auftrag geht
`AUFTRAG_TEIL1_ALLE.md` und `AUFTRAG_ORAKEL_PRUEFUNG.md` vor. Für „Nichts löschen“ und „Commit und Push“ gelten die
bisherigen Aufträge weiter. Teil 2 startet nicht.

## Warum

Die Orakel-Prüfung vom 29.12. (`ORAKEL_PRUEFUNG\20261229-001612`) hat ergeben: Das Orakel ist auf CFL-S untauglich
(0 von 32 Antworten ok). FMCND, SMRCSP und SNIP sind tauglich. Auf CFL-S wirken zwei Skalierungsfehler zusammen:
1. **Hauptweg:** α = 10·‖c‖₁ = 6·10⁶ drückt π0 unter 1/α ≈ 1,7·10⁻⁷, also unter die Gurobi-Toleranzen. λ = π/π0 ist
   dann unbestimmt.
2. **Ersatzweg (α = 1):** Der Abbruch `ub_klein` prüft die normierte Verletzung gegen eine Schwelle in
   Originaleinheiten. Normiert ist h ≈ 5·10⁵ nur etwa 0,03, die Schwelle liegt bei etwa 0,5.

Behoben auf dem Mac (`netz_sslp/orakel_labels.iterlag_separation`, Parameter `skala`; `reihung/orakel_r.suche`):
- Mit `ersatz` (also im Paket C der vier Probleme) rechnet die Suche mit ρ = κ·π0, κ = max(α, 1). Das ist dieselbe
  Aufgabe mit derselben Normierung, nur anders dargestellt. Die Gültigkeit der Cuts bleibt unberührt.
- Den Abbruch `ub_klein` prüft die Suche jetzt in Einheiten von h.
- SMRCSP und SNIP haben κ = 1 und bleiben bis auf die h-Toleranz gleich.
- SSLP und die Lernpfade (`nlrb_daten`, ohne `ersatz`) sind unverändert.
- Alte Orakel-Caches aus Paket-C-Läufen gelten nicht mehr (Prüfsumme mit `|skalenfrei`).

Kurzprüfung auf dem Mac (je 1 Instanz, kurze Runden): CFL-S cap104-b3 jetzt **tauglich** (20/20, an der LP-Wurzel
2,5–3,6× die Benders-Verletzung). FMCND r04.5, SMRCSP s2004 und SNIP k13_4 tauglich (20/20, 10/10, 9/9), ohne `gleich`.
FMCND läuft an der LP-Wurzel weiter über den Ersatzweg. Das ist strukturell richtig: x̂ ist dort für die Szenarien
unzulässig, der Hauptweg endet sauber mit π0 = 0, es gibt also kein endliches λ\*.

## Reihenfolge

Block 1 und Block 3 laufen gleichzeitig. Block 2 startet erst nach dem Urteil von Block 1.

Vorher:
1. `git pull --ff-only`.
2. Tests mit `GRB_LICENSE_FILE`:
   - in FMCND, SMRCSP, CFLS und SNIP: `$G -m pytest -q tests`;
   - in SSLP: `PYTHONPATH=. $G -m pytest -q tests`, falls der Ordner `tests` dort liegt.
   Schlägt ein Test fehl, nichts starten und berichten.

## Block 1: Orakel-Prüfung mit der skalenfreien Suche (etwa 1–2 h)

1. Start aus `BDD3\SSLP` in einem eigenen Fenster:
   ```powershell
   cmd /c "$G -m netz_sslp.orakel_pruefung alle --parallel 8 > ..\ORAKEL_PRUEFUNG\konsole_skalenfrei.log 2>&1"
   ```
   Dieselben 8 Aufträge wie am 29.12., der neue Ordner ist `ORAKEL_PRUEFUNG\<zeit>\`. Der alte Ordner
   `20261229-001612` bleibt unverändert.
2. Den neuen Ordner und `konsole_skalenfrei.log` committen und pushen, Nachricht
   `Orakel-Prüfung skalenfrei: <URTEIL-Zeile>`.

**Lesart** wie am 29.12. (ok / schwach / falsch / kein / ohne; tauglich, wenn mindestens 90 % der bewertbaren
LP-Start-Antworten ok sind). Erwartet: alle vier tauglich, auf CFL-S kein `falsch` mehr. Bei FMCND an der LP-Wurzel
`ersatz_delta` (siehe oben).

## Block 2: CFL-S Teil 1 neu (nur wenn Block 1 `cfls=tauglich` meldet; Dauer unsicher, etwa 8–15 h)

Die alte CFL-S-Probe (`CFLS\ergebnisse\20261227-100402_paket_c`, am 28.12. angehalten) hat mit unbrauchbaren λ\*
gerechnet. Sie bleibt unverändert liegen. Die Probe läuft neu in einer frischen Suite, mit denselben Teil-1-Regeln wie
am 27.12.: 6 Instanzen, Kappen 2×/3×, 8 Orakel-Prozesse, Paper-Regel und Orakel-Wechsel.

1. Suite anlegen (aus `BDD3\CFLS`):
   ```powershell
   & $G -m cfls.paket_c anlegen --paket-b ergebnisse\20261223-002712_paket_b_s2 --label teil1_skalenfrei
   ```
   Das Programm gibt den Suite-Ordner aus, im Folgenden `<suite>`.
2. Start in einem eigenen Fenster **ohne Lerndaten** (`--parallel 0`). Die Lernpfade nutzen noch die alte Suche, über
   sie entscheidet der Nutzer später:
   ```powershell
   cmd /c "$G -m cfls.paket_c teil1 <suite> --parallel 0 > <suite>\konsole_teil1.log 2>&1"
   ```
3. Nach der Zeile `URTEIL TEIL1 …` diese kleinen Dateien committen und pushen: `teil1.json`, `potenzial.json`,
   `potenzial_orakel.json`, `eingaben.json`, je Auftrag `auftrag.json`, `ergebnis.json`, `wurzel.json`, `orakel.json`,
   `wechsel.json`, `stand_*.json` und das Konsolenprotokoll. Nicht dabei sind `cuts.npz` und `orakel_cache.jsonl`.
   Nachricht `CFL-S Teil 1 skalenfrei: <URTEIL-Zeile>`.
4. Sobald alle Wurzeln fertig sind, schreibt `teil1` die Datei `wurzeln.json` mit der Zeile `ZWISCHENBERICHT WURZELN`.
   Dann diese Datei vorab pushen und dem Nutzer die Wurzellücken melden, genau wie am 28.12. bei SNIP.

**Lesart** wie in `AUFTRAG_TEIL1_ALLE.md`: Liegt der Orakel-Faktor unter beiden Regeln über 0,90, hat Bauform C auf
CFL-S kein Potenzial. Liegt er darunter, ist das Potenzial offen. Zum Vergleich mit der Mac-Diagnose (cap104-b3):
Lbb erreichte 0,14 % Wurzellücke, RLS\* 0,02 %, das alte Orakel σ 0,1 0,71 %.

## Block 3: Wurzel-Diagnose SNIP g204_30 (etwa 0,5–3,5 h)

Zweck: Die Teil-1-Daten von SNIP zeigen, dass NLrb an der Wurzel schnell startet, dann aber von RLS\* überholt wird.
Die Wirtszeit je NLrb-Iteration steigt von etwa 20 auf 50 s, bei gleich vielen Cuts. Wofür diese Zeit draufgeht
(Szenario-MILPs der zentrierten Suche, Master, Benders), speichert Teil 1 nicht. Die Diagnose rechnet die Wurzel beider
Arme von g204_30 noch einmal, mit derselben Konfiguration und Grenze, diesmal mit Zeitprotokoll.

1. Start aus `BDD3\SSLP` in einem eigenen Fenster (den Ordner `BDD3\WURZEL_DIAGNOSE` vorher anlegen):
   ```powershell
   cmd /c "$G -m netz_sslp.wurzel_diagnose alle snip ..\SNIP\ergebnisse\20261227-100402_paket_c\S3_E g204_30 > ..\WURZEL_DIAGNOSE\konsole_snip.log 2>&1"
   ```
   - Beide Arme laufen parallel: RLS\* mit Paper-Regel, Orakel-Arm mit Grenze 1580 s Wirtszeit, 12 Orakel-Prozesse.
   - Der Orakel-Arm kopiert `orakel_cache.jsonl` des alten Auftrags (`S3_E\g204_30__orakel`), falls vorhanden, und
     verändert das Original nicht. Solange der Pfad gleich bleibt, antwortet der Cache und der Lauf dauert etwa
     30–45 min. Ohne Cache oder bei abweichendem Pfad rechnet das Orakel neu, dann bis etwa 3,5 h.
   - Ergebnis in `BDD3\WURZEL_DIAGNOSE\<zeit>_snip_g204_30\`: je Arm `diagnose.json`, beim Orakel-Arm zusätzlich
     `verlauf.jsonl` und `reihung.jsonl`; dazu `bericht.json`, `BERICHT.md` und die Zeile `URTEIL WURZEL-DIAGNOSE …`.
2. Den Ergebnisordner ohne `orakel_cache.jsonl` committen und pushen, dazu `konsole_snip.log`. Nachricht
   `Wurzel-Diagnose SNIP g204_30: <URTEIL-Zeile>`. `reihung.jsonl` nur mitnehmen, wenn sie unter 50 MB liegt, sonst
   nur ihre Größe melden.

## Bericht und Halt

Dem Nutzer nach jedem Block berichten:
- **Block 1:** die Tabelle aus `BERICHT.md`, je Problem die häufigsten Abbruchgründe und den Median von π0.
- **Block 2:** die URTEIL-Zeile, die Tabelle je Instanz wie am 28.12. (Paper und Orakel-Wechsel, Wurzellücke,
  Wandzeit, Orakelzeit) und Auffälligkeiten.
- **Block 3:** `BERICHT.md` (Zeitanteile je Viertel, s je Szenario-MILP, MILPs je Szenario) und die Cache-Zahlen
  (Treffer, Abweichungen, neu).

Dann **Halt**. Keine Änderung am Orakel oder an NLrb auf der WS08, kein Teil 2, keine Lerndaten.
