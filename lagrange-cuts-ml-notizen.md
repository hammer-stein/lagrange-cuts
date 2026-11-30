# Lagrange-Cuts mit laufendem Mittelwert – Modell

Stand: 22.10.2026, nach Lauf 014 (Bausteinlauf im Auftrag des Nutzers: Suchprofil B0.0, etablierte Klassen statt eigener SSLP-Varianten; Lauf 013: neue Säule S0, Messlatte LP → SB, Referenzen) · Grundlage: erstes Exposé **mit Nachtrag** (`neural_lagrangian_cuts/overleaf/main.pdf`; `lagrange_cuts_ml.pdf` im Projektordner ist die ältere Fassung ohne Nachtrag) und Code `neural_lagrangian_cuts` (`hybrid.py`, `lagr_benders.py`, `RESULTS.md`)

**Aufbau.** Die Datei ist nach **Säulen** (S0–S5) und **Bausteinen** (B<Säule>.<Nummer>) gegliedert, siehe `ablauf.md`, Regel R8. Säulen sind die tragenden Konzepte, Bausteine ihre Ausgestaltung. Jeder Baustein hat einen Status: **aktiv** (gehört zum Modell) oder **Alternative** (darf in Bausteinläufen getestet und getauscht werden). Grundlegend andere Ansätze stehen in `conceptpool.md` (K1 Gedächtnis-Cut, K2 Punkte statt Multiplikatoren, K3 A per Gedächtnis-LP). Referenzen stehen in Klammern beim jeweiligen Baustein, vollständig unter „Literatur“.

**Ziel.** Der spätere Beitrag ist ein **Netz**, das Steigungen vorschlägt. A und B dürfen deshalb auf bekannten Verfahren aufbauen; sie sind die Grundlage, auf der das Netz arbeitet, und die Messlatte, die es schlagen muss.

**Fokus.** Zuerst **S0**: in der Literatur eine **etablierte** Klasse finden (Suchprofil B0.0), auf der die billige Steigung aus dem LP-Dual (SB-Cut) den besten Lagrange-Cut verfehlt und bessere Steigungen Iterationen sparen. Auf dem bisherigen SSLP ist das nicht so (Nachtrag des ersten Exposés; `RESULTS.md`, Test 2a/2b). Erst auf einer Klasse, die S0 besteht, werden A und B implementiert und mit der Messlatte **LP → SB** verglichen. A ersetzt nur den Cut am Anker, B nur den Cut bei x^k. Beide kosten höchstens 5 MIPs pro Aufruf und geben genau einen Cut pro Szenario in den Master. Alles, was dafür nicht nötig ist, steht auf **Alternative**. Was genau zu bauen ist, steht im Abschnitt „Minimalumsetzung“.

---

## Säulen auf einen Blick

| Säule | Kernaussage |
|---|---|
| **S0 Einsatzklasse** | Gesucht wird in der Literatur eine etablierte Klasse, auf der gesuchte Multiplikatoren deutlich mehr bringen als SB (Suchprofil B0.0). Vor jeder Methode misst dann ein exaktes Orakel, ob bessere Steigungen als die des SB-Cuts Iterationen sparen. A, B und das Netz werden nur auf einer Klasse mit diesem Spielraum gebaut. Kommt zeitlich vor S1–S5. |
| **S1 Benders mit laufendem Mittelwert** | Multi-Cut-Benders; Cuts am laufenden Mittelwert der Master-Vorschläge, Rückfall auf Cuts bei x^k, wenn diese nicht trennen. Messlatte ist die Phasenfolge LP → SB. |
| **S2 Zertifikat** | Jeder Achsenabschnitt und jede Schranke kommt aus einem zertifizierten Wert. Jeder Cut ist gültig, LB und UB sind exakte Schranken. |
| **S3 Gedächtnis** | Jeder im Lauf ausgewertete Punkt bleibt mit einer oberen Kostenschätzung erhalten und steht allen späteren Cuts zur Verfügung. |
| **S4 Anker-Cut (A)** | Im Anker-Generator sucht ein kurzes Bundle-Verfahren die Steigung am laufenden Mittelwert. Es startet warm beim besten bisherigen Cut des Szenarios und hat alle Gedächtnispunkte in seinem Modell. |
| **S5 Kernpunkt-Cut (B)** | Im Rückfall: ein Cut, der bei x^k straff gehalten wird. Er startet nie zu steil in Richtung Kernpunkt und wird durch Prüfen und gezieltes Steilermachen gültig. |

Minimalumsetzung, Testplan und offene Fragen sind keine Säulen.

---

## Notation

| Symbol | Bedeutung |
|---|---|
| x, x^k | Erststufenentscheidung (Server offen), Master-Vorschlag in Runde k (binär) |
| Q_s(x) | Folgekosten von Szenario s |
| θ_s, θ^k_s | Variable des Masters für Q_s; ihr Wert in Runde k |
| Cut (μ, b) | θ_s ≥ μ⊤x + b mit Steigung μ und Achsenabschnitt b |
| v_s(μ) = min_z [Q_s(z) − μ⊤z] | bester Achsenabschnitt zur Steigung μ (ein MIP über die Kopie z); v̲ = ObjBound ≤ v_s(μ) |
| Q_s^lb(x^k), Q̄_s(x^k) | untere (ObjBound) und obere (zulässige Kosten) Schranke aus der Auswertung bei x^k |
| x̂ | Anker: laufender Mittelwert (x^1 + … + x^k)/k |
| x° | Kernpunkt in B: x° = 0,9·x̂ + 0,05·**1** |
| (z_i, q̄_i) | Gedächtnis eines Szenarios: binäre Punkte mit zulässigen Kosten q̄_i ≥ Q_s(z_i) |
| m(μ) | Bundle-Modell in A: m(μ) = min_i [q̄_i + μ⊤(x̂ − z_i)] |
| μ̂, b̂, D̂ | Zentrum des Bundles in A, sein Achsenabschnitt und seine zertifizierte Höhe D̂ = μ̂⊤x̂ + b̂ |
| t, β | in B: Zielwert t = Q_s^lb(x^k) und vorgeschlagener Achsenabschnitt β = t − μ⊤x^k |
| d | d_j = 2x^k_j − 1 (+1 für offene, −1 für geschlossene Server von x^k) |
| K, tol | höchstens K = 5 MIPs pro Aufruf (A und B gleich); tol relativ wie in `lagrangian_dual`: 10⁻⁷ · max(1, \|Wert\|) |
| μ_LP | LP-Dual der Kopie-Bedingung z = p in der LP-Relaxation des Szenarios bei p; Steigung von LP- und SB-Cut |
| LP_s(p), SB_s(p), L_s(p) | Höhe bei p von LP-Cut, SB-Cut (Steigung μ_LP, Achsenabschnitt v_s(μ_LP) mit binärer Kopie) und bestem Lagrange-Cut mit binärer Kopie; LP_s ≤ SB_s ≤ L_s |
| μ*_s(p) | Steigung des besten Lagrange-Cuts bei p (Orakel in S0) |
| σ(p) | Spielraum der Steigung bei p: Σ_s p_s [L_s(p) − SB_s(p)] / Skala (S0) |

---

## S0 Einsatzklasse: Spielraum, wo SB die Steigung verfehlt

**Säule.** A, B und das Netz verbessern die **Steigung** eines Cuts. Das lohnt nur, wenn der SB-Cut mit der billigen Steigung μ_LP deutlich unter dem besten Lagrange-Cut liegt **und** bessere Cuts Iterationen sparen. Den Achsenabschnitt verbessert schon der SB-Cut mit einem MIP (Zou, Ahmed, Sun 2019). Auf dem bisherigen SSLP gibt es keinen solchen Spielraum: An x* und seinen Nachbarn war SB in 76 von 80 Fällen der höchste Cut und straff, und alle Generatoren mit stetiger Kopie brauchen etwa gleich viele Iterationen (Median 64–68; `RESULTS.md`, Test 2a/2b). Deshalb wird **vor** jeder Methode die Klasse gewählt, und zwar unter etablierten Klassen der Literatur, nicht durch eigenes Ausprobieren. Ein exaktes Orakel misst dann, wie viel ein idealer Steigungsgenerator gegenüber SB gewinnt. Dieser Spielraum ist zugleich die Obergrenze für das Netz: Ein Netz mit einem Prüf-MIP pro Cut kostet so viel wie SB und gewinnt genau dann, wenn bessere Steigungen Iterationen sparen.

**Bausteine**
- **B0.0 Suchprofil** (aktiv): Was die Literaturrecherche sucht. Eine Klasse kommt in Frage, wenn sie alle Pflichtkriterien erfüllt.
  - *Pflicht 1, Struktur:* zweistufiges stochastisches ganzzahliges Programm mit **binärer erster Stufe** und relativ vollständigem Rekurs. Grund: S1–S5 setzen einen binären Master, die binäre Kopie (B2.5) und binäre Gedächtnispunkte (S3) voraus und kennen keine Zulässigkeits-Cuts.
  - *Pflicht 2, etabliert:* öffentliche Instanzen oder ein dokumentierter Generator, verwendet in mindestens einer begutachteten Arbeit zu Benders- oder Lagrange-Verfahren (z. B. SIPLIB, Instanzen auf Basis der OR-Library).
  - *Pflicht 3, Spielraum der Steigung:* Eine Arbeit berichtet auf dieser Klasse, dass Lagrange-Cuts mit gesuchten Multiplikatoren deutlich mehr Lücke schließen als Cuts mit der Steigung des LP-Duals. Deutlich heißt: Sie schließen mindestens die Hälfte der Lücke, die SB übrig lässt. Stärkster Beleg ist ein direkter Vergleich mit SB (oder mit Cuts bei festgehaltenen Benders-Multiplikatoren); ein Vergleich nur mit Benders- oder LP-Schranken ist ein schwächerer Beleg.
  - *Pflicht 4, teure Suche:* Die Multiplikatorsuche kostet dort ein Vielfaches eines SB-Cuts (Zeit oder Zahl der Subproblem-Lösungen). Grund: Nur dann hat ein Netz, das die Steigung vorschlägt, etwas einzusparen.
  - *Wünschenswert:* (a) Bekannt ist, **wo** der Spielraum liegt: an gebrochenen Masterpunkten, also am Anker (A), oder an binären Punkten (B). Bei stetiger zweiter Stufe ist der Benders-Cut an binärem x^k schon exakt, B hat dann keinen Spielraum. (b) Es gibt kleine Instanzen (bis etwa 12 Erststufenvariablen) für das exakte Orakel (B0.2) und große, auf denen die extensive Form nicht in Minuten lösbar ist. (c) Ein Szenario-MIP dauert höchstens Sekunden (B0.7). (d) Viele Instanzen oder ein Generator, als Trainingsdaten für das Netz (B0.8).
  - *Nicht gesucht:* Klassen, auf denen billigere Cuts nachweislich reichen (SSLP: Test 2b; Bansal, Küçükyavuz 2024). Gemischt-ganzzahlige oder ganzzahlige erste Stufe (z. B. DCAP) nur als Alternative V5. Mehrstufige Klassen (z. B. Erzeugungsausbau, Unit Commitment) erst als spätere Erweiterung; Belege von dort zählen nur als Hinweis. Arbeiten, die nur Bundle gegen Subgradient vergleichen, zeigen keinen Spielraum der Steigung; sie zählen nur für die Wahl des Suchverfahrens.
  - *Je Kandidat festhalten:* Klasse und Instanzquelle; Struktur (Stufe 1, Stufe 2, Rekurs); verglichene Cuts und Löser des Lagrange-Duals; berichtete Lücken für Benders/LP, SB und Lagrange und wo gemessen (Wurzel bzw. gebrochen, binär); Kosten der Suche; Instanzgrößen; erfüllte Pflichtkriterien; im Volltext geprüft ja/nein.
  - *Vorläufige Kandidaten* (nur Abstracts und Auszüge, 22.10.2026; `literatur-klassen-lagrange.md` im Projektordner): stochastische kapazitierte Standortplanung (CFL-S), stochastische Netzwerk-Interdiktion (SNIP), Fixkosten-Mehrgüter-Netzwerkdesign (FMCND) nach Rahmaniani et al. (2020) und Chen, Luedtke (2022). Zu bestätigen in der Recherche.
- **B0.1 Klassen** (aktiv: etablierte Klassen nach B0.0, dazu V0 als Eichung des Orakels; Alternativen: eigene SSLP-Varianten V1–V4 nur zum Verständnis des Mechanismus, V5, Kombinationen). Die SSLP-Varianten setzen auf SSLP nach Ntaimo und Sen (2005) auf. Jede greift an einer Stelle an, an der das LP-Dual heute richtig liegt:
  - *V0 Referenz* (aktiv, Eichung): SSLP(10, 30, 5) wie bisher, Seeds 100–107 (Erlös = Nachfrage, `cap_factor` 1,5). Erwartet: kein Spielraum an binären Ankern. An gebrochenen Ankern mit binärer Kopie ist er offen; V0 beantwortet damit auch die Frage, was die binäre Kopie allein bringt.
  - *V1 Erlös ≠ Nachfrage* (Alternative): q_ij und d_ij unabhängig ziehen. Heute bringt jeder Kunde genau 1 Erlös pro Kapazitätseinheit, deshalb bepreist das LP Kapazität richtig. Mit verschiedenen Verhältnissen verteilt das LP Kunden gebrochen nach dem besten Verhältnis, das ganzzahlige Problem nicht.
  - *V2 Knappe Kapazität* (Alternative): `cap_factor` 1,0 statt 1,5. Packverluste werden groß und hängen von der Kombination offener Server ab.
  - *V3 Fixkosten im Szenario* (Alternative): binäres w_j („Server im Szenario in Betrieb“) mit Kosten f_j, Kapazität u·w_j statt u·z_j, dazu w_j ≤ z_j; Überlauf y0_j bleibt (vollständiger Rekurs). Startwert f_j = 0,5·c_j; prüfen, dass w in x* nicht in allen Szenarien gleich ist. Das ist die klassische schwache Big-M-Relaxation aus Fixkosten-Netzwerkdesign und Standortplanung (vgl. die Testklassen bei Rahmaniani et al. 2020).
  - *V4 Wechselwirkung* (Alternative): Server j arbeitet nur, wenn ein Hub h(j) offen ist (w_j ≤ z_h(j)). Q ist dann nicht mehr separabel in den x_j.
  - *V5 Ganzzahlige Erststufe* (Alternative): Kapazitätsmodule 0–3 wie Test 1, DCAP-artig (Ahmed, Garcia 2003). Spielraum ist dort schon gezeigt (Test 1: lineare Cuts lassen 2,1–7,0 % Lücke), braucht aber Binärexpansion und trifft auf ReLU-Lagrange-Cuts (Deng, Xie 2024; Bansal, Küçükyavuz 2026).
  - *Kombinationen* (Alternative): nur, wenn keine einzelne Variante etwas zeigt.
- **B0.2 Exaktes Orakel** (aktiv: Enumeration, wo die erste Stufe klein genug ist, etwa m ≤ 12; sonst Bundle mit Start bei μ_LP und langen Zeitlimits als Referenz). Beschrieben für m = 10: Q_s(z) wird für alle 1 024 binären z und alle Szenarien einmal gelöst (MIPGap 10⁻⁹, ohne Zeitlimit), also 5 120 kleine MIPs je Instanz. Gespeichert werden die untere Schranke Q_s^lb(z) (ObjBound) und die zulässigen Kosten nach B2.2. Orakel-Cuts für die Läufe in B0.5 werden mit Q_s^lb(z) gerechnet, damit sie nach S2 gültig bleiben. Daraus folgt ohne weiteres MIP:
  - der SB-Achsenabschnitt mit binärer Kopie v_s(μ) = min_z [Q_s(z) − μ⊤z] als Tabellenminimum,
  - der beste Lagrange-Cut L_s(p) = max μ⊤p + β s.t. μ⊤z + β ≤ Q_s(z) für alle binären z, ein LP. Das ist das Gedächtnis-LP aus K3 mit vollständigem Gedächtnis, also der Wert der konvexen Hülle von Q_s über die binären Punkte; dual ist es der Dantzig-Wolfe-Master über alle Pläne (Dantzig, Wolfe 1960).

  Wie der Spieltest (8 Standorte, 256 Pläne), nur in SSLP-Größe.
- **B0.3 Anker** (aktiv): Punkte aus der Trajektorie der Basis LP → SB mit binärer Kopie (`hybrid.py`), jede fünfte Runde, je x^k (binär) und x̂ (gebrochen), wie im Vortest von Lauf 002. Dazu x* und vier Nachbarn wie in Test 2a.
- **B0.4 Spielraum am Cut** (aktiv, Filter): σ(p) je Anker, getrennt nach binären und gebrochenen Ankern; Skala wie in Test 2a, |c⊤x*| + Σ_s p_s |Q_s(x*)|. An binären Ankern ist L_s = Q_s (Zou, Ahmed, Sun 2019); σ misst dort, wie weit SB nicht straff ist. Dazu der Anteil ρ = Σ(L − SB) / Σ(L − LP): Welcher Teil der Lücke des LP-Cuts liegt in der Steigung statt im Achsenabschnitt?
- **B0.5 Spielraum im Lauf** (aktiv): Benders nach S1 mit Phasen LP → X, vier Läufe je Instanz (Generator am Anker / bei x^k). Orakel-Cuts kosten kein MIP; gezählt werden Iterationen.

  | Lauf | Frage |
  |---|---|
  | SB / SB | Basis |
  | Orakel / SB | Spielraum am Anker (A, Netz am Anker) |
  | SB / Orakel | Spielraum bei x^k (B, Netz bei x^k) |
  | Orakel / Orakel | gesamter Spielraum |

  Orakel am Anker: der Cut L_s(x̂) mit Steigung μ*_s(x̂). Orakel bei x^k: unter allen bei x^k straffen Cuts der höchste am Kernpunkt x° (dasselbe LP mit der Gleichung μ⊤x^k + β = Q_s(x^k)), also der Magnanti–Wong-Cut über alle binären Punkte (Magnanti, Wong 1981).
- **B0.6 Entscheidung** (aktiv; Schwellen vor dem Rechnen festgelegt; Alternative: andere Schwellen mit Begründung): Eine Klasse ist **geeignet**, wenn auf mindestens 6 von 8 Instanzen Orakel / Orakel mindestens 25 % weniger Iterationen braucht als SB / SB oder SB / SB nicht zertifiziert. In B0.5 gehen nur Klassen, deren Median von σ bei binären oder gebrochenen Ankern mindestens 0,1 % der Skala beträgt (wie die Schwelle im Vortest von Lauf 002). Bei mehreren geeigneten Klassen gewinnt die, die das Suchprofil (B0.0) am besten erfüllt. Ist keine geeignet, geht es zurück zur Recherche. Das Ergebnis „kein Spielraum“ auf einer Klasse ist ein Negativergebnis für A, B und das Netz auf genau dieser Klasse.
- **B0.7 Kosten eines MIPs** (aktiv, nur Messung): Median der Laufzeit eines Szenario-MIPs je Klasse (heute grob 0,05–0,1 s). Je teurer ein MIP, desto eher spricht ein Spielraum für das Netz (ein MIP pro Cut) statt für A (bis zu 5).
- **B0.8 Trainingsdaten** (Alternative, Ausblick Netz): Die Orakel-Steigungen μ*_s(p) an den Ankern sind Trainingsziele, μ_LP ist ein kostenloses Merkmal. Naheliegend: Das Netz lernt die Korrektur μ* − μ_LP. Ist μ* nicht eindeutig, wird eine normierte Wahl gebraucht (Füllner, Sun, Rebennack; Bansal, Küçükyavuz 2026). Vorhersage von Lagrange-Multiplikatoren: Demelas et al. (2024); gelernte Duale mit Zertifikat in Benders: Guan et al. (2026).

**Ergebnisse**
- Bisher nur V0 mit stetiger Kopie (Test 2a/2b): kein Spielraum an binären Ankern; an gebrochenen Ankern fallen LP-Cut und Lagrange-Cut zusammen. Mit binärer Kopie liegen Cuts am gebrochenen Anker deutlich über dem LP-Cut (Vortest Lauf 002), verglichen wurde aber nicht mit SB bei binärer Kopie. Der Spielraum σ ist damit noch für keine Variante gemessen.

---

## S1 Benders mit laufendem Mittelwert

**Säule.** Multi-Cut-Benders (Benders 1962; Multi-Cut nach Birge, Louveaux 1988) wie in `hybrid.run_hybrid` mit dem laufenden Mittelwert als Anker. Der Mittelwert ist ein adaptiver Ersatz für den Kernpunkt, verwandt mit Papadakos (2008), der statt eines echten Kernpunkts auch andere Punkte zulässt; Cuts abseits von x^k sind die Idee von Magnanti und Wong (1981). Pro Runde k:
1. Master lösen: x^k, θ^k, untere Schranke LB = ObjBound des Masters.
2. Q_s(x^k) für alle s auswerten: Q_s^lb(x^k) ≤ Q_s(x^k) ≤ Q̄_s(x^k); UB aus den Q̄. Der Punkt x^k kommt ins Gedächtnis.
3. Anker x̂ = Mittelwert(x^1 … x^k).
4. Je Szenario ein Cut am Anker (Anker-Generator: SB oder A; in S0 auch Orakel).
5. Trennen die Anker-Cuts (x^k, θ^k) nicht, also Σ_s p_s · max(0, μ_s⊤x^k + b_s − θ_s^k) ≤ 10⁻⁵ · Skala: je Szenario ein Cut bei x^k (x^k-Generator: SB oder B; in S0 auch Orakel).
6. Nächste Runde.

**Bausteine**
- **B1.1 Generatoren** (aktiv: Phasen LP → SB aus `hybrid.py` mit binärer Kopie; Alternative: eine Phase Bundle wie im ersten Exposé, B1.3): Basis und Messlatte ist LP → SB. Die LP-Phase (klassischer Benders-Cut, kein MIP) läuft bis zu ihrem Fixpunkt, danach SB (Zou, Ahmed, Sun 2019). A ersetzt in der SB-Phase nur den Cut am Anker, B nur den Cut bei x^k. Billige Cuts zuerst, teure erst bei Bedarf, ist auch die Logik der Phasen in der Benders Dual Decomposition (Rahmaniani et al. 2020) und des Wechselkriteriums in SDDmiP.jl (Bansal, Küçükyavuz 2026).
- **B1.2 Abbruch und Toleranzen** (aktiv, wie im ersten Exposé und im Code): UB − LB ≤ 10⁻⁵ · Skala mit Skala = max(1, |c⊤x^k| + Σ p_s |Q̄_s(x^k)|); 5 s pro MIP; höchstens 200 Iterationen oder 45 Minuten pro Lauf.
- **B1.3 Bundle des ersten Exposés** (Alternative, nur historischer Bezug): `lagrangian_dual` mit bundle_max = 8, also höchstens 9 MIPs (Startauswertung plus 8). Startzentrum am Anker: μ der Vorrunde; bei x^k: das gerade berechnete Anker-μ. In den Master kommt nur der Cut des Zentrums. Laut Nachtrag des ersten Exposés lag sein Aufwand am Startpunkt: Mit Start bei μ_LP hört es an binären Punkten nach einem MIP auf.
- **B1.4 Steiler Cut A′** (Alternative, im Vergleich aus): θ_s ≥ Q_s^lb(x^k) − M·(Zahl der Abweichungen von x^k), M = max(0, Q_s^lb(x^k) − θ_min) mit der bekannten unteren Schranke θ_min für Q_s. Kein Solve, gültig an binären x (Integer-L-Shaped-Cut, Laporte, Louveaux 1993).

**Bezugswerte.** Messlatte LP → SB (stetige Kopie, `results/test2b_hybrid.jsonl`): 8 von 8 zertifiziert, Median 22 s (13–46 s; `RESULTS.md` nennt 26 s, die Rohdaten ergeben 22 s), 398 MIPs pro Lauf, davon rund 50 für Cuts und der Rest Auswertungen von Q, Median 64,5 Iterationen. Wer gegen LP → SB gewinnen will, muss Iterationen sparen. Historisch, nicht als Messlatte: erstes Exposé (Bundle B1.3, `results/main_v2_m10n30S5.jsonl`, mean@5): 7 von 8, Median 11 Minuten, 5 600 bis 14 500 Solves.

---

## S2 Zertifikat

**Säule.** Achsenabschnitte und Schranken kommen nur aus zertifizierten Werten: untere Schranken der Solver (ObjBound) für Cuts und LB, zulässige Lösungen für UB und Gedächtnis. Damit ist jeder Cut gültig, auch nach Zeitlimit. Ungenaue, aber gültige Cuts in Benders: Zakeri, Philpott, Ryan (2000); Gültigkeit eines Lagrange-Cuts für jede Steigung aus schwacher Dualität: Carøe, Schultz (1999), Zou, Ahmed, Sun (2019).

**Bausteine**
- **B2.1 Cut aus einem MIP** (aktiv): Ein MIP bei μ (5 s) liefert ObjBound = v̲ und einen Punkt z mit zulässigen Kosten. Achsenabschnitt immer höchstens v̲; bei einem Vorschlag β ist er min(β, v̲). ObjVal nie als Achsenabschnitt.
- **B2.2 Zulässige Kosten** (aktiv, seit Lauf 002 im Code): Die Kosten eines Punkts werden aus der gerundeten Zuordnung und dem nötigen Überlauf neu berechnet (`last_incumbent_cost`). Rohe ObjVal können wegen Machbarkeitstoleranzen geringfügig zu niedrig sein (Seed 101: 821,59993 statt 821,6).
- **B2.3 Master-LB aus ObjBound** (aktiv, seit Lauf 002 im Code): Ein Status OPTIMAL lässt bei positiver MIP-Toleranz eine Restlücke zu.
- **B2.4 Straffheit bei x^k nur bis Q_s^lb** (aktiv): „Straff bei x^k“ heißt immer: Wert t = Q_s^lb(x^k).
- **B2.5 Binäre Kopie** (aktiv für alle neuen Läufe: Basis, A, B; die stetige Kopie wie im Code steckt nur in den vorhandenen Läufen des ersten Exposés): z ∈ {0,1}^m statt [0,1]^m. Der Master kennt nur binäre x, deshalb genügt Gültigkeit an binären Punkten. MIPs liefern dann binäre Punkte, die ins Gedächtnis passen, und die Reparatur in B arbeitet mit ihnen. Ein gemeinsamer Kopiebereich für Basis, A und B trennt den Effekt der Methode vom Effekt der Kopie. Mit binärer Kopie sind Lagrange-Cuts an binären Punkten straff (Zou, Ahmed, Sun 2019); Chen und Luedtke (2022) halten die Kopie ebenfalls in der ganzzahligen Menge; Rahmaniani et al. (2020) zeigen, dass schon die Ganzzahligkeit der Kopie Cuts an gebrochenen Punkten stärkt, sogar bei LP-Rekurs.

---

## S3 Gedächtnis

**Säule.** Jeder Punkt, an dem das Subproblem eines Szenarios im Lauf gelöst wurde, bleibt mit seinen zulässigen Kosten erhalten. Der Achsenabschnitt v_s(μ) hängt nicht vom Zielpunkt ab, deshalb gilt diese Information dauerhaft: Jeder gültige Cut liegt an jedem Gedächtnispunkt höchstens bei q̄_i. Dasselbe Prinzip nutzen Chen und Luedtke (2022): Sie speichern die Lösungen aller Aufrufe und bauen daraus ein oberes Modell für die Cut-Erzeugung.

**Bausteine**
- **B3.1 Inhalt** (aktiv): Punkte aus den Auswertungen bei x^k und aus jedem MIP (SB, A, B), dazu die Startmenge. Ein Gedächtnis je Szenario. Doppelte Punkte: kleinster Wert. Keine LP-Lösungen.
- **B3.2 Startmenge** (aktiv): einmal pro Instanz und Szenario „alle Server zu“ und „alle Server offen“. Der Anker ist das Mittel der gespeicherten x^1 … x^k, der Kernpunkt x° zusätzlich der beiden Startpunkte. Deshalb sind das Modell in A und das LP in B nach oben beschränkt: Anker und Kernpunkt sind konvexe Kombinationen von Gedächtnispunkten (die Startpunkte allein reichen dafür nicht). Chen und Luedtke (2022) sichern die Beschränktheit ähnlich, mit einer Startlösung bei vollständiger Information.
- **B3.3 Ebenen für A** (aktiv): Wegen v_s(μ) ≤ q̄_i − μ⊤z_i liegt der beste Cut zur Steigung μ am Anker höchstens bei q̄_i + μ⊤(x̂ − z_i). Das Minimum über alle Punkte ist das Bundle-Modell m(μ). Es enthält dieselben Ebenen wie das Modell im Code, nur aus dem ganzen Lauf statt aus einem Aufruf. Das ist das Schnittebenen-Modell der konkaven dualen Funktion (Kelley 1960); sein Maximum ist das Gedächtnis-LP aus K3, dual der eingeschränkte Dantzig-Wolfe-Master über die gespeicherten Punkte.
- **B3.4 Bedingungen für B** (aktiv): Ein bei x^k straffer Cut t + μ⊤(x − x^k) ist an Punkt z_i nur dann zulässig, wenn μ⊤(z_i − x^k) ≤ q̄_i − t.

---

## S4 Anker-Cut (A)

**Säule.** Der Anker-Generator sucht je Szenario die Steigung am laufenden Mittelwert x̂ mit einem **kurzen Bundle-Verfahren** wie im ersten Exposé (proximales Bundle-Verfahren, Kiwiel 1990), mit zwei Änderungen:
- **Warmstart:** Das Bundle startet beim bisherigen Cut dieses Szenarios, der am neuen Anker am höchsten liegt.
- **Gedächtnis im Modell:** Das Bundle-Modell enthält von Anfang an alle Gedächtnispunkte, nicht nur die Punkte dieses Aufrufs.

Dazu kommt als Baustein die Grenze von 5 statt 9 MIPs. Das ist Konzept A aus dem Testplan vom 19.10. mittags. Die Fassung, in der ein LP über das Gedächtnis das Bundle ersetzt, steht in `conceptpool.md` (K3).

**Bausteine**
- **B4.1 Warmstart** (aktiv; Alternativen: μ der Vorrunde wie im ersten Exposé, LP-Dual am Anker, Netz): Zentrum (μ̂, b̂) ist der Cut dieses Szenarios im Master, der am neuen Anker am höchsten liegt. Seine Höhe D̂ ist zertifiziert, also kein MIP. In der ersten Runde gibt es noch keinen Cut: μ̂ = 0, b̂ aus einem MIP. In der Basis LP → SB stehen am Anker schon LP- und SB-Cuts im Master; der Warmstart ist dann mindestens so hoch wie der Start beim LP-Dual. Bezüge:
  - *Bester vorhandener Cut:* Wiederverwendung früherer Cuts und Lösungen über Aufrufe hinweg wie bei Chen und Luedtke (2022), die die Multiplikatoren zudem auf den Raum früherer Benders-Cuts einschränken.
  - *LP-Dual am Anker* (Alternative): Start bei μ_LP ist der SB-Cut (Zou, Ahmed, Sun 2019). Die Benders Dual Decomposition startet genau so und verbessert die Multiplikatoren danach mit stabilisierten Schnittebenen nahe dem Start (Rahmaniani et al. 2020). Laut Nachtrag des ersten Exposés ist dieser Start auf SSLP an binären Punkten schon optimal.
  - *μ der Vorrunde* (Alternative): Start des ersten Exposés (B1.3); laut Nachtrag die Ursache seiner Kosten.
  - *Netz (Heißstart):* Das Netz schlägt μ am Anker vor. Runde 1: ersetzt μ̂ = 0 ohne Mehrkosten. Später: 1 MIP für das Netz-μ; Zentrum wird, was am Anker höher liegt (Netz-Cut oder bester vorhandener Cut). Nie schlechter als ohne Netz, der Einfluss klingt von selbst ab; das MIP liefert einen Gedächtnispunkt. Vorhergesagte Multiplikatoren als Warmstart abstiegsbasierter Lagrange-Verfahren: Demelas et al. (2024).
- **B4.2 Bundle-Modell** (aktiv; Alternative: nur die Punkte dieses Aufrufs wie im Code): m(μ) aus allen Gedächtnispunkten (B3.3; vgl. das obere Modell aus gespeicherten Lösungen bei Chen, Luedtke 2022).
- **B4.3 Schritt** (aktiv): μ = argmax_μ m(μ) − ‖μ − μ̂‖² / (2τ), ein kleines QP, der proximale Schritt nach Kiwiel (1990). τ wie in `lagrangian_dual`: Start 0,1·q0·u bei jedem Aufruf.
- **B4.4 Prüfung und Zentrum** (aktiv, Regeln wie im Code): MIP bei μ; der Punkt kommt ins Gedächtnis, der Cut (μ, v̲) liegt am Anker bei D = μ⊤x̂ + v̲. Serious Step, wenn D ≥ D̂ + 0,1·(m(μ) − D̂): (μ̂, b̂, D̂) ← (μ, v̲, D), τ ← 1,5·τ. Sonst τ ← τ/1,5. Serious- und Null-Step-Test nach dem üblichen Schema proximaler Bundle-Verfahren (Kiwiel 1990); weil v̲ nur eine Schranke ist, arbeitet das Bundle mit einem ungenauen, aber gültigen Orakel (S2).
- **B4.5 Stopp** (aktiv: K = 5, gleich wie in B): Abbruch vor dem MIP, wenn m(μ) − D̂ ≤ tol; sonst nach höchstens K = 5 MIPs.
- **B4.6 Cut in den Master** (aktiv, wie im Code; Alternative: jeden geprüften Cut): nur der Cut des Zentrums (μ̂, b̂), also der höchste gefundene am Anker. Ist das noch der Warmstart-Cut, steht er schon im Master.

**Ablauf (aktive Bausteine)**
1. Warmstart: (μ̂, b̂, D̂) vom höchsten vorhandenen Cut am Anker. Kein MIP.
2. Schritt: μ aus dem Bundle-Modell mit allen Gedächtnispunkten.
3. Stopp, falls m(μ) − D̂ ≤ tol.
4. MIP bei μ, Punkt ins Gedächtnis, Zentrum und τ nachführen.
5. Zurück zu 2, höchstens 5 MIPs.
6. Cut des Zentrums in den Master.

Gegenüber dem Bundle des ersten Exposés (B1.3) ändert sich nur dreierlei: Start beim besten vorhandenen Cut statt beim μ der Vorrunde (ohne Auswertungs-MIP), Modell mit allen Gedächtnispunkten statt nur mit denen dieses Aufrufs, höchstens 5 statt 9 MIPs. Gegner im Testplan ist aber SB am Anker (1 MIP): A lohnt nur, wenn seine höheren Cuts genug Iterationen sparen, um bis zu 4 zusätzliche MIPs je Aufruf auszugleichen. Den möglichen Gewinn begrenzt der Lauf Orakel / SB aus S0.

**Ergebnisse**
- Spieltest (8 Standorte, exaktes Orakel, binäre Kopie; Lücke zur Hülle am Anker, Median, früh / spät): Bundle mit Gedächtnis und Warmstart, 2 MIPs: 0,33 % / 0,10 %. Nur Warmstart aus der Vorrunde, 2 MIPs: 1,4 % / 2,3 %. Kaltes Bundle mit 9 MIPs: 0,2 % / 3,0 %. Der Spieltest nutzte einen Polyak-Start für τ statt der Regel aus dem Code.
- SSLP-Vortest (Lauf 002, binäre Kopie, K3-Fassung): Cuts am Anker in 92 von 100 Rundenpunkten mehr als 0,1 % der Skala über dem LP-Cut. Verglichen wurde mit dem LP-Cut (stetig), nicht mit SB bei binärer Kopie; der Gewinn kann also vor allem aus der Kopie stammen (S0, V0).
- SSLP: für diese Fassung von A noch nicht gerechnet.

---

## S5 Kernpunkt-Cut (B)

**Säule.** Im Rückfall liefert der x^k-Generator je Szenario einen Cut, der bei x^k **straff gehalten** wird: In jedem Schritt ist der vorgeschlagene Achsenabschnitt β = t − μ⊤x^k. Die Steigung **startet nie zu steil** in Richtung Kernpunkt (zu flach oder schon optimal) und wird durch **Prüfen und Steilermachen** gültig. Ziel ist ein Cut nahe Magnanti–Wong: straff bei x^k und am Kernpunkt möglichst hoch (Magnanti, Wong 1981; eine vom Subproblem unabhängige Fassung bei Papadakos 2008). Unter mehreren straffen Lagrange-Cuts einen guten zu wählen, ist auch das Ziel normierter Duale (Füllner, Sun, Rebennack; für ReLU-Cuts mit Pareto-Optimalität: Bansal, Küçükyavuz 2026). Gegner im Testplan ist SB bei x^k (1 MIP); den möglichen Gewinn begrenzt der Lauf SB / Orakel aus S0.

**Bausteine**
- **B5.1 Kernpunkt** (aktiv): x° = 0,9·x̂ + 0,05·**1**. Jede Komponente liegt zwischen 0,05 und 0,95, also ist x° − x^k in jeder Koordinate ungleich null. Am Anker selbst wäre die Richtung null für Server, die nie gewechselt haben, und die Steigung dort unbestimmt. Dass statt eines echten Kernpunkts auch andere Punkte genügen, zeigt Papadakos (2008).
- **B5.2 Startsteigung** (aktiv: B-LP; Alternative: Netz):
  - *B-LP:* μ = argmax μ⊤(x° − x^k) unter den Bedingungen aus B3.4 für alle Gedächtnispunkte. Jeder gültige straffe Cut erfüllt diese Bedingungen, jeder höhere Cut würde sie verletzen. Damit ist die LP-Lösung der höchste Cut am Kernpunkt, der noch zulässig sein kann. Verletzt er einen noch unbekannten Punkt, ist er „zu flach“ und wird steiler gemacht. Das LP ist beschränkt (B3.2) und zulässig, weil der Cut mit der besten Steigung an der Ecke x^k die Wertfunktion berührt (erstes Exposé). Umsetzung: `Memory.lp(p = x°, xk = x^k, target = t)`. Das B-LP ist das Magnanti–Wong-Problem, eingeschränkt auf die gespeicherten Punkte; Cut-Erzeugung über gespeicherte Lösungen mit Prüfung durch das Szenario-MIP auch bei Chen und Luedtke (2022), LP-basierte Verbesserung von Cut-Koeffizienten bei Deng und Xie (2024).
  - *Netz (Heißstart, erste Runden):* Startsteigung vorhersagen; das Netz ist asymmetrisch trainiert, weil die Reparatur nur steiler macht: Ziel ist der beste Cut, Verlust am Kernpunkt w·max(0, h* − h) + max(0, h − h*) mit w > 1, zu tief wird also stärker bestraft als zu hoch. Verletzte Gedächtnispunkte zuerst ohne MIP reparieren (B5.4 mit gespeicherten Punkten), dann Prüf-MIPs. Ist das Gedächtnis groß genug, wieder B-LP.
- **B5.3 Prüfung** (aktiv, 5 s wie jeder MIP; Alternative: früher Abbruch per BestBdStop): MIP bei μ; der Punkt kommt ins Gedächtnis, der Cut (μ, min(β, v̲)) ist gültig. Bestätigt, wenn v̲ ≥ β − tol: Der Cut ist bei x^k straff.
- **B5.4 Reparaturregel** (aktiv: gezielt; Alternativen: gleichmäßig, Strahl zu SB):
  - *gezielt:* Der Prüf-MIP liefert z̃ mit Kosten q̃ und Überschreitung L = μ⊤z̃ + β − q̃. Ist L > 0, wird μ_j ← μ_j + L/‖z̃ − x^k‖₁ · d_j für alle j mit z̃_j ≠ x^k_j gesetzt, dann β ← t − μ⊤x^k. Danach liegt der Cut bei z̃ genau auf q̃, bei x^k unverändert bei t und an keinem binären Punkt höher als vorher. Ist L ≤ 0, hat nur das Zeitlimit v̲ geschwächt; es gibt nichts zu reparieren, weiter mit B5.5.
  - *gleichmäßig (Dinkelbach):* alle Koordinaten entlang d um denselben Betrag; passt zu einem Netz-Start mit gleichmäßigem Fehler.
  - *Strahl zu SB:* Reparatur auf der Strecke zwischen Start-μ und μ_LP (Duale der LP-Relaxation bei x^k); kostet 1 MIP für SB.
  - *Kein Baustein, nur Verweis:* Den verletzenden Punkt ins Gedächtnis nehmen und das B-LP neu lösen, statt zu reparieren, gibt keine Flachheit unnötig auf. Es ersetzt aber das Reparaturprinzip von S5 und steht deshalb als K1 in `conceptpool.md` (Übernahme nur im Säulenlauf).
- **B5.5 Budget und Ergebnis** (aktiv: K = 5 wie in A, bester geprüfter Cut; Alternative: gestärkter Benders-Cut SB nach Zou, Ahmed, Sun 2019 mit 1 weiteren MIP): Genau ein Cut kommt in den Master: der bestätigte, sonst der beste geprüfte, also der mit dem höchsten Wert bei x^k. Er ist gültig, aber nicht straff. Kein weiteres MIP.

**Ablauf (aktive Bausteine)**
1. Kernpunkt x°, Zielwert t.
2. Start μ aus dem B-LP. Kein MIP.
3. Prüf-MIP bei μ, Punkt ins Gedächtnis.
4. Bestätigt: Cut in den Master, fertig. Sonst gezielt reparieren und zurück zu 3, höchstens 5 MIPs.
5. Ohne Bestätigung: bester geprüfter Cut in den Master.

**Eigenschaften**
- **Gültig:** jeder Achsenabschnitt höchstens v̲ (S2).
- **Monoton:** Kein Reparaturschritt hebt den Cut an einem binären Punkt an. Erfüllte Bedingungen bleiben erfüllt, jeder Schritt erledigt den gefundenen Punkt.
- **Straff bei Bestätigung,** aber nicht unbedingt Magnanti–Wong: Die Reparatur kann mehr Flachheit aufgeben als nötig.

**Ergebnisse**
- Spieltest (Lauf 001, binäre Kopie, K = 5, damals mit SB-Rückfall; mit K = 3 spät 0,995 bei 2,7 MIPs): Qualität am Kernpunkt (0 = steiler Cut, 1 = Magnanti–Wong), Median:
  - Runden 1–3: −0,67, 88 % straff ohne Rückfall, 4,1 MIPs
  - Runden 4–9: 0,98, 4,1 MIPs
  - Runden 10–12: 1,00, 94 % straff ohne Rückfall, 2,8 MIPs
- SSLP: für diese Fassung von B noch nicht gerechnet.

---

## Minimalumsetzung (keine Säule)

Zwei Schritte. Schritt 2 beginnt erst, wenn Schritt 1 eine geeignete Klasse liefert (B0.6). Grundlage ist `hybrid.run_hybrid` mit laufendem Mittelwert als Anker und 5 s pro MIP.

**Schritt 1: Einsatzklasse (S0)**
1. **Binäre Kopie** in `Scenario` (z als BINARY), schaltbar; die stetige Fassung bleibt im Code erhalten.
2. **Klasse** aus der Recherche (B0.0, B0.1) umsetzen: Instanzleser oder Generator, mit extensiver Form, LP-Relaxation (wie `decomp.lp_bound_and_duals`), `Scenario` und zulässigen Kosten (B2.2). Zuerst V0 für die Eichung.
3. **Tabelle** (B0.2): Skript `s0_tabelle.py` rechnet Q_s(z) für alle 1 024 z je Szenario und Instanz und legt sie unter neuem Namen in `results/` ab, z. B. `s0_tabelle_<variante>_<seed>.npz`.
4. **Orakel-Generatoren** in `hybrid.py`: `orakel` (LP über die Tabelle am Anker) und `orakel_mw` (bei x^k, mit Gleichung bei x^k und Ziel am Kernpunkt). Dafür Generator am Anker und bei x^k getrennt wählbar machen; heute nutzt `gen` für beide dieselbe Art.
5. **Skript `test_s0.py`:** B0.4 an den Ankern aus B0.3, dann die vier Läufe aus B0.5; alle Klassen und Instanzen im selben Batch; Auswertung nach B0.6 und B0.7.

**Schritt 2: A und B auf der gewählten Klasse**
1. **Gedächtnis** je Szenario: Klasse `Memory` aus `spieltest/preflight_sslp_002.py` (`add`, `lp`). Befüllt aus jeder Auswertung bei x^k und jedem MIP, dazu einmal die Startmenge.
2. **Generator A:** `lagrangian_dual` um drei Optionen erweitern: Startzentrum mit bekannter Höhe ohne Auswertungs-MIP; Modell mit den Ebenen aller Gedächtnispunkte vorbefüllt; höchstens 5 MIPs. Rückgabe wie bisher: der Cut des Zentrums.
3. **Generator B:** neue Funktion: `Memory.lp` → Prüf-MIP → bestätigt oder gezielt reparieren → höchstens 5 MIPs → Rückgabe: bestätigter oder bester geprüfter Cut.
4. **Schleife:** In `run_hybrid` A als Generator am Anker und B als Generator bei x^k der SB-Phase einsetzbar machen. Jeder Generator gibt je Szenario genau einen Cut zurück. Prüfung jedes neuen Cuts bei x\* aus `lagr_benders.benders` übernehmen.
5. **Skript `test3_ab.py`** analog zu `test2b.py`: gleiche Seeds, alle Varianten im selben Batch.

Aus: steiler Cut A′, früher Abbruch der MIPs, alle Alternativen von B4 und B5, V4 und V5, Netz.

---

## Testplan (keine Säule)

**Rahmen.** Die in S0 gewählte Klasse mit ihren Instanzen (Auswahl nach B0.0), Referenz aus der extensiven Form, 5 s pro MIP, höchstens 200 Iterationen oder 45 Minuten; alle Varianten im selben Batch; Gültigkeitsprüfung bei x\*.

**Varianten** (Generator am Anker / bei x^k, jeweils nach der LP-Phase)

| Variante | Kopie | Generatoren | Frage |
|---|---|---|---|
| Basis | binär | SB / SB | Messlatte |
| A | binär | A / SB | Lohnt Methode A? |
| B | binär | SB / B | Lohnt Methode B? |
| Orakel | binär | Orakel / SB, SB / Orakel aus S0 | Obergrenze, keine Methode |

A+B erst, wenn A oder B einzeln etwas bringt.

**Hauptmetriken** (je Lauf): zertifiziert ja/nein innerhalb von 200 Iterationen und 45 Minuten (Anzahl von 8); Solves = alle MIPs bis Laufende (`mip_solves`: Auswertungen bei x^k und Cut-MIPs); Rechenzeit bis zum Zertifikat.

**Erklärende Metriken:** Iterationen; MIPs je Aufruf; Anteil der Runden mit Rückfall bei x^k; bei A Anteil der Aufrufe ohne MIP; bei B Anteil bestätigter Cuts; **Ausschöpfung** des Spielraums, (Iterationen Basis − Iterationen Methode) / (Iterationen Basis − Iterationen Orakel), für A gegen Orakel / SB, für B gegen SB / Orakel.

**Entscheidung.** Vergleich je Instanz mit Basis (binär). A oder B ist ein Gewinn, wenn mindestens so viele Instanzen zertifiziert werden und auf den Instanzen, die beide zertifizieren, der Median der Solves oder der Rechenzeit sinkt. Weil A und B bis zu 5 MIPs je Aufruf kosten, SB nur 1, reichen weniger Iterationen allein nicht.

---

## Offene Fragen

1. Bringt die binäre Kopie allein schon Spielraum (V0 an gebrochenen Ankern), und wie viel davon holt SB mit binärer Kopie schon ab? (S0)
2. Bringt der Warmstart beim besten vorhandenen Cut mehr als der Start beim LP-Dual oder beim μ der Vorrunde (B4.1)?
3. Frühe Runden in B, wenn das Gedächtnis klein ist: Reicht der beste geprüfte Cut, oder lohnt SB (B5.5) oder der Netz-Heißstart (B5.2)?
4. Netz-Heißstart: Ab welcher Runde oder Gedächtnisgröße lohnt in A das zusätzliche MIP nicht mehr, und wann übernimmt in B wieder das B-LP? Welches Gewicht w braucht das asymmetrische Training in B, damit zu steile Starts selten sind? Ziel: weniger Runden oder bessere Cuts bei gleicher Rundenzahl.
5. Wahl von K und des Faktors 0,9 im Kernpunkt; Startmenge, wenn x Nebenbedingungen hat.
6. Wie teuer sind die Prüf-MIPs nahe der Straffheit (Fast-Gleichstände)?
7. Die Schwellen in B0.6 (25 % weniger Iterationen, σ ≥ 0,1 % der Skala) sind gesetzt, nicht hergeleitet. Sie werden vor dem Rechnen festgelegt und danach nicht verschoben.
8. Gilt ein Ergebnis aus S0 auch für größere m, wo keine Enumeration mehr geht (B0.2, Alternative)?
9. Welches Trainingsziel, wenn μ* nicht eindeutig ist (B0.8)?

---

## Literatur (vor Verwendung prüfen)

Markiert: [A] Abstract oder Auszug am 21.10.2026 geprüft; ohne Markierung aus dem Gedächtnis, Angaben vor dem Zitieren prüfen. In Klammern, wo die Quelle im Modell vorkommt.

**Grundlagen**
- Benders (1962): Partitioning procedures for solving mixed-variables programming problems. Numerische Mathematik 4. (S1)
- Birge, Louveaux (1988): A multicut algorithm for two-stage stochastic linear programs. European J. Oper. Res. 34(3). (S1)
- Kelley (1960): The cutting-plane method for solving convex programs. J. SIAM 8(4). (B3.3)
- Dantzig, Wolfe (1960): Decomposition principle for linear programs. Oper. Res. 8(1). (B0.2, B3.3)
- Kiwiel (1990): Proximity control in bundle methods for convex nondifferentiable minimization. Math. Program. 46. (S4, B4.3, B4.4)
- Dinkelbach (1967): On nonlinear fractional programming. Management Sci. 13(7). Verhältnis-Iteration. (B5.4)

**Benders-Cuts und Kernpunkte**
- Magnanti, Wong (1981): Accelerating Benders decomposition: algorithmic enhancement and model selection criteria. Oper. Res. 29(3). Pareto-optimale Cuts, Kernpunkt. (S1, S5, B0.5)
- [A] Papadakos (2008): Practical enhancements to the Magnanti–Wong method. Oper. Res. Lett. 36(4). Vom Subproblem unabhängige Fassung; alternative Punkte statt Kernpunkt. (S1, S5, B5.1)
- Zakeri, Philpott, Ryan (2000): Inexact cuts in Benders decomposition. SIAM J. Optim. 10(3). (S2)
- Laporte, Louveaux (1993): The integer L-shaped method for stochastic integer programs with complete recourse. Oper. Res. Lett. 13(3). Steiler Cut. (B1.4)

**Lagrange-Cuts**
- Carøe, Schultz (1999): Dual decomposition in stochastic integer programming. Oper. Res. Lett. 24. (S2)
- Zou, Ahmed, Sun (2019): Stochastic dual dynamic integer programming. Math. Program. 175. Gestärkter Benders-Cut (SB); Lagrange-Cuts mit binärer Kopie an binären Punkten straff. (S0, B1.1, B2.5, B4.1, B5.5)
- [A] Chen, Luedtke (2022): On generating Lagrangian cuts for two-stage stochastic integer programs. INFORMS J. Comput. 34(4). Gespeicherte Lösungen als oberes Modell über alle Aufrufe, Multiplikatoren im Raum früherer Benders-Cuts, Normierung, Schnittebenen-Verfahren. (S3, B3.2, B4.1, B4.2, B5.2; `conceptpool.md` K1)
- [A] Rahmaniani, Ahmed, Crainic, Gendreau, Rei (2020): The Benders dual decomposition method. Oper. Res. 68(3); Preprint CIRRELT-2018-03. Ganzzahlige Kopie; Phasen: LP-Benders, dann festgehaltene Benders-Multiplikatoren mit ganzzahligem Subproblem, dann stabilisierte Verbesserung. Testklassen: Fixkosten-Netzwerkdesign, kapazitierte Standortplanung, Netzwerk-Interdiktion. (B0.1, B1.1, B2.5, B4.1; geprüft ist der Preprint, die Zeitschriftenangabe nicht)
- Füllner, Sun, Rebennack: Generating Lagrangian cuts using normalized dual problems in multistage stochastic mixed-integer programming. INFORMS J. Comput., https://doi.org/10.1287/ijoc.2024.1039. (S5, B0.8)

**ReLU-Cuts und ganzzahlige Zustände**
- [A] Deng, Xie (2024): On the ReLU Lagrangian cuts for stochastic mixed integer programming. arXiv:2411.01229. ReLU-Cuts, geschlossene Form, LP-basierte Verbesserung der Koeffizienten. Testklassen und Abschnitt im Volltext prüfen. (B0.1 V5, B5.2)
- [A] Bansal, Küçükyavuz (2026): Normalization of ReLU dual for cut generation in stochastic mixed-integer programs. arXiv:2602.05974. Normierte, straffe und Pareto-optimale ReLU-Cuts. (S5, B0.8)
- [A] Bansal, Küçükyavuz (2026): SDDmiP.jl: a software package with a provably convergent Benders algorithm for multi-stage stochastic mixed-integer programming. arXiv:2608.05567. Wechsel zwischen billigen Benders-Cuts und teuren straffen Cuts. (B0.1 V5, B1.1)

**Testklassen**
- Ntaimo, Sen (2005): The million-variable "march" for stochastic combinatorial optimization. J. Global Optim. 32. SSLP. (B0.1)
- Ahmed, Garcia (2003): Dynamic capacity acquisition and assignment under uncertainty. Ann. Oper. Res. 124. DCAP. (B0.1 V5)

**Lernen**
- [A] Demelas, Le Roux, Lacroix, Parmentier (2024): Predicting accurate Lagrangian multipliers for mixed integer linear programs. arXiv:2310.14659. Vorhersage als Warmstart abstiegsbasierter Lagrange-Verfahren. (B4.1, B0.8)
- [A] Guan, Er Raqabi, Tanneau, Van Hentenryck (2026): The Proxy Benders Decomposition. arXiv:2606.07403. Gelernte Duale mit Zertifizierungsschicht in Benders. (B0.8)
