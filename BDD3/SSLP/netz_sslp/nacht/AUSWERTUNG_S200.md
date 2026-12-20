# Auswertung |S|=200-Lauf U-B, Blöcke 2 und 3 (Mac, 19./20.12.2026)

Grundlage:
- WS08-Lauf `gesamtzeit/laeufe/20261218-163912_s200_ub`, 18.12. 16:39–19:02, Commit dbb9d0f; Stand in
  `nacht/STAND_S200.md`.
- Konzept `netz_sslp/KONZEPT_S200_UB.md`.
- Zahlen aus `netz_sslp.s200_ub bericht` (auf dem Mac gerechnet, ohne Orakel) und eigener Nachrechnung aus den
  `bnc.jsonl`.
- Orakel (Block 3) in Abschnitt 5, nachgetragen am 20.12.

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
- **Folge für das Orakel (Block 3):** Ursprünglich hätte das Orakel nur Kandidaten bis zum Paper-Stand gehabt. Auf
  Nutzerentscheid vom 19.12. läuft der Wirt im Orakel nun nach der Regel weiter, solange ein späterer Stand noch
  gewinnen kann (`--nachlauf`). Das Ergebnis steht in Abschnitt 5.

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

## 5. Orakel mit Wirts-Nachlauf (Block 3, Saat 1, nachgetragen 20.12.)

Grundlage:
- WS08-Lauf `gesamtzeit/laeufe/20261219-211952_s200_orakel`, 19.12. 21:19 – 20.12. 08:20, Bericht
  `nacht/BERICHT_S200.md`.
- Nachgerechnet auf dem Mac aus `orakel_staende.ergebnisse`; die SGM-Verhältnisse stimmen mit dem WS08-Bericht überein.
- Prüfungen bestanden:
  - 944/944 Rückgaben 0, darunter 48 Nachläufe.
  - `nachlauf_gleich` 47/48. Abweichend ist RLS auf sslp2_50_40 (Abschnitt 5.4).

### 5.1 Ergebnis

Nachmessung des Orakel-Stands; nicht gelöst = 10.800 s. p wie im WS08-Bericht (exakter Wilcoxon, zweiseitig).

| | Orakel (s) | Orakel / Paper | / RLS | schneller | p | / Lbb | schneller | p |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| A1 | 1.654 | 0,710 | 0,739 | 10/12 | 0,176 | **0,671** | 10/12 | **0,002** |
| C1 | 1.557 | 0,698 | **0,696** | 10/12 | **0,042** | **0,632** | 10/12 | **0,002** |
| RLS | 2.241 | 0,745 | – | | | 0,908 | | |
| Lbb | 2.470 | 0,824 | 1,101 | | | – | | |

- **Unter dem Orakel ist U-B gegen Lbb klar und signifikant schneller** (0,63–0,67, 10/12). Gegen RLS ist C1
  signifikant schneller (0,696), A1 nicht (0,739, p 0,18).
- **Lbb gewinnt durch den besten Wechselzeitpunkt am wenigsten** (Orakel / Paper 0,824, die anderen 0,70–0,75). Unter
  dem Orakel ist Lbb sogar langsamer als RLS (1,10).
- **Ohne sslp1/2_40_50** (10 Instanzen): U-B / RLS 0,58 (10/10), U-B / Lbb 0,64 (9/10), jeweils p ≤ 0,004.

### 5.2 Hat der Nachlauf geholfen?

Lage des Orakel-Stands zum Paper-Stand, 48 Paare:

| | vor dem Paper-Stand | am Paper-Stand | danach | kein Stand gelöst |
|---|--:|--:|--:|--:|
| A1 | 8 | 2 | **1** | 1 |
| C1 | 8 | 3 | 0 | 1 |
| RLS | 9 | 3 | 0 | 0 |
| Lbb | 6 | 3 | 0 | 3 |

- **Nur einmal lag der beste Stand hinter dem Paper-Stand:** A1 auf sslp1_40_50.
  - Der Paper-Stand war ungelöst; der Wirt lief bis 7.200 s.
  - Phase 71 löste mit 7.958 s Gesamtzeit; ohne Nachlauf wären es 10.800 s gewesen.
- **C1 auf sslp1_40_50** ist schon am Paper-Stand gelöst (3.770 s nach Nachmessung), online war das nicht gelungen.
  Das liegt an der geringeren Last im Orakel-Lauf (Abschnitt 5.3), nicht am Nachlauf.
- **Nicht zu retten waren:**
  - U-B auf sslp2_40_50: Nachlauf bis 7.200 s mit 53 bzw. 59 Ständen, keiner im B&C-Limit lösbar.
  - Lbb auf sslp1_40_50, sslp2_40_50 und sslp2_30_70: Der Wirt endete von selbst kurz nach dem Paper-Stand
    („kein_cut“ nach 2.340–3.076 s) bei 1,5–3 % Lücke. Einen späteren Stand gibt es dort nicht; die Wurzelschranke von
    Lbb bleibt einfach stehen.
  - RLS löst alle 12; auf sslp2_40_50 braucht es 4.576 s.
- **Im Normalfall liegt das Optimum vor dem Paper-Stand.** Die Paper-Regel wechselt also eher zu spät als zu früh.
  Das deckt sich mit |S| = 50.

### 5.3 Last: Online-Lauf langsamer als Orakel-Lauf

Anders als im Bauform-Lauf war diesmal der Orakel-Lauf der schnellere. Im Online-Lauf liefen 96 Wirte über einen Pool
von 60, im Nachlauf nur 48.

| | Wirt bis Paper-Stand, Orakel / online (Median) | B&C am Paper-Stand, Orakel / online (Median) |
|---|--:|--:|
| A1 | 0,74 | 0,72 |
| C1 | 0,72 | 0,74 |
| RLS | 0,62 | 0,81 |
| Lbb | 0,66 | 0,69 |

- Die Wirte von RLS und Lbb gewinnen bei geringerer Last mehr als U-B.
- Deshalb fällt die Paper-Regel im Orakel-Lauf für U-B etwas schwächer aus als online:

  | Paper-Regel | C1 / RLS | A1 / RLS | C1 / Lbb | A1 / Lbb |
  |---|--:|--:|--:|--:|
  | online, Saat 1 | 0,725 | 0,699 | 0,817 | 0,787 |
  | im Orakel-Lauf | 0,743 | 0,776 | 0,746 | 0,779 |

- Die Größenordnung bleibt gleich. Der Vorsprung von U-B vor RLS ist unter der Paper-Regel aber nicht ganz unabhängig
  von der Rechnerlast (etwa 0,70–0,78).

### 5.4 Abweichung RLS sslp2_50_40

- Online lief der Wirt bis zum Wirtslimit von 7.200 s; das Frühabbruch-Kriterium griff nicht.
- Im Nachlauf griff es bei 5.566 s, also bei geringerer Last früher; der Wirt endete bei 6.113 s mit 8.449 statt 8.260
  Zeilen.
- Der Verlauf von RLS ist hier also nicht bitgleich. Die Ursache habe ich nicht geklärt; vermutlich hängt ein Teil
  des Verlaufs von der Uhr ab. Bei den übrigen 47 Paaren sind die Verläufe gleich.
- Der Paper-Stand wurde neu gelöst; die alte Messung liegt als `vor_bnc_8260.jsonl` daneben.

### 5.5 Gesamtbild |S| = 200

| Maß | C / RLS | C / Lbb | A / RLS | A / Lbb |
|---|--:|--:|--:|--:|
| Paper-Regel online, 3 Saaten (Hauptmaß) | 0,721 (p 0,064) | 0,811 (p 0,13) | 0,720 (p 0,034) | 0,810 (p 0,067) |
| Orakel, Saat 1 | 0,696 (p 0,042) | 0,632 (p 0,002) | 0,739 (p 0,18) | 0,671 (p 0,002) |

- U-B ist bei |S| = 200 mit jeder Regel 20–37 % schneller als beide Bezüge.
- Unsicher bleibt das Hauptmaß gegen Lbb. Es hängt an zwei Instanzen, auf denen beide bei der Paper-Regel nicht
  lösen, und an der Klasse 20_100, auf der Lbb vorn liegt.
- **A gegen C:** Gleichstand unter der Paper-Regel (1,001); unter dem Orakel ist C1 etwas schneller (1.557 gegen
  1.654 s, nur Saat 1). Bauform C bleibt.

## 6. Entscheid des Nutzers (20.12.)

**C1 ist das Netz von NLrb.**
- Gemeint ist das U-B-Modell Bauform C, Saat 1: `netz_sslp/nacht/20261217-182012_BF/online/UB_C1.npz`, Arm
  `reih_zent_b0.05_netz_UB_C1`.
- Es heißt ab jetzt einfach **NLrb**. Bezeichnungen wie „U-B“, „Bauform C“ oder „C1“ entfallen in Texten. Die Arm- und
  Dateinamen im Code bleiben unverändert.
