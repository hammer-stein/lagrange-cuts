# Schritt 3 Szenarienmittel-Cuts: Auswertung der Modifikationen (02.12.2026)

Läufe `20261201-175625_modif_1`, `…185636_modif_2`, `…195646_modif_3` (WS08, 16 Instanzen × 8 Arme, je Instanz alle
Arme gleichzeitig). Vollständiger Bericht: `laeufe/ERGEBNIS_20261201-175625_modif_1+…_modif_3.md`.
Namen: Lbb = `lg`; alle anderen Arme sind Lbb + λ̄-Cuts mit sicherer Regel und je einer Modifikation.

## Vorab-Regel R1 (gegen Lbb im selben Lauf)

| Arm | SGM-Verhältnis | Instanzen > 1,25 | 1 % erreicht (Lbb 11/16) | mittlere Endlücke (Lbb 0,79 %) |
|---|--:|--:|--:|--:|
| `lg_sicher` | 1,354 | 11 | 9/16 | 1,03 % |
| M1 `_t0.1` / `_t0.2` | 1,394 / 1,475 | 11 / 11 | 9/16 | 0,99 / 1,05 % |
| M4 `_b0.1` / `_b0.2` | 1,157 / **1,133** | 11 / 7 | 11 / **12**/16 | 0,89 / **0,73 %** |
| M2 `_z0.5` | 1,216 | 4 | 10/16 | 0,98 % |
| M3 `_v0.5` | 1,146 | **1** | 10/16 | 0,96 % |

**Kein Arm erfüllt R1.** Sieger nach Protokoll (kleinstes SGM-Verhältnis): `lg_sicher_b0.2`, knapp vor `_v0.5`.

## Befunde

1. **Die sichere Regel wirkt stärker als offline geschätzt.** 91 % der λ̄-Kandidaten fallen ohne MILP weg
   (447.712 von 493.217), 96 % der verbleibenden λ̄-Cuts sind verletzt (Baselines: 30 %). Der Anteil der λ̄-Phase an
   der MILP-Zeit sinkt von 84 % auf 41 %. SGM-Verhältnis zu Lbb 1,35 statt 1,91 (anderer Lauf, gleicher Bezug).
2. **M1 schadet.** Mit 0,1 bzw. 0,2 s liegt die ObjBound meist unter der Vorhersage (Median echt/vorhergesagt −0,94
   bzw. −0,08), nur 28 bzw. 47 % der λ̄-Cuts sind verletzt. Die Zeit eines λ̄-MILP geht in den Beweis der Schranke;
   wer ihn abbricht, verliert den Cut. Die Mac-Kalibrierung ließ sich nicht übertragen. M1 scheidet aus.
3. **M3 (Top-50 % nach Vorhersage) ist pro MILP besser als Lbb.** Auf allen 10 Instanzen, auf denen beide 1 %
   erreichen, braucht `_v0.5` weniger MILPs als Lbb (geometrisches Mittel 0,84×), ist aber 1,10× langsamer. Zufall
   (M2) liegt dazwischen (MILPs 0,94×, Zeit 1,20×): Die Auswahl nach Vorhersage trägt.
4. **Der Rückstand liegt in den Kosten je MILP, nicht in der Zahl.** Ein λ̄-MILP kostet 0,39 s, und auch die übrigen
   MILPs der λ̄-Arme sind teurer als bei Lbb (0,31 gegen 0,28 s). Vermutete Ursache: λ̄-MILPs und Separation teilen
   sich das Szenario-Modell, also auch dessen Warmstart; nach einem λ̄-MILP startet die Separation von einer fremden
   Lösung. Hätten die MILPs die Kosten von Lbb, läge `_v0.5` bei etwa 0,84× Lbb, also klar vorn. Ungeprüft.
5. **M4 ist nicht sauber zuzuordnen.** `_b0.2` erreicht am häufigsten 1 % (12/16) und die kleinste Endlücke
   (0,73 %), braucht aber mehr MILPs als Lbb (1,17×) bei 1,27× Zeit. Die Batchgröße ändert auch die eigentliche
   Separation; ein Lbb mit β = 20 % ohne λ̄ fehlt als Kontrolle. Der Gewinn kann also vom größeren Batch allein kommen.
6. **λ̄-Cuts können die Endschranke verschlechtern.** Auf einigen Instanzen endet Lbb + λ̄ früher („kein_cut“) bei
   größerer Lücke: sslp1_50_40_50 1,73 statt 1,08 %, sslp1_50_40_200 1,94 statt 1,11 %, sslp2_30_70_50 bis 1,22 statt
   0,90 %. Vermutung: Die Endschranke der eingeschränkten Separation hängt vom Pfad ab (welche Benders-Steigungen in den
   Spann kommen), und die λ̄-Cuts ändern den Pfad. Bei `_v0.5` kostet genau das R1 (sslp2_30_70_50).

## Folgerung

- Die Mittelsteigung trägt Information: Mit sicherer Regel und Top-50 % braucht Lbb + λ̄ weniger MILPs als Lbb.
  Es scheitert an den Kosten je MILP und an der früheren Konvergenz auf einzelnen Instanzen.
- Nächste Hebel: (a) eigenes Gurobi-Modell für die λ̄-MILPs, damit der Warmstart der Separation erhalten bleibt, ggf.
  mit MIP-Start aus dem inneren Modell (die Vorhersage ist in 74 % der Fälle exakt); (b) Kontrolle Lbb mit β = 10 /
  20 % ohne λ̄; (c) Kombination M3 + M4.
- Für Schritt 4 (Orakel) ist der protokollgemäße Sieger `_b0.2` wegen Befund 5 fraglich; `_v0.5` ist gleichauf und
  sauber zuzuordnen. Entscheidung beim Nutzer.
