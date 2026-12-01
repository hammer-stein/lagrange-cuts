# Szenarienmittel-Cuts: Protokoll der Baselines (vorab festgelegt)

Stand 01.12.2026, vor dem Lauf geschrieben. Notation nach Chen & Luedtke (x erste Stufe, θ_s, Cut
π0·θ_s + πᵀx ≥ L); Steigung je Szenario λ_s = π_s/π0_s.

## Idee und Plan (Nutzer, 30.11./01.12.2026)

Bei Luo & Gao (L&G, arXiv 2401.15901v1) wird der Master neu gelöst, sobald die bisher bearbeiteten Batches genug
Verletzung liefern; die übrigen Szenarien bleiben in dieser Iteration ungelöst. Für sie bekommt jedes Szenario einen
Cut mit der mittleren Steigung λ̄ der gelösten Szenarien; der Achsenabschnitt kommt aus einem Szenario-MILP, der Cut
ist also gültig. Das ist L&Gs „averaged Lagrangian cut“ (Def. 4.3). L&G berichten dazu nur „nicht besser als
Alg. 3.1“, ohne Zeiten.

1. **Baselines (dieser Lauf):** C&L, L&G, L&G mit λ̄-Cuts, alle mit Standardeinstellungen.
2. **Prüfen:** Wie viel teurer, günstiger oder schneller ist L&G mit λ̄-Cuts? Ist er nach Regel R1 nicht schlechter
   als L&G, ist der erste Schritt gewonnen.
3. **Je nach Ergebnis die λ̄-Phase billiger machen** (nicht Teil dieses Laufs): (M1) kürzeres Zeitlimit der MILPs in
   dieser Phase (Achsenabschnitt = ObjBound, bleibt gültig); (M2) Zufallsauswahl aus den ungelösten Szenarien, etwa
   10 / 20 / 50 %; (M3) Auswahl nach größter erwarteter Verletzung, ähnlich RstrMIP; (M4) andere Batchgröße, etwa
   10 / 20 % (Bezug bleibt `lg` mit β = 5 %).
   **M3 (Beschluss 01.12.2026):** nur Auswahl der Szenarien, die Steigung bleibt λ̄. Die Vorhersage kommt aus dem
   inneren Modell ohne MILP: min_p (λ̄ᵀx_p + y_p) − λ̄ᵀx̂ − θ̂_s, eine obere Schranke der echten Verletzung. Zwei
   Formen: sichere Regel (Vorhersage ≤ tol → auslassen, verliert nichts, wie das Auswahl-MIP bei C&L) und Top-k
   nach Vorhersage (10 / 20 / 50 %, gepaart mit M2 gleichen Anteils).
4. **Orakel-Proof-of-Concept** auf der Siegerspezifikation aus Schritt 3: λ* je Szenario, das dort einen Cut bekommt,
   bei angehaltener Uhr, möglichst iterativ ab λ̄; Cut-MILP bei laufender Uhr. Arme: λ̄ und λ*.
5. Gilt das nach klaren Regeln als Verbesserung: **Störungstest** wie bei Neural CL (wie stark darf das Orakel gestört
   sein), danach das **Netz** (Training auf die Korrektur λ* − λ̄).
   **Vergleichsbaseline für das Netz (Beschluss 01.12.2026, erst in diesem Schritt):** RstrMIP auf fremde
   Szenario-Steigungen übertragen. Basis = die letzten Lagrange-Steigungen anderer Szenarien (≤ K per Auswahl-MIP),
   Steigung = konvexe Kombination mit größter vorhergesagter Verletzung im inneren Modell von s (LP, λ̄ ist zulässig),
   dann ein MILP für den Achsenabschnitt. Das Netz muss auch diese Variante ohne Lernen schlagen.

## Arme (alle Gurobi 10.0.3, float64, 1 Thread, Zeitlimit 3.600 s, gemeinsamer Kern `sslp_wirte`)

| Arm | Verfahren | Code |
|---|---|---|
| `cl` | C&L RstrMIP, K = 10, δ = 0,5, α = 1, tol 1e-6, Frühabbruch earlyTmn (LBC-Wurzel, wie in allen bisherigen C&L-Läufen) | `sslp_wirte/cl.py` |
| `lg` | L&G Alg. 3.1 mit RstrMIP-Separation (K = 10, δ = 0,5 wie L&G Abschn. 5.1), β = 5 %, ε = 0 | `sslp_wirte/lg.py` |
| `lg_mittel` | wie `lg`, dazu λ̄-Cuts (Def. 4.3) für alle in der Iteration unbearbeiteten Szenarien | `sslp_wirte/lg.py`, `mittel=True` |

**Aus dem Paper übernommen:** Batchgröße κ = ⌊β·|S|⌋ mit β = 5 % (RstrMIP-Lbb(5 %), Abschn. 5.1 und 5.3), also
κ = 2 bei |S| = 50 und κ = 10 bei |S| = 200; feste Batches, die nächste Iteration beginnt beim folgenden Batch
(Abschn. 5.1); Stoppkriterium Σ p_s·(Q̄_s(λ_s) − λ_sᵀx̂ − θ̂_s) > ε über die in dieser Iteration gelösten Szenarien
(Def. 3.2); Separationskern RstrMIP wie C&L; λ̄ = Mittel der Steigungen der gelösten Szenarien, π0 = 1
(Def. 4.3), eingefügt am Ende jeder Iteration (Abschn. 4).

**Selbst festgelegt, weil das Paper schweigt** (Code von L&G nicht veröffentlicht, Suche 01.12.2026):

- **[L1] ε = 0.** Der Master wird neu gelöst, sobald ein Cut gefunden ist. Begründung: Das Paper nennt keinen Wert,
  die Konvergenzaussage (Satz 3.6) deckt ε = 0 ab, und es ist die einfachste Wahl ohne neuen Parameter. Als Cut
  zählt, was C&L annehmen (normierte Verletzung ≥ tol·(|θ̂_s|+1)).
- **[L2] Ein Szenario bearbeiten wie in einer C&L-Runde:** erst das Auswahl-MIP, Separation nur bei vorhergesagter
  Verletzung. So unterscheiden sich `cl` und `lg` nur in der Schleife.
- **[L3] Benders-Nachziehen** (Level-Phase) einmal je τ bearbeitete Batches, also einmal je Durchlauf über alle
  Szenarien, so wie C&L es einmal je Runde tun, und vor dem Ende. Nach jeder Iteration nachzuziehen würde die
  Benders-Kosten bei kleinen Batches vervielfachen; L&G Alg. 3.1 sieht es dort nicht vor.
- **[L4] Kein Frühabbruch bei L&G:** Lauf bis 3.600 s oder bis ein voller Durchlauf am selben x̂ keinen Cut mehr
  bringt (L&G Abschn. 5.2: eine Stunde). `cl` behält earlyTmn als Standard; seine Schranke bleibt danach stehen.
- **[L5] λ̄-Cuts:** alle unbearbeiteten Szenarien bekommen ein MILP (Zeitlimit = Restzeit). Eingefügt wird nur, was
  verletzt ist (≥ tol·(|θ̂_s|+1)); nicht verletzte Cuts würden den Master nur vergrößern. Die MILP-Lösungen gehen ins
  innere Modell des Szenarios wie bei jeder Separation; λ̄ kommt nicht in die Benders-Liste, aus der RstrMIP die
  Basis wählt (auch direkt separierte Lagrange-Steigungen kommen dort nicht hinein).

## Instanzen (16)

- Die 4 Testinstanzen mit |S| = 50 (`sslp1_20_100_50`, `sslp2_30_70_50`, `sslp3_40_50_50`, `sslp1_50_40_50`).
- Die 12 C&L-Instanzen mit |S| = 200 (`sslp{1,2,3}_{20_100,30_70,40_50,50_40}_200`).

**Hinweis für später (Netz):** Die ersten 50 Szenarien einer `_200`-Instanz sind die Szenarien der gleichnamigen
`_50`-Instanz, mit gleichem c, d und u. Für 8 der 12 `_200`-Instanzen liegt diese `_50`-Schwester im Training
(`netz_sslp/instanzen.py`, CL_TRAIN). Für die Baselines spielt das keine Rolle. Ein Netztest ohne Überlappung geht nur
auf den 4 Testinstanzen und ihren 4 `_200`-Schwestern, oder nach Training ohne die Schwestern.

## Messgrößen

- **Hauptgröße:** Zeit bis 1 % Lücke zu z* (z* = ObjVal aus C&L `_BnC.txt`), nicht erreicht = 3.600 s,
  verschobenes geometrisches Mittel (SGM, Shift 10 s). Lücke auf Iterations- bzw. Rundenebene.
- **Nebengrößen:** Lücke bei 600 / 1.800 / 3.600 s und am Ende; MILPs bis 1 % (uhrunabhängig); Zeit bis zur
  Endschranke von `cl` (das Maß von L&G, Abschn. 5.3); Zeitaufteilung (MILPs gesamt, davon λ̄-Phase, Auswahl-MIP,
  Cut-LP, Benders, Master).
- **λ̄-Cuts:** Anteil der MILPs und der MILP-Zeit in der λ̄-Phase; Anteil verletzter λ̄-Cuts (L&G Tab. 2: 70 %);
  mittlere Verletzung eines λ̄-Cuts gegen die eines direkt separierten; Rangkorrelation zwischen der Verletzung, die
  das innere Modell vorhersagt, und der echten (Datengrundlage für M3); Sekunden je λ̄-MILP (für M1). Protokoll je
  Iteration in `mittel.jsonl`.

## Vorab-Regeln

- **R1 (Hauptregel): `lg_mittel` ist nicht schlechter als `lg`**, wenn beide Teile gelten:
  (a) SGM der Zeit bis 1 % von `lg_mittel` höchstens 1,10 × `lg`, und keine Instanz mit
  (t_mittel + 10)/(t_lg + 10) > 1,25;
  (b) auf Instanzen, auf denen keiner der beiden Arme 1 % erreicht: Endlücke von `lg_mittel` höchstens 1,25 × `lg`.
  Teil (b) verhindert, dass Gleichstände bei 3.600 s die Regel leer erfüllen.
- **R0 (Kontrolle):** `lg` schneller als `cl` (SGM-Verhältnis < 1), wie L&G berichten (Tab. 4). Wird R0 verfehlt,
  erst den Nachbau von L&G prüfen, bevor R1 gedeutet wird.
- Alle Läufe auf demselben Rechner (WS08). Die drei Arme einer Instanz laufen immer gleichzeitig unter derselben
  Last; verglichen wird je Instanz gepaart. Nachtrag 01.12.2026, vor dem Start: zwei Wellen zu je 8 Instanzen
  (A = 4 Testinstanzen + ihre 4 `_200`-Schwestern, B = übrige 8 `_200`), parallel zum Lauf mit gestörtem Orakel,
  Gesamtlast ≤ 52 physische Kerne; zwischen den Wellen darf die Last verschieden sein. Zeiten nur WS08-intern
  vergleichen.

## Rauchtest auf dem Mac (01.12.2026, `sslp1_20_100_50`, 240 s, 3 Arme gleichzeitig)

| Arm | LB nach 240 s | Runden/Iterationen | Zeit bis 1 % | Anmerkung |
|---|--:|--:|--:|---|
| cl | −893,19 | 12 | 235 s | |
| lg | −886,99 | 270 | 112 s | L&G-Aussage bestätigt sich hier |
| lg_mittel | −895,88 | 30 | – (Lücke 1,27 %) | 90 % der MILP-Zeit in der λ̄-Phase (1.437 von 1.656 MILPs); 67 % der λ̄-Cuts verletzt; Spearman Vorhersage/echt 0,95 |

`sslp1_50_40_200`, 300 s (`lg`, `lg_mittel`): beide laufen; höchster Speicher je Lauf 0,6 GB.

Tests: `tests/test_lg.py` (Gültigkeit jeder Masterzeile an allen binären x mit und ohne λ̄-Cuts, Schranke unter dem
Optimum, Batchbildung).
