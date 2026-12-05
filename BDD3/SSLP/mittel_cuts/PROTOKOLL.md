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

---

# Schritt 3: Modifikationen der λ̄-Phase (vorab festgelegt, 01.12.2026)

Ergebnis der Baselines (`AUSWERTUNG_BASELINES.md`): R0 bestätigt, R1 klar verfehlt; 84 % der MILP-Zeit in der
λ̄-Phase, nur 30 % der λ̄-Cuts verletzt. Die sichere Regel spart offline 69 % der λ̄-MILPs ohne Verlust.

## Arme (je eine Modifikation auf der sicheren Regel; sonst wie Lbb + λ̄)

| Arm | Inhalt |
|---|---|
| `lg` | Bezug: Lbb, β = 5 %, ohne λ̄-Cuts |
| `lg_sicher` | neue Grundlage: Lbb + λ̄ mit **sicherer Regel** (kein MILP, wenn die Vorhersage aus dem inneren Modell ≤ tol·(\|θ̂_s\|+1); verlustfrei, weil die echte Verletzung höchstens so groß ist) |
| `lg_sicher_t0.1`, `lg_sicher_t0.2` | **M1**: Zeitlimit 0,1 / 0,2 s je λ̄-MILP; Achsenabschnitt = ObjBound (gültig); MILP ohne Lösung im Limit → kein Cut. Werte aus der Kalibrierung unten |
| `lg_sicher_b0.1`, `lg_sicher_b0.2` | **M4**: Batch β = 10 / 20 % (κ = 5 / 10 bei \|S\| = 50, 20 / 40 bei \|S\| = 200) |
| `lg_sicher_z0.5` | **M2**: von den Kandidaten nach der sicheren Regel ein zufälliger Anteil von 50 % (Generator aus Seed 0, Instanz, Iteration) |
| `lg_sicher_v0.5` | **M3 Top-k**: von den Kandidaten nach der sicheren Regel die 50 % mit größter Vorhersage |

M2 und M3 nur mit 50 %: Offline fängt Top-k über alle Kandidaten etwa den Anteil k der Verletzung (Auswertung der
Baselines); kleinere Anteile versprechen daher wenig und kosten Rechenkerne. Kombinationen (etwa M1 + M4) erst im
nächsten Schritt.

## Instanzen und Ablauf

Dieselben 16 Instanzen. Je Instanz laufen alle Arme gleichzeitig; Instanzen in drei Teilen (`--teil 1/3`, `2/3`,
`3/3`: jede dritte Instanz der Liste, je 5–6 Instanzen, gemischt \|S\| = 50 und 200). Zeiten nur innerhalb des Laufs
vergleichen; `lg` läuft deshalb in jedem Teil mit.

## Regeln

- **R1 je Arm** gegen `lg`, wie bei den Baselines: (a) SGM-Verhältnis der Zeit bis 1 % ≤ 1,10 und kein
  Einzelverhältnis > 1,25; (b) wo keiner der beiden 1 % erreicht, Endlücke ≤ 1,25 × `lg`.
- **Sieger für Schritt 4** (Orakel) ist der λ̄-Arm mit dem kleinsten SGM-Verhältnis zu `lg`, auch wenn kein Arm R1
  erfüllt. Ob Schritt 4 dann läuft, entscheidet der Nutzer: Das Orakel zeigt, ob bessere Steigungen den Rückstand
  ausgleichen.
- Nebengrößen wie bei den Baselines, dazu je Arm: Kandidaten, sicher bzw. per Auswahl ausgelassen, λ̄-MILPs, MILPs
  ohne Lösung, eingefügte Cuts, echte/vorhergesagte Verletzung (zeigt unter M1, wie viel die ObjBound verliert).

## Kalibrierung M1 auf dem Mac (01.12.2026, `sslp1_20_100_200`, 360 s, 4 Arme gleichzeitig)

| Arm | Iterationen | Lücke nach 120 / 240 / 360 s | s je λ̄-MILP | echte/vorhergesagte Verletzung (Median) | λ̄-Cuts nicht verletzt |
|---|--:|---|--:|--:|--:|
| `lg_sicher` (ohne Limit) | 9 | 32,1 / 8,7 / 4,1 % | 0,174 | 0,83 | 1 % |
| `lg_sicher_t0.1` | 15 | 17,5 / 4,8 / **3,4 %** | 0,097 | 0,60 | 14 % |
| `lg_sicher_t0.05` | 22 | 13,9 / 6,0 / 3,9 % | 0,052 | 0,12 | 41 % |
| `lg_sicher_t0.02` | 38 | 15,8 / 6,6 / 4,0 % | 0,023 | < 0 | 80 % |

Unter etwa einem Drittel der üblichen MILP-Zeit wird die ObjBound so schwach, dass die meisten λ̄-Cuts nicht mehr
verletzt sind (0,02 s). Bei etwa der Hälfte bis zwei Dritteln (0,1 s) ist der Gewinn am größten. Auf der WS08
dauert ein λ̄-MILP unter Last etwa doppelt so lang wie hier (Baselines: 0,29–0,44 s gegen 0,17 s); die Werte für die
WS08 sind daher **0,1 und 0,2 s** (entspricht hier etwa 0,05 und 0,1 s). Anfangs sind fast alle λ̄-Cuts verletzt
und die sichere Regel greift kaum (hier 0–310 von bis zu 7.081 Kandidaten); sie wirkt erst später im Lauf
(Baselines: 69 % über den ganzen Lauf).

Rauchtest aller 8 Arme (`sslp1_20_100_50`, 90 s, gleichzeitig): alle Rückgabe 0, Bericht vollständig.
Tests: `tests/test_lg.py` prüft die Gültigkeit jeder Masterzeile auch mit sicherer Regel, M1 (0,001 s), M2, M3 und M4.

# Folgelauf: Startpunkt der λ̄-MILPs (vorab festgelegt, 02.12.2026)

Anlass: Schritt 3, Befund 4 (`AUSWERTUNG_MODIFIKATIONEN.md`). Die λ̄-Arme brauchen bis 1 % weniger MILPs als Lbb (M3:
0,84×), sind aber langsamer, weil jedes MILP teurer ist: ein λ̄-MILP 0,39 s, die übrigen MILPs 0,31 gegen 0,28 s bei
Lbb. **Verdacht:** Separation und λ̄-MILPs teilen sich je Szenario ein Gurobi-Modell und damit dessen Warmstart (die
letzte Lösung des Modells, egal wofür). Nach einem λ̄-MILP startet die Separation von einer fremden Lösung.

Beschluss des Nutzers (02.12.): Der Verdacht wird zuerst auf der verlustfreien Grundlage geprüft, also auf der
sicheren Regel allein (`lg_sicher`), nicht auf M3. Der geteilte Warmstart betrifft jede λ̄-Variante; auf M3 fallen
weniger λ̄-MILPs an, die Störung wäre dort schwächer und schwerer zu messen. M2–M4 und ihre Kombination werden erst
danach neu bewertet, in einem eigenen Paket.

## Arme (sonst wie `lg_sicher` in Schritt 3)

| Arm | Startpunkt | Prüft |
|---|---|---|
| `lg` | Bezug (Lbb ohne λ̄) | |
| `lg_sicher` (S0) | ein Modell je Szenario für Separation und λ̄-MILPs (Stand Schritt 3) | |
| `lg_sicher_g` (S1) | je Szenario ein zweites Modell (Kopie) nur für λ̄-MILPs: Die Separation von s startet nur von ihrer eigenen letzten Lösung (wie bei Lbb), das λ̄-MILP von s von der Lösung zum letzten λ̄ von s | Verdacht „geteilter Warmstart“ |
| `lg_sicher_gs` (S2) | wie S1, dazu MIP-Start für das λ̄-MILP von s: der Punkt p* = argmin_p (λ̄ᵀx_p + y_p) des inneren Modells von s, also der Punkt, der die Vorhersage liefert (Baselines: in 74 % schon optimal) | Kosten des Schrankenbeweises |

Startpunkte bleiben immer szenarioeigen; nur das Ziel λ̄ ist über Szenarien gemittelt. Der Achsenabschnitt bleibt die
ObjBound, die Gültigkeit also unverändert. Für S2 speichert jedes Szenario zu jedem Punkt des inneren Modells die
vollen Variablenwerte (dünn besetzt, Schlüssel (x, yobj)); `n_mittel_start` / `n_mittel_start_fehlt` zählen, ob p*
gefunden wurde. Das Zweitmodell wird beim ersten λ̄-MILP eines Szenarios kopiert (Zeit zählt zur λ̄-Phase).

## Instanzen und Ablauf

Die 16 Instanzen der Baselines, je Instanz alle 4 Arme gleichzeitig, 3.600 s, 1 Thread. Zwei Teile zu je 8 Instanzen
(`--teil 1/2`, `2/2`), je höchstens 32 Kerne, nacheinander.

## Prüfgrößen und Regeln

- **Mechanismus S1:** s je Separations-MILP (alle MILPs außer den λ̄-MILPs). Der Verdacht gilt als bestätigt, wenn S1
  dort näher an `lg` liegt als S0 und der Abstand von S0 zu `lg` (Schritt 3: +11 %) mindestens halbiert ist.
- **Mechanismus S2:** s je λ̄-MILP gegen S1 (Schritt 3: 0,39 s); dazu der Anteil gefundener Startpunkte (erwartet 100 %).
- **R1 je Arm** gegen `lg` wie in Schritt 3; Hauptgröße bleibt das SGM-Verhältnis der Zeit bis 1 %.
- **Folge:** Der Arm mit dem kleinsten SGM-Verhältnis unter S0/S1/S2 wird die Grundlage, auf der M2–M4 im nächsten
  Paket neu bewertet werden. Liegen S1 und S2 innerhalb von 3 % SGM-Verhältnis, gilt das einfachere S1.

## Kalibrierung auf dem Mac (02.12.2026, `sslp1_50_40_50`, 900 s, 4 Arme gleichzeitig)

| Arm | Iterationen | Endlücke | Separations-MILPs | s je Separations-MILP | λ̄-MILPs | s je λ̄-MILP | MIP-Start gesetzt / fehlt |
|---|--:|--:|--:|--:|--:|--:|--:|
| `lg` | 411 | 1,65 % | 3.694 | 0,224 | – | – | – |
| `lg_sicher` (S0) | 272 | 2,14 % | 2.217 | 0,275 | 1.049 | 0,236 | – |
| `lg_sicher_g` (S1) | 278 | 2,07 % | 2.109 | 0,292 | 1.068 | 0,225 | – |
| `lg_sicher_gs` (S2) | 294 | 2,15 % | 2.455 | 0,251 | 1.090 | 0,219 | 1.090 / 0 |

Alle Rückgaben 0; in S2 wird der Startpunkt p* immer gefunden. Auf dieser einen Instanz senkt S1 die Kosten je
Separations-MILP **nicht** (0,292 gegen 0,275 s bei S0); S2 senkt sie etwas (0,251 s), und beide verbilligen die
λ̄-MILPs leicht. Die Separations-MILPs der λ̄-Arme bleiben teurer als bei `lg` (0,224 s). Das spricht eher dafür, dass
der Mehrpreis vom Pfad kommt (andere x̂, schwerere MILPs) als vom geteilten Warmstart; eine Instanz auf dem Mac ist
aber kein Beleg. Entscheidend ist der WS08-Lauf über 16 Instanzen.

Tests: `tests/test_lg.py` (11 Tests) prüft die Gültigkeit jeder Masterzeile auch mit S1 und S2, dass p* in S2 immer
im Speicher liegt und dass das Zweitmodell das Separationsmodell nicht verändert.

# Folgelauf: Kontrolle M4 und Kombination M3 + M4 (vorab festgelegt, 02.12.2026)

Anlass: Der Folgelauf Startpunkt hat den Warmstart-Verdacht nicht bestätigt (`AUSWERTUNG_STARTPUNKT.md`); Grundlage
bleibt S0, die Ergebnisse von Schritt 3 gelten. Offen waren dort zwei Punkte: M4 (`_b0.2`, Sieger nach Protokoll) ist
ohne Kontrolle nicht zuzuordnen, weil die Batchgröße auch die eigentliche Separation ändert (Befund 5), und M3
(`_v0.5`, kleinste Zahl an Ausreißern) wurde nicht mit M4 kombiniert. Beschluss des Nutzers (02.12.): beides in einem
Paket.

## Arme (alle mit Startpunkt S0; sonst wie Schritt 3)

| Arm | Inhalt | Rolle |
|---|---|---|
| `lg` | Lbb, β = 5 % | Bezug für R1 (Beschluss 01.12.: Bezug bleibt Lbb mit β = 5 %) |
| `lg_b0.1`, `lg_b0.2` | Lbb, β = 10 / 20 %, ohne λ̄ | Kontrolle: reiner Batcheffekt |
| `lg_sicher_b0.1`, `lg_sicher_b0.2` | M4 wie in Schritt 3 | λ̄-Beitrag bei gleichem Batch |
| `lg_sicher_v0.5` | M3 wie in Schritt 3 | Bezug für die Kombination |
| `lg_sicher_v0.5_b0.1`, `lg_sicher_v0.5_b0.2` | M3 + M4 | Kombination |

Die drei Arme aus Schritt 3 laufen erneut mit, weil Zeiten nur innerhalb eines Laufs vergleichbar sind.

## Instanzen und Ablauf

Die 16 Instanzen der Baselines, je Instanz alle 8 Arme gleichzeitig, 3.600 s, 1 Thread. Drei Teile wie in Schritt 3
(`--teil 1/3`: 6 Instanzen, `2/3` und `3/3`: je 5), je höchstens 48 Kerne, nacheinander.

## Regeln

- **R1 je λ̄-Arm** gegen `lg` wie in Schritt 3.
- **Zuordnung M4:** Batcheffekt = `lg_b<β>` gegen `lg`; λ̄-Beitrag = `lg_sicher_b<β>` gegen `lg_b<β>` (SGM-Verhältnis
  der Zeit bis 1 %, dazu schneller/langsamer je Instanz). Ein Gewinn von M4 gilt nur dann als Gewinn der λ̄-Cuts, wenn
  der λ̄-Beitrag bei gleichem Batch ein SGM-Verhältnis < 1 hat; sonst ist er ein reiner Batcheffekt.
- **Kombination:** `lg_sicher_v0.5_b<β>` gegen `lg` (R1), gegen `lg_b<β>` (λ̄-Beitrag) und gegen `lg_sicher_v0.5`.
- **Sieger für Schritt 4** wie in Schritt 3: kleinstes SGM-Verhältnis zu `lg` unter den λ̄-Armen; ob Schritt 4 ohne
  bestandenes R1 läuft, entscheidet der Nutzer.
- Ist eine Kontrolle `lg_b<β>` schneller als `lg` (SGM-Verhältnis < 1), ist das ein Befund über Lbb selbst. Ob sich
  dann der Bezug (Goldstandard) ändert, entscheidet der Nutzer; es geschieht nicht automatisch.

Bericht: `python -m mittel_cuts.baseline bericht <teil 1> <teil 2> <teil 3>`; die Kontrollen erscheinen dort in der
Tabelle „Gleiche Batchgröße“, nicht unter R1. Rauchtest Mac (`sslp1_20_100_50`, 120 s, 8 Arme gleichzeitig): alle
Rückgaben 0, Bericht vollständig. Tests: `tests/test_lg.py` (12 Tests) prüft die Gültigkeit auch für M3 + M4.

## Nachtrag nach Teil 1: verkürzter Rest (Beschluss des Nutzers, 02.12.2026)

Teil 1 (`20261202-134404_komb_1`, 6 Instanzen × 8 Arme, alle Rückgaben 0; Bericht `laeufe/20261202-134404_komb_1/
ERGEBNIS.md`) beantwortet die Frage nach M4 bereits: Ein größerer Batch allein macht Lbb langsamer (`lg_b0.1` 1,070,
`lg_b0.2` 1,106; 0 von 5 Instanzen schneller), und bei gleichem Batch bringt λ̄ ohne M3 nichts (`lg_sicher_b0.1` 1,007,
`lg_sicher_b0.2` 1,000 gegen die Kontrolle). Die Kombination mit Batch 10 % ist schwächer als mit 20 % (1,091 gegen
0,937 zu `lg`). Diese Aussagen beruhen auf 6 Instanzen.

Offen ist die Kombination `lg_sicher_v0.5_b0.2`: Sie erfüllt R1 auf Teil 1 (0,937), aber nur wegen `sslp1_50_40_50`
(ohne diese Instanz 1,116), und die übrigen 10 Instanzen enthalten die für M3 schweren Fälle (Schritt 3: M3 auf den
übrigen 10 1,186, auf denen von Teil 1 1,083; `sslp2_30_70_50` 3,55). R1 ist über 16 Instanzen festgelegt.

Deshalb laufen statt Teil 2 und 3 mit 8 Armen die **10 übrigen Instanzen in einem Teil mit 4 Armen**: `lg`, `lg_b0.2`,
`lg_sicher_v0.5`, `lg_sicher_v0.5_b0.2` (40 Kerne, etwa 70 min). Die Regeln für diese Arme bleiben unverändert und
werden über alle 16 Instanzen ausgewertet (`bericht <komb_1> <komb_2>`; der Bericht nimmt die Arme, die in beiden
Teilen liefen). Weggelassen: `lg_b0.1`, `lg_sicher_b0.1`, `lg_sicher_b0.2`, `lg_sicher_v0.5_b0.1`.

# Schritt 4: Orakel-PoC λ̄ gegen λ* (vorab festgelegt, 02.12.2026)

Anlass: `AUSWERTUNG_KOMBINATION.md`. `lg_sicher_v0.5_b0.2` (sichere Regel, Top-50 % nach Vorhersage, Batch 20 %)
erfüllt R1 und ist nach Protokoll die Spezifikation für Schritt 4. Frage: Wie viel bringen bessere Steigungen? Das
Orakel liefert die Obergrenze dessen, was ein Netz später erreichen könnte (Plan des Nutzers vom 30.11./01.12.: λ*
bei angehaltener Uhr, möglichst iterativ ab λ̄; Cut-MILP bei laufender Uhr).

## Arme

| Arm | Inhalt |
|---|---|
| `lg` | Bezug, Lbb (β = 5 %) |
| `lg_sicher_v0.5_b0.2` | λ̄-Arm (Sieger aus dem Kombinationslauf) |
| `lg_sicher_v0.5_b0.2_o` | Orakel-Arm: wie der λ̄-Arm, aber das Cut-MILP läuft bei λ* statt λ̄ |

## Orakel-Arm (Code: `sslp_wirte/lg.py`, `mittel_cuts/orakel.py`)

- **Auswahl unverändert:** Kandidaten, sichere Regel und Top-50 % nach der Vorhersage mit λ̄, wie im λ̄-Arm. Das
  Orakel ändert nur die Steigung, nicht, welche Szenarien ein MILP bekommen.
- **λ*-Suche bei angehaltener Uhr:** je ausgewähltem Szenario s am Zustand der λ̄-Phase (Anker x̂, θ̂_s, inneres
  Modell von s) mit `orakel_labels.iterlag_separation`, Start bei λ̄ (neuer optionaler Parameter `start`; ohne ihn
  unverändert). Einstellungen wie die Orakel-Labels: ganzer Raum wie C&L `IterativeLag`, α = 10·‖c‖₁, δ = 0,001,
  Budget 120 s je Suche. Die Suchen einer λ̄-Phase laufen parallel in einem Prozess-Pool; die MILPs des Orakels laufen
  auf eigenen Szenario-Modellen, ihre Lösungen gehen **nicht** ins innere Modell des Wirts (das Orakel liefert nur
  die Steigung).
- **Cut-MILP bei laufender Uhr:** ein MILP bei (λ*, 1) auf dem Szenario-Modell des Wirts, Achsenabschnitt = ObjBound
  (gültig), eingefügt bei Verletzung ≥ tol·(|θ̂_s|+1); seine Lösung geht ins innere Modell wie beim λ̄-Arm. Der
  Orakel-Arm löst also genau so viele λ-MILPs auf der Uhr wie der λ̄-Arm bei gleicher Auswahl.
- Liefert das Orakel kein λ*, bleibt λ̄ (gezählt als `n_orakel_ohne`).
- Uhr: Zeitlimit und Zeitstempel ohne Orakelzeit (`zeiten["orakel"]`); `wandzeit` im Ergebnis.

## Kalibrierung auf dem Mac (02.12.2026, `sslp1_50_40_50`, 900 s Wirtszeit, Pool 4, 3 Arme gleichzeitig)

| Arm | Iterationen | Abbruch | Zeit bis 1 % | Endlücke | λ-MILPs | s je λ-MILP | Wandzeit |
|---|--:|---|--:|--:|--:|--:|--:|
| `lg` | 274 | zeit (900 s) | – | 2,07 % | – | – | 901 s |
| `lg_sicher_v0.5_b0.2` | 43 | zeit (900 s) | – | 2,08 % | 327 | 0,32 | 901 s |
| `lg_sicher_v0.5_b0.2_o` | 108 | kein_cut (604 s) | **409 s** | **0,79 %** | 136 | 1,08 | 2.058 s |

136 λ*-Suchen, alle mit λ*; im Median 29 s und 86 MILPs je Suche (Quantile 75/90/95 %: 41/60/93 s; 6 am Budget).
Der Start bei λ̄ spart gegenüber dem Kaltstart nichts (Orakel-Online 30.11. auf derselben Instanz: 32 s, 63 MILPs).
Die λ*-Cuts sind im Median 1,65-mal so verletzt wie die Vorhersage für λ̄ (obere Schranke des λ̄-Cuts). Fast alle
Suchen fallen in die ersten 9 Iterationen (5–20 je Phase); danach lässt die sichere Regel kaum noch Kandidaten durch.
Ein λ*-MILP kostet auf der Uhr gut dreimal so viel wie ein λ̄-MILP (1,08 gegen 0,32 s). Eine Instanz, und zwar eine,
auf der `lg` stecken bleibt: kein Beleg, aber ein deutliches Signal.

## Instanzen, Ablauf, Regeln

- Die 16 Instanzen der Baselines, 3.600 s Wirtszeit, je Instanz alle 3 Arme gleichzeitig, Pool 10 je Orakel-Arm.
  Vier Teile zu je 4 Instanzen (`--teil i/4`), je höchstens 4 × (3 + 10) = 52 Prozesse, nacheinander. Dauer je Teil
  etwa 1,5–3 h (Wirtszeit ≤ 1 h plus Orakelzeit), gesamt etwa 6–10 h.
- **Hauptgröße:** SGM der Wirtszeit bis 1 % wie bisher; Bezug für R1 bleibt `lg`.
- **Regel O1 (Lohnt ein Netz?):** Der Orakel-Arm ist gegen den λ̄-Arm im SGM-Verhältnis ≤ 0,90 (mindestens 10 %
  schneller) und auf keiner Instanz langsamer als 1,25. Dann folgt Schritt 5 (Störungstest, dann Netz); sonst bringen
  bessere Steigungen auf der Uhr zu wenig, und die Linie endet mit dem λ̄-Arm.
- Nebengrößen: Orakel-Arm gegen `lg` (Obergrenze gegen den Goldstandard, R1-Tabelle), MILPs bis 1 %, Endlücke,
  s je λ-MILP, Verletzung bei λ* gegen Vorhersage für λ̄, Orakelzeit und Wandzeit.

# Schritt 4b: Orakel für alle unbearbeiteten Szenarien (vorab festgelegt, 03.12.2026)

Anlass: `AUSWERTUNG_ORAKEL.md`. O1 ist nicht erfüllt, das Ergebnis gilt (Entscheidung des Nutzers). Der Nutzer hat
einen Konstruktionsfehler im Orakel-Arm von Schritt 4 bemerkt: Dort wählt λ̄ die Szenarien aus (sichere Regel und
Top-50 % nach der Vorhersage für λ̄), und λ* ersetzt nur die Steigung. Das spätere Verfahren mit Netz wählt aber nach
der Vorhersage für die Steigung des Netzes. Ein Orakel-Arm, der die Obergrenze für dieses Verfahren zeigen soll, muss
deshalb auch nach der Vorhersage für λ* auswählen. Die Stillstandsfrage (Nachtrag in `AUSWERTUNG_ORAKEL.md`) ist
zurückgestellt; der Wirt bleibt unverändert, die λ̄-Phase läuft also weiterhin nur nach einem direkten Cut.

## Arme

| Arm | Inhalt | Instanzen |
|---|---|---|
| `lg` | Bezug, Lbb (β = 5 %) | 16 |
| `lg_sicher_v0.5_b0.2` | λ̄-Arm | 16 |
| `lg_sicher_v0.5_b0.2_oa` | Orakel für alle (σ = 0) | 16 |
| `lg_sicher_v0.5_b0.2_oa_s0.1` | wie `_oa`, λ* gestört mit σ = 0,1 | 4 Testinstanzen |
| `lg_sicher_v0.5_b0.2_oa_s0.3` | wie `_oa`, λ* gestört mit σ = 0,3 | 4 Testinstanzen |

## Orakel für alle (Code: `sslp_wirte/lg.py`, `orakel_auswahl = "alle"`; `mittel_cuts/orakel.py`)

- In jeder λ̄-Phase sucht das Orakel λ* für **jedes** unbearbeitete Szenario. Die Suche ist dieselbe wie in Schritt 4:
  Start bei λ̄, ganzer Raum, α = 10·‖c‖₁, δ = 0,001, Budget 120 s, angehaltene Uhr.
- **Vorhersage, sichere Regel und Top-50 %** laufen wie im λ̄-Arm, aber mit der Steigung des Orakels:
  ĥ_s = min_p(λ*ᵀx_p + y_p) − λ*ᵀx̂ − θ̂_s aus dem inneren Modell. Die echte Verletzung aus der Suche wird bewusst
  nicht verwendet, denn ein Netz kennt sie später auch nicht. Liefert das Orakel kein λ*, gilt λ̄ mit seiner
  Vorhersage.
- Cut-MILP bei λ* auf der Uhr wie in Schritt 4; Achsenabschnitt ObjBound, also gültig.
- **Störung** (σ > 0): Das Orakel liefert λ' mit slog(λ'·sk) = slog(λ*·sk) + σ·z je Standort, sk = m/max(|θ̂_s|, 1),
  z ~ N(0, 1). z ist fest je (Instanz, Orakelaufruf, s) gezogen, für alle σ gleich. Das ist dieselbe Störung wie im
  Robustheitslauf von NRLS (`netz_sslp/orakel_online.py`, Zusammenfassung 2.5.6).
- Der alte Orakel-Arm `_o` bleibt unverändert und ist bitgleich geprüft.

## Ablauf (WS08, `mittel_cuts/nacht_4b.py`, ohne Zwischenfreigabe)

- **Teil A zuerst:** die 4 Testinstanzen × 5 Arme, je Instanz ein Lauf. Pool je Orakel-Arm nach geschätzten Kosten:
  `sslp1_50_40_50` 10, `sslp2_30_70_50` 5, `sslp3_40_50_50` 4, `sslp1_20_100_50` 2, zusammen 63 Prozesse plus Wirte.
  Geschätzte Dauer etwa 4–5 h. Danach Bericht `laeufe/ERGEBNIS_o4b_teilA.md` und ein lokaler Commit; gepusht wird
  durch die Sitzung bzw. den Nutzer, während Teil B weiterläuft.
- **Teil B direkt danach:** die 12 Instanzen mit |S| = 200 × 3 Arme, teuerste zuerst, 6 gleichzeitig, Pool 8.
  Geschätzt etwa 16–20 h. Danach Gesamtbericht `laeufe/ERGEBNIS_o4b_gesamt.md` und ein zweiter lokaler Commit.
- Die Schätzungen beruhen auf Kandidaten × mittlerer Suchzeit aus Schritt 4 (zusammen etwa 880 CPU-h für σ = 0,
  dazu etwa 150 CPU-h für die beiden σ-Arme). Weil sich die Bahnen ändern, ist ±30 % möglich.

## Regeln

- **O1 (wie Schritt 4, auf allen 16 Instanzen):** `_oa` gegen den λ̄-Arm: SGM-Verhältnis der Zeit bis 1 % ≤ 0,90 und
  kein Einzelverhältnis > 1,25. Dann folgt Schritt 5 (Netz). Der Bericht nach Teil A zeigt O1 nur als Zwischenstand
  auf 4 Instanzen.
- **S1 (Robustheit, auf den 4 Testinstanzen):** `_oa_s0.1` gegen den λ̄-Arm: SGM-Verhältnis ≤ 0,90 und auf
  mindestens 3 von 4 Instanzen schneller. Analog zur Gewinnregel des NRLS-Robustheitslaufs (2.5.9), aber mit dem
  Maßstab von O1. σ = 0,3 wird beschreibend berichtet. Ergebnis: größte geprüfte Störung, bei der S1 noch gilt
  (σ_max zwischen den Stufen).
- Nebengrößen wie in Schritt 4. Zusätzlich: Vergleich `_oa` gegen `_o` aus Schritt 4. Das ist nur beschreibend,
  denn es sind verschiedene Läufe mit anderer Last. Es zeigt, wie viel die Auswahl nach λ* gegenüber der Auswahl nach
  λ̄ ausmacht.

## Nachtrag 04.12.2026: Neulauf Teil A (Nutzerentscheid)

- **Anlass:** Teil A lief zuerst im Reihungslauf mit (`reihung/laeufe/20261203-232550_reihung`). Der brach nach 11,2 h
  ab; die σ-Arme (`_oa_s0.1`, `_oa_s0.3`) sind dort unvollständig. Dazu war die WS08 überbelegt: `lg` und der λ̄-Arm
  endeten früh unter hoher Last, die Orakel-Arme später unter geringerer. Das verzerrt Verhältnisse auf der Wirtsuhr,
  vermutlich zugunsten der Orakel-Arme.
- **Entscheidung des Nutzers:** Teil A wird ganz neu gerechnet. Alle 5 Arme starten je Instanz gleichzeitig, mit
  größeren Pools nach den gemessenen Orakelkosten des σ = 0-Arms (CPU-h je Arm 9,2 / 7,1 / 4,8 / 2,6; Pool 7 / 6 / 4 / 3
  für `sslp1_50_40_50` / `sslp2_30_70_50` / `sslp3_40_50_50` / `sslp1_20_100_50`). Er läuft nach dem Vergleichslauf
  des Reihungsverfahrens. Die Poolgröße ändert nur die Wandzeit; der Pfad ist deterministisch (im Reihungslauf
  geprüft).
- **Auswertung:** O1-Zwischenstand und S1 werden aus dem Neulauf bestimmt. Die Werte aus dem Reihungslauf
  (`_oa` gegen λ̄ 0,594 auf 4 Instanzen) gelten nur noch als Vorab-Signal. Teil B bleibt zurückgestellt bis zur
  Freigabe durch den Nutzer.
- **Wiederanlauf (README-Regel 04.12.2026):** Jeder Orakel-Arm schreibt jeden Orakelaufruf sofort als Zeile nach
  `orakel_cache.jsonl`: die ungestörten Ergebnisse und eine Prüfsumme der Eingaben (Anker, θ̂, inneres Modell, λ̄).
  Jeder Arm des L&G-Wirts schreibt dazu `verlauf.jsonl` je Iteration; die Rückgaben stehen fortlaufend in
  `meta.json`, die Ausgabe ist ungepuffert. Nach einem Abbruch rechnet `nacht_4b --fortsetzen` die unfertigen Arme
  von vorn. Das Orakel antwortet dann aus dem Cache, solange die Prüfsumme stimmt. Der Wirt ist deterministisch, der
  Pfad ist also derselbe, und jeder Treffer weist das nach. Verloren geht nur die Wirtszeit (≤ 1 h); fast die ganze
  Wandzeit steckt im Orakel.

  Verworfen wurde ein Meilenstein mit dem vollen Zustand (Cut-Protokoll, Basis des Masters, MIP-Starts): Im Test auf
  dem Mac wich nach dem Neuaufbau die Masterschranke in der 14. Stelle ab, danach lief der Pfad auseinander. Ohne
  Wiederanlauf-Schalter bleibt der Wirt bitgleich, das betrifft auch Aufrufe aus dem Reihungsverfahren. Der Cache
  ist zugleich ein Satz von λ*-Labels.

## Ergebnis Teil A (05.12.2026)

Auswertung `AUSWERTUNG_ORAKEL_ALLE.md`, Bericht `laeufe/ERGEBNIS_o4b_teilA.md`. O1 (Zwischenstand, 4 Instanzen):
`_oa` gegen λ̄-Arm 0,574, 4/4 schneller, erfüllt. **S1 nicht erfüllt:** `_oa_s0.1` gegen λ̄-Arm 1,199 (gegen `lg`
1,007), σ_max < 0,1. Ursache: Bei gestörtem λ erreicht die echte Verletzung im Median nur 35 % der Vorhersage
(σ = 0,3: 4 %), und es gibt keinen Korrekturschritt. Teil B bleibt zurückgestellt.
