# Warum der B&C mit den Cuts der λ-Köpfe langsamer ist (Mac, 16.12.2026)

Daten: O-Lauf `gesamtzeit/laeufe/20261216-150826_bncp_O` (`cuts.npz` Netz 2 und U-B, von der WS08 nachgereicht),
Stände L0,75 und L1 aus `gesamtzeit/laeufe/20261216-174542_bncp_S`. Werkzeug `netz_sslp/analyse_offen.py`; die
Zerlegungen unten sind Einmalrechnungen mit denselben Funktionen. z*, x* aus den optimalen B&C-Zeilen.

## 1. Mechanismus: offene ganzzahlige Punkte

Der B&C (`kipppunkt/bnc.py`) muss jeden ganzzahligen Punkt y mit Masterwert f(y) = c·y + Σ p_s θ̂_s(y) < z* besuchen
und abschneiden. Aus den B&C-Zeilen der dichten Stände (gleiche Lücke, gleich viele Cuts, Verhältnis 0,93–0,97):

| Stand | Kandidaten Netz 2 | U-B | U-B+RKMp | Knoten je Kandidat |
|---|--:|--:|--:|--:|
| L0,75 | 42 | 89 (2,9×, 9/11) | 111 | etwa 6 bei allen |
| L1 | 65 | 160 (2,9×, 9/11) | 194 | etwa 6–7 bei allen |

Je Kandidat ist alles gleich (Knoten, Lazy-Cuts, Zeitanteile Rekurs/LP). Offene Punkte des Masters (Gurobi-Pool, alle y
mit f(y) < z*), U-B / Netz 2, geometrisches Mittel über 11 Instanzen:

| Stand | offene Punkte | Lagrange-Cuts im Master | B&C-Kandidaten | Korr. log Kandidaten ~ log offen |
|---|--:|--:|--:|--:|
| L0,75 | 3,02 (10/11 > 1) | 0,71 (11/11 < 1) | 2,51 | +0,52 |
| L1 | 3,64 (9/11 > 1) | 0,71 (11/11 < 1) | 2,92 | +0,90 |

Beispiel gen101 L1: offen 291 (Netz 2) gegen 4.823 (U-B), Kandidaten 275 gegen 2.359 (Limit). Steilheit der Cuts
(‖b‖₁/a) ist gleich (Median etwa 1.300 bei beiden), die Stütze am Optimum auch.

Die Zahl der Lagrange-Cuts ist bei U-B systematisch kleiner (0,71×), erklärt aber die Unterschiede zwischen den
Instanzen nicht (Korrelation mit den offenen Punkten +0,25 bis +0,36, also nicht in der erwarteten Richtung).

## 2. Was die Punkte schließt

Für die bei U-B offenen Punkte (L1, 7 Instanzen gen101/103/104/105/106/107/109, 7.940 Punkte), Masterwert unter dem
Netz-2-Master am selben Stand:
- Netz 2 schließt 7.030 (89 %).
- Allein mit seinen Benders-Cuts: 0. Allein mit seinen Lagrange-Cuts: 7.020.
- Allein mit der ersten Hälfte seiner Cuts: 0. Allein mit der zweiten Hälfte: 7.025.

**Anzahl oder Güte?** Netz 2 je Szenario auf so viele Lagrange-Cuts gekürzt, wie U-B hat (Benders-Cuts bleiben):
- mit seinen **letzten** Lagrange-Cuts schließt Netz 2 noch 6.226 der 7.940 U-B-offenen Punkte (78 %), obwohl es dann
  weniger Lagrange-Cuts hat als U-B (z. B. gen101 148 gegen 164);
- mit einer **zufälligen** Auswahl gleicher Zahl nur 3.629 (46 %).

## 3. Folgerung

- Der B&C-Nachteil der λ-Köpfe liegt nicht an der Zahl, der Steilheit oder der Art der Cuts, sondern an der **Lage der
  späten Lagrange-Cuts**: die späten Cuts von Netz 2 heben die ganzzahligen Punkte um x* über z*, die späten Cuts von
  U-B nicht. Der Nachteil wird beim Wechsel auf B&C fest eingebaut.
- Die Offline-Maße (Höhe relativ zum Nenner an einem Zustand, auch an R/K/M) sehen das nicht: Netz 2 ist dort überall am
  schlechtesten. Entscheidend ist eine Größe über das ganze Szenarienbündel und die ganze Nachbarschaft von x*: ob
  f(y) ≥ z* wird.
- Messbar ist das offline genau so wie hier: Zahl der offenen ganzzahligen Punkte des Masters am Wechselstand.
