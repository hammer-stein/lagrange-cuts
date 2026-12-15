# Nachtlauf WS08: Grundlagen für den Netzbau (Plan, 15.12.2026, Entwurf zur Freigabe)

**Ziel:** Morgen soll feststehen, was trägt und was nicht, damit das Netz in einem Zug gebaut werden kann.
Grundlage sind `today/concept.md` §0–§4, die Funktionsanalyse (`analyse_funktion/BERICHT.md`,
`today/functionAna.md`) und die Läufe von Netz 2 (Freigabelauf, Lauf |S| = 200). Laufzeit höchstens 12 h. Gesteuert
wird der Lauf von Claude Code auf der WS08, mit Auswertungen zwischen den Blöcken und vorab festgelegten Regeln für
die Folgeläufe.

## Ausgangslage

| Befund | Quelle | Folge für die Nacht |
|---|---|---|
| σ zum Label ist durch Labelrauschen gedeckelt: Ein Neustart des Orakels weicht stärker ab als die Modelle | Analyse L6 | σ ist kein Maß mehr. Bewertung über Höhe und Online-Zeit |
| Höhe: Label 292/333 nahoptimal, Modelle 5–11/333; späte Vorschläge im Median 3–4× unter der erreichbaren Verletzung | Analyse L3 | Ein Höhenziel hat viel Luft |
| Weder q (Höhe nach Z3) noch ΣG hat online richtig vorhergesagt | Schritt 0, B3 | Erst ein Maß eichen, dann Varianten danach wählen; online prüfen |
| Höhe einzelner Cuts an y\* erklärt die B&C-Zeit nicht (Orakel 6,6 s gegen Netz 2 38 s bei gleicher Höhe) | Analyse L7 | Der Switch braucht gemessene Gesamtzeiten als Labels |
| Kipppunkt bei \|S\| = 200 (Orakel σ 0,1): bester Stand bei 1–1,5 % Lücke, ab 3 % wird B&C in 1 h meist nicht fertig | `kipppunkt/PROTOKOLL.md` | Keine Stände über 2 % Lücke |
| Netz 2 auf \|S\| = 200: Die Wirtsläufe liefen 3.600 s, 2 Instanzen enden über 2 % Lücke, 8 erreichen 1 %, 5 erreichen 0,5 % | Lauf `20261214-133813_s200_netz2` | Dichte Stände ohne neue Wirtsläufe aus `cuts.npz` |
| Bester der 3 Stände je Instanz gegen KP 0,5 %: gen 0,82, \|S\| = 200 0,96 | Rechnung 15.12. | Den Gewinn des Switch auf \|S\| = 200 erst mit dichten Ständen messen |
| y\* der gen-Instanzen und L_s-Cache je Zustand (`hist_daten`), Master je Aufruf (`n_master`, Cuts) liegen vor | `analyse_funktion/ystern`, `nlrb_daten/20261210-120044` | Höhe an y\*, Ersatzmodell und Mastergewinn ohne neue Pfadläufe |

## Was geklärt werden soll (nach concept.md)

| § | Frage | Block |
|---|---|---|
| 2 | Welches Offline-Maß sagt online voraus? Höhe an ŷ, an y\*, soft-min, q nach Z3, ΣG | M |
| 1 | Trainingsebenen: nur überwacht, überwacht + ohne Label, nur ohne Label | T |
| 2 | Ziel: Höhe an ŷ, soft-min über Punkte, soft-min + Mastergewinn; welche Punkte; τ | T |
| 1/2 | Reicht das Ersatzmodell aus dem Cache, oder braucht es MILPs im Training? | T |
| 1 | Hilft ein entrauschtes Label der überwachten Ebene? | T |
| 3 | Bringt Δ_j als Eingabe etwas? Ist Q̂ lernbar, auch in Differenzen? | Q |
| 1 | Erweiterungen aus den Netztypen 1, 4, 5, 6, 7 (Tabelle unten) | T, Q, S |
| 4 | Wie viel bringt der Switch? Welche online verfügbaren Größen sagen den Wechselpunkt voraus? | S |
| – | Trägt das beste neue Netz online? | O |

## Abdeckung der Netztypen (`today/netztypen-fuer-lambda-vorschlag.md`)

| Typ | Modifikation | In der Nacht | Begründung |
|---|---|---|---|
| 1 GNN bipartit | GNN unter dem Siegerziel | **T4, Zusatz** (SU-Sieger auf GNN, eine Faltung) | Zeigt, ob unter dem neuen Ziel die Graphstruktur (S3) zählt; Training etwa 1,5 h je Modell, deshalb nur eine Faltung |
| 2 Set Transformer | Netz 2 (Attention über Anlagen und Szenarien) | **Grundlage** aller Zellen | Nutzerentscheid |
| 3 Unrolling | – | nein | 17× teurer je Vorschlag, offline ohne Gewinn, Korrekturschritt lernt in 2 von 3 Faltungen nichts |
| 4 Sequenzmodell | a) λ der letzten zwei Cuts desselben Szenarios und ΔLB-Verlauf als Eingaben; b) GRU über die letzten k Aufrufe desselben Szenarios | **a in T1**, **b in T5 nur, wenn a das Leitmaß um ≥ 3 % verbessert** | a prüft billig, ob der Verlauf Information trägt (S6); b lohnt nur dann |
| 5 Unsicherheit | Ensemble aus 5 Saaten des SU-Siegers | **T6**: Kalibrierung (Rangkorrelation Streuung ↔ Höhenverlust je Zustand); Gating offline: Höhe, wenn nur bei Streuung unter dem Median vorgeschlagen und sonst Lbb-Verhalten angenommen wird; Streuung als Eingabe für den Switch (S2) | MC-Dropout nur als Gegenprobe am selben Netz (billig); Mixture-Density nein: Unter dem Höhenziel wählt das Netz selbst ein Element der Optimalmenge, die Mehrdeutigkeit stört dort nicht mehr |
| 6 Optimierungsschicht | Mastergewinn über die Duale des Master-LP (Hüllensatz, ohne Glättungsschicht) | **Ziel C in T1** | Ist Typ 6 als Trainingsverfahren; eine OptNet-Schicht mit Glättung erst, wenn C trägt, der Gradient aber zu dünn ist |
| 7 Q_s lernen | Q̂ als Lieferant: Δ_j aus Q̂, **Steigung ∇Q̂_s(ŷ) als Merkmal und als Startrichtung**, geschätzte Lücke für den Switch | **Q1, Q2**, Steigung in Q2 ergänzt | Nie als Verfahren (S7, keine Schranke) |
| – | Gradient Boosting als Referenz | nein | Diente dem Vergleich in σ; σ ist kein Maß mehr |

**Nicht in der Nacht:**
- Unrolling (Typ 3), Mixture-Density, OptNet mit Glättung, Gradient Boosting (Begründung oben).
- Stände über 2 % Lücke.

## Blöcke

Zeiten auf der WS08 (64 physische Kerne). Läufe mit Zeitmessung (S, O) laufen allein, Offline-Blöcke (M, T, Q)
gemeinsam.

### Block 0: Stand und Zeitprobe (20 min)

- Prüfen, ob `cuts.npz` vorhanden sind: 12 vom Lauf |S| = 200 (Netz 2) und 12 vom Freigabelauf (Netz 2), dazu
  `nlrb_daten`, `nlrb_labels`, `analyse_funktion/ystern` und die Endmodelle. Fehlen die `cuts.npz` von |S| = 200,
  entfällt S1 und rückt O nach vorn.
- **Zeitprobe:** Höhen-MILP für je 20 späte Zustände je Instanzgröße, am Label und an einem Netz-2-Vorschlag. Daraus
  legt der Orchestrator die Stichprobengrößen in T und M fest (Regel unten).

### Block S1: Gewinn des Switch und Labels (Zeitmessung, etwa 1,5 h)

`gesamtzeit.nachbnc` auf den `cuts.npz` von Netz 2, ohne neue Wirtsläufe.
- **Stände:**
  - Lücke 1,5 / 1,25 / 1 / 0,75 / 0,5 / 0,35 / 0,25 %, soweit erreicht;
  - KP 0,35 / 0,75 / 1,5 % als weitere Regel-Stände;
  - vorhanden sind schon KP 0,25 / 0,5 / 1 %.
- **Zeitsparende Kappung:** Das B&C-Limit je Stand ist T(KP 0,5 %) − Wirtszeit bis zum Stand + 60 s, höchstens 3.600 s.
  Ein Stand, der so nicht fertig wird, kann den bisherigen Stand nicht schlagen und gilt als „nicht besser“. Damit
  laufen alle Stände parallel; die Dauer ist durch die längste Kappung begrenzt.
- **Instanzen:**
  - \|S\| = 200, alle 12. Die zwei Instanzen über 2 % Lücke nur am Ende des Wirtslaufs, mit Limit 3.600 s;
  - gen12 aus dem Freigabelauf: B&C dort Sekunden, Stände wie oben plus KP-Gitter.
- **Ergebnis:**
  - Gewinn des Switch: SGM über alle Instanzen, je Instanz der beste Stand, geteilt durch KP 0,5 %;
  - Label je Aufruf: Wechselpunkt ja oder nein, mit log-linearer Interpolation zwischen den Ständen;
  - Tabelle der online verfügbaren Größen je Aufruf, für S2.

### Block M: Welches Offline-Maß sagt online voraus? (offline, etwa 1,5 h, parallel zu T und Q)

Arme mit bekannter Online-Zeit auf gen12:
- Orakel σ 0 / 0,1 / 0,3;
- K37, GNN + E3, Netz 2 ohne E3, Kern-Ridge;
- Lbb, nur bei q und ΣG.

**Maße:** auf 333 späten und 333 mittleren Zuständen, je Arm:
- exakte Höhe am Anker ŷ und Trefferquote (0 / 1 %);
- Höhe an y\*;
- soft-min der relativen Höhe über ŷ, y\* und ŷ_next;
- q nach Z3, wie online;
- ΣG über den rekonstruierten Master des Aufrufs.

Je Maß die Rangkorrelation zur Online-Wirtszeit und zur Gesamtzeit über die Arme. Die Online-Zeiten stammen aus dem
Freigabelauf und den Stufen 2 und 3. Weil die Läufe unter verschiedener Last liefen, werden sie über Lbb geeicht.

**Regel M (vorab):** Das Leitmaß für T ist das Maß mit der höchsten Rangkorrelation zur Gesamtzeit, wenn ρ ≥ 0,7.
Sonst gilt der mittlere Rang aus Höhe an ŷ und ΣG, und der Bericht vermerkt: „kein Maß sagt voraus“.

### Block T: Matrix aus Trainingsebenen und Zielen (offline, etwa 4 h)

Grundlage sind die Zustände aus `nlrb_daten` und die Faltungen F0–F2 wie im Training von Netz 1–3. Das Netz ist
Netz 2 (Szenario-Attention, Kern A–D + E7).

**T0 Datenbau (etwa 45 min):** je Trainingszustand die Punkte und ihr Q_s.
- **Punkte:**
  - ŷ;
  - y\* (aus `ystern`);
  - ŷ_next: der nächste Anker desselben Szenarios auf der Bahn;
  - p: der Kernpunkt, Mittel der Masterpunkte bis zum Aufruf.
- **Q_s:**
  - an binären Punkten per Szenario-MILP;
  - an p nur das relative Maß über die Orakelhöhe h\*(p), auf einer Teilmenge.

**T1 Matrix mit Ersatzmodell (etwa 2 h, 18 Trainings parallel):**

| Ebene \ Ziel | A: Höhe an ŷ | B: soft-min über ŷ, y\*, ŷ_next | B+p: wie B, plus Kernpunkt | C: B + κ·Mastergewinn |
|---|---|---|---|---|
| nur überwacht (Bezug) | Netz 2 vorhanden | – | – | – |
| überwacht, dann ohne Label (SU) | SU-A | SU-B | SU-Bp | SU-C |
| nur ohne Label (U) | U-A | U-B | – | U-C |
| überwacht auf entrauschtem Label (S′), dann ohne Label | S′ allein | S′U-B | – | – |

- **Ersatzmodell:** L_s(λ) ≈ min über den Cache der MILP-Lösungen z^k, ein oberes Modell. Je Epoche wird für einen Teil
  der Zustände das exakte MILP am aktuellen Vorschlag gerechnet, und seine Lösung kommt in den Cache („Nachschärfen“).
  So kann das Netz die Lücken des Caches nicht ausnutzen.
- **Ziel C:** Der Gradient von G kommt über die Duale des Master-LP am Aufruf; κ ∈ {0,3; 1} relativ zu den Skalen.
- **τ:** zwei Werte, 0,05 und 0,2, für B, innere Wahl auf den Lerninstanzen.
- **Entrauschtes Label S′:** je Zustand das λ mit kleinster Norm in der 1-%-Nahoptimalmenge, als LP über den Cache.
- **Verlauf als Eingabe (Typ 4, billig):** In der besten Zelle zusätzlich λ der letzten zwei Cuts desselben Szenarios
  und den ΔLB-Verlauf als Eingaben. Kein GRU, nur der Test, ob die Information trägt.

**T2 exakte Bewertung (etwa 45 min):** alle Zellen und Faltungen auf denselben 333 + 333 Zuständen wie M, mit den
Maßen aus M.

**Regel T (vorab):** Je Ebene (SU, U, S′U) gewinnt die Zelle mit dem besten Leitmaß; Gleichstand innerhalb von 2 %
entscheidet für das einfachere Ziel (A vor B vor B+p vor C). Ein Ziel „trägt offline“, wenn es das Leitmaß gegenüber
Netz 2 überwacht um ≥ 10 % verbessert, auf allen drei Faltungen in derselben Richtung.

**T3 Ersatzmodell gegen MILP (etwa 1 h, nur bei Zeit):** die zwei Sieger je 2 Epochen mit exaktem MILP weitertrainiert.
Der Abstand zeigt, ob das Ersatzmodell reicht.

**T4 GNN unter dem Siegerziel (Zusatz, etwa 1,5 h):** SU-Sieger mit dem GNN statt Netz 2, nur Faltung F0, gleiche
Bewertung. Ergebnis beschreibend: Liegt das GNN um ≥ 10 % besser, wird es morgen als Alternative mitgebaut.

**T5 GRU über den Verlauf (bedingt, etwa 45 min):** nur, wenn Typ 4a in T1 das Leitmaß um ≥ 3 % verbessert. Ein GRU über
die letzten k = 4 Aufrufe desselben Szenarios liefert einen Verlaufszustand als Zusatzeingabe in Netz 2.

**T6 Ensemble und Kalibrierung (etwa 45 min, Training parallel in T1):** 5 Saaten des SU-Siegers, nur F0–F2 wie
gehabt.
- Kalibrierung: Rangkorrelation zwischen der Streuung und dem exakten Höhenverlust je Zustand. „Kalibriert“ ab ρ ≥ 0,3.
- Gating offline: Höhe und Trefferquote, wenn nur bei Streuung unter dem Median vorgeschlagen wird.
- MC-Dropout (20 Durchläufe) am selben Netz als Gegenprobe.
- Der Mittelwert der 5 Saaten wird als eigene Zelle „Ensemble“ mitbewertet.

### Block Q: Δ_j und Q̂ (offline, etwa 1,5 h, parallel zu T)

- **Q1:** exaktes Δ_j (Anlage j umkippen, ganzzahliger Rekurs, n MILPs je Zustand) auf den 1.000 Analyse-Zuständen.
  Als Eingabe zu Kern-Ridge und Netz 2 überwacht, Bewertung mit dem Leitmaß.
  - **Regel Q:** Q2 nur, wenn Δ_j das Leitmaß um ≥ 5 % verbessert.
- **Q2:** etwa 20.000 Paare (y, Q_s(y)) aus Masterpunkten, y\* und gekippten Punkten; Q̂ je Szenario trainieren
  (Bauform a). Gemessen werden der Fehler auf Q_s und auf Δ_j sowie das Leitmaß mit Δ_j aus Q̂.
  Dazu die Steigung ∇Q̂_s(ŷ) (Typ 7): einmal als Merkmal, einmal als Startrichtung (λ_Start = −∇Q̂_s(ŷ), Höhe exakt).

### Block O: Online gen12 (Zeitmessung, etwa 2,5 h)

Arme mit Faltungsmodellen wie im Freigabelauf: Netz 2 überwacht, Sieger SU, Sieger U (falls verschieden: Sieger S′U),
Lbb; 4–5 Arme × 12 Instanzen. `cuts.npz` bleiben für S2 stehen.

**Regel O (vorab, Schwellen vom Nutzer zu bestätigen):** Ein Arm „trägt online“, wenn Arm / Netz 2 überwacht ≤ 0,90
in der Gesamtzeit bei KP 0,5 % und ≥ 7/12 schneller. Sonst „trägt nicht“, beschreibend mit Zerlegung.

### Block S2: Switch-Eingaben (offline, etwa 30 min, nach S1 und O)

- Je Aufruf die online verfügbaren Größen gegen das Label aus S1:
  - LB-Anstieg der letzten Aufrufe und Phasen;
  - KP;
  - Zahl der Cuts und Anteil der Szenarien ohne Cut;
  - Laufzeit;
  - geschätzte Lücke über Q̂, falls Q2 lief;
  - Streuung eines Ensembles aus 3 Netz-2-Saaten (Typ 5), die in T nebenbei trainiert werden.
- Logistische Regression und kleiner Baum, ausgewertet nach Instanzen geteilt (leave-one-instance-out).
- Gemessen wird die simulierte Gesamtzeit mit der gelernten Regel gegen KP 0,5 % und gegen den besten Stand.
- Dazu dichte Stände auf den `cuts.npz` der Online-Sieger aus O (gen, B&C Sekunden). Sie zeigen, ob sich der
  Wechselpunkt mit dem λ-Kopf verschiebt.

## Zeitplan und Steuerung

| Zeit | Block | Belegung |
|---|---|---|
| 0:00–0:20 | 0 | – |
| 0:20–1:50 | S1 | allein (Zeitmessung) |
| 1:50–6:30 | M, T0–T2, T6, Q | parallel, offline |
| 6:30–9:00 | O | allein (Zeitmessung) |
| 9:00–9:45 | S2 | offline |
| 9:45–11:30 | Zusatz nach Reihenfolge: T3, T4 (GNN), T5 (falls ausgelöst), Höhe auf \|S\| = 200 (Übertragung) | offline |
| 11:30–12:00 | Bericht | – |

**Was Claude Code auf der WS08 selbst entscheiden darf:**
- Stichprobengrößen aus der Zeitprobe: späte Trainingszustände so, dass T1 in 2 h passt, mindestens 1.500 je Faltung;
- Reihenfolge innerhalb eines Blocks; einen Zusatzblock überspringen, wenn der Zeitplan um > 30 min zurückliegt;
- abgestürzte Jobs einmal neu starten; Programmfehler beheben, wenn die Rechnung dieselbe bleibt (Eintrag in
  `KORREKTUREN.md`);
- die Sieger nach den Regeln M, T, Q und O bestimmen und die Folgeblöcke damit füttern.

**Was Claude Code nicht darf:**
- Regeln, Schwellen, Arme oder Ziele ändern;
- neue Zellen erfinden;
- Daten löschen (`cuts.npz` nie);
- Online- und Offline-Blöcke mischen.

**Protokoll:**
- `netz_sslp/nacht/STAND.md` je Block: Beginn, Ende, Ergebnis, angewandte Regel, Korrekturen;
- Commit nach jedem Block; Push nach Freigabe durch den Nutzer (siehe unten).

**Bericht für morgen:** `netz_sslp/nacht/BERICHT.md` mit einer Tabelle „trägt / trägt nicht / offen“ je Frage aus der
Tabelle oben und einem Bauvorschlag für das Netz: Ebenen, Ziel, Punkte, Eingaben, Switch-Eingaben.

## Vorbereitung auf dem Mac (vor dem Start)

| Teil | Neu oder vorhanden | Aufwand |
|---|---|---|
| S1: `nachbnc` um Lückenstände und die Kappung erweitern | Werkzeug vorhanden | klein |
| M: Höhe exakt (`analyse_funktion`), q und ΣG (`schritt0`), Korrelation | weitgehend vorhanden | mittel |
| T: Ersatzmodell mit Nachschärfen, soft-min, G-Gradient, S′-Label, Training in `netz13_torch` | neu | groß |
| Q: Δ_j, Q-Paare, Q̂ | neu | mittel |
| O: Arme für neue Modelle in `gesamtzeit.lauf` | Muster vorhanden | klein |
| S2: Merkmale je Aufruf, Regel-Simulation | neu | mittel |
| Auftrag `AUFTRAG_NACHT.md` mit Regeln und Rauchtests | neu | mittel |

Jeder Teil bekommt einen kurzen Rauchtest auf dem Mac (Minuten, eine 20-Anlagen-Instanz). Gestaffelt geht es auch:
S1 braucht fast keinen neuen Code und kann zuerst los. Der Orchestrator holt T, Q und O per `git pull` vor ihrem Block.
