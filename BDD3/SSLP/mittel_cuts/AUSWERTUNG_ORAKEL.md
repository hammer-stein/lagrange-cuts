# Schritt 4 Orakel-PoC λ̄ gegen λ*: Auswertung (03.12.2026)

Läufe `20261203-094906_orakel_1`, `…112152_orakel_2`, `…122546_orakel_3`, `…134244_orakel_4` (WS08, 16 Instanzen ×
3 Arme, je Instanz alle Arme gleichzeitig, Pool 10, alle Rückgaben 0). Bericht:
`laeufe/ERGEBNIS_20261203-094906_orakel_1+20261203-112152_orakel_2+20261203-122546_orakel_3+20261203-134244_orakel_4.md`.
Protokoll: `PROTOKOLL.md`, Abschnitt „Schritt 4“.

Der Orakel-Arm rechnet λ* online im Lauf: je ausgewähltem Szenario eine Suche ab λ̄ bei angehaltener Uhr. Das
Cut-MILP bei λ* läuft auf der Uhr.

## Regel O1 (Orakel-Arm gegen λ̄-Arm gleicher Spezifikation)

| Kriterium | Wert | erfüllt |
|---|--:|---|
| SGM-Verhältnis ≤ 0,90 | **0,762** | ja |
| kein Einzelverhältnis > 1,25 | 2,42 (`sslp1_50_40_50`), 1,35 (`sslp1_50_40_200`) | **nein** |

**O1 ist nicht erfüllt.** Das SGM-Kriterium ist deutlich erfüllt: 12 Instanzen schneller, 2 langsamer, 2 ohne 1 % in
beiden Armen. Das Einzelkriterium scheitert an zwei Instanzen. Auf beiden erreicht der Orakel-Arm 1 % nicht, der
λ̄-Arm schon.

## Übersicht

| Arm | SGM bis 1 % | gegen `lg` | 1 % erreicht | mittlere Endlücke | MILPs bis 1 % (Median) | s je λ̄/λ*-MILP |
|---|--:|--:|--:|--:|--:|--:|
| `lg` | 1.440 s | 1,000 | 11/16 | 0,79 % | 4.912 | – |
| `lg_sicher_v0.5_b0.2` (λ̄) | 1.436 s | 0,998 | 14/16 | 0,70 % | 4.672 | 0,35 |
| `lg_sicher_v0.5_b0.2_o` (λ*) | 1.094 s | **0,760** | 12/16 | **0,55 %** | **2.814** | 0,93 |

Gegen `lg` erfüllt der Orakel-Arm R1 (schlechtestes Einzelverhältnis 1,00, Endlücken 0,63–1,00 × `lg`). Der λ̄-Arm
erfüllt R1 in diesem Lauf nicht: `sslp1_30_70_200` 1,31 und `sslp3_20_100_200` 1,27. Sein SGM-Verhältnis von 0,998
bestätigt den Kombinationslauf (1,000); der Erfolg dort bei R1 war also knapp.

## Befunde

1. **λ* bringt viel, wo es greift.** Bis 1 % braucht der Orakel-Arm im Median 40 % weniger MILPs als der λ̄-Arm.
   Er ist auf 12 von 14 vergleichbaren Instanzen schneller, oft um 30–50 % (z. B. `sslp2_30_70_200` 1.707 gegen
   3.509 s, `sslp2_50_40_200` 1.532 gegen 3.048 s). Die Lücke nach 1.800 s halbiert sich im Mittel (0,6 gegen 1,3 %).
2. **Ein λ*-Cut ist stärker, ein λ*-MILP aber teurer.** Echte gegen vorhergesagte Verletzung im Median 1,48
   (Kalibrierung 1,65). Ein MILP bei λ* kostet 0,93 s statt 0,35 s bei λ̄ (2,65×). Deshalb steigt der Anteil der
   λ-Phase an der MILP-Zeit von 13 auf 27 %, obwohl es nur 8.226 statt 14.668 solcher MILPs sind.
3. **Die beiden Verstöße sind ein früher Stillstand knapp über 1 %, nicht langsameres Vorankommen.** Auf
   `sslp1_50_40_50` und `sslp1_50_40_200` endet der Orakel-Arm mit „kein_cut“ nach 1.138 bzw. 1.877 s bei 1,08 bzw.
   1,09 %. Das ist fast dieselbe Schranke, an der auch `lg` stehen bleibt (1,08 bzw. 1,11 %, nach 2.954 bzw.
   3.368 s): Weder die eingeschränkte Separation noch die sichere Regel liefern dort noch einen Cut. Der λ̄-Arm kommt
   über diese Schranke hinaus (0,66 bzw. 0,83 % bei Zeitende). Seine letzten λ̄-Cuts liegen weit vorher (810 bzw.
   1.852 s); danach findet seine eingeschränkte Separation weiter direkte Cuts. Warum der Verlauf mit λ̄ dem
   Stillstand entgeht und der mit λ* nicht, ist nicht geklärt (Pfadeffekt, Vermutung: andere Basis der
   eingeschränkten Separation).
4. **Das Orakel kostet viel Rechenzeit, aber keine Wirtszeit.** 8.226 Suchen, 8.224 mit λ*, im Median 13,9 s und
   55 MILPs je Suche; zusammen 5,6 h angehaltene Uhr bei 13,9 h Wandzeit des Arms. Als Verfahren wäre das Orakel
   untauglich, als Obergrenze für ein Netz ist es gedacht.

## Folgerung

- Nach Protokoll ist O1 nicht erfüllt; Schritt 5 (Störungstest, Netz) ist damit nicht freigegeben.
- Inhaltlich zeigt der Lauf einen großen Spielraum für bessere Steigungen (SGM −24 % gegen λ̄, −40 % MILPs). Der
  Spielraum endet aber am Stillstand der eingeschränkten Separation knapp über 1 %, den `lg` ebenso hat und den der
  λ̄-Arm auf zwei Instanzen umgeht. Ein Netz, das λ* nachahmt, hätte denselben Stillstand.
- Wie es weitergeht, entscheidet der Nutzer: Regel so stehen lassen oder mit Begründung als Nachtrag anders werten.
  **Entscheidung des Nutzers (03.12.):** Das Ergebnis wird akzeptiert, O1 gilt als nicht erfüllt. Weiter geht es mit der
  Frage, ob das Orakel anders gebildet werden sollte.

## Nachtrag: Stillstandsprüfung (Mac, 03.12.2026)

**Frage:** Bleibt der Lauf mit „kein_cut“ knapp über 1 % stehen, weil es keine verletzten Lagrange-Cuts mehr gibt,
oder weil Auswahl und eingeschränkte Separation sie nicht finden?

**Vorüberlegung:** Der λ̄-Arm erreicht auf `sslp1_50_40_50` mit gültigen Lagrange-Cuts die Schranke −288,69. Die
Lagrange-Dualschranke liegt also mindestens dort. Gäbe es am Stillstandspunkt (−289,90) für kein Szenario einen
verletzten Lagrange-Cut im ganzen Raum, wäre −289,90 die Lagrange-Dualschranke. Das ist ein Widerspruch, also muss
es dort verletzte Cuts geben. Dazu kommt ein Detail im Code: Die λ̄-Phase und damit das Orakel laufen nur in
Iterationen, in denen der Batch-Durchlauf einen direkten Cut findet (`lg.py`, `if stopp and k.mittel and geloest`).
Im letzten Durchlauf vor „kein_cut“ wird das Orakel also nie gefragt.

**Aufbau** (`mittel_cuts/stillstand.py`):
1. Arm wie im Orakel-PoC bis zum Ende rechnen.
2. Am letzten Masterpunkt λ* für **alle** Szenarien suchen (Orakel wie in Schritt 4, ganzer Raum, Uhr steht).
3. Weiterlaufen nur mit λ*-Cuts: Cut-MILP bei λ*, Achsenabschnitt ObjBound, also gültig.

Läufe: `laeufe/20261203-*_rauch_stillstand`, `…174928_stillstand_lg`, `…174932_stillstand_o`, alle mit Gurobi 10.0.3.
Die beiden Läufe auf `sslp1_50_40_50` wurden nach Absprache vorzeitig beendet, nachdem die Frage beantwortet war.

| Instanz / Arm | Stillstand (Mac) | Runde | Szenarien mit verletztem λ*-Cut | Lücke vorher → nachher | MILPs je Suche (Median) |
|---|---|--:|--:|---|--:|
| `sslp1_20_100_50` / `lg` | 313 s, 0,26 % | 1 / 2 | 49/50, 50/50 | 0,26 → 0,05 → **0,0005 %** | 28 |
| `sslp1_50_40_50` / `lg` | 1.141 s, 1,62 % | 1–4 | 50, 50, 49, 50 von 50 | 1,62 → 0,35 → 0,25 → 0,11 → **0,03 %** | 50–70 |
| `sslp1_50_40_50` / Orakel-Arm | 845 s, 0,96 % | 1 | 50/50 | 0,96 → **0,11 %** | 57 |

Die Stillstände auf dem Mac liegen an anderen Stellen als auf der WS08 (dort `lg` 2.954 s, 1,08 %; Orakel-Arm 1.138 s,
1,08 %). Die Bahnen sind also rechnerabhängig, der Befund ist aber auf allen drei Stillständen derselbe.

**Befunde:**
1. **Der Stillstand liegt nicht an fehlenden Lagrange-Cuts.** Am Stillstand hat praktisch jedes Szenario einen
   verletzten Cut im ganzen Raum. Die eingeschränkte Separation (RstrMIP, Spann aus K = 10 Benders-Steigungen) findet
   ihn nicht. Das betrifft den Wirt `lg` genauso wie den Orakel-Arm.
2. **Die Lagrange-Schranke liegt praktisch bei z\*.** Mit λ* für alle Szenarien schließt sich die Lücke in wenigen
   Runden fast ganz (0,03 % nach 4 Runden, Schranke noch steigend). Auf der Wirtsuhr kostete das 270 s (MILPs bei λ*
   und Master). Die Suchen selbst liefen bei angehaltener Uhr: etwa 35 min Wandzeit mit 3 Prozessen.
3. **Die Endlücke von etwa 1 % ist also eine Grenze der eingeschränkten Separation, nicht des Verfahrens.** Genau
   dort setzt der Vorschlag aus dem ganzen Raum (λ* bzw. später λ_NN) an.

**Folgerung für die Bildung des Orakels:** Das Orakel sollte nicht nur die λ̄-Steigung der von λ̄ ausgewählten
Szenarien ersetzen. Es sollte auch dort greifen, wo der Wirt nichts mehr findet. Möglich wären:
- λ* für alle unbearbeiteten Kandidaten, Auswahl nach der echten Verletzung Δ(λ*);
- mindestens ein Rückfall auf λ* für alle Szenarien, bevor der Lauf mit „kein_cut“ endet.

Welche Form gewählt wird und wie sie auf der WS08 geprüft wird, ist noch zu entscheiden.
