# Plan: Bauform-Lauf U-B und Schlusslauf (17.12.2026)

Vom Nutzer beschlossen (Nebenchat „RLS-Begünstigung durch Orakel-Switch“ und Hauptchat, 17.12.):
- **Ein Paket** mit Stufe 1+2, Stufe 3 und Schlusslauf, die automatisch nacheinander laufen. Die Entscheide zwischen den Stufen trifft das Paket selbst nach den Regeln unten, ohne Halt.
- **In jeder Stufe entscheidet die Paper-Regel.** Das Orakel läuft nur im Schlusslauf zusätzlich mit.

Leitprinzip: erst vereinfachen, dann nur ergänzen, was nachweislich trägt. Bei Gleichstand gewinnt die einfachere Form.

Treiber: `netz_sslp/bauform.py`. Online-Läufe: `gesamtzeit/lauf.py`, Stufe 8 (Bauform) und Stufe 9 (Schluss). Orakel: `gesamtzeit/orakel_staende.py --frisch`.

## 1. Varianten (Stufe 1+2, ein Lauf, 2 × 2)

Alle Varianten haben dasselbe Ziel wie U-B in Nachtlauf 2:
- soft-min, τ 0,05, Zufallsstart;
- Training mit Nachschärfen, Durchgang 1 (lernt auf 8 Instanzen, prüft auf PRUEF4) und Durchgang 2 (alle 12, Endmodell);
- Rundenregel wie in Nachtlauf 2;
- gleiche Lerndaten.

| Variante | Netz | Verlauf (Typ 4a) | Zelle / Netzart |
|---|---|---|---|
| A | mit Attention | nein | U-B05 / szen (= heutiges U-B, neu trainiert) |
| B | mit Attention | ja | U-B05h / szen |
| C | ohne Attention | nein | U-B05 / szen0 |
| D | ohne Attention | ja | U-B05h / szen0 |

- **Typ 4a:** vier zusätzliche Eingaben, wie U-Bh im ersten Nachtlauf. Sie sind:
  - λ des vorletzten Lagrange-Cuts desselben Szenarios;
  - ein Anzeiger, ob es diesen Cut gibt;
  - der LB-Anstieg der vorletzten und der drittletzten Runde.
- **Online gebaut** in `netz13_online.h_spalten`, also aus denselben Größen wie die schon geprüften Eingaben d_prev und E7 (Cuts im Master, LB je Runde, Runde).
- **Saaten:**
  - Trainiert werden alle 4 Varianten mit den Saaten 1–3 im selben Lauf. Sie teilen sich einen Cache, also gleiche Bedingungen für alle.
  - Online in Stufe 1+2 laufen die Saaten 1 und 2.
  - Saat 3 wird nur für den Schlusslauf gebraucht.
- **Wiederholungsarm A_alt:** Das U-B-Modell aus Nachtlauf 2 (`online/U-B.npz`) läuft noch einmal. Es dient zur Eichung des Rauschens.

Online laufen 9 Arme × gen201–212 = 108 Jobs auf 60 Plätzen, verschränkt. Die Wirt-Einstellungen sind wie in Nachtlauf 2 (Wirt bis 3.600 s). B&C wird nur am Paper-Stand gerechnet (Limit 3.600 s).

## 2. Prüfungen vor dem Online-Lauf

- **Zwilling (hart):** Für alle Lernzustände werden die Online-Eingaben aus den gespeicherten Zuständen nachgebaut:
  - die Lagrange-Cuts im Master,
  - der LB je Runde,
  - die Runde.
  
  Damit rechnet `h_spalten` die vier Verlaufsspalten, und der Online-Code rechnet d_prev, c_runde und E7. Alles muss mit `daten_h` übereinstimmen (|Δ| < 1e-4).
  - Mac, 17.12.: 22.797 Zustände, größte Abweichung 4,8e-7.
  - Scheitert die Prüfung, hält der Lauf an.
- **Schranken der Köpfe** wie in Nachtlauf 2:
  - Hart sind T2 (Prüfziel +5 %) und T7 (numpy = torch). Verfehlt ein Kopf eine davon, nimmt er automatisch das Modell aus Durchgang 1.
  - Nur berichtet werden T1 (R* ≥ 6) und T3 (Plateau).

## 3. Entscheid Stufe 1+2 (vorab festgelegt)

- **Maß:**
  - Gesamtzeit (Wirt + B&C) nach der **Paper-Regel** (Nutzerentscheid 17.12.; nicht das Orakel).
  - SGM mit Shift 10 s über 12 Instanzen × 2 Saaten.
  - Je Instanz zählt das geometrische Mittel der Saaten. „Schneller“ wird auf diesen Instanzmitteln gezählt.
- **Eichung:**
  - r = |SGM(A_alt jetzt) / SGM(U-B in Nachtlauf 2) − 1|. Gleiches Modell, gleiche Instanzen, Paper-Regel.
  - Grenze g = max(3 %, r).
- **Schritt 1, Attention:** Ist C/A ≤ 1 + g, fällt die Attention weg und C ist der Sieger. Sonst ist A der Sieger.
- **Schritt 2, Verlauf auf dem Sieger:**
  - Verglichen wird D/C bzw. B/A.
  - Ist das Verhältnis ≤ 1 − g und sind mindestens 7/12 Instanzen schneller, bleibt der Verlauf.
  - Das andere Verlaufspaar wird nur als Kontrolle berichtet.
- Es gibt keine Wahl „beste der vier“ und keine p-Werte. Die Statistik bleibt dem Schlusslauf vorbehalten.

## 4. Stufe 3: T3 auf dem Sieger (automatisch nach Stufe 1+2)

- **T3:** Kopie des Endmodells, dann 2 zusätzliche Epochen mit exaktem MILP an allen Lernzuständen vor jeder Epoche, wie T3 im ersten Nachtlauf (`nacht_t.zusatz`). Für die Saaten 1–3 des Siegers.
- **Online** (Stufe 8 mit `online/modelle_t3.json`): der Sieger mit T3 gegen denselben Sieger ohne T3, Saaten 1 und 2, im selben Lauf (gleiche Last). 4 Arme × gen201–212 = 48 Jobs; Paper-Regel.
- **Entscheid:** Ist mit T3 / ohne T3 ≤ 1 − g und sind mindestens 7/12 Instanzen schneller, bleibt T3. Sonst bleibt das kürzere Training. g kommt aus der Eichung von Stufe 1+2.

## 5. Schlusslauf (im selben Paket, automatisch nach Stufe 3)

- **Arme:** die gewählte Bauform (mit T3, falls es bleibt) mit den Saaten 1–3, dazu RLS (veröffentlicht, eigener Frühabbruch) und Lbb.
- **Instanzen:** 24 frische Instanzen, gen301–324, je 6 der vier Größen 20_100, 30_70, 40_50, 50_40, mit 50 Szenarien.
  - Sie werden aus der Saat erzeugt, wie gen201–212.
  - Sie überschneiden sich nicht mit den Lerninstanzen gen101–112 und nicht mit gen201–212.
- **Online-Lauf (Stufe 9):** 5 Arme × 24 = 120 Jobs auf 60 Plätzen. B&C am Paper-Stand, `cuts.npz` bleibt für das Orakel.
- **Orakel-Wechsel:**
  - Kandidaten sind alle Phasenenden, mit Kappung und Nachmessung.
  - **Frisch:** Jede erste Messung wird im selben Lauf gerechnet. Die Paper-Stände aus dem Online-Lauf setzen nur die Anfangskappe, und zwar 1,5 × den übernommenen Wert.
  - Grund: In der Orakel-Auswertung von Nachtlauf 2 hing 2./1. an der Herkunft der ersten Messung (O-Lauf 1,12, neu 0,99), siehe `nacht/AUSWERTUNG_ORAKEL2.md` Abschnitt 3.
  - Berichtet wird die Nachmessung.
- **Bericht:**
  - Je Saat und gemittelt: SGM-Verhältnis U-B / RLS und U-B / Lbb, Zahl der schnelleren Instanzen, Wilcoxon zweiseitig.
  - Das Ganze für Paper-Regel (Haupt) und Orakel.
  - Eine Aussage im Paper gibt es nur, wenn auch die schlechteste Saat vorn liegt.

## 6. Dauer auf der WS08 (Schätzung)

| Block | Inhalt | Dauer |
|---|---|---|
| 1 | Vorbereiten, Zwilling, Training (24 Trainings je Runde, etwa 6–7 min je Runde, 6–20 Runden), Modelle | 1–2,5 h |
| 2 | Stufe 8 online (108 Jobs) | 1,5–2 h |
| 3 | Bericht Stufe 1+2, Wahl | wenige Minuten |
| 4 | Stufe 3: T3-Training (3 Modelle, 2 Runden mit allen Lernzuständen) und online (48 Jobs) | 1,5–2 h |
| 5 | Stufe 9 online (120 Jobs, gen301–324) | 2–2,5 h |
| 6 | Orakel frisch (5 Arme × 24) | 1,5–2,5 h |
| 7 | Schlussbericht | 0,5 h |

Zusammen etwa 9–12 h.
