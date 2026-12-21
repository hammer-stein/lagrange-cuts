# BDD3 für CFL-S – Implementierung (Schritt 4)

Eigenständige Python-Implementierung nach `../bdd3-cfls-spezifikation.md`
(Stand 30.10.2026, SHA-256 `aa527384…`). Methode: CIRRELT-2019-27, BDD3 mit
klassischen Zulässigkeits-Cuts auf den Bodur-CFL-S-Daten (erste 250 Szenarien,
d = max(r, 0), D_max = D_eff). Keine bitgenaue Replikation der Papertabellen.

## Stand auf einen Blick

| Abnahmetor (B7.6) | Ergebnis |
|---|---|
| Umgebung | Python 3.12.2 arm64, gurobipy 13.0.1, NumPy 2.5.4, pytest 9.2.0 in `.venv-bdd3` (eingefroren in `requirements-lock.txt`) |
| Lizenz | bestanden (30.10.2026): Gurobi-Web-Lizenz (WLS) unter `~/gurobi.lic`; 50×50-Szenariomodell löst. WLS braucht beim Start eine Internetverbindung. Vorher war nur die größenbeschränkte Lizenz aktiv (Fehler 10010). |
| Daten | alle 16 Importe gegen Audit-Hashes, 2.347 negative Roh-RHS, D_eff > D_raw genau bei cap113/114/124, Manifeste unter `daten/manifeste/` |
| Referenzen | cap101–104: Zertifikate rational nachgeprüft; Referenzvektor im neuen Szenariomodell innerhalb der Intervalle |
| Mathematik | Kopie-LP = Transport-LP, LP-/SB-/Lagrange-/FEAS-Cuts gültig gegen Enumeration, Zertifikate, Spielbeispiel §9 |
| Ausführungsvertrag | drei Phasen, PROX, Stagnation, Budgetabbrüche, MIPSOL-Callback, erneute Lazy-Verletzung, Callback-Ausnahme/-Zeitende |
| E1–E3 | einzeln und kombiniert gegen das direkte Gesamtmodell |
| Originalläufe | Smoke-Suite `core`/`smoke_original` vollständig (30.10.2026, `ergebnisse/20261030-131719_suite_core_smoke_original`): alle vier `time_limit`, keine Diagnosen, Callback sauber; cap101: LB 707.111 ≤ Referenz 733.827 ≤ UB 737.477 |
| Erweiterungsprofil | Smoke-Suite `bdd3_extensions` (`ergebnisse/20261030-142854_suite_bdd3_extensions_smoke_original`): alle vier `time_limit`, keine Diagnosen. Gegenüber `core` bessere UB bei cap101/111, sonst schwächere Schranken; E1 fixiert nie (siehe Offene Punkte) |

`pytest`: alle 86 Tests bestehen, einschließlich Lizenztest (`-m lizenz`).

## Aufbau

```
BDD3/PROX/                Standardverfahren BDD3 (seit 04.11.2026 unter BDD3/PROX, Ordnerübersicht in BDD3/MD/ordnerstruktur.md)
├── .venv-bdd3/           Umgebung (siehe Stand auf einen Blick)
├── bdd3_cfls/            Paket (Struktur nach Spezifikation B2.4)
│   ├── data.py           S1  Bodur-Adapter, Instance, Invarianten, Manifest, Fingerabdruck
│   ├── models.py         S2/S3  Master, Kopie-LP, FEAS-LP, binäres Oracle (nur Bau + Parameter)
│   ├── oracles.py        S3/S6  Solves, geprüfte Resultate, duale Zertifikate, UB-Bewertung
│   ├── cuts.py           S3/S6  Cut-Daten, Separation, Einfügen
│   ├── lagrangian.py     S5  SB-Solve und genau eine PROX-Suche
│   ├── algorithm.py      S4  Wurzelphasen LP → SB → LAGRANGE, Branch-and-Cut-Callback
│   ├── checkpoint.py     [K17] Checkpoint am Phasenende sichern, laden, fortsetzen
│   ├── erfassung.py      [K18] Rohdaten je Anker (anker/<ord>_<id>.npz)
│   ├── datensatz.py      [K18] train/test-Datensatz für das Netz aus den Ankerdateien
│   ├── nachlauf.py       [K19] Nachlauf N1–N6 (Barrier-λ, Rundungen, Grenzkosten, fremde Punkte, E2-Kandidaten, κ = 50)
│   ├── extensions.py     S7  E1 Fixierung, E2 Pool, E3 innerer Gap
│   ├── results.py        S6/S7  Toleranzen, Profile, Deadline, Status, Ergebnisdateien
│   ├── reference.py      B6.8  Referenzintervalle, rationale Nachprüfung
│   ├── orakel.py         [K13] wahres Optimum (Zertifikat oder Gesamtmodell), Gap LB/UB in %
│   ├── tabellen.py       [K15] Varianten BD/BDD1/BDD3 und Paper-Tabellen 5–7 (CFL-S)
│   ├── status.py         [K16] Live-Tabelle einer Suite (fertig, aktiv, ausstehend)
│   └── cli.py            Einzellauf, Suite, Daten-/Referenz-/Umgebungsprüfung
├── tests/                Abnahmetests nach Abschnitt 10.1 und B7.6
│   └── referenzmodell.py unabhängige Referenz: Transport-LP, Gesamtmodell, Enumeration
├── daten/                bitgleiche Kopie der 16 Bodur-Rohdateien + Audit + Zertifikate
├── datensatz/            neu gebaute Datensätze je Suite train/, test/; der aktuelle liegt in BDD3/Trainingsdaten und BDD3/Testdaten
└── ergebnisse/           ein neues Verzeichnis je Lauf (manifest/iterations/summary)
```

Abhängigkeiten laufen nur in eine Richtung:
`data`, `results` ← `cuts` ← `models` ← `oracles` ← `lagrangian`, `extensions`, `reference` ← `orakel` ← `tabellen` ← `algorithm` ← `cli`.

### Datenfluss eines Laufs

1. `data.load_bodur` liest die sieben Arrays strikt, prüft Struktur und Audit und baut eine unveränderliche `Instance`.
2. `algorithm.BDD3Solver.run`:
   **INITIALIZE** (Umgebungen, ein Kopie-LP/FEAS-LP/Oracle, all-open-UB) →
   **ROOT_LP/SB/LAGRANGE** (je äußerer Iteration: Anker einfrieren, alle Szenarien, stärksten zertifizierten Cut am Anker übernehmen, Master neu lösen, LB nur aus dualem Zertifikat) →
   **TREE** (binärer Master mit allen Cuts, `LazyConstraints`, MIPSOL prüft Kandidaten mit klassischen LPs) → **FINISHED**.
3. `results.RunLog` schreibt `manifest.json`, `iterations.jsonl` (Iterationen, jeder innere MILP-Solve, Kandidaten), `summary.json` (nach jeder Iteration atomar) und `gurobi_master.log`.

### Wo ändere ich was?

| Änderung | Stelle |
|---|---|
| Toleranzen, Gap-Formel, Profile, Paperparameter | `results.py` (Abschnitt „Numerische Regeln“, `Config`, `*_PROFILES`) |
| Modellzeilen/Vorzeichen | `models.py` (`_ScenarioStructure`) und dazu passend `oracles.lp_certificate` |
| Cut-Auswahl je Szenario | `cuts.best_at_anchor`, Aufruf in `algorithm._root_pass` |
| Multiplikatorsuche | `lagrangian.local_search` / `ProxModel` |
| Phasenwechsel/Stagnation | `algorithm._root` |
| Kandidatenprüfung im Baum | `algorithm.TreeCallback._candidate` |

## Bedienung

```bash
cd BDD3
.venv-bdd3/bin/python -m bdd3_cfls.cli env-check                 # Abnahmetor B2.4
.venv-bdd3/bin/python -m bdd3_cfls.cli data-check                # 16 Importe + Manifeste
.venv-bdd3/bin/python -m bdd3_cfls.cli reference                 # cap101–104
.venv-bdd3/bin/python -m bdd3_cfls.cli run cap101 --method core --resources smoke_original
.venv-bdd3/bin/python -m bdd3_cfls.cli run synthetic:6,8,4,0 --resources correctness
.venv-bdd3/bin/python -m bdd3_cfls.cli suite --method core --resources smoke_original
.venv-bdd3/bin/python -m bdd3_cfls.cli orakel cap111 --time-limit 3600  # wahres Optimum per Gesamtmodell
.venv-bdd3/bin/python -m bdd3_cfls.cli vergleich                        # alle Läufe: LB, UB, Orakel, Gap in %
.venv-bdd3/bin/python -m bdd3_cfls.cli tabellen                        # Paper-Tabellen 5–7 für BD, BDD1, BDD3
.venv-bdd3/bin/python -m bdd3_cfls.cli suite --instances alle --resources paper_root --parallel 4   # alle 16, vier gleichzeitig
.venv-bdd3/bin/python -m bdd3_cfls.cli status --folgen                  # Live-Tabelle der neuesten Suite, alle 15 s
.venv-bdd3/bin/python -m bdd3_cfls.cli run cap101 --variante BD --resources paper_root   # eigenständiges BD
.venv-bdd3/bin/python -m bdd3_cfls.cli suite --instances alle --resources paper_root --variante BDD1 --parallel 4  # bis Ende Phase 2 [K17]
.venv-bdd3/bin/python -m bdd3_cfls.cli suite --fortsetzen ergebnisse/<suite> --max-iterationen 1 --parallel 4     # erster Lagrange-Anker
.venv-bdd3/bin/python -m bdd3_cfls.cli suite --fortsetzen ergebnisse/<suite> --parallel 4                         # Phase 3 vollständig
.venv-bdd3/bin/python -m bdd3_cfls.cli fortsetzen ergebnisse/<laufordner> [--max-iterationen N]                 # ein Lauf
.venv-bdd3/bin/python -m bdd3_cfls.cli datensatz ergebnisse/<suite>                    # train/test für das Netz [K18]
.venv-bdd3/bin/python -m bdd3_cfls.cli nachlauf ergebnisse/<suite> --parallel 4          # N1–N6 [K19]
.venv-bdd3/bin/python -m bdd3_cfls.cli datensatz ergebnisse/<suite> --nachlauf ergebnisse/<nachlauf>
.venv-bdd3/bin/python -m pytest                                   # alle Tests
.venv-bdd3/bin/python -m pytest -m "not lizenz"                   # ohne Lizenztor
```

Profile: `--method core | bdd3_extensions`, einzeln `--e1/--no-e1`, `--e2/--no-e2`, `--e3/--no-e3` (auch bei `suite`). **Auf der Kommandozeile ist E2 standardmäßig an** ([K14]); `run cap101` rechnet also `core+E2`, `--no-e2` gibt den reinen Kern. Abweichende Schalter stehen im Profilnamen (`core+E2`, `bdd3_extensions-E1`) und damit auch im Ergebnisordner.
Ressourcen: `smoke_original` (600/300 s), `paper_root` (3.600 s, Root-only), `root_2h` (7.200 s, Root-only; Kontrolle, ob das Wurzelbudget der Engpass ist), `paper_full` (36.000/18.000 s), `correctness` (60 s, Gap 0). `--root-only` erzwingt Root-only.
Die Suite startet jede Instanz als eigenen Prozess und hält bei `license_error`, `memory_limit` oder `numerical_failure` an.

Ausgänge: `gap_reached`, `completed_root`, `time_limit`, `memory_limit`, `numerical_failure`, `infeasible`, `unbounded`, zusätzlich `license_error` und `infeasible_data`.

## In Schritt 4 getroffene Umsetzungskonventionen [K]

Die Spezifikation ließ diese technischen Details offen; sie ändern keine Säule. Ausnahme: [K12] weicht bewusst vom Paperparameter ab.

1. **Term-API statt Matrix-API:** gurobipys MVar-Arithmetik verlangt SciPy. B2.4 sieht nur NumPy vor, daher Listen von `Var`/`Constr` mit blockweisem `getAttr`/`setAttr`.
2. **Ein Cut je Szenario und Iteration:** der am Anker stärkste zertifizierte Kandidat, bei Gleichstand klassisch vor früher erzeugt (B4.8 Punkt 3), sofern am Masterpunkt verletzt.
3. **Nahezu binär:** Masterpunkte und Callback-Kandidaten mit Abstand ≤ 1e-6 zu einem binären Vektor werden auf diesen festgelegt (nur bei erfüllter Gesamtkapazität) und vollständig neu bewertet.
4. **Gap-Erreichen:** `gap ≤ Ziel` oder `UB − LB ≤ ε_cut(LB, UB)`. Ohne diese absolute Zusatztoleranz wäre Ziel 0 (Profil `correctness`) wegen der Separationstoleranz der θ-Werte unerreichbar.
5. **Identische Wiederholungen überspringen** (B4.5 erlaubt das): ohne neu eingefügte Cuts und ohne E2 ist der Master unverändert, die Phase endet sofort mit Stagnation (Ereignis `skip_identical`).
6. **all-open** liefert nur die Start-UB, keine Master-Cuts.
7. **E1** wirkt in der lokalen Suche der Lagrange-Phase einschließlich ihres SB-Starts (t = 0), nicht im SB-Solve der Phase 2.
8. **E2:** Die klassischen Cuts eines UB-verbessernden Poolkandidaten werden unabhängig von ihrer Verletzung eingefügt.
9. **Diagnosefälle brechen kontrolliert ab** (`numerical_failure`) statt still weiterzulaufen: LP mit Dual-/Primalabweichung über ε_val, Oracle `INFEASIBLE`/`UNBOUNDED`, L > U, numerisch gescheiterter Master. Schranken bleiben die zuletzt zertifizierten.
10. **Solverprotokolle:** Das Masterprotokoll wird immer geschrieben. Das der Szenario-Solves ist abschaltbar (`Config.sub_solver_log`, Standard aus), weil es ~1 MB/s wächst. Alle Solve-Resultate stehen ohnehin in `iterations.jsonl`.
11. **Daten:** Die 16 Rohdateien liegen bitgleich in `daten/bodur_original/`; jeder Import prüft ihren SHA-256 gegen `daten/datenaudit.json`.
12. **δ₀ = 1e−3 statt Paperwert 1e−2** (31.10.2026, auf Nutzerentscheidung): δ ist nicht skalenfrei; der PROX-Schritt ist etwa (y^k − z)/δ_t, unabhängig von der Kostengröße, während unsere ungewichteten λ bei |λ_i| bis ~2·10⁵ liegen. Mit 1e−2 endete jede Suche bei κ noch linear steigend (cap101 Wurzellücke 4,36 %), mit 1e−3 0,43 % bei gleicher Zeit. Gültigkeit der Cuts unberührt. Die Spezifikation nennt weiterhin 1e−2.
13. **Orakel (31.10.2026, auf Nutzerwunsch):** `summary.json` enthält zusätzlich den Block `orakel` mit dem wahren Optimum und `gap_lb_prozent = 100·(opt − LB)/opt` sowie `gap_ub_prozent = 100·(UB − opt)/opt` für die End-LB/-UB (bei Root-only gleich der Wurzel); `run` gibt beides mit aus. Quelle in Rangfolge: rationales Zertifikat (cap101–104), sonst `daten/orakel.json` aus `cli orakel` (Gesamtmodell mit Gurobi, MIPGap 0, Verstärkung x ≤ d·y, Gegenprobe des Lösungsvektors mit den Szenario-LPs; gespeichert nur bei bestandener Gegenprobe und passendem Modellfingerabdruck). Im Zeitlimit wird nur ein Intervall gespeichert, die Lücken erscheinen dann als Intervall. Das Orakel beeinflusst den Algorithmus nicht. Die Spezifikation (B6.8) sieht für cap111–134 bisher keine Referenz vor.
14. **E2 standardmäßig an (31.10.2026, auf Nutzerentscheidung):** `cli run` und `cli suite` schalten den Kandidatenpool ein, weil die Wurzel ohne E2 nur die all-open-UB kennt und Tabelle 4 des Papers die UB mit Pool misst. Das Methodenprofil `core` selbst bleibt unverändert (Kern ohne Erweiterungen, Tests und Spezifikation); die Abweichung steht im Profilnamen.
15. **Paper-Varianten BD, BDD1, BDD3 (31.10.2026, auf Nutzerwunsch):** Die Varianten sind Präfixe der Wurzelphasen (BD = LP-Phase, BDD1 = + SB, BDD3 = + Lagrange; `Config.variante`, CLI `--variante`). Da Läufe deterministisch sind, enthält jeder BDD3-Lauf BD und BDD1 exakt als Zwischenstände; `summary.json` hält sie im Block `wurzel_varianten` fest (LB, UB, Zeit, Ende, Orakel-Lücken). Endet ein Lauf vor einer späteren Phase, gilt für die längere Variante der letzte Stand, weil sie dort ebenfalls geendet hätte. `cli tabellen` baut daraus die Tabellen 5–7 des Papers (nur CFL-S): Wurzelwerte aus dem neuesten BDD3-Lauf je Instanz mit `--wurzel-ressourcen` (Standard `paper_root`) und aktuellem δ₀. Die Spalten „gelöst in 10 h“ (Paper Tab. 2) entfallen auf Nutzerentscheidung; volle Läufe sind dafür nicht nötig. Jede Zelle zeigt unseren Wert und in Klammern den Paperwert; Gruppenmittel nur über vorhandene Instanzen (Spalte n).
16. **Parallele Suite und Live-Status (31.10.2026, auf Nutzerwunsch):** `suite --parallel N` startet höchstens N Läufe gleichzeitig (Standard 1 = B6.7; parallele Zeiten sind keine sauberen Messwerte), `--instances alle` plant alle 16. `suite.json` enthält von Beginn an den Plan und wird bei jedem Start und Ende aktualisiert; die Ausgabe jedes Laufs steht in `log_<instanz>.txt`. `cli status [suite] [--folgen SEK]` zeigt eine Tabelle je geplanter Instanz: fertige mit Endwerten BD/BDD1/BDD3/UB, aktive mit Phase, Iteration und Live-Lücken (mit *; Stand der letzten gesicherten Iteration), ausstehende vorab eingetragen; ohne neuen Stand seit 30 min wird ein Lauf als „steht?“ markiert. Die Tabelle wird zusätzlich als `<suite>/status.md` geschrieben.
17. **Vollständiges Protokoll, Checkpoint und Fortsetzen (01.11.2026, auf Nutzerwunsch, Vorbereitung Lern-Prototyp):** `iterations.jsonl` enthält jetzt alles, um jeden Cut nachzuvollziehen: Ereignis `anker` je Iteration (y^k nach Einrasten, Masterpunkt, θ), `szenario` je Anker und Szenario (klassisches LP: Status, Q^LP, Achsenabschnitt, Steigung λ̂; FEAS-Daten; gewählter und eingefügter Cut; Ende der Multiplikatorsuche), `inner` zusätzlich mit Oracle-Lösung z und c^T x (die PROX-Flächen), `pool_evaluation` mit Zahl eingefügter Cuts. Vorher fehlte y^k, aus den λ-Gleichungen war es nur für 21 von 361 Ankern eindeutig. Am Ende jeder Wurzelphase außer der letzten, wenn sie durch Stagnation endet, schreibt der Lauf `checkpoint_<PHASE>.npz` (Cuts, Schranken, Zähler, verbrauchte Zeit, E2-Pool, nächster Masterpunkt, Simplex-Basen von Master, Kopie- und FEAS-LP) und protokolliert den nächsten Anker im Ereignis `checkpoint`. `cli fortsetzen` bzw. `suite --fortsetzen <suite>` setzt mit der Konfiguration aus dem Checkpoint fort; wählbar sind nur `--variante` und `--max-iterationen N` (höchstens N Iterationen je Phase, Ende `iteration_limit`). Das Zeitbudget läuft ab der gesicherten Zeit weiter. Fortgesetzt ist bitgleich zum durchgehenden Lauf (Test auf synthetischer Instanz). Ereignisse werden nur noch ohne Ergebnisordner im Speicher gehalten. `cli tabellen` übergeht Läufe mit Iterationsgrenze.
18. **Vollständige Datenerfassung und Datensatz (02.11.2026, auf Nutzerwunsch, Auftrag `auftrag-datenerfassung-vollstaendig.md`):** Jeder Lauf mit Ergebnisordner schreibt je besuchtem Anker `anker/<ord>_<anchor_id>.npz` (Aufbau im Kopf von `erfassung.py`): erzeugender Master-Solve mit Dualen aller Cut-Zeilen dünn nach Cut-ID, Kapazitätsdual, reduzierten Kosten, Work und Iterationen (P7, P8); je Szenario Kopie-LP mit α, μ, ρ, λ̂, x^LP dünn, Basisstatus und `SARHSLow/Up` der Kopiegleichungen, Zertifikat, Reparatur, Residuum, Laufzeit/Work/Iterationen (P2, P3, P6, P9, P10), FEAS-LP, gewählter Cut mit Cut-ID; je MILP λ, L, U, z, c^T x, Work, Knoten, erreichte Lücke, alle Pool-Lösungen (P1) und der PROX-QP des Schritts mit η_t, Flächenzahl, Status, Laufzeit, Work (P5); E2- und all-open-Bewertungen mit Q_s(z) je gelöstem Szenario, Qualifikationszeitpunkt und eingefügten Cut-IDs (P4). Cut-ID = Zeile im Master (Einfügereihenfolge); der Master vor einem Anker besteht aus den Cuts mit ID < `master.n_cuts`. Jedes Ereignis in `iterations.jsonl` trägt `elapsed` (P11), Baumkandidaten Q_s(y) je Szenario (P12). Gelesen werden nur Attribute der ohnehin gelösten Modelle; der Lauf bleibt bitgleich (cap101 LP+SB gegen Lauf vom 01.11. geprüft, Test ohne/mit Erfassung). Pool-Lösungen gelten als zulässige Flächen; c^T x = Q_s(z) ist nur beim optimal gelösten Incumbent belegt (`or_q_belegt`). `cli datensatz <suite>` baut daraus `datensatz/<zeit>_<suite>/train|test/<instanz>.npz`: ein Beispiel je (Lagrange-Anker, Szenario) mit Eingaben E1–E30 (soweit ohne Solve ableitbar, mit Masken), Rohwerten, Labels λ^P/l^P (B2.3) und allen PROX-Schritten getrennt als Ziel-/Vergleichsdaten, dazu Anker-, Cut-, Punkt- und Bewertungstabelle sowie `manifest.json` (Schema, Split) und `uebersicht.md` (Anker, Solves, Abbruchgründe je Phase, Stichprobenprüfungen, Deckungsmatrix). Ausstehend als Nachlauf: E9, E14, E22, E23, E24 (N1–N5), N6, N7.
19. **Nachlauf N1–N6 (02.11.2026, auf Nutzerwunsch, Auftrag Abschnitt 4):** `cli nachlauf <suite>` rechnet getrennt vom Hauptlauf je Beispiel (Lagrange-Anker, Szenario) auf den gespeicherten Ankerdateien, Aufbau und Regeln im Kopf von `nachlauf.py`: N1 Kopie-LP mit Barrier ohne Crossover (E9); N2 Q_s(z) an ~25 Rundungen von y^k nach dem Rezept des Gedächtnis-Tests 7.4 (E22); N3 Q_s an der Basisrundung y ≥ 1/2 mit je einem gesetzten bzw. gelöschten Standort (E14); N4 Q_s an den Oracle-Punkten der fünf zuvor bearbeiteten Szenarien desselben Ankers (E23, sequenziell); N5 alle E2-/All-open-Kandidaten für alle Szenarien (E24); N6 PROX bis κ = 50. Q_s(z) ist der Optimalwert des Kopie-LPs am binären z. N6 setzt nur Suchen fort, die an κ = 10 endeten: κ begrenzt nur die Schleife, das PROX-Modell wird aus den gespeicherten Flächen aufgebaut und ab t = 11 nach denselben Regeln weitergeführt; λ^10 wird zur Prüfung aus den Flächen t < 10 nachgerechnet, Labels für κ = 30 sind Präfix derselben Suche. Test: Hauptlauf κ = 2 + Nachlauf bis 4 ergibt dieselben Labels wie ein Lauf mit κ = 4. Weitere Prüfungen: Q_s(z) − λ_t^T z ≥ L_t für alle Punkte und Suchschritte, Q_s(z) = c^T x an belegten Oracle-Punkten, N5 gegen die Teilbewertungen des Hauptlaufs. Kosten je Teil und Beispiel (LPs, Laufzeit, Work) für Kennzahl 3. `cli datensatz <suite> --nachlauf <ordner>` übernimmt E9, E14, E22–E24, Labels κ = 30/50 (`ziel30_*`, `ziel50_*`, `schritt50_*`) und `kosten_*`. N7 (Zeitmessung mit `--parallel 1`) bleibt ein eigener Lauf.
20. **Gurobi 10, Windows, CFL-S-Paket (18.12.2026, auf Nutzerwunsch, Paket `BDD3/CFLS`):** Der Baum-Callback wird als Funktion übergeben (`lambda model, where: cb(model, where)`), weil Gurobi 10 kein aufrufbares Objekt annimmt (Fehler −1 „Callback argument must be a function“, Gurobi 13 nimmt beides). `cli run --delta0` setzt δ₀ abweichend von [K12], der Laufname trägt dann `_delta<δ₀>`. `peak_rss_mib` misst unter Windows über `GetProcessMemoryInfo`, da `resource` fehlt. `Config.erfassung` (Standard an) schaltet die Ankerdateien aus [K18] ab, der Lauf bleibt bitgleich. Alle Tests laufen unter Gurobi 10.0.3 (`BDD3/SSLP/.venv-g10`, ohne den Versionstest `test_versionen_eingefroren`) und weiter unter Gurobi 13.

## Offene Punkte

- Erst nach den vier Smoke-Messungen: weitere Originalinstanzen, Erweiterungsprofil, `paper_root`/`paper_full` (getrennte Experimente).
- **E1 greift auf CFL-S nie:** Q_s ist in y nicht steigend, daher sind alle LP-Startmultiplikatoren λ̂ ≤ 0 (in allen vier Smoke-Läufen max λ̂ = 0). Die Bedingung λ̂ ≥ υ = 100 aus B7.2 ist so nie erfüllt. Eine Umkehr auf „stark negativ“ wäre nach dem Monotoniebeweis in B7.2 nicht gültig. Entscheidung über E1 liegt bei der Spezifikation.
- **δ₀ = 1e−3 nur an cap101 belegt** (Messreihe in `ergebnisse/*_DIAGNOSE_*`, siehe [K12]): LP-/SB-Phase treffen das Paper (cap101–104 Mittel 22,40 % / 21,11 % gegen BD 22,63 % / BDD1 21,38 %); Wurzellücke cap101 je δ₀: 1e−2 4,36 %, 1e−3 0,43 %, 2e−4 1,74 %, 4e−5 9,12 %. Gruppen 111–134 mit neuem δ₀ noch nicht gemessen; ältere Läufe in `ergebnisse/` verwenden noch 1e−2.
- Orakel für alle 16 Instanzen berechnet (31.10.2026, `daten/orakel.json`, je 3–208 s, alle `solver_optimal` mit bestandener Gegenprobe; cap101–104 stimmen auf ~1e−9 mit den Zertifikaten überein). Wurzel-LP des Gesamtmodells nur per Barrier, weil „concurrent“ bei cap112/114/124 an die Speichergrenze stieß.
