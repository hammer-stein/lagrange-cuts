# SMRCSP als zweite Klasse mit ganzzahligem Rekurs: Prüfung (Stand 18.12.2026)

Gehört zu `today/plan-nlrb-neue-probleme.md` (Teil B) und `today/b0-klassen-ganzzahliger-rekurs.md`.
Quelle der Formulierung und Zahlen: Deng & Xie, arXiv 2411.01229 v2, Abschnitt 5.1 und Tab. 2, wörtlich gelesen.
Die Originalquelle Keller & Bayraksan (IIE Transactions 42, 2010, doi 10.1080/07408170902942683) war nicht
erreichbar: Der Link auf der Seite der Autorin liefert 404, der Verlag verlangt Zugang.

## 1. Kurzurteil

SMRCSP passt strukturell zu NLrb und ist eine Klasse, auf der Lagrange klar gebraucht wird. In der veröffentlichten
Form sind die Instanzen aber **zu klein**, und ein Vergleich mit Gurobi auf der erweiterten Form **fehlt**. Bevor wir
die Klasse aufnehmen, braucht es deshalb eine kurze Vorprüfung (Abschnitt 6).

## 2. Modell (nach Deng & Xie)

Jobs J sind bekannt und werden in der ersten Stufe eingeplant. Bietjobs J_B werden erst ab Periode T_0 + 1 bekannt;
ob ein Bietjob angenommen wird, ist zufällig. Ressourcenklassen k haben Kapazität R_k, die man je Periode gegen
Fixkosten b_k erweitern kann (binär, Big-M).

**Erste Stufe:**

$$\min\ \sum_{j\in J}\sum_{t} c_{jt}x_{jt}+\sum_{k}\sum_{t\le T_0} b_k z_{tk}+\tfrac1N\sum_s Q_s(x)$$

$$\sum_t x_{jt}=1\ \ \forall j\in J,\qquad \sum_{j\in J}\sum_{\tau\in S(j,t)} r_{jk}x_{j\tau}-M_{tk}z_{tk}\le R_k\ \ \forall t\le T_0,\,k$$

$$x,z \text{ binär.}$$

**Zweite Stufe (Szenario s):**

$$Q_s(x)=\min\ \sum_{j\in J_B}\sum_{t>T_0} c_{jt}y_{jt}+\sum_k\sum_{t>T_0} b_k u_{tk}$$

$$\sum_t y_{jt}=a_j^s\ \ \forall j\in J_B,\qquad \sum_{j\in J_B}\sum_{\tau\in S_B(j,t)} r_{jk}y_{j\tau}-M_{tk}u_{tk}\le R_k-\sum_{j\in J}\sum_{\tau\in S(j,t)} r_{jk}x_{j\tau}\ \ \forall t\in[T_0+1,T+T_0],\,k$$

$$y,u \text{ binär},\qquad M_{tk}=(|J|+|J_B|)\,T.$$

Einordnung:
- **Kopplung nur über x**, etwa 5,5·|J| Binärvariablen, also 27–40 bei |J| = 5–7. z bleibt in der ersten Stufe.
  Die Größenordnung ist ähnlich wie bei SSLP (20–50 Anlagen).
- **Vollständiger Rekurs:** Mit u = 1 ist jede Kapazitätszeile erfüllbar. Zulässigkeits-Cuts sind also nicht nötig.
- **Schwache LP-Relaxation** wegen des Big-M. Deshalb scheitern LP-Benders und Integer-L-Shaped.
- **Lagrange-Cuts sind hier gleich den ReLU-Lagrange-Cuts:** Die erste Stufe ist rein binär, und Deng & Xie zeigen für
  diesen Fall die Gleichheit ausdrücklich. NLrb bräuchte also keine Methodenerweiterung.

## 3. Instanzen (Generator nach Deng & Xie)

| Größe | Wert |
|---|---|
| \|J\|, \|J_B\|, T, N | {5, 7}, {5, 10}, 10, {10, 100} |
| T_0 | ⌈0,25·T⌉ = 3 (Notation im Paper uneindeutig, so gelesen) |
| p_j | diskret gleichverteilt auf [1, T] |
| c_jt | Fertigstellungszeit t + p_j − 1 |
| b_k | diskret gleichverteilt auf [10, 20] |
| r_jk | diskret gleichverteilt auf [1, 5] |
| R_k | (p̄·r̄_k·\|J\| + 0,75·p̄_B·r̄_Bk·\|J_B\|) / ((T + T_0)·ρ), ρ gleichverteilt auf [0,5; 1,2] |
| a_j^s | Bernoulli mit 0,75 |
| **K (Zahl der Ressourcenklassen)** | **nicht angegeben** |
| Saaten, Code, Daten | nicht veröffentlicht |

## 4. Was Deng & Xie messen (Tab. 2)

Gurobi 11.0.1, Xeon Cascade Lake mit 2,9 GHz, 1 h, Ziel-Lücke 0,01 %. Erst LP-Relaxation mit Benders-Cuts an der Wurzel,
dann B&C mit Lazy-Callback. Verfahren: R (ReLU-Lagrange-Cuts), L (Integer-L-Shaped), B (Benders + L),
SB (verstärkter Benders nach Zou et al. + L).

| \|J\| | \|J_B\| | N | R | SB | L | B |
|---|---|---|--:|--:|--:|--:|
| 5 | 5 | 10 | 3,7 s | 8,4 s | 5,7 s | 7,0 s |
| 5 | 5 | 100 | 30,7 s | 70,3 s | 47,7 s | 56,3 s |
| 5 | 10 | 10 | 0,4 s | 2,2 s | 36,8 s | 38,7 s |
| 5 | 10 | 100 | 3,7 s | 16,6 s | 321 s | 332 s |
| 7 | 5 | 10 | 542 s | 1.281 s | 859 s | 1.065 s |
| 7 | 5 | 100 | **3.100 s** | 1 h, 2,7 % | 1 h, 118,9 % | 1 h, 127,4 % |
| 7 | 10 | 10 | 48 s | 41 s | 1 h, 24,0 % | 1 h, 22,1 % |
| 7 | 10 | 100 | 241 s | 644 s | 1 h, 40,0 % | 1 h, 39,4 % |

Lesart:
- R ist in 6 von 8 Klassen am schnellsten und löst als einziges Verfahren alle.
- Bei |J| = 7 scheitern L und B deutlich. Lagrange wird dort also gebraucht.
- Die Hälfte der Klassen ist in Sekunden gelöst. Für unseren Vergleich, der Zeitverhältnisse über mehrere hundert
  Sekunden misst, taugen nur die Klassen mit |J| = 7 und größere.
- Je Klasse gibt es nur ein Ergebnis (bzw. ein Mittel), keine Statistik über Instanzen.

## 5. Eignung für NLrb

| Punkt | Bewertung |
|---|---|
| binäre erste Stufe, Kopie möglich | erfüllt |
| Lagrange gegenüber LP-Benders und Integer-L-Shaped nötig | erfüllt (bei \|J\| = 7) |
| Lagrange insgesamt Stand der Technik | **offen:** Gurobi auf der erweiterten Form ist nicht verglichen. Bei so kleinen rein binären Instanzen kann die erweiterte Form schnell sein |
| Hauptbezug (fest etabliert) | Kein begutachtetes Lagrange-Cut-Verfahren auf SMRCSP gerechnet. Nach der Regel des Plans: RLS selbst aufsetzen. Kernaussage dann „gegen die etablierten allgemeinen Lagrange-Verfahren“. SB (Zou et al., Math. Prog. 2019) und Integer-L-Shaped als Kontext |
| Nebenbezüge | R von Deng & Xie (Nachbau, kein Code veröffentlicht), Lbb |
| Instanzen | Generator beschrieben, aber K fehlt, und es gibt keine Saaten. Ein Abgleich mit Tab. 2 geht nur über das Muster der Ergebnisse, nicht über Einzelwerte |
| Schwierigkeit | veröffentlichte Klassen zu leicht; größere Klassen nötig (\|J\| 7–10, \|J_B\| 10–15, N 100–200), dabei prüfen, dass Lagrange noch löst und L/B scheitern |
| Netz | Mechanik (Reihung, Batch, Wechselregeln, Training) bleibt. **Neu ist die Eingangskodierung:** λ hängt an (Job, Startperiode) statt an Anlagen; Struktur Jobs–Perioden–Ressourcen statt Anlagen–Kunden; die Zuordnung Σ_t x_jt = 1 bildet Gruppen. Das ist kein Methodenwechsel, aber echte Arbeit am Merkmalsrezept |
| Szenario-MILPs | klein (etwa 5,5·\|J_B\| + T·K Binärvariablen); wie bei SSLP schnell, die Netzkosten fallen also relativ ins Gewicht |

## 6. Vorschlag: Vorprüfung V1–V4 vor der Aufnahme

| Schritt | Inhalt | Ort, Dauer |
|---|---|---|
| V1 | Generator nach Abschnitt 3. K festlegen, vorläufig K = 3 als **Annahme**, bis das Original vorliegt | Mac, Schreibtisch |
| V2 | Muster von Tab. 2 nachstellen: LP-Benders + Integer-L-Shaped gegen RLS (Wirt aus `BDD3/SSLP` übertragen) auf den Klassen mit \|J\| = 7, wenige Instanzen je Klasse | Mac, Laufzeit vorher nennen |
| V3 | **Gurobi auf der erweiterten Form** auf denselben Instanzen, 1 h | Mac oder WS08 |
| V4 | Größere Klassen suchen, in denen RLS 300–3.000 s braucht und L/B scheitern | WS08 |

**Gate G-SMRCSP:**
- SMRCSP wird aufgenommen, wenn auf den Klassen aus V4 Lagrange (RLS) gegenüber LP-Benders und Integer-L-Shaped
  deutlich vorn liegt **und** die erweiterte Form nicht schneller ist.
- Ist die erweiterte Form schneller, taugt SMRCSP nur für die relative Aussage gegenüber RLS. Dann entscheidet der
  Nutzer, ob sich der Aufwand (neue Merkmale, Nachbau von R) lohnt.

## 7. Offene Punkte für den Nutzer

- **Originalpaper Keller & Bayraksan:** über die KIT-Bibliothek beschaffen (Verlag Taylor & Francis). Daraus K, die
  Szenariozahlen und die Lösungsergebnisse übernehmen. Bis dahin gilt K = 3 als Annahme.
- **Bietjobs:** In Deng & Xie ist die Ankunft der Bietjobs der einzige Zufall (a_j^s); Bearbeitungszeiten und
  Ressourcenbedarf sind fest. Ob das Original mehr Zufall hat, klärt erst das Paper.

## Quellen

- Deng & Xie, arXiv 2411.01229: https://arxiv.org/abs/2411.01229
- Keller & Bayraksan, IIE Transactions 42 (2010) 16–30, doi 10.1080/07408170902942683; Eintrag:
  https://ideas.repec.org/a/taf/uiiexx/v42y2010i1p16-30.html
- Publikationsseite Bayraksan (PDF-Link dort 404): https://u.osu.edu/bayraksan.1/publications/
