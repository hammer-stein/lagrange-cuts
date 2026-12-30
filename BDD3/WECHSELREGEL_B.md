# Wechselregel B: B&C-Proben

Festgelegt am 31.12.2026, **bevor** ein Ergebnis aus S3 oder dem Hauptlauf von CFL-S Teil 2 vorlag. Nutzerentscheid vom
31.12.2026 („Ja wir wählen B“). Umsetzung: `SSLP/netz_sslp/proben.py`. Danach wird die Regel nicht mehr geändert; eine
Änderung wäre eine neue Regel mit neuem Namen und eigenem Datum.

## Die Regel

Gilt für NLrb und RLS\* gleich, auf jedem Problem gleich.

1. **Mögliche Stände:** die LP-Wurzel (vor dem ersten Lagrange-Cut) und jedes Phasenende (Phase = |S| bearbeitete
   Szenarien, bei RLS eine Runde).
2. **Erste Probe** an der LP-Wurzel. **Jede weitere Probe** am ersten Stand, dessen Wurzelzeit mindestens das
   **Doppelte** der Wurzelzeit der letzten Probe ist.
3. **Eine Probe** ist B&C auf dem Master dieses Stands mit dem Budget **½ × Wurzelzeit** an diesem Stand. Das B&C-Ziel
   ist das des Problems (CFL-S, FMCND 1 %; SSLP, SNIP, SMRCSP 0,01 %).
4. **Löst die Probe die Instanz, ist der Lauf fertig.** Sonst wird ihr Baum verworfen und die Wurzel läuft unverändert
   weiter; aus der Probe geht nichts in die Wurzel ein, auch keine obere Schranke.
5. **Endgültiger Wechsel** am Stand der Paper-Regel (erste Phase p ≥ 5 mit LB_p − LB_{p−5} < 1 % von LB_p − LB_0; greift
   sie nie, das Ende der Wurzel). Dort gibt es keine Probe, sondern B&C bis zur Zeitgrenze.
6. **Uhr:** Wurzelzeit + Zeit aller gescheiterten Proben + letztes B&C. „Wurzelzeit“ in 2 und 3 zählt die Proben nicht
   mit. Eine gescheiterte Probe kostet ihr Budget (mindestens; überzieht sie, ihre gemessene Zeit). Die Zeitgrenze des
   Auftrags gilt für die ganze Uhr; wer sie erreicht, ist nicht gelöst und zählt mit der Grenze.

Zwei Zahlen: Budget ½, Verdopplung 2. Kein Wert wird je Problem, Verfahren oder Instanz angepasst.

Die Wurzel endet damit nicht bei 1 % Lücke. Auf CFL-S und FMCND kann eine Probe einen Lauf aber kurz nach 1 % beenden,
weil B&C die Instanz dort bis zum Ziel gelöst hat. Das wurde dem Nutzer vor dem Entscheid gesagt.

## Was berichtet wird

Maß wie bisher: SGM (Shift 10 s), Siege, exakter Vorzeichentest aus `paket_c.vergleich`.

| Wechselmethode | Vergleich |
|---|---|
| Paper-Regel | NLrb / RLS\*, beide am Paper-Stand |
| Orakel-Wechsel | NLrb / RLS\*, je Instanz der beste Stand |
| **Regel B, Bezug 1** | NLrb mit B / RLS\* mit B |
| **Regel B, Bezug 2** | NLrb mit B / RLS\* mit seiner veröffentlichten Regel |

Beide Bezüge werden immer genannt. Bezug 2 ist nötig, weil RLS\* im Nachspielen auf SSLP mit B langsamer war als mit
seiner eigenen Regel. BDD3 behält seinen eigenen Ablauf.

## Woher die Regel kommt

Ausgewählt durch Nachspielen auf 53 vorhandenen Instanzen (Teil 1 der vier Probleme, SSLP-Schlusslauf, SSLP |S| = 200).
NLrb / RLS\*, beide mit derselben Regel:

| | SSLP 50 | SSLP 200 | CFL-S | FMCND | SMRCSP | SNIP |
|---|--:|--:|--:|--:|--:|--:|
| Instanzen | 23 | 11 | 6 | 6 | 4 | 3 |
| Paper-Regel | 0,77 | 0,67 | 1,00 | 1,99 | 0,95 | 1,57 |
| Fenster 1 Phase, 1 % | 0,63 | 0,58 | 0,85 | 0,58 | 0,58 | 1,89 |
| **Regel B** | 0,66 | 0,57 | 0,45 | 0,43 | 0,65 | 0,86 |
| Orakel-Wechsel | 0,68 | 0,60 | 0,36 | 0,42 | 0,67 | 1,18 |

Regel B gegen RLS\* mit der veröffentlichten Regel: 0,72 / 0,68 / 0,35 / 0,25 / 0,73 / 0,16.

**Grenzen:**
- Regel und Zahlen stammen von denselben Instanzen. Die sechs CFL-S-Instanzen des Nachspielens (`cap101`, `104`, `111`,
  `121`, `122`, `123`, jeweils `-b3`) gehören zu E. **S3 ist deshalb keine unabhängige Prüfung, der Hauptlauf schon.**
- Außer auf SSLP stand hinter NLrb das Orakel (σ 0,1), nicht das Netz.
- Instanzen, die ein Verfahren auch im Orakel-Wechsel nicht löst, fehlen.
- Abgebrochene B&C-Läufe wurden teils geschätzt (rund 7 % der Proben nach der LP-Wurzel; LP-Proben auf SSLP als
  gescheitert gezählt).
- Eine Zeitgrenze war im Nachspielen nicht gesetzt; Punkt 6 ergänzt sie.
- Verglichen wurden Budgets ¼, ½, 1 und Abstände 1,5, 2 (dazu 3 bei der Prüfung der Auswahl). Auf SNIP schwankt der
  Faktor je nach Variante zwischen 0,86 und 2,56 und ist nicht belastbar.
