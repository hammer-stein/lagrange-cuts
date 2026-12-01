# Baselines Szenarienmittel-Cuts: Auswertung (01.12.2026)

Läufe `20261201-133707_baseline_A` und `20261201-155653_baseline_B` (WS08, Gurobi 10.0.3, je Instanz alle drei Arme
gleichzeitig). Vollständiger Bericht: `laeufe/ERGEBNIS_20261201-133707_baseline_A+20261201-155653_baseline_B.md`.
Namen: RLS = Arm `cl`, Lbb = Arm `lg`, Lbb + λ̄ = Arm `lg_mittel`.

## Vorab-Regeln

| Regel | Ergebnis |
|---|---|
| R0: Lbb schneller als RLS | **bestätigt.** SGM bis 1 %: 1.404 gegen 2.017 s (−30 %); auf allen 10 Instanzen, auf denen beide 1 % erreichen, ist Lbb schneller; MILPs bis 1 % im Median 4.912 gegen 8.657 |
| R1: Lbb + λ̄ nicht schlechter als Lbb | **nicht erfüllt.** SGM 2.681 gegen 1.404 s (Verhältnis 1,91, Grenze 1,10); 11 von 16 Instanzen über 1,25; 1 % erreicht 5/16 gegen 11/16; mittlere Endlücke 1,86 gegen 0,79 % |

Der Abstand liegt weit außerhalb des Zeitrauschens auf der WS08 (bis ±13 % von Tag zu Tag).

## Ursache: Kosten der λ̄-Phase

- 84 % der MILP-Zeit von Lbb + λ̄ stecken in der λ̄-Phase (47.480 von 56.238 s); je Iteration ein MILP für jedes
  unbearbeitete Szenario (48 bzw. 190) gegen etwa 9 bzw. 45 MILPs der eigentlichen Separation.
- Nur 30 % der λ̄-Cuts sind verletzt (|S| = 50 mit Batch 2: 10–12 %; |S| = 200 mit Batch 10: 24–53 %); L&G
  berichten 70 %. Der Mittelwert über nur 2 bzw. 10 frisch gelöste Szenarien ist schwach, mit größerem Batch besser.
- Ein λ̄-MILP ist meist teurer als ein MILP der Separation (|S| = 200: 0,29–0,44 s gegen 0,19–0,30 s).

## Offline-Befunde für die Modifikationen (aus `mittel.jsonl`)

- **Vorhersage aus dem inneren Modell** (obere Schranke der Verletzung): bei 69 % der λ̄-MILPs ≤ 0, und keiner
  davon war doch verletzt. **Sichere Regel (M3) spart also 69 % der λ̄-MILPs und 70 % ihrer Zeit ohne Verlust.**
- In 74 % der Fälle ist die Vorhersage schon exakt die echte Verletzung: Das innere Modell enthält den Optimalpunkt
  des MILP bereits, das MILP liefert nur noch die gültige Schranke (Hinweis für M1).
- Innerhalb einer Iteration ordnet die Vorhersage die Szenarien mit positiver Vorhersage gut (Spearman im Median
  0,93–0,95). Top-k über alle unbearbeiteten Szenarien fängt aber nur etwa k der eingefügten Verletzung, weil die
  Verletzung in wenigen Iterationen mit fast durchweg verletzten Cuts konzentriert und dort gleich verteilt ist.
- **Grobe Gegenrechnung der sicheren Regel** (nur die 5 Instanzen, auf denen Lbb + λ̄ 1 % erreicht; Bahn als
  unverändert angenommen, also nur ein Anhaltspunkt):

  | Instanz | Lbb + λ̄ bis 1 % | ohne auslassbare λ̄-MILPs | Lbb |
  |---|--:|--:|--:|
  | sslp1_20_100_50 | 378 s / 2.178 MILPs | ~231 s / ~1.327 | 150 s / 1.117 |
  | sslp3_40_50_50 | 1.065 s / 2.956 | ~482 s / ~1.427 | 294 s / 1.297 |
  | sslp1_20_100_200 | 1.850 s / 7.070 | ~1.135 s / ~4.756 | 727 s / 4.912 |
  | sslp2_20_100_200 | 2.835 s / 9.949 | ~1.211 s / ~4.464 | 908 s / 3.917 |
  | sslp3_50_40_200 | 2.514 s / 9.011 | ~1.235 s / ~4.507 | 879 s / 4.217 |

  Die MILP-Zahl käme etwa auf Lbb-Niveau, die Zeit bliebe 1,3–1,6× darüber (teurere λ̄-MILPs).

## Folgerung für Schritt 3 (M1–M4)

Die sichere Regel ist verlustfrei und gehört in jede weitere λ̄-Variante. Allein reicht sie nach der Gegenrechnung
vermutlich nicht; die Kandidaten zusätzlich sind M1 (kürzeres MILP-Limit, weil das MILP meist nur noch die Schranke
beweist) und M4 (größerer Batch, bessere λ̄).
