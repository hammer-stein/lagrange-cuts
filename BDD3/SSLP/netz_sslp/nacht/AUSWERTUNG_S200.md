# Auswertung |S|=200-Lauf U-B, Block 2 (Mac, 19.12.2026)

Grundlage:
- WS08-Lauf `gesamtzeit/laeufe/20261218-163912_s200_ub`, 18.12. 16:39–19:02, Commit dbb9d0f; Stand in
  `nacht/STAND_S200.md`.
- Konzept `netz_sslp/KONZEPT_S200_UB.md`.
- Zahlen aus `netz_sslp.s200_ub bericht` (auf dem Mac gerechnet, ohne Orakel) und eigener Nachrechnung aus den
  `bnc.jsonl`.
- Das Orakel (Block 3) fehlt noch.

## 1. Ablauf und Prüfungen

- 96/96 Rückgaben 0, `cuts.npz` überall vorhanden.
- **Der Stopp am Paper-Stand hat gegriffen:**
  - Bei U-B und Lbb endete der Wirt 80-mal am Paper-Stand. 4-mal war er vorher von selbst fertig („kein_cut“).
  - Kein U-B- oder Lbb-Lauf stieß an das Wirtslimit.
  - RLS endete 11-mal an seinem Frühabbruch. Einmal (sslp2_50_40) griff das Wirtslimit von 7.200 s.
  - Mit dem alten Limit von 3.600 s wäre RLS auf den meisten Instanzen abgeschnitten worden.
- **Korrektur der WS08 in Block 1** (`orakel_staende --paper-zuerst`): Endet der Wirt vor der Regel, liegt der
  Paper-Stand mitten in einer Phase. Er wird dann als zusätzlicher Kandidat angehängt. Das ist sachlich richtig und
  ändert keine Regel; ich habe es geprüft.
- **13 zensierte Zeiten:** Hier war das B&C am Paper-Stand nach 3.600 s nicht fertig; gewertet mit 10.800 s
  (Abschnitt 3).

## 2. Paper-Regel (Hauptmaß)

SGM mit Shift 10 s, 12 Instanzen, „Mittel“ = je Instanz geometrisches Mittel der 3 Saaten, Wilcoxon zweiseitig.

| | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|
| A Saat 1 / 2 / 3 | 0,699 / 0,730 / 0,730 | 9 / 10 / 9 | 0,042 / 0,021 / 0,052 | 0,787 / 0,822 / 0,822 | 6 / 7 / 8 | 0,105 / 0,123 / 0,037 |
| **A Mittel** | **0,720** | 9/12 | **0,034** | **0,810** | 7/12 | 0,067 |
| C Saat 1 / 2 / 3 | 0,725 / 0,721 / 0,715 | 9 / 9 / 9 | 0,077 / 0,110 / 0,064 | 0,817 / 0,812 / 0,805 | 6 / 6 / 6 | 0,131 / 0,232 / 0,084 |
| **C Mittel** | **0,721** | 9/12 | 0,064 | **0,811** | 6/12 | 0,131 |

RLS 4.655 s, Lbb 4.134 s (Lbb / RLS 0,888); A 3.347 s, C 3.351 s.

- **Gegen RLS:** U-B ist etwa 28 % schneller, und zwar mit jeder Saat und mit beiden Bauformen.
  - Signifikant (p < 0,05) ist das bei A für 2 von 3 Saaten und im Mittel.
  - Bei C liegt p zwischen 0,06 und 0,11.
- **Gegen Lbb:** U-B ist etwa 19 % schneller, aber nicht signifikant (p 0,04–0,23, im Mittel 0,07 und 0,13). U-B ist
  nur auf 6–8 von 12 Instanzen schneller.
- **A gegen C:** C / A ist im Mittel 1,001 (je Saat 1,038 / 0,988 / 0,979). Die Attention bringt auch bei |S| = 200
  nichts, Bauform C bleibt.
- **Saaten:** Die Saaten liegen eng beieinander (A 3.251–3.396 s, C 3.324–3.375 s). Anders als bei |S| = 50
  widersprechen sie sich hier nicht.

## 3. Wo es hakt: die zwei schweren 40_50-Instanzen

Alle 13 zensierten Zeiten liegen auf **sslp1_40_50_200 und sslp2_40_50_200**. Betroffen sind U-B (11 von 12 Läufen)
und Lbb (beide). RLS ist es nicht.

| Instanz | Lücke am Paper-Stand (Wirtszeit) |
|---|---|
| sslp1_40_50 | RLS 1,11 % (6.737 s); Lbb 2,14 % (2.745 s); U-B 1,47–1,93 % (1.762–2.370 s) |
| sslp2_40_50 | RLS 2,09 % (5.501 s); Lbb 3,00 % (2.936 s); U-B 1,63–2,12 % (2.501–3.069 s) |

- Die Paper-Regel wechselt bei U-B und Lbb hier mit 1,5–3 % Lücke. Von dort schafft das B&C bei |S| = 200 die Lösung
  nicht in 3.600 s.
- RLS rechnet die Wurzel deutlich länger. Es löst diese Instanzen, braucht dafür aber 6.912 bzw. 7.102 s. Damit ist es
  hier der einzige Arm mit gelöster Zeit.
- **Einfluss der Zensierung:**

  | Wertung der zensierten Zeiten | C / RLS | p | C / Lbb | p |
  |---|--:|--:|--:|--:|
  | 10.800 s (vorab festgelegt, ungünstig für U-B) | 0,721 | 0,064 | 0,811 | 0,13 |
  | Untergrenze Wirtszeit + 3.600 s | 0,655 | 0,002 | 0,804 | 0,11 |
  | ohne die zwei Instanzen (10 Instanzen) | 0,619 | 0,006 | 0,778 | 0,13 |

  Für A sieht es gleich aus (0,664 / 0,632 gegen RLS, p ≤ 0,004).
- **Folge für das Orakel (Block 3):** Weil der Wirt jetzt am Paper-Stand endet, gibt es für das Orakel nur Kandidaten
  bis dorthin. Auf diesen zwei Instanzen hätte nur ein späterer Stand mit kleinerer Lücke helfen können. Dort werden
  U-B und Lbb also auch unter dem Orakel zensiert bleiben. Das folgt aus dem Entscheid „Läufe nur kürzer“ und ist für
  alle Arme gleich. Gegen RLS spricht es aber gegen U-B.

## 4. Einordnung

- **Gegen RLS** (Hauptbezug) ist der Gewinn bei |S| = 200 so groß wie bei |S| = 50 (0,72 gegen 0,76). Mit 12 Instanzen
  und den zwei Ausfällen ist er aber nur bei A klar signifikant.
- **Gegen Lbb** ist der Abstand mit 0,81 größer als bei |S| = 50 (0,89). Wegen der 12 Instanzen und einer klaren
  Klassenabhängigkeit ist er nicht signifikant:
  - Auf 20_100 ist Lbb auf allen drei Instanzen schneller (Lbb 2.368–2.623 s, U-B 2.625–3.222 s).
  - Auf 50_40 ist U-B auf allen drei Instanzen deutlich schneller.
- Zum Vergleich der alte Lauf vom 14.12.: Netz 2 / Lbb 0,737 unter KP 0,5 %. Das ist eine andere Wechselregel und
  nicht direkt vergleichbar.
- **Mögliche nächste Schritte:**
  - mehr |S|=200-Instanzen, für Signifikanz gegen Lbb;
  - ein höheres B&C-Limit nur für die zensierten Paare, um die echten Zeiten auf 40_50 zu kennen.

  Beides wäre neu zu entscheiden.
