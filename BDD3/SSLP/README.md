# SSLP – Reproduktion von Chen & Luedtke (2022)

Reproduktion der SSLP-Ergebnisse aus Chen & Luedtke, *On Generating Lagrangian Cuts for Two-Stage Stochastic Integer
Programs* (arXiv:2106.04023 v2; INFORMS J. Comput. 2022) mit **ihrem Originalcode** auf **ihren 24 Instanzen**.
Vorbereitet am 18.11.2026, gehört zu P6.A2/P6.B2 (`../Netz/MD/ablaufplan-paper.md`). Notation nach C&L.

Ziel: prüfen, ob ihre Zahlen mit heutiger Software auf diesem Rechner herauskommen, und eine Referenz je Instanz
für spätere eigene Wirte (BDD3 auf SSLP, C&L-Nachbau) gewinnen. Ein eigener Nachbau ist das nicht.

## Inhalt

```
SSLP/
├── daten/
│   ├── chen_luedtke/            rchen234/SIP_LAG, Commit f68d740 (ohne Lizenz: nur lokal, nicht weitergeben)
│   │   ├── master.py, sslpMaster.py, runTest.py, snipMaster.py, sslpvMaster.py   unverändert
│   │   ├── Instances/sslp/      24 Paperinstanzen + 4 ungenutzte ohne k
│   │   └── Results_in_the_paper/  alle SSLP-Ergebnisdateien (576, ohne SSLPV)
│   └── manifest.json            SHA-256 aller Dateien
├── repro/
│   ├── verfahren.py             Verfahren → Aufruf von runTest.RunSslp, Instanzliste
│   ├── auftrag.py               ein Auftrag im eigenen Arbeitsordner
│   ├── lauf.py                  Suiten anlegen und (parallel) ausführen
│   └── vergleich.py             eigene Läufe gegen C&L-Dateien, Tab. 1 und Tab. 2
├── sslp_wirte/                  eigene Wirte (gemeinsamer Kern, Nachbau C&L, später BDD3), siehe unten
├── tests/, pytest.ini           Tests der eigenen Wirte
└── ergebnisse/<zeit>_<label>/   meta.json, je Auftrag <instanz>__<verfahren>/ (Results/ bzw. ergebnis.*, stdout.log)
```

## Bedienung

Umgebung: `../PROX/.venv-bdd3` (Python 3.12, gurobipy 13.0.1).

```bash
cd BDD3/SSLP
../PROX/.venv-bdd3/bin/python repro/lauf.py --liste
../PROX/.venv-bdd3/bin/python repro/lauf.py --verfahren kern --instanzen alle --parallel 4 --label kern
../PROX/.venv-bdd3/bin/python repro/vergleich.py ergebnisse/<suite>
../PROX/.venv-bdd3/bin/python repro/vergleich.py --paper        # Tab. 1/2 allein aus den C&L-Dateien
```

Schalter von `lauf.py`: `--zeit` (s), `--delta`, `--K`, `--threads` (Standard 1), `--parallel`, `--label`.

## Verfahren (Kurzname → C&L)

| Kurzname | C&L | Aufruf `RunSslp` | Zeit | Paper |
|---|---|---|---|---|
| `rstrmip20` | RstrMIP, δ = 0,5, K = 20 | method 4, mip, newn | 3600 s | **Tab. 1** |
| `lbc` | LBC: RstrMIP (K = 10) mit Frühabbruch, dann B&C | method 4, ifBnC, earlyTmn | 7200 s gesamt | **Tab. 2** |
| `bbc` | BBC: Benders + Integer-L-Shaped im B&C | method 1, ifBnC | 7200 s gesamt | **Tab. 2**, LP-Schranke für Tab. 1 |
| `rstrmip`, `rstr1`, `rstr2`, `exact`, `strbenders`, `benders` | Abb. 1–6 | siehe `verfahren.py` | 3600 s | Abbildungen |

`kern` = `rstrmip20`, `lbc`, `bbc`. Parameter wie in den Kopfzeilen der C&L-Dateien (α = 1, Level-Methode für die
Benders-Phase, tol 1e-6 bzw. 1e-4). **BDD ist nicht reproduzierbar:** `sslpMaster.py` hat keine BDD-Methode, nur die
Ergebnisdateien liegen vor.

## Festlegungen [R]

1. **[R1] Originalcode unverändert**, nur aus einem eigenen Arbeitsordner je Auftrag aufgerufen (der Code liest
   `Instances/sslp/` und hängt an `Results/` an). Daten wie bei C&L als float32 eingelesen.
2. **[R2] Software:** Python 3.12.2 und Gurobi 13.0.1 statt Python 3.6.5 und Gurobi 8.1.1. Andere Lösungspfade sind
   zu erwarten (Level-Iterationen, Lösungspool, MIP-Bäume); Schranken sollten am Ende nahe beieinander liegen.
3. **[R3] Rechner und Threads:** Apple M1 (4 Leistungs- und 4 Effizienzkerne, 8 GB) statt Intel i7-7660U (2 Kerne,
   16 GB). C&L setzen keine Threads (Gurobi-Standard). Hier `Threads 1` je Lauf über `gurobi.env` im Arbeitsordner
   (wirkt, im Log geprüft), wie [S5] bei SNIP. Höchstens 4 Läufe parallel, damit alle auf Leistungskernen laufen.
   Zeiten sind Wandzeiten (`time.time()` im C&L-Code) und unter Parallellast nur eingeschränkt vergleichbar.
4. **[R4] Referenzoptimum z\*:** `ObjVal` aus der C&L-Datei `<instanz>_BnC.txt` (LBC, alle 24 gelöst).
5. **[R5] Lücken wie in den C&L-Tabellen:** Tab. 1: 100·(z\* − LB)/|z\*|, LP-Schranke = letzte Wurzelzeile von BBC,
   Endschranke = letzte Zeile von RstrMIP K = 20. Tab. 2: Endlücke 100·(UB − LB)/|UB| mit UB = ObjVal, LB = ObjBnd.
   Der Text von C&L nennt max{|UB|, |LB|}; ihre Tabelle entsteht aber nur mit |UB| (geprüft, s. u.).

## Prüfung der Auswertung an den C&L-Dateien (18.11.2026)

`vergleich.py --paper` rechnet die Tabellen allein aus ihren Ergebnisdateien nach:

| Größe | aus den Dateien | Paper |
|---|---|---|
| Tab. 1 LP-Lücke min / max / Ø | 32,9 / **58,6** / **45,1** % | 32,9 / 58,0 / 44,4 % |
| Tab. 1 nach RstrMIP min / max / Ø | 0,0 / 3,6 / 0,7 % | 0,0 / 3,6 / 0,7 % |
| Tab. 2 LBC \|S\| = 50 / 200: gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 12, 1496, 25, 775 / 12, 4348, 163, 1411 | gleich |
| Tab. 2 BBC \|S\| = 50 / 200: gelöst, Ø Endlücke, Ø Knoten | 0, 18,1, 13808 / 0, 27,0, 3954 | gleich |

Offen: Die LP-Lücke in Tab. 1 ist aus den Dateien nicht genau zu treffen (max 58,6 statt 58,0, Ø 45,1 statt 44,4).
Die Benders-Phase endet bei Toleranz 1e-4, die LP-Schranke ist also konvergiert; die Ursache liegt vermutlich in
einer anderen Quelle der LP-Schranke für die Tabelle. Für die Reproduktion zählt der Vergleich je Instanz.

## Rauchtests (18.11.2026)

- `20261118-145344_rauchtest` (sslp1_50_40_50, 120 s, `rstrmip` und `bbc`): beide laufen durch. **LP-Schranke
  −454,8584 gegen C&L −454,8530** (relativ 1,2e-5; 40 statt 18 Level-Iterationen). RstrMIP nach 120 s 19,6 % Lücke;
  C&L lagen zum selben Zeitpunkt bei 27,3 % (dieser Rechner ist schneller).
- `20261118-145605_rauchtest_speicher` (sslp1_20_100_200, 90 s): höchster Speicher 459 MB je Lauf. Mit 4 parallelen
  Läufen reicht der Speicher auch bei wachsendem Master.

## Eigene Wirte `sslp_wirte/` (seit 23.11.2026)

Für den Proof of Concept (P6.A2/P6.B2, Aufteilung 8/4 im Ablaufplan) bauen wir beide Wirte selbst, auf einem
gemeinsamen Kern. Grund: Der C&L-Code hat keine Lizenz, ein Netz darin ließe sich nicht veröffentlichen; und mit
gleichem Kern unterscheiden sich die Wirte nur im Verfahren.

| Modul | Inhalt |
|---|---|
| `daten.py` | Laden im C&L-Format (float32 wie C&L), `erzeugen` nach ihrem Schema (u = 1,5·Σd/m) |
| `modell.py` | je Szenario Lagrange-Unterproblem (MILP, Warmstart), Rekurs-MILP (exaktes Q_s), Rekurs-LP (Benders-Cut); Master-LP mit Level-Projektion |
| `benders.py` | Zustand, Startrunde, Benders-LP-Phase mit Level-Methode (wie `addBenders(level)`) |
| `cl.py` | Wirt C&L: Rstr1, Rstr2, RstrMIP (Nachbau von `IterRstrLag`), Haken `zusatzrichtung` und `beobachter` für das Netz |
| `cli.py` | Suiten: `python -m sslp_wirte.cli cl --instanzen … --zeit … --parallel … --label …` |
| `auswertung.py` | Suite gegen eine C&L-Datei: Lücke zu z* bei 600/1800/3600 s und am Ende, Zeit bis 1 % (`python -m sslp_wirte.auswertung ergebnisse/<suite>`) |
| `tests/test_kern.py` | Laden aller 24, Benders-LP-Schranke gegen erweiterte LP, **jede Masterzeile gültig** an allen binären x (Aufzählung), Wurzelschranke unter dem Optimum |

Festlegungen [K]:

1. **[K1] Daten** wie C&L als float32 gelesen und als float64 an Gurobi übergeben; u als Python-float.
2. **[K2] Eigenheiten des Originals beibehalten:** In der Level-Phase wird θ aus dem LP-Optimum mit Q_s^LP am
   projizierten Punkt verglichen; Summen der Reihe nach wie im Original (np.dot rundet anders, und Abweichungen
   von 1e-13 wachsen im Level-Pfad sichtbar an); Schrankenliste für earlyTmn mit den doppelten Einträgen je Runde;
   Variablen- und Zeilenreihenfolge aller Modelle wie im Original.
3. **[K3] Gleitkomma:** Unter NumPy ≥ 2 (NEP 50) rechnet der Originalcode die Level-UB, das Niveau, die
   Zielkoeffizienten −π0·q, π0·q0 und den Rekursteil yobj in **float32** (weil c, p, q float32 sind und
   Python-floats sich anpassen). C&L haben unter NumPy 1 gerechnet, also in float64. Der Nachbau rechnet
   standardmäßig float64 (= Original unter NumPy 1); `--f32` bildet das Original unter NumPy 2 nach und dient nur
   der Prüfung. Folge für `repro/`: Der Originalcode in `../PROX/.venv-bdd3` (NumPy 2.5.4) ist **nicht** genau
   das Programm, mit dem C&L gerechnet haben.
4. **[K4] Prüfung des Nachbaus:** Im f32-Modus muss der Nachbau das Original auf diesem Rechner bitgenau treffen
   (gleiche Schranken je Runde, gleiche Zahl von Cuts und Unterproblemen), bis das Zeitlimit die Läufe trennt.
   Damit ist der Code gleichwertig; der Unterschied zum Produktivmodus ist allein [K3].

Prüfung (23.11.2026):

- Benders-LP-Phase `sslp1_50_40_50`: f32-Modus bitgenau wie Original (LB −454,8583863398982, 40 Iterationen,
  1613 Cuts); float64 weicht ab Iteration 13 ab und endet bei −454,8491 (innerhalb tol = 1e-4).
- RstrMIP K = 10, `sslp1_50_40_50`, 120 s: Runden 1–4 bitgenau (LB, Cuts, Unterprobleme); danach trennt das
  Zeitlimit (Original in Runde 5 bei 120 s, Nachbau bei 73 s, etwa 1,6-mal schneller).
- RstrMIP K = 10, `sslp1_20_100_200`, 300 s (`20261123-085958_prf_orig_rstrmip` gegen
  `20261123-085959_prf_nachbau_rstrmip`): Runden 1–3 bitgenau (LB −1166,767986053476 / −1048,886286000467 /
  −991,3708468822313, Cuts 3604/3919/4192, Unterprobleme 833/2191/3418); Runde 4 trennt das Zeitlimit.
  Nachbau 15–16 % schneller.
- Rstr1 (K = 10, Normierung auf π), `sslp1_50_40_50`, 120 s: Runden 1–4 bitgenau; Runde 5 trennt das Zeitlimit.
  Nachbau etwa 25 % schneller.
- Damit sind alle drei Zweige geprüft (Basis per MIP, letzte K, beide Normierungen nur über Rstr1/RstrMIP; Rstr2
  ist die Kombination der geprüften Teile).

### Erste Baseline C&L (23.11.2026)

Suite `ergebnisse/20261123-093019_cl_basis_200`: RstrMIP K = 10, δ = 0,5, float64, 1 Thread, 3600 s, die 12
Grundinstanzen mit |S| = 200, 4 parallel, Rechner sonst frei. Vergleich mit C&L
`<instanz>_IterRstrLag_0.5_10_True_1.0_0.01_True.txt` in `auswertung.md` derselben Suite.

| | eigen | C&L |
|---|---|---|
| 1 % erreicht | 7/12 | 8/12 |
| verschobenes geom. Mittel Zeit bis 1 % (nicht erreicht = 3600 s) | 2714 s | 2767 s |
| mittlere Lücke am Ende | 2,59 % | 0,90 % |
| vorne nach 600 s | 10/12 | 2/12 |

Gleichauf oder besser auf 20_100 und den sslp3-Instanzen, klar schlechter auf sslp2_50_40 (11,1 % gegen 0,8 %),
sslp1_50_40 (5,6 % gegen 1,5 %) und sslp2_40_50 (6,7 % gegen 3,1 %).

Ursache: Das Auswahl-MIP der RstrMIP-Basis (`_basis_mip`, C&L `scenmaxhat`) wird in späten Runden langsam. Bei
sslp2_50_40 braucht es in Runde 9 zusammen 1647 s, bei C&L über den ganzen Lauf 49 s. Ein Diagnoselauf (bis
Runde 8) hat 29 Einzel-MIPs mit 5 bis 231 s gespeichert, jedes mit nur etwa 45 Binärvariablen und 600 Zeilen.
Befund an den drei langsamsten:

- Die Matrix reicht von 1 bis 7e5, weil die Benders-Steigungen unskaliert eingehen. Gurobi 13 meldet „optimal“,
  aber andere Einstellungen finden bis zu 0,7 % bessere Werte, obwohl die Optimalitätstoleranz bei 1e-4 liegt. Das
  Modell ist numerisch schlecht konditioniert.
- Mit Zeitlimit liegt der beste gefundene Wert nach 10 s 2 bis 9 % unter dem Optimum, nach 1 s 3 bis 25 %.
- 4 Threads machen das MIP 2- bis 5-mal schneller. MIPFocus 2, Presolve 0 und NumericFocus 2 helfen nicht.
- Der Originalcode setzt für dieses MIP kein Zeitlimit; für das QP in der Variante poolplus setzt er 10 s.
  Unter Gurobi 8.1.1 trat das Problem offenbar nicht auf.

Dazu kommt auf 50_40 ein etwas schwächerer Anstieg je Runde (sslp2_50_40 nach Runde 5: −348 gegen −325). Ursache
sind andere LP- und MILP-Lösungen unter Gurobi 13 (schon nach Runde 1: 3549 gegen 2834 Cuts bei sslp1_20_100_200);
der Code selbst ist bitgenau geprüft (siehe oben).

## Laufplan und Aufwand

| Stufe | Inhalt | Rechenzeit (1 Thread) | Wandzeit bei 4 parallel |
|---|---|---|---|
| 1 | `kern` auf allen 24: Tab. 1 und Tab. 2 | rstrmip20 24 h + lbc ≈ 19 h (C&L-Mittel) + bbc 48 h ≈ 91 h | ≈ 23 h |
| 1a (Pilot) | `kern` auf den 6 Instanzen mit (m, n) = (50, 40) | ≈ 22 h | ≈ 6 h |
| 2 (optional) | Abbildungen: `exact` (δ ∈ {0,001; 0,05; 0,5; 1}), `rstr1`/`rstr2`/`rstrmip` (K ∈ {3, 5, 10, 20}), `strbenders` | je Variante 24 h | je Variante 6 h |

Vergleichsmaßstab je Instanz: Lücke am Ende und zur gleichen Zeit, bei B&C gelöst ja/nein, Zeit, Knoten
(`vergleich.md`). Erwartung: LBC löst alle 24, BBC keine; RstrMIP K = 20 schließt im Mittel ≈ 99 % der Lücke.
