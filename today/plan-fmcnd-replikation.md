# Plan: Replikation BDD3 auf FMCND (Rahmaniani et al., OR 2020) – 18.12.2026

Quellen: BDD-Paper (`PDFs/Rahmaniani-2020.pdf`, §4–6, Anhang D.1), Benders-Vorarbeit Rahmaniani, Crainic, Gendreau, Rei
(CIRRELT-2017-22, im Folgenden „RCGR17“), Code des Erstautors BCompose (github.com/Ragheb2464/BCompose, Zweig
`mac_version`, `examples/interface_ND`, ohne Lizenz → nur lokal, wie der C&L-Code).

> **Grundsatz vom 19.12. (Nutzer, `plan-nlrb-neue-probleme.md` Abschnitt 2):** Pflichtarme sind nur Verfahren, die
> auf genau diesem Problem in der Literatur gerechnet wurden und dort das beste Lagrange-Verfahren sind.
> Für FMCND: **Hauptbezug BDD3** (Rahmaniani 2020 rechnet es auf FMCND). **RLS** wurde dort nie gerechnet und ist
> kein Pflichtarm, läuft aber trotzdem zusätzlich und wird geeicht (Nutzer 19.12.).
> **Nebenbezug, sehr wahrscheinlich:** „smcf“ bei Lbb und ADPBA ist dasselbe Problem. Beide wählen binär Kanten mit
> Kapazität, der Fluss ist stetig, die Instanzen sind r04.1–r04.6 mit 500 Szenarien, stochastisch gemacht wie bei
> Rahmaniani. Damit haben beide Preprints FMCND gerechnet; die Kette zwischen ihnen ist offen (Punkt d im Hauptplan).
> Vor dem Festschreiben Modell und Szenarienziehung von Lbb/ADPBA (Luo & Gao §5, Quelle [21]) gegen Anhang D.1 prüfen.

## 1. Was das Paper sagt (gesichert)

**Modell (Anhang D.1).** Gerichteter Graph, Kanten a mit Fixkosten f_a, Kapazität u_a, Flusskosten c_a^k.
Erste Stufe y_a ∈ {0,1}. Zweite Stufe x_s^{a,k} ≥ 0: Flusserhaltung je Knoten, Gut k, Szenario s mit Nachfrage d_s^k
(O(k) → D(k)); Kapazität Σ_k x_s^{a,k} ≤ u_a y_a. Ziel f·y + Σ_s p_s Σ c x. Kein vollständiger Rekurs.

**Instanzen.** R-Satz r04–r10 (Crainic et al. 2001), „je fünf Instanzen mit verschiedenen Kosten-/Kapazitätsverhältnissen“.
Nach RCGR17 (Tab. 1) sind das die Verhältnisse 1, 3, 5, 7, 9 → Dateien rXX.1/.3/.5/.7/.9.dow.
Größen: r04–r06 10 Knoten, 60 Kanten, 10/25/50 Güter; r07–r09 10 Knoten, 82–83 Kanten, 10/25/50 Güter;
r10 20 Knoten, 120 Kanten, 40 Güter.

**Verfahren (§4–5).**
- Mehrphasig: P1 LP-Master mit klassischen Cuts (Optimalität + Zulässigkeit); P2 verstärkte Benders-Cuts
  (λ fest aus dem LP-Dual, inneres MIP lösen); P3 Lagrange-Cuts über regularisiertes Problem (15)–(16) mit
  δ = 10⁻²/(t+1), κ = 10 Iterationen, Abbruch wenn Hebung < γ % mit γ = 10⁻¹, also 0,1 % (Prüflauf 19.12.: 10 % schaltet die Lagrange-Cuts praktisch ab).
- Phasenwechsel: Wurzelschranke verbessert sich 3 Iterationen in Folge nicht.
- BDD3 = alle Kopien z ganzzahlig (I = alle) + Lagrange-Cuts. BDD4 = nur bruchzahlige Kopien ganzzahlig
  (ε0 = 10⁻², ε1 = 10⁻¹).
- Für FMCND und CFL zusätzlich Variablenfixierung (Prop. 3, Annahme 1): z_a = 1 und λ_a = λ̂_a, wenn y*_a ≥ 1 − ε̃ und
  λ̂_a ≥ υ, mit ε̃ = 10⁻², υ = 10².
- Oberschranke: z̄ aus den Lagrange-Unterproblemen in einen Pool; auswerten, wenn ≥ τ = 3 mal erzeugt.
- Unterprobleme (alle Cuts) bis 0,5 % Lücke lösen. Gesamt-Abbruch bei 1 % Lücke.
- Für FMCND nur **klassische** Zulässigkeits-Cuts (§6.1.1; die Lagrange-Zulässigkeits-Cuts schaden leicht).
- Baum: Branch-and-Cut (CPLEX-Callbacks), Benders-Cuts an der Wurzel und an neuen Incumbents; BDD nur an der Wurzel.
- CPLEX 12.7.0, ein Thread, Xeon E7-8837 2,67 GHz. Wurzel: 1 h (Tab. 1); Gesamt: 10 h (Tab. 2).

**Messgrößen.** Tab. 1: Lücke der Wurzel-Unterschranke zum Optimum und Zeit (1 h); Tab. 2: Zeit / Lücke / #gelöst (10 h);
Tab. 4: Oberschranke an der Wurzel. r10: BDD erreicht in 1 h nicht einmal das Ende der LP-Phase (kein Wert).

## 2. Was offen ist (Lücken im Paper)

| Nr | Offener Punkt | Beste Quelle / Annahme |
|---|---|---|
| F-O1 | Szenarienzahl und Korrelation je Instanz | nicht genannt. RCGR17: 16/32/64 Szenarien, Korrelation 0–0,8; BCompose-Skript nutzt 16 Szenarien, Korrelation 0/0,2/0,8. **Annahme: 16 Szenarien, Korrelation 0** prüfen gegen die BD-Zahlen in Tab. 1 |
| F-O2 | „Optimum“ für die Lückenberechnung | nicht genannt; wir rechnen selbst (EF mit Gurobi, lange Läufe) oder beste bekannte Schranke |
| F-O3 | Starke Ungleichungen x^{a,k} ≤ d^k y_a im Unterproblem | BCompose-Code enthält sie (`subproblem_formulation.h`, „Strong inequalities“), das Paper nennt sie nicht. Beide Varianten testen; die BD-Wurzellücke (20,7 %) zeigt, welche das Paper nutzte |
| F-O4 | Zulässigkeits-Cuts: Form (Farkas-Strahl) und Normierung | Standard nach Gl. (7); BCompose hat „dummy arcs“ für vollständigen Rekurs vorbereitet, aber im Modell nicht benutzt |
| F-O5 | Dual-Dekomposition (LDD) und BD als Vergleichsarme | BD (klassisches Benders, gleicher Baum) bauen; LDD nur, wenn nötig (teuer, nicht Hauptbezug) |
| F-O6 | Zuordnung Sekunden: unsere Maschine vs. Xeon 2,67 GHz | nur Muster vergleichen, keine absoluten Zeiten |

Unser BDD3-Code (`BDD3/PROX`) ist am Paper und an BCompose geprüft (Audit 23.11.); die gleichen Regeln gelten hier.
Neu für FMCND sind nur Modell, Lader, Zulässigkeits-Cuts im Wurzel- und Baumteil und die Variablenfixierung
(bei CFL-S schon vorhanden? → beim Bau prüfen).

## 3. Lokale Replikationstests (vor dem Paket)

Ziel: zeigen, dass Daten + Modell + BD + BDD3 das Muster von Tab. 1 treffen, bevor ein großes Paket auf WS08 läuft.

**R0 Daten und Modell (≈ 5 min Rechenzeit).**
- R-Dateien r04–r10 (.1/.3/.5/.7/.9) und Szenariodateien aus BCompose in einen eigenen Datenordner laden
  (Datei für Datei lesen, Format wie `data.h`).
- Lader + EF in Gurobi; Test: deterministische r04.x (Mittelwertszenario) gegen bekannte R-Optima aus der Literatur,
  EF mit 16 Szenarien klein lösbar (r04 sollte in Minuten gehen).

**R1 Wahl der Szenarien (F-O1, F-O3) (≈ 30–60 min).**
- BD-Wurzel (LP-Master mit klassischen Cuts) auf r04–r06, je 5 Instanzen, für Korrelation {0, 0,2, 0,8} × 16 Szenarien,
  mit und ohne starke Ungleichungen; Optimum per EF (Zeitgrenze 1 h, bei Bedarf Bestwert).
- Vergleich der Wurzellücke mit Tab. 1 BD (r04 22,5 %, r05 18,0 %, r06 21,0 %). Die Kombination mit dem kleinsten Abstand
  wird festgelegt; sie geht als Annahme in die Notiz.

**R2 BDD3-Wurzel (Tab. 1) (≈ 2–4 h auf dem Mac).**
- BDD3 (und BDD1 als Kontrolle) an der Wurzel, 1 h je Instanz, r04 und r07 (je 5 Instanzen, je 10 Güter, klein).
- Muster: BDD3-Lücke deutlich unter BD (Paper r04 1,64 %, r07 3,58 %), BDD1 nur wenig besser als BD.

**R1-Ergebnis 18.12.:** Korrelation 0, 16 Szenarien, ohne starke Ungleichungen trifft BD r04–r09 auf ±3 pp (Details BDD3/FMCND/README.md). F-O1, F-O3 damit festgelegt.

**Gate G-FMCND:** Muster aus R1 und R2 getroffen (BD-Lücke ±3 Prozentpunkte, BDD3 ≤ etwa halbe BD-Lücke und Rangfolge
BD > BDD1 > BDD3). Dann Paket für WS08.

## 4. Paket danach (WS08, Skizze)

- P-A Replikation Tab. 1: BD, BDD1, BDD3 auf r04–r09 (30 Instanzen), 1 h; r10 nur mit Hinweis.
- P-B Replikation Tab. 2 (Teilmenge, 10 h) für BD und BDD3.
- P-C NLrb auf BDD3-Wirt (Bauform C), gleiche Instanzen; Paper-Regel + Orakel-Wechsel. Trainingsinstanzen:
  andere Korrelationen/Szenarienzahlen derselben Netze (z. B. 0,4/0,6, 32 Szenarien), Test auf der Paper-Auswahl.

## 5. Gesamt-SOTA, Nebenbefund

RCGR17 (beschleunigtes Benders, 2 h, andere Instanzauswahl): r04 100 % gelöst, r10 44–68 % gelöst. Das liegt besser als
BDD3 in Tab. 2 (r10 2/5 in 10 h). Damit ist auf FMCND wahrscheinlich das beschleunigte Benders das Gesamt-SOTA,
nicht BDD3 → FMCND ist ein „bestes Lagrange-Verfahren“-Fall wie CFL-S, kein „bestes Verfahren“-Fall.
Vor einer Aussage gleiche Instanzen prüfen.

## 6. Bauaufwand (Schätzung)

- Lader (.dow, Szenarien), Modell, EF: ½ Tag.
- Zulässigkeits-Cuts in Wurzel und Baum (cuts.py hat schon den Typ FEAS): ½–1 Tag.
- Variablenfixierung (Prop. 3), falls nicht vorhanden: ½ Tag.
- Tests (Gültigkeit aller Cuts auf kleiner Instanz gegen EF, wie bei SMRCSP): ½ Tag.

Vor jedem Mac-Lauf über einem Rauchtest: Laufzeit nennen und auf „Jetzt starten“ warten.

## 7. WS08-Gesamtpaket (19.12.2026, Teil 1 gebaut, Auftragsdatei noch offen)

Code: `BDD3/FMCND/fmcnd/{rls_wirt,auftrag,paket,holen}.py`, Tests 47/47 grün unter Gurobi 10.
- **Daten:** jeder Rechner holt sie selbst aus dem öffentlichen BCompose-Repo (`python -m fmcnd.holen`), SHA-256 gegen `daten/sha256.json`. Die Fremddaten kommen damit nicht in unser Repo.
- **Mengen:**
  - P = r04–r09 c0 s16 (30, Paper);
  - E = r04/r05/r07/r08 c0.2 s16 (20, Entwicklung);
  - L = r04–r09 c0.4/c0.6 s32 (60, Lernen, Teil 2);
  - T = r04–r09 c0.8 s16 (30, frisch, Teil 2).
- **S0:** `bestand` (Daten, Gurobi 10.0.3) und `speicher` (Speicherspitzen, daraus die Parallelzahl).
- **S1:** EF-Optima auf P und E (F-O2, 4 h bzw. 2 h), dann BDD3-Wurzel 1 h auf P in K1 (Paperwerte), K2 (κ 30) und K3 (κ 30, Unterprobleme exakt), jeweils mit Seeds 0–2.
  - Regel: d(K) = Σ_Netz |ln(L_K/L_Paper)|. Vorrang hat K1, dann K2, solange d innerhalb 10 % des kleinsten d liegt.
  - Gate G-FMCND:
    - G1: BD je Netz innerhalb ±3 Prozentpunkten von Tab. 1;
    - G2: BD > BDD1 > BDD3;
    - G3: BDD3 ≤ ½ BD.
  - Danach Tab. 2 auf r04/r05/r07 (BDD3 K* und BD, 10 h, Seed 0).
- **S2:** RLS R1 (K 10) und R2 (K 20) auf E, 2 h. R2 nur, wenn sein SGM ≤ 0,95 · SGM(R1). Prüfung gegen die EF-Optima, sonst Halt.
- **Danach HALT.** S3 (NLrb = `reihung/wirt.py` auf `FZustand`, Netzabbildung Kante ↔ Standort, Gut ↔ Kunde; das GNN ist größenfrei) und S4 sind noch zu bauen (Teil 2).
- **Offen:**
  - `AUFTRAG_WS08.md`;
  - Rauchtest auf dem Mac (`python -m fmcnd.paket rauch`, etwa 15 min, nur nach „Jetzt starten“);
  - Teil 2;
  - N1: T nur als frische Szenarien derselben Netze.

## 8. Implementierung von S3 und S4

Die Auftragsdatei liegt in `BDD3/FMCND/AUFTRAG_WS08.md`. `fmcnd.stufen` führt S3, S4 und den separat freizugebenden Hauptlauf aus. S3 verwendet die festgelegten Lerninstanzen und sechs Validierungsinstanzen daraus. Das Trainingsziel U-B, Bauform C und die Trainingsroutine stammen aus SSLP. Kantenmerkmale ersetzen Standortmerkmale. Bei einem unzulässigen Zwischenanker liefert das Phase-1-LP definierte Eingaben.

S4 prüft den Paper-Lauf und den Wechsel über gespeicherte Masterstände auf einer Entwicklungsinstanz. Der Hauptlauf vergleicht BDD3, RLS und alle drei NLrb-Saaten, getrennt für P und T. Testfrische bezieht sich auf Szenarien desselben Grundnetzes. Die rechnerübergreifende Freigabe folgt nach dem Mac-Rauchtest.
