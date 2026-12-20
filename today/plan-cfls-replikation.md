# CFL-S: Replikationstest BDD3 (Rahmaniani et al. 2020) und Konfiguration für den NLrb-Vergleich (Stand 18.12.2026)

Auftrag des Nutzers: „Bereite nach gleichem Prinzip einen Replikationstest für CFL-S vor, bzw. bring zusammen, was
dafür die passende Konfiguration ist, die Replikation an sich haben wir ja bereits vor einigen Wochen getestet.“

„Gleiches Prinzip“ heißt wie bei SMRCSP (`today/plan-smrcsp-dx-rls-nlrb.md`, Abschnitt 1.5): erst kurze lokale Tests
auf dem Mac mit einer **vorab festgelegten Regel**, dann das Paket für die WS08.

Gehört zu `today/plan-nlrb-neue-probleme.md` (Teil B, Zeile CFL-S). Schwesterplan: `today/plan-fmcnd-replikation.md`
(gleiche Quelle, gleicher Code).

Quellen:
- Journalfassung: `paper/Rahmaniani-2020.pdf` (OR 68(3), 2020), §5 und §6, Tab. 1, 2 und 4.
- Audit vom 23.11.: `BDD3/rahmaniani-audit-20261123.md`, Befunde C01–C16.
- Code: `BDD3/PROX/bdd3_cfls`, README mit den Konventionen [K1]–[K19].

## 0. Festlegungen

> **Grundsatz vom 19.12. (Nutzer, `plan-nlrb-neue-probleme.md` Abschnitt 2):** Pflichtarme sind nur Verfahren, die
> auf genau diesem Problem in der Literatur gerechnet wurden und dort das beste Lagrange-Verfahren sind.


- **Hauptbezug: BDD3** (Rahmaniani et al., OR 2020). Es ist das einzige begutachtete Lagrange-Cut-Verfahren, das auf
  CFL-S gerechnet wurde. Code, Daten und Orakel liegen vor.
- **Weiterer begutachteter Bezug: RLS** (Chen & Luedtke, IJOC 2022), auf Entscheid des Nutzers (18.12., E2).
  - **Abweichung vom Grundsatz vom 19.12.:** RLS wurde auf CFL-S nie gerechnet und ist danach kein Pflichtarm.
    E2 bleibt trotzdem (Nutzer 19.12.): RLS läuft zusätzlich zu BDD3 und wird geeicht.
  - Auf CFL-S nie gerechnet.
  - Läuft im Nachbau-Kern `BDD3/SSLP/sslp_wirte` mit dem CFL-S-Wirt `BDD3/CFLS/cfls/wirt.py`.
  - Einstellung LBC: RstrMIP, δ = 0,5, K = 10, Frühabbruch, dann B&C bis 1 %.
- **Nebenbezug: Lbb** (Preprint), optional (Entscheid E3). **Nach dem Grundsatz vom 19.12. kein Pflichtarm** (Luo & Gao rechnen
  CFL-S nicht); E3 entscheidet nur noch über einen Zusatz. Kein Preprint hat CFL-S gerechnet.
- **Gesamt-SOTA: Split-Cuts nach Bodur et al. (2017).** Nur nennen. CFL-S trägt die relative Aussage „NLrb schlägt
  das beste Lagrange-Verfahren“, keinen Bestwert.
- **Bewertung:** Paper-Regel und Orakel-Wechsel. BDD3 läuft mit seinem eigenen veröffentlichten Phasenwechsel (3
  Iterationen ohne Anhebung), so wie RLS mit seinem eigenen Frühabbruch läuft.

## 1. Was schon repliziert ist

| Lauf | Datum, Ort | Umfang | Konfiguration |
|---|---|---|---|
| Erster Reproduktionsversuch | 31.10., Laptop, 4 parallel | 16 Instanzen, Wurzel 1 h | `core+E2`, δ₀ = 1e-3, Gurobi 13.0.1 |
| PROX pur (Laptop), früher N7 | 02./03.11., Laptop, allein | cap101, 112, 123, 134 | wie oben |
| Hauptlauf `haupt_8809794` | 19./20.11., bwUniCluster | 16 Instanzen × Gurobi-Seeds 0–2 | wie oben (PROX pur, Warmstart, alle Cuts) |

**Gruppenmittel, erster Reproduktionsversuch** (`BDD3/PROX/ergebnisse/20261031-160829_tabellen.md`). Lücke zum Orakel
in %, in Klammern der Paperwert:

| Gruppe | BD | BDD1 | BDD3 |
|---|---|---|---|
| 101–104 | 22,40 (22,63) | 21,10 (21,38) | 0,98 (1,03) |
| 111–114 | 8,72 (8,45) | 7,97 (7,73) | 1,58 (1,05) |
| 121–124 | 18,92 (19,23) | 18,20 (18,38) | 2,42 (1,51) |
| 131–134 | 25,23 (24,14) | 25,12 (23,76) | 3,33 (2,32) |
| Mittel | 18,82 (18,61) | 18,10 (17,81) | 2,08 (1,47) |

Die UB-Lücke von BDD3 an der Wurzel (Tab. 4) beträgt 0,50 % gegen 0,40 % im Paper. Die Wurzelzeit von BDD3 liegt bei
3.326 s gegen 1.878 s im Paper.

**PROX pur (Laptop) je Entwicklungsinstanz:**

| Instanz | BD | BDD1 | BDD3 | Ende BDD3 | Zeit | UB-Lücke |
|---|---|---|---|---|---|---|
| cap101 | 17,45 | 16,65 | 0,93 | 1 % erreicht | 1.137 s | 0,0 |
| cap112 | 8,98 | 8,24 | 1,12 | 1 h | 3.600 s | 0,0 |
| cap123 | 20,14 | 19,27 | 2,30 | 1 h | 3.600 s | 0,20 |
| cap134 | 28,03 | 27,82 | 3,64 | 1 h | 3.600 s | 1,44 |

**Bewertung:**
- LP- und SB-Phase treffen das Paper auf etwa 1 Prozentpunkt im Gruppenmittel. Daten, Modell, Cuts und Orakel sind
  damit bestätigt.
- BDD3 liegt im Mittel um etwa 0,6 Prozentpunkte schlechter als das Paper und braucht etwa doppelt so lange. Bei
  111–134 endet die Wurzel fast immer am 1-h-Budget statt durch Stagnation. Der Cluster zeigt dasselbe (Lücke am Ende
  0,96 / 1,45 / 1,98 / 2,69 % gegen 1,03 / 1,05 / 1,51 / 2,32 %).
- **Tab. 2 (Branch-and-Cut, 10 h) wurde nie gerechnet**, auf Nutzerentscheid vom 31.10. Für den NLrb-Vergleich ist
  sie jetzt nötig, weil Paper-Regel und Orakel-Wechsel die Gesamtzeit Wurzel + B&C messen.

## 2. Konfiguration: Paper gegen unseren Wirt

| Gegenstand | Paper (§5–6) | Wirt bisher (PROX pur) | Vorschlag |
|---|---|---|---|
| Instanzen | Bodur cap101–134, 250 Szenarien | dieselben, erste 250 von 5.000 (C04) | bleibt |
| Nachfrage, Kapazität | gedrucktes Modell | d = max(r, 0), D_max = D_eff (C05, C06; gleichwertig) | bleibt |
| Phasen | LP → SB → Lagrange, Wechsel nach 3 Iterationen ohne Anhebung | gleich | bleibt |
| Ganzzahlige Kopien | alle (BDD3) | gleich | bleibt |
| PROX-Gewicht | δ_t = 10⁻²/(t+1) | **δ₀ = 10⁻³** ([K12], C01) | **C1 entscheidet** |
| κ, γ | 10, γ = 10⁻¹ **Prozent** (= 0,001) | 10, 0,001 | bleibt |
| Genauigkeit der Unterprobleme | **0,5 % für alle Cuts** („In all methods“) | **MIPGap 0** (E3 aus, C02) | **C1 entscheidet**, Paper verlangt 0,5 % |
| Fixierung E1 | ε̃ = 10⁻², υ = 10² | aus; greift auf CFL-S ohnehin nie (λ̂ ≤ 0) | an (wörtlich, ohne Wirkung) |
| Pool E2 | τ = 3 | an ([K14]) | bleibt |
| Ziellücke | 1 % | 1 % | bleibt |
| Wurzel-Experiment | 1 h (Tab. 1, 4) | `paper_root` | bleibt |
| Gesamtlauf | 10 h, Wurzel ≤ 5 h (Tab. 2) | `paper_full` vorhanden, nie gelaufen | **C2, Paket** |
| Threads, Seed | 1 Thread | Threads 1, Seed 0 | bleibt; im Paket Seeds 0–2 |
| Solver | CPLEX 12.7, Xeon 2,67 GHz | Gurobi 13.0.1 | **Entscheid E1** |
| Optimum | nicht genannt | `daten/orakel.json`, alle 16 zertifiziert | bleibt |

Damit gibt es zwei echte Abweichungen vom Paper, δ₀ und E3. Beide stehen seit dem Audit als offen. Alles andere ist
wörtlich oder gleichwertig.

**Was für die Wahl schon bekannt ist:**
- Mit δ₀ = 10⁻² endete auf cap101 jede Suche bei κ = 10, während der Cut noch linear stieg. Die Wurzellücke lag bei
  4,36 % gegen 0,43 % mit 10⁻³.
- Diese Messung lief aber **ohne E3**. Mit 0,5 % innerer Lücke werden die MILPs billiger, die Schrittweite bleibt
  gleich. Ob 10⁻² mit E3 trägt, ist deshalb offen.
- E3 dürfte die Wurzelzeit senken; das Paper ist doppelt so schnell. Das spricht dafür, dass E3 einen Teil der
  Zeitlücke erklärt.
- Die Regel vom 18.11. gilt: Parameter aus der Quelle, einheitenrichtig übertragen. Hier ist die Quelle dasselbe
  Problem mit denselben Daten, also gilt 10⁻² zunächst wörtlich. Eine Abweichung braucht einen Beleg wie in C1.

## 3. Zielwerte (Journal, CFL-S, Gruppenmittel über 4 Instanzen)

| Gruppe | Tab. 1 BD | Tab. 1 BDD1 | Tab. 1 BDD3 Lücke / Zeit | Tab. 4 UB BDD3 | Tab. 2 BDD3 Zeit / Lücke / gelöst | Tab. 2 BD gelöst |
|---|---|---|---|---|---|---|
| 101–104 | 22,63 | 21,38 | 1,03 / 697 s | 0,07 | 1.100 s / 0,75 / 4/4 | 0/4 |
| 111–114 | 8,45 | 7,73 | 1,05 / 1.582 s | 0,06 | 2.490 s / 0,94 / 4/4 | 0/4 |
| 121–124 | 19,23 | 18,38 | 1,51 / 3.004 s | 0,08 | 4.278 s / 1,04 / 4/4 | 0/4 |
| 131–134 | 24,14 | 23,76 | 2,32 / 2.229 s | 1,41 | 18.803 s / 1,10 / 3/4 | 0/4 |
| Mittel | 18,61 | 17,81 | 1,47 / 1.878 s | 0,40 | 6.668 s / 0,96 / 15/16 | 0/16 |

Zeiten sind nicht übertragbar (CPLEX, Xeon 2,67 GHz). Verglichen werden Lücken, Zahl gelöster Instanzen und das
Muster.

## Stand 18.12. abends: Entscheide und Paket

Entscheide des Nutzers: „RLS kommt dazu, G10, baue es als Gesamtpaket für die WS08, noch nicht pushen“.

- **E1 = Gurobi 10** für alles zu CFL-S (`BDD3/SSLP/.venv-g10`, gurobipy 10.0.3).
  - `bdd3_cfls` dafür angepasst (README PROX [K20]): Callback als Funktion, `--delta0`, Windows-Speichermessung und
    Schalter für die Ankerdateien.
  - Alle Tests sind unter G10 und G13 grün.
- **E2 = RLS ja.**
- **C1 und C2 laufen nicht auf dem Mac, sondern als Stufen des WS08-Pakets** `BDD3/CFLS` (README, `AUFTRAG_WS08.md`).
  - Stufe A = C1 auf allen 16 Instanzen mit Seeds 0–2 (144 Aufträge).
  - Die Regel unten gilt über die Gruppenmittel aller 16 Instanzen; je Instanz zählt der Median über die Seeds.
  - Gültigkeit: BDD3 < BDD1 bei allen 16, Wurzel-UB-Lücke je Gruppe ≤ 1,5 %.
  - Stufe B = C2 und P-B auf allen 16 mit Seeds 0–2, dazu RLS (96 Aufträge, 10 h, Ziel 1 %).
  - Das Gate G-CFLS prüft der Treiber selbst. Ohne gültige Wahl hält er an, und der Nutzer entscheidet.
- **Offen:**
  - E3 (Lbb);
  - B&C an jedem Phasenende für den Orakel-Wechsel. Das kommt erst mit P-C (NLrb), wenn es einen Arm zum Vergleichen gibt.

Die Abschnitte 4–6 unten sind der Planstand vor diesen Entscheiden.

## 4. Lokale Tests C0–C2 (Mac, vor dem Paket)

| Test | Inhalt | Dauer (Schätzung) | Bestanden, wenn |
|---|---|---|---|
| **C0** Vorbereitung | Schalter `--delta0` in `bdd3_cfls.cli` (fehlt bisher in der CLI); δ₀ im Ordnernamen. `pytest` unter der Gurobi-Version aus E1. Treiber `c1.py` wie `smrcsp/r1.py` (anlegen, starten, auswerten, `--fortsetzen`) | Bau ½ h, Tests 5–10 min | alle Tests grün |
| **C1** Konfiguration der Wurzel | Entwicklungsinstanzen cap101, 112, 123, 134 (je eine Gruppe), `paper_root`, Seed 0. Drei Arme: **K1** bisher (δ₀ 10⁻³, E2); **K2** wörtlich (δ₀ 10⁻², E1 + E2 + E3); **K3** wie K2, aber δ₀ 10⁻³. 12 Aufträge, 4 parallel, je Instanz alle Arme gleichzeitig (gleiche Last) | ca. 3 h, höchstens 3,5 h | Regel unten |
| **C2** Branch-and-Cut (Tab. 2) | gewählte Konfiguration, cap101–104, `paper_full` (10 h, Wurzel ≤ 5 h, Ziel 1 %) | ca. 0,5–2 h; cap101 erreichte 1 % schon an der Wurzel (19 min) | 4/4 gelöst (Paper 4/4) |

K2 und K3 unterscheiden sich nur in δ₀, K1 und K3 nur in E1/E3. So sieht man beide offenen Punkte getrennt.

**Regel für C1 (vorab festgelegt):**
- Maß je Arm: d(K) = Σ über die 4 Instanzen |ln(L_K / L_P)|.
  - L_K ist die BDD3-Lücke zum Orakel am Wurzelende (Stagnation, 1 % erreicht oder 1 h).
  - L_P ist das Gruppenmittel aus Tab. 1.
- **K2 (wörtlich) wird gewählt, wenn d(K2) ≤ 1,1 · min d.** Sonst der Arm mit dem kleinsten d. Liegen K1 und K3
  innerhalb von 10 %, gewinnt K3, weil er weniger vom Paper abweicht (nur δ₀).
- Eine Abweichung vom Paper wird im Paper offen genannt, mit dem C1-Beleg (wie [K12]).
- Gültig nur, wenn für den gewählten Arm zwei Bedingungen gelten:
  - BDD3 ist bei allen 4 Instanzen besser als BDD1;
  - die UB-Lücke an der Wurzel ist bei allen 4 höchstens 1,5 % (Tab. 4: höchstens 1,41 %).
- Mitberichtet werden die Zeit bis zum Wurzelende, der Endgrund und die LB-Bahn. Sie gehen nicht in die Regel ein,
  weil die Maschinen verschieden sind.

Eine Instanz je Gruppe ist grob, das Paper nennt nur Gruppenmittel. Daher die 10-%-Spanne. Das Paket bestätigt die
Wahl mit allen 16 Instanzen und 3 Seeds.

**Gate G-CFLS:** C1 hat eine gültige Wahl, und C2 ist bestanden. Dann folgt das Paket. Sonst wird die Abweichung
benannt, und du entscheidest, ob es mit dem kleinsten Abstand weitergeht.

## 5. Paket danach (WS08, Skizze)

- **P-A Tab. 1 und 4:** gewählte Konfiguration auf allen 16 Instanzen, Seeds 0–2, 1 h. BD und BDD1 fallen als
  Zwischenstände mit ab ([K15]). Ist die Wahl nicht K1, läuft K1 als Kontrolle mit, damit der Anschluss an die
  Netzläufe vom November bleibt.
- **P-B Tab. 2:** BDD3 auf allen 16, 10 h, Wurzel ≤ 5 h. Dazu B&C an jedem Phasenende für den Orakel-Wechsel.
- **P-C NLrb auf dem BDD3-Wirt** (Bauform C), wie im FMCND-Plan. Training auf anderen Szenarioblöcken (Blöcke 2–20
  aus den 5.000 Archivszenarien, `cap101-b2` usw., schon gebaut), Test auf Block 1 = Paper-Instanzen. Bewertet wird
  mit Paper-Regel und Orakel-Wechsel. Dazu RLS und Lbb nach E2/E3.
- Je Instanz alle Arme gleichzeitig starten, wegen des Lastrauschens auf der WS08.

## 6. Entscheide für den Nutzer

- **E1 Gurobi-Version:**
  - `bdd3_cfls` ist unter Gurobi 13.0.1 gebaut und geprüft; alle bisherigen CFL-S-Läufe sind G13.
  - Der C&L-Code (RLS) braucht Gurobi 10, weil G13 dort die Bahn verzerrt. `.venv-g10` hat gurobipy 10.0.3.
  - Empfehlung: Kommt RLS dazu (E2), läuft alles zu CFL-S unter G10, auch C1. Sonst bleibt G13, und der Anschluss an
    die alten Läufe ist direkt.
- **E2 RLS auf CFL-S:** Damit wäre der Bezug angreifbarer („warum nicht RLS?“) als ohne. Es braucht aber eine
  CFL-S-Klasse im RLS-Kern (wie `cl_klasse.py` bei SMRCSP). Empfehlung: ja, aber erst nach G-CFLS.
- **E3 Lbb als Nebenbezug:** ja oder nein.
- **E4 C2 im Umfang:** nur 101–104 (Vorschlag, schnell) oder auch 111–114 (Paper 2.490 s, vermutlich 2–5 h auf dem
  Mac).

## 7. Nebenbefund für den FMCND-Plan

`today/plan-fmcnd-replikation.md` liest γ = 10⁻¹ als „10 %“. Im Paper steht „at least γ%“ mit γ = 10⁻¹, also
0,1 % = 0,001. So ist es auch im Audit und im Code (`gamma = 1e-3`). Vor dem FMCND-Bau berichtigen.

Vor jedem Mac-Lauf: Laufzeit nennen und auf „Jetzt starten“ warten. Der Mac ist frei, solange R1 von SMRCSP
pausiert; C1 und das Fortsetzen von R1 nicht gleichzeitig laufen lassen (8 GB Speicher).

## 8. WS08-Gesamtpaket S0–S4 (19.12.2026, vorab festgelegt)

Auftrag: `today/prompts-pakete-ws08.md`, „Gemeinsamer Teil“ und Abschnitt 3. Nutzerentscheide vom 19.12.:
- Arme im Hauptlauf: NLrb (Bauform C, eingefroren, Saaten 1–3), RLS und BDD3. BDD3 ist der Hauptbezug.
- E2 bleibt: RLS läuft zusätzlich und wird geeicht.
- Lbb entfällt, damit ist E3 hinfällig.
- SP (Bodur 2017) wird nur genannt.

Dieser Abschnitt ersetzt die Abschnitte 4–6 und den Stand vom 18.12. abends, soweit er ihnen widerspricht.

### 8.1 Instanzmengen (fest, vor jeder Rechnung)

Alle Instanzen stammen aus dem Bodur-Archiv: 16 Netze cap101–cap134, je 5.000 Szenarien. Ein Block sind 250
aufeinanderfolgende Archivzeilen. Die Daten sind SHA-geprüft (`bdd3_cfls.data.load_bodur`, Name `cap123-b7`).
Block 1 ist die Paperinstanz.

| Menge | Instanzen | Zweck |
|---|---|---|
| **P** veröffentlicht | Block 1 = cap101–cap134 (16) | S1 Replikation; S4 Hauptlauf |
| **L** Lernen | Block 2 aller 16 Netze (`cap1xx-b2`) | S3 Daten und Training |
| **E** Entwicklung | Block 3 aller 16 Netze | S2 Eichung RLS, S3 Freigabe NLrb |
| **T** Test (frisch) | Block 4 aller 16 Netze | nur S4 |

- **Frisch heißt hier:** Test-Szenarien, die in keinem Training und keiner Eichung vorkamen. Die Netze (Kosten,
  Kapazitäten) sind dieselben. So hat es auch die frühere BDD3-Netzpipeline gehalten.
  - Das wird im Paper offen genannt.
  - Ganz neue Netze wären ein eigener Generator (Bodur 2017 nennt keinen). Offener Nutzerentscheid N1.
- **Wer was sehen darf:**
  - Auf T rechnet vor S4 niemand, auch kein Rauchtest. Der S4-Rauchtest läuft auf einer E-Instanz.
  - Auf P eicht niemand. S1 repliziert dort nur, die Wahl K\* richtet sich nach den Paperwerten.

### 8.2 Stufen, Regeln, Maße, Ziele, Budgets

**S0 Bestand** (etwa 0,5–2 h)
- Daten-SHA für P, L, E, T.
- Umgebung: `.venv-g10`, Gurobi 10.0.3, 1 Thread je Auftrag; torch-Umgebung für S3.
- Tests grün (PROX unter G10, CFLS).
- Orakel (Gesamtmodell, Gegenprobe) für E und T berechnen, sequentiell, falls noch nicht vorhanden. P hat es schon.
  L braucht keins.
- **Speichermessung:** je ein Rauchauftrag BDD3 (600 s mit Baum), RLS und NLrb mit Orakel-Vorschlag (je 600 s) auf
  einer E-Instanz der größten Gruppe (cap13x).
  - Parallelzahl P = min(60, ⌊0,7 · freier Speicher / (2 · größte Spitze)⌋).
  - Der Faktor 2 gilt, weil 10-h-Bäume wachsen. Jeder Auftrag hat zudem `SoftMemLimit` 8 GB.
- URTEIL S0: `ok | halt <grund>`.

**S1 Replikation BDD3** (etwa 3 h plus höchstens 10 h)
- **S1a Wurzel:** die vorhandene Stufe A unverändert: K1–K3 auf P mit Seeds 0–2, Wahlregel gegen Tab. 1 und 4.
- **S1b Tab. 2:** BDD3 K\* auf P, `paper_full` (10 h, Wurzel ≤ 5 h, Ziel 1 %), nur Seed 0 (16 Aufträge, eine Welle).
  Die Seeds im Hauptlauf liefert S4.
- **Maß S1b:** gelöst je Gruppe und mittlere Zeit gegen Tab. 2.
  - **Ziel:** mindestens 14/16 gelöst (Paper 15/16).
  - Unter 14 gibt es keinen Halt. Die Abweichung wird berichtet, weil der Rechner verschieden ist.
- **Entscheidungstabelle:**

  | Ergebnis | Folge |
  |---|---|
  | gültige Wahl K\* | S1b, dann S2 |
  | keine gültige Wahl | Halt mit Bericht, der Nutzer entscheidet |

- URTEIL S1: `K*=<K> d=<d> tab2=<gelöst>/16 | halt`.

**S2 Eichung RLS** (etwa 2–4 h; keine 10-h-Läufe)
- **Kandidaten (vorab, nur aus C&L):**
  - R1 = LBC wie auf SSLP (RstrMIP, δ = 0,5, K = 10, Frühabbruch);
  - R2 = wie auf SNIP (RstrMIP, δ = 0,5, K = 20, Frühabbruch; C&L-Ergebnisdateien `IterRstrLag_0.5_20_…`).
- **Instanzen:** E (16), Seed 0.
- **Lauf:** Wurzel mit eigenem Frühabbruch, dann B&C bis 1 %. Grenze 2 h je Auftrag, ungelöst zählt 2 h.
- **Maß:** SGM der Gesamtzeit (Shift 10 s) über E.
- **Regel:**
  - R2 nur, wenn SGM(R2) ≤ 0,95 · SGM(R1). Sonst R1, die C&L-Grundeinstellung.
  - Keine weiteren Kandidaten, keine Zusatzrunden.
- **Prüfung:** Jeder gelöste Auftrag erfüllt |UB − Orakel| ≤ 1 % · Orakel. Die UB ist exakt bewertet, Ziel 1 %.
  - Verletzt ein Auftrag das, gibt es einen Halt.
- URTEIL S2: `RLS=<R1|R2> sgm=<…> | halt`.

**S3 Eichung NLrb** (etwa 1–2 Nächte)
- **S3a Wirt:**
  - NLrb = Reihungs-Wirt (`reihung/wirt.py`, Bauform C) auf dem CFL-S-Kern, also auf demselben Kern wie RLS.
  - Prüfung wie [K4]: NLrb mit Vorschlag = LP-Start (kein Netz) und RLS laufen bis zur ersten Netzentscheidung
    bitgleich. Dazu kommt der Gültigkeitstest aller Zeilen.
- **S3b Merkmale:** Kern A–D mit 26 Spalten wie bei SSLP. Die Familien C, D und E7 sind unverändert.
  - A und B sind für CFL-S neu gefasst (je Anlage j: Fixkosten, Kapazität, Bedarf und Transportkosten des Szenarios;
    Rekurs-LP-Dual, Last, straffe Kapazität, Transportkosten).
  - Das Rezept steht in `cfls/merkmale.py` und wird vor dem Training eingefroren (Hash im Protokoll).
- **S3c Daten und Training:** genau die SSLP-Pipeline (Orakel-Daten → Labels → Punkte/Cache → U-B Bauform C,
  soft-min τ 0,05, Zufallsstart, Runden- und Epochenregeln, Saaten 1–3) auf L. Die Prüffaltung liegt innerhalb von L.
  - Schranken T2 (Prüfziel) und T7 (numpy = torch) hart.
  - Zwilling online = offline.
- **S3d Freigabe** online auf E gegen RLS (gewählt in S2):
  - Ablauf: Paper-Regel, dann B&C bis 1 %, Saat 1, Grenze 2 h.
  - **Schwelle (vorab):** SGM(NLrb)/SGM(RLS) ≤ 0,90 und NLrb schneller auf mindestens 9/16. Das entspricht der
    SSLP-Freigabe (≤ 0,90, ≥ 7/12).
  - **Budget:** keine Nachtrainings, die Methode ist eingefroren.
  - Ist die Schwelle verfehlt: Halt mit Bericht. Kein Hauptlauf ohne Wort des Nutzers.
- URTEIL S3: `frei q=<…> siege=<…>/16 | halt`.

**S4 Hauptlauf vorbereiten** (Vorbereitung etwa 0,5 h; der Lauf selbst erst auf Wort)
- **Eingefrorene Konfiguration:** `hauptlauf.json` mit
  - K\*, RLS-Wahl, Netzdateien mit SHA-256 und Merkmalsrezept-Hash;
  - Instanzlisten P + T, Zeitgrenzen und Git-Commit;
  - Hash der Datei selbst in `hauptlauf.sha256`.
- **Arme je Instanz** (verschränkt gestartet): NLrb Saat 1, 2, 3, RLS, BDD3 K\*. Das sind 5 × 32 = 160 Aufträge,
  10 h je Auftrag (Paper Tab. 2), Ziel 1 %.
- **Wechselregeln:**
  - NLrb mit Paper-Regel, RLS mit Frühabbruch (veröffentlicht), BDD3 mit eigenem Phasenwechsel (veröffentlicht);
    danach jeweils B&C bis 1 %.
  - Orakel-Wechsel (B&C an jedem Phasenende, Minimum) nur für NLrb Saat 1 und RLS als eigener Block nach dem
    Hauptlauf. Für BDD3 entfällt er, weil sein Baum zur Methode gehört.
- **Auswertung wie SSLP:**
  - SGM (Shift 10 s), Siege, gepaarter Vorzeichentest und Wilcoxon;
  - je Saat und gemittelt, die schlechteste Saat muss vorn liegen;
  - getrennt für P und T;
  - Hauptaussage NLrb gegen BDD3, Nebenaussage gegen RLS.
- **Rauchtest des Hauptlaufs:** alle 5 Arme auf einer E-Instanz (cap111-b3), 600 s. Danach **HALT**.
- URTEIL S4: `bereit <hash> | halt`.

### 8.3 Fairness NLrb gegen BDD3 über zwei Code-Basen (vorab)

1. **Gleiche Bedingungen:** gleicher Rechner, Gurobi 10.0.3, 1 Thread, `SoftMemLimit` 8 GB, gleiche Instanzen.
   Je Instanz werden alle Arme im selben Lauf verschränkt gestartet.
2. **Gleiche Ziele:** Gesamtzeit bis zur globalen Lücke ≤ 1 % mit exakt bewerteter UB, Grenze 10 h. Ungelöst zählt
   10 h.
3. **Jedes Verfahren mit seinem veröffentlichten Ablauf:** BDD3 mit eigenem Baum (Tab. 2). NLrb und RLS mit
   Benders-B&C (Lazy-Cuts) im Kern.
4. **Kerneichung (beschreibend, kein Ausschluss):** Beide Code-Basen rechnen dieselbe LP-Benders-Phase.
   - BDD3: Phase BD, LP-Schranke und Zeit dorthin.
   - Kern: `_startrunde` + `benders_level` bis zur LP-Schranke.
   - Berichtet wird das Zeitverhältnis je Instanz als Maß für den Code-Unterschied. Ab einem Median-Faktor über 1,5
     steht das als Einschränkung im Bericht.
5. **Kontrollarm (beschreibend):** RLS im Kern gegen BDD3 zeigt, wie weit die Wurzelverfahren und nicht die Code-Basen
   den Unterschied tragen.

### 8.4 Offene Nutzerentscheide

- **N1** Test nur mit frischen Szenarien derselben 16 Netze (Block 4, Vorschlag) oder zusätzlich neue Netze aus einem
  eigenen Generator.
- **N2** Orakel-Wechsel nur für NLrb Saat 1 und RLS (Vorschlag) oder für alle Saaten.
- **N3** Commit von `BDD3/PROX` und `BDD3/CFLS` mit 62 MB Rohdaten (nur auf dein Wort).
- **N4** Mac-Rauchtest cap101 (etwa 10 min, nur nach „Jetzt starten“).

### Umsetzung des Trainings und Orakel-Wechsels

Block 2 enthält zwölf Lerninstanzen und vier interne Prüfinstanzen für den ersten Trainingsdurchgang. Der zweite
Durchgang verwendet alle sechzehn. Die U-B-Zielpunkte benötigen je Lerninstanz ein nachgewiesenes Optimum der
erweiterten Form mit Transport-Gegenprobe. E7 entsteht aus den gespeicherten Zuständen über dieselbe Funktion wie
online. Die zwei im gemeinsamen Datenformat reservierten E3-Spalten werden von Bauform C ausgelassen. Die u-Kappe
wird je Durchgang aus dem größten Absolutwert der Lambda-Labels seiner Lernmenge bestimmt und bei 8 begrenzt.
Pro Kopf und Runde sind bis zu 1.500 Nachschärfungen vorgesehen. Die Freigabe verlangt T2 und T7 für alle drei Saaten.

Der Orakel-Wechsel misst den tatsächlichen Wechselstand neu und prüft die früheren Phasenenden auf demselben
archivierten Pfad. Die LP-Schranke wird bei jedem Schnittpräfix gegen das Originalprotokoll geprüft. Vor der
Hauptlauf-Freigabe läuft eine Probe mit allen fünf Armen samt Wechselprobe auf cap111-b3.

Die ausführbaren Befehle stehen in `BDD3/CFLS/AUFTRAG_WS08.md`. Verwendet werden die frischen Szenarien aus Block 4
und der Orakel-Wechsel für NLrb Saat 1 und RLS gemäß §8. Neue Netze und weitere Orakel-Saaten sind spätere Erweiterungen.
