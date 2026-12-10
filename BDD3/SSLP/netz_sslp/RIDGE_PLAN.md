# Plan: Ridge-Regression als Netz-Baseline für NLrb (SSLP)

Stand 09.12.2026, abgestimmt mit dem Nutzer (Nebenchat). Noch nichts gebaut oder gerechnet.

## Ziel

Eine lineare Ridge-Regression ersetzt in NLrb das Orakel λ*: Sie liefert λ̂ als Zentrum der zentrierten Suche Z3.
Netz-Test 09.12. (`netz_lernbar/20261209-105624`): MLP und Satz-Netz kaum besser als Ridge (Runde ≥ 4: 0,287 / 0,288
gegen 0,296), also zuerst Ridge. Entartungstest 09.12. (`entartung/20261209-123605`): gut die Hälfte des Abstands zu λ*
ist Entartung (σ zu λ* 0,284, zu N_0,01 0,172), darum wird die Zielvariable (ZV) eigens gewählt.

## Instanzen

- **Training:** nur die 12 erzeugten Instanzen gen101–gen112 (|S| = 50, C&L-Schema, je Größe 20_100, 30_70, 40_50,
  50_40 drei). Zustände mit λ* liegen in `vorversuch_netz/daten_v2` (RLS-Pfade).
- **Test (Online):** die 12 C&L-Instanzen mit |S| = 50 (= Gesamtzeit Stufe 2), keine davon im Training. Die 8 C&L-
  Instanzen in `daten_v2` werden **nicht** verwendet. Später zweiter Test: die 12 mit |S| = 200.
- **Kreuzvalidierung: 3-fold über Instanzen**, je Faltung eine Instanz je Größe:
  F0 = gen101, gen104, gen107, gen110; F1 = gen102, gen105, gen108, gen111; F2 = gen103, gen106, gen109, gen112.
  α innen über die 8 Lerninstanzen (2 innere Faltungen, je Größe eine Instanz pro Faltung).

## Merkmale (je Anlage j, gemeinsame Gewichte; Ridge linear und quadratisch, standardisiert, Ziel im slog-Raum mit sk)

- **A Szenariodaten:** z. B. Erlös- und Bedarfssumme der im Szenario anwesenden Kunden, die j bedienen kann; Bedarf /
  Kapazität; Zahl anwesender Kunden, Gesamtbedarf. Aus der Instanzdatei, online kostenlos.
- **B Teilproblem-LP bei x̂:** Duale (vorhanden), Auslastung von j, Kapazität bindend, reduzierte Kosten.
- **C Anker und Schranken:** x_j, Bruchteiligkeit, θ̂_s, LP-Wert, Abstand θ̂ zum LP-Wert, Runde.
- **D Verlauf:** λ_prev, Mittel anderer Szenarien derselben Runde (nur aus echten Cuts, nie aus eigenen Vorschlägen).
- Bedingungen: jedes Merkmal online in NLrb gleich berechenbar und billig; instanzweit konstante Merkmale knapp halten.

## Zielvariablen (ZV)

- **λ*** (vorhanden);
- **Projektionslabel:** Projektion der Modellvorhersage auf N_0,01 = {λ : h(λ) ≥ 0,99·h*}, abwechselnd mit Neuanpassen
  der Ridge (2–3 Runden); hängt vom Modell ab, Werkzeug wie `entartung.py`;
- **λ_c:** Punkt in N_0,01 mit größtem Mastergewinn (LB-Anhebung des erzeugenden Masters), Master rekonstruierbar aus
  `n_master` + Cut-Protokoll (`vorversuch_netz/erfassung.py`).
  Präzisiert 09.12. (Hauptchat, Probe Mac): x̂ ist das Optimum des erzeugenden Master-LP; bei stehendem Master ist der
  Gewinn genau h(λ), also wieder λ*. λ_c unterscheidet sich nur über die Ausweichbewegung des Masters. Umsetzung
  (`n_eps.py`): bis zu 3 Aufstiege; Aufstieg k maximiert über N_0,01 die kleinste Höhe des Cuts über der bisherigen
  Hülle an den Ausweichpunkten x^1..x^k des Masters (x^1 nach dem λ*-Cut), mit proximalem Strafterm
  (γ/2)·RMS_slog(λ − λ*)², **γ = 1 (neuer Parameter, vom Nutzer am 09.12. für Schritt 1 bestätigt)**, da das Maximum sonst nicht eindeutig ist
  (flache Strahlen). Zulässigkeit über Konkavität auf der Strecke λ* → Iterat. λ_c = Kandidat mit größtem
  normiertem echtem Gewinn LB(Master + Cut) − LB(Master) abzüglich Strafe.
  Probe (72 Zustände): λ_c ≠ λ* in 90 %, σ(λ_c, λ*) 0,118, Gewinn G_c/G* Median 1,022 (≥ 1,05 in 26 %);
  Projektionslabel G_p/G* 0,992. Aufwand ≈ 31 MILPs, 22 s je Zustand.

## Pipeline

### 1. Trainingsdatengenerierung

- Zustände der 12 gen-Instanzen aus `daten_v2` (λ*, x̂, θ̂, Cut-Protokoll, n_master).
- Merkmale A–D je Zustand berechnen (A aus Instanzdatei + Szenarioindex, B per LP bei x̂) und speichern; dieselbe
  Merkmalsfunktion später online in NLrb nutzen (ein Code-Pfad).
- Labels: λ_c je Zustand (MILPs + Master-LPs); Projektionslabel vorbereiten (braucht Modellvorhersage: Startmodell =
  Ridge auf λ*, je Faltung außerhalb der Stichprobe). Rechenaufwand schätzen (≈ 9.000 Zustände × ≈ 30 MILPs), lange
  Teile als WS08-Lauf.
- Bewertungsstichprobe für A.ZV festlegen (z. B. 500 Zustände der gen-Instanzen, alle Runden).
- Prüfungen: h(Label) ≥ 0,99·h* per MILP-Schranke, Master-Rekonstruktion = gespeicherter Masterwert.

### 1b. Orakel-Trainingsdaten aus NLrb-Pfaden (nachgetragen 10.12.2026)

Schritt 1 nutzt nur RLS-Pfade (`daten_v2`); eingesetzt wird das Modell aber in NLrb (Gruppen zu 10 Szenarien,
andere Anker, anderer Verlauf für Familie D, anderer Master für λ_c). Darum ein eigener Datenlauf:
- NLrb σ 0,1 (`reih_zent_b0.05_s0.1`, Nutzerentscheid 10.12.: Pfad nahe am Online-Verhalten, Label trotzdem exaktes λ*) auf gen101–gen112, Wirt bis zum Ende wie in der Gesamtzeit;
  je Separation mitschreiben: Szenario, Anker x̂, θ̂_s, Verlauf (λ_prev, Mittel der echten Cuts anderer Szenarien am
  Anker), Merkmale über `ridge_merkmale.merkmale`, λ* und h* aus dem Orakel, Master-Stand (Cut-Protokoll + n_master);
  auch Separationen ohne eingefügten Cut.
- Umsetzung `netz_sslp/nlrb_daten.py`, Auftrag `AUFTRAG_NLRB_DATEN.md`; mitgeschrieben wird jeder Orakelaufruf.
- Danach MILP-Teil wie Schritt 1 auf diesen Zuständen, erst wenn A.ZV die Zielvariable festgelegt hat (bei λ* entfällt er).
- Training später auf RLS- und NLrb-Zuständen; Stufe A.ZV/A.F wird zusätzlich auf NLrb-Zuständen bewertet
  (getrennt ausgewiesen). Stufe B und der Online-Test erst danach.

### 2. Stufe A.ZV

Je ZV eine Ridge mit allen Familien A–D, 3-fold. Vergleich mit **gemeinsamem Maß** (Abstand zum eigenen Label ist
zwischen ZVs nicht vergleichbar): Abstand der Vorhersage außerhalb der Stichprobe zu N_0,01 (Hauptmaß) und
Mastergewinn des Cuts an λ̂ (Zusatz), auf der Bewertungsstichprobe. Bei Gleichstand gewinnt die einfachere ZV
(λ* vor Projektion vor λ_c).
Umsetzung und Nutzerentscheide 10.12. (`ridge_zv.py`, Lauf auf dem Mac): Ridge quadratisch, alle Familien,
speicherarm über Summen je Instanz (bitgleich zum Startmodell aus Schritt 1). **Der Mastergewinn G entscheidet für
alle ZVs**; der Abstand zu N_0,01 entfällt (im Kern ein Maß am Anker, bevorzugt das Projektionslabel von vornherein).
**Projektionslabel nur mit einer Runde (p1)**; Proben: p1 ≈ p3. Vorab-Regel: In der Reihenfolge λ* → p1 → λ_c ersetzt
die aufwendigere ZV die gewählte nur bei ΣG ≥ 3 % höher und 90-%-Cluster-Bootstrap über Instanzen ganz über 0.
Schritt-1-Befunde: ΣG_c/ΣG* 1,05 (Runde ≥ 4 1,11); Familien linear auf λ*, R ≥ 4: C 0,346 → +A 0,294 → +B 0,281 →
+D 0,272.
**Ergebnis A.ZV (Mac 10.12., `ridge_zv/20261210-112457`, 500 Zustände, 4 min): gewählt p1 (Projektionslabel,
eine Runde).** ΣG/ΣG*: λ* 0,789, p1 0,818, λ_c 0,830. p1 gegen λ* +3,6 % [+2,6; +5,1] → ersetzt; λ_c gegen p1 +1,4 %
[+0,1; +2,4] → bleibt p1. Runde ≥ 4: Cut an der Vorhersage selbst in 38–47 % nicht verletzt (G = 0), ΣG/ΣG* 0,53–0,61;
Runde 1–3: 0,87–0,97. Wie beim gestörten Orakel trägt die Vorhersage spät als Cut kaum, also entscheidet Stufe B
(Z3 um die Vorhersage). Weitere Projektionsrunden (p2, p3) sind zurückgestellt (Nutzer 10.12.): je Runde eine volle
Projektion aller Trainingszustände (~19 CPU-h), mögliche Erweiterung, falls das Zentrum-Label später der Engpass ist.

### 3. Stufe A.F

Mit der gewählten ZV Ablation nach Familien (C, +A, +B, +D), linear / quadratisch, 3-fold, Abstand zum Label je Runde
(1 / 2–3 / ≥ 4). Einfachster Satz, der nicht deutlich schlechter ist.
Umsetzung 10.12. (`ridge_af.py`, Lauf auf dem Mac): **Ziel λ_c (Nutzerentscheid 10.12.**, abweichend vom A.ZV-Ergebnis
p1; λ_c hatte dort das größte ΣG). Acht Modelle C, CA, CAB, CABD je linear / quadratisch, nach Spaltenzahl geordnet;
σ zum Label auf allen Trainingszuständen, dazu G wie in A.ZV auf der Bewertungsstichprobe. Vorab-Regel (von Claude
gesetzt): einfachstes Modell mit σ (alle Runden und Runde ≥ 4) höchstens 2 % über dem vollen Modell CABD_quad und ΣG
höchstens 1 % darunter.
**Ergebnis A.F (Mac 10.12., `ridge_af/20261210-125727`, 6 min): gewählt CABD_quad (volles Modell).** Kein
einfacheres Modell erfüllt die Regel; das nächste (CAB_quad) liegt bei σ +5,6 % / +2,3 % (alle / ≥ 4) und ΣG −3,9 %
[−5,4; −2,4]. ΣG/ΣG*: C_lin 0,633 → CABD_lin 0,796; CA_quad 0,795 → CABD_quad 0,830. Jede Familie trägt bei, D vor
allem in Runde 2–3 (σ 0,363 → 0,311 quad). Volles Modell bitgleich zu A.ZV-Arm λ_c (σ 0,241, ΣG/ΣG* 0,830).

### 4. Stufe B

Z3 um die Vorhersage (außerhalb der Stichprobe) des gewählten Modells: Mastergewinn, MILPs (und q), Bezug RLS und Z3 um
λ* mit σ 0,1 / 0,3. Freigabe für den Online-Test; liegt das Modell klar schlechter als σ 0,3, kein Online-Test
(Stufe 1 der Gesamtzeit: σ 0,3 nur Gleichstand mit Lbb).
Umsetzung 10.12. (`ridge_b.py`, Lauf auf dem Mac, Nutzerentscheid: mit p1-Arm): 500 Zustände der
Bewertungsstichprobe, Arme Z3 um λ̂_c (volles Modell), Z3 um λ̂_p1, Z3 um λ* σ 0,1 / 0,3, RLS (B10); Maße G (Hauptmaß),
q, MILPs, Zeit. Vorab-Regel (von Claude gesetzt): keine Freigabe nur, wenn ΣG(Z3 λ̂_c) mindestens 3 % unter ΣG(Z3 λ*
σ 0,3) liegt und das 90-%-Cluster-Bootstrap-Intervall ganz unter 0.
**Ergebnis B (Mac 10.12., `ridge_b/20261210-132156`, 9 min): Freigabe für den Online-Test.** ΣG/ΣG* alle Runden
(Runde ≥ 4): Z3 λ̂_c 0,850 (0,670), Z3 λ̂_p1 0,836 (0,653), Z3 λ* σ 0,1 0,783 (0,600), σ 0,3 0,492 (0,277), RLS 0,614
(0,381). Z3 λ̂_c gegen σ 0,3 +72,6 % [+65,6; +81,8], gegen RLS +38,4 % [+25,3; +54,8], gegen σ 0,1 +8,6 % [+5,7;
+10,7]; p1 gegen λ_c −1,7 %. MILPs Runde ≥ 4: Z3 λ̂_c 2,53, RLS 4,47; Zeit je Separation aber gleich (1,23 s), da die
MILPs nahe einem guten λ teurer sind. In q (Höhe am Anker) liegt σ 0,1 spät noch vorn (0,55 gegen 0,49): Der Vorsprung
im Gewinn kommt vom Label λ_c.

### 5. Online-Test

- Modell einmal auf allen 12 gen-Instanzen anpassen (α per 3-fold über alle 12), danach nichts mehr wählen.
- NLrb mit Ridge-λ̂ als Z3-Zentrum statt Orakel; Vorhersage auf der Wirtsuhr.
- Aufbau wie Gesamtzeit Stufe 2 (12 C&L-Instanzen |S| = 50, Wirt bis Ende, B&C an fester Schwelle, alle Jobs zugleich,
  Lastprobe). Arme: NLrb-Ridge (KP* 1 %), Lbb mit Regel (0,25 %), RLS mit Regel (0,25 %); Bezug NLrb-Orakel σ 0,1 aus
  Stufe 2.
- Vorab-Regel (Form G1): NLrb-Ridge / Lbb SGM ≤ 0,75, ≥ 9/12 schneller, kein Einzel > 1,25; Schaden: SGM > 1,00.
