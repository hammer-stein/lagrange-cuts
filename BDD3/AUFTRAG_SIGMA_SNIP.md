# Auftrag für Claude auf der WS08: σ-Test auf SNIP g204_30 (30.12.2026)

Geschrieben von Claude auf dem Mac des Nutzers. Der Nutzer hat den Test beschlossen. Dieser Auftrag geht den früheren
vor. Für „Nichts löschen“ und „Commit und Push“ gelten die bisherigen Aufträge weiter. Teil 2 startet nicht.

## Warum

Die Wurzel-Diagnose vom 29.12. (`WURZEL_DIAGNOSE\20261229-104424_snip_g204_30`, Orakel-Arm σ 0,1) zeigt:
- Das exakte λ\* bleibt über die ganze Wurzel verletzt (h\* im Median 0,048 → 0,008).
- Der gestörte Vorschlag λ′ hat dagegen je Viertel der Wurzel in 29 %, 58 %, 78 % und 88 % der Separationen keine
  Verletzung mehr. Die zentrierte Suche braucht dann im Median 3 statt 1 Schritt, die Cut-Quote fällt von 96 % auf
  64 %.
- RLS\* erreicht nach 938 s Wirtszeit (Aufbau + Schleife) LB 0,199353. NLrb mit σ 0,1 steht nach 1596 s erst bei
  0,198218.

Frage: Verliert NLrb auf SNIP, weil der Vorschlag zu ungenau ist (σ), oder liegt es am Verfahren selbst
(zentrierte Suche, Batch-Gerüst)? Dazu läuft derselbe Orakel-Arm mit σ = 0 (exaktes λ\*) und σ = 0,03.

## Vorher

1. `git pull --ff-only`.
2. Tests mit `GRB_LICENSE_FILE` in FMCND, SMRCSP, CFLS und SNIP: `$G -m pytest -q tests`. Schlägt einer fehl, nichts
   starten und berichten.

Hinweis zum neuen Stand: Die Lernpfade von CFL-S und FMCND nutzen jetzt dasselbe Orakel wie der Orakel-Arm
(`orakel_ersatz` im Auftrag des Lernpfads). Ein Teil 2 auf der alten FMCND-Suite würde deshalb anhalten, weil die
fertigen Lernpfade einen anderen Auftrag haben. Teil 2 startet hier ohnehin nicht.

## Lauf (etwa 3–4 h)

Start aus `BDD3\SSLP` in einem eigenen Fenster. `<zeit>` ist der Startzeitpunkt als `yyyyMMdd-HHmmss`:
```powershell
cmd /c "$G -m netz_sslp.wurzel_diagnose alle snip ..\SNIP\ergebnisse\20261227-100402_paket_c\S3_E g204_30 --arme orakel --sigma 0,0.03 --ziel ..\WURZEL_DIAGNOSE\<zeit>_sigma_snip_g204_30 > ..\WURZEL_DIAGNOSE\konsole_sigma.log 2>&1"
```
- Zwei Orakel-Arme laufen parallel, `orakel_s0` und `orakel_s0.03`, je 12 Orakel-Prozesse. Konfiguration und Grenze
  (1580 s Wirtszeit, Paper-Regel) sind wie in Teil 1, nur σ ist anders.
- Jeder Arm kopiert `orakel_cache.jsonl` des alten Auftrags. Weil σ den Pfad ab der ersten Iteration ändert,
  rechnet das Orakel fast alles neu. Daher die lange Wandzeit (Teil 1 mit σ 0,1: 3,5 h).

Danach den Vergleichsbericht mit den Armen vom 29.12. schreiben (aus `BDD3\SSLP`):
```powershell
& $G -m netz_sslp.wurzel_diagnose bericht ..\WURZEL_DIAGNOSE\<zeit>_sigma_snip_g204_30 --dazu ..\WURZEL_DIAGNOSE\20261229-104424_snip_g204_30
```
Das schreibt `BERICHT.md` und `bericht.json` nur in den neuen Ordner. Der Ordner vom 29.12. bleibt unverändert.

Den neuen Ordner ohne `orakel_cache.jsonl` committen und pushen, dazu `konsole_sigma.log`. `reihung.jsonl` nur
mitnehmen, wenn sie unter 50 MB liegt, sonst nur ihre Größe melden. Nachricht `σ-Test SNIP g204_30: <URTEIL-Zeile>`
(die Zeile aus dem zweiten Aufruf).

## Lesart (vorab festgelegt)

Maßstab ist die LB über der Wirtszeit (Tabelle „LB über der Wirtszeit“ in `BERICHT.md`). Bezug ist RLS\*: LB 0,199353
nach 938 s Wirtszeit (Aufbau + Schleife, wie in der Tabelle).
- **σ 0 erreicht 0,199353 vor 938 s:** Auf SNIP liegt der Verlust an der Genauigkeit des Vorschlags. Ein Netz müsste
  dann etwa so genau sein wie der beste σ-Wert, der RLS\* noch schlägt.
- **σ 0 erreicht 0,199353 nicht oder erst nach 938 s:** Der Verlust liegt am Verfahren (Kosten der zentrierten Suche,
  Batch-Gerüst), nicht am Vorschlag.
- σ 0,03 zeigt, wo zwischen σ 0 und σ 0,1 die Grenze liegt.
- Dazu je Arm: der Anteil der Vorschläge ohne Verletzung und die Schritte der zentrierten Suche je Viertel, MILPs je
  Szenario und s je MILP.

## Bericht und Halt

Dem Nutzer berichten:
- die LB-Tabelle aus `BERICHT.md` (alle vier Arme);
- je Orakel-Arm die Zeile „Zentrierte Suche je Viertel“, die Zeitanteile und die Cache-Zahlen;
- Wandzeit und Auffälligkeiten.

Dann **Halt**. Keine Änderung am Orakel oder an NLrb auf der WS08.
