# Prompts für die vier Problem-Chats: WS08-Gesamtpakete (19.12.2026)

Je Problem ein Prompt für den verzweigten Chat. Der gemeinsame Teil steht in jedem Prompt vollständig, damit jeder
Chat ohne Rückfrage arbeiten kann.

| Problem | Chat | Sitzung |
|---|---|---|
| SMRCSP | nlrb-new-problems-for-7 | local_4aec09fe-4d46-40d3-8249-3eaf11939587 |
| SNIP | nlrb-new-problems-for-6 | local_47354bf4-36af-4f79-80e9-f3df41e44923 |
| CFL-S | nlrb-new-problems-for-5 | local_facc4d6c-111d-4fdf-8a87-4c9ef000b980 |
| FMCND | fmcnd-r2 | local_74dac92a-f31a-47cf-883c-59201361741d |

---

## Gemeinsamer Teil (in jedem Prompt enthalten)

```
GEMEINSAM FÜR ALLE VIER PAKETE

Ziel: Ein WS08-Gesamtpaket für dieses Problem. Claude Code auf der WS08 arbeitet es eigenständig ab, von der
Replikation bzw. Eichung der Bezüge bis zu einem startbereiten Hauptlauf (Vergleich der Arme). Baue auf allem auf,
was es zu diesem Problem schon gibt (Plan, Code, Vorläufe, ein schon gebautes Paket). Erweitern, nicht neu bauen.

Entscheide des Nutzers (19.12., siehe today/plan-nlrb-neue-probleme.md §2):
- Arme im Hauptlauf: NLrb (Bauform C, eingefroren, Saaten 1–3), RLS (auf allen vier Problemen) und zusätzlich
  der Hauptbezug aus der Literatur, wo er nicht RLS ist. Preprint-Arme (Lbb, ADPBA) gehören nicht ins Paket;
  Punkt d ist offen.
- SSLP ist fertig und nicht Teil dieser Pakete.

Stufen des Pakets. Jede Stufe hat eine vorab festgelegte Regel, ein Maß, ein Ziel, ein Budget und am Ende eine
maschinenlesbare Zeile „URTEIL …“:
- S0 Bestand: Daten (SHA-256), Umgebung (.venv-g10, Gurobi 10, 1 Thread je Auftrag), Tests grün, Speicher je
  Auftrag messen und daraus die Parallelzahl ableiten.
- S1 Replikation des Hauptbezugs gegen die Paperwerte. Gibt es auf dem Problem keine Paperwerte für ein
  Lagrange-Verfahren, wird stattdessen RLS geeicht (wie S2).
- S2 Eichung RLS, wenn RLS nicht schon in S1 repliziert wurde: Start mit den C&L-Einstellungen (RstrMIP, δ, K,
  Frühabbruch, dann B&C). Gewählt wird unter wenigen vorab genannten Kandidaten auf Entwicklungsinstanzen nach einem
  vorab festgelegten Maß (z. B. Gesamtzeit nach der Paper-Regel). Prüfung: Optimum gleich EF oder Bestwert.
- S3 Eichung NLrb:
  - Wirt fertig und gegen den RLS-Pfad geprüft (Prüfregel wie [K4]: gleicher Pfad bis zur ersten Netzentscheidung).
  - Instanzgenerator mit getrennten Mengen für Training, Entwicklung und Test.
  - Orakel-Labels (λ*), Training nach der SSLP-Pipeline (Bauform C und Trainingsregeln unverändert).
  - Freigabe online gegen RLS auf Entwicklungsinstanzen mit vorab festgelegter Schwelle.
- S4 Hauptlauf vorbereiten:
  - Eingefrorene Konfigurationen aller Arme in einer Datei mit Hash.
  - Instanzlisten: veröffentlichte Instanzen plus frische Testinstanzen, die weder im Training noch in einer Eichung
    benutzt wurden.
  - Saaten, Zeitgrenzen, Paper-Regel plus Orakel-Wechsel, je Instanz alle Arme verschränkt gestartet (Lastrauschen).
  - Auswertung wie bei SSLP (geometrisches Zeitmittel, Siege, Vorzeichentest, schlechteste Saat).
  - Rauchtest des Hauptlaufs auf einer Instanz. Danach HALT: Der Hauptlauf startet erst auf Wort des Nutzers.

Autonomie auf der WS08 (Auftragsdatei AUFTRAG_*.md im Problemordner):
- Je Stufe stehen dort Eingaben, Befehle, erwartete Dauer und eine Entscheidungstabelle: „Ergebnis X → Konfiguration
  Y, nächste Stufe oder Halt“. Dazu ein Budget (höchstens n Zusatzrunden, höchstens h Stunden) und die
  Halt-Bedingungen.
- Claude auf der WS08 darf:
  - unter den vorab gelisteten Konfigurationen wählen;
  - innerhalb des Budgets zusätzliche Eichrunden starten;
  - Fehler beheben, die das Verhalten nicht ändern (immer mit Test).
- Claude auf der WS08 darf nicht: Methode, Gültigkeit der Cuts, Testinstanzen oder Bewertungsregeln ändern; auf
  Testinstanzen eichen; cuts.npz löschen; Ziele nachträglich anpassen. Wäre eines davon nötig: Halt mit Bericht.
- „Bestmöglich“ heißt: Maß und Ziel stehen vorab fest. Wird das Ziel im Budget nicht erreicht, gilt die beste
  Konfiguration nach dem Maß, und die Abweichung wird berichtet. Nicht endlos weitersuchen.
- Jede Entscheidung mit Begründung in PROTOKOLL.md, den Stand in STAND.md. Zwischenstände (nur kleine
  Ergebnisdateien) committen und pushen, damit der Nutzer mitlesen kann.

Rahmen:
- WS08-Arbeitsweise: Laufordner → privates Repo → Pull auf der WS08 → Ergebnisse zurück. Die WS08 läuft unter
  Windows (Pfade, Zeilenenden, .gitattributes).
- Vor dem Push ein Rauchtest auf dem Mac: Laufzeit nennen und erst nach „Jetzt starten“ beginnen.
- Fremdcode ohne Lizenz (C&L, BCompose) kommt nur nach Freigabe des Nutzers ins private Repo.
- Committen und pushen nur auf Wort des Nutzers. Antworten auf Deutsch.
- Ergebnis dieses Chats: Paketdateien, aktualisierter Problemplan und eine kurze Übersicht (Stufen, Dauer,
  Entscheidungspunkte, offene Nutzerentscheide).
```

---

## 1. SMRCSP (nlrb-new-problems-for-7)

```
Bitte bereite das WS08-Gesamtpaket für SMRCSP vor. [Gemeinsamer Teil siehe unten]

SMRCSP konkret:
- Bezüge: Auf SMRCSP wurde kein begutachtetes Lagrange-Verfahren gerechnet. Deshalb wird RLS selbst aufgesetzt und
  geeicht (C&L-Originalcode in BDD3/SMRCSP; Paperwerte gibt es nicht). Das einzige Verfahren aus der Literatur ist
  R von Deng & Xie (Preprint).
- S1 = Instanzanker über Deng & Xie: Replikation von Tab. 2 (|J| = 5 und 7) mit vielen Saaten je Klasse als
  Verteilung. Grund: Die Generatorprüfung (ergebnisse/20261219_generatorpruefung) zeigt, dass die Abweichung aus der
  Ziehung kommt.
  - L, B, SB und R laufen in beiden Lesarten: „Muster D&X“ und „L* für alle“.
  - K wird nach einer vorab festgelegten Regel gewählt. Der Hinweis aus R1 deutet auf ein kleines K.
  - Die vorab festgelegte R1-Regel (Bedingung b) ist dafür auf eine Verteilungsaussage umzustellen.
  - Den Mac-Lauf R1 (pausiert bei 124/248, ergebnisse/20261218-160602_r1, PAUSE.txt) entweder abschließen oder durch
    diese Stufe ersetzen. Entscheiden und begründen.
- S2 Eichung RLS (Kandidaten aus den C&L-Einstellungen, Prüfung gegen das EF-Optimum, auf Entwicklungsinstanzen).
- S3 NLrb: Wirt und Master mit Nebenbedingungen der ersten Stufe sind neu, ebenso die Merkmalsfamilien A/B
  (plan-smrcsp-dx-rls-nlrb.md §3). Das Netz wird neu trainiert.
- S4 Hauptlauf: Pflichtarme sind NLrb und RLS. R (beide Formen) wird als zuschaltbarer Arm vorbereitet, Standard aus,
  bis der Nutzer Punkt d entscheidet.
- Grundlage: today/plan-smrcsp-dx-rls-nlrb.md (P1b war als WS08-Paket skizziert), BDD3/SMRCSP/README.md.

[Gemeinsamer Teil wie oben einfügen]
```

## 2. SNIP (nlrb-new-problems-for-6)

```
Bitte erweitere das schon gebaute SNIP-Paket zum WS08-Gesamtpaket. [Gemeinsamer Teil siehe unten]

SNIP konkret:
- Bezüge: Hauptbezug ist RLS. C&L haben es auf SNIP gerechnet und schlagen dort ihren BDD-Nachbau. BDD bleibt
  Paperwert. Lbb entfällt (Grundsatz vom 19.12.). Es gibt keinen Preprint-Arm.
- S1 = das vorhandene Paket (BDD3/SNIP/AUFTRAG_CL_REPLIKATION.md, repro_cl/, Blöcke 0–5): Replikation des
  C&L-Originals. Offene Nutzerentscheide dort: C&L-Code in der Positivliste, Tab. 5 ja oder nein, Threads,
  R1-Instanzen, Mac-R0-Rauchtest vor dem Push. Diese Fragen dem Nutzer gesammelt vorlegen.
- S2 entfällt als Eichung, weil RLS in S1 repliziert wird. Neu ist dafür der Nachweis, dass unser Nachbau-Kern
  (BDD3/SSLP/sslp_wirte) auf SNIP dem Original folgt.
  - SNIP-Szenarioteil bauen: Benders-Phase mit Schnittebenen; Lagrange-Unterproblem als MILP mit binären Kopien und
    stetigem π; α = 0,1.
  - Prüfregel [K4] (bitgleich) gegen die S1-Läufe des Originals.
- S3 NLrb: Alle 20 Fokusinstanzen teilen Graph, D und Szenarien. Es braucht einen Generator für frische Trainings-,
  Entwicklungs- und Testinstanzen (z. B. r neu ziehen, andere Budgets b).
  - π̄-Frage vorab festlegen: psi-Datei oder --psi berechnet. Die Datei passt nur zu Instanz 0.
- S4 Hauptlauf: NLrb und RLS auf den 20 Fokusinstanzen (snipno 3, b ∈ {30, 50, 70, 90}) plus frischen
  Testinstanzen. Paper-Regel = Frühabbruch von LBC, dazu der Orakel-Wechsel.
- Grundlage: today/plan-snip-replikation.md (§4 „Was für NLrb auf SNIP danach kommt“), BDD3/SNIP/README.md.

[Gemeinsamer Teil wie oben einfügen]
```

## 3. CFL-S (nlrb-new-problems-for-5)

```
Bitte erweitere das schon gebaute CFL-S-Paket zum WS08-Gesamtpaket. [Gemeinsamer Teil siehe unten]

CFL-S konkret:
- Bezüge:
  - Hauptbezug ist BDD3 (Rahmaniani 2020).
  - RLS läuft zusätzlich (E2 bleibt). Auf CFL-S gibt es keine Paperwerte für RLS, also wird es geeicht.
  - Lbb entfällt; E3 ist damit hinfällig.
  - SP (Bodur 2017) wird nur genannt.
- S1 = vorhandene Stufe A (BDD3/CFLS/cfls/paket.py, AUFTRAG_WS08.md): K1–K3 auf cap101–134, Wahlregel gegen Tab. 1
  und 4. Danach Tab. 2 (10 h) für BDD3 K*.
- S2 Eichung RLS: die heutige Stufe B (RLS über den Wirt cfls/wirt.py, C&L-Einstellung LBC). Vorab festlegen, ob und
  welche Kandidaten (δ, K) auf Entwicklungsinstanzen verglichen werden. Die 10-h-Läufe gehören in den Hauptlauf,
  nicht in die Eichung.
- S3 NLrb: NLrb = RLS-Wirt + Netz (gleicher Kern wie RLS; Grundsatz „Wirt gegen Wirt + Netz“). Das Netz wird auf
  erzeugten CFL-S-Instanzen neu trainiert: Generator nach Bodur bzw. aus der früheren BDD3-Netzpipeline, getrennt von
  cap101–134. Vorab festlegen, wie der Vergleich NLrb gegen BDD3 über zwei Code-Basen fair wird (gleicher Solver,
  gleicher Rechner, gleiche Abbruchziele).
- S4 Hauptlauf: NLrb, RLS und BDD3 K* auf cap101–134 plus frischen Testinstanzen.
- Offen aus dem Paketbau: Rauchtest auf cap101 auf dem Mac (etwa 10 min, nur nach „Jetzt starten“), Commit von
  BDD3/PROX und BDD3/CFLS (62 MB Rohdaten, .gitattributes).
- Grundlage: today/plan-cfls-replikation.md, BDD3/PROX/README.md ([K1]–[K20]).

[Gemeinsamer Teil wie oben einfügen]
```

## 4. FMCND (fmcnd-r2)

```
Bitte baue aus der laufenden FMCND-Replikation das WS08-Gesamtpaket. [Gemeinsamer Teil siehe unten]

FMCND konkret:
- Bezüge:
  - Hauptbezug ist BDD3 (Rahmaniani 2020, Tab. 1 und 2).
  - RLS läuft zusätzlich. Auf FMCND gibt es keine Paperwerte für RLS, also wird es geeicht.
  - „smcf“ bei Lbb und ADPBA ist sehr wahrscheinlich dasselbe Problem (r04, 500 Szenarien). Diese Preprints sind aber
    nicht im Paket (Punkt d offen). Nur festhalten.
  - Gesamt-SOTA ist wahrscheinlich das beschleunigte Benders (RCGR17); nur nennen.
- Vorläufe: BDD3/FMCND (Lader, Modell, Tests). R0 und R1 sind fertig (Korrelation 0, 16 Szenarien, ohne starke
  Ungleichungen; BD trifft r04–r09 auf ±3 pp). R2 (BDD3-Wurzel) und Gate G-FMCND stehen aus.
- S1 = Replikation Tab. 1 (BD, BDD1, BDD3 auf r04–r09, 1 h Wurzel) und Tab. 2 (Teilmenge, 10 h, BD und BDD3), mit
  Wahlregel für die offenen Lesarten (plan-fmcnd-replikation.md §2, F-O1 bis F-O6). Ist R2 auf dem Mac noch nicht
  gelaufen, gehört es als erster Block ins Paket. Das Gate G-FMCND wird zur Entscheidungstabelle.
- S2 Eichung RLS: neuer FMCND-Wirt im Nachbau-Kern (BDD3/SSLP/sslp_wirte), mit Zulässigkeits-Cuts, weil der Rekurs
  nicht vollständig ist. Kandidaten aus den C&L-Einstellungen, Prüfung gegen EF bzw. Bestwert.
- S3 NLrb: NLrb = RLS-Wirt + Netz. Trainingsinstanzen aus anderen Korrelationen und Szenarienzahlen derselben Netze
  (z. B. 0,4/0,6, 32 Szenarien), getestet auf der Paper-Auswahl (plan §4 P-C).
- S4 Hauptlauf: NLrb, RLS und BDD3 auf r04–r09 (r10 mit Hinweis) plus frischen Testinstanzen.
- BCompose hat keine Lizenz: nur lokal, ins Repo nur nach Freigabe.
- Grundlage: today/plan-fmcnd-replikation.md, BDD3/FMCND/README.md.

[Gemeinsamer Teil wie oben einfügen]
```
