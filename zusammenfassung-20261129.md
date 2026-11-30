# Gelernte Steigungen für Lagrange-Cuts in Benders-Zerlegung – Stand der Konzepte und Ergebnisse

Stand: 29.11.2026 · Block B in Arbeit (Platzhalter in 2.5, 2.8 und 3.6).
Notation: Grundlagen und CFL-S nach Rahmaniani et al. (2020): Master-/erste Stufe **y**, zweite Stufe **x**,
Steigung **λ**. SNIP und SSLP in den Spezifizierungen nach Chen & Luedtke (2022).

---

## 0. Rahmen

### Kurzfassung

- **Problem:** Lagrange-Cuts schließen in der Benders-Zerlegung zweistufiger stochastischer ganzzahliger Programme
  die Wurzellücke weit besser als klassische Cuts. Sie sind aber teuer: Die Suche nach der Steigung kostet je Szenario
  und Anker mehrere Szenario-MILPs, bei Chen & Luedtke rund 90 % der Gesamtzeit.
- **Idee:** Ein neuronales Netz sagt je Szenario und Anker die Steigung voraus, als Korrektur der Vermutung, die das
  jeweilige Verfahren (der Wirt) ohnehin mitbringt. Jeder Cut wird weiter per MILP mit dualer Schranke erzeugt; eine
  schlechte Vorhersage kostet Zeit, nie Gültigkeit.
- **Block A, BDD3 auf CFL-S:** In einer vorab festgelegten Pipeline (4 Folds, Komitees, Testblock B1, 3 Seeds,
  bwUniCluster) schlägt Wirt + Netz den Wirt auf allen drei BDD3-Wirten signifikant (16:0, 15:1, 12:4 Instanzen). Mit
  dem besten Wirt ohne Lernen erreichen 44 statt 29 von 48 Läufen 1 % Wurzellücke in einer Stunde.
- **Ehrliche Einschränkungen in Block A:** Das gewählte Trainingsziel (LB-Gewinn des Masters) ist auf diesen Daten nicht
  besser als reine Nachahmung, und der Hauptlauf rechnet ohne die starke Beschleunigung E3 des Papers.
- **Übertragung auf SNIP:** Als Proof of Concept hebt das Netz BDD3 in 7 von 8 Paaren etwas aus der Stagnation (im
  Median 1,5 Prozentpunkte).
- **Block B, eigenes Verfahren auf Chen & Luedtke und Luo & Gao (SSLP):** Die Mechanik aus Block A trägt dort nicht
  unverändert, und ein Startpunkt allein spart höchstens rund 20 % der MILPs. Der neue Entwurf setzt an der Richtung im
  Spann an; Labels, Spann-Tests und Online-Test laufen.

### Beiträge

1. **Verfahren:** gelernte, zustandsabhängige Steigungen für Lagrange-Cuts im laufenden Benders-Verfahren, als Korrektur
   der Vermutung des Wirts; wirtsunabhängige, äquivariante Architektur; Gültigkeit, Terminierung und Aufwand je Anker
   unabhängig von der Vorhersage.
2. **Nachweis auf CFL-S:** vorab festgelegte Pipeline mit regelbasierter Merkmalswahl und Trainingszielwahl;
   signifikanter Gewinn auf drei BDD3-Wirten auf den Instanzen des Papers.
3. **Analyse der Grenzen:** wo ein Startpunkt nicht reicht (Abbruchlogik bei C&L, ganzzahlige Ankerkoordinaten auf
   SSLP) und was daraus für die Einbindung folgt.
4. **Eigenes Verfahren (in Arbeit):** Netzvorschlag als zusätzliche Richtung in der eingeschränkten Separation von
   Chen & Luedtke, kombiniert mit Batches nach Luo & Gao.
5. **Reproduktionsbefunde:** BDD3-Nachbau mit dokumentierten Abweichungen; der öffentliche Code des Erstautors nutzt ein
   Level-Verfahren statt der gedruckten PROX-Suche; bitgenau geprüfter Nachbau von C&L mit Befund zur Gurobi-Version.

## 1. Grundlagen und Idee

### 1.1 Problemklasse: zweistufige stochastische ganzzahlige Programme

- **Ausgangsproblem** (Notation nach Rahmaniani et al. 2020, stochastische Fassung):

  $$\min_{y,\,x_s}\; f^\top y + \sum_{s\in S} p_s\, c_s^\top x_s
  \quad\text{u. d. N.}\quad By \ge b,\;\; W_s x_s + T_s y \ge h_s \;(s\in S),\;\; y\in\{0,1\}^n,\; x_s \in X_s .$$

  - $y$: Entscheidungen der **ersten Stufe** (Masterstufe), binär, fallen vor Kenntnis des Szenarios. Beispiel CFL-S:
    welche Standorte geöffnet werden.
  - $x_s$: Entscheidungen der **zweiten Stufe** im Szenario $s$, nach Kenntnis des Szenarios. Beispiel CFL-S:
    Liefermengen. Je nach Problemklasse stetig (CFL-S, SNIP) oder ganzzahlig (SSLP).
  - $S$: endliche Menge von Szenarien mit Wahrscheinlichkeiten $p_s$; $f$, $c_s$: Kosten.
- **Rekursfunktion** eines Szenarios: Kosten der besten Reaktion auf eine feste erste Stufe,
  $Q_s(y) = \min\{c_s^\top x : W_s x \ge h_s - T_s y,\; x\in X_s\}$. Das Problem lautet damit
  $\min\{f^\top y + \sum_s p_s Q_s(y) : By \ge b,\; y\in\{0,1\}^n\}$.
- **Benders-Zerlegung:** $Q_s$ ist nicht explizit bekannt. Ein **Master** ersetzt $Q_s(y)$ durch eine Variable
  $\theta_s$ und lernt $Q_s$ schrittweise über lineare Ungleichungen (**Cuts**) von unten:

  $$\min_{y,\theta}\; f^\top y + \sum_s p_s\,\theta_s \quad\text{u. d. N.}\quad By\ge b,\;\; \text{bisherige Cuts},\;\; y\in[0,1]^n \text{ (Wurzel) bzw. } \{0,1\}^n .$$

  - Jeder Cut muss für alle zulässigen $y$ unter $Q_s(y)$ liegen (**Gültigkeit**). Dann ist der Optimalwert des
    Masters eine **untere Schranke (LB)** für das Ausgangsproblem.
  - Wir betrachten vor allem die **Wurzel**: Der Master ist dort die LP-Relaxation; je besser die Cuts, desto kleiner
    die **Wurzellücke** zwischen LB und Optimalwert, und desto kleiner wird später der Branch-and-Bound-Baum.
- **Anker:** Die Lösung $y^*$ des aktuellen Master-LP heißt im Folgenden Anker (bei Rahmaniani $y^*$; gemeint ist der
  aktuelle Masterpunkt, nicht das Optimum). An ihm werden je Szenario neue Cuts erzeugt. Er ist in der Regel
  **gebrochen** (Einträge zwischen 0 und 1).

### 1.2 Lagrange-Cuts

- **Kopie der ersten Stufe:** Im Unterproblem eines Szenarios wird $y$ durch eine lokale Kopie $z$ ersetzt und die
  Kopplung $z = y^*$ als eigene Nebenbedingung geschrieben. $X_s$ bezeichnet die zulässigen Paare $(x,z)$ des
  Szenarios.
- **Drei Cut-Arten**, alle mit derselben Form $\theta_s \ge \text{Achsenabschnitt} + \lambda^\top y$:

  | Cut | Steigung $\lambda$ | Achsenabschnitt aus | Aufwand | Stärke |
  |---|---|---|---|---|
  | Benders-Cut (LP-Cut) | $\hat\lambda$ = LP-Dual der Kopplung $z = y^*$ | LP mit stetigem $z$ | 1 LP | schwächste |
  | Strengthened Benders (SB) | dasselbe $\hat\lambda$ | MILP mit binärem $z$ | 1 LP + 1 MILP | parallel zum LP-Cut, um die Ganzzahligkeitslücke höher |
  | Lagrange-Cut | durch Suche optimiert | MILP mit binärem $z$ | 1 MILP je Suchschritt | stärkste |

- **Lagrange-Funktion** des Szenarios zu einer Steigung $\lambda \in \mathbb{R}^n$:

  $$L_s(\lambda) = \min_{(x,z)\in X_s,\; z\in\{0,1\}^n} \; c_s^\top x - \lambda^\top z .$$

  Jede Auswertung ist **ein Szenario-MILP**. Daraus der Cut (Rahmaniani Prop. 1, mit MILP-Lösung $(\bar x,\bar z)$):

  $$\theta_s \;\ge\; L_s(\lambda) + \lambda^\top y \;=\; c_s^\top \bar x + (y - \bar z)^\top \lambda .$$

- **Gültigkeit für jedes $\lambda$:** Für jedes binäre $y$ ist $(x_s(y), z = y)$ im MILP zulässig, also
  $L_s(\lambda) \le Q_s(y) - \lambda^\top y$. Die Suche nach $\lambda$ entscheidet nur über die **Stärke** des Cuts,
  nie über seine Gültigkeit.
- **Zertifikat bei ungenauer Lösung:** Statt $L_s(\lambda)$ wird die **duale Schranke** des MILP-Lösers eingesetzt
  (gültig auch nach Zeitlimit oder bei MIP-Lücke, vgl. Rahmaniani Prop. 4). Ein Cut aus dem Zielwert der besten
  gefundenen Lösung wäre im Allgemeinen **nicht** gültig.
- **Höhe am Anker:** $h_s(\lambda) = L_s(\lambda) + \lambda^\top y^*$. Die Suche maximiert $h_s$ (Lagrange-Dual).
  - $h_s$ ist konkav und stückweise linear (Minimum affiner Funktionen), aber nicht glatt und nicht geschlossen
    bekannt; jede Auswertung kostet ein MILP.
  - Um ihr Maximum ist $h_s$ oft **flach**: Viele $\lambda$ treffen am Anker fast gleich hoch, liefern abseits des
    Ankers aber verschieden gute Cuts.
  - Ableitung nach $\lambda_i$: $y^*_i - \bar z_i$. Bei ganzzahligem $y^*_i$ hat sie ein festes Vorzeichen, ein inneres
    Optimum gibt es nur in **gebrochenen** Koordinaten.
- **Engpass:** Die Multiplikatorsuche braucht je Szenario und Anker mehrere MILPs. Beispiel SSLP bei Chen & Luedtke:
  90–91 % der Gesamtzeit stecken in Szenario-MILPs, im Mittel 4–5 je Szenario und Runde (Analyse in Abschnitt 3.1).
  **Ein besserer Start der Suche spart genau an dieser Stelle.**

### 1.3 Wirtsverfahren

Als **Wirt** bezeichnen wir ein bestehendes Verfahren zur Erzeugung von Lagrange-Cuts, in das das Netz eingebaut wird.

**BDD3 (Benders Dual Decomposition, Rahmaniani et al. 2020)** – Wirt in Block A

- Nur an der Wurzel, drei Phasen nacheinander; eine Phase endet nach drei Iterationen ohne LB-Verbesserung:
  1. LP-Phase: klassische Benders-Cuts.
  2. SB-Phase: SB-Cuts mit $\hat\lambda$.
  3. Lagrange-Phase: je Szenario und Anker eine Multiplikatorsuche.
- **Multiplikatorsuche PROX** (Gl. 15–16): Schnittebenenmodell der Lagrange-Funktion mit quadratischer Strafe um den
  vorigen Multiplikator,

  $$\lambda^t = \arg\max_{\lambda,\eta}\; \eta - \tfrac{\delta_t}{2}\,\|\lambda - \lambda^{t-1}\|_2^2
  \quad\text{u. d. N.}\quad \eta \le c_s^\top \bar x^v + (y^* - \bar z^v)^\top \lambda \;\; (v < t).$$

  - Start bei $\lambda^0 = \hat\lambda$ (das ist der SB-Punkt); jeder Schritt ein MILP bei $\lambda^t$.
  - Paperparameter: $\delta_t = 0{,}01/(t+1)$, Abbruch, wenn der Cut um weniger als $\gamma = 0{,}1\,\%$ steigt
    oder nach $\kappa = 10$ Schritten.
- Je Szenario und Anker wird der **höchste Cut am Anker** gewählt (LP-, SB- oder Such-Cut) und nur eingefügt, wenn er
  den Anker verletzt. Alle Kopien $z$ sind binär (Unterschied zu BDD2/BDD4).
- Beschleunigungen im Paper: **E1** Fixierung von Kopien (Prop. 3), **E2** Lösungspool für obere Schranken
  ($\tau = 3$), **E3** MILPs nur bis 0,5 % MIP-Lücke (Prop. 4).

**Chen & Luedtke 2022, eingeschränkte Separation (RstrMIP)** – Wirt in Block B

- Sucht die Steigung nicht im ganzen Raum, sondern im **Spann von höchstens $K = 10$ Benders-Steigungen** des
  Szenarios; welche, wählt ein kleines Auswahl-MIP nach der vorhergesagten Verletzung.
- Maximiert die **normierte Verletzung** am Anker mit einem Schnittebenenverfahren: abwechselnd ein LP über die
  Spann-Gewichte und ein Szenario-MILP, das das innere Modell verfeinert.
- Abbruch, sobald die Lücke zwischen oberer und unterer Schranke der Separation unter $\delta = 50\,\%$ der oberen
  Schranke liegt; dazu ein Frühabbruch der äußeren Runden bei Stillstand.
- Gemeinsame Ankerstruktur mit BDD3: Master-LP lösen, alle Szenarien am eingefrorenen Anker separieren, Master neu
  lösen.

**Luo & Gao 2024, Batch-Erweiterung** – Baustein in Block B

- Gleicher Separationskern wie Chen & Luedtke. Neu: Szenarien in festen **Batches** (5 % von $|S|$); der Master wird
  neu gelöst, sobald die angesammelte Verletzung eine Schwelle übersteigt, nicht erst nach allen Szenarien. Ersparnis laut
  den Autoren rund 30 % der Gesamtzeit gegenüber demselben Verfahren ohne Batch (1.231 → 832 bzw. 3.120 → 2.232 bei
  $|S| = 50$ bzw. 200; der Batch-Lauf endet dort an der Wurzelschranke des Laufs ohne Batch).
- Vorgeschlagen, aber ohne Zeitgewinn: ein **gemittelter Cut** (Mittel der Steigungen der gelösten Szenarien) für
  noch ungelöste Szenarien. Lernen nennen die Autoren selbst als Ausblick.

### 1.4 Unsere Idee: das Netz lernt die Steigung

- **Beobachtung:** Jeder Wirt bringt schon eine eigene, nicht gelernte **Vermutung $\lambda_{\text{ref}}$** für die
  Steigung eines Szenarios am Anker mit:

  | Wirt | $\lambda_{\text{ref}}$ |
  |---|---|
  | BDD3, PROX pur (Original) | $\hat\lambda$, LP-Dual der Kopie |
  | BDD3, PROX Warmstart | Steigung des zuletzt gewählten Cuts des Szenarios |
  | BDD3, alle verletzten Suchcuts | $\hat\lambda$ |
  | Chen & Luedtke | Spann der gewählten Benders-Steigungen |
  | Luo & Gao | Mittel der Steigungen der gelösten Szenarien |

- **Kern:** Ein neuronales Netz sagt je Szenario und Anker eine Steigung $\lambda_{\text{NN}}$ voraus, **ausgehend von
  dieser Vermutung** und aus Größen, die im Lauf ohnehin vorliegen (Daten des Szenarios, LP am Anker, Master,
  frühere Cuts). Das Netz wird einmal je Problemfamilie und Wirt trainiert und auf **neuen Instanzen** eingesetzt.
- **Zwei Einbindungen**, je nach Wirt:
  - Block A (BDD3): $\lambda_{\text{NN}} = \lambda_{\text{ref}} + $ Korrektur, nur auf den gebrochenen Koordinaten des
    Ankers (Begründung: siehe Ableitung in 1.2). $\lambda_{\text{NN}}$ ist der **Start der PROX-Suche**.
  - Block B (Chen & Luedtke): $\lambda_{\text{NN}}$ als **Linearkombination** der Richtungen, die der Wirt kennt
    (Spann-Basis, vorige Steigung, Steigungen anderer Szenarien), plus ein freier Anteil. Das erste MILP läuft bei
    $\lambda_{\text{NN}}$, danach ist $\lambda_{\text{NN}}$ eine **zusätzliche Richtung im Spann**. Dazu der Batch-Baustein
    nach Luo & Gao.
- **Eigenschaften, unabhängig von der Güte der Vorhersage:**
  - **Gültigkeit:** Jeder Cut entsteht durch ein MILP bei $\lambda_{\text{NN}}$ bzw. bei den Suchpunkten danach, mit
    dualer Schranke (1.2). Eine schlechte Vorhersage kostet Zeit, nie Gültigkeit.
  - **Untergrenze:** Die eigenen Kandidaten des Wirts bleiben erhalten; in BDD3 ist der gewählte Cut am Anker
    mindestens so hoch wie LP- und SB-Cut.
  - **Aufwand:** In BDD3 ersetzt der Netzschritt das erste Suchupdate; je Szenario und Anker bleibt es bei höchstens
    $\kappa + 1$ MILPs.
  - **Terminierung** des Wirts bleibt erhalten.
- **Architektur:** Je Variable der ersten Stufe ein Token mit Merkmalen, Ausgabe je Variable. Das Netz ist damit
  **äquivariant** (Umnummerieren der Standorte nummeriert die Vorhersage gleich um) und für jede Instanzgröße
  einsetzbar. Merkmale nach einem allgemeinen, klassenunabhängigen Rezept; welche davon eingehen, entscheidet eine
  Regel auf Validierungsdaten (2.3). Eingesetzt wird ein **Komitee** mehrerer Netze (Mittel der Vorhersagen).
- **Trainingsziele** (verglichen in 2.4):
  - (a) Nachahmung: Label ist das Ergebnis der Suche des Wirts.
  - (b) Cut-Höhe am Anker $h_s(\lambda_{\text{NN}})$ (Analogon zu Demelas et al. 2024).
  - (c) **LB-Gewinn des Masters**: Wert des Masters nach Einfügen der Netz-Cuts. Gradient über die Master-Duale $\nu_s$
    der neuen Cutzeilen: $\partial V / \partial \lambda_s = \nu_s\,(y^{\text{neu}} - \bar z_s)$. Belohnt Cuts dort, wohin der
    Master ausweicht, nicht nur am Anker.
- **Bewertungsprinzip:** Verglichen wird immer **Wirt gegen denselben Wirt + Netz**, auf denselben Instanzen, unter
  denselben Bedingungen.

### 1.5 Einordnung in die Literatur

| Arbeit | Was dort gelernt bzw. genutzt wird | Unterschied zu uns |
|---|---|---|
| Demelas et al., ICML 2024 | Netz sagt Lagrange-Multiplikatoren eines einzelnen MILP einmalig voraus, Training auf die Lagrange-Schranke | deterministisch, kein Benders, keine Lauf-Historie |
| Demelas et al., Bundle Network 2025 | gelernte Schritte innerhalb eines Bundle-Verfahrens | deterministisch, keine Kopplung an einen Master |
| Nair et al., UAI 2018 | Schätzung einer Schranke über Dual Decomposition für zweistufige SIP | einmalig, keine Lagrange-Cuts im Benders-Master |
| Chen & Luedtke 2022 | Spann früherer Benders-Cuts als Suchraum | nutzt die Historie, lernt aber nicht |
| Luo & Gao 2024 | Mittel über gelöste Szenarien, Batches | Mittelwert statt Vorhersage; Lernen nur als Ausblick |
| Lernen in Benders allgemein (Cut-Auswahl, Ersatzmodelle, Masterlösungen) | andere Stellen des Verfahrens | keine Multiplikatoren für Lagrange-Cuts |

- **Neu bei uns** ist die Kombination aus drei Bausteinen, die einzeln Verwandte haben:
  - **Ort:** Vorhersage der Steigung je Szenario und Anker **im laufenden Benders-Verfahren**.
  - **Bezug:** Korrektur der Vermutung des Wirts (Historie, Spann), nicht Vorhersage aus dem Nichts.
  - **Ziel:** Training auf den **LB-Gewinn des Masters** statt nur auf die Cut-Höhe.
- Systematische Suche (Vorwärtszitate von Rahmaniani, Chen & Luedtke und Demelas, gezielte Suche 2025–2026): keine
  Arbeit gefunden, die gelernte Startpunkte für Lagrange-Cuts in Benders für zweistufige SIP vorschlägt.

## 2. Block A: Netz auf BDD3

**Worum es geht:** Das Netz wird in BDD3 eingebaut und schlägt je Szenario und Anker den Startpunkt der
PROX-Suche vor. Hauptnachweis ist CFL-S (stochastische kapazitierte Standortplanung) mit einer vorab festgelegten
Pipeline auf dem bwUniCluster 3.0 (2.1–2.5). Nebenbefunde (2.6, 2.7) und eine erste Übertragung auf SNIP (2.8)
folgen.

**Problem CFL-S** (Rahmaniani Anhang D.2, Instanzen von Bodur et al. 2017):

- $n$ mögliche Standorte $i$ mit Öffnungskosten $f_i$ und Kapazität $u_i$; $m = 50$ Kunden $j$; $|S| = 250$
  Szenarien der Nachfrage $d_j^s$.
- Erste Stufe $y_i \in \{0,1\}$: Standort öffnen. Zweite Stufe $x_{ij}^s \ge 0$: Liefermenge, Kosten $c_{ij}$ je
  Einheit.
- Nebenbedingungen je Szenario: Nachfrage decken $\sum_i x_{ij}^s \ge d_j^s$, Kapazität $\sum_j x_{ij}^s \le u_i y_i$.
  Dazu im Master $\sum_i u_i y_i \ge D_{\max}$ (genug Gesamtkapazität für jedes Szenario, damit jedes Szenario
  lösbar ist).
- 16 Grundinstanzen cap101–cap134 (OR-Library) in vier Klassen zu je vier Instanzen: cap10x mit $n = 25$,
  cap11x–cap13x mit $n = 50$ Standorten; die Klassen unterscheiden sich in Kapazitäten und Öffnungskosten.

### 2.1 Wirt und Reproduktion

- **Wirt** ist unser BDD3-Nachbau in Python mit Gurobi, nach einer verbindlichen Spezifikation des Papers. Drei
  Fassungen werden verwendet:
  - **PROX pur:** BDD3 wie im Paper, Suche startet bei $\hat\lambda$.
  - **PROX Warmstart:** Suche startet bei der Steigung des zuletzt gewählten Cuts desselben Szenarios (naheliegende
    Verbesserung ohne Lernen).
  - **Alle Cuts:** wie PROX pur, fügt aber alle verletzten Suchcuts ein statt nur des besten (anderer Master).
- **LP- und SB-Phase treffen das Paper:** Wurzellücke im Mittel über cap101–104 nach Phase 1 / 2: 22,40 % / 21,11 %,
  Paper (BD / BDD1) 22,63 % / 21,38 %.
- **Wurzel nach Phase 3, PROX pur gegen Rahmaniani Tab. 1** (Cluster, Testblock B1, 3 Seeds je Instanz):

  | Klasse | Rahmaniani BDD3: Lücke / Zeit bis Wurzelende | PROX pur: 1 % erreicht | PROX pur: Ø Lücke am Ende |
  |---|--:|--:|--:|
  | cap101–104 | 1,03 % / 697 s | 12/12 | 0,96 % |
  | cap111–114 | 1,05 % / 1.582 s | 3/11 | 1,45 % |
  | cap121–124 | 1,51 % / 3.004 s | 2/12 | 1,98 % |
  | cap131–134 | 2,32 % / 2.229 s | 0/12 | 2,69 % |

  - Unsere Läufe enden bei 1 % Lücke zum Optimum oder nach 3.600 s; Rahmaniani rechnet bis zum Ende der Wurzel. Die
    Spalte „Ø Lücke am Ende“ ist die vergleichbare Größe.
  - cap101–104 liegt auf Paperniveau, die schwereren Klassen liegen 0,4–0,5 Prozentpunkte über dem Paper. Rechner,
    Solver und die Abweichungen unten machen eine genaue Gleichheit nicht erwartbar.
- **Wiederholbarkeit:** Zwei unabhängige Wiederholungen von PROX pur auf cap101, cap112, cap123, cap134 auf dem
  Cluster liefern denselben Status je Instanz (cap101 erreicht 1 % nach 1.182 bzw. 1.199 s, die übrigen laufen ins
  Zeitlimit).
- **Bewusste Abweichungen vom Paper:**

  | Gegenstand | Paper | Unser Wirt | Grund |
  |---|---|---|---|
  | PROX-Gewicht | $\delta_t = 10^{-2}/(t+1)$ | $\delta_t = 10^{-3}/(t+1)$ | Konvention vor dem Hauptlauf; $\delta$ hat die Einheit 1/Kosten |
  | Erweiterungen | E1, E2, E3 | nur E2 (Lösungspool); MILPs exakt statt 0,5 % Lücke, keine Fixierung | Profil „core + E2“, für Wirt und Wirt + Netz gleich |
  | Abbruch | Ende der Wurzel | 1 % Lücke zum Optimum oder 3.600 s | gemeinsames Messprotokoll (2.2) |
  | Master | ein $\theta$ | ein $\theta_s$ je Szenario (Multi-Cut), $\theta_s \ge 0$ | Paper legt die Aggregation nicht fest; $\theta_s \ge 0$ gilt wegen nichtnegativer Kosten |
  | Daten | negative Nachfragewerte im Archiv nicht behandelt | $d_j^s = \max(r_j^s, 0)$, daraus $D_{\max}$ | wertgleich zum Modell mit $\ge$-Nachfragezeilen |
  | Szenarien | 250 je Instanz | Block B1 = erste 250 der 5.000 Archivszenarien | genaue Auswahl im Paper nicht belegt |
  | Umgebung | C++, CPLEX 12.7, Xeon E7-8837, ein Thread | Python, Gurobi 13.0.1, AMD EPYC 9454, ein Thread, 16 Läufe je Knoten | – |

### 2.2 Pipeline-Protokoll

Alle Entscheidungen der Pipeline stehen vorab fest. Jede hat genau eine Herkunft: Grundidee, feste Konvention oder
Regel auf Validierungsdaten.

- **Parametergruppen:**
  - **A, Protokoll** (aus dem Paper, für alle Verfahren gleich): $\kappa = 10$, $\gamma = 0{,}1\,\%$, Phasenwechsel nach
    3 Iterationen ohne LB-Verbesserung, Ziel-Lücke 1 %, Zeitlimit 3.600 s, 250 Szenarien.
  - **B, Konvention** (einmal festgelegt, nie abgestimmt): Netzarchitektur (äquivariant, Breite 64, 2 Blöcke), Adam,
    Batch 256, Lernrate 10⁻³ mit Kosinusplan, Huber-Verlust, höchstens 100 Epochen Vortraining und 20 Epochen
    Nachtraining.
  - **C, einmal validiert:** Merkmale (P1.1) und Trainingsziel (P1.2). Auf PROX pur bestimmt, danach eingefroren.
  - **D, je Training validiert:** Epochenzahl (frühes Stoppen) und Lernrate im Nachtraining
    {1, 2, 5}·10⁻⁴.
- **Szenarioblöcke:** Jede Instanz hat im Archiv 5.000 eigene Szenarien, also 20 Blöcke zu 250. Feste Rollen:

  | Block | Zweck |
  |---|---|
  | B1 (Szenarien des Papers) | nur Test |
  | B2–B4 | Trainingsdaten |
  | B5 | einmalige Validierung (Gruppe C) |
  | B6–B9 | weitere Testblöcke |
  | B10–B20 | Skalierung, Reserve |

- **Aufteilung der Instanzen:** 4 Folds; je Fold wird aus jeder Klasse genau eine Instanz zurückgehalten (lateinisches
  Quadrat, Fold 0 = cap101, cap112, cap123, cap134). Das Netz eines Folds sieht seine 4 Testinstanzen nie.
- **Komitee:** Die 12 Trainingsinstanzen eines Folds werden dreimal in 8 Training / 4 Validierung geteilt. Das ergibt
  drei Netze; eingesetzt wird das Mittel ihrer drei Vorhersagen. Weil die Cut-Höhe in $\lambda$ konkav ist, ist der Cut
  beim gemittelten $\lambda$ mindestens so hoch wie das Mittel der drei Einzelcuts.
- **Datenregel:** Trainingsdaten sind die Bahnen des Wirts ohne Netz; ein Anker zählt nur, wenn dort ein Cut
  eingefügt wurde; jede Instanz geht mit Gesamtgewicht 1 ein.
- **Messgröße je Lauf:** $v$ = Zeit bis 1 % Lücke, falls erreicht, sonst 3.600 + Restlücke in Prozentpunkten. Damit
  liegt jeder Lauf, der 1 % erreicht, vor jedem, der es nicht erreicht.
- **Statistik:** gepaarter Wilcoxon-Test (einseitig, α = 0,05) je Wirt, Holm-Korrektur über die drei Wirte; Effekt als
  Median des log-Verhältnisses mit Bootstrap-Intervall.
- **Messbedingungen:** Wirt und Wirt + Netz laufen gleichzeitig auf demselben exklusiven Clusterknoten, Gurobi mit
  einem Thread, Seeds 0–2.

### 2.3 Wahl der Merkmale (P1.1)

- **Kandidaten:** Größen je Standort aus einem allgemeinen Rezept, die ohne zusätzlichen Solve vorliegen:

  | Gruppe | Inhalt |
  |---|---|
  | F (immer) | $\lambda_{\text{ref}}$, $\hat\lambda$, Ankerwert $y^*_i$ |
  | K Kosten | Öffnungskosten $f_i$ |
  | A Anker | roher Masterwert, Schranken |
  | T Kopplung | Kapazität im Verhältnis zur Szenarionachfrage |
  | Q Zweitstufenkosten | nachfragegewichtetes Mittel und Minimum der Lieferkosten von Standort $i$ |
  | L LP am Anker | Auslastung, Kapazitätsdual mal Kapazität |
  | M Master | $\theta_s$ relativ zu $Q_s^{LP}$, mit Master-Dualen gewichtete Steigung der bisherigen Cuts, reduzierte Kosten |
  | H Historie | Steigung des zuletzt gewählten Cuts, letztes $\lambda$ der vorigen Suche, Anteil früherer Lösungen mit $z_i = 1$, Abstand zum SB-Punkt |
  | G global | $\log Q_s^{LP}$, Szenariolast, Anteil offener Standorte, Ankerindex, $\log n$ |

  Größen mit Kosteneinheit werden durch $Q_s^{LP}/n$ geteilt. 21 Spalten sind nicht konstant und damit echte
  Kandidaten.
- **Verfahren: Rückwärtselimination mit Neutraining** (Drop-Column / LOCO):
  - Ersatzmodell statt Netz: Gradient Boosting, Ziel ist das Residuum des Labels zu $\lambda_{\text{ref}}$ auf den
    gebrochenen Koordinaten.
  - **Maß A** je zurückgehaltener Instanz: Anteil der Lücke zwischen Cut bei $\lambda_{\text{ref}}$ und Cut der Suche des
    Wirts, den der vorhergesagte Multiplikator schließt (ein Szenario-MILP je Beispiel, Höhe aus der dualen Schranke).
    Gemessen auf B5 der zurückgehaltenen Instanzen, trainiert auf B2–B4 der Trainingsinstanzen.
  - Je Runde wird jede Spalte einzeln weggelassen und neu trainiert. **Regel:** Das Weglassen schadet belegt, wenn das
    Mittel des gepaarten Unterschieds negativ ist, das 95-%-Bootstrap-Intervall ganz unter null liegt, mindestens 13
    von 16 Instanzen dasselbe Vorzeichen haben und der Betrag mindestens 0,005 ist. Entfernt wird jeweils die Spalte,
    deren Fehlen am wenigsten kostet, solange es nicht belegt schadet.
  - Neutraining statt Permutation, weil Permutationswichtigkeit bei korrelierten Merkmalen irreführt; rückwärts, damit
    Spalten erhalten bleiben, die nur zusammen wirken.
- **Ergebnis** (19 Runden, rund 1 Mio. Szenario-MILPs, 8 davon mit Zeitlimit):
  - Neben Gruppe F bleiben **drei Spalten**. Ihr Weglassen schadet in der letzten Runde jeweils auf 14 von 15
    Instanzen:

    | Spalte | Bedeutung | Verlust an Maß A beim Weglassen (95-%-Intervall) |
    |---|---|--:|
    | Q: Minimum der Lieferkosten | günstigste Lieferkosten von Standort $i$ relativ zum Mittel aller Lieferkosten | −0,040 [−0,058; −0,026] |
    | H: vorige Steigung | Steigung des zuletzt gewählten Cuts des Szenarios, relativ zu $\hat\lambda$ | −0,031 [−0,039; −0,022] |
    | M: Master-Steigung | mit Master-Dualen gewichtete Steigung der bisherigen Cuts des Szenarios | −0,014 [−0,021; −0,007] |

  - **Maß A mit der gewählten Menge:** 0,75–0,99 je Instanz, Median 0,96. Das Ersatzmodell schließt also im Median
    96 % der Lücke zwischen der Vermutung des Wirts und dem Ergebnis seiner Suche.
  - cap112 fällt heraus: Seine Datenbahn auf B5 erreicht keinen Lagrange-Anker mit Cut, also gibt es keine Beispiele.
    Die Regel gilt dann mit 13 von 15 Instanzen.
  - Robustheit (ohne Einfluss auf die Wahl): Hält man ganze Klassen zurück, liegt Maß A bei 0,66–0,97.

### 2.4 Wahl des Trainingsziels (P1.2)

- **Drei Netze** mit den Merkmalen aus P1.1, sonst gleich: (a) Nachahmung der Wirtssuche, (b) Nachtraining auf die
  Cut-Höhe am Anker, (c) Nachtraining auf den LB-Gewinn des Masters. Je Ziel 4 Folds × 3 Komiteemitglieder.
- **Test:** PROX pur + Netz im Solver auf B5 der 16 zurückgehaltenen Instanzen, ein Seed. **Regel:** kleinster Median
  von $v$; bei weniger als 10 % Abstand gewinnt das einfachere Ziel (a vor b vor c).
- **Ergebnis:**

  | | PROX pur (ohne Netz) | (a) Nachahmung | (b) Cut-Höhe | (c) Master-LB |
  |---|--:|--:|--:|--:|
  | Median $v$ | 3.602,0 | 3.601,30 | 3.601,28 | 3.601,13 |
  | 1 % erreicht | 6/16 | 7/16 | 7/16 | 7/16 |
  | Zeit bis 1 %, cap101 / 102 / 103 / 104 (s) | 1.235 / 2.183 / 2.386 / 1.547 | 1.071 / 1.234 / 885 / 865 | 1.071 / 1.233 / 885 / 863 | 1.066 / 1.275 / 886 / 910 |

- **Gewählt ist (c)**, das Gate G1 („Ziel Master-LB trägt“) gilt formal als erfüllt.
- **Einordnung:**
  - Alle Mediane liegen im Restlückenteil von $v$ (über 3.600); der Abstand zwischen a, b und c beträgt Hundertstel
    Prozentpunkte. **Die Wahl von c ist nach der Regel korrekt, inhaltlich aber nicht belegt:** Die drei Ziele sind auf
    diesen Daten praktisch gleichwertig.
  - Deutlich ist dagegen der Abstand zu PROX pur ohne Netz: Auf cap101–104 halbiert jedes der drei Netze die Zeit bis
    1 % ungefähr, auf cap121/122 erreichen alle früher oder tiefer.
  - Folge für die Darstellung: Der Beitrag liegt in der gelernten Korrektur des Startpunkts; die Aussage
    „entscheidungsorientiertes Training ist besser als Nachahmung“ stützen diese Daten nicht.

### 2.5 Hauptergebnis auf CFL-S (P3.1)

- **Aufbau:** Je Wirt neue Netze (Merkmale P1.1, Ziel c, neue Seeds), 4 Folds × 3 Mitglieder. Test auf B1 (Szenarien
  des Papers) der jeweils zurückgehaltenen Instanzen, also alle 16 Instanzen, je 3 Gurobi-Seeds; Wirt und Wirt + Netz
  gepaart auf demselben Knoten.
- **Statistik je Wirt** (Median über die 3 Seeds je Instanz; Effekt > 0 heißt: Netz besser):

  | Wirt | Median $v$ Wirt | Median $v$ Wirt + Netz | Siege Netz / Wirt | Effekt (log) [95 %] | $p$ | $p$ Holm |
  |---|--:|--:|--:|--:|--:|--:|
  | PROX pur | 3.601,7 | 3.601,1 | 16 / 0 | +0,31 [+0,23; +0,46] | < 0,0001 | < 0,0001 |
  | PROX Warmstart | 1.862,2 | 1.279,8 | 15 / 1 | +0,25 [+0,10; +0,50] | < 0,0001 | 0,0001 |
  | Alle Cuts | 3.601,4 | 3.362,5 | 12 / 4 | +0,24 [+0,03; +0,56] | 0,025 | 0,025 |

- **1 % erreicht** (von je 48 Läufen): PROX pur 17 → 21, Warmstart 29 → **44**, Alle Cuts 20 → 27.
- **Je Instanz** (Median über die Seeds: Zeit bis 1 % oder Lücke nach 3.600 s):

  | Instanz | pur | pur + Netz | Warmstart | Warmstart + Netz | Alle Cuts | Alle Cuts + Netz |
  |---|--:|--:|--:|--:|--:|--:|
  | cap101 | 1.139 s | 1.028 s | 525 s | 520 s | 490 s | 860 s |
  | cap102 | 1.872 s | 1.247 s | 526 s | 489 s | 905 s | 978 s |
  | cap103 | 2.951 s | 1.086 s | 676 s | 679 s | 2.092 s | 884 s |
  | cap104 | 1.924 s | 1.145 s | 914 s | 605 s | 1.525 s | 870 s |
  | cap111 | 2.094 s | 1.846 s | 1.637 s | 1.263 s | 1.899 s | 1.520 s |
  | cap112 | 1,35 % | 1,00 % | 1,13 % | 1.811 s | 1,39 % | 2.513 s |
  | cap113 | 1,73 % | 1,34 % | 1,55 % | 2.884 s | 1,39 % | 1,02 % |
  | cap114 | 1,90 % | 1,37 % | 1,85 % | 1,35 % | 1,61 % | 2,00 % |
  | cap121 | 3.588 s | 2.682 s | 1.214 s | 1.190 s | 3.586 s | 3.407 s |
  | cap122 | 1,77 % | 3.332 s | 1.719 s | 1.354 s | 1,43 % | 3.125 s |
  | cap123 | 2,13 % | 1,42 % | 2.006 s | 1.681 s | 2,09 % | 1,20 % |
  | cap124 | 2,99 % | 1,89 % | 1,67 % | 2.356 s | 2,95 % | 1,46 % |
  | cap131 | 1,94 % | 1,65 % | 1.288 s | 1.164 s | 3.264 s | 1,23 % |
  | cap132 | 2,40 % | 1,24 % | 1,17 % | 1.256 s | 2,09 % | 1,63 % |
  | cap133 | 2,84 % | 2,13 % | 1,50 % | 1.296 s | 2,16 % | 1,11 % |
  | cap134 | 3,64 % | 1,32 % | 1,61 % | 1.344 s | 3,06 % | 3.318 s |

  - Bei **Alle Cuts** ist das Netz auf vier Instanzen schlechter: cap101 und cap102 (später bei 1 %), cap114 (Restlücke
    2,00 statt 1,61 %) und cap131 (Wirt erreicht 1 %, Netz nicht).
  - Beim **Warmstart**, dem stärksten Wirt ohne Lernen, erreicht der Lauf mit Netz im Median auf 15 von 16 Instanzen
    1 %, ohne Netz auf 9.
- **Je Klasse gegen Rahmaniani Tab. 1** (Ø Lücke am Ende über alle Läufe der Klasse; in Klammern 1 % erreicht):

  | Klasse | Rahmaniani BDD3 | pur | pur + Netz | Warmstart | Warmstart + Netz | Alle Cuts | Alle Cuts + Netz |
  |---|--:|--:|--:|--:|--:|--:|--:|
  | cap101–104 | 1,03 % | 0,96 % (12/12) | 0,89 % (12/12) | 0,85 % (12/12) | 0,88 % (12/12) | 0,96 % (12/12) | 0,80 % (12/12) |
  | cap111–114¹ | 1,05 % | 1,45 % (3/11) | 1,16 % (4/11) | 1,25 % (5/11) | 1,00 % (8/11) | 1,30 % (3/11) | 1,25 % (7/11) |
  | cap121–124 | 1,51 % | 1,98 % (2/12) | 1,30 % (5/12) | 1,01 % (9/12) | 0,84 % (12/12) | 1,87 % (2/12) | 1,16 % (6/12) |
  | cap131–134 | 2,32 % | 2,69 % (0/12) | 1,59 % (0/12) | 1,30 % (3/12) | 0,89 % (12/12) | 2,07 % (3/12) | 1,22 % (2/12) |

  ¹ cap113 mit Seed 1 ausgeschlossen: numerischer Abbruch nach rund 260 s in der SB-Phase, in allen sechs Armen gleich
  und vor jedem Netzeinsatz.
  - Mit Netz liegen alle drei Wirte auf cap12x und cap13x unter den Paperwerten, Warmstart + Netz in jeder Klasse.
- **[Platzhalter Abbildung: Verlauf der Lücke über die Zeit je Wirt und Klasse, Wirt gegen Wirt + Netz]**

### 2.6 Nebenbefund: Netz-Runden vor der Suche (NBDD)

- **Idee:** Nach der LP-Phase zunächst reine Netz-Runden: je Szenario ein MILP bei $\lambda_{\text{NN}}$, bester Cut
  einfügen, Master neu lösen. Nach 600 s Wechsel in die Lagrange-Phase von BDD3 mit Netzstart. Die SB-Phase entfällt.
- **Bestes Konzept:** NBDD mit Wirt Warmstart und E3 gegen Warmstart + Netz mit E3 (B5, 16 Instanzen, 1.800 s, ein
  Seed):

  | Arm | 1 % erreicht | Ø Lücke nach 600 / 1.200 / 1.800 s | Siege nach $v$ |
  |---|--:|--:|--:|
  | NBDD (Warmstart, E3) | 8/16 | 4,09 / 2,41 / 1,65 % | 7 |
  | Warmstart + Netz (E3) | 7/16 | 13,14 / 3,43 / 1,42 % | 9 |

- **Befund:** NBDD ist **früh klar besser** (nach 600 s 4,1 statt 13,1 %), am Ende aber nur gleichauf (7:9).
- **Größter Hebel war E3** (MILPs nur bis 0,5 % Lücke): Warmstart + Netz mit E3 schlägt dieselbe Konfiguration ohne
  E3 auf allen 16 Instanzen; PROX pur mit E3 schlägt PROX pur ohne E3 mit 6:2 (3.600 s).
- **Einschränkung:** Mac mit 6 parallelen Läufen, 1.800 s, ein Seed, B5 (Validierungsblock von P1.2), kein Teil des
  Cluster-Protokolls. Kein eigenes NBDD-Vollexperiment geplant.

### 2.7 Nebenbefund: verstärktes Orakel (Tsay 1)

- **Idee:** Im Szenario-MILP die gültigen Liefergrenzen $x_{ij}^s \le d_j^s z_i$ ergänzen. Sie sind eine bekannte
  Verstärkung der Formulierung; der Optimalwert des MILP bleibt gleich, die LP-Relaxation wird enger.
- **Laufzeit** auf den teuersten MILPs (cap113, vier MILPs, 1 Thread):

  | MILP | ohne Zusatzgrenzen | mit Zusatzgrenzen | Faktor |
  |---|--:|--:|--:|
  | Szenario 123, Schritt 1 | 931 s | 244 s | 3,8 |
  | Szenario 123, Schritt 2 | 1.210 s | 607 s | 2,0 |
  | Szenario 167, Schritt 1 | 336 s | 175 s | 1,9 |
  | Szenario 167, Schritt 2 | 167 s | 106 s | 1,6 |
  | Summe | 2.643 s | 1.132 s | **2,3** |

- **Nebenwirkung:** Bei gleichem $\lambda$ kann das MILP eine andere optimale Lösung $\bar z$ liefern (Gleichstände). Auf
  cap111 wechselt der SB-Punkt in rund 10 % der Szenarien, auf den geprüften Instanzen der anderen Klassen (cap102,
  cap121, cap131) in höchstens 1 %. Damit ändern sich
  Suchbahn und Trainingslabels.
- **Entscheidung:** nicht übernommen. Option für den Fall, dass im Netz-Lauf schwere MILPs auftreten; dann müssten
  auch die Trainingsdaten mit demselben Orakel entstehen.

### 2.8 Übertragung auf SNIP

**Notation ab hier nach Chen & Luedtke:** erste Stufe $x$, Steigung weiterhin $\lambda$.

- **Problem SNIP** (stochastische Netzwerk-Interdiktion, Pan & Morton 2008):
  - Graph mit 783 Knoten und 2.586 Kanten; auf 320 Kanten $a \in D$ kann ein Sensor platziert werden, $x_a \in \{0,1\}$,
    mit Budget $\sum_{a\in D} c_a x_a \le b$.
  - 456 Szenarien = Paare aus Start $u^s$ und Ziel $v^s$ eines Eindringlings. Zweite Stufe: $\pi_i^s$ = größte
    Wahrscheinlichkeit, von Knoten $i$ unentdeckt zum Ziel zu kommen. $Q_s(x) = \pi_{u^s}^s$; minimiert wird die
    erwartete Erfolgswahrscheinlichkeit.
  - Szenariokosten liegen in [0, 1], also ganz anders skaliert als bei CFL-S.
  - Instanzen: Testmenge von Chen & Luedtke, snipno 3, Budgets $b \in \{30, 50, 70, 90\}$, je 5 Instanzen (20 Fälle).
- **Wirt (a), Festlegungen:**
  - BDD3 wie im Paper (E2, E3 mit 0,5 %, $\kappa = 10$, $\gamma = 0{,}1\,\%$), aber mit **skalenfreiem PROX-Gewicht**
    $\delta_t \cdot Q_s^{LP} = 600/(t+1)$. Grund: $\delta$ hat die Einheit 1/Kosten; 600 ist der CFL-S-Wert
    einheitenrichtig übertragen. Mit dem wörtlichen Paperwert hebt die Suche auf SNIP gar nicht an.
  - Phasenwechsel sofort, wenn eine Iteration weder einen verletzten Cut noch einen Pool-Kandidaten bringt. Die
    wörtliche Paperregel (3 Iterationen ohne LB-Verbesserung) läuft fast immer bis zum Zeitlimit und kostet bei kaum
    besserem Ergebnis ein Vielfaches an Zeit; dokumentierte Abweichung.
  - Bundle-Schritte und Warmstart sind nur Varianten, nicht der Wirt.
- **Replikationsstand:**
  - Der öffentliche Code des Erstautors (BCompose) sucht die Multiplikatoren mit einem **Level-Verfahren**, nicht mit
    der PROX-Formel aus Gl. (15) des Papers; das gilt schon für die Stände von 2019. Eine wortgetreue Reproduktion der
    Papertabellen aus der gedruckten Beschreibung ist daher nicht zu erwarten.
  - Auch der unabhängige BDD3-Nachbau von Chen & Luedtke trifft Rahmanianis Werte nicht genau (Gruppenmittel aus ihren
    Ergebnisdateien, mittlere Wurzellücke):

    | Budget | Rahmaniani BD | C&L BD | Rahmaniani BDD3 | C&L BDD3-Nachbau |
    |---|--:|--:|--:|--:|
    | 30 | 22,47 % | 22,47 % | 14,37 % | 14,93 % |
    | 50 | 27,53 % | 27,54 % | 19,20 % | 20,23 % |
    | 70 | 28,88 % | 28,91 % | 21,90 % | 23,14 % |
    | 90 | 33,13 % | 33,08 % | 23,95 % | 26,89 % |

- **Benchmark Wirt (a)** auf allen 20 Instanzen (3.600 s, ein Seed; mittlere Wurzellücke am Ende je Budget):

  | Budget | Wirt (a) | Rahmaniani BDD3 | C&L BDD3-Nachbau |
  |---|--:|--:|--:|
  | 30 | 16,26 % | 14,37 % | 14,93 % |
  | 50 | 23,62 % | 19,20 % | 20,23 % |
  | 70 | 26,34 % | 21,90 % | 23,14 % |
  | 90 | 30,64 % | 23,95 % | 26,89 % |

  - BDD3 **stagniert** auf SNIP bei hohen Lücken; die meisten Läufe enden vor dem Zeitlimit, weil keine Iteration mehr
    einen Cut bringt. Chen & Luedtke erreichen mit ihrem eigenen Verfahren 0,8–5,9 %.
- **Spielraum für ein Netz** (Anhebbarkeitstest, instance0_50, erster Lagrange-Anker, jedes vierte Szenario):
  - Eine lange, nahezu exakte Suche ($\kappa = 200$) hebt 83 von 114 Szenarien an, die kurze Suche ($\kappa = 10$, dabei
    die Bundle-Variante) nur 37.
  - Die kurze Suche holt **rund 11 %** der am Anker möglichen Anhebung. Der Engpass ist die Suche, nicht fehlende
    Anhebbarkeit; ein besserer Startpunkt hat also viel Raum.
- **Proof of Concept** (Netz mit Ziel c, trainiert auf PROX-pur-Daten der Instanzen 0, 1, 2 über alle Budgets; ein
  Komitee für beide Wirte; Test auf instance4 mit allen 4 Budgets, 3.600 s, ein Seed):
  - **Paarvergleich Wirt gegen Wirt + Netz** (Lücke am Limit):

    | Wirt | Netz besser | Median Verbesserung der Lücke |
    |---|--:|--:|
    | PROX pur | 4/4 | 1,48 Prozentpunkte |
    | PROX Warmstart | 3/4 | 1,61 Prozentpunkte |

  - **Je Arm** (Lücke in % nach 600 / 1.200 / 1.800 s / am Limit; NBDD wie in 2.6 mit Wechsel nach 600 s):

    | Wirt | Budget | Wirt | Wirt + Netz | NBDD |
    |---|--:|---|---|---|
    | pur | 30 | 20,90 / 17,26 / 16,44 / 16,05 | 20,79 / 16,74 / 15,92 / **14,49** | 21,95 / 19,76 / 18,08 / 17,99 |
    | pur | 50 | 27,01 / 24,58 / 24,24 / 24,24 | 28,04 / 24,45 / 22,38 / **22,25** | 28,65 / 26,50 / 26,20 / 26,18 |
    | pur | 70 | 27,60 / 24,73 / 24,15 / 24,15 | 27,85 / 25,30 / 23,44 / **22,76** | 29,20 / 27,77 / 25,64 / 25,18 |
    | pur | 90 | 31,43 / 30,24 / 29,89 / 29,89 | 31,54 / 29,66 / 29,53 / **28,65** | 33,33 / 32,99 / 32,19 / 32,19 |
    | Warmstart | 30 | 20,90 / 18,95 / 18,03 / 16,46 | 20,79 / 18,54 / 17,49 / 14,15 | 21,81 / 18,85 / 16,07 / **13,49** |
    | Warmstart | 50 | 27,97 / 26,32 / 25,39 / 23,09 | 28,04 / 26,12 / 25,38 / **22,18** | 28,43 / 25,39 / 24,08 / **22,16** |
    | Warmstart | 70 | 28,47 / 27,13 / 26,06 / **23,17** | 28,41 / 27,50 / 26,35 / 23,49 | 29,05 / 27,67 / 25,94 / 24,01 |
    | Warmstart | 90 | 31,82 / 30,67 / 30,45 / 30,45 | 31,54 / 30,89 / 29,90 / **27,93** | 33,23 / 30,95 / 29,51 / 28,50 |

  - Das Netz hebt BDD3 auf SNIP in 7 von 8 Paaren etwas aus der Stagnation. Der Gewinn entsteht vor allem in der
    zweiten Hälfte des Laufs; nach 600 s liegen Wirt und Wirt + Netz noch gleichauf.
  - NBDD hilft auf PROX pur nicht (0/4 gegen den Wirt); auf Warmstart ist es etwa so gut wie Wirt + Netz.
  - **Einschränkung:** 4 Testinstanzen, ein Seed, kein Fold-Aufbau. Ein Hinweis, kein Nachweis.
- **[Platzhalter: Volltest SNIP mit Folds über die 5 Instanzen und mehreren Seeds]**

## 3. Block B: eigenes Verfahren auf Chen & Luedtke und Luo & Gao (SSLP, C&L-Notation)

**Worum es geht:** Ein eigenes Verfahren auf Basis der eingeschränkten Separation von Chen & Luedtke (C&L) und der
Batch-Erweiterung von Luo & Gao, mit einem Netz, das je Szenario einen Multiplikator vorschlägt. Testklasse ist SSLP,
die Hauptklasse beider Arbeiten. Der Block ist in Arbeit: Motivation, Wirt, Herleitung und Entwurf stehen
(3.1–3.5), die Ergebnisse des vorbereiteten Laufs folgen (3.6).

**Notation nach Chen & Luedtke:** erste Stufe $x$, Anker $\hat x$ mit Masterwert $\hat\theta_s$. Steigungen heißen
weiterhin $\lambda$, aber **mit dem Vorzeichen von C&L**: Zu $\lambda$ gehört der Cut

$$\lambda^\top x + \theta_s \;\ge\; Q_s(\lambda,1) = \min\{\lambda^\top x' + (q^s)^\top y : (x', y) \text{ zulässig für } s,\; x' \text{ binär}\},$$

also $\lambda_{\text{C\&L}} = -\lambda$ aus Abschnitt 1. Die Verletzung am Anker ist
$h(\lambda) = Q_s(\lambda,1) - \lambda^\top \hat x - \hat\theta_s$. Achsenabschnitt immer aus der dualen Schranke des
Szenario-MILP (gültig).

**Problem SSLP** (stochastische Server-Standortplanung, Ntaimo & Sen; Instanzen von Chen & Luedtke):

- $m$ mögliche Standorte, $x_j \in \{0,1\}$: Server an Standort $j$ (Kosten $c_j$, Kapazität $u$); $n$ mögliche Kunden.
- Szenario $s$: welche Kunden auftreten ($h_i^s \in \{0,1\}$). Zweite Stufe **ganzzahlig**: $y_{ij} \in \{0,1\}$ ordnet
  Kunde $i$ Standort $j$ zu (Erlös $q_{ij}$, Bedarf $d_{ij}$); Überlauf $y_{0j} \ge 0$ mit Strafkosten.
  $Q_s(x)$ ist negativ (Erlöse als negative Kosten).
- Instanzen `sslp<k>_<m>_<n>_<|S|>` mit $(m,n) \in \{(20,100), (30,70), (40,50), (50,40)\}$, $k = 1, 2, 3$,
  $|S| \in \{50, 200\}$. Ohne Lagrange-Cuts liegt die Wurzellücke bei 33–59 % (Ø 45 %).
- Aufteilung: **Test** sind vier Instanzen, je Größe eine, $|S| = 50$: sslp1_20_100_50, sslp2_30_70_50,
  sslp3_40_50_50, sslp1_50_40_50. **Training** sind die übrigen 8 C&L-Instanzen und 12 nach dem C&L-Schema neu
  erzeugte (gen101–gen112), zusammen 20.

### 3.1 Motivation: wo C&L und Luo & Gao Zeit verlieren

Auswertung der Ergebnisdateien von C&L (Verfahren LBC: RstrMIP mit $K = 10$, $\delta = 0{,}5$, Frühabbruch, dann
Branch-and-Cut; 24 Instanzen, alle gelöst):

| | $|S| = 50$ | $|S| = 200$ |
|---|--:|--:|
| Ø Gesamtzeit | 1.496 s | 4.348 s |
| Anteil Wurzel | 98 % | 96 % |
| **Anteil Szenario-MILPs** | **91 %** | **90 %** |
| Anteil Auswahl-MIP / Benders-LP-Phase / Master | 2,2 / 1 / 0,7 % | 1,8 / 1 / 0,5 % |
| MILPs je Szenario und Runde (Median) | 3,9 | 4,5 |

- **Fast die ganze Zeit steckt in den Szenario-MILPs der Wurzel.** Master, Auswahl-MIP und Baum sind Nebensache.
- **Runde 1 bringt kaum etwas:** Lücke nach der LP-Phase Ø 45 %, nach Runde 1 im Median 43,7 %.
- Anteil der Wurzelzeit bis 5 % / 2 % / 1 % Lücke (Median): 33–36 % / 58–59 % / 76–79 %.
- **Luo & Gao** sparen über Batches rund 30 % (weniger Cuts je Schrankengewinn), nicht über weniger MILPs je Cut. Eine
  Aufschlüsselung der MILPs berichten sie nicht.
- **Folgerung:** Ansatzpunkt für ein Netz ist die **Zahl der MILPs je Separation**. Das ist mit dem Batch kombinierbar,
  weil Batch und Netz an verschiedenen Stellen sparen. Luo & Gao nennen gelernte Lagrange-Cuts selbst als offene
  Richtung; ihr „Prädiktor“ ist der Mittelwert der Steigungen gelöster Szenarien.

### 3.2 Wirt: eigener Nachbau von C&L

- **Warum ein Nachbau:** Der C&L-Code ist ohne Lizenz veröffentlicht; ein Netz darin ließe sich nicht weitergeben.
  Der Nachbau folgt Ablauf, Parametern, Reihenfolge der Variablen und Gleitkommarechnung des Originals.
- **Prüfung gegen das Original auf demselben Rechner:** In einem Modus mit float32-Rechnung trifft der Nachbau das
  Original **bitgenau** (gleiche Schranke, gleiche Zahl von Cuts und Unterproblemen je Runde), bis das Zeitlimit die
  Läufe trennt. Geprüft für RstrMIP und Rstr1 auf zwei Instanzen; je nach Lauf sind die Runden 1–3 bis 1–8 identisch.
- **Festlegungen:**
  - **Gurobi 10.0.3** statt 13: Unter Gurobi 13 schließt jede Runde weniger Lücke, und das Auswahl-MIP wird ab etwa
    Runde 9 extrem langsam (einzelne Aufrufe über 20 min). Unter Gurobi 10 folgt die Bahn fast genau der C&L-Datei.
  - **float64** wie das Programm, mit dem C&L gerechnet haben (NumPy 1); das veröffentlichte Original rechnet unter
    heutigem NumPy Teile in float32.
  - Ein Thread je Lauf.
- **Rauschmaß:** Allein der Unterschied float32/float64 verschiebt die Schranke in der Mitte eines Laufs um etwa 1 %.
  Unterschiede dieser Größe aus einem einzelnen Lauf gelten als Rauschen.
- **Nachbau gegen C&L-Datei auf den vier Testinstanzen** (Gurobi 10, 3.600 s; C&L-Datei: anderer Rechner, Gurobi 8.1.1):

  | Instanz | Lücke am Ende: Nachbau / C&L | Zeit bis 1 %: Nachbau / C&L | Runden: Nachbau / C&L |
  |---|--:|--:|--:|
  | sslp1_20_100_50 | 0,11 / 0,03 % | 279 / 325 s | 16 / 31 |
  | sslp2_30_70_50 | 0,99 / 0,83 % | 904 / 1.337 s | 20 / 47 |
  | sslp3_40_50_50 | 0,16 / 0,00 % | 508 / 770 s | 17 / 20 |
  | sslp1_50_40_50 | 1,30 / 0,96 % | – / 2.022 s | 23 / 56 |

  - **Offener Punkt:** Der Nachbau läuft deutlich weniger Runden und endet früher durch den Frühabbruch (455–1.342 s),
    auf sslp1_50_40_50 bei 1,30 statt 0,96 %. Mögliche Ursachen: Rechner, Zählweise der Runden in den Dateien oder das
    Frühabbruchkriterium. Noch nicht geklärt.

### 3.3 Herleitung: Das CFL-S-Rezept trägt auf SSLP nicht (Vorversuch V)

- **Versuch:** Netz nach dem Rezept aus Block A (Korrektur von $\lambda_{\text{ref}}$ = vorige Steigung, nur auf
  gebrochenen Ankerkoordinaten), offline am Anker gegen die C&L-Separation. Maß: Quote = Anhebung des Arms /
  Anhebung des C&L-Cuts (1 = so gut wie C&L), je Arm ein MILP.

  | Arm (je 1 MILP) | Quote, Median | Anteil Quote ≥ 0,9 |
  |---|--:|--:|
  | erster C&L-Schritt | −1,00 | 2 % |
  | vorige Steigung $\lambda_{\text{prev}}$ | −0,03 | 0 % |
  | gemittelter Cut nach Luo & Gao | −1,00 | 15 % |
  | Netz | −0,17 | 16 % |

  (3.060 Testbeispiele, C&L-Separation braucht dafür im Mittel 5,8–10 MILPs; Daten noch unter Gurobi 13 erfasst,
  daher nur als Vorfilter zu lesen.)
- **Hauptursache:** Auf SSLP ist am Anker etwa **die Hälfte der Koordinaten ganzzahlig** (Median 0,50). Dort übernimmt
  das Rezept $\lambda_{\text{ref}}$ unverändert, das aber im Mittel um den Faktor ≈ 4 neben $\lambda_{\text{C\&L}}$ liegt.
  Auf den gebrochenen Koordinaten halbiert das Netz den Fehler (0,63 statt 1,50 im log-Maß), die Höhe am Anker bleibt
  trotzdem gering.
- **Folge:** Für SSLP ein eigener Entwurf (3.4), der alle Koordinaten vorhersagt und die Richtungen nutzt, die C&L
  ohnehin kennt.

### 3.4 Verfahren (Entwurf)

**Richtungen, die je Separation (Szenario $s$, Anker $\hat x$) vorliegen:**

| Zeichen | Bedeutung |
|---|---|
| $\lambda_1, \dots, \lambda_K$ | die $K \le 10$ vom Auswahl-MIP gewählten Benders-Steigungen von $s$ (C&L-Basis) |
| $\lambda_{\text{prev}}$ | Steigung des letzten Lagrange-Cuts von $s$ (frühere Runde) |
| $\lambda^{s'}$ | Steigungen der Lagrange-Cuts anderer Szenarien $s'$ aus dieser Runde |
| $\bar\lambda$ | deren Mittel (gemittelter Cut nach Luo & Gao) |
| $\lambda_{\text{NN}}$ | Netzvorschlag |

**Netz:** Vorschlag als Linearkombination dieser Richtungen plus freier Anteil,

$$\lambda_{\text{NN}} = \sum_{k=1}^{K} \beta_k^{\text{NN}} \lambda_k \;+\; \zeta^{\text{NN}} \lambda_{\text{prev}} \;+\; \sum_{s'} \omega_{s'}^{\text{NN}} \lambda^{s'} \;+\; \chi^{\text{NN}} .$$

- Eingaben: die Richtungen, $\hat x$, $\hat\theta_s$, das Benders-$\lambda$ am Anker und die Szenariodaten; Token je
  Standort, Gewichte der anderen Szenarien einzeln über Attention.
- Der Mittelwert nach Luo & Gao ist der Sonderfall $\omega_{s'}^{\text{NN}} = \omega/|S_r(s)|$. Der freie Anteil
  $\chi^{\text{NN}}$ erlaubt Vorschläge außerhalb des Spanns der Richtungen.
- Das Netz sagt **alle** Koordinaten vorher, nicht nur gebrochene (Lehre aus 3.3).

**Einbindung in die Separation von C&L:**

1. Auswahl-MIP wählt die Basis $\lambda_1, \dots, \lambda_K$ wie bei C&L.
2. Erstes Szenario-MILP bei $\lambda_{\text{NN}}$; der Punkt geht ins innere Modell, der Cut ist erster Kandidat.
3. Such-LP über $\lambda = \sum_k \beta_k \lambda_k + \varphi\,\lambda_{\text{NN}}$ mit Normierung
   $\pi_0 = 1/(\alpha + \sum_k |\beta_k| + |\varphi|)$; $\lambda_{\text{NN}}$ ist also die **(K+1)-te Richtung**.
4. Weiter wie C&L bis zum $\delta$-Test. Mit $\varphi = 0$ ist das Verfahren genau C&L.

**Baustein Batch nach Luo & Gao (geplant):** Szenarien in Batches, Master neu lösen, sobald die angesammelte Verletzung
eine Schwelle übersteigt. Das Netz ersetzt für noch ungelöste Szenarien den gemittelten Cut durch einen Vorschlag mit
Szenariobezug. Netz (weniger MILPs je Cut) und Batch (weniger Cuts je Schrankengewinn) sparen an verschiedenen
Stellen.

**Labels für das Training: optimale Multiplikatoren $\lambda^*$**

- Jede erfasste Separation mit Cut wird offline bis zum (fast) optimalen Lagrange-Cut nachgerechnet, **im ganzen Raum**
  statt im Spann der C&L-Basis. Ein Label im Spann würde die Basis bevorzugen und könnte Vorschläge außerhalb nicht
  belohnen.
- Verfahren wie C&L `IterativeLag` (ihr Verfahren für den ganzen Raum, Level-Schritt), engster Paperwert
  $\delta = 0{,}001$, Achsenabschnitt aus der dualen Schranke.
- **Einzige Abweichung vom Paper: Gewicht $\alpha = 10 \cdot \|c\|_1$** von $\pi_0$ in der Normierung statt $\alpha = 1$.
  - Die Normierung teilt die Verletzung durch $\|\lambda\|_1 + \alpha$. Mit $\alpha = 1$ werden große $\lambda$ bestraft
    ($\|\lambda_{\text{C\&L}}\|_1 \sim 10^3$): Der Cut ist 4–60 % schwächer als möglich, und die Suche endet vor
    $\delta$.
  - Mit $\alpha = 10 \cdot \|c\|_1$ erreicht die Suche $\delta$, liegt höchstens 0,3 % unter der praktisch maximalen
    Verletzung und wählt unter fast gleich starken $\lambda$ ein kleines. Sehr großes $\alpha$ bläht $\lambda$ auf und
    wird numerisch instabil.
- **Trainingsziele:** zuerst Abstand zu $\lambda^*$ (Ziel a, im log-skalierten $\lambda$-Raum), danach Ziel c (LB-Gewinn
  am erzeugenden Master, wie Block A). Die Datenerfassung schreibt dafür den Master jedes Ankers mit.

**Spann-Tests (vor dem Training):** Wie nah kommen Linearkombinationen der verfügbaren Richtungen an $\lambda^*$?

- Gemessen je Separation: die Projektion von $\lambda^*$ auf $\lambda_{\text{prev}}$, auf $\bar\lambda$, auf einzelne
  Basisrichtungen und auf Basen wachsender Größe $k = 0, \dots, 10$ (mit und ohne $\lambda_{\text{prev}}$ und
  $\bar\lambda$), jeweils mit einem MILP als $h(\lambda)/h(\lambda^*)$.
- Dazu das Such-LP des Wirts mit erweiterten Spannen (Basis $K = 10$; Basis + $\lambda_{\text{prev}}$ + $\bar\lambda$;
  kleinere Basis $K = 3$ + $\lambda_{\text{prev}}$ + $\bar\lambda$) mit erreichter Verletzung und Zahl der MILPs.
- Zweck: festlegen, welche Richtungen das Netz und das Such-LP wirklich brauchen, bevor ein Netz trainiert wird.

### 3.5 Obergrenze der Mechanik: Orakeltest

- **Frage:** Spart „Vorschlag als Start + zusätzliche Richtung“ MILPs, wenn der Vorschlag perfekt ist?
- **Aufbau:** Je Separation gleicher Anker, gleiche Basis, gleiches inneres Modell; der Vorschlag besetzt den Platz von
  $\lambda_{\text{NN}}$. Bezug ist die offline wiederholte C&L-Separation (sslp1_50_40_50, Runden 1–8, 391
  Separationen).

  | Vorschlag | MILPs je Separation: C&L → mit Vorschlag | Quote am Anker (Median) | Anteil Separationen mit Cut: C&L → mit Vorschlag |
  |---|--:|--:|--:|
  | $\lambda_{\text{prev}}$ | 8,24 → 9,65 (+17 %) | 1,00 | 0,87 → 0,99 |
  | Rundenmittel $\bar\lambda$ | 7,88 → 7,91 | 1,05 | 0,88 → 0,99 |
  | Orakel $\lambda_{\text{C\&L}}$ (perfekt) | 8,06 → 6,46 (**−20 %**) | 1,02 | 1,00 → 1,00 |

- **Befund:** Selbst ein perfekter Vorschlag spart nur **rund 20 %** der MILPs; nur 1 % der Separationen endet nach
  einem MILP.
- **Ursache:** Die weiteren MILPs verbessern den Cut kaum (Endcut zu Startcut im Median 1,000). Sie senken die obere
  Schranke des Such-LP, bis der $\delta$-Test greift; sie dienen dem **Nachweis**, nicht der Suche. Solange die obere
  Schranke über den ganzen Spann gemessen wird, kann ein Vorschlag allein sie nicht sparen.
- **Nebenbefund:** Mit $\lambda_{\text{prev}}$ oder $\bar\lambda$ im Spann findet die Separation fast immer einen Cut
  (99 % statt 87–88 %); die Benders-Richtungen allein reichen in etwa jeder achten Separation nicht.
- **Folge:** Der Gewinn muss aus einer besseren Richtung im Spann (Spann-Tests, Netz) oder aus einer anderen
  Abbruchlogik kommen, nicht nur aus dem Startpunkt. Ein Vertrauensbereich um den Vorschlag, der die obere Schranke
  lokal begrenzt, ist als nächste Stufe vorgemerkt.
- Einschränkung: eine Instanz, nur frühe Runden.

### 3.6 Ergebnisse des Pipeline-Laufs

Lauf vorbereitet (26.11.2026), Rechnung auf der IOR-Arbeitsstation; Umfang rund 160 Arbeitseinheiten zu je 100
Separationen.

- **[Platzhalter: Orakel-Labels $\lambda^*$]** Rechenzeit je Separation, Anteil mit Zeitlimit, Verletzung $h(\lambda^*)$
  gegen $h(\lambda_{\text{C\&L}})$, Größe und Struktur von $\lambda^*$ gegenüber $\lambda_{\text{C\&L}}$.
- **[Platzhalter: Spann-Tests]** $h(\lambda)/h(\lambda^*)$ je Richtung und Basisgröße, Kurven über $k$, Such-LP mit
  erweiterten Spannen (Verletzung, MILPs); Aufschlüsselung nach Runde und Instanzgröße. Daraus: gewählte Richtungen
  für Netz und Such-LP.
- **[Platzhalter: Training]** Netz nach 3.4 mit Labels $\lambda^*$ (Ziel a), danach Ziel c; Aufteilung, Komitee,
  Epochenwahl, Validierungsverlust gegen die Bezugsvorschläge $\lambda_{\text{prev}}$ und $\bar\lambda$.
- **[Platzhalter: Online-Test]** C&L gegen C&L + Netz auf den vier Testinstanzen: Lücke nach 600 / 1.800 / 3.600 s,
  Zeit bis 1 %, MILPs je Separation, Zeitanteile; mehrere Seeds.
- **[Platzhalter: Baustein Batch nach Luo & Gao]** Luo & Gao gegen Luo & Gao + Netz; Netz statt gemitteltem Cut für
  ungelöste Szenarien.

## 4. Diskussion, Grenzen, Ausblick

### 4.1 Was die Ergebnisse zeigen

- **Ein gelernter Startpunkt beschleunigt BDD3 auf CFL-S deutlich und auf jedem Wirt** (2.5):
  - signifikant nach Holm auf allen drei Wirten, mit 16:0, 15:1 und 12:4 Siegen;
  - am stärksten beim besten Wirt ohne Lernen (Warmstart): 1 % erreicht in 44 statt 29 von 48 Läufen;
  - mit Netz liegen alle drei Wirte auf den schweren Klassen cap12x und cap13x unter den Paperwerten von Rahmaniani.
- **Der Gewinn kommt aus Information des laufenden Verfahrens:** Die Merkmalsauswahl behält neben der Vermutung des
  Wirts nur drei Größen: zwei aus dem Lauf (vorige Steigung, Master-Steigung) und eine aus den Kostendaten. Das stützt
  die Deutung „das Netz korrigiert die Vermutung des Wirts mit dem, was der Lauf schon weiß“.
- **Das Trainingsziel macht auf diesen Daten keinen messbaren Unterschied** (2.4). Der Beitrag liegt in der gelernten
  Korrektur des Startpunkts; dass ein Training auf den LB-Gewinn des Masters besser ist als Nachahmung, ist nicht
  belegt.
- **Gültigkeit ist nie gefährdet:** Jeder Cut entsteht per MILP mit dualer Schranke; schlechte Vorhersagen kosten nur
  Zeit. Bei „Alle Cuts“ ist das Netz auf vier Instanzen schlechter; das zeigt, dass Zeit tatsächlich verloren gehen
  kann.
- **Auf SNIP hilft das Netz, löst aber das Grundproblem nicht** (2.8): Es hebt BDD3 in 7 von 8 Paaren um etwa
  1,5 Prozentpunkte aus der Stagnation. BDD3 bleibt mit 14–30 % Lücke weit hinter dem Verfahren von Chen & Luedtke
  (0,8–5,9 %).
- **Auf SSLP trägt die Mechanik aus Block A nicht unverändert** (3.3, 3.5):
  - Die Annahme „nur gebrochene Koordinaten korrigieren“ passt nicht, weil die Hälfte der Ankerkoordinaten ganzzahlig
    ist.
  - Bei C&L begrenzt der $\delta$-Test die Ersparnis durch einen guten Startpunkt auf rund 20 %; die meisten MILPs
    dienen dem Nachweis, nicht der Suche.
  - Folgerung: Ein Netz muss dort an der **Richtung im Spann** oder an der **Abbruchlogik** ansetzen, nicht nur am
    Startpunkt. Das ist der Grund für den eigenen Entwurf in Block B.

### 4.2 Grenzen

**CFL-S (Block A)**

- Eine Instanzfamilie: 16 Grundinstanzen auf derselben Karte (Bodur-Archiv); Test auf B1, den Szenarien des Papers.
- Merkmale und Trainingsziel (Gruppe C) wurden einmal auf B5 aller 16 Instanzen gewählt. Jede Instanz wurde dabei nur
  von Netzen bewertet, die sie nicht im Training hatten; die Wahl hat die späteren Testinstanzen aber auf anderen
  Szenarien gesehen. Eine verschachtelte Kreuzvalidierung wäre sauberer und kostet das Dreifache.
- P1.2 mit einem Seed; die Unterschiede zwischen den Zielen liegen unter dem, was ein Seed auflösen kann.
- Der Hauptlauf rechnet **ohne E3** (MILPs exakt). E3 ist im Nebenbefund der stärkste einzelne Hebel (2.6). Ob der
  Netzgewinn mit E3 im Wirt erhalten bleibt, ist **nicht gemessen**: Es fehlt der Lauf „Wirt mit E3 ohne Netz“.
- Trainingsdaten stammen aus Bahnen des Wirts ohne Netz; im Einsatz sieht das Netz Zustände, die erst durch seine
  eigenen Cuts entstehen.
- Abweichungen vom Paper (2.1), insbesondere $\delta_0 = 10^{-3}$; andere Software und Hardware als Rahmaniani.

**SNIP**

- Proof of Concept: Netz auf drei Instanzen trainiert, Test auf einer Instanz mit vier Budgets, ein Seed, kein
  Fold-Aufbau.
- Wirt mit zwei dokumentierten Abweichungen vom Paper (skalenfreies $\delta$, Phasenregel).

**SSLP (Block B)**

- Vier Testinstanzen mit $|S| = 50$; Orakeltest auf einer Instanz und frühen Runden.
- Der Nachbau läuft weniger Runden als die C&L-Dateien; Ursache offen (3.2).
- Vergleiche mit veröffentlichten Zeiten von C&L und Luo & Gao sind nur grob möglich (andere Rechner und
  Gurobi-Versionen); maßgeblich ist der Vergleich auf demselben Rechner.

### 4.3 Ausblick

**Block A (BDD3)**

- **Bestätigung auf frischen Testblöcken** B6–B9 der zurückgehaltenen Instanzen mit denselben Netzen (64
  Instanz-Blöcke je Wirt).
- **Wirt mit E3:** Paare Wirt gegen Wirt + Netz mit E3 neu messen, damit der Netzgewinn gegen den stärksten Wirt
  belegt ist.
- **Zuschreibung:** Ablationen (Komitee gegen einzelnes Netz, Merkmalsgruppen weggelassen, gestörte Vorhersagen
  gegen die Aufwandsschranke), Mechanismusanalyse (MILP-Zeiten, wer den gewählten Cut liefert, wo das Netz versagt).
- **Breite in CFL-S:** andere Nachfragemodelle auf denselben Instanzen, OR-Library cap41–94, neue Karten aus einem
  Generator; ein Netz je Familie, Mechanik unverändert.
- **SNIP-Volltest** mit Folds über die fünf Instanzen und mehreren Seeds.
- **Praxis:** Skalierung auf 500 und 1.500 Szenarien, Vergleich mit Gurobi auf der erweiterten Formulierung,
  Amortisierung von Daten- und Trainingszeit.
- **Optional:** verstärktes Orakel (Tsay 1), falls schwere MILPs auftreten; Training, das die PROX-Suche nach dem
  Netzschritt einbezieht; Training auf Bahnen mit Netz.

**Block B (C&L, Luo & Gao)**

- Orakel-Labels $\lambda^*$ und Spann-Tests auswerten (3.6); daraus festlegen, welche Richtungen Netz und Such-LP
  bekommen.
- Netz nach 3.4 trainieren (Ziel a, danach c) und online gegen C&L testen.
- Vertrauensbereich um den Vorschlag, falls die Abbruchlogik weiter die Ersparnis begrenzt.
- Batch-Baustein nach Luo & Gao einbauen und Luo & Gao gegen Luo & Gao + Netz messen.
- Offenen Punkt zum Nachbau (Rundenzahl) klären.

## Anhang

### A.1 Notation: Rahmaniani (Abschnitte 1, 2.1–2.7) und Chen & Luedtke (Abschnitte 2.8, 3)

| Größe | Rahmaniani | Chen & Luedtke |
|---|---|---|
| Erste Stufe (Master) | $y \in \{0,1\}^n$ | $x \in \{0,1\}^m$ |
| Zweite Stufe | $x_s$ | $y$ (SNIP: $\pi^s$) |
| Kosten erste / zweite Stufe | $f$ / $c_s$ | $c$ / $q^s$ |
| Kopie der ersten Stufe im Unterproblem | $z$ | $x'$ |
| Anker (aktueller Masterpunkt) | $y^*$ | $\hat x$ |
| Masterwert des Szenarios am Anker | $\theta_s$ | $\hat\theta_s$ |
| Lagrange-Funktion | $L_s(\lambda) = \min\, c_s^\top x - \lambda^\top z$ | $Q_s(\lambda, 1) = \min\, \lambda^\top x' + (q^s)^\top y$ |
| Lagrange-Cut | $\theta_s \ge L_s(\lambda) + \lambda^\top y$ | $\lambda^\top x + \theta_s \ge Q_s(\lambda, 1)$ |
| Vorzeichen der Steigung | $\lambda$ | $\lambda_{\text{C\&L}} = -\lambda$ (bei C&L $\lambda = \pi/\pi_0$) |
| LP-Dual der Kopplung am Anker | $\hat\lambda$ | Benders-Steigung |

Weitere Symbole dieses Dokuments:

| Symbol | Bedeutung |
|---|---|
| $\lambda_{\text{ref}}$ | Vermutung des Wirts für die Steigung (1.4) |
| $\lambda_{\text{NN}}$ | Vorhersage des Netzes |
| $\lambda^*$ | (fast) optimale Steigung aus einer langen Suche (Label in Block B) |
| $\lambda_{\text{prev}}$, $\bar\lambda$, $\lambda^{s'}$, $\lambda_1 \dots \lambda_K$ | vorige Steigung, Rundenmittel, Steigungen anderer Szenarien, C&L-Basis (3.4) |
| $\beta, \varphi, \zeta, \omega, \chi$ | Koeffizienten je Richtungstyp: Basis, Netzrichtung, vorige Steigung, andere Szenarien, freier Anteil (Netzausgaben mit hochgestelltem NN) |
| $h_s(\lambda)$ bzw. $h(\lambda)$ | Höhe bzw. Verletzung des Cuts am Anker |
| $\nu_s$ | Dual der neuen Cutzeile im Master (Trainingsziel c) |
| $\delta_t, \gamma, \kappa$ | PROX-Gewicht, Mindestanhebung, Höchstzahl der Suchschritte (BDD3) |
| $\delta, K, \alpha$ | Lückentoleranz, Basisgröße, Gewicht von $\pi_0$ in der Normierung (C&L) |
| $v$ | Messgröße je Lauf: Zeit bis 1 % oder 3.600 + Restlücke (2.2) |

### A.2 Abkürzungen

| Kürzel | Bedeutung |
|---|---|
| BD | klassische Benders-Zerlegung mit LP-Cuts |
| BDD3 | Benders Dual Decomposition, Variante mit Lagrange-Cuts und vollständig binären Kopien (Rahmaniani et al. 2020) |
| SB | Strengthened Benders: LP-Steigung, Achsenabschnitt aus dem MILP |
| PROX | proximale Multiplikatorsuche in BDD3 (Gl. 15–16) |
| E1, E2, E3 | Beschleunigungen in BDD3: Fixierung von Kopien, Lösungspool für obere Schranken, MILPs nur bis 0,5 % Lücke |
| PROX pur / PROX Warmstart / Alle Cuts | die drei BDD3-Wirte (2.1) |
| NBDD | Variante mit reinen Netz-Runden vor der Suche (2.6) |
| RstrMIP | eingeschränkte Separation von Chen & Luedtke, Basis per Auswahl-MIP |
| LBC | RstrMIP mit Frühabbruch, danach Branch-and-Cut (C&L) |
| CFL-S | stochastische kapazitierte Standortplanung |
| SNIP | stochastische Netzwerk-Interdiktion |
| SSLP | stochastische Server-Standortplanung |
| B1–B20 | Szenarioblöcke zu 250 Szenarien je CFL-S-Instanz (2.2) |
| P1.1, P1.2, P3.1 | Schritte der Pipeline: Merkmalswahl, Trainingszielwahl, Hauptnachweis |
| Maß A | Anteil der Lücke zwischen Cut bei $\lambda_{\text{ref}}$ und Cut der Wirtssuche, den eine Vorhersage schließt (2.3) |

### A.3 Parameter

**BDD3 auf CFL-S (Wirt im Hauptlauf)**

| Parameter | Wert |
|---|---|
| PROX-Gewicht | $\delta_t = 10^{-3}/(t+1)$ |
| Mindestanhebung, Suchschritte | $\gamma = 0{,}1\,\%$, $\kappa = 10$ |
| Phasenwechsel | 3 Iterationen ohne LB-Verbesserung |
| Erweiterungen | E2 (Pool, $\tau = 3$); E1 und E3 aus |
| Ende | 1 % Lücke zum Optimum oder 3.600 s |
| Szenarien | 250 je Instanz (Block B1 im Test) |
| Solver | Gurobi 13.0.1, 1 Thread, Seeds 0, 1, 2 |
| Hardware | bwUniCluster 3.0, Partition cpu (2× AMD EPYC 9454), exklusive Knoten, 16 gleichzeitige Läufe je Knoten |

**Netz und Training auf CFL-S**

| Parameter | Wert |
|---|---|
| Architektur | äquivariant über Standorte, Breite 64, 2 Blöcke |
| Optimierer | Adam, Batch 256, Lernrate $10^{-3}$ mit Kosinusplan (Vortraining) |
| Verlust Vortraining | Huber ($\delta = 1$) |
| Epochen | höchstens 100 (Vortraining), 20 (Nachtraining); Wahl per frühem Stoppen |
| Lernrate Nachtraining | aus $\{1, 2, 5\} \cdot 10^{-4}$, je Training validiert |
| Stichprobe Nachtraining | 4.000 Beispiele je Epoche; Validierung 250 je Validierungsinstanz |
| Komitee | 3 Mitglieder je Fold (8 Training / 4 Validierung) |
| Trainings-Seeds | P1: 1, 2, 3; P3: 101, 102, 103 |
| Ersatzmodell P1.1 | Gradient Boosting (Standardeinstellungen), höchstens 1.000 Beispiele je Trainingsdatei |
| Stichprobe Maß A | 300 Beispiele je zurückgehaltener Instanz (Block B5) |
| MILP-Limit außerhalb des Solvers | 60 s (Maß A, Nachtraining); Höhe dann aus der dualen Schranke |

**BDD3 auf SNIP (Wirt (a))**

| Parameter | Wert |
|---|---|
| PROX-Gewicht | $\delta_t \cdot Q_s^{LP} = 600/(t+1)$ |
| Mindestanhebung, Suchschritte | $\gamma = 0{,}1\,\%$, $\kappa = 10$ |
| Erweiterungen | E2 ($\tau = 3$), E3 (0,5 %); E1 nicht anwendbar (Budget) |
| Phasenwechsel | sofort, wenn eine Iteration weder Cut noch Pool-Kandidat bringt |
| Ende | 3.600 s an der Wurzel |
| Instanzen | snipno 3, Budgets 30/50/70/90, je 5 Instanzen, 456 Szenarien |

**Chen & Luedtke auf SSLP (Nachbau)**

| Parameter | Wert |
|---|---|
| Separation | RstrMIP, $K = 10$, $\delta = 0{,}5$, $\alpha = 1$, Toleranz $10^{-6}$ |
| Benders-LP-Phase | Level-Methode, Toleranz $10^{-4}$ |
| Frühabbruch | letzte 5 Einträge der Schrankenliste unter 1 % des bisherigen Anstiegs |
| Solver | Gurobi 10.0.3, float64, 1 Thread |
| Zeitlimit | 3.600 s |

**Orakel-Labels $\lambda^*$ (Block B)**

| Parameter | Wert |
|---|---|
| Verfahren | wie C&L `IterativeLag` im ganzen Raum, Level-Schritt |
| Lückentoleranz | $\delta = 0{,}001$ |
| Normierung | $\alpha = 10 \cdot \|c\|_1$ |
| Zeitbudget | 120 s je Separation |

### A.4 Literatur

- Benders, J. F. (1962). Partitioning procedures for solving mixed-variables programming problems. *Numerische
  Mathematik* 4, 238–252.
- Berthold, T. (2013). Measuring the impact of primal heuristics. *Operations Research Letters* 41(6), 611–614.
- Bodur, M., Dash, S., Günlük, O., Luedtke, J. (2017). Strengthened Benders cuts for stochastic integer programs with
  continuous recourse. *INFORMS Journal on Computing* 29(1), 77–91.
- Chen, R., Luedtke, J. (2022). On generating Lagrangian cuts for two-stage stochastic integer programs. *INFORMS
  Journal on Computing* 34(4), 2332–2349. arXiv:2106.04023.
- Demelas, F., Le Roux, J., Lacroix, M., Parmentier, A. (2024). Predicting accurate Lagrangian multipliers for mixed
  integer linear programs. *ICML 2024*.
- Demelas, F. et al. (2025). Bundle Network. arXiv:2509.24736.
- Guyon, I., Elisseeff, A. (2003). An introduction to variable and feature selection. *JMLR* 3, 1157–1182.
- Hooker, G., Mentch, L., Zhou, S. (2021). Unrestricted permutation forces extrapolation. *Statistics and Computing*
  31, 82.
- Kohavi, R., John, G. H. (1997). Wrappers for feature subset selection. *Artificial Intelligence* 97, 273–324.
- Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J., Wasserman, L. (2018). Distribution-free predictive inference for
  regression. *JASA* 113, 1094–1111.
- Luo, Gao (2024). Batch-Erweiterung der Lagrange-Cut-Separation für zweistufige SIP. arXiv:2401.15901.
- Nair, V., Dvijotham, D., Dunning, I., Vinyals, O. (2018). Learning fast optimizers for contextual stochastic integer
  programs. *UAI 2018*.
- Ntaimo, L., Sen, S. (2005). The million-variable “march” for stochastic combinatorial optimization. *Journal of
  Global Optimization* 32, 385–400.
- Pan, F., Morton, D. P. (2008). Minimizing a stochastic maximum-reliability path. *Networks* 52(3), 111–119.
- Rahmaniani, R., Ahmed, S., Crainic, T. G., Gendreau, M., Rei, W. (2020). The Benders dual decomposition method.
  *Operations Research* 68(3), 878–895.
- Williamson, B. D., Gilbert, P. B., Simon, N. R., Carone, M. (2023). A general framework for inference on
  algorithm-agnostic variable importance. *JASA* 118, 1645–1658.

### A.5 Quellen im Projekt (intern, vor externem Versand entfernen)

| Inhalt | Pfad |
|---|---|
| Ablaufplan der Pipeline | `BDD3/Netz/MD/ablaufplan-paper.md`, Theorie `BDD3/Netz/MD/ablaufplan/P0.2_theorie.md` |
| Cluster-Hauptlauf (P1.1, P1.2, P3.1) | `BDD3/Netz/ergebnisse/haupt_8809794/` (`UEBERSICHT.md`, `KLASSEN_RAHMANIANI.md`, `p11/ergebnis.json`, `auswertung/p12.json`) |
| BDD3-Spezifikation und -Code CFL-S | `bdd3-cfls-spezifikation.md`, `BDD3/PROX/bdd3_cfls/` |
| NBDD | `BDD3/project_nbdd/ergebnis.md` |
| Tsay 1 | `ideas/tsay-ideen.md`, Abschnitt „Ergebnis Tsay 1“ |
| SNIP-PoC | `BDD3/Netz/ergebnisse/snip_poc_20261124/auswertung/bericht.md` |
| SNIP-Anhebbarkeitstest | `BDD3/SNIP/ergebnisse/20261123-171400_anhebbarkeit_instance0_50_3/` |
| Rahmaniani-Audit | `BDD3/rahmaniani-audit-20261123.md` |
| SSLP-Zeitanalyse C&L / Luo & Gao | `BDD3/SSLP/analyse_zeit_cl_lg.md` |
| C&L-Nachbau | `BDD3/SSLP/README.md`, `BDD3/SSLP/sslp_wirte/` |
| Vorversuch V, Netzentwurf, Orakeltest | `BDD3/SSLP/vorversuch_netz/ERGEBNIS.md`, `BDD3/SSLP/vorversuch_netz/NETZENTWURF.md` |
| Orakel-Labels, Spann-Tests (Lauf) | `BDD3/SSLP/netz_sslp/ORAKEL_LAUF.md`, `orakel_labels.py`, `spann_tests.py` |
