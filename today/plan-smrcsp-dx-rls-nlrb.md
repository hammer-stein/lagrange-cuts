# SMRCSP: Laufplan Deng & Xie / RLS / NLrb (Stand 18.12.2026)

Auftrag des Nutzers (über die Nebenunterhaltung): „Deng & Xie, RLS und NLrb Lauf planen, dazu zunächst das Verfahren
von Deng & Xie genau untersuchen, um es originalgetreu nachzubauen, und prüfen, wie RLS und NLrb auf dieses neue
Problem angewendet werden, also ob alles gleich bleiben kann.“

Gehört zu `today/plan-nlrb-neue-probleme.md` (Teil B), `today/smrcsp-pruefung.md` und `BDD3/SMRCSP/README.md`.

## 0. Festlegungen

> **Grundsatz vom 19.12. (Nutzer, `plan-nlrb-neue-probleme.md` Abschnitt 2):** Pflichtarme sind nur Verfahren, die
> auf genau diesem Problem in der Literatur gerechnet wurden und dort das beste Lagrange-Verfahren sind.
> Abweichungen hier:
> - **RLS** wurde auf SMRCSP nie gerechnet. Es bleibt trotzdem Hauptbezug (Nutzer 19.12.) und wird selbst geeicht.
> - **Lbb** ist kein Pflichtarm mehr (auf SMRCSP nicht gerechnet). Der Eintrag „weiterer Nebenbezug, optional“ gilt
>   nur noch als Zusatz.
> - **R** bleibt Nebenbezug: Deng & Xie haben es auf SMRCSP selbst gerechnet.

- **Hauptbezug: RLS** (Chen & Luedtke, IJOC 2022). Ein begutachtetes Lagrange-Cut-Verfahren wurde auf SMRCSP nie
  gerechnet, deshalb setzen wir RLS selbst auf (schon vorhanden: `BDD3/SMRCSP`, Originalcode von C&L).
- **Nebenbezug: R von Deng & Xie** (ReLU-Lagrange-Cuts).
  - Status am 18.12.2026: nur arXiv 2411.01229, v1 vom 2.11.2024, v2 vom 9.11.2024.
  - Kein Journal-Eintrag, keine Kommentare, nur die arXiv-DOI, kein Code und keine Daten genannt.
- **Weiterer Nebenbezug, optional:** Lbb. Es kommt mit dem Wirt fast ohne Aufwand mit (`sslp_wirte/lg.py` ist
  allgemein).
- **Bewertung:** Paper-Regel (Haupt) und Orakel-Wechsel für die Verfahren mit Lagrange-Phase an der Wurzel (RLS,
  NLrb, Lbb). R und die erweiterte Form haben keine Wurzelphase; für sie zählt die Gesamtzeit bis zum Optimum.
- **NLrb:** Bauform C, eingefroren nach der Auswertung von Saat 3.
- **Vorbedingung:** Gate G-SMRCSP aus der Vorprüfung (V2–V4). Ist die erweiterte Form schneller als Lagrange, endet
  dieser Plan nach P0.

## 1. Das Verfahren R von Deng & Xie

Quellen:
- Paper `paper/SMRCSP-weakBaseline.pdf` (arXiv 2411.01229v2).
- TeX-Quelltext `main_11_01_2024.tex`, am 18.12. von arxiv.org/src geladen (96.755 Byte, liegt nur im Scratchpad).
  Gelesen sind Abschnitt 3 (binäre erste Stufe), Algorithmus 1 und Abschnitt 5.1 im Wortlaut.
- Im Quelltext steht keine Zeile Code, kein Parameter in Kommentaren und kein Hinweis auf veröffentlichten Code.
  Auskommentiert ist nur eine verworfene Szenariogruppierung (Gruppen zu 10) beim SSLP; die gehört nicht zu R.

### 1.1 Was R bei binärer erster Stufe tut

R löst **kein Lagrange-Dual iterativ** (anders als RLS). R nimmt an jedem **ganzzahligen** Punkt x̂ den
Integer-L-Shaped-Cut und verstärkt seine Steigung mit **einem LP je Szenario**. Weil die erste Stufe binär ist, ist
das Ergebnis ein gewöhnlicher Lagrange-Cut, der an x̂ straff ist (Abschnitt 3.1: „ReLU Lagrangian cuts coincide with
ordinary Lagrangian cuts for purely binary variables“). Kosten je Szenario: ein Rekurs-MILP Q_s(x̂) und ein LP.

Ablauf je Szenario s an x̂ ∈ {0,1}ⁿ. Die Vorzeichen sind berichtigt und an den Beispielen 3.2 und 3.5 nachgerechnet
(Abschnitt 1.2):
1. Q_s(x̂) exakt lösen.
2. Steigung des L-Shaped-Cuts: π̂ = (Q_s(x̂) − L)·χ mit χ_i = 2x̂_i − 1.
   Cut θ_s ≥ Q_s(x̂) + πᵀ(x − x̂). Er ist gültig, wenn Q_s(x) + πᵀ(x̂ − x) ≥ Q_s(x̂) für alle zulässigen x.
3. **Stren-LP:** min_η χᵀη unter den Bedingungen
   - min { qᵀy + (π̂+η)ᵀ(x̂ − x) : Ax ≥ b, Tˢx + Wˢy ≥ hˢ, χᵀ(x̂ − x) ≥ 1, 0 ≤ x ≤ 1 } ≥ Q_s(x̂),
   - Dominanz diag(χ)η ≤ 0.

   Das innere Minimum steht über sein LP-Dual im LP. Mit Dualen τ ≥ 0, σ ≥ 0, ρ ≥ 0 (No-Good) und ω ≤ 0 (x ≤ 1):
   - x̂ᵀ(π̂+η) + bᵀτ + hᵀσ + (1 − Σx̂_i)ρ + 1ᵀω ≥ Q_s(x̂),
   - Aᵀτ + Tᵀσ − χρ + ω ≤ −(π̂+η),
   - Wᵀσ ≤ q.

   Der No-Good-Schnitt hält das LP zulässig (Prop. 3.16). Ist es **unbeschränkt**, kommt die Box
   diag(χ)η ≥ −(Q_s(x̂) − L)·1 dazu und das LP wird neu gelöst (Abschnitt 3.4).
4. Ist das LP optimal: π = π̂ + η̂. Sonst gilt der L-Shaped-Cut als ReLU-Cut.
5. Cut einfügen.

Einbettung (Abschnitt 5.1, wörtlich):
- Erst Benders-Cuts, bis die LP-Relaxation an der Wurzel optimal ist.
- Dann Branch-and-Cut über den Lazy-Callback von Gurobi. Lazy-Cuts kommen nur an ganzzahligen Lösungen (MIPSOL).
- Abbruch bei Lücke < 0,01 % ((UB − LB)/|LB|) oder nach 1 h.
- Python, Gurobi 11.0.1.

Die Vergleichsarme bei Deng & Xie haben alle dieselbe Wurzelphase:

| Arm | Cuts im Callback |
|---|---|
| L | Integer L-Shaped |
| B | Benders + L-Shaped |
| SB | strengthened Benders (Zou et al. 2019: Benders-Steigung, Achsenabschnitt aus dem Szenario-MILP) + L-Shaped |
| R | nur die verstärkten Cuts aus Abschnitt 3 |

### 1.2 Befunde aus dem Quelltext (O1–O8 der ersten Fassung)

| # | Frage | Ergebnis |
|---|---|---|
| O1 | Vorzeichen | **Geklärt, mit zwei Druckfehlern im Paper:** π̂ = (Q − L)χ statt (L − Q)χ, und im Stren-LP steht −χρ statt +χρ. Die Herleitung im Text hat −χρ. Die Dominanzbedingung heißt diag(χ)η ≤ 0, nicht ≥ 0. Geprüft: Mein Stren-LP liefert in Beispiel 3.5 genau η = (−3,8; −2,8) und damit den Cut 2 − 1,8(x₁−1) − 0,8(x₂−1) des Papers. Ohne No-Good wird es unzulässig, wie im Paper |
| O2 | ein Cut je Szenario oder ein summierter Cut | **Offen.** Beide Algorithmen haben ein einziges θ im Master, Algorithmus 2 summiert ausdrücklich. Wörtlich naheliegend ist ein summierter Cut (Single-Cut). Entscheid über Test R1 (Abschnitt 1.4) |
| O3 | Welche Cuts im Arm R mitlaufen | Wörtlich nur ReLU-Cuts. Abschnitt 3.4 erlaubt Benders-Cuts dazu („can also combine“), ohne zu sagen, dass sie es tun. Hauptlesart: nur R; Empfindlichkeit R+B in R1 |
| O4 | Wo separiert wird | **Geklärt:** Lazy-Callback, also an ganzzahligen Lösungen. Gebrochene Knoten nicht |
| O5 | L und Zielschnitt | **Offen.** L ist nur „a valid lower bound“; der Zielschnitt ist optional („we can add“). Hauptlesart: L_s = analytische Szenarioschranke (wie bei unserem L-Shaped), ohne Zielschnitt. Empfindlichkeit: L = 0 und Zielschnitt an |
| O6 | Benders-Phase an der Wurzel | Kelley bis LP-optimal („to optimality“); Verfahren und Toleranz fehlen. Festlegung: Kelley, Toleranz 1e-6 relativ |
| O7 | Gurobi-Parameter | Fehlen (Threads, Heuristiken). Festlegung: MIPGap 1e-4, sonst Standard, 1 Thread je Auftrag wie bei uns; abweichend vermerken |
| O8 | Abbruch des Algorithmus | Geklärt: Lücke 0,01 % oder 1 h |
| O9 (neu) | Gehört z zur ersten Stufe im Cut? | Das Paper schreibt min über (x, z). Q_s hängt nur von x ab. **Entschieden in R0: nur x** (1.4) |
| O10 (neu) | K (Ressourcenklassen) | Nicht angegeben, auch nicht im Quelltext. Schätzung über Test R1 (Optimalwerte) |

Zwei weitere Druckfehler im Paper, beide ohne Folgen: T0 = ⌈0,25·T0⌉ meint ⌈0,25·T⌉, und beim SSLP steht c_i statt
c_j. Unser Generator folgt sonst wörtlich Abschnitt 5.1; geprüft habe ich das gegen den Quelltext.

### 1.3 Zielwerte aus Tab. 2 (SMRCSP, je eine Instanz je Klasse)

Zeit in s, in Klammern die Knoten; „—“ heißt 1 h erreicht, Lücke dahinter.

| \|J\|,\|J_B\|,T,N | Opt | L | B | SB | R |
|---|---|---|---|---|---|
| 5,5,10,10 | 243,1 | 5,7 (1570) | 7,0 (1794) | 8,4 (422) | **3,7 (428)** |
| 5,5,10,100 | 256,1 | 47,7 | 56,3 | 70,3 | **30,7 (392)** |
| 5,10,10,10 | 135,6 | 36,8 (1215) | 38,7 | 2,2 (23) | **0,4 (1)** |
| 5,10,10,100 | 139,9 | 321,3 | 332,1 | 16,6 (11) | **3,7 (1)** |
| 7,5,10,10 | 288,1 | 859 | 1065 | 1281 | **542 (51.487)** |
| 7,5,10,100 | 285,0 | — 118,9 % | — 127,4 % | — 2,7 % | **3100 (35.840)** |
| 7,10,10,10 | 143,1 | — 24 % | — 22 % | **40,5 (276)** | 48,1 (737) |
| 7,10,10,100 | 157,2 | — 40 % | — 39 % | 644 | **240,6 (293)** |

SSLP (Tab. 1, eigener Generator, |J| = |I| ∈ {20, 30}, N ∈ {10, 50, 100, 200}): R ist überall am schnellsten (Faktor
1,7–3,5 gegen L, B und SB), mit 7–65 Knoten gegen 26–156.

Folgerungen für den Abgleich:
- Der **stärkste Fingerabdruck sind die Knoten**. Bei |J_B| = 10 schließt R an der Wurzel (1 Knoten), SB braucht
  11–23 Knoten, L und B über 1.000.
- Die Zeiten sind Ein-Instanz-Werte auf anderer Hardware mit unbekannten Threads. Abgleichen lassen sich nur
  Reihenfolge und Größenordnung.

### 1.4 R0 erledigt (18.12.): Nachbau steht, drei Lesarten sind entschieden

Code: `BDD3/SMRCSP/smrcsp/dx.py`. Tests: `tests/test_dx.py`, 39 bestanden. Einzelwerte und Tabelle stehen in
`BDD3/SMRCSP/README.md`. Geprüft sind die Beispiele aus dem Paper (exakt), die Gültigkeit aller Cuts in 8
Lesarten durch Aufzählen und das Optimum aller Arme gegen die erweiterte Form.

Auf der Rauchklasse 5/5/10/10 (Saat 1, K = 3) ergab sich Folgendes:

| Punkt | Ergebnis |
|---|---|
| O9 (z im Cut) | **Entschieden: nur x.** Mit (x, z) löst kein Arm außer SB die Instanz in 120 s, weil der Master über z ausweicht. Unser L über x braucht 5,9 s, das L bei Deng & Xie 5,7 s |
| feste Variablen | Hat ein Job p_j = T, ist X nicht volldimensional und jedes Stren-LP unbeschränkt. **Entschieden: η = 0 auf festen Variablen.** Das ist die Fußnote zu Strategie 1; die Box bleibt Rückfall |
| O5 (L, Zielschnitt) | **Der Kern des Ergebnisses von R.** Big-M macht das Rekurs-LP schwach (Q_LP ≈ 55, Q ≈ 250). Mit L* = min_x Q_s (≈ 215) für alle Arme ist R gleich dem L-Shaped-Cut (0 von 1.008 Cuts stärker), und L ist der schnellste Arm (2,2 s). Das Muster aus Tab. 2 (R ≈ SB in den Knoten, L und B 3–4 mal so viele) entsteht genau dann, wenn nur R L* nutzt (Zielschnitt aus Def. 3.19 und θ_s ≥ L_s*). Unser Nachbau liefert dann R 4,9 s / 531 Knoten, SB 21,5 / 553, L 5,9 / 2.326; bei Deng & Xie 3,7 / 428, 8,4 / 422, 5,7 / 1.570 |
| O2 (Single/Multi) | Auf der Rauchklasse ist Single-Cut in allen Armen etwas schneller. Entscheid in R1 |

**Folgen für die Geschichte:**
- Auf SMRCSP verdankt R seinen Vorsprung im Paper wahrscheinlich nicht der ReLU-Verstärkung, sondern der besseren
  Schranke L*.
- Für einen fairen Nebenbezug zeigen wir R deshalb in zwei Formen:
  - **„R wie bei Deng & Xie“** (Muster D&X): Das ist der Bezug, den Gutachter erwarten.
  - **„alle Arme mit L*“:** Das ist der stärkste Vergleich.
- Das gilt auch für unseren Hauptbezug: Der C&L-Code nimmt im B&C eine analytische Schranke (bei SSLP wie bei
  uns). L* würde RLS und NLrb ebenso beschleunigen. Entscheid E5 (Abschnitt 5).

### 1.5 Lokale Replikationstests R1–R2 (Mac, vor dem Paketbau)

| Test | Inhalt | Dauer (Schätzung) | Bestanden, wenn |
|---|---|---|---|
| **R1** Lesarten und K | Klassen mit \|J\| = 5 (alle vier), 3 Saaten, 600 s Grenze. Arme L, B, SB, R in den Lesarten „Muster D&X“ und „L* für alle“, je Single und Multi (192 Aufträge). Dazu EF für K ∈ {1, …, 5} mit 5 Saaten auf den Klassen mit N = 10 (bei N = 100 löst die EF in 30 s nicht) und EF als Kontext für alle K = 3-Instanzen (56 Aufträge) | ca. 2–3 h bei 4 parallel, höchstens rund 4 h | siehe Regel unten |
| **R2** SSLP-Gegenprobe | Generator aus Exp. 1, 20/20 mit N = 10 und 50, 3 Saaten, Arme L, B, SB, R in der gewählten Lesart | ca. 30 min | R schnellste und knotenärmste in ≥ 5/6 |

R2 braucht eine SSLP-Klasse in `dx.py`. Auf SSLP gibt es kein Big-M; dort zeigt sich, ob die Verstärkung durch das
Stren-LP selbst wirkt.

**Regel für R1 (vorab festgelegt):**
- Der Nachbau gilt als getroffen, wenn in der Lesart „Muster D&X“ alle drei Bedingungen erfüllt sind:
  - R ist schneller als L und B in mindestens 3 von 4 Klassen (SGM über die Saaten);
  - R hat bei \|J_B\| = 10 im Median ≤ 25 Knoten (Deng & Xie: 1);
  - die Knoten von R liegen innerhalb Faktor 3 von SB.
- Single oder Multi: Es gewinnt die Form mit dem kleineren SGM von R. Liegen beide innerhalb von 10 %, bleibt
  Single (wörtlich).
- Muster, Bedingung (c) genau: Das geometrische Mittel von (Knoten R + 1)/(Knoten SB + 1) über alle Instanzen
  liegt zwischen 1/3 und 3.
- K: Gewählt wird das K, bei dem der Median der EF-Optimalwerte je Klasse (N = 10) am nächsten an Tab. 2 liegt
  (Summe der |log|-Abstände). K = 3 bleibt, solange das beste K diesen Abstand nicht um mehr als 10 % senkt.

**Probelauf (18.12., schwerste Klasse 5/10/10/100, Saat 1, 30 s):** Er hat zwei Fehler gezeigt, beide sind behoben.
- Die Zeitgrenze wurde überschritten, weil Gurobi sie nur zwischen den Callbacks prüft und ein Callback bei N = 100
  genau 100 Rekurs-MILPs rechnet.
- Nach einem Abbruch war Gurobis obere Schranke unsicher. Jetzt zählt die exakt bewertete obere Schranke.

Inhaltlich bestätigt die Probe R0: In beiden Lesarten ist R gleich dem L-Shaped-Cut mit L* (159 Knoten wie L und B
mit L*). Bei Deng & Xie schließt R diese Klasse mit 1 Knoten.

**Gate G-R:**
- Das Muster ist in R1 und R2 getroffen.
- Sonst geht es mit der Lesart mit dem kleinsten Abstand weiter; die Abweichung wird im Paper offen genannt, und
  die Autoren werden gefragt (dein Entscheid).

Die Klassen mit \|J\| = 7 (bis 1 h je Arm) laufen erst im Paket auf der WS08.

**Zwischenstand R1 (pausiert am 18.12. um 18:50 nach 124 von 248 Aufträgen; Klassen 5/10/10/100 und 5/10/10/10 fertig).**
Dateien: `BDD3/SMRCSP/ergebnisse/20261218-160602_r1/R1_zwischenstand_124.md` und `PAUSE.txt`.
- In der Lesart „Muster D&X“ ist R in beiden Klassen der schnellste Arm von Deng & Xie:
  - 5/10/10/10: 77 s gegen L 140 s und B 164 s;
  - 5/10/10/100: R bei rund 3 % Lücke, L und B bei über 140 %.
- Mit L* für alle Arme ist L gleich schnell oder schneller als R (63 s gegen 79 s). Die Knoten sind gleich, R ist
  also gleich dem L-Shaped-Cut mit L*.
- Unsere Instanzen sind viel schwerer als die von Deng & Xie. Bei 5/10/10/10 braucht R bei uns 77 s und 2.159
  Knoten, bei Deng & Xie 0,4 s und 1 Knoten.
- K-Hinweis (5/10/10/10, Median der optimalen EF-Werte, Tab. 2: 135,6):

  | K | 1 | 2 | 3 | 4 | 5 |
  |---|---|---|---|---|---|
  | Median | 104,6 | 207,6 | 280,6 | 265,9 | 320,2 |

  Das deutet auf ein kleines K hin, eher K = 1. Entschieden wird erst mit der Klasse 5/5/10/10 nach der Regel.
- Die erweiterte Form löst 5/10/10/10 im Mittel in 3,4 s und ist damit weit schneller als jeder Cut-Arm. Bei
  5/10/10/100 ist sie mit rund 500 s gleichauf.

**Zwischenstand R1 nach 197 von 248 Aufträgen (19.12., Klasse 5/5/10/10 nachgerechnet; offen nur 5/5/10/100).**
Dateien: `R1_zwischenstand_197.md` und `r1_zwischenstand_197.json` in der Suite.
- **K = 3 bleibt (Entscheid nach der Regel).** Beide Klassen mit N = 10 sind vollständig:

  | K | 5/5/10/10 | 5/10/10/10 | d(K) |
  |---|---|---|---|
  | 1 | 95,3 | 104,6 | 1,196 |
  | 2 | 171,6 | 207,6 | 0,774 |
  | 3 | 224,5 | 280,6 | 0,807 |
  | 4 | 207,7 | 265,9 | 0,831 |
  | 5 | 311,3 | 320,2 | 1,107 |
  | Tab. 2 | 243,1 | 135,6 | |

  Das beste K = 2 senkt d nur um 4 %, also bleibt K = 3. Der Hinweis „eher K = 1“ aus dem ersten Zwischenstand ist
  damit überholt: 5/5/10/10 passt zu K = 3, 5/10/10/10 zu K = 1. Kein K passt zu beiden Klassen.
- **Generator geprüft (19.12.): kein Fehler, die Abweichung kommt aus der Saat.** Damit überholt ist der Befund
  „die Richtung in \|J_B\| stimmt nicht“ aus der ersten Fassung dieses Zwischenstands.
  - Modell und Generator in `daten.py`/`ef.py` stimmen Zeile für Zeile mit dem TeX-Text von Abschnitt 5.1 überein.
  - Fünf andere Lesarten des Generators erzeugen das Halbieren nicht und liegen nicht näher an Tab. 2. Getestet
    wurden: Annahme mit 0,25 statt 0,75, T0 = 1 (wörtlich ⌈0,25·T0⌉), R_k ohne Faktor \|J\|·\|J_B\|, R_k mit
    Summen statt Mitteln, ρ als Skalar statt je k.
  - Bei Deng & Xie sind die Werte für N = 10 und N = 100 je Paar fast gleich. Vermutlich teilen sie dieselben Daten
    und ziehen nur die Szenarien neu, wie unser Generator. Dann gibt es nur zwei unabhängige Vergleiche, nicht vier.
  - Die Saaten streuen stark: Bei K = 3 und 30 Saaten liegt das Optimum je Klasse zwischen etwa 92 und 356. Jeder
    Wert aus Tab. 2 liegt innerhalb dieser Verteilung (Perzentil 13–90 %). Dass beide Paare zugleich halbieren, hat
    bei uns die Wahrscheinlichkeit 1 % (ρ je k) bis 4 % (ρ skalar). Das ist unwahrscheinlich, aber bei je einer
    Instanz nicht ausgeschlossen. Eine kleine Abweichung im Generator, die wir nicht kennen, bleibt möglich.
  - **Probe auf angeglichenen Instanzen** (K = 3, N = 10, Saaten mit EF-Optimum nahe Tab. 2, Lesart „Muster D&X“,
    120 s; Zeit s / Knoten):

    | Instanz (Optimum) | L | SB | R | Deng & Xie L / SB / R |
    |---|---|---|---|---|
    | 5/10, Saat 5 (141,7) | offen / 489 | 6,5 / 1 | 2,5 / 1 | 36,8 / 1.215; 2,2 / 23; 0,4 / 1 |
    | 5/10, Saat 15 (119,9) | 22,8 / 325 | 1,2 / 1 | 0,5 / 1 | |
    | 7/10, Saat 12 (143,6) | offen / 2.122 | 2,0 / 1 | 0,6 / 1 | offen; 40,5 / 276; 48,1 / 737 |
    | 7/10, Saat 22 (135,5) | offen / 1.776 | 1,8 / 1 | 0,6 / 1 | |
    | 5/5, Saat 6 (243,3) | 13,9 / 1.783 | offen / 504 | 18,8 / 991 | 5,7 / 1.570; 8,4 / 422; 3,7 / 428 |
    | 5/5, Saat 10 (238,3) | 7,4 / 967 | 29,4 / 871 | 11,5 / 864 | |

    Bei \|J_B\| = 10 entsteht das Muster von Deng & Xie genau: R und SB schließen mit 1 Knoten, L braucht Hunderte
    bis Tausende. Die Instanzen von Deng & Xie mit \|J_B\| = 10 sind also leichte Ziehungen mit kleinem Optimum
    (wenig Erweiterung). Unsere Saaten 1–3 sind schwere Ziehungen. Bei \|J_B\| = 5 liegen die Knoten in derselben
    Größenordnung wie bei Deng & Xie, R ist dort aber nicht der schnellste Arm.
  - Folge: Bedingung (b) der R1-Regel misst bei 3 Saaten vor allem die Ziehung, nicht den Nachbau. Für den Vergleich
    im Paper brauchen wir viele Saaten je Klasse und berichten die Verteilung. Je eine Instanz je Klasse wie bei
    Deng & Xie reicht nicht.
  Skripte und Rohdaten: `BDD3/SMRCSP/ergebnisse/20261219_generatorpruefung/` (varianten.py, probe.py, v1.json, v30.json).
- 5/5/10/10 (Muster D&X, SGM s / Knoten): L 104 / 17.912, B 150 / 20.653, SB 78 / 553 (1 ungelöst), R 47 / 1.273;
  Deng & Xie 5,7 / 1.570, 7,0 / 1.794, 8,4 / 422, 3,7 / 428. Die Reihenfolge stimmt bis auf SB vor L, aber alles ist
  rund zehnmal langsamer, L und B brauchen über zehnmal so viele Knoten. Mit L* für alle ist L wieder der schnellste
  Arm (29 s, 1.229 Knoten wie R).
- Regel vorläufig (ohne 5/5/10/100): Single bleibt (R: 107 gegen 121 s); (a) 3/3 erfüllt, (b) Median Knoten R bei
  \|J_B\| = 10 = 934, nicht erfüllt; (c) 1,47, erfüllt. **Muster nicht getroffen.**


## 2. RLS auf SMRCSP: was gleich bleibt

| Teil | gleich? | Bemerkung |
|---|---|---|
| Verfahren RstrMIP, δ = 0,5, K = 10, Level-Methode, Frühabbruch (= Paper-Regel) | ja | Originalcode `master.py` unverändert |
| Normierung (π0-Form, `newn`) | ja | |
| Branch-and-Cut danach (Benders + Integer-L-Shaped, Lazy-Callback) | ja | Untergrenze L_s jetzt aus der Instanz (frühester Start) |
| Problemklasse (Unterprobleme, Rekurs, Benders-LP) | **neu** | `BDD3/SMRCSP/smrcsp/cl_klasse.py`, getestet |
| Kopie der ersten Stufe | **neu** | SSLP hat keine Nebenbedingungen in der ersten Stufe, SMRCSP hat Zuordnung je Job und Kapazität in 1..T0. Beide stehen im Master und in jeder Kopie. **z steht mit in der Kopie** (Entscheid E1) |

Für den Vergleich mit NLrb muss RLS auf demselben Kern laufen wie NLrb, also im Nachbau (`sslp_wirte`-Art). Wie bei
SSLP ([K4] in `BDD3/SSLP/README.md`) prüfen wir: Nachbau und Original bitgenau gleich, bis das Zeitlimit trennt.

## 3. NLrb auf SMRCSP: was gleich bleiben kann

| Baustein | gleich? | Was zu tun ist |
|---|---|---|
| Mechanik: Reihung, Batch, λ-Vorschlag U-B, Bauform C | ja | nichts |
| Trainingsziel U-B (soft-min der Cut-Höhe, τ 0,05, Zufallsstart), Runden- und Epochenregeln, 3 Saaten | ja | nichts |
| Wechselregeln (Paper-Regel, Orakel an jedem Phasenende) | ja | B&C am Phasenende für SMRCSP (Integer-L-Shaped + Benders) |
| Skala sk = m / max(\|θ̂_s\|, 1) | ja | m = Zahl der Variablen der ersten Stufe; Q_s ≥ 0 |
| **Wirt** (`sslp_wirte/modell.py`: Unterproblem, Rekurs-MILP/LP, Master) | **nein** | SMRCSP-Modelle; **Master und Level-Projektion mit Nebenbedingungen der ersten Stufe** (SSLP hat dort nur [0,1]^m). `cl.py`, `lg.py`, `benders.py` sind bis auf die Schnittstelle (inst.m, c, p, S) allgemein, auf versteckte SSLP-Annahmen prüfen |
| **Merkmale** Familien C (Anker, Schranken), D (Verlauf), E7 | ja | nichts |
| **Merkmale** Familien A (Szenariodaten) und B (Rekurs-LP) | **nein** | Sie sind SSLP-spezifisch (Erlöse, Bedarf, Überlauf je Anlage). Neues Rezept je Variable der ersten Stufe, vorab festzulegen (Abschnitt 3.1) |
| Eingangskodierung: ein Token je Variable der ersten Stufe, gemeinsame Gewichte | ja, verallgemeinert | „Anlage“ wird „Variable der ersten Stufe“; dazu ein Typmerkmal x/z, falls z in der Kopie bleibt (E1) |
| Instanzen, Training, Test | **neu** | Lerninstanzen und frische Testinstanzen aus dem Generator, Größe aus V4 |

### 3.1 Vorschlag für die Familien A und B auf SMRCSP (je x_jt bzw. z_tk)

Dieselbe Zahl von Spalten wie bei SSLP (Kern A–D: 26) wird angestrebt. Festgelegt wird das vor dem Training.
- **A (Szenario, kostenlos):** c_jt skaliert; p_j; Σ_k r_jk / R_k; Last der angenommenen Bietjobs in den Perioden, in
  denen Job j bei Start t läuft (Σ_b a_b^s r_bk über die überlappenden Fenster, je k summiert); Zahl der angenommenen
  Bietjobs; für z: b_k, T0-Last.
- **B (Rekurs-LP bei x̂):** Benders-Steigung je Variable (allgemein, wie b_dual); Anteil straffer Kapazitätszeilen
  in den Perioden von (j, t); u-Nutzung in diesen Perioden (LP-Wert); Mittelwerte.
- **Gruppenmerkmal:** Rang von t im Fenster von Job j; x̂ der anderen Starts desselben Jobs.

## 4. Laufplan

> **Stand 19.12.:** P1b, P2–P4 sind im WS08-Gesamtpaket aufgegangen (`BDD3/SMRCSP/PAKET_PLAN.md`, Auftrag
> `BDD3/SMRCSP/AUFTRAG_PAKET.md`). Teil 1 (S0 Bestand, S1 Instanzanker Tab. 2 mit 20 Saaten, S1G Größenwahl und Gate
> G-SMRCSP, S2 Eichung RLS) ist gebaut; Teil 2 (S3 NLrb, S4 Hauptlauf) folgt nach dem Gate. R1 ist durch S1 ersetzt.

| Phase | Inhalt | Ort | Gate |
|---|---|---|---|
| **P0** | Vorprüfung: V1 erledigt (Code für RLS, BBC, EF steht). V2/V3 laufen in P1b mit, statt getrennt auf dem Mac; V4 (größere Klassen) danach | — | **G-SMRCSP** nach P1b: RLS klar vor BBC, erweiterte Form nicht schneller. Sonst Ende vor P2 |
| **P1a** | Nachbau R lokal: Modul `smrcsp/dx.py` mit den Armen L, B, SB, R (gemeinsame Kelley-Wurzel, Lazy-Callback, Stren-LP nach 1.1, Lesarten als Schalter); R0 erledigt (1.4), R1–R2 nach 1.5 | Mac | **G-R** (1.5) |
| **P1b** | Paket WS08: Tab.-2-Klassen mit \|J\| = 7 für L, B, SB, R (gewählte Lesart und K), zusammen mit dem noch offenen Hauptlauf V2/V3 (RLS, BBC, EF) in **einem** Auftrag, 3 Saaten, 1 h | WS08 | Muster aus Tab. 2 für \|J\| = 7; zugleich G-SMRCSP |
| **P2** | Wirt für NLrb: SMRCSP-Modelle im Nachbau-Kern, Master mit Nebenbedingungen, Integer-L-Shaped und B&C, Lbb; Prüfung Nachbau = Original für RLS; Tests (Gültigkeit aller Zeilen, gleiches Optimum) | Mac | Bitgleichheit wie [K4] |
| **P3** | Merkmalsrezept A/B festlegen und einfrieren; NLrb-Datenläufe auf 12 Lerninstanzen; Training U-B Bauform C mit 3 Saaten; Zwilling (online = offline), numpy = torch | WS08 | Prüfziel offline besser als der RLS-Start (wie bei SSLP) |
| **P4** | Schlusslauf: 24 frische Instanzen (Größen aus V4), Arme NLrb (Saaten 1–3), RLS, R, Lbb (optional), erweiterte Form; Paper-Regel und Orakel für die Wurzelverfahren, Gesamtzeit für alle | WS08 | Kernaussage gegen RLS, Nebenaussage gegen R und Lbb, Bedingungen wie G-A im Hauptplan |

Statistik wie bei SSLP: SGM mit Shift 10 s, gepaarter Wilcoxon, je Saat und gemittelt, die schlechteste Saat muss vorn
liegen. Laufzeiten nennen wir vor jedem Mac-Lauf; gestartet wird erst auf dein Wort.

## 5. Entscheide für den Nutzer

- **E1 z in der Kopie:**
  - z (Erweiterung in 1..T0) geht nicht in die zweite Stufe ein. Bleibt es in der Kopie (heute so, wie im Original
    üblich), muss das Netz auch λ_z vorschlagen.
  - Alternative: z aus der Kopie nehmen. Die Kopie hätte dann nur die Zuordnung je Job; das ist gültig, aber etwas
    schwächer.
  - Empfehlung: z bleibt drin, damit RLS und NLrb dieselbe Kopie haben und RLS dem Original folgt.
- **E2 TeX-Quelltext:** erledigt am 18.12. (geladen und ausgewertet, Abschnitt 1.2).
- **E3 Lbb als zweiter Nebenbezug:** ja oder nein.
- **E4 Autoren anfragen:** erst nach P1, falls nötig.
- **E5 Schranke L im B&C von RLS und NLrb:** Der C&L-Code nimmt die analytische Schranke. L* = min_x Q_s kostet ein
  MILP je Szenario und würde auch dort helfen.
  - Vorschlag: Der Hauptvergleich bleibt originalgetreu (analytisch).
  - Ein Zusatzarm „alle mit L*“ zeigt, ob unser Vorsprung davon abhängt.
