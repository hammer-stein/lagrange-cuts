# FMCND-Prüfung (18.12.2026)

## Problem
Zweistufiges stochastisches FMCND (Fixed-charge Multicommodity Capacitated Network Design, stochastische Nachfrage):
erste Stufe binäres Öffnen von Kanten (Fixkosten), zweite Stufe kontinuierliche Flüsse mit Kantenkapazität.
Kein vollständiger Rekurs → Zulässigkeits-Cuts nötig. Instanzen: R-Satz r04–r10 (Crainic et al. 2001), je 5 Instanzen
(Kosten-/Kapazitätsverhältnis), Szenarien aus Rahmaniani et al. 2017 (Benders-Paper).

## Lagrange-Bezug (Hauptbezug): BDD3, Rahmaniani et al., OR 2020 (begutachtet)
Wurzel (Tab. 1, Lücke zum Optimum / Zeit s): BD 20,66 % / 181; DD 9,01 % / 3130; BDD3 6,00 % / 2240; BDD4 5,83 % / 2065.
Gesamt, 10 h (Tab. 2, Ø Zeit / Lücke / gelöst): BD 25.925 s / 9,89 % / 14/35; DD 23.967 / 8,14 / 15/35;
BDD3 13.069 / 3,74 / 27/35; BDD4 12.687 / 3,38 / 26/35. r06, r09, r10 bleiben offen.
→ Große Restlücken an der Wurzel und viele ungelöste Instanzen: viel Raum für NLrb.

## Gesamt-SOTA
Kein klarer Sieger mit Gesamtvergleich gefunden. Bezüge: beschleunigtes Benders von Rahmaniani, Crainic, Gendreau, Rei
(EJOR 2018, CIRRELT-2017-22), Partial Decomposition (Crainic et al.), neu: L-shaped refinement chain cuts
(arXiv 2606.02469, mean-risk-Variante, Preprint). BDD3 ist auf diesen Instanzen das stärkste bekannte veröffentlichte
Verfahren mit Zahlen; deshalb ist FMCND möglicherweise sogar ein „bestes Verfahren“-Kandidat, nicht nur „bestes Lagrange“.
Vor einer Behauptung: Tabellen von Rahmaniani 2018 und 2606.02469 im Volltext prüfen (gleiche Instanzen? Szenarienzahl?).

## Daten
Im Repo des Erstautors (github.com/Ragheb2464/BCompose, Zweig mac_version, examples/interface_ND/data_files):
r01–r10 als .dow (Gendron/Crainic-Format), Szenarien unter scenarios/rXX-<Korrelation 0…0.8>-<16|32|64>.
Repo ohne Lizenz → nur lokal nutzen, nicht weitergeben (wie C&L-Code). Welche Szenarienzahl/Korrelation das
BDD-Paper nutzt, steht im Paper nicht an der gelesenen Stelle; im BCompose-Code bzw. Rahmaniani 2018 nachsehen.

## Passung zu NLrb
- Rekurs kontinuierlich: Lagrange-Cuts wirken nur über die Ganzzahligkeit der Kopie (wie CFL-S). Das ist genau der
  BDD-Mechanismus; RLS (C&L) ist hier nicht im Original getestet.
- Neu zu bauen: Wirt FMCND in BDD3-Code (BDD3/PROX hat CFL-S und SNIP), .dow-Lader, Zulässigkeits-Cuts
  (klassisch; BDD-Paper hat auch Lagrange-Zulässigkeits-Cuts, Tab. 3, mit geringem Zusatznutzen),
  Merkmale je Kante (Token je Variable erster Stufe wie bei CFL-S).
- Größe: r04–r10 haben 10–20 Knoten, bis ~440 Kanten (binär), 10–200 Güter; Szenarien 16–64.
  Pro Lagrange-Unterproblem ein MIP mit allen Kanten binär → teuer (DD braucht > 3000 s Wurzel).
- Vergleich: NLrb (auf BDD3-Wirt) gegen BDD3/BDD4 (Haupt), BD als Untergrenze; Paper-Regel + Orakel-Wechsel.

## Einschätzung
Gut geeignet und eher stärker als CFL-S: begutachteter Lagrange-Bezug, offene Instanzen, Daten frei erreichbar.
Hauptaufwand: Wirt + Zulässigkeits-Cuts; Rechenzeit (10-h-Läufe im Paper) → WS08/bwUniCluster.

## Nächste Schritte (Vorschlag)
F1 BCompose-Daten in eigenen Ordner laden, Format und Szenarienwahl des Papers klären.
F2 Rahmaniani 2018 und 2606.02469 auf Ergebnisse für r04–r10 prüfen (Gesamt-SOTA).
F3 FMCND-Wirt in BDD3/PROX bauen, Rauchtest r04 (klein) gegen BD und Paper-Tab. 1.
