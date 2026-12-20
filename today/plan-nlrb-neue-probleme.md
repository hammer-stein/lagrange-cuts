# NLrb auf weiteren Problemen: Plan (Stand 19.12.2026)

## 0. Festlegungen des Nutzers

- **Modell:** NLrb in der Bauform aus dem Schlusslauf. Das ist Bauform C: U-B ohne Attention, ohne Verlauf, ohne T3
  (`BDD3/SSLP/netz_sslp/nacht/AUSWERTUNG_BAUFORM.md`).
  - Offen ist nur, ob nach der Nachmessung von Saat 3 (Auftrag in Commit cbb34606) eine der drei Erweiterungen
    (Attention, Verlauf, T3) doch dazukommt.
  - Danach wird das Modell eingefroren (Commit-Hash im Protokoll). Bis zum Ende dieses Plans ändern wir nichts mehr
    an der Methode.
- **Bewertung:** wie bisher mit zwei Wechselregeln: Paper-Regel (Hauptmethode) und Orakel-Wechsel.
- **Bezug:** je Problem in zwei Stufen, nach der Regel in Abschnitt 2.
  - **Grundsatz (Nutzer, 19.12.):** Je Problem treten nur Verfahren an, die in der Literatur **auf genau diesem
    Problem gerechnet** wurden und dort das beste Lagrange-Verfahren sind. Ein Verfahren, das nur übertragbar ist, ist
    kein Pflichtarm.
  - **Hauptbezug B\*:** das beste **fest etablierte** Lagrange-Cut-Verfahren auf diesem Problem. Fest etabliert heißt
    begutachtet veröffentlicht, zum Beispiel RLS (IJOC 2022) oder BDD (OR 2020). Der Hauptvergleich läuft immer gegen
    B\*.
  - **Nebenbezüge:** neuere, noch nicht begutachtet veröffentlichte Verfahren (Preprints), zum Beispiel Lbb. Sie laufen
    mit und zeigen, dass NLrb auch diese schlägt.
- **Umfang:** möglichst viele weitere Probleme, auf denen NLrb B\* schlägt.
- **Nicht in diesem Plan:** Wir schreiben Luo & Gao vorerst nicht an. SIPLIB ist als möglicher späterer Test vorgemerkt
  (Abschnitt 6).

## 1. Die Geschichte

1. **Kernaussage:** NLrb ist auf jedem gewählten Problem schneller als das beste fest etablierte Lagrange-Cut-Verfahren
   für dieses Problem (Hauptbezug).
2. **Nebenaussage:** NLrb ist auch schneller als die neueren, noch nicht begutachteten Lagrange-Verfahren
   (Nebenbezüge).
3. **Speerspitze SSLP (Instanzen nach dem Schema von Chen & Luedtke):** Auf SSLP sind Lagrange-Cuts insgesamt der
   Stand der Technik. Benders mit Integer-L-Shaped-Cuts löst laut den C&L-Dateien 0 von 24 Instanzen in 2 h. Schlägt
   NLrb dort Haupt- und Nebenbezüge und auch die Verfahren außerhalb der Lagrange-Familie (Teil A4), ist NLrb das beste
   bekannte Verfahren auf diesen Instanzen.
4. **Breite:** Auf den weiteren Problemen gelten die Kern- und die Nebenaussage.
5. **Grenzen offen nennen:** Wo ein Verfahren ohne Lagrange-Cuts insgesamt führt, steht das im Paper. Beispiel: Auf
   CFL-S führen die Split-Cuts von Bodur et al. (2017), weil der Rekurs dort stetig ist.

## 2. Regel: Haupt- und Nebenbezüge je Problem bestimmen

Die Regel wird vor jedem Lauf angewendet. Das Ergebnis wird schriftlich festgehalten, bevor gerechnet wird.

1. **Kandidaten** sind exakte Verfahren, die Lagrange-Cuts in einem Benders-Rahmen erzeugen: Cuts aus der
   Lagrange-Relaxation der Kopie der ersten Stufe, jeder Cut gültig, die Schranke ein Zertifikat. Heute bekannt
   (Status und Probleme geprüft am 19.12.):

   | Verfahren | Quelle | Status | selbst gerechnet auf | verglichen mit |
   |---|---|---|---|---|
   | BDD | Rahmaniani et al., OR 2020 | fest etabliert | CFL-S, FMCND, SNIP | Benders, LDD |
   | RLS | Chen & Luedtke, IJOC 2022 | fest etabliert | SSLP, SSLPV, SNIP | eigener BDD-Nachbau, BBC, DSP (RLS gewinnt gegen BDD auf allen drei) |
   | Lbb | Luo & Gao, arXiv 2401.15901 (2024) | Preprint | sslp, sslpv, smcf | nur RstrMIP-Varianten |
   | ADPBA (APbLagC) | Luo, Xu & Gao, arXiv 2312.16445 (v1, 2023, kein Journal) | Preprint | sslp, sslpv (C&L-Generator), smcf (r04) | C&L-Verfahren („B&D“), LP-Benders |
   | R, ReLU-Lagrange-Cuts | Deng & Xie, arXiv 2411.01229 (v2, 2024, kein Journal) | Preprint | SSLP (20/30 Orte und Kunden, eigene Ziehung), SMRCSP, DCAP; MARM mehrstufig | Integer-L-Shaped, Benders, SB |
   | normierte ReLU-Duale | Bansal & Küçükyavuz, arXiv 2602.05974 (v1, 2026, kein Journal) | Preprint | DCAP, CLSP | R-LP (Deng & Xie), Level-Bundle (Yang & Yang) |

   - **Fest etabliert** heißt: in einer begutachteten Zeitschrift oder einem begutachteten Konferenzband erschienen.
     Ein reiner arXiv- oder Optimization-Online-Eintrag gilt als Preprint.
   - Den Status prüfen wir jedes Mal neu, wenn wir die Bezüge festlegen. Erscheint ein Preprint inzwischen begutachtet,
     wird es zum Kandidaten für den Hauptbezug.
   - Vor jedem Gebrauch werden die Vorwärtszitate von C&L 2022 und Luo & Gao 2024 auf neuere Verfahren durchgesehen.
2. **Kriterium:** Gesamtzeit bis zum Optimum (Wurzel und B&C) auf veröffentlichten Instanzen des Problems. Es zählen
   nur Verfahren, die **auf diesem Problem selbst gerechnet** wurden (Grundsatz vom 19.12.).
   - **Hauptbezug B\*:** unter den fest etablierten Kandidaten, die auf dem Problem gerechnet wurden, dasjenige, das
     die dort dokumentierte Vergleichskette gewinnt. Die Kette wird dokumentiert, zum Beispiel: RLS schlägt BDD bei
     C&L auf SNIP. Ist die Kette nicht geschlossen, weil zwei fest etablierte Kandidaten auf dem Problem nie
     gegeneinander gerechnet wurden, sind beide Hauptbezug.
   - **Nebenbezug:** das beste Preprint, das auf dem Problem selbst gerechnet wurde. Ist unter mehreren solchen
     Preprints die Kette offen, laufen alle mit, oder der Nutzer wählt (offener Punkt d).
   - Ein nur übertragbares Verfahren ist kein Pflichtarm. Es kann als Zusatz laufen, wenn der Nutzer das will; die
     Aussage stützt sich nicht darauf.
   - **Ohne fest etabliertes Verfahren auf dem Problem** (SMRCSP) ist offen, ob RLS selbst aufgesetzt wird
     (bisheriger Entscheid) oder das Preprint allein Bezug ist (offener Punkt a). Die Kernaussage hieße im ersten Fall
     „gegen das etablierte allgemeine Lagrange-Verfahren“, nicht „gegen das beste auf diesem Problem“.
   - **Offene Punkte für den Nutzer (19.12.):**
     - a) **Entschieden 19.12.:** Auf SMRCSP wird RLS selbst aufgesetzt und geeicht (keine Paperwerte).
     - b) **Entschieden 19.12.:** RLS läuft auf allen vier Problemen (SMRCSP, SNIP, CFL-S, FMCND), zusätzlich der
       Hauptbezug aus der Literatur, wo er nicht RLS ist (BDD3 auf CFL-S und FMCND). E2 bleibt.
     - c) Erledigt 19.12.: ADPBA und Bansal & Küçükyavuz sind Preprints (je nur v1, kein Journal). ADPBA rechnet sslp,
       sslpv, smcf (= FMCND auf r04, prüfen); Bansal & Küçükyavuz rechnen DCAP und CLSP, beide mit gemischter erster Stufe und zurückgestellt.
     - d) **Neu:** Auf SSLP haben drei Preprints selbst gerechnet: Lbb, ADPBA und R (Deng & Xie, Experiment 1, Tab.
       „SSLP“); auf FMCND (smcf) und sslpv je Lbb und ADPBA. Keines wurde gegen ein anderes gerechnet. Alle als
       Nebenbezug, oder je Problem nur eines (bisher Lbb)?
3. **Faire Umsetzung:**
   - Originalcode, wo er verfügbar ist. Sonst ein Nachbau, der vor dem Hauptlauf gegen die veröffentlichten Zahlen
     abgeglichen wird. Was als bestanden gilt, wird vorher festgelegt.
   - Parameter: die Werte des jeweiligen Papers.
   - Gleicher Rechner, gleicher Solver, gleiche Wechselregeln, im selben Lauf verschränkt gestartet (Lastrauschen
     auf der WS08).
4. **Kontext außerhalb der Lagrange-Familie:** Für jedes Problem nennen wir auch das beste Verfahren insgesamt. Gerechnet
   wird es nur dort, wo wir einen Bestwert beanspruchen wollen (bisher nur SSLP).

## 3. Teil A: SSLP als Speerspitze

> **19.12.:** SSLP ist fertig und aus diesem Plan vorerst herausgenommen. Teil B läuft mit je einem WS08-Gesamtpaket
> für SMRCSP, SNIP, CFL-S und FMCND (Prompts: `today/prompts-pakete-ws08.md`).

### A0. Bezüge auf SSLP festlegen
- **Hauptbezug B\*: RLS** (Chen & Luedtke, IJOC 2022). RLS schlägt bei C&L ihren BDD-Nachbau. Der Schlusslauf zeigt
  NLrb/RLS 0,764 (22/24, p < 0,001).
- **Nebenbezug: Lbb** (Preprint). Der Schlusslauf zeigt NLrb/Lbb 0,889 (19/24, p 0,001).
- **Weitere Preprints, die auf SSLP selbst gerechnet haben (19.12.):** ADPBA (C&L-Generator) und R von Deng & Xie
  (20/30 Orte und Kunden, eigene Ziehung). Untereinander und gegen Lbb nie verglichen; ob sie Nebenbezug werden, ist
  offener Punkt d (Abschnitt 2).
- Vorher klären wir:
  - Ist inzwischen ein weiteres Lagrange-Verfahren auf SSLP begutachtet erschienen, das RLS schlägt?
  - ADPBA rechnet auf Instanzen nach dem C&L-Generator (geprüft 19.12.). Ob es dort schneller als Lbb ist, ist offen;
    Entscheid nach Punkt d.
  - Rechnen Deng & Xie oder Bansal & Küçükyavuz auf vergleichbaren SSLP-Instanzen? Nach P0.1 nutzen beide andere
    Instanzen.

### A1. Bezüge absichern
- **RLS:** Der C&L-Originalcode und die Reproduktion liegen in `BDD3/SSLP/repro` vor. Dort ist nichts zu tun.
- **Lbb:** Unser Lbb ist ein Nachbau (Code-Arme `lg`); öffentlichen Code von Luo & Gao haben wir nicht gefunden. Wir
  schreiben die Autoren vorerst nicht an und gleichen stattdessen mit Tab. 4 von Luo & Gao ab (|S| = 50: 832 s,
  |S| = 200: 2.232 s, Werte vorher im PDF prüfen). Deren Hardware (M1 Pro, Gurobi 10.0.3) ist unserer ähnlich. Den
  Abgleich rechnen wir auf dem Mac oder auf der WS08 mit `.venv-g10`.
- Kommt ein weiterer Nebenbezug hinzu (zum Beispiel ADPBA), wird er genauso abgeglichen.

### A2. Veröffentlichte C&L-Instanzen
- 24 Instanzen: 12 mit |S| = 50 und 12 mit |S| = 200.
- Das Netz ist nur auf gen101–112 trainiert, nicht auf C&L-Instanzen. Der Test auf den C&L-Instanzen ist damit sauber.
  Es wird nicht nachtrainiert.
- Arme: NLrb (Saaten 1–3), RLS (Hauptbezug), Lbb und gegebenenfalls weitere Nebenbezüge.

### A3. |S| = 200 auf frischen Instanzen
- 24 neue Instanzen (gen4xx), je 6 der vier Größen, mit 200 Szenarien, ohne Überschneidung mit früheren Instanzen.
- Gleiche Endmodelle, trainiert auf |S| = 50. Ob das Netz auf |S| = 200 überträgt, ist Teil der Aussage.
  Zur Einordnung: Netz 2 kam am 14.12. auf |S| = 200 gegen Lbb auf 0,737 (alte Regel KP 0,5 %).

### A4. Kontext außerhalb der Lagrange-Familie
- Gurobi auf der erweiterten Form (P7.1), gleiche Zeitgrenze, auf allen Instanzen aus A2 und A3.
- **DSP** (Lagrange-Zerlegung mit Verzweigung, Kim & Zavala, MPC 2018, Code offen). Bei C&L war DSP auf |S| = 50
  schneller als LBC (Ø 1.259 s gegen 1.496 s, aus einer Zusammenfassung, im PDF prüfen), auf |S| = 200 löste DSP nur
  7/12. Für den Bestwert-Anspruch muss NLrb auch DSP schlagen. Den Hauptbezug ändert das nicht, weil DSP kein
  Cut-Verfahren ist.
- Benders mit Integer-L-Shaped-Cuts: Werte aus den C&L-Dateien. Neu gerechnet wird nur, wenn ein Gutachter es
  verlangen würde.

### A5. Geltungsbereich festlegen
- Die Bestwert-Aussage gilt für SSLP nach dem C&L-Schema (große Kundenzahl). Die kleinen SIPLIB-SSLP-Instanzen, auf
  denen viele Spezialverfahren arbeiten, klammern wir in diesem Plan aus und nennen das im Paper. Als möglicher
  späterer Test sind sie in Abschnitt 6 vorgemerkt.

### Gate G-A (SSLP)
- **Kernaussage:** NLrb ist nach der Paper-Regel signifikant schneller als RLS, auf den C&L-Instanzen (|S| = 50 und 200)
  und auf den frischen Instanzen. Auch die schlechteste Saat liegt vorn. Das Orakel wird unter gleichen
  Messbedingungen berichtet.
- **Nebenaussage:** dieselben Bedingungen gegen Lbb und die weiteren Nebenbezüge.
- **Bestwert-Anspruch:** Kern- und Nebenaussage gelten, und weder Gurobi auf der erweiterten Form noch DSP ist
  schneller.

Ist eine Bedingung verfehlt, wird die betroffene Aussage so berichtet, wie sie ausfällt.

## 4. Teil B: Weitere Probleme

Ziel: **möglichst viele** weitere Probleme, auf denen NLrb den Hauptbezug schlägt. Die Kandidatenliste wird deshalb
breit recherchiert. Jedes Problem, das die Auswahlregel erfüllt, kommt in die Tabelle von B0.

### Auswahlregel (vorab)
1. Lagrange-Cuts werden gebraucht: LP-Benders mit B&C löst nicht in der Zeitgrenze, oder ein Lagrange-Verfahren ist
   das beste veröffentlichte. Die Art des Rekurses (ganzzahlig oder stetig) spielt keine Rolle (Nutzerentscheid
   18.12.): Es zählt nur, ob NLrb den Hauptbezug schlägt.
2. Es gibt öffentliche Instanzen oder einen veröffentlichten Generator.
3. Die erste Stufe ist binär oder ganzzahlig, sodass eine Kopie mit Lagrange-Cuts möglich ist.

### Kandidaten (Startliste, in B0 zu prüfen und zu erweitern)
| Problem | Rekurs | Hauptbezug (fest etabliert) | Nebenbezüge (Preprints) | erwartete Aussage |
|---|---|---|---|---|
| **SNIP** | stetig | RLS (C&L 2022; schlägt dort BDD) | – (kein Preprint auf SNIP gerechnet) | nur Kernaussage; insgesamt führt Benders-B&C mit Gurobi-Cuts. **Vorgemerkt als Ersatzproblem (18.12.)**, falls SSLP oder SMRCSP mit NLrb nicht trägt: RLS dort von C&L selbst begutachtet gerechnet, Originalcode (`snipMaster.py`), Wirt, Grundeinstellung und Fokusinstanzen vorhanden |
| CFL-S | stetig | BDD (Rahmaniani 2020); RLS nur nach E2 (offener Punkt b) | – | nur Kernaussage; insgesamt führt SP (Bodur 2017) |
| FMCND (= smcf bei Lbb/ADPBA, prüfen) | stetig | BDD (Rahmaniani 2020); RLS offen (Punkt b) | Lbb, ADPBA (r04.1–6, 500 Szenarien; Kette offen) | Kern- und Nebenaussage (prüfen) |
| sslpv | stetig (berichtigt 18.12.); 1. Stufe gemischt-binär | RLS (C&L 2022) | Lbb, ADPBA (Kette offen) | Kern- und Nebenaussage; NLrb ohne Methodenänderung prüfen |
| **SMRCSP** | binär | keiner gerechnet; RLS selbst aufsetzen nur nach Punkt a | R (Deng & Xie) | Kern- und Nebenaussage; Lagrange dort nötig, **bester neuer Kandidat**; erst Vorprüfung V1–V4 mit Gate (`today/smrcsp-pruefung.md`) |
| SMKP | binär | prüfen (verbesserter Integer-L-Shaped führt) | – | offen |
| DCAP | binär mit stetigem Überlauf; 1. Stufe gemischt | keiner (DSP ist kein Cut-Verfahren) | R (Deng & Xie), Bansal & Küçükyavuz | nur mit Erweiterung von NLrb, vorerst zurückgestellt |
| stochastisches CLSP | ganzzahlig (prüfen); 1. Stufe gemischt (prüfen) | Füllner, Sun & Rebennack (IJOC, prüfen) | Bansal & Küçükyavuz | nur mit Erweiterung, vorerst zurückgestellt |

Recherche zu den Klassen mit ganzzahligem Rekurs: `today/b0-klassen-ganzzahliger-rekurs.md`. Seit 18.12. ist
ganzzahliger Rekurs keine Bedingung mehr; die Klassen mit stetigem Rekurs sind gleichrangige Kandidaten.

**Ersatzproblem:** SNIP (siehe Tabelle). Es rückt nach, wenn SSLP oder SMRCSP das Gate G-B bzw. G-A nicht erreicht.

In B0 wird zusätzlich gezielt nach weiteren Klassen gesucht: Klassen, auf denen RLS, BDD oder andere fest etablierte
Lagrange-Verfahren getestet wurden, und Klassen aus dem SMIP-Überblick von Romeijnders, Zhang & Sen (2025).

### Ablauf je Problem
- **B0, Recherche:** Haupt- und Nebenbezüge nach Abschnitt 2, bestes Verfahren insgesamt, Instanzen, Code, Zeitbedarf.
  Ergebnis ist eine Tabelle. **Der Nutzer wählt die Probleme.**
- **B1:** Wirt anpassen (Lader, UB und B&C passend zum Rekurs, Merkmale), Instanzgenerator, Haupt- und Nebenbezüge
  aufsetzen und abgleichen (wie A1).
- **B2:** Netz je Problem neu trainieren, auf erzeugten Instanzen. Mechanik, Bauform und Trainingsregeln bleiben wie
  bei SSLP.
- **B3:** Test auf frischen Instanzen und auf den veröffentlichten Instanzen. Arme: NLrb (Saaten 1–3), Hauptbezug,
  Nebenbezüge. Paper-Regel und Orakel.
- **Gate G-B je Problem:** Kernaussage gegen den Hauptbezug, Nebenaussage gegen die Nebenbezüge, beide mit denselben
  Bedingungen wie in G-A. Das Ergebnis wird so berichtet, wie es ausfällt, ohne Nachjustieren. Verliert NLrb auf einem
  Problem, steht das als Grenze im Paper.

## 5. Reihenfolge

1. Nachmessung Saat 3 auswerten, Bauform endgültig festlegen, Modell einfrieren.
2. A0 (Bezüge auf SSLP) und B0 (Recherche der Kandidaten), beides am Schreibtisch.
3. A1 (Bezüge absichern, Lbb-Abgleich mit Tab. 4).
4. A2 und A3 in einem WS08-Lauf, A4 im selben oder im nächsten Lauf.
5. Gate G-A.
6. Teil B mit den vom Nutzer gewählten Problemen, ein Problem nach dem anderen.

## 6. Vorgemerkt für später

- **SIPLIB-SSLP** (kleine klassische Instanzen) als möglicher Test, sobald Teil A steht. Dort zählen auch
  Spezialverfahren ohne Lagrange-Cuts als Kontext.
- **Anfrage an Luo & Gao** um ihren Code: vorerst nicht. Wieder aufgreifen, falls der Abgleich in A1 nicht eindeutig
  ausfällt.
