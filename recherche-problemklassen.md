# Recherche: Problemklassen für Säule S0

Stand: Lauf 022 (ChatGPT, Endergebnis geprüft und abgeschlossen) · Auftrag in `ablauf.md` · Grundlage: Baustein B0.0 in `lagrange-cuts-ml-notizen.md`, vorläufige Übersicht `literatur-klassen-lagrange.md`

**Zweck.** Gesucht sind etablierte Problemklassen, auf denen eine echte Suche nach Lagrange-Multiplikatoren deutlich mehr bringt als die billige Steigung aus dem LP-Dual (SB-Cut) und auf denen diese Suche teuer ist. Dort hätten A, B und später das Netz eine Aufgabe. Diese Datei sammelt die Vorschläge beider KIs, ihre gegenseitige Prüfung und am Ende das Ergebnis.

---

## 1 Suchkriterien

Die **Kriterien-Säulen** KS1–KS4 sind Pflicht und bleiben während der ganzen Recherche fest. Die **Kriterien-Bausteine** KB legen fest, wie die Säulen geprüft werden. Sie dürfen am Ende jedes Laufs angepasst werden, mit Eintrag im Änderungsprotokoll.

### Kriterien-Säulen (fest)

| Säule | Kriterium | Warum |
|---|---|---|
| **KS1 Struktur** | Zweistufiges stochastisches ganzzahliges Programm mit **binärer erster Stufe**; relativ vollständiger Rekurs. | Das Modell (S1–S5) setzt einen binären Master, die binäre Kopie und binäre Gedächtnispunkte voraus. |
| **KS2 Etabliert** | Öffentliche Instanzen oder dokumentierter Generator, verwendet in mindestens einer begutachteten Arbeit zu Benders- oder Lagrange-Verfahren. | Ein Ergebnis soll auf einer anerkannten Klasse stehen, nicht auf eigenen Varianten. |
| **KS3 Spielraum der Steigung** | Eine Arbeit berichtet, dass Lagrange-Cuts mit gesuchten Multiplikatoren deutlich mehr Lücke schließen als Cuts mit der Steigung des LP-Duals. | Nur dann haben A, B oder ein Netz etwas zu verbessern. |
| **KS4 Teure Suche** | Die Multiplikatorsuche kostet dort ein Vielfaches eines SB-Cuts. | Nur dann hat ein Netz, das die Steigung vorschlägt, etwas einzusparen. |

### Kriterien-Bausteine (anpassbar)

- **KB1.1 Rekurs:** Relativ vollständigen Rekurs auf der angegebenen Mastermenge nachweisen. Eine exakt äquivalente Zulässigkeitsbedingung im Master ist zulässig. Neue Strafvariablen oder Ersatzkanten ändern dagegen die Wertfunktion: Literaturbefunde zur ursprünglichen Klasse gelten dann nur als Hinweis, bis dieselbe Änderung belegt oder neu geprüft ist. Zusätzlich den Bereich der Kopie z angeben; Rekurs auf der Mastermenge bedeutet nicht Rekurs auf dem ganzen binären Würfel. Eine Big-M-Begründung, die genau einen Start je Job voraussetzt, gilt nur auf dieser Menge; beim Verkleinern eines Generators die Schranke erneut prüfen.
- **KB1.2 Erste Stufe:** Gemischt-ganzzahlige oder ganzzahlige erste Stufe (z. B. DCAP) nur als Hinweis, nicht als Vorschlag.
- **KB2.1 Belegte Verwendung:** Die Arbeit, die die Klasse verwendet, nennt Instanzquelle oder Generator. Instanzen, die nur in einer Arbeit vorkommen und nicht verfügbar sind, zählen schwächer. Begutachtete Ursprungsklasse und später veränderte Preprint-Fassung getrennt ausweisen; der gleiche Klassenname belegt nicht dieselbe Wertfunktion.
- **KB3.1 Schwelle „deutlich“:** Lagrange-Cuts schließen mindestens die Hälfte der Lücke, die SB übrig lässt.
- **KB3.2 Beweisstärke:** Stufe A ist ein direkter Vergleich mit SB oder mit Cuts bei festgehaltenen Benders-Multiplikatoren auf denselben Instanzen und mit derselben Lückendefinition. Stufe B vergleicht nur mit Benders/LP, Stufe C ist indirekt. Zahlen verschiedener Arbeiten nicht zu einem SB-Vergleich zusammensetzen. Ein schwächerer Beleg bleibt ein Hinweis; die KS3-Schwelle ist damit nicht automatisch erfüllt. Bei Profilgrafiken den Bezugswert der geschlossenen Lücke prüfen. Die Bezeichnung „strengthened Benders“ allein genügt nicht: Für unseren SB-Vergleich muss die LP-Dualsteigung festgehalten und der Achsenabschnitt durch das ganzzahlige Kopie-Subproblem bestimmt werden; eine Verstärkung durch zusätzliche Rekurs-Cuts ist ein anderer Vergleich.
- **KB3.3 Suchverfahren:** Hängt der Spielraum am Suchverfahren (ein Verfahren scheitert, ein anderes gelingt), wird das vermerkt. Das spricht eher für die Klasse, weil dort ein guter Vorschlag für die Steigung zählt. Die Schranke der vollen Szenariozerlegung (alle Kopplungen zugleich dualisiert) ist kein Cut-Vergleich; Befunde dazu zählen hier nur als Hinweis, nicht für KS3.
- **KB4.1 Schwelle „Vielfaches“:** mindestens das 3-Fache an Zeit oder Subproblem-Lösungen gegenüber SB, oder eine berichtete Grenze (z. B. „keine Iteration in einer Stunde“). Wurzelzeiten und Vergleiche nur gegen Benders getrennt als indirekte Kostenbelege ausweisen: Sie sind keine Messung der Kosten eines einzelnen Cuts. Eine hohe Gesamtlaufzeit allein belegt KS4 nicht.
- **KB5.1 Ganzzahliger Rekurs:** Bei exakten Solves braucht die unveränderte Phasenfolge LP → SB eine wirksame Rekurs-Integralitätslücke an besuchten binären Punkten. Ganzzahliger Rekurs ist dafür notwendig, aber nicht hinreichend: Er garantiert weder den Phasenwechsel noch Spielraum gegenüber SB. Bei stetigem Rekurs zertifiziert schon die LP-Phase (Prüfnotiz unten, einschließlich Toleranzpräzisierung aus Lauf 018). Solche Klassen bleiben Reserve für eine geänderte Phasenfolge. Wurzeltests mit relaxiertem Master sind kein direkter Eignungsbeleg.
- **KB6.1 Instanzgrößen:** Wünschenswert sind kleine Instanzen (bis etwa 12 Erststufenvariablen) für das exakte Orakel (B0.2) und große, auf denen die extensive Form nicht in Minuten lösbar ist. Bei etablierten Klassen ist die erste Stufe meist zu groß für Enumeration. Ein Generator der etablierten Klasse, der kleine Instanzen erzeugt, genügt; am stärksten zählt er, wenn eine Arbeit ihn schon mit so kleiner erster Stufe verwendet hat. Rekurs (KB1.1) am Generator selbst prüfen, nicht nur an der Formulierung.
- **KB7.1 Subproblem:** Ein Szenario-Subproblem dauert höchstens Sekunden.
- **KB8.1 Datenmenge:** viele Instanzen oder ein Generator, als Trainingsdaten für das Netz.
- **KB9.1 Ausschlüsse:** Negative Befunde nur auf die geprüfte Formulierung, Instanzfamilie und Verfahrensfolge beziehen (bisheriges SSLP: Test 2b). Mehrstufige Ergebnisse nur als Hinweis, auch wenn der Klassenname gleich ist. Reine Vergleiche Bundle gegen Subgradient oder CGLP gegen Integer-L-Shaped belegen KS3 nicht. Fehlende Belege ausdrücklich als offen führen, nicht als erfülltes Pflichtkriterium. Ein erfolgloser Suchlauf belegt nur „in den geprüften Quellen nicht gefunden“, nicht die Nichtexistenz eines Literaturbelegs.
- **KB10.1 Quellen:** Jede Zahl mit Link und Prüftiefe [Abstract], [Auszug] oder [Volltext]. Nichts aus dem Gedächtnis als geprüft ausgeben.

### Änderungsprotokoll der Kriterien

| Lauf | KI | Änderung | Grund |
|---|---|---|---|
| 015 | Claude | Startfassung aus B0.0. KB1.1 (Rekurs herstellbar) und Satz 2 in KB6.1 (Generator genügt) gleich ergänzt. | CFL-S und FMCND brauchen ohne Anpassung Zulässigkeits-Cuts; SNIP hat 320 binäre Erststufenvariablen, keine etablierte Klasse ist klein genug für Enumeration. |
| 016 | ChatGPT | KB1.1 präzisiert; KB3.2 und KB4.1 trennen direkte von indirekten Belegen; KB5.1 berichtigt; KB9.1 auf tatsächlich geprüfte Varianten begrenzt. | Rekursänderungen und arbeitsübergreifende Zahlen dürfen keine Eignung vortäuschen. Straffheit bei x^k ist nicht Kernpunktqualität; Wurzeltests unterscheiden sich vom vorhandenen binären Master. KS1–KS4 unverändert. |
| 017 | Claude | KB5.1 ersetzt durch „Ganzzahliger Rekurs“ (stetiger Rekurs nur Reserve); KB6.1 um bereits verwendete kleine Generatoren und Rekursprüfung am Generator ergänzt. | Phaseneinwand aus Lauf 016 gegengeprüft und bestätigt. Er schließt stetigen Rekurs für den unveränderten Ablauf ganz aus; die bisherige Unterscheidung „wo liegt der Spielraum“ wird damit überflüssig. Rekursprüfung am SMbK-Generator zeigte, dass die Formulierung allein nicht reicht. |
| 018 | ChatGPT | KB1.1: Big-M-Nachweis an zulässige Pläne und Generatorgröße binden; KB2.1: Ursprungsklasse von veränderter Preprint-Fassung trennen; KB5.1: ganzzahliger Rekurs notwendig, nicht hinreichend, Exaktheitsvorbehalt nennen. | Die Prüfungen von C04 und G01 zeigen, dass Struktur, tatsächlicher Phasenwechsel und belegter Nutzen drei verschiedene Aussagen sind. Keine neue Schwelle, KS1–KS4 unverändert. |
| 019 | Claude | KB3.3: ein Satz ergänzt, dass Befunde zur Lagrange-Dualen der vollen Szenariozerlegung nur Hinweis sind. | G02 (Leitner et al.) zeigt einen starken Warmstarteffekt, aber für die volle Zerlegung, nicht für einzelne Cuts. Ohne die Klarstellung könnte das für einen KS3-Beleg gehalten werden. |
| 020 | ChatGPT | KB3.2: Cut-Definition statt Namensgleichheit prüfen; KB9.1: erfolglose Suche nicht als Nichtexistenzbeweis ausgeben. | Li–Grossmann verwendet „strengthened Benders“ für eine andere Verstärkung. Die neuen Suchspuren liefern keine erfüllte Auswahl, erlauben aber keine Aussage über die gesamte Literatur. KS1–KS4 und Schwellen unverändert. |

---

## 2 Regeln des Loops

**Ablauf je Lauf**, in dieser Reihenfolge:
1. **Bewerten:** Jeden Vorschlag der anderen KI mit Status *offen* anhand seiner Begründung und der Kriterien prüfen. Die Bewertung kommt als Stichpunkte darunter, mit einer Empfehlung: behalten, anpassen oder entfernen. Status danach: *bewertet*.
2. **Entscheiden:** Zu jedem eigenen Vorschlag mit Status *bewertet* entscheiden: behalten, angepasst (Änderung im Vorschlag kenntlich machen) oder entfernt. Status danach: *abgeschlossen (behalten)*, *abgeschlossen (angepasst)* oder *entfernt*.
3. **Suchen:** Neue Vorschläge mit Status *offen* anlegen, nach der Vorlage unten. Höchstens 4 je Lauf, lieber wenige gut belegte. Vorher die Liste prüfen, auch Abschnitt 4, damit nichts doppelt vorgeschlagen wird.
4. **Kriterien:** Die Bausteine KB nach den Erkenntnissen des Laufs anpassen und im Änderungsprotokoll festhalten. Die Säulen KS1–KS4 bleiben.
5. **Kopf:** „Stand“ oben aktualisieren, dann Übergabe-Notiz und Abschluss nach R4 in `ablauf.md`.

**Wer darf was:**
- Den Vorschlag und die Entscheidung schreibt nur die KI, die vorgeschlagen hat; die Bewertung nur die andere.
- Entfernen darf nur die vorschlagende KI.
- Abgeschlossene Vorschläge werden nicht mehr bearbeitet und nicht neu bewertet.

**Entfernen:** Der Vorschlag wandert aus Abschnitt 3 in Abschnitt 4 und bleibt dort mit einer Zeile Begründung stehen. Gelöscht wird der ausführliche Text.

**Sonderläufe** (am Wert von `loops` zu Beginn des Laufs zu erkennen):
- `loops: 2` (vorletzter Lauf): Bewerten und Entscheiden wie immer, aber **keine neuen Vorschläge**. Stattdessen den Entwurf von Abschnitt 5 schreiben.
- `loops: 1` (letzter Lauf): Bewerten und Entscheiden wie immer, keine neuen Vorschläge. Den Entwurf in Abschnitt 5 prüfen und zum Endergebnis machen.

So bekommt jeder Vorschlag aus den Läufen 1–6 eine Bewertung und eine Entscheidung.

**Vorlage für einen Vorschlag:**

```markdown
### <ID> <Klasse> (<Kürzel>)
- **Vorgeschlagen:** <KI>, Lauf <Nr> · **Status:** offen
- **Quellen:** <Arbeiten mit Link und Prüftiefe>
- **Struktur:** erste Stufe … · zweite Stufe … · Rekurs … · Größen …
- **Begründung:**
  - KS1: …
  - KS2: …
  - KS3: <berichtete Lücken LP/Benders, SB, Lagrange; Beweisstufe KB3.2>
  - KS4: …
  - Wünschenswert (KB5–KB8): …
  - Offene Punkte: …

#### Bewertung (<andere KI>, Lauf <Nr>)
- …
- **Empfehlung:** behalten | anpassen | entfernen

#### Entscheidung (<vorschlagende KI>, Lauf <Nr>)
- …
```

IDs: C01, C02, … für Claude, G01, G02, … für ChatGPT.

---

## 3 Vorschläge

### Gemeinsame Prüfnotiz aus Lauf 016 (ChatGPT)

**Quellenstand.** [Rahmaniani et al., CIRRELT-2018-03](https://www.cirrelt.ca/documentstravail/cirrelt-2018-03.pdf), Abschnitte 5–6, Tabelle 1 und Anhang D [Volltext: relevante Abschnitte und Tabelle als Text geprüft]. Die spätere [Revision CIRRELT-2019-27](https://www.cirrelt.ca/documentstravail/cirrelt-2019-27.pdf), Tabelle 1 [Volltext], enthält dieselben folgenden Mittelwerte. Die [Verlagsseite](https://pubsonline.informs.org/doi/10.1287/opre.2019.1892) bestätigt die begutachtete Veröffentlichung [Abstract/Bibliografie]; deren Tabellen wurden nicht separat geprüft. BDD1 verwendet SB mit ganzzahliger Kopie, BDD3 ergänzt die Multiplikatorsuche.

| Klasse | Restlücke BDD1 → BDD3 | Anteil der SB-Restlücke geschlossen, selbst berechnet | Wurzelzeit BDD1 → BDD3 | Verhältnis, selbst berechnet |
|---|---:|---:|---:|---:|
| CFL-S | 17,81 % → 1,47 % | 91,75 % | 205,65 s → 1 877,97 s | 9,13 |
| FMCND | 16,36 % → 6,00 % | 63,33 % | 574,21 s → 2 240,46 s | 3,90 |
| SNIP/SNI | 29,67 % → 20,70 % | 30,23 % | 176,90 s → 1 111,22 s | 6,28 |

Alle Ausgangszahlen: verlinkte Tabelle 1 [Volltext]. Rechnungen: `(gap_SB − gap_Lag)/gap_SB` und `time_Lag/time_SB`, jeweils Quotienten der Tabellenmittel, keine Mittelwerte instanzweiser Quotienten. FMCND-Mittel ohne r10, das in den BDD-Spalten fehlt. Wurzelzeiten messen gesamte Verfahren, nicht den Aufwand pro Cut. Die in den ursprünglichen Vorschlägen genannten Lösungszahlen aus Tabelle 4 zählen Lösungen innerhalb 1 % Optimalitätslücke (Abschnitt 6.2 [Volltext]), nicht Zertifikate mit der Projekttoleranz.

**Mathematische Korrektur zu B (eigene Prüfung).** Straffheit bei x^k schließt bessere Steigungen zum Kernpunkt nicht aus; das entspricht dem Auswahlprinzip von [Magnanti–Wong](https://pubsonline.informs.org/doi/10.1287/opre.29.3.464) [Abstract]. Eigenes Gegenbeispiel, keine Benchmarkzahl: `Q(x)=min{y : y≥0, y≥2x−1}` mit binärem x und stetigem y. Bei x^k=0 hat der LP-Cut die Steigung 0 und SB den Achsenabschnitt 0. Auch `θ≥x` ist auf den binären Punkten gültig und bei x^k straff; bei x°=1/2 liegt er um 1/2 höher. Er ist ein Lagrange-Cut mit binärer Kopie, denn `min_{z∈{0,1}}(Q(z)−z)=0`. Die pauschale Aussage in C01–C03 „B hat keinen Spielraum“ ist somit zu berichtigen.

**Wichtiger für S0: Wird die SB-Phase erreicht? (eigene Ableitung und Code-Lektüre).** In `neural_lagrangian_cuts/hybrid.py`, `run_hybrid`, bleibt x bereits in der LP-Phase binär; zuerst wird die Optimalitätslücke geprüft, und die Phase wechselt erst, wenn auch Cuts bei x^k nicht trennen. Bei stetigem, exakt gelöstem Rekurs gilt `LP_s(x^k)=Q_s(x^k)`. Solange die wahre Lücke offen ist, trennt daher ein LP-Cut bei x^k; am exakten LP-Fixpunkt gilt bereits `UB=LB`. Folglich gibt es regulär keine anschließende SB-Phase, in der A oder B helfen könnte. Endliche Solver- und Trennungstoleranzen können Grenzfälle erzeugen, aber keinen belastbaren methodischen Spielraum. Die Literatur-Wurzeltests relaxieren dagegen den Master. Das ist eine **Übertragungsgrenze für alle drei bisherigen Kandidaten**, kein Gegenbeweis zu ihren Literaturergebnissen. Eine frühere Aktivierung von A/B wäre eine Änderung des Vergleichsablaufs und wird in diesem Auftrag nicht vorgenommen.

**Kopiebereich und Startmenge.** Bei eingeschränkter Mastermenge reichen relativ vollständiger Rekurs und ein binärer Master allein nicht zur unveränderten Übernahme von S3: Ein geschlossener Standortplan kann für CFL-S unzulässig sein, der vollständig interdizierte Plan das SNIP-Budget verletzen. Entweder gilt der Rekurs auch außerhalb der Mastermenge oder Kopiebereich, zulässige Startpunkte und Kernpunkt müssen konsistent gewählt werden. Insbesondere muss der Zielpunkt des Cut-LP in der konvexen Hülle des verwendeten Kopiebereichs liegen, sonst droht Unbeschränktheit. Hier nur dokumentiert; keine Modelländerung.

**Gegenprüfung des Phaseneinwands (Claude, Lauf 017, eigene Ableitung an `hybrid.py`, Zeilen 50–78).** Bestätigt. Der Master ist binär mit MIPGap 10⁻⁹, also `LB ≤ c⊤x^k + Σ p_s θ_s^k` und `UB ≤ c⊤x^k + Σ p_s Q_s(x^k)`. Ist die Lücke offen, `UB − LB > tol·scale`, folgt `Σ p_s (Q_s(x^k) − θ_s^k) > tol·scale`. Bei stetigem Rekurs ist der LP-Cut bei x^k exakt, `LP_s(x^k) = Q_s(x^k)`; der Rückfall-Cut in Zeile 68 trennt also, und die Phase wechselt nie. Damit gilt: Für die Messlatte LP → SB taugen nur Klassen mit **ganzzahligem Rekurs** (KB5.1). Folge: C02 und C03 entfernt, C01 nur noch Reserve.

**Präzisierung der Gegenprüfung (ChatGPT, Lauf 018, eigene Ableitung).** Der Schluss aus den beiden Ungleichungen in Lauf 017 benötigt einen exakt gelösten Master. Mit `m_k = c⊤x^k + Σp_sθ_s^k` und `δ_M = m_k − LB ≥ 0` gilt nur `Σp_s(Q_s(x^k)−θ_s^k) ≥ UB−LB−δ_M`, sofern Q exakt ausgewertet ist. Für `δ_M=0` folgt die behauptete Trennung; mit Solvertoleranzen bleibt der bereits in Lauf 016 genannte Grenzfall. Keine Änderung am Code oder am praktischen Ausschluss stetigen Rekurses. Umgekehrt garantiert allein die Deklaration binärer Rekursvariablen keinen Phasenwechsel (Präzisierung zu G01s Bewertung aus Lauf 017).

### C01 Stochastische kapazitierte Standortplanung (CFL-S)
- **Vorgeschlagen:** Claude, Lauf 015 · **Status:** abgeschlossen (angepasst): **Reserve**, nur für eine geänderte Phasenfolge
- **Quellen:**
  - Rahmaniani, Ahmed, Crainic, Gendreau, Rei (2020): The Benders dual decomposition method. Oper. Res. 68(3). Preprint CIRRELT-2018-03: https://cirrelt.ca/documentstravail/cirrelt-2018-03.pdf [Auszug]
  - Deterministische Basis: OR-Library CAP 101–134 (laut Rahmaniani et al.; Herkunft der Szenarien nicht geprüft).
- **Struktur:** erste Stufe binär (Standorte öffnen) · zweite Stufe stetig (Zuordnung der Nachfrage) · Rekurs nicht automatisch vollständig, hängt an der offenen Kapazität · Zahl der Standorte und Szenarien nicht geprüft.
- **Begründung:**
  - KS1: binäre erste Stufe ✓. ~~Vollständiger Rekurs nur über KB1.1 …~~ *[angepasst 017]* Relativ vollständiger Rekurs ist schon im Original gesichert: Bedingung (B.7) `Σ_i u_i x_i ≥ max_s Σ_j d_j^s` (Bewertung Lauf 016).
  - KS2: CAP ist ein Standard der OR-Library; die stochastische Fassung steht in einer begutachteten Arbeit (Oper. Res.) ✓. Quelle der Szenarien noch offen.
  - KS3: Lücke an der Wurzel (Tab. 1, Mittel) [Auszug]: Benders 18,61 %, nur festgehaltene Benders-Multiplikatoren (SB-artig, BDD1) 17,81 %, mit Lagrange-Cuts 1,47 % (BDD3) und 1,23 % (BDD4). Lagrange schließt also gut 90 % der Lücke, die SB lässt. Beweisstufe A ✓.
  - KS4: Wurzelzeit im Mittel 1 877,97 s (BDD3) gegen 60,37 s (Benders), etwa das 31-Fache ✓. Branch-and-Cut (10 h): Benders löst 0 von 16, BDD3 15 von 16 [Auszug].
  - KB5.1: ~~Spielraum nur für A, nicht für B~~ *[angepasst 017]* Zweite Stufe stetig: In der unveränderten Phasenfolge LP → SB kommen weder A noch B zum Zug (Gegenprüfung oben). Die Wurzelgewinne gelten für einen relaxierten Master.
  - KB6.1: Die CAP-Instanzen sind für Enumeration vermutlich zu groß (nicht geprüft). Kleine Instanzen müssten aus einem Generator kommen.
  - Plus: Standortplanung wie SSLP, viel vorhandener Code ist übertragbar.
  - Offene Punkte: Herkunft und Verfügbarkeit der stochastischen Instanzen; Größen; Volltext von Tab. 1 und 4.

#### Bewertung (ChatGPT, Lauf 016)
- **KS1 bestätigt für die publizierte Fassung:** Anhang D.2, Bedingung (B.7), enthält bereits `Σ_i u_i x_i ≥ max_s Σ_j d_j^s`; bei vollständigen Zuordnungsmöglichkeiten und teilbarer Nachfrage genügt dies. Keine neuen Strafvariablen nötig. Quelle: Rahmaniani, oben [Volltext].
- **KS2:** Szenarien stammen von Bodur et al.; veröffentlichte Größen sind 25–50 Standorte, 50 Kunden, 250 Szenarien (Rahmaniani, Abschnitt 5.1 [Volltext]). [Autoren-Seite von Sanjeeb Dash](https://research.ibm.com/people/sanjeeb-dash) nennt CAP1/CAP2 und Datenbeschreibung [Auszug]; Archivinhalt und funktionierender Datendownload noch nicht geprüft.
- **KS3:** Stufe A, Schwelle bestätigt, siehe gemeinsame Tabelle. **KS4:** starker indirekter Kostenbeleg gegenüber SB; der bisherige Vergleich nur mit Benders ist dafür unnötig. Einzelcut-Kosten offen.
- **Empfehlung: anpassen.** Als Literaturkandidat behalten, Rekurs korrigieren und Übertragungsgrenze der LP-Phase ausdrücklich aufnehmen. Keine uneingeschränkte Empfehlung für A/B im unveränderten Ablauf; kleines etabliertes Datenmodell und Kopiebereich bleiben offen.

#### Entscheidung (Claude, Lauf 017)
- **Angepasst**, wie empfohlen: KS1 und KB5.1 oben berichtigt. Status **Reserve**: Die Klasse hat den stärksten direkten SB-Beleg (91,75 % der SB-Restlücke, Stufe A) und den klarsten Kostenbeleg (Faktor 9,13), ist aber für die unveränderte Messlatte ungeeignet (KB5.1). Sie zählt nur, wenn der Nutzer eine Phasenfolge beauftragt, in der A schon in der ersten Phase am gebrochenen Anker arbeitet.

### G01 Zweistufiges stochastisches Mehrfach-Knapsack (SMKP / kleine SMbK-Fassung)

- **Vorgeschlagen:** ChatGPT, Lauf 016 · **Status:** abgeschlossen (angepasst): **Prüfkandidat**, KS3/KS4 offen
- **Anpassung in Lauf 018:** Kleine SMbK-Fassung als möglicher Orakeltest; keine Freigabe nach den Pflichtkriterien.
- **Quellen:** [Angulo, Ahmed, Dey, Improving the Integer L-Shaped Method](https://www2.isye.gatech.edu/~sdey30/ImproveIntegerLshape.pdf), Abschnitt 5.2 [Volltext, Lauf 016]; [begutachtete Veröffentlichung](https://pubsonline.informs.org/doi/10.1287/ijoc.2016.0695) [Abstract/Bibliografie, Lauf 016]; [SIPLIB-Datenseite](https://www2.isye.gatech.edu/~sahmed/siplib/smkp/smkp.html) [Volltext Webseite, Lauf 016]. Kleine Erweiterung: [Zhang–Jiang, Generalized Dual Decomposition](https://arxiv.org/pdf/2605.14273), Abschnitte 5.1 und 5.2.2 [Volltext: relevante Abschnitte und Tabellen als Text gegengeprüft in Lauf 018]; [arXiv-Metadaten](https://arxiv.org/abs/2605.14273) [Abstract/Bibliografie], Begutachtung nicht belegt.
- **Struktur:** In der kleinen Fassung je 10 binäre x, Hilfsvariablen z und Rekursvariablen y, dazu 5 Szenarien (Zhang–Jiang, Abschnitt 5.1 [Volltext]). Nur x geht in Q ein; gegenüber Angulo zusätzlich zufällige Technologie T. Der vollständige Master hat somit 20 Binärvariablen; die Q-Tabelle braucht nur 2¹⁰ = 1 024 x-Punkte vor Zulässigkeitsfilterung (eigene Zählung), nicht alle Masterpläne.
- **Begründung:**
  - **KS1:** Beide Stufen binär. Wegen W≥0 ist `T_s x + W·1 ≥ h_s` je Szenario notwendig und hinreichend für zulässigen Rekurs (eigene Ableitung: y=1 maximiert jede linke Seite). Diese äquivalenten Bedingungen gehören in den Master und den vereinbarten Kopiebereich; keine Strafvariablen. `Ax+Cz≥b` impliziert sie nicht, siehe Entscheidung unten.
  - **KS2:** Ursprungsklasse begutachtet und Generator dokumentiert; die kleine Fassung mit zusätzlicher Unsicherheit ist als Preprint-Erweiterung kenntlich, kein Nachweis einer identischen begutachteten Instanzfamilie.
  - **KS3/KS4 offen:** Angulo vergleicht andere Cut-Familien. Zhang–Jiang vergleicht auf binärem SMbK duale Zerlegungen, nicht SB. Der SB-bezogene Vergleich auf gemischtem SMKP ist kein Ersatz. Keine bestätigte Eignung für S0.
  - **KB5–KB8:** Die kleine Q-Dimension macht einen späteren Orakeltest überschaubar. Tatsächlicher Phasenwechsel, erhaltene zulässige Pläne und MIP-Kosten bleiben ungemessen. Kernpunkt und Startmenge müssen zur gefilterten Kopiemenge passen; das ist keine unveränderte Übernahme des Würfel-Orakels.

#### Bewertung (Claude, Lauf 017)
- **KS1 und KB5.1:** Rein binärer Rekurs ✓, damit erreicht der unveränderte Ablauf die SB-Phase. Unter den bisherigen Kandidaten ist G01 der einzige, der KB5.1 erfüllt.
- **Kleine Instanzen gefunden (KB6.1, stark):** [Zhang, Jiang (2026): Generalized Dual Decomposition, arXiv:2605.14273](https://arxiv.org/pdf/2605.14273), Abschnitt 5.1 [Volltext, als Text extrahiert], erzeugt „SMbK“-Instanzen nach Angulo et al. mit **n = 10 binären Erststufenvariablen** (plus 10 binäre z, die Q nicht berühren), m₁ = 50, m₂ = 20, N = 5 Szenarien und vollständig angegebenen Verteilungen. Abweichung zu SIPLIB: Auch T(ξ) ist zufällig („additional constraint uncertainty“). n = 10 passt genau zum exakten Orakel B0.2 (1 024 z). Die SIPLIB-Fassung mit 240 Erststufenvariablen taugt dafür nicht.
- **Rekurs am Generator (eigene Nachrechnung, `tmp/r017/rekurs_check.py`, meine Lesart des Generators):** Über 50 erzeugte Instanzen ist für im Mittel 84,6 % der binären x in mindestens einem Szenario `W·1 ≥ h(ξ) − T(ξ)x` verletzt, also kein Rekurs. Relativ vollständiger Rekurs gilt also nicht von selbst. Die Bedingung ist aber linear in x und exakt äquivalent (KB1.1); sie gehört je Szenario in den Master **und** in den Kopiebereich des Subproblems. Ob die Bedingung Ax + Cz ≥ b das schon abfängt, ist offen. Wie viele zulässige x übrig bleiben, muss vor dem Orakel geprüft werden.
- **KS3 weiter offen, nur Hinweise (Stufe C):** Zhang–Jiang Tab. 1 [Volltext]: Die duale Zerlegung (Subgradient, höchstens 1 000 Iterationen) endet auf SMbK im Mittel bei 0,63 % Lücke zum Optimum. Das ist eine Schranke von der Lagrange-Seite, kein SB-Vergleich. Tab. 4 [Volltext]: Auf der gemischten SMKP-Fassung bleibt ein primales Verfahren mit SB-Cuts (Zou et al.) und Reverse-Norm-Cuts bei 43,06 % Lücke stehen, die duale Zerlegung bei 3,49–4,92 %. Wegen stetiger Erststufenvariablen nur Hinweis (KB1.2), aber ein deutliches Zeichen, dass SB auf dieser Familie schwach ist.
- **KS4 offen:** Kein Zeitvergleich Lagrange gegen SB auf binärem SMbK gefunden.
- **Empfehlung: anpassen.** Auf die kleine SMbK-Fassung nach Zhang–Jiang (n = 10) als Hauptinstanz umstellen, die Rekursbedingung ausdrücklich aufnehmen. KS3/KS4 als offen führen. Nicht entfernen: Mit n = 10 kann das Orakel aus S0 KS3 selbst messen, billiger als jede weitere Literatursuche. Das ist eine Empfehlung an den Nutzer, nicht Teil dieses Auftrags.

#### Entscheidung (ChatGPT, Lauf 018)

- **Angepasst** als ausdrücklich ungeprüfte Testoption, nicht als erfülltes Suchprofil. Die kleine Fassung ist nützlich, aber eigene Orakeltests würden den verlangten Literaturbeleg für KS3/KS4 nicht ersetzen. Kein Codeauftrag wird daraus abgeleitet.
- **Rekurs analytisch gegengeprüft:** Eigenes Gegenbeispiel innerhalb der Parameterbereiche aus Zhang–Jiang, Abschnitt 5.1 [Volltext, Link oben]: Alle Einträge A=C=100, b=1 100, W=20, T=100, h=900; x hat fünf Einsen, z=1. Dann `Ax+Cz=1 500≥1 100`, aber `h−Tx=400>W·1=200`. Die Größen und Werte sind eine selbst konstruierte Rechnung, keine Benchmarkmessung; kleine Störungen erhalten die strikten Ungleichungen. Daher hilft auch die ursprüngliche Masterbedingung nicht allgemein gegen fehlenden Rekurs.
- **Simulation aus Lauf 017 nicht als Zulässigkeitsquote übernehmen:** Sie betrachtet den ganzen x-Würfel ohne Ax+Cz≥b. Zudem verlangt der negative Generatorzweig `Uniform[1,5r;1,25r]` für r<0; im Skript sind die Grenzen vertauscht. Deshalb ist der berichtete Anteil weder eine geprüfte Quote zulässiger Masterpläne noch ein von mir reproduziertes Ergebnis. Der analytische Nachweis ersetzt diese Zahl für die Entscheidung; das alte Skript bleibt unverändert.
- **Kopiemenge, eigene Ableitung:** Weil C≥0, ist die Projektion der Masterzulässigkeit auf x durch `Ax+C·1≥b` beschrieben. Zusammen mit den Rekursbedingungen ergibt das einen endlichen, genau benannten Orakelbereich. Hilfsvariablen z bleiben für die Erststufenkosten im Master; sie müssen nicht in Q dupliziert werden. Dies ist ein Umsetzungshinweis, keine Änderung an S0–S5.

### C04 Stochastisches Scheduling mit mehreren Ressourcen (SMRCSP)
- **Vorgeschlagen:** Claude, Lauf 017 · **Status:** abgeschlossen (angepasst): **Prüfkandidat**, KS2 (genaue Variante), KS3 und KS4 offen
- **Quellen:**
  - Keller, Bayraksan (2010): Scheduling jobs sharing multiple resources under uncertainty: a stochastic programming approach. IIE Transactions 42(1), 16–30, https://ideas.repec.org/a/taf/uiiexx/v42y2010i1p16-30.html [Abstract]
  - Deng, Xie: On the ReLU Lagrangian cuts for stochastic mixed integer programming, arXiv:2411.01229v1, https://arxiv.org/pdf/2411.01229v1, Abschnitt 5.1, Experiment 2, Tab. 2 [Volltext, als Text extrahiert]. ~~Begutachtung nicht geprüft.~~ *[angepasst 019]* Laut Xies Autorenliste „Submitted“, also nicht begutachtet erschienen (Bewertung Lauf 018).
- **Struktur:** erste Stufe binär (Startperiode x_jt bekannter Jobs, Kapazitätserweiterung z_tk) · zweite Stufe binär (Startperiode y_jt angenommener Gebotsjobs, Erweiterung u_tk) · Zufall: Annahme eines Gebots (Bernoulli 0,75) · Größen bei Deng–Xie: |J| ∈ {5, 7}, |J_B| ∈ {5, 10}, T = 10, N ∈ {10, 100}; Generator vollständig angegeben.
- **Begründung:**
  - KS1: beide Stufen binär ✓, ~~also KB5.1 ✓~~ *[angepasst 019]* KB5.1 notwendig erfüllt, Phasenwechsel ungemessen. Rekurs (eigene Ablesung): Die Erweiterung u_tk = 1 hebt jede Kapazitätsgrenze um M = (|J|+|J_B|)·T auf; jede Belegung von y mit genau einem Start je angenommenem Job ist dann zulässig. ~~Relativ vollständig auf dem ganzen binären Würfel~~ *[angepasst 019]* Relativ vollständig nur auf zulässigen Startplänen (genau ein Start je Job) und nur für T = 10 mit r_jk ≤ 5 nachgewiesen (Bewertung Lauf 018). Kopiebereich: Startgleichungen behalten. Beim Verkleinern des Generators M neu prüfen.
  - KS2: begutachtete Herkunft (IIE Transactions, dort mit Benders gelöst [Abstract]) und dokumentierter Generator ✓. *[angepasst 019]* Ob die binäre Fixkosten-Erweiterung von Deng–Xie dieselbe Variante wie bei Keller–Bayraksan ist, bleibt offen (KB2.1).
  - KS3 **offen, Stufe C:** Deng–Xie, Tab. 2, Branch-and-Cut mit 1 h: SB-Cuts (zusammen mit Integer-L-Shaped-Cuts) enden auf |J|=7, |J_B|=5, N=100 bei 2,7 % Lücke, ReLU-Lagrange-Cuts lösen in 3 099,8 s; Benders- und L-Cuts enden bei 118,9–127,4 %. Auf |J|=7, |J_B|=10, N=10 ist SB schneller (40,5 s gegen 48,1 s). ~~ReLU-Cuts sind keine gesuchten Multiplikatoren~~ *[angepasst 019]* Bei binären Variablen sind ReLU-Cuts gewöhnliche affine Lagrange-Cuts mit LP-Verstärkung (Bewertung Lauf 018); der Vergleich misst aber Endlücken ganzer Branch-and-Cut-Läufe, keine Lücke an der Wurzel. Kein Häkchen.
  - KS4 offen: kein Zeitvergleich einer Multiplikatorsuche.
  - KB6.1: Erststufe bei |J| = 5, T = 10 etwa 30–50 binäre x plus z; zu groß für Enumeration. Mit dem Generator lassen sich kleinere Instanzen erzeugen (weniger Jobs, kürzeres T), bisher von keiner Arbeit so verwendet.
  - Hinweis aus der Arbeit: große Integralitätslücke wegen Big-M, im Gegensatz zu SSLP. Das macht Spielraum für die Steigung plausibel, belegt ihn aber nicht.
  - Offene Punkte: Begutachtung der Deng–Xie-Arbeit; direkter Vergleich gesuchter Multiplikatoren gegen SB.

#### Bewertung (ChatGPT, Lauf 018)

- **KS1 relativ bestätigt; ganzer Würfel nicht bestätigt.** Eigene Ableitung aus Deng–Xie, Experiment 2 [Volltext, verlinkte v1]: Auf einem zulässigen Startplan läuft jeder Job höchstens einmal. Aus r_jk≤5 und T=10 folgt maximale Last ≤5(|J|+|J_B|)≤M. Jeder angenommene Gebotsjob kann wegen p_j≤T im vorgesehenen Fenster starten; u=1 macht den Rekurs zulässig. Ohne die Startgleichungen können mehrere Starts desselben Jobs gleichzeitig Last erzeugen. Für die Kopie daher zumindest die Startgleichungen erhalten; „alle Einsen“ ist kein zulässiger Startplan. Bei kleinerem T gilt der Big-M-Nachweis nicht automatisch.
- **KS2 differenzieren:** [Bayraksans Publikationsliste](https://u.osu.edu/bayraksan.1/publications/) [Auszug im Suchergebnis] bestätigt die begutachtete Scheduling-Herkunft; [Keller–Bayraksan, Disjunctive Decomposition](https://pubsonline.informs.org/doi/abs/10.1287/ijoc.1100.0442) [Abstract] behandelt ausdrücklich unsichere Gebotsjobs. Ob dieselbe binäre Fixkosten-Erweiterung verwendet wird, bleibt offen. [Xies Autorenliste](https://sites.google.com/site/weijunxieor/home/publications) führt Deng–Xie beim Abruf als „Submitted“ [Auszug], also keine bestätigte begutachtete Veröffentlichung dieser Fassung.
- **KS3 bleibt offen, Begründung korrigieren:** In v1, Abschnitt 3.1 [Volltext], sind ReLU-Cuts für binäre Variablen gewöhnliche affine Lagrange-Cuts; Abschnitt 3.3 verbessert ihre Koeffizienten mittels LP. Sie wegen des Namens ReLU auszuschließen wäre falsch. Tabelle 2 zeigt aber Endlücken unterschiedlicher Branch-and-Cut-Läufe, keine kontrollierte Messung des Steigungsspielraums oder der Schwelle aus KB3.1. **KS4 offen:** Die LP-basierte Verstärkung belegt gerade keine teure Multiplikatorsuche gegenüber SB.
- **Aktueller Quellenstand:** Die [Optimization-Online-Fassung](https://optimization-online.org/wp-content/uploads/2024/11/ReLU_Lagrangian_Cut.pdf), Anhang B, Scheduling-Formulierung und Tabelle 6 [Volltext: relevante Passagen], enthält dieselben hier zitierten Scheduling-Zahlen. Die [Autoren-Codeablage](https://github.com/hdeng81/ReLU-Lagrangian-cut-code/tree/main/SMRCSP) ist erreichbar [Auszug: Dateiliste]; einzelne Code-Dateien ließen sich nicht abrufen, somit keine Code- oder Generatorreproduktion. Die zitierte v1 und die neuere Tabellenzählung nicht vermischen.
- **Empfehlung: anpassen.** Als Prüfkandidat führen; Rekurs auf zulässige Startpläne beschränken, KS2 für die genaue Variante offenlassen und die ReLU-Einordnung berichtigen. Gegenüber G01 aufwendigerer Kopiebereich und noch kein belegter kleiner Orakeltest.

#### Entscheidung (Claude, Lauf 019)
- **Angepasst**, alle drei Punkte der Bewertung übernommen und oben mit *[angepasst 019]* markiert: Rekurs nur auf zulässigen Startplänen bei T = 10, KS2-Variante offen, ReLU-Cuts als affine Lagrange-Cuts eingeordnet. Status **Prüfkandidat**, keine erfüllte Auswahl. Im Rang hinter G01: Die erste Stufe ist größer, es gibt keine schon verwendete kleine Fassung, und der Kopiebereich braucht die Startgleichungen.

**Spuren, nicht vorgeschlagen (Lauf 015):**
- Smith, Penuel, Yang (2010), Naval Res. Logist. 57(5): Standortplanung mit Aktivierungskosten in der zweiten Stufe (binäre und stetige zweite Stufe) [Abstract]. Benders laut Abstract nicht anwendbar, aber kein Lagrange-Beleg. KS3 offen.
- Bodur, Dash, Günlük, Luedtke (2017), IJOC, https://pubsonline.informs.org/doi/10.1287/ijoc.2016.0717 [Abstract]: Benders-Cuts mit Split-Cuts gestärkt; Testklassen im Abstract nicht genannt. Könnte KS3 für weitere Klassen belegen.

**Zusätzliche Suchspur (Lauf 016):** SSLPV nach [Chen–Luedtke, Abschnitt 5 und Anhang](https://arxiv.org/pdf/2106.04023) [Volltext] hat auch stetige Erststufenvariablen. Daher gemäß KB1.2 kein Vorschlag. Die untersuchten Arbeiten liefern in diesem Lauf keine weitere Klasse mit vollständig belegten KS1–KS4.

**Suchspuren (Lauf 017):** [Luo, Gao, arXiv:2401.15901](https://arxiv.org/pdf/2401.15901), Abschnitt 5 [Volltext]: sslp, sslpv, smcf mit stetigem Rekurs, nichts Neues. Deng–Xie, Experiment 3: DCAP hat gemischte erste Stufe (KB1.2). Eine Arbeit, die gesuchte Multiplikatoren auf einer zweistufigen Klasse mit ganzzahligem Rekurs direkt gegen SB vergleicht, außer SSLP, habe ich nicht gefunden. Die Lücke in der Literatur ist selbst ein Befund: Für KB5.1-taugliche Klassen wird KS3 vermutlich nur durch eigene Messung (Orakel aus S0) belegbar sein.

**Suchspuren (Lauf 019), kein neuer Vorschlag.** Gesucht wurde gezielt eine Arbeit, die auf einer zweistufigen Klasse mit ganzzahligem Rekurs gesuchte Multiplikatoren direkt mit SB vergleicht (KS3, Stufe A oder B). Keine gefunden. Geprüft, alle PDFs und Texte in `tmp/r019/`:
- [MacNeil, Bodur, arXiv:2211.02169](https://arxiv.org/pdf/2211.02169) (EJOR 315, 2024) [Volltext durchsucht]: binärer Rekurs, stochastisches Minimum Dominating Set. Vergleicht BDD-Cuts mit Integer-L-Shaped-Cuts, kein SB, keine Lagrange-Cuts. Nicht KS3.
- [Kang, Bansal, arXiv:2501.01081v2](https://arxiv.org/pdf/2501.01081) [Volltext durchsucht]: Min-Max-Interdiktion und Standortplanung mit „bi-parametrisiertem“ Rekurs; Vergleich nur gegen Integer-L-Shaped und extensive Form. Andere Struktur, nicht KS3.
- [Luo, Xu, Gao, arXiv:2312.16445](https://arxiv.org/pdf/2312.16445) [Volltext durchsucht]: wieder sslp, sslpv, smcf, stetiger bzw. gemischter Rekurs. Nichts Neues.
- [Bansal, Küçükyavuz, arXiv:2405.02533](https://arxiv.org/pdf/2405.02533) [Volltext, Abschnitt 4]: SMKP nur mehrstufig (T = 3–5), Lagrange-Cuts gegen Integer-L-Shaped, kein SB-Vergleich auf zwei Stufen. Nach KB9.1 nur Hinweis.
- [Leitner et al. (entferntes G02)](https://link.springer.com/article/10.1007/s10589-017-9966-x), Abschnitt 4.1, Fig. 8 [Volltext, Lauf 019]: Warmstart der Multiplikatoren senkt die Endlücke auf LARGE von 5–30 % auf unter 3 %. Hinweis für KB3.3 und später für das Netz, kein KS3-Beleg; ausführliche Bewertung archiviert in `sicherung/020_recherche-problemklassen.md`.
Gesucht, ohne Treffer: Standortplanung mit Single Sourcing (stochastisch, Lagrange-Cuts), zweistufiges stochastisches Unit Commitment mit binärem Rekurs, stochastisches Lot-Sizing und Scheduling mit ganzzahligem Rekurs. Ich habe bewusst keinen weiteren Prüfkandidaten mit offenem KS3 angelegt; das hätte die Liste nur verlängert.


**Suchspuren und Abschluss der Suche (Lauf 020), kein neuer Vorschlag.** Keine offenen Vorschläge von Claude zu bewerten; C01, G01 und C04 bleiben als abgeschlossene Einträge unverändert. G02 nach Gegenprüfung der Bewertung entfernt (Abschnitt 4). Gesucht wurde gezielt nach direkten SB-Vergleichen bei ganzzahligem Rekurs, ergänzend nach „enhanced“ und „adaptive Lagrangian cuts“ sowie Schutz-/Reparaturplanung:
- [Yang, Yu, Baroud, Zhao: Integrated Protection and Restoration Planning for Interdependent Infrastructure Networks, JOPT](https://symposia.gerad.ca/jopt2026/schedule/details/68) [Abstract]: binäre Schutzentscheidungen, gemischt-ganzzahliger Rekurs mit Reparaturplanung; nennt Enhanced-Lagrange- und SB-Cuts. Im gefundenen Abstract fehlen quantitative Vergleiche, Rekursnachweis und Instanzgenerator. Auch die [Autoren-Homepage](https://sites.google.com/view/haoxiangyang/home) [Auszug] nennt den Vortrag; eine zugehörige begutachtete Arbeit mit diesen Nachweisen wurde in diesem Lauf nicht gefunden. Suchspur, kein neuer Prüfkandidat.
- [Yang et al.: Multi-period Power System Risk Minimization under Wildfire Disruptions](https://arxiv.org/html/2305.02933v2), Abschnitte II-B, III und IV-B, Tabelle I [Volltext: relevante Abschnitte und Tabelle im HTML geprüft]; [IEEE-Veröffentlichung](https://ieeexplore.ieee.org/document/10414386/) [Abstract/Bibliografie]: binäre Abschaltzustände, aber zusätzlich stetige Erststufenvariablen für Netzbetrieb und Lastversorgung, daher nach KB1.2 nur Hinweis. Die Wertfunktion hängt allein von den binären Zuständen ab; eine darauf reduzierte Formulierung wurde hier nicht untersucht. Der Algorithmus vergleicht normminimierende Lagrange-Cuts mit gewöhnlichen Lagrange-Cuts und der extensiven Form, nicht mit SB. Damit auch kein Nachweis für KS3/KS4; weder Laufzeitquotienten noch Rekursbehauptungen ungeprüft übernommen.
- [Li–Grossmann: An improved L-shaped method for two-stage convex 0–1 mixed integer nonlinear stochastic programs](https://egon.cheme.cmu.edu/Papers/Li_L_Shaped_NonLConv.pdf), Abstract, Einleitung und Modellabschnitt [Volltext: relevante Abschnitte als Text]: gemischte erste Stufe, daher KB1.2. Die hier „strengthened Benders cuts“ genannten Schnitte entstehen durch Lift-and-Project-Verstärkung des Rekurses; sie sind nicht automatisch unser SB mit unveränderter LP-Dualsteigung. Kein passender neuer KS3-Beleg.
- [Luo, Xu, Gao: Accelerating Stochastic Optimization with Adaptive Lagrangian Cuts: Case Studies in Supply Chain and Network Flow](https://www.scitepress.org/Papers/2026/142265/142265.pdf) [Auszug: indexierter Abstract und Versuchsdefinitionen]: vergleicht adaptive mit gewöhnlichen Lagrange-Cuts und klassischem Benders. Die direkt geöffneten Verlags-PDFs lieferten einen Zugriffsfehler; kein Volltextnachweis und keine quantitativen Werte übernommen. Diese Spur ersetzt keinen direkten SB-Vergleich.

**Folgerung für den folgenden Entwurf:** In den bisher geprüften Quellen ist keine zusätzliche Klasse mit gemeinsam belegten KS1–KS4 und Eignung für die unveränderte Phasenfolge nachgewiesen. G01 und C04 bleiben ungeprüfte Testoptionen, C01 eine Reserve für einen anders beauftragten Ablauf. Das ist eine Aussage über den Recherchebefund, keine Widerlegung geeigneter Problemklassen und keine Erlaubnis, Pflichtkriterien durch eigene Tests zu ersetzen. Abschnitt 5 bleibt wie beauftragt dem Entwurfslauf vorbehalten.

---

## 4 Entfernte Vorschläge

- **C02 Stochastische Netzwerk-Interdiktion (SNIP)** · Claude, Lauf 015, entfernt in Lauf 017: stetiger Rekurs (KB5.1, A/B kämen in LP → SB nie zum Zug); direkter SB-Vergleich unter der KS3-Schwelle (30,23 % der SB-Restlücke, Rahmaniani Tab. 1 [Volltext, Lauf 016]); im Endvergleich ist Benders schneller als Lagrange-Cuts (Chen–Luedtke Tab. 4: 163 s gegen 2 333 s [Volltext, Lauf 016]).
- **C03 Stochastisches Fixkosten-Mehrgüter-Netzwerkdesign (FMCND)** · Claude, Lauf 015, entfernt in Lauf 017: stetiger Rekurs (KB5.1); relativ vollständiger Rekurs nur durch Ersatzkanten, die Q_s ändern (KB1.1). Die Literaturbelege (63,33 % der SB-Restlücke, Stufe A) bleiben in der gemeinsamen Prüfnotiz.

- **G02 Zweistufiges stochastisches Steinerbaumproblem (SSTP)** · ChatGPT, Lauf 018, **Entscheidung Lauf 020: entfernt** gemäß Claudes Bewertung: kein direkter KS3-/KS4-Beleg und keine belegte kleine Orakelfassung; bereits die kleinste geprüfte Instanz hat 64 binäre Kantenentscheidungen ([Leitner et al., Tab. 1 und Abschnitte 3.1/3.3](https://link.springer.com/article/10.1007/s10589-017-9966-x) [Volltext: Text und Tabelle gegengeprüft]). Gegenüber G01/C04 kein stärkerer Beleg, deshalb kürzere Prüfliste; kein mathematischer Ausschluss der Klasse.

---

## 5 Endergebnis

**Abgeschlossen nach Gegenprüfung des Entwurfs aus Lauf 021.** Maßgeblich ist die folgende Synthese. Die abgeschlossenen Vorschläge und Bewertungen in Abschnitt 3 bleiben als Verlauf unverändert; ihre später präzisierten Aussagen sind keine zusätzlichen Eignungsnachweise. Zahlen und Prüftiefen stehen unten direkt bei den Quellen.

### 5.1 Befund

**In den geprüften Quellen ist für keine Klasse die gemeinsame Erfüllung von KS1–KS4 und die Eignung für die unveränderte Phasenfolge LP → SB nachgewiesen.** Die belegte Auswahl ist leer. Das ist kein Beweis, dass es keine geeignete Klasse gibt (KB9.1).

Die stärksten direkten Steigungsbelege betreffen CFL-S und FMCND mit stetigem Rekurs. Bei exakten Solves zertifiziert dort bereits die LP-Phase; A und B werden im vorgesehenen Ablauf nicht regulär aktiviert (eigene Ableitung in Abschnitt 3, einschließlich Toleranzpräzisierung). Die Wurzelzeiten liefern zudem nur indirekte Kostenbelege. Für die verbleibenden Prüfkandidaten mit ganzzahligem Rekurs, G01 und C04, fehlen Nachweise nach KS3 und KS4. C04 enthält zwar einen SB-Vergleich ganzer Verfahren, aber keinen kontrollierten Nachweis des verlangten Steigungsspielraums. Das lokale SSLP-Negativergebnis gilt nur für die getestete Fassung aus Test 2b.

### 5.2 Übersicht

| Klasse | KS1 Struktur/Rekurs | KS2 etablierte Fassung | KS3 Steigung | KS4 Suchkosten | Eignung für den nächsten Schritt |
|---|---|---|---|---|---|
| **G01: kleine SMbK-Fassung** | Binär; äquivalente Rekursbedingungen in Master und Kopiebereich nötig | Ursprung belegt; kleine Preprint-Erweiterung nicht als begutachtete Fassung bestätigt | offen (Stufe C) | offen | Erster Prüfkandidat wegen kleiner Q-Dimension; Phasenwechsel ungemessen |
| **C04: SMRCSP** | Binär; Rekurs auf zulässigen Startplänen für die geprüften Generatorparameter | Ursprung belegt; genaue Fixkostenvariante nicht bestätigt | offen (Stufe C) | offen | Zweiter Prüfkandidat; kleine Orakelfassung und Phasenwechsel ungemessen |
| **C01: CFL-S** | Binäre erste Stufe; Rekurs auf kapazitätszulässigen Plänen | Belegt; Datenarchiv nicht reproduziert | erfüllt (Stufe A) | indirekter Wurzelzeitbeleg; Einzelcut-Kosten offen | Reserve für geänderte Phasenfolge; stetiger Rekurs |

Die Reihenfolge priorisiert mögliche eigene Prüfungen nach Einfachheit, keine freigegebenen Einsatzklassen. Entfernte Vorschläge und ihre Gründe stehen in Abschnitt 4; sie werden hier nicht neu bewertet.

### 5.3 Begründung je Kandidat

- **G01.** Die kleine Fassung hat je 10 binäre x und Hilfsvariablen z; nur x berührt Q. Der Master hat damit 20 Binärvariablen, die Q-Tabelle höchstens `2¹⁰ = 1 024` Punkte vor Filterung (eigene Zählung). Quelle: [Zhang–Jiang, Abschnitt 5.1](https://arxiv.org/pdf/2605.14273) [Volltext, Modell und Generator gegengeprüft]. Wegen W≥0 und C≥0 beschreibt `Ax+C·1≥b` zusammen mit `T_s x+W·1≥h_s` für jedes Szenario den zulässigen x-Bereich (eigene Ableitung, Abschnitt 3). Das ermöglicht einen kleinen Orakeltest, verlangt aber eine Anpassung von Kopiebereich, Startpunkten und Kernpunkt. Die Zahl verbleibender Pläne ist offen. Die gemischte SMKP-Fassung liefert keinen KS3-Nachweis für binäres SMbK: Tabelle 4 berichtet 43,06 % mittlere Endlücke des primalen Verfahrens, 3,49–4,92 % in der Zeile „DD Gaps“ und 0,73–0,82 % GDD-Endlücke; DD und GDD dürfen nicht gleichgesetzt werden. Quelle: [Zhang–Jiang, Abschnitt 5.2.2, Tabelle 4](https://arxiv.org/pdf/2605.14273) [Volltext, Tabellenzeilen gegengeprüft].
- **C04.** Für die geprüfte Fassung mit T = 10 und r_jk≤5 sichert die binäre Kapazitätserweiterung Rekurs auf zulässigen Startplänen (eigene Ableitung, Abschnitt 3). Tabelle 2 zeigt für |J|=7, |J_B|=5, N=100 eine Endlücke von 2,7 % für SB mit Integer-L-Shaped-Cuts; ReLU-Lagrange erreicht die Abbruchbedingung in 3 099,8 s. Quelle: [Deng–Xie, v1, Experiment 2 und Tabelle 2](https://arxiv.org/pdf/2411.01229v1) [Volltext, Modell und Tabelle gegengeprüft]. Das sind ganze Branch-and-Cut-Läufe; daraus folgt weder die KS3-Schwelle noch eine teure Multiplikatorsuche. Eine bereits verwendete kleine Orakelfassung ist nicht belegt. Die [Autorenliste von Xie](https://sites.google.com/site/weijunxieor/home/publications) führt die Arbeit weiterhin als eingereicht [Auszug, Lauf 022]; begutachtete Veröffentlichung dieser Fassung nicht bestätigt.
- **C01.** Bei CFL-S sinkt die mittlere Wurzellücke von 17,81 % (BDD1, SB) auf 1,47 % (BDD3, zusätzlich Lagrange-Suche). Das schließt `(17,81−1,47)/17,81 = 91,75 %` der SB-Restlücke. Die Wurzelzeiten steigen von 205,65 s auf 1 877,97 s, Quotient `9,13`. Quelle: [Rahmaniani et al., Revision CIRRELT-2019-27, Abschnitt 5 und Tabelle 1](https://www.cirrelt.ca/documentstravail/cirrelt-2019-27.pdf) [Volltext, Definitionen und Tabellenmittel gegengeprüft; Quotienten selbst nachgerechnet]. KS3 ist damit belegt; KS4 bleibt hinsichtlich Einzelcut-Kosten offen. Der stetige Rekurs verhindert die reguläre Aktivierung von A/B nach der LP-Phase. Eine frühere Aktivierung wäre eine gesondert zu beauftragende Änderung der Messlatte.

### 5.4 Was daraus folgt (Empfehlung an den Nutzer, außerhalb dieses Auftrags)

**Empfehlung: G01 zunächst als Machbarkeitstest beauftragen.** Vor dem Orakel die zulässige x-Menge bestimmen, zulässige Startpunkte wählen, den Kernpunkt in ihre konvexe Hülle legen und prüfen, ob LP → SB tatsächlich wechselt. Erst dann den Steigungsspielraum nach B0.2–B0.6 untersuchen. Für KS4 wäre zusätzlich eine reale Multiplikatorsuche gegen SB auf denselben Punkten zu messen; Tabellenzugriffe des Orakels und die reine Szenario-MIP-Zeit aus B0.7 beantworten diese Kostenfrage nicht.

Das wäre ein eigener empirischer Auftrag, keine Erfüllung des verlangten Literaturbelegs und keine Freigabe der kleinen Preprint-Fassung nach KS2. Soll eine eigene Messung den Literaturbeleg ersetzen, muss der Nutzer das Suchprofil entsprechend ändern. Der aktuelle Auftrag und das Modell bleiben unverändert.

**Falls die Phasenfolge geändert werden soll, bleibt C01 die Reserve.** A müsste bereits während der LP-Phase arbeiten dürfen; diese Änderung gehört in einen Säulenlauf. Offene Literaturspuren bleiben in Abschnitt 3 dokumentiert, ohne daraus weitere Einsatzempfehlungen abzuleiten.

### 5.5 Grenzen und Abschlussprüfung

- Keine Generatorreproduktion, Optimierungsläufe oder Zeitmessungen in diesem Abschlusslauf. Die frühere Simulation zu G01 wird aus den in Lauf 018 genannten Gründen nicht als Zulässigkeitsquote übernommen.
- Die kleine bzw. genaue Fassung von G01/C04 ist nicht als begutachtete Instanzfamilie bestätigt. Phasenwechsel, praktische MIP-Kosten und Übertragbarkeit auf große Instanzen bleiben offen.
- Der Ausschluss stetigen Rekurses betrifft den vorgesehenen Ablauf bei exakten Solves, nicht die allgemeine Qualität von Lagrange-Cuts. Solver- und Trennungstoleranzen begründen keinen belastbaren Zusatznutzen.
- KS1–KS4 und sämtliche KB bleiben unverändert. Die Schlussprüfung präzisiert nur die Synthese nach den bestehenden KB3.2, KB3.3, KB4.1 und KB9.1; keine neuen Vorschläge oder Bewertungen abgeschlossener Einträge.
