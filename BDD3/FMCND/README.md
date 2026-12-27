# FMCND (Replikation BDD3, Rahmaniani et al. OR 2020)

Plan: `today/plan-fmcnd-replikation.md`. Umgebung: `../PROX/.venv-bdd3` (Gurobi 13).

- `daten/bcompose/`: R-Instanzen r04–r10 (.1/.3/.5/.7/.9) und Szenarien (Korrelation 0–0,8; 16/32/64) aus
  github.com/Ragheb2464/BCompose (Zweig mac_version). Ohne Lizenz → nur lokal, per .gitignore ausgeschlossen.
- `fmcnd/daten.py`: Lader (`laden("r04", 1, "0", 16)`), `deterministisch`.
- `fmcnd/ef.py`: erweiterte Form, `stark=True` mit x ≤ d·y (wie BCompose), `relax=True` für LP.
- Tests: `../PROX/.venv-bdd3/bin/python -m pytest -q`.

## R0 Rauchtest (18.12.2026), r04, Korrelation 0, 16 Szenarien
| Instanz | Optimum | EF-Zeit s | LP-Lücke ohne starke Ungl. | mit starken Ungl. |
|---|---|---|---|---|
| r04.1 | 24.443,5 | 0,1 | 11,31 % | 0,00 % |
| r04.3 | 53.399,3 | 0,2 | 38,96 % | 0,00 % |
| r04.5 | 44.681,7 | 2,5 | 27,66 % | 6,75 % |
| r04.7 | 47.003,3 | 2,9 | 7,01 % | 3,57 % |
| r04.9 | 140.513,2 | 28,1 | 27,14 % | 13,98 % |
| Mittel | | | **22,42 %** | 4,86 % |

BD-Wurzel im Paper (Tab. 1, r04): 22,48 %. Die BD-Wurzel mit klassischen Cuts entspricht der LP-Relaxation.
→ Starker Hinweis: Paper ohne starke Ungleichungen, Korrelation 0, 16 Szenarien (F-O1, F-O3). In R1 für r05/r06 bestätigen.

## R1 (18.12.2026), r05–r10, Korrelation 0, 16 Szenarien, EF 300 s, 1 Thread
LP-Lücke ohne starke Ungleichungen gegen EF-Bestwert (bei nicht bewiesenem Optimum ist die wahre Lücke kleiner):

| Netz | unser Mittel | Paper BD Tab. 1 | Abstand | EF optimal |
|---|---|---|---|---|
| r04 | 22,42 % | 22,48 % | −0,06 | 5/5 |
| r05 | 18,18 % | 17,95 % | +0,23 | 5/5 |
| r06 | 18,26 % | 20,96 % | −2,70 | 3/5 |
| r07 | 17,79 % | 18,56 % | −0,77 | 5/5 |
| r08 | 20,33 % | 20,57 % | −0,24 | 4/5 |
| r09 | 25,27 % | 23,43 % | +1,84 | 2/5 |
| r10 | 32,62 % | (45,22 %) | – | 1/5 |

r10 im Paper in Klammern: BD nach 1 h nicht fertig, Wert ist Optimalitätslücke, nicht Wurzellücke → nicht vergleichbar.
Ergebnis: Einstellung „ohne starke Ungleichungen, Korrelation 0, 16 Szenarien“ trifft r04–r09 auf ±3 Prozentpunkte.
Abweichungen bei r06/r09 hängen an nicht bewiesenen Optima (EF 300 s). Für R2/Tab. 2 brauchen r06.3/.5, r08.9,
r09.3/.5/.9 und r10 längere EF-Läufe (WS08).

## BDD3-Wirt (18.12.2026)
`fmcnd/modell.py` (Kopie-LP, Zulässigkeits-LP, Orakel, Master, duale Zertifikate), `fmcnd/suche.py` (SB + PROX, E1),
`fmcnd/algorithmus.py` (Phasen LP → SB → LAGRANGE, E2-Pool τ = 3, Branch-and-Cut), `fmcnd/cli.py`.
Vorlage: `../SNIP/bdd3_snip` (gleiche Regeln). FMCND-eigen:
- klassische Zulässigkeits-Cuts aus Phase-1-LP (künstliche Variablen an den Flusszeilen), wie Paper §6.1.1;
- x_ak ≤ d_k als gültige Schranke (kreisfreie Optimallösung), macht Zertifikate endlich;
- E1 (Prop. 3): z_a = 1, λ_a = λ̂_a bei y_a ≥ 0,99 und λ̂_a ≥ 100 (wie CFL-S-Code; auf r04 nie aktiv);
- Lesart: Iterationen mit Zulässigkeits-Cuts zählen nicht zur Stagnation (sonst endet BD auf r04.5 bei LB 2.542
  statt an der LP-Schranke 32.324).
Tests (`tests/test_wirt.py`): alle Master-Cuts gültig gegen Q_s(y) per Aufzählung aller 2^7 y auf 3 Kleininstanzen,
BDD3 + Baum = EF-Optimum, LP-Zertifikat auf r04.

Rauchtest Wurzel (Gap zum EF-Optimum):
| Instanz | BD | BDD1 | BDD3 | Zeit BDD3 |
|---|---|---|---|---|
| r04.1 | 11,31 % | 9,70 % | 1,49 % | 23 s |
| r04.5 | 27,66 % | 25,75 % | 6,64 % | 257 s |
Paper r04 (Mittel über 5): BD 22,48 %, BDD1 19,52 %, BDD3 1,64 % in 901 s.

## WS08-Gesamtpaket

`AUFTRAG_WS08.md` enthält die Befehle und Entscheidungen für S0–S4. `fmcnd.paket` führt S0–S2 aus. Teil 2 (S3, S4, Hauptlauf) läuft seit 24.12. über `fmcnd.paket_c` (Abschnitt „Paket C“).

Beim RLS-Kurzcheck auf r04.5 führte das Ende der Benders-Level-Phase unmittelbar nach der Projektion zu einem fehlenden `ObjVal`. Der Wirt optimiert in diesem Fall den wiederhergestellten LP-Master. Der Regressionstest löst den Zeitablauf unmittelbar nach einer Projektion aus.

## Paket C (24.12.2026): Potenzialprobe + Training → S3 → S4 → Hauptlauf, durchlaufend

**Zweigeteilt ab 26.12.2026 (Nutzerentscheid; seit 27.12.: Probe 6 Instanzen mit Laufzeit-Hebeln, Lerndaten nach der Probe angehalten, siehe `BDD3/AUFTRAG_TEIL1_ALLE.md`):** `teil1` = Lerndatenaufnahme (bis zum Packen, leere Lernpfade mit
`leer.json` vermerkt) parallel zur Potenzialprobe auf 12 Instanzen, ausgewertet mit Paper-Regel und Orakel-Wechsel →
`teil1.json`, Halt. `teil2` (nur auf Wort des Nutzers) = Netztraining, S3 → S4 → Hauptlauf. `gesamt` entfällt.

Auftrag `AUFTRAG_PAKET_C.md`, Pipeline `fmcnd/paket_c.py` auf dem gemeinsamen Treiber `../SSLP/netz_sslp/paket_c.py`
(verallgemeinerter SMRCSP-Treiber: Arme, Stände, B&C aus dem Cut-Protokoll, Orakel-Wechsel vorbereitet, Rückfall mit
Varianten). Ersetzt den alten Entwurf `fmcnd/stufen.py`, `fmcnd/nlrb.py` und `wechsel.replay` (entfernt), der den
Orakel-Wechsel im Hauptlauf rechnete, NLrb am Paper-Stand stoppte (kein Orakel-Wechsel vorbereitbar) und je Saat 11/20
verlangte.

Neu gegenüber SMRCSP:
- **Potenzialprobe** (Nutzerentscheid 24.12.): NLrb mit Orakel-λ\* (σ 0,1, Uhr ohne Orakel) gegen RLS\* auf 6 vorab
  festgelegten E-Instanzen, parallel zur Lerndatenaufnahme; Tor vor dem Netztraining SGM-Faktor ≤ 0,90.
- **Lernpfade mit K und δ von RLS\*** (`kette.erfassen(konfig=…)`): vorher lernten die Netze auf Pfaden mit K = 10,
  liefen online aber mit K = 20 (R2).
- **Schrankenprüfung statt Wertgleichheit:** Ziel 1 % (wie S2 und das Paper), daher größte LB ≤ kleinste exakt
  bewertete UB über alle gelösten Arme.
- **B&C aus dem Protokoll mit LP-Prüfung:** Der Master aus den ersten n Zeilen muss die LB des Stands treffen.
- **Arm BDD3 K3** im Hauptlauf (eigener Ablauf und Baum, Stände wie Paket A abgelegt); Bericht je Menge P und T gegen
  RLS\* und BDD3.
- **Kern:** `sslp_wirte/cl.py` behandelt ein Lagrange-MILP ohne Lösung am Ende der Wirtsuhr als Zeitende (wie
  `zentriert` seit Nachtlauf 2); ohne Ausnahme bitgleich. Grund: Die RLS\*-Wurzel läuft im Hauptlauf bis zum eigenen
  Ende, der FMCND-Wirt wirft dann `OrakelZeitlimit`.
- **Entartete Nenner ungültig** (Nutzerentscheid 25.12., `netz_sslp/hoehe.py`): Bei unbeschränktem Lagrange-Dual
  (fraktionaler Anker außerhalb der konvexen Hülle der zulässigen Entwürfe) liefert das Orakel h\* bis 1e11. Der Zustand
  gab h̃ ≈ 0 bei Höchstgewicht ω = 5 und trug im Rauchtest 37 % bzw. 68 % des Gewichts. Ein Nenner aus h\* (Anker,
  ŷ_next) gilt jetzt nur bei max|U\*| ≤ 8 (Obergrenze der u-Kappe). Die u-Kappe bleibt. Auf SSLP bitgleich
  (0 von 22 797 Masken geändert).
