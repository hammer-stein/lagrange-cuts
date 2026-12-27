# BDD3 für SNIP – Replikation von Rahmaniani et al. (2020)

Eigenständiges, schlankes Paket `bdd3_snip` für das stochastische Netzwerk-Interdiktionsproblem (Pan & Morton 2008).
Es implementiert BDD3 nach Rahmaniani, Ahmed, Crainic, Gendreau, Rei (CIRRELT-2019-27 / Operations Research 2020)
auf den 20 Fokusinstanzen (snipno 3, Budget b ∈ {30, 50, 70, 90}, Instanzen 0–4) und vergleicht mit
Rahmaniani (Preprint Tab. 1, 3, 4; Journal Tab. 1, 4, 2) und Chen & Luedtke (2022) je Instanz.
Notation durchgehend nach Chen & Luedtke. Die BDD3-Ergebnisse des Papers sind noch nicht reproduziert.

**Audit vom 23.11.2026:** [detaillierter Quellen- und Codeabgleich](../rahmaniani-audit-20261123.md).
Der öffentliche Autorencode BCompose verwendet eine Level-Suche; Kehrwert-δ, Nullschritte und relative
Skalierung sind eigene Varianten gegenüber der gedruckten PROX-Formel. Im Audit wurden Fehler bei der Baumprüfung,
der Konfigurationsprüfung der Vergleichstabellen und dem Phasenabbruch bei aktivem E2 identifiziert.
Auf Nutzerwunsch bleibt der Code unverändert; Reparaturvorschläge stehen im Bericht. Historische Messungen bleiben unverändert.

Der CFL-S-Code in `../PROX/bdd3_cfls` bleibt unverändert. Die Verfahrensregeln (Cuts, PROX, Phasen, Zertifikate,
E2, Präfix-Varianten) folgen `../../bdd3-cfls-spezifikation.md` und den Konventionen [K2], [K3], [K5], [K8], [K14],
[K15] aus `../PROX/README.md`. Abweichungen stehen unten.

## Modell

$$\min_{x,\pi} \sum_s p_s \pi^s_{u^s}\quad\text{s.t.}\quad \sum_{a\in D} c_a x_a \le b,\;
\pi^s_{v^s}=1,\; \pi^s_i - r_a\pi^s_j \ge 0\ (a\in A\setminus D),\; \pi^s_i - q_a\pi^s_j \ge 0\ (a\in D),$$
$$\pi^s_i - r_a\pi^s_j \ge -(r_a-q_a)\,\bar\pi^s_j\,x_a\ (a\in D),\quad x\in\{0,1\}^{|D|},\ \pi\ge 0.$$

|N| = 783, |A| = 2586, |D| = 320, |S| = 456 (38 Starts × 12 Ziele), c_a = 1, snipno 3: q = 0,1 r.
Szenarien mit gleichem Ziel teilen alle Zeilen; daher je Ziel ein Kopie-LP und ein Orakel-MILP (12 + 12 Modelle,
nur die Zielfunktion π_u wechselt, Warmstart). π ∈ [0, 1] als Schranke (gültig, macht das duale Zertifikat endlich).

## Aufbau

```
SNIP/
├── bdd3_snip/
│   ├── daten.py        Laden, Invarianten, π̄ (Datei oder Dijkstra), synthetische Testinstanzen, Manifestprüfung
│   ├── toleranzen.py   skalenfreie Fassung von B6.5
│   ├── modell.py       Kopie-LP, Orakel, Master, duale Zertifikate, Cut
│   ├── suche.py        SB-Start + PROX-Suche (Paper §4.1)
│   ├── algorithmus.py  Phasen LP → SB → LAGRANGE, E2-Pool, Branch-and-Cut
│   ├── referenz.py     Rahmaniani Tab. 1/3/4, Chen & Luedtke je Instanz
│   └── cli.py
├── daten/
│   ├── bodur_original/ SNIP.zip aus dem Bodur-Archiv + entpackte Dateien + Datenbeschreibung
│   ├── chen_luedtke/   Daten, Code und Ergebnisdateien der 20 Instanzen aus rchen234/SIP_LAG (Commit f68d740, ohne Lizenz: nur lokal)
│   └── manifest.json   SHA-256 aller Dateien
├── repro_cl/           C&L-Originalcode auf SNIP ausführen (Gurobi 10) und je Instanz mit ihren Dateien vergleichen (18.12.)
├── tests/test_snip.py  Formulierung = Dijkstra, Gültigkeit aller Cuts per Enumeration, Schranken, Daten
└── ergebnisse/         ein Ordner je Lauf bzw. Suite (iterationen.jsonl, zusammenfassung.json, tabelle.md)
```

## Bedienung

Umgebung: `../PROX/.venv-bdd3` (gurobipy 13, NumPy, pytest).

```bash
cd BDD3/SNIP
../PROX/.venv-bdd3/bin/python -m pytest -q
../PROX/.venv-bdd3/bin/python -m bdd3_snip.cli daten
../PROX/.venv-bdd3/bin/python -m bdd3_snip.cli lauf 0 50                       # BDD3, 1 h Wurzel, Paper-δ
../PROX/.venv-bdd3/bin/python -m bdd3_snip.cli suite --parallel 4              # alle 20 Instanzen
../PROX/.venv-bdd3/bin/python -m bdd3_snip.cli suite --parallel 4 --baum 36000 # Tab. 4: 10 h, Wurzel höchstens 5 h
../PROX/.venv-bdd3/bin/python -m bdd3_snip.cli tabelle ergebnisse/<suite>
```

Schalter: `--delta0`, `--kappa`, `--variante BD|BDD1|BDD3`, `--mip-gap` (innerer MIP-Gap, Standard 0,005 = Paper ε),
`--ohne-e2`, `--psi datei|berechnet`, `--zeit` (Wurzel, Standard 3600 bzw. 18000 mit `--baum`), `--baum` (Gesamtzeit).

### Replikation Chen & Luedtke (RLS) mit ihrem Originalcode (`repro_cl/`, seit 18.12.2026)

Plan, Konfiguration, Zielwerte und Regel: `../../today/plan-snip-replikation.md`. Umgebung `../SSLP/.venv-g10`
(Gurobi 10.0.3), 1 Thread je Lauf, Code unverändert, π̄ aus der Datei wie bei C&L.

```bash
cd BDD3/SNIP
../SSLP/.venv-g10/bin/python repro_cl/vergleich.py --paper                 # Tab. 1/4/5 aus den C&L-Dateien (trifft exakt)
../SSLP/.venv-g10/bin/python repro_cl/lauf.py --liste
../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe r0 --parallel 3      # Rauchtest, ≈ 16 min
../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe r1 --parallel 4      # je Budget instance0, ≈ 2–3 h
../SSLP/.venv-g10/bin/python repro_cl/vergleich.py ergebnisse/<suite>      # Vergleich und Regel (a)–(c)
```

Verfahren: `bbc` (Tab. 4), `bbc5` (Tab. 4 und 5), `lbc` (Tab. 4 und 5), `rstrmip20` (Tab. 1), `rstrmip`, `strbenders`.
Stufen: `r0` (3), `r1` (12), `r2` (60), `tab5` (20); `--fortsetzen <suite>` rechnet nur Aufträge ohne `status ok`
neu. Gesamtpaket für die WS08: `AUFTRAG_CL_REPLIKATION.md`.

**[C1] Fehler im veröffentlichten C&L-Code:** `SNIPinst.SolveBendersSub` hängt an `self.BendersCuts` an, das nirgends
angelegt (AttributeError in `BuildPrimal`) und nirgends gelesen wird. `repro_cl/auftrag.py` legt es nach `readData`
leer an, verhaltensneutral; die C&L-Dateien bleiben unverändert. Der Läufer nimmt den vollständigen C&L-Codeordner
unter `../SSLP/daten/chen_luedtke` (`runTest.py` importiert auch die SSLP-Module).

## Festlegungen [S]

1. **[S1] Daten:** Bodur-Archiv (`STOCHIPCUTS_Instances.zip`, SHA-256 `122c06d8…`), unverändert. Die C&L-Daten sind
   identisch (geprüft).
2. **[S2] π̄ aus `psi.txt` (Standard `--psi datei`):** Die Datei gehört nur zu Instanz 0; für 1–4 ist π̄ an ~33–44 %
   der Köpfe von D-Kanten zu klein (bis 0,37). Damit ist das Modell für 1–4 nicht das physikalische SNIP, sondern
   das C&L-Dateibenchmarkmodell. C&L nutzt dieselbe Datei. Die ähnlichen Benders-LP-Gruppenlücken sind ein Indiz,
   aber kein Beweis für Rahmanianis exakte Datenkonvention. Cuts und Schranken gelten für das jeweils geladene Modell.
   `--psi berechnet` liefert das korrekte SNIP (π̄ per Dijkstra je Instanz).
3. **[S3] Skalenfreie Toleranzen** (`toleranzen.py`): globale Gap (UB−LB)/UB, innere Anhebung γ relativ zu |ℓ|,
   Separation 1e-9 + 1e-6·max(|a|, |b|). Grund: SNIP-Werte ≈ 0,2 statt 10^5–10^6 bei CFL-S.
4. **[S4] Referenzoptimum z\*:** `ObjVal` aus C&L `BendersBnC.txt` (B&C, Toleranz 1e-4). Wurzel-Gap wie bei
   Rahmaniani: 100·(z\* − LB)/z\*.
5. **[S5] Ein Thread je Lauf**, Prozesse parallel (Zeiten unter Last sind keine sauberen Messwerte).
6. **[S6] E2 und E3 an wie im Paper** (§5.2: alle Orakel mit 0,5 % Gap, Pool τ = 3); E1 entfällt (Paper §5.1: wegen des
   Budgets nicht anwendbar). Geändert am 18.11. nach Paperabgleich; vorher E3 aus wie „PROX pur“ bei CFL-S.
   Cuts bleiben gültig, weil L = ObjBound (stärker als Prop. 4: U − ε).
7. **[S7] δ:** siehe Abschnitt „δ-Entscheidung“.
8. **[S8] UB-Bewertung je Ziel in einem LP** (`loese_gruppe`): min Σ π_{u^s} über alle Szenarien eines Ziels liefert
   dieselben Q_s wie 456 Einzel-LPs (kleinstes Element der zulässigen Menge; Test und Abgleich auf Instanz 0 und 2:
   Abweichung 0), 23-mal schneller. Einzel-LPs nur noch, wenn ein Kandidat die UB verbessert (klassische Cuts, Paper §4.4).
   Ergebnisgleich, nur schneller; der Pool hört zudem am Zeitlimit auf.
9. **[S9] Standardwirt (a) für Netz und Vergleiche (Nutzerentscheid 24.11.2026):** skalenfreies δ,
   `--delta-skala relativ --delta0 600`, d. h. δ_t,s = 600 / (Q_s^LP(x^k)·(t+1)), sonst BDD3 wie im Paper (E3, E2,
   κ = 10, γ = 0,1 %), kein Bundle, kein Warmstart. Begründung: δ hat die Einheit 1/Kosten; 600 ist der CFL-S-Wert
   [K12] (1e-3 · Q_s ≈ 6e5), einheitenrichtig übertragen, also auf beiden Klassen derselbe Wirt. Der wörtliche Paperwert
   (δ·Q_s ≈ 1e-3) hebt auf SNIP nicht an (Befunde 21.–23.11. unten). Bundle (`--bundle`), Warmstart (`--start vorige`)
   und alle Cuts sind Varianten wie bei CFL-S. Die CLI-Voreinstellung bleibt der wörtliche Paperwert.
10. **[S10] Phasenende ohne neue Cuts (Nutzerentscheid 24.11.2026): alte Regel [K5].** Die Phase endet sofort,
   wenn eine Iteration weder einen verletzten Cut noch einen Pool-Cut bringt. Das ist eine Abkürzung gegenüber der
   Paperregel „3 Iterationen ohne LB-Verbesserung“ (Audit 035, Befund S14), für die Gültigkeit unerheblich, spart aber
   viel Rechenzeit. S14 bleibt als Schalter `--e2-weiter` für später. instance0_50, Wirt (a): alt 22,82 % nach 769 s,
   S14 21,95 % nach 3600 s. Die Läufe vom 23.11. „neuer Code“ und alle Warmstart-Läufe dieses Tages liefen mit S14.

## Netzanbindung und Proof of Concept (24.11.2026)

`bdd3_snip/netz.py`: Erfassung der Beispiele im Lauf (`--erfassen` → `beispiele.npz` im Format von
`bdd3_cfls.beispiele`), Merkmale (F plus die aus CFL-S P1.3 eingefrorenen Spalten `Q:kosten2_min`,
`M:master_steigung`, `H:vorige_cut`; auf SNIP ist `Q:kosten2_min` konstant 0), Netzstart (`--komitee m0 m1 m2`:
λ^1 = Mittel der drei Vorhersagen, wie Warmstart als erster Suchschritt), MILP-Orakel und fester Master für das
Nachtraining (Ziel c). NBDD2 Fassung D (project_nbdd, Stufe D/G): `--variante NB2` = LP → Netz-Runden (Suche mit
κ = 1 und Netzstart) bis `--netz-wechsel` Sekunden ab Laufbeginn (Ende nach der Runde) oder Stagnation → Lagrange
mit Netzstart und PROX. Weitere Schalter: `--start vorige`, `--gurobi-seed`, `--max-iterationen`.

Treiber `BDD3/Netz/pipeline/netzpipe/snip_poc.py` (Netz-Umgebung): Stufen `daten` (PROX pur mit Erfassung auf
Instanzen 0–2, Reserve Instanz 3 als Benchmark), `netze` (3 Komitee-Mitglieder, Mitglied j validiert Instanz j,
Ziel c, Seeds 101–103), `test` (Instanz 4: je Instanz 6 Arme {PROX pur, Warmstart} × {Wirt, Wirt + Netz, NBDD2-D}),
`auswertung` (Lücken 600/1200/1800 s und am Limit, v, Paarvergleiche, Benchmark gegen Rahmaniani). Vor dem Start
schreibt er `protokoll.json` (Arme, Netze, Zeitlimit, Seeds, Maße). Tests: `tests/test_netz.py` (Erfassung,
Netzstart mit Null- und Zufallsnetz, NB2-Wechsel, Gültigkeit aller Cuts per Enumeration, Orakel).

## Paperabgleich (18.11.2026)

| Paper (CIRRELT-2019-27) | Umsetzung |
|---|---|
| Phasen LP → SB → Lagrange, Phasenwechsel nach 3 Iterationen ohne Wurzelverbesserung (§4.1, §5.2) | `stagnation=3`; zusätzlich Phasenende, wenn kein Cut verletzt ist ([K5], Master unverändert) |
| PROX (4.1)–(4.2): max η − δ/2‖λ − λ^{t−1}‖², Flächen aller bisherigen Orakelpunkte, SB-Punkt eingeschlossen | `suche.py`, Zentrum = Vorschritt |
| δ = 10⁻²/(t+1), κ = 10, γ = 10⁻¹ % | `delta0=1e-2`, t = innerer PROX-Zähler (Paper sagt nur „iteration counter“), `kappa=10`, `gamma=1e-3` |
| Abbruch, wenn der Cut nicht um γ % gegenüber dem Vorschritt steigt | `abbruch="anhebung"` |
| ε = 0,5 % in allen Methoden (§5.2) | `mip_gap=0.005` (seit 18.11. Standard) |
| Variablenfixierung nicht für SNI (§5.1) | entfällt |
| Pool, τ = 3, nur bessere Lösungen erzeugen klassische Cuts (§4.4) | E2 |
| Ziel-Gap 1 %, 1 h Wurzel (Tab. 1), 10 h mit höchstens 5 h Wurzel (Tab. 4), ein Thread | `ziel_gap=0.01`, `--zeit`, `--baum`, `Threads=1` |
| Cuts nur an der Wurzel und an Inkumbenten (B&C) | `baum()`: klassische Cuts bei MIPSOL |
| Multi-Cut je Szenario, Unterproblem ohne p_s | wie Paper-Formulierung (B.8) mit p_s im Master; das Paper sagt nicht, ob p_s im Unterproblem steht (würde δ wirksam um 1/456 verkleinern) |

Nicht vom Paper festgelegt und daher wie bei CFL-S gewählt: Wahl des stärksten Cuts am Anker unter klassischem, SB- und
allen Lagrange-Cuts; Start-UB bei x = 0; duale Zertifikate für LB und Cuts; Toleranzen [S3].
Abweichung zur Hardware: CPLEX 12.7 auf Xeon E7-8837 2,67 GHz, wir Gurobi 13; Zeiten sind nur grob vergleichbar.

## δ-Festlegung [S7] (18.11.2026, Nutzerregel)

**Parameter je Methode und Problem aus der Quelle, die genau diese Methode auf genau diesem Problem gerechnet hat.**
BDD3 auf SNIP: Rahmaniani, also **δ_t = 1e-2/(t+1)** (Standard in `Konfig` und CLI). Für die C&L-Verfahren auf SNIP
gelten später die C&L-Werte (z. B. α = 0,1, δ = 50 %, K). Anpassungen je Methode und Problem sind ausdrücklich erlaubt.

Eine zwischenzeitliche eigene Wahl δ₀ = 1e3 (Regel [K12]) wurde verworfen. Die δ-Reihe unten bleibt als Sensitivitätsbeleg.

Pilot auf `instance0_50` (z\* = 0,18244, 1 h Wurzel, core+E2, bis zu 7 Läufe gleichzeitig, Zeiten daher unter Last),
Ordner `ergebnisse/20261118-114304_pilot_delta_instance0_50/`:

| δ₀ | BDD3-Wurzel-Gap | verletzte Lagrange-Cuts je Iteration |
|---|---|---|
| 1e-2 (Paper), 1, 100 (C&L) | 26,86 % (= BD) | 0 |
| **1e3** | **22,85 %** | 37, 67, 31, 22, 42 (Zeitlimit) |
| 1e4 | 23,76 % | 39, 70, 57, 21, 11, 6, 0 |
| 1e5 / 1e6 | 26,73 / 26,86 % | wenige |
| 1e4 mit `--abbruch kappa` | 23,31 % | 228, 246 (nur 2 Iterationen) |
| 1e-2 mit `--abbruch kappa` | 26,86 % | 0 |

Zum Vergleich: Rahmaniani Mittel 3-50 19,20 %; C&L-Nachbau (δ₀ = 100) auf dieser Instanz 20,09 %.

Einordnung:
1. δ hat die Einheit 1/Kosten; skalenfrei ist δ·Q_s. CFL-S-Wirt: 1e-3 · ~10^5 ≈ 10²; SNIP mit Paper-δ: 1e-2 · ~0,2 ≈ 10⁻³.
2. Mechanismus (Diagnose am LP-Anker, 112 gebrochene Koordinaten): Der erste PROX-Schritt λ¹ = λ̂ + (x^k − z⁰)/δ₁
   bewegt alle Koordinaten mit x^k ≠ z⁰, auch Sensorkanten, die für das Szenario keine Rolle spielen. Mit δ₀ = 1e-2
   sinkt der Cut am Anker um das 10⁴–10⁵-Fache, mit 100 um 60–1200 %; die Suche stoppt dann nach B5.4 sofort.

## Befunde für den Vergleich

- **LP-Phase repliziert exakt:** unsere Benders-LP-Schranke für `instance0_50` = 0,1334277670 = C&L. Die
  C&L-LP-Lücken je Budget (22,47 / 27,54 / 28,91 / 33,08 %) treffen Rahmanianis BD-Spalte (22,47 / 27,53 / 28,88 / 33,13 %).
- **SB (BDD1) hebt nicht an**, wie bei Rahmaniani (BDD1 = BD).
- **E2 bewertet viele Kandidaten:** 400–700 je Lauf, weil gleiche z-Vektoren in vielen Szenarien vorkommen und τ = 3
  schnell erreichen. Vor [S8] kostete das ~2 s je Kandidat (15–35 % der Wurzelzeit), jetzt ~0,05 s.
- **Kurztest nach dem Paperabgleich** (`instance0_50`, 150 s, E3 an, ein Kern): LP-Phase 19 s (17 Iterationen,
  LB = 0,1334277670 wie zuvor), SB hebt nicht an, erste Lagrange-Iteration: alle 316 Suchen enden nach einem
  PROX-Schritt mit „keine Anhebung“, wie im Pilot ohne E3.

## NLrb-Gesamtpaket auf der WS08

Der [WS08-Auftrag](AUFTRAG_WS08.md) enthält S0–S2 (Replikation und [K4]). S3, S4 und der Hauptlauf laufen seit
25.12.2026 über Paket C (nächster Abschnitt).

## Paket C (25.12.2026): Potenzialprobe + Training → S3 → S4 → Hauptlauf, durchlaufend

**Zweigeteilt ab 26.12.2026 (Nutzerentscheid; seit 27.12.: Probe 6 Instanzen mit Laufzeit-Hebeln, Lerndaten nach der Probe angehalten, siehe `BDD3/AUFTRAG_TEIL1_ALLE.md`):** `teil1` = Lerndatenaufnahme (bis zum Packen, leere Lernpfade mit
`leer.json` vermerkt) parallel zur Potenzialprobe auf 12 Instanzen, ausgewertet mit Paper-Regel und Orakel-Wechsel →
`teil1.json`, Halt. `teil2` (nur auf Wort des Nutzers) = Netztraining, S3 → S4 → Hauptlauf. `gesamt` entfällt.
Zeitgrenze seit 26.12. 21 600 s je Auftrag (3 × C&L, Nachbau ≈ 3× langsamer), Lernpfade 10 800 s; Probe = g201–g204 + `probe` g205–g212.

Auftrag `AUFTRAG_PAKET_C.md`, Pipeline `snip_wirt/paket_c.py` auf dem gemeinsamen Treiber
`../SSLP/netz_sslp/paket_c.py` (wie FMCND: Arme, Stände, B&C aus dem Cut-Protokoll mit LP-Prüfung, Orakel-Wechsel
vorbereitet, Potenzialprobe mit Tor vor dem Netztraining, Rückfall mit Varianten). Ersetzt den alten Entwurf
`snip_wirt/paket.py` und `snip_wirt/training.py` (entfernt): Dieser rechnete den Orakel-Wechsel im Hauptlauf, ließ
NLrb ohne K, δ, α von RLS\* laufen, verlangte jede Saat mit Faktor ≤ 0,95 und führte die Prüfmenge des Trainings
ohne Budget im Namen (`g109` statt `g109_50`; die Kette hätte sie nicht gefunden).

- **RLS\* = LBC** (K = 10, δ = 0,5, α = 0,1, Frühabbruch, MIPGap 1e-4), NLrb und Lernpfade mit denselben K, δ, α.
- **Mengen:** L = g101–g112 (Prüfmenge g109–g112), E = g201–g204 (Probe = E, S3 mit ≥ 3/4 und Faktor ≤ 0,90),
  P = 20 Fokusinstanzen, T = g301–g308; 7200 s je Auftrag wie C&L.
- **Merkmale:** `merkmale.lp_bei` las y und Schlupfe des Rekurs-LP, nachdem `RekursLP.loesen` das Modell
  zurückgesetzt hatte (Gurobi verwirft dann die Lösung: `AttributeError` beim ersten Lernpfad). `loesen(werte=True)`
  legt beide jetzt vor dem Zurücksetzen ab; der Wirt ruft ohne `werte`, seine Bahn bleibt bitgleich.
- **Laufzeit des Nachbaus ([K4]):** etwa 3× langsamer als das Original. Profil (`instance0_50`, 240 s): 87 % in den
  Lagrange-MILPs je Szenario im Gurobi-Löser, Modell wie im Original. Das Original rechnet in der Gurobi-Standard-
  umgebung (alle Kerne), der Nachbau mit einem Thread; auf dem Mac (8 Kerne) ohne Unterschied, auf der WS08 offen.
  Der Vergleich in Paket C ist Wirt gegen Wirt + Netz, beide Arme mit einem Thread.
- **Rauchtest** (`SNIP_RAUCH=1`, Mac): Rauchinstanzen `k11_4` … `k16_4` aus `generator.klein` mit 40 Knoten, 130 von
  160 Kanten mit Sensor, 30 Szenarien (die Standardgröße von `klein` hat keine LP-Lücke, die Lernpfade lieferten dort
  keine Daten).
