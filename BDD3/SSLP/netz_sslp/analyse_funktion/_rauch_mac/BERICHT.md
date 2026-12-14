# SSLP · Detailanalyse der Lagrange-Multiplikatoren

Die Hauptfrage ist, wie oft Vorschläge ab Runde 4 innerhalb der unnormierten Optimalmenge Λ* oder der 1-%-Nahoptimalmenge liegen.

Historische Labels stammen aus dem normierten Produktionsorakel. Die geometrische Auswertung verwendet das separat zertifizierte Maximum der unnormierten Cuthöhe minus der gespeicherten θ-Schätzung. Für Box-LPs liegt das Niveau um die numerische Höhentoleranz max(10⁻⁶, 10⁻⁸·|h|) tiefer.

Auswahl mit 50 Zuständen aus 1 Instanzen. Rauchtest mit reduziertem Umfang.

L1 · Bei 49 von 50 Zuständen ist das Cache-Label nachweisbar unter dem unnormierten Maximum. Median der Replay-Abweichung in h 0.03329, Median des RMS-Abstands in u 0.00742.

L4 · Ungerundete Referenzen für 1 von 8 Modell-Faltungs-Kombinationen geprüft.

Fehlende Referenzen für k37_F0, gnn_F0, gnn_ohne_e3_F0, szen_F0, szen_ohne_e3_F0, szen0_F0, unroll_F0.

## 1 · Merkmale und Koordinatenboxen

![01 merkmale und boxen](01_merkmale_und_boxen.png)

Die Balken verwenden ε=1 %. Die Randwertachse nutzt die vorhandene LP-Rekursdifferenz beim Setzen der Koordinate auf das gegenüberliegende gerundete Ende. Dreiecke markieren unbeschränkte Grenzen.

## 2 · Fehlerzerlegung und direkte Mitgliedschaft

![02 fehler je runde](02_fehler_je_runde.png)

Je Anlage wird der quadrierte Labelfehler nach dem Längenanteil der Strecke vom Cache-Label zum Vorschlag innerhalb und außerhalb der L2-Box aufgeteilt. Die beiden Anteile addieren sich zur MSE. Der Abstand vom Vorschlag zur L2-Box steht separat als untere Schranke für den Abstand zur exakten Menge.

| Modell | ε | Runde | σ zum Cache | Fehleranteil in der Box | RMS-Abstand zur Box |
|---|---:|---|---:|---:|---:|
| K37 | 0 | Runde 1 | 0.1850 | 23.4% | 3.2834 |
| GNN + E3 | 0 | Runde 1 | 0.1060 | 4.5% | 3.3374 |
| GNN ohne E3 | 0 | Runde 1 | 0.1222 | 17.0% | 3.3002 |
| Netz 2 + E3 | 0 | Runde 1 | 0.1130 | 20.6% | 3.2911 |
| Netz 2 ohne E3 | 0 | Runde 1 | 0.1381 | 13.5% | 3.3509 |
| Kontrolle | 0 | Runde 1 | 0.1294 | 25.4% | 3.3139 |
| Unrolling | 0 | Runde 1 | 0.1618 | 10.7% | 3.3535 |
| Kern-Ridge | 0 | Runde 1 | 0.1796 | 11.1% | 3.3770 |
| K37 | 0 | Runde 2–3 | 0.1549 | 41.3% | 0.1089 |
| GNN + E3 | 0 | Runde 2–3 | 0.1345 | 11.0% | 0.1524 |
| GNN ohne E3 | 0 | Runde 2–3 | 0.1524 | 16.0% | 0.1537 |
| Netz 2 + E3 | 0 | Runde 2–3 | 0.1366 | 33.3% | 0.1259 |
| Netz 2 ohne E3 | 0 | Runde 2–3 | 0.1269 | 13.4% | 0.1324 |
| Kontrolle | 0 | Runde 2–3 | 0.1358 | 30.4% | 0.1261 |
| Unrolling | 0 | Runde 2–3 | 0.1192 | 27.1% | 0.1161 |
| Kern-Ridge | 0 | Runde 2–3 | 0.1272 | 23.8% | 0.1246 |
| K37 | 0 | Runde ≥ 4 | 0.1669 | 73.7% | 0.0863 |
| GNN + E3 | 0 | Runde ≥ 4 | 0.1641 | 68.2% | 0.0960 |
| GNN ohne E3 | 0 | Runde ≥ 4 | 0.1721 | 60.7% | 0.1104 |
| Netz 2 + E3 | 0 | Runde ≥ 4 | 0.1669 | 73.2% | 0.0872 |
| Netz 2 ohne E3 | 0 | Runde ≥ 4 | 0.1641 | 72.3% | 0.0884 |
| Kontrolle | 0 | Runde ≥ 4 | 0.1628 | 73.0% | 0.0867 |
| Unrolling | 0 | Runde ≥ 4 | 0.1644 | 69.7% | 0.0928 |
| Kern-Ridge | 0 | Runde ≥ 4 | 0.1696 | 63.2% | 0.1046 |
| K37 | 0.01 | Runde 1 | 0.1850 | 66.2% | 3.2749 |
| GNN + E3 | 0.01 | Runde 1 | 0.1060 | 35.5% | 3.3277 |
| GNN ohne E3 | 0.01 | Runde 1 | 0.1222 | 58.9% | 3.2913 |
| Netz 2 + E3 | 0.01 | Runde 1 | 0.1130 | 48.7% | 3.2817 |
| Netz 2 ohne E3 | 0.01 | Runde 1 | 0.1381 | 59.8% | 3.3424 |
| Kontrolle | 0.01 | Runde 1 | 0.1294 | 47.3% | 3.3040 |
| Unrolling | 0.01 | Runde 1 | 0.1618 | 40.4% | 3.3445 |
| Kern-Ridge | 0.01 | Runde 1 | 0.1796 | 44.7% | 3.3680 |
| K37 | 0.01 | Runde 2–3 | 0.1549 | 84.4% | 0.0485 |
| GNN + E3 | 0.01 | Runde 2–3 | 0.1345 | 59.1% | 0.0745 |
| GNN ohne E3 | 0.01 | Runde 2–3 | 0.1524 | 68.8% | 0.0734 |
| Netz 2 + E3 | 0.01 | Runde 2–3 | 0.1366 | 71.9% | 0.0618 |
| Netz 2 ohne E3 | 0.01 | Runde 2–3 | 0.1269 | 66.6% | 0.0620 |
| Kontrolle | 0.01 | Runde 2–3 | 0.1358 | 70.3% | 0.0633 |
| Unrolling | 0.01 | Runde 2–3 | 0.1192 | 71.5% | 0.0528 |
| Kern-Ridge | 0.01 | Runde 2–3 | 0.1272 | 67.9% | 0.0614 |
| K37 | 0.01 | Runde ≥ 4 | 0.1669 | 83.6% | 0.0572 |
| GNN + E3 | 0.01 | Runde ≥ 4 | 0.1641 | 80.0% | 0.0628 |
| GNN ohne E3 | 0.01 | Runde ≥ 4 | 0.1721 | 72.9% | 0.0778 |
| Netz 2 + E3 | 0.01 | Runde ≥ 4 | 0.1669 | 84.1% | 0.0558 |
| Netz 2 ohne E3 | 0.01 | Runde ≥ 4 | 0.1641 | 83.0% | 0.0584 |
| Kontrolle | 0.01 | Runde ≥ 4 | 0.1628 | 83.6% | 0.0555 |
| Unrolling | 0.01 | Runde ≥ 4 | 0.1644 | 80.4% | 0.0615 |
| Kern-Ridge | 0.01 | Runde ≥ 4 | 0.1696 | 74.5% | 0.0739 |

Direkte Prüfung der Modellvorschläge auf der geschichteten L3-Stichprobe. Grenzfälle bleiben separat, falls die Höhenschranken keine eindeutige Entscheidung liefern.

| Modell | Runde | n | Treffer ε=0 | Treffer ε=1 % | Offen (0 / 1 %) | In Box, Höhe unterschritten (0 / 1 %) | Median Höhenverlust (Schranken) |
|---|---|---:|---:|---:|---:|---:|---:|
| K37 | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4776–4776 |
| GNN + E3 | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4793–4793 |
| GNN ohne E3 | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4775–4775 |
| Netz 2 + E3 | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4787–4787 |
| Netz 2 ohne E3 | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4800–4800 |
| Kontrolle | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4794–4794 |
| Unrolling | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4787–4787 |
| Kern-Ridge | Runde 1 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 4797–4797 |
| K37 | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 33–33 |
| GNN + E3 | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 32.03–32.03 |
| GNN ohne E3 | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 33.11–33.11 |
| Netz 2 + E3 | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 31.75–31.75 |
| Netz 2 ohne E3 | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 42.34–42.34 |
| Kontrolle | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 32.06–32.06 |
| Unrolling | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 25.52–25.52 |
| Kern-Ridge | Runde 2–3 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 37.9–37.9 |
| K37 | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 39.02–39.02 |
| GNN + E3 | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 15.28–15.28 |
| GNN ohne E3 | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 15.13–15.13 |
| Netz 2 + E3 | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 29.02–29.02 |
| Netz 2 ohne E3 | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 11.19–11.19 |
| Kontrolle | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 24.21–24.21 |
| Unrolling | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 22.65–22.65 |
| Kern-Ridge | Runde ≥ 4 | 2 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 17.51–17.51 |

## 3 · Struktur der Boxen

![03 boxstruktur](03_boxstruktur.png)

| Anlagen | Runde | n Koordinaten | Anteil endlich | Mittlere endliche Breite in u (ε=1 %) |
|---:|---|---:|---:|---:|
| 20 | Runde 1 | 340 | 67.9% | 0.2847 |
| 20 | Runde 2–3 | 340 | 49.4% | 0.6315 |
| 20 | Runde ≥ 4 | 320 | 43.8% | 0.1211 |

ε=0 · Median L2-/L3-Breite in λ bei 68 endlichen Paaren mit positiver L3-Breite 1. L2 zusätzlich unbeschränkt in 0 Koordinaten.

ε=0.01 · Median L2-/L3-Breite in λ bei 68 endlichen Paaren mit positiver L3-Breite 1.03. L2 zusätzlich unbeschränkt in 0 Koordinaten.

L5 enthält 50 Szenarien an gespeicherten B&C-Punkten. Größte absolute B&C-Lücke der ausgewählten Referenzläufe 0.

## 4 · Label-Rauschen

![04 labelrauschen](04_labelrauschen.png)
Die beiden Wiederholungen verwenden das historische normierte Orakel. Ihre Werte allein geben noch keinen Aufschluss über die Mitgliedschaft in der unnormierten Optimalmenge. Die Modellfehler verwenden dieselben Zustände aus L6.

## 5 · Zweidimensionale Schnitte und Ankervariation

![05a schnitt gen101 20 100 50 00005](05a_schnitt_gen101_20_100_50_00005.png)

Die Polygone zeigen Schnitte im dargestellten Rechteck. Die übrigen Koordinaten sind beim ermittelten unnormierten Optimum fixiert. Marker sind Projektionen der Vorschläge auf die beiden Achsen.
![05b treppe gen101 20 100 50 00005](05b_treppe_gen101_20_100_50_00005.png)

## 6 · Änderungen der Daten

![06 glattheit](06_glattheit.png)

| Zustand | Änderung | Median Verschiebung endlicher Boxgrenzen in u | Geänderter Endlichkeitsstatus |
|---|---|---:|---:|
| gen101_20_100_50/00005 | q | 1.24e-05 | 0 |
| gen101_20_100_50/00005 | c | 0 | 0 |

## 7 · Online-Cuts am B&C-Punkt

![07 online an ystern](07_online_an_ystern.png)

| Verfahren | Instanzen mit KP | Cuts bis KP | Median rel. Höhenverlust | Median RMS-Abstand zur Box in u | Median B&C-Zeit gelöster KP (s) |
|---|---:|---:|---:|---:|---:|
| Lbb | 1 | 907 | 19.137% | 2.799 | – |
| GNN + E3 | 1 | 826 | 17.872% | 2.736 | – |
| Netz 2 ohne E3 | 1 | 907 | 18.963% | 2.63 | – |
| Unrolling | 1 | 661 | 21.118% | 3.027 | – |
| K37 | 1 | 924 | 19.126% | 2.897 | – |

Gezeigt sind gültige Zeilen mit positivem θ-Faktor bis zum gespeicherten KP-Stand 0,5 %. Die Normierung für die Online-Höhe ist max(|Qₛ(y*)|, 1), für u gilt θ=0, da kein Anker gespeichert ist. B&C-Zeiten verwenden gelöste Stände. Rohdaten enthalten auch die spätere Bahn.

## 8 · Güte und Kosten

![08 guete und kosten](08_guete_und_kosten.png)
Die Zeit je Vorschlag stammt aus dem Vorschlagsprotokoll des gesamten Laufs. Modelle ohne passenden Online-Arm haben keinen Messpunkt.

## Learnings

Die Folgerungen für das nächste Netzkonzept werden nach der Auswertung des vollständigen Laufs ergänzt.
