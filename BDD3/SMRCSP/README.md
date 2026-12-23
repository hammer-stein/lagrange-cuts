# SMRCSP – Vorprüfung V1–V3 (ab 18.12.2026)

Gehört zu `today/smrcsp-pruefung.md` und `today/plan-nlrb-neue-probleme.md` (Teil B). Frage: Ist Lagrange auf
SMRCSP Stand der Technik, also besser als Benders mit Integer-L-Shaped **und** als Gurobi auf der erweiterten Form?

## Inhalt

| Datei | Inhalt |
|---|---|
| `smrcsp/daten.py` | Instanz und Generator nach Deng & Xie (arXiv 2411.01229 v2, Abschnitt 5.1), Annahmen in `ANNAHMEN` |
| `smrcsp/cl_klasse.py` | SMRCSP als Problemklasse im **Originalcode von Chen & Luedtke** (`BDD3/SSLP/daten/chen_luedtke/master.py`, unverändert), gebaut wie `sslpMaster.py` |
| `smrcsp/ef.py` | erweiterte Form mit Gurobi |
| `smrcsp/auftrag.py` | ein Auftrag (`lbc`, `bbc`, `ef`) im eigenen Ordner, Ergebnis in `ergebnis.json` |
| `smrcsp/lauf.py` | Suite anlegen, verschränkt parallel ausführen, `ERGEBNIS.md` |
| `smrcsp/dx.py` | Nachbau der Arme **L, B, SB, R von Deng & Xie** (Abschnitte 3 und 5.1): Kelley-Wurzel, Lazy-Callback, Stren-LP; offene Lesarten als Schalter (`Lesart`) |
| `smrcsp/r1.py` | Lauf R1: Lesarten (muster, muster_m, stern, stern_m) × Arme auf den Klassen mit \|J\| = 5, K-Schätzung über die EF, Auswertung nach der vorab festgelegten Regel (`R1.md`, `r1.json`) |
| `smrcsp/paket.py` | **WS08-Gesamtpaket Teil 1** (S0 Bestand, S1a K-Wahl, S1b Arme auf Tab. 2, S1G Größenwahl und Gate, S2 Eichung RLS): Aufträge, Regeln, Urteile, Stand und Protokoll (`PAKET_PLAN.md`, `AUFTRAG_PAKET.md`) |
| `tests/test_paket.py` | jede Zeile der Entscheidungstabellen des Pakets auf künstlichen Ergebnissen |
| `smrcsp/wirt.py` | **Paket C:** SMRCSP als Wirt im Nachbau-Kern `sslp_wirte` (Kopie und Master mit den Nebenbedingungen der ersten Stufe, Rekurs-MILP/-LP, B&C wie `BendersBnC`); RLS\* und NLrb im selben Wirt |
| `smrcsp/merkmale.py` | Paket C: 26 Merkmalsspalten wie SSLP (A/B problemeigen, C/D wörtlich) |
| `smrcsp/k4.py` | Paket C: Prüfung [K4], Nachbau-RLS\* gegen C&L-Original `lbc` bitgleich je Runde |
| `smrcsp/training.py`, `smrcsp/paket_c.py` | Paket C: y\*, Lernpfade und Netze über `netz_sslp.kette`; S3 Freigabe, S4 Einfrieren, Hauptlauf (`AUFTRAG_PAKET_C.md`) |
| `tests/test_wirt.py` | Paket C: Lagrange exakt, Benders gültig, alle Masterzeilen von RLS\* und NLrb gültig (Aufzählung), Optimum = EF, Merkmale |
| `tests/test_dx.py` | R0: Stren-LP an Beispiel 3.5 exakt, Gültigkeit aller L-, B-, SB- und R-Cuts in 8 Lesarten auf 3 Kleininstanzen, Optimum aller Arme = EF |
| `tests/test_klein.py` | Gültigkeit aller Masterzeilen nach RstrMIP (alle zulässigen x aufgezählt, z im ungünstigsten Fall) und gleiches Optimum von LBC, BBC und erweiterter Form |

Umgebung: `../SSLP/.venv-g10` (Gurobi 10.0.3), wie alle C&L-Läufe auf SSLP.

```bash
cd BDD3/SMRCSP
../SSLP/.venv-g10/bin/python -m pytest -q
../SSLP/.venv-g10/bin/python -m smrcsp.lauf --klassen 7,5,10,10 7,5,10,100 7,10,10,10 7,10,10,100 \
    --saaten 1 2 --verfahren lbc bbc ef --zeit 3600 --parallel 4 --label v2v3
../SSLP/.venv-g10/bin/python -m smrcsp.lauf --auswerten ergebnisse/<suite>
# R1 (Nachbau Deng & Xie): Suite anlegen, starten, auswerten
../SSLP/.venv-g10/bin/python -m smrcsp.r1 anlegen --zeit 600
../SSLP/.venv-g10/bin/python -m smrcsp.r1 starten ergebnisse/<suite> --parallel 4
../SSLP/.venv-g10/bin/python -m smrcsp.r1 auswerten ergebnisse/<suite>
# Pausieren: nur den Steuerprozess (smrcsp.r1 starten / smrcsp.lauf) beenden, laufende Aufträge laufen zu Ende;
# fortsetzen überspringt fertige Aufträge (status ok und ergebnis.json)
../SSLP/.venv-g10/bin/python -m smrcsp.r1 starten ergebnisse/<suite> --parallel 4 --fortsetzen
../SSLP/.venv-g10/bin/python -m smrcsp.lauf --fortsetzen ergebnisse/<suite> --parallel 4
```

## Verfahren

| Kurzname | Inhalt | Bezug |
|---|---|---|
| `lbc` | RLS: RstrMIP (δ = 0,5, K = 10, Frühabbruch), dann Branch-and-Cut; Parameter wie LBC in C&L Tab. 2 | Hauptbezug (fest etabliert) |
| `bbc` | Benders (Level-Methode) + Integer-L-Shaped im Branch-and-Cut, wie BBC bei C&L | entspricht B bei Deng & Xie |
| `ef` | erweiterte Form, Gurobi-Standard | Kontext außerhalb der Lagrange-Familie |

Gemeinsam: ein Thread (`gurobi.env`), Gurobi-Standard-MIPGap 1e-4 (= 0,01 % wie bei Deng & Xie), Zeitgrenze je
Auftrag. Die Lücke in `ERGEBNIS.md` ist wie bei Deng & Xie (UB − LB)/|LB|.

## Festlegungen

1. **Originalcode unverändert.** `cl_klasse.SMRCSPinst` liefert nur die problemabhängigen Teile (Unterprobleme,
   Benders-LP, Rekurs, B&C); RstrMIP und Level-Methode kommen aus `master.py`.
2. **Erste Stufe = (x, z).** z (Erweiterung in 1..T0) geht nicht in die zweite Stufe ein, steht aber mit den
   Nebenbedingungen der ersten Stufe in jeder Kopie (Zuordnung je Job, Kapazität in 1..T0).
3. **Integer-L-Shaped** nur über x, mit Q_s-Untergrenze Σ_b a_b^s·(T0 + p_b) (frühester Start, keine Erweiterung).
4. **Daten in float64** (im SSLP-Leser von C&L float32); damit rechnet das Original auch unter NumPy 2 in float64.
5. **Annahmen zum Generator** (Deng & Xie schweigen): K = 3 Ressourcenklassen, ρ je Klasse k gezogen,
   T0 = ⌈0,25·T⌉, R_k ungerundet. K wird ersetzt, sobald Keller & Bayraksan (IIE Trans. 2010) vorliegt.

## Prüfungen (18.12.2026)

- `pytest`: 2 Tests bestanden (Instanz 3/3/6/4, K = 2): alle Masterzeilen gültig; Optimum LBC = BBC = EF = 75,5.
- Rauchtest `ergebnisse/20261218-114913_rauchtest` (Klasse 5/5/10/10, Saat 1, 120 s, je 1 Thread, 3 parallel):
  alle drei mit Optimum 224,5; **EF 0,2 s**, LBC 2,0 s, BBC 15,2 s (2.945 Knoten). Erstes Zeichen dafür, dass die
  erweiterte Form auf diesen Größen sehr schnell ist (bei Deng & Xie fehlt dieser Vergleich).

## Nachbau Deng & Xie: R0 (18.12.2026)

Plan und Herleitung: `today/plan-smrcsp-dx-rls-nlrb.md`, Abschnitt 1. Vorzeichen im Paper zweimal verdruckt
(π̂ = (Q − L)χ, −χρ im Stren-LP, Dominanz diag(χ)η ≤ 0); unser Stren-LP trifft Beispiel 3.5 exakt.

`pytest tests/test_dx.py`: 39 Tests bestanden (Gültigkeit 4.032 Cuts je Lesart auf der größten Kleininstanz, keine
Verletzung; Optimum aller Arme in Single- und Multi-Cut = EF).

Rauchklasse 5/5/10/10, Saat 1, K = 3 (Optimum 224,5), Single-Cut, 1 Thread, Zeit in s / Knoten, 120 s Grenze:

| Lesart | L | B | SB | R |
|---|---|---|---|---|
| wörtlich: Cuts über (x, z), L analytisch | > 120 (Lücke 133 %) | > 120 | 46,2 / 1.375 | > 120 |
| Cuts über x | 5,9 / 2.326 | 9,4 / 2.237 | 21,5 / 553 | 15,2 / 2.238 (jedes Stren-LP mit Box) |
| x, feste Variablen raus | | | | 11,8 / 2.194 |
| x, feste raus, Zielschnitt | | | | 11,0 / 1.631 |
| x, feste raus, Zielschnitt, **L = L\* für alle** | 2,2 / 548 | 3,6 / 548 | 22,4 / 558 | 4,6 / 531 |
| x, feste raus, Zielschnitt, **L\* nur für R** („Muster D&X“) | 5,9 / 2.326 | 9,4 / 2.237 | 21,5 / 553 | 4,9 / 531 |
| Deng & Xie Tab. 2, 5/5/10/10 (deren Instanz) | 5,7 / 1.570 | 7,0 / 1.794 | 8,4 / 422 | 3,7 / 428 |

Befunde:
1. **Cuts über (x, z) sind nicht lebensfähig.** Q_s hängt nicht von z ab, der Master weicht über z aus (tausende
   MIPSOL mit gleichem x). Deng & Xie haben ihr L in 5,7 s gelöst, also über x geschnitten.
2. **Feste Variablen:** Ein Job mit p_j = T hat nur einen Start, X ist dann nicht volldimensional und das Stren-LP
   immer unbeschränkt (Strahl auf genau dieser Variablen). Nach Abschnitt 3.4 hilft dann die Box; die Fußnote zu
   Strategie 1 (η im Nullraum der affinen Hülle) entspricht `feste=True`.
3. **Big-M macht das Rekurs-LP schwach:** Q_LP(x̂) ≈ 55 gegen Q(x̂) ≈ 250, analytisches L ≈ 36, L\* = min_x Q_s ≈
   211–224. Mit L = L\* bringt das Stren-LP **nichts** über den L-Shaped-Cut hinaus (0 von 1.008 Cuts strikt
   stärker); der Gewinn von R kommt dann ganz aus L\* (Zielschnitt und Masterschranke θ_s ≥ L_s\*).
4. Das **Muster von Tab. 2** (R mit etwa den Knoten von SB, L und B 3–4 mal so viele) entsteht nur, wenn R mit L\*
   arbeitet und L, B, SB mit einer schwachen Schranke. Mit L\* für alle ist L der schnellste Arm.

## WS08-Paket Teil 1 (19.12.2026)

Plan und Regeln: `PAKET_PLAN.md`; Auftrag für Claude auf der WS08: `AUFTRAG_PAKET.md`. Der Mac-Lauf R1 ist durch S1
ersetzt (`PAKET_PLAN.md` Abschnitt 0).

```bash
../SSLP/.venv-g10/bin/python -m smrcsp.paket alle                 # S0 → S2, hält an jedem Halt und nach S2
../SSLP/.venv-g10/bin/python -m smrcsp.paket s1b                  # eine Stufe (fortsetzbar)
../SSLP/.venv-g10/bin/python -m smrcsp.paket auswerten s1b        # nur auswerten
../SSLP/.venv-g10/bin/python -m smrcsp.paket alle --rauch --ohne-gate   # Kleinform aller Stufen (Mac-Rauchtest)
```

Änderungen am Bestand dafür (Verhalten der bisherigen Läufe unverändert):
- `lauf.py`: Python der Aufträge = Python des Steuerprozesses (auch unter Windows), `PYTHONUTF8=1` für die
  Unterprozesse, `frist` (Budget einer Stufe: danach startet kein Auftrag mehr).
- `auftrag.py`: RLS-Kandidaten `lbc-K<k>-d<δ>`; `status.json` mit Spitzenspeicher und SHA-256 der Instanz.

Probe zur Größenwahl (Mac, 19.12., Saat 1, 300 s, `ergebnisse/*_probe_s1g`): 10/10/10/100 – RLS und EF am Limit
(Lücke 22 % bzw. 25 %); 10/20/20/100 – RLS 150 s an der Wurzel gelöst, EF am Limit (5,3 %). Spitzenspeicher je Auftrag
100–270 MB. Die Schwierigkeit wächst also nicht gleichmäßig mit der Größe; die Regel in S1G wählt nach der
gemessenen RLS-Zeit.

Rauchtest auf dem Mac (19.12., 21:25–21:55, `paket alle --rauch --ohne-gate`, P = 4, Ordner `ergebnisse/paket_rauch`,
nicht im Repo): alle Stufen mit Rückgabe 0, kein Auftrag mit Fehler, Urteile S0 ok, S1A K = 3, S1B ok (Muster nicht
getroffen, 2 Saaten), S1G, S2 ok (Zusatzrunde ausgelöst und gerechnet). Befund: Die Rückfallregel der Größenwahl wählte
eine Klasse, in der RLS nicht löst (zensierter Median nahe am Band). Behoben vor jedem echten Lauf: Es zählen nur
Klassen, in denen RLS mindestens die Hälfte löst (Test `test_s1g_zensierte_klasse_nicht_gewaehlt`); nachgerechnet wählt
S1G im Rauchtest 10/20/10/100 (RLS 23 s, BBC und EF am Limit von 120 s).

## Paket C (22.12.2026): Wirt im Kern, NLrb, S3/S4

Auftrag für die WS08: `AUFTRAG_PAKET_C.md`. Neu: `smrcsp/wirt.py`, `merkmale.py`, `k4.py`, `training.py`,
`paket_c.py`, `tests/test_wirt.py`; im Kern nur der Name `smrcsp_…` im Problem-Adapter und der Haken `master_bauen`
(Master mit Nebenbedingungen der ersten Stufe auch beim Wiederaufbau in `netz_sslp/hoehe.py`; CFL-S nutzt ihn mit).

Geprüft auf dem Mac:
- `pytest`: `tests/test_wirt.py` 5/5 (Lagrange exakt gegen Aufzählung, Benders gültig, alle Masterzeilen von RLS\*
  und NLrb gültig, B&C = EF, Merkmale/Adapter).
- [K4] lokal (`python -m smrcsp.k4 --lokal`): 3/3 Kleinstinstanzen bitgleich (LB, Cuts, Unterprobleme je Runde;
  B&C-Wert gleich).
- Orakel-Normierung: Mit α = 10·‖c‖₁ (SSLP-Wert, ≈ 5.000) entartet das Orakel: Die Kopie enthält die Nebenbedingungen
  der ersten Stufe, der Masteranker liegt meist nicht in conv(X₁), das volle Lagrange-Dual ist dann unbeschränkt und
  die Suche läuft auf π0 → 0 (‖λ‖₁ ≈ 10¹¹, zentriertes LP unbeschränkt). Mit α = 1 (wie RLS\*, Plan) läuft alles.
  Vermutlich dieselbe Ursache wie beim offenen CFL-S-Fehler (`cap134-b3__nlrb_orakel`).
- Skalen- und Label-Check auf Probepfaden (10/20/10/100, s1001/s1004/s1007, je ≤ 15 min Wand): zwei Regime. In
  Durchlauf 1–2 ist λ\* = 0 (flacher Cut L\*_s = min Q_s, die Lücke wird ganz aus L\* geschlossen); ab Durchlauf 3 auf
  schweren Instanzen echte λ\* (85–99 % der Zustände, ‖λ‖₁ Median 12–32, U ≈ 1 wie bei SSLP). Entartete Labels
  (‖λ‖₁ > 10⁴, π0 → 0) < 1 % der Zustände, von u-Kappe (8) und Klemmen abgefangen; keine NaN, keine konstanten
  Merkmalsspalten außer Familie D zu Beginn. Leichte Instanzen (s1001: RLS\* 20 s) liefern fast nur λ\* = 0.
- Datenumfang: 12 Lerninstanzen wie geplant (1001–1012, Prüfmenge 1009–1012 = 2 leichte + 2 schwere). Screening mit
  RLS\* 300 s: 6 leicht (≤ 63 s), 6 schwer (ungelöst). Leichte Pfade enden selbst nach wenigen Minuten (~700
  Zustände), schwere laufen bis an die Wandgrenze (Orakel 10–50× teurer als die Wirtsuhr; 489–879 Zustände in
  15 min). Erwartet: deutlich mehr als bei SSLP (22.797), Engpass ist die Wandzeit der Aufnahme (bis 12 h), nicht die
  Menge. Keine Änderung der Kettenregeln.
- y\*: EF weist auf dieser Klasse in 3600 s nur 5/24 Optima nach (S2), RLS\* 14/24 → y\* = bester Punkt von RLS\* +
  B&C (7200 s) mit exakter Gegenprobe, Lücke protokolliert.
- Rauchtest aller Stufen (`SMRCSP_RAUCH=1`, 5/5/10/10, Mac): Training (3 Pfade, 917 Zustände, Zwilling, T2/T7 ok),
  S3 (Faktor 3,5 mit Ein-Epochen-Netz → `halt`, erwartet; gleiche B&C-Werte), S4 (Freigabe nur im Rauchordner künstlich
  gesetzt: Einfrieren, Orakel-Wechsel an allen Phasenenden, `bereit … HALT`), Hauptlauf-Auswertung.

### Umbau 23.12.2026 (Nutzerentscheid): Kette ohne Halt, Orakel vorbereitet, Rückfall

- **Kette:** `paket_c kette` = S3 → (frei) S4 → Hauptlauf auf T ohne Halt (Zustimmung des Nutzers vorab unter der
  Bedingung S3 frei und S4 bestanden). **Kein Orakel-Wechsel in Paket C**, auch nicht im Hauptlauf.
- **Orakel vorbereitet (Variante a):** Im Hauptlauf läuft die Wurzel bis zum eigenen Ende (RLS\* ohne Frühabbruch,
  NLrb ohne Paper-Stopp); der Paper-Stand wird nachträglich mit derselben Regel bestimmt (bis dorthin bitgleich mit
  einem Lauf mit Stopp) und nur dort ein B&C gerechnet. Je Auftrag bleiben `cuts.npz` und `wurzel.json` (alle
  Phasenenden mit Uhr, Zeilenzahl, LB). `paket_c orakel` (nur auf Nutzerwort) rechnet daran die übrigen B&C mit der
  Paper-Gesamtzeit als erster Kappe. Variante b (Wurzel ab Paper-Stand fortsetzen) verworfen: Reihungsgedächtnis,
  Netzvorschläge und RstrMIP-Zustand stecken nicht in den Masterzeilen.
- **Rückfall `ersatz`** (vorbereitet, Standard aus): Weiche der zentrierten Suche (`sslp_wirte/zentriert.py`,
  Schlüsselwort `null_ersatzskala` von `reihung_lag`; bewusst kein Feld von `KonfigR`, damit gespeicherte Aufträge
  laufender Pakete gleich bleiben). Bei ‖λ'‖₁ = 0 werden die Richtungen mit S_ref = Mittel der ‖d_b‖₁ der Basis statt
  mit 0 skaliert. Probe im Seitenchat: SSLP gen1_10_30_20 bitgleich; SMRCSP mit Null-Vorschlag (600 s) s1004 LB
  302,45 → 304,455 (= RLS\*-Wurzel, aber 430 s statt 113 s), s1007 381,76 → 382,685 (43 s statt 26 s). Offen:
  Schwelle 1e-12 fängt nur exakte Nullen; wo λ\* = 0 richtig ist (Durchlauf 1–2), kann die Weiche Zeit kosten.
  Nach `URTEIL S3 halt`: `paket_c probe --variante ersatz` (4 schwächste E-Instanzen), bei überzeugender Probe
  `paket_c kette --variante ersatz` (höchstens ein erneutes S3, Regeln unverändert; Ablauf `AUFTRAG_PAKET_C.md`
  Block 4).
- Rauchtest 23.12. (`SMRCSP_RAUCH=1`, Mac): Training (14 min) → `kette` (S3 frei – Tor im Rauch nur mechanisch –,
  S4 bereit, Hauptlauf Paper-Regel, gleiche B&C-Werte) → `orakel` ab gespeichertem Stand (6 min) → Kopie mit
  `probe --variante ersatz` und `kette --variante ersatz` (S3, S4, Hauptlauf mit eingefrorener Variante). Abgleich des
  Orakel-Schritts gegen einen durchgehenden Orakel-Lauf (alter Treiber): Wurzelpfad, Stände und Paper-Index gleich,
  jeder B&C, der innerhalb der Kappe fertig wird, bitgleich (Wert, Knoten); Unterschiede nur bei B&C, die an der
  Uhr abbrechen. Die Weiche feuerte im Rauchtest nie (Netzvorschläge nie exakt 0, Pfade mit und ohne Weiche gleich):
  Bestätigt den offenen Punkt Schwelle; im Rückfall erst prüfen, wie oft ‖λ'‖₁ ≈ 0 auf E vorkommt.
- Tests 23.12.: SMRCSP 67 (neu: Gültigkeit und Optimum mit eingeschalteter Weiche), SSLP 28, CFL-S 19; SSLP-Abgleich
  gen1_10_30_20 (NLrb C1 und RLS mit Orakel) mit Weiche aus bitgleich bis auf Zeitfelder, NLrb mit Weiche an ebenso.
- Zeitvergleich Nachbau-RLS\* gegen C&L-Original `lbc` (23.12., Mac, 10/20/10/100, s1001/s1004/s1007, je 600 s, drei
  Instanzen gleichzeitig): Pfade bitgleich (je 4 Runden); Uhr der letzten gemeinsamen Runde Original/Nachbau
  12,2/11,7 s, 71,1/66,6 s, 13,6/13,8 s (Nachbau 0,93–1,03×); Gesamtzeit gelöster Läufe 23,3/22,7 s und 268,5/265,0 s
  mit gleichem B&C-Wert. Anders als auf SNIP (dort Nachbau ≈ 3× langsamer) ist der Zeitbezug RLS\* hier nicht
  verzerrt. Dabei gefunden: [K4] verglich B&C-Werte auch ungelöster Bäume (am Limit ist ObjVal beim Original der
  beste Punkt, beim Nachbau der Masterwert) und meldete auf s1004 grundlos „nein“; jetzt nur, wenn beide gelöst sind.
