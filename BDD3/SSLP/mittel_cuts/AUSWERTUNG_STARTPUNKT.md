# Folgelauf Startpunkt der λ̄-MILPs: Auswertung (02.12.2026)

Läufe `20261202-103039_start_1` und `…113123_start_2` (WS08, 16 Instanzen × 4 Arme, je Instanz alle Arme
gleichzeitig, alle Rückgaben 0). Vollständiger Bericht:
`laeufe/ERGEBNIS_20261202-103039_start_1+20261202-113123_start_2.md`. Protokoll: `PROTOKOLL.md`, Abschnitt
„Folgelauf: Startpunkt der λ̄-MILPs“.

## Ergebnis

| Arm | SGM-Verhältnis zu `lg` | Instanzen > 1,25 | 1 % erreicht (`lg` 11/16) | mittlere Endlücke (`lg` 0,79 %) | s je Separations-MILP (`lg` 0,228) | s je λ̄-MILP |
|---|--:|--:|--:|--:|--:|--:|
| `lg_sicher` (S0) | **1,387** | 10 | 9/16 | 1,01 % | 0,253 | 0,299 |
| `lg_sicher_g` (S1) | 1,393 | 11 | 9/16 | 1,00 % | 0,250 | 0,295 |
| `lg_sicher_gs` (S2) | 1,437 | 11 | 9/16 | 1,00 % | 0,251 | 0,293 |

**Der Warmstart-Verdacht ist nach der Vorab-Regel nicht bestätigt.** S1 verringert den Abstand der Separations-MILPs
zu `lg` nur von 0,025 auf 0,022 s (gefordert: mindestens halbiert). S2 macht die λ̄-MILPs nicht billiger (0,293
gegen 0,295 s), obwohl der Startpunkt p* in allen 46.594 Fällen gefunden wurde. Kein Arm erfüllt R1. Grundlage für
alles Weitere bleibt nach Protokoll S0 (kleinstes SGM-Verhältnis; zugleich das einfachste). `lg_sicher`
reproduziert Schritt 3 (1,387 gegen 1,354 dort).

## Befunde

1. **Der Mehrpreis der Separations-MILPs ist ein Mischungseffekt, kein Warmstart-Effekt** (nachträgliche Analyse,
   nicht vorab festgelegt). MILPs am Anfang des Laufs (Lücke > 10 %) kosten 0,11–0,16 s, später 0,24–0,35 s. Die
   λ̄-Arme verbringen nur 15–17 % ihrer Separations-MILPs bei Lücke > 5 %, `lg` 34 %: Die λ̄-Cuts schließen die
   frühe Lücke, und es bleiben die teureren späten MILPs. Gewichtet man die Kosten je Lückenband wie bei `lg`, kostet
   ein Separations-MILP bei `lg` 0,228 s, S0 0,235 s, S1 0,229 s und S2 0,233 s. Ein Warmstart-Effekt ist also da,
   aber klein (etwa 3 % der Separationskosten).
2. **Der Rückstand liegt im Preis der λ̄-MILPs selbst.** Auf den 9 Instanzen, auf denen alle Arme 1 % erreichen,
   ersetzt S0 die Separations-MILPs von `lg` fast eins zu eins durch λ̄-MILPs: 0,44× Separations-MILPs, dazu
   λ̄-MILPs im Umfang von 0,52× der MILPs von `lg`, zusammen 0,96×. Die λ̄-MILPs kosten bis dahin aber 0,94× der
   gesamten MILP-Zeit von `lg`, je Stück also etwa das 1,8-Fache eines mittleren MILP von `lg`. Ergebnis: MILP-Zeit
   bis 1 % 1,47×, Zeit 1,45×. Die übrigen Zeitposten (Master, Benders, Cut-LP, Vorhersage) sind klein (Rest ≈ 1 %).
3. **Der MIP-Start nützt nichts, weil die Zeit im Beweis der Schranke steckt.** Echte gleich vorhergesagte Verletzung
   (Median 1,00): Das innere Modell kennt die optimale Lösung meist schon, das MILP muss nur noch die Schranke
   beweisen. Das passt zu Schritt 3, Befund 2 (M1): Wer den Beweis abbricht, verliert den Cut.
4. **Ausreißer S2 auf `sslp3_40_50_50`:** Lauf bis zum Zeitlimit (557 Iterationen, Endlücke 0,10 % statt 0,00 %),
   die Schranke stockt ab etwa 900 s, je Iteration ein kleiner direkter Cut; einzelne Auswahl-MIPs dauern Minuten
   (Auswahl-MIP-Zeit der |S| = 50-Gruppe 2.533 s statt etwa 400 s). Pfadeffekt, nicht durch den Startpunkt
   erklärbar; ändert die Entscheidung nicht.

## Folgerung

- Getrennte Modelle (S1) und MIP-Start (S2) werden nicht übernommen; der Code bleibt mit `mittel_modell =
  "gemeinsam"` als Standard.
- Weil S0 Grundlage bleibt, gelten die Ergebnisse von Schritt 3 für M1–M4 unverändert. Offen sind nur die Kontrolle
  Lbb mit β = 10 / 20 % ohne λ̄ (Zuordnung von M4) und die Kombination M3 + M4.
- Der Hebel liegt bei der Zahl und dem Preis der λ̄-MILPs: Ein λ̄-Cut bringt etwa so viel wie ein direkter Cut,
  kostet aber fast das Doppelte. Weniger, besser gewählte λ̄-MILPs (M3: 0,84× MILPs bis 1 %) oder bessere Steigungen
  (Orakel λ*, Schritt 4) setzen dort an.
