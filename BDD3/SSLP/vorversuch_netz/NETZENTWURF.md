# Netzentwurf für SSLP/C&L und Orakeltest

Festgelegt am 25.11.2026 (Entscheidung des Nutzers), vor jeder Rechnung des Orakeltests.

## Notation (einheitlich, 25.11.2026)

**Alle Steigungen heißen λ**, mit dem Vorzeichen von C&L: Zu λ gehört der Cut

  λᵀx + θ_s ≥ Q_s(λ, 1),  Q_s(λ, 1) = min { λᵀx' + (q^s)ᵀy : (x', y) zulässig für Szenario s, x' binär },

gerechnet mit der dualen Schranke des Szenario-MILP (gültig, weil ≤ Q_s(λ, 1)). Umrechnung zu C&Ls (π, π0): λ = π/π0.
Ein Benders-Cut θ_s ≥ Q_s^LP(x̄) + gᵀ(x − x̄) hat in dieser Form λ = −g.

**Richtungen** (für das gerade separierte Szenario s; eigene Größen von s ohne Index):

| Zeichen | Bedeutung |
|---|---|
| λ_1, …, λ_K | die K ≤ 10 vom Auswahl-MIP gewählten Benders-λ von s (C&L-Basis) |
| λ_prev | λ des letzten Lagrange-Cuts von s (frühere Runde) |
| λ^{s'} | λ des Lagrange-Cuts von Szenario s' ≠ s aus dieser Runde, s' ∈ S_r(s) = in Runde r vor s mit Cut separiert |
| λ̄ | Rundenmittel: λ̄ = (1/\|S_r(s)\|) Σ_{s' ∈ S_r(s)} λ^{s'} |
| λ_NN | Netzvorschlag |
| λ_C&L | Ergebnis der C&L-Separation (Label) |
| λ̂ | Benders-λ am Anker x̂ (Merkmal, keine Richtung) |

**Koeffizienten, ein Buchstabe je Richtungstyp, in LP und Netz gleich** (Netzausgaben mit hochgestelltem NN):

| Richtungstyp | Such-LP | Netz |
|---|---|---|
| λ_1 … λ_K (MIP-Basis) | β_k (wie C&L) | β_k^NN |
| λ_NN | φ | – |
| andere Szenarien λ^{s'} bzw. λ̄ | (ω, nicht im Spann) | ω_{s'}^NN, je Szenario einzeln |
| λ_prev | (ζ, nicht im Spann) | ζ^NN |
| Intercept (Vektor in ℝ^m) | – | χ^NN |

Nicht verwendet, weil schon belegt: α (C&L: Gewicht von π0 in der Normierung, α = 1), β nur wie bei C&L, γ (C&L und
Luo & Gao: γ-Lückenschluss-Profil), δ (Lückentoleranz 0,5), ε, κ, σ, τ (Luo & Gao), η (PROX/Level: Wert des
Schnittebenenmodells), θ, π, ρ, Π, Ψ, Φ.

## Entwurf

**Netz:**

  λ_NN = Σ_{k=1}^{K} β_k^NN λ_k + ζ^NN λ_prev + Σ_{s' ∈ S_r(s)} ω_{s'}^NN λ^{s'} + χ^NN

Das Netz sieht dazu x̂, θ̂_s, λ̂ und die Szenariodaten h^s. Das Rundenmittel ist der Sonderfall ω_{s'}^NN = ω/|S_r(s)|
für alle s' (dann ist der Term ω·λ̄). χ^NN erlaubt λ_NN außerhalb des Spanns der Eingaberichtungen. Mit C&L-Labels ist
das Label für χ^NN per Konstruktion 0; Inhalt bekommt es erst mit Labels von außerhalb des Spanns (offline Exact) oder
mit Ziel c (L1-Strafe Richtung 0 naheliegend, noch nicht entschieden).

**Such-LP (RstrMIP mit Netzvorschlag):**

  λ = Σ_{k=1}^{K} β_k λ_k + φ λ_NN

  max  π0 · [ min_j (λᵀx^j + y^j) − λᵀx̂ − θ̂_s ]   mit  π0 = 1 / (α + Σ_k |β_k| + |φ|)

Dabei sind (x^j, y^j) die Punkte des inneren Modells (MILP-Lösungen von s, y^j = Rekurskosten); die eckige Klammer ist
die geschätzte Verletzung des Cuts zu λ am Anker. Ohne λ_NN (φ = 0) ist das genau C&L. Die LP-Variablen sind bei C&L
die Größen π0·β_k und π0·φ mit der Normierung Σ|π0 β_k| + |π0 φ| + α π0 ≤ 1; bei positivem Ziel liegt das Optimum
auf ihrem Rand, daher die Formel für π0. λ_prev und λ̄ kommen nicht in den LP-Spann; sie wirken nur über das Netz.

**Geprüft** (20 Cuts aus dem Rauchlauf `sslp1_50_40_50`, alle 20 erfüllt): λ_C&L = π/π0; λ_C&L = Σ_k β_k λ_k mit den
erfassten Gewichten; π0 = 1/(α + Σ_k |β_k|); L/π0 = Q*_s(λ_C&L, 1) (Szenario-MILP neu gelöst).

**Eingesetzt:** λ = Σ_k (β_k + φ β_k^NN) λ_k + φ (ζ^NN λ_prev + Σ_{s'} ω_{s'}^NN λ^{s'} + χ^NN). Das LP justiert die
Koeffizienten der MIP-Basis frei nach; alle übrigen Netzanteile verschiebt es nur gemeinsam über φ.

**Ablauf je Separation:** Auswahl-MIP wie bisher → Netz liefert λ_NN → erstes Szenario-MILP bei λ_NN, also β = 0,
φ = 1, π0 = 1/(α + 1) = ½ (Punkt ins innere Modell, bester Cut bisher) → LP über λ_1 … λ_K und λ_NN, δ-Test
(ub − lb < δ·ub; kann nach einem MILP fertig sein) → sonst normale RstrMIP-Iterationen; λ_NN bleibt in jedem Such-LP
im Spann und gilt nur innerhalb dieser Separation. Kein Vertrauensbereich vorerst (nächste Stufe, falls nötig).

**Training:** Ziel a (Abstand λ_NN zu λ_C&L im λ-Raum, slog-skaliert wie V1; nicht auf den Koeffizienten, weil die
Benders-λ fast kollinear sind), danach Ziel c (Gewinn am erzeugenden Master). Ziel b nicht.

**Vorzeichen im Code:** `sslp_wirte` und `vorversuch_netz` rechnen mit der Steigung g = −λ: `steigungen`, `basis`,
`lam_*` und der Startwert von `separation_nachbauen` sind −λ; die LP-Gewichte `beta` sind −π0·β_k. Weil alle
Richtungen gemeinsam das Vorzeichen wechseln, bleiben β, φ, ω, ζ gleich; nur χ^NN wechselt das Vorzeichen.

## Orakeltest (offline, vor jedem Netz)

**Frage:** Spart ein Vorschlag als Start + Zusatzrichtung MILPs, wenn er perfekt ist? Wenn schon λ_C&L kaum spart, trägt
die Mechanik nicht; dann wird der Vertrauensbereich geprüft.

**Arme** (je Separation mit `separation_nachbauen`, gleicher Anker, gleiche Basis, gleiches inneres Modell; der Vorschlag
besetzt jeweils den Platz von λ_NN, also Start bei φ = 1 und Koeffizient φ):

| Arm | Start und Zusatzrichtung |
|---|---|
| C&L | keiner (offline wiederholte C&L-Separation; Bezug) |
| λ_prev | λ des letzten Lagrange-Cuts von s (fehlt es: Beispiel nicht in diesem Arm) |
| Rundenmittel λ̄ | Mittel der λ^{s'}, s' ∈ S_r(s) (fehlt es: nicht in diesem Arm) |
| Orakel | λ_C&L aus dem Lauf (nur Beispiele mit Cut) |
| Netz | λ_NN (später) |

**Maße** je Arm, auf den Beispielen, die der Arm abdeckt, gepaart mit dem C&L-Arm: MILPs je Separation (Mittel,
Median), Anteil mit genau einem MILP, Anhebung je θ-Einheit relativ zum C&L-Arm (Quote, abgeschnitten auf [−1; 1,5],
Median), Anteil Separationen mit Cut.

**Einordnung (keine harte Regel):** Das Orakel trägt, wenn es die MILPs je Separation gegenüber C&L etwa halbiert
und die Anhebung im Median bei ≥ 0,9 hält. Sonst Vertrauensbereich als nächste Stufe.

**Daten:** zuerst die Rauchdaten (`sslp1_50_40_50`, 150 s, Gurobi 10) als Vorlauf, danach `daten_v2/` (Test- und
Trainingsinstanzen, offline zulässig, weil kein Netz trainiert wird).

## Vorlauf des Orakeltests (25.11.2026)

Rauchdaten `sslp1_50_40_50` (Gurobi 10, float64, 150 s, 8 Runden, 391 Separationen; Testinstanz, offline zulässig).
Je Arm gepaart mit der offline wiederholten C&L-Separation auf denselben Beispielen:

| Arm | Separationen | MILPs C&L Mittel / Median | MILPs Arm Mittel / Median | Anteil 1 MILP | Quote Median | Anteil Quote ≥ 0,9 | Cut-Anteil C&L / Arm |
|---|--:|--:|--:|--:|--:|--:|--:|
| λ_prev | 341 | 8,24 / 7 | 9,65 / 8 | 0,00 | 1,00 | 0,95 | 0,87 / 0,99 |
| Rundenmittel | 382 | 7,88 / 6 | 7,91 / 6 | 0,05 | 1,05 | 0,88 | 0,88 / 0,99 |
| Orakel λ_C&L | 345 | 8,06 / 7 | 6,46 / 6 | 0,01 | 1,02 | 0,85 | 1,00 / 1,00 |

- **Das Orakel trägt nicht:** Selbst mit dem perfekten Vorschlag als Start und Zusatzrichtung sinken die MILPs nur
  um 20 % (8,1 → 6,5); nur 1 % der Separationen endet nach einem MILP. Ziel (etwa halbieren) verfehlt.
- **Ursache:** Die weiteren MILPs verbessern den Cut kaum, sie senken die obere Schranke ub des LP, bis der δ-Test
  greift. Stichprobe 60 Orakel-Separationen: Anhebung des Endcuts zur Anhebung des Startcuts im Median 1,000
  (90 %-Quantil 1,30). Die MILPs dienen also dem Nachweis, nicht der Suche. Ein Vorschlag allein kann sie nicht
  sparen, solange ub über den ganzen Spann gemessen wird.
- **Nebenbefund:** Mit λ_prev oder dem Rundenmittel im Spann findet die Separation fast immer einen Cut (99 % statt
  87–88 %); die Benders-Richtungen allein reichen in etwa jeder achten Separation nicht.
- **Folge nach Vorab-Festlegung:** Vertrauensbereich als nächste Stufe. Er begrenzt ub auf eine Umgebung des Zentrums,
  sodass der δ-Test bei gutem Zentrum früh greifen kann. Vorbehalt: eine Instanz, nur Runden 1–8.
