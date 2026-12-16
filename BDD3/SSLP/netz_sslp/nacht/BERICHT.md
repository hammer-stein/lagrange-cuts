# Nachtlauf WS08, 15./16.12.2026: Bericht

Grundlage: `NACHTLAUF_PLAN.md`, `AUFTRAG_NACHT.md` (Fassung 67261af, Wiedereinstieg). Nur berichtet, nicht neu
gerechnet. Zahlen aus:
- `nacht/20261216-005905_T/ERGEBNIS.md`, `ERGEBNIS_Q.md`, `entscheid.json`, `regel_q.json`;
- `gesamtzeit/laeufe/20261216-030156_nacht_O/REGEL_O.md`;
- S1: `…/20261215-193928_s1_gen`, `…/20261215-195015_s1_s200`, `…/20261216-060203_s1_O`;
- S2: `nacht/S2_20261216-095933/ERGEBNIS.md`.

Ablauf und Prüfungen stehen in `STAND.md`, eine Korrektur in `KORREKTUREN.md` (S2, auf Nutzerentscheid). Die Läufe
`20261215-205058_T` und `20261215-220906_nacht_O` sind Vorläufe der alten Fassung und zählen nicht.

**Leitmaß:** Regel M fand kein Maß, das online voraussagt. Darum gilt das Ersatzmaß: Mittel aus h Anker und G/G(λ*),
spät = Runde ≥ 4, größer = besser. Netz 2 überwacht steht dort bei −0,812. Der Orakel-Arm λ* erreicht am Anker 0,999.

## Was geklärt werden sollte

| § | Frage | Ergebnis | Kernzahlen |
|---|---|---|---|
| 2 | Welches Offline-Maß sagt online voraus? | **trägt nicht**: kein Maß sagt voraus | Rangkorrelation zur Gesamtzeit, bestes Maß G_rel ρ −0,20 (Schwelle ≤ −0,7). Zur Wirtszeit stärker: h_ŷnext −0,53, G_rel −0,47. Zum B&C alle positiv (+0,10 bis +0,25). |
| 1 | Trainingsebenen: überwacht, SU, U, S′U | SU, U und S′U **tragen offline**, **online nicht** | Leitmaß spät: SU-A −0,326 (+59,9 %), U-B −0,325 (+59,9 %), S′U (SPU-B) −0,432 (+46,7 %), jeweils 3/3 Faltungen. Online / Netz 2: SU-A 1,767, U-B 2,128, SPU-B 1,641 (Regel O ≤ 0,90). |
| 2 | Ziel A / B (τ) / C (κ), Punkte, τ | **offen**: Ziele offline praktisch gleich, A in SU vorn | ≈ Leitmaß aus der Armtabelle: SU-A −0,33, SU-B −0,38 bis −0,39, SU-C −0,39 bis −0,40; U-A −0,37, U-B05/20 −0,36, U-C10 −0,35, U-B (τ je Faltung) −0,33. τ-Wahl: SU B20/B20/B20, U B05/B20/B05, SPU B20/B05/B20. Ziel C (Mastergewinn) bringt gegen B nichts Eigenes. |
| 1/2 | Reicht das Ersatzmodell, oder MILPs im Training (T3)? | SU: **reicht**; U: **offen** | SU-Am gegen SU-A −1,3 % (2/3, Schwelle 5 %). U-Bm gegen U-B +9,2 %, aber nur 2/3 Faltungen. |
| 1 | Hilft ein entrauschtes Label S′? | **trägt nicht** | S′ allein −1,104 gegen −0,812 (−36,0 %, 0/3). S′ vor U (SPU-B) +46,7 %, schwächer als SU und U ohne S′. |
| 3 | Δ_j als Eingabe? | **offline knapp ja**, online nicht geprüft | Exaktes Δ_j zu Kern-Ridge: −0,769 gegen −0,813 = +5,4 % (Schwelle 5 %), darum lief Q2. |
| 3 | Ist Q̂ lernbar, auch in Differenzen? | **teilweise**; als Lieferant **trägt nicht** | Q_s: Fehler 8,58 %, Korrelation 0,819. Δ_j: Korrelation 0,802, Vorzeichen 99,1 % richtig, Fehler / Streuung 2,89. Δ_j aus Q̂ +0,4 %, ∇Q̂ als Merkmal +3,8 %, ∇Q̂ als Startrichtung −79,7 %. |
| 1 | Typ 1: GNN unter dem Siegerziel (T4, nur F0) | **trägt nicht** | SU-A_gnn −0,164 gegen SU-A −0,111 auf F0 (−47,1 %, Schwelle +10 %). |
| 1 | Typ 4a: Verlauf als Eingabe | **offen** | U-Bh gegen U-B +9,4 %, aber nur 2/3 Faltungen. Damit ist T5 (GRU, ab +3 %) ausgelöst, stand aber nicht im Paket und lief nicht. |
| 1 | Typ 5: Ensemble und Kalibrierung (T6) | **trägt nicht** | Streuung ↔ Höhenverlust ρ = −0,35 (Schwelle ≥ +0,3). Gating verschlechtert h Anker −0,013 → −0,261. Das Ensemble-Mittel (−0,016) bringt gegen SU-A nichts. MC-Dropout entfällt, Netz 2 hat kein Dropout. |
| 1 | Typ 6: Ziel C über Master-Duale | **trägt nicht über B hinaus** | Siehe Ziel-Zeile: C03 und C10 liegen in SU und U im Rahmen von B. |
| 1 | Typ 7: Q̂ als Lieferant | **trägt nicht** | Siehe Q̂-Zeile. Die geschätzte Lücke über Q̂ als Switch-Eingabe war nicht im Paket. |
| 4 | Wie viel bringt der Switch? | **trägt**, als feste Regel | Bester Stand / KP 0,5 %: gen 0,777, \|S\| = 200 0,806 (S1); Netz-Arme aus O: Netz 2 0,760, SU-A 0,376, U-B 0,299, SPU-B 0,427. Beste feste Regel: gen KP 0,35 % (0,951), \|S\| = 200 KP 0,5 % (1,000), Netz-Arme KP 0,25 % (s1_O 0,639). |
| 4 | Welche Online-Größen sagen den Wechselpunkt voraus? | **trägt nicht** | Leave-one-instance-out, gegen KP 0,5 %: gen logit 1,825, Baum 1,367; \|S\| = 200 1,000 bzw. 1,061; s1_O 1,433 bzw. 1,141; alle zusammen 1,351 bzw. 0,962. Keine gelernte Regel schlägt die beste feste Regel. Ensemble-Streuung und Q̂-Lücke als Eingabe waren nicht im Paket. |
| – | Trägt das beste neue Netz online? | **trägt nicht** | Siehe Online-Tabelle unten. Kein Arm erreicht ≤ 0,90. |

### Online gen12 (Block O, Gesamtzeit bei KP 0,5 %, SGM mit Shift 10 s, Kappe 7200 s)

| Arm | SGM | / Netz 2 | schneller als Netz 2 | an der Kappe |
|---|--:|--:|--:|---|
| Netz 2 überwacht | 405 s | 1,000 | – | – |
| SU-A | 724 s | 1,767 | 8/12 | gen103, gen104, gen105, gen106 |
| U-B | 874 s | 2,128 | 4/12 | gen104, gen105, gen107 |
| SPU-B | 672 s | 1,641 | 5/12 | gen103, gen105 |
| Lbb | 468 s | 1,150 | 3/12 | – |

Mit den dichten Ständen aus S2 (s1_O) ergibt sich je Arm:

| Arm | bester Stand / KP 0,5 % | KP 0,25 % | gelöst bei KP 0,25 % |
|---|--:|--:|--:|
| Netz 2 | 0,760 | 380 s | 12/12 |
| SU-A | 0,376 | 370 s | 12/12 |
| U-B | 0,299 | 427 s | 11/12 |
| SPU-B | 0,427 | 481 s | 11/12 |

Die beste feste Regel für Netz 2 ist KP 0,35 % mit 377 s.

**Einordnung (beschreibend):**
- Die neuen Netze verlieren online nicht an der Wurzel, sondern am Wechselpunkt. Bei KP 0,5 % fällt B&C auf 2–4
  Instanzen an die Kappe.
- Ein früherer Wechsel bei KP 0,25 % löst SU-A auf 12/12, mit 370 s. Netz 2 braucht mit seiner besten festen Regel
  377 s. Das ist kein Gewinn nach Regel O (≤ 0,90), aber der Rückstand verschwindet.
- Der Wechselpunkt verschiebt sich also mit dem λ-Kopf nach vorn.

## Bauvorschlag (aus den Regeln abgeleitet)

1. **Online-Netz bleibt Netz 2 überwacht.** Regel O: Kein neuer Arm trägt online, bei KP 0,5 % sind alle langsamer
   (1,64–2,13).
2. **Wird ein λ-Kopf mit Höhenziel gebaut, dann SU-A.**
   - Ebene SU, Ziel A (Höhe an ŷ), nur der Punkt ŷ.
   - Grund: Regel T, Gleichstand mit U-B innerhalb von 2 % (−0,326 gegen −0,325), das einfachere Ziel entscheidet.
   - Ersatzmodell aus dem Cache mit Nachschärfen reicht für SU (T3 −1,3 %).
   - Kein S′, kein GNN, kein Ensemble-Gating, kein Ziel C.
3. **Eingaben:** die Netz-2-Eingaben wie bisher.
   - Exaktes Δ_j bringt offline +5,4 % zu Kern-Ridge. Online ist das nicht geprüft, und es kostet n MILPs je Zustand.
   - Δ_j aus Q̂ trägt nicht (+0,4 %).
   - Der Verlauf (Typ 4a, +9,4 % bei 2/3 Faltungen) ist offen.
4. **Switch:** eine feste Regel, keine gelernte.
   - Netz 2: KP 0,35 % auf gen, KP 0,5 % auf |S| = 200.
   - Mit λ-Kopf: KP 0,25 % (s1_O 0,639 gegen KP 0,5 %).
   - Switch-Eingaben aus logit und Baum tragen nicht.
5. **Messen nur online.** Regel M: Kein Offline-Maß sagt die Gesamtzeit voraus. Offline-Gewinne von +47 bis +60 %
   kamen online nicht an. Jede neue Variante braucht einen O-Lauf.

## Offen (nicht in diesem Paket)

- O mit SU-A und Netz 2, beide mit ihrer besten festen Regel. Erst dann ist Regel O für den λ-Kopf mit früherem
  Wechsel entschieden.
- T5 (GRU über den Verlauf): durch Typ 4a +9,4 % ausgelöst, lief nicht.
- Ensemble-Streuung und Q̂-Lücke als Switch-Eingaben: Zustände der Online-Aufrufe nicht gespeichert, Q̂ nur offline.
- Höhe auf |S| = 200: keine Zustandsdaten, bräuchte einen eigenen Datenlauf.
- Nicht im Repo, auf der WS08 liegend: `20261216-005905_T/daten_h/daten.npz` (181 MB) und `sstrich/daten.npz` (164 MB),
  beide über 100 MB. `cuts.npz` aller Läufe bleiben stehen.
