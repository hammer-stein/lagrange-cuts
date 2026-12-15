# SSLP · Detailanalyse der Lagrange-Multiplikatoren

Die Hauptfrage ist, wie oft Vorschläge ab Runde 4 innerhalb der unnormierten Optimalmenge Λ* oder der 1-%-Nahoptimalmenge liegen.

Historische Labels stammen aus dem normierten Produktionsorakel. Die geometrische Auswertung verwendet das separat zertifizierte Maximum der unnormierten Cuthöhe minus der gespeicherten θ-Schätzung. Für Box-LPs liegt das Niveau um die numerische Höhentoleranz max(10⁻⁶, 10⁻⁸·|h|) tiefer.

Auswahl mit 22797 Zuständen aus 12 Instanzen.

L1 · Bei 22386 von 22797 Zuständen ist das Cache-Label nachweisbar unter dem unnormierten Maximum. Median der Replay-Abweichung in h 0.005334, Median des RMS-Abstands in u 0.01447.

L4 · Ungerundete Referenzen für 24 von 24 Modell-Faltungs-Kombinationen geprüft.

## 1 · Merkmale und Koordinatenboxen

![01 merkmale und boxen](01_merkmale_und_boxen.png)

Die Balken verwenden ε=1 %. Die Randwertachse nutzt die vorhandene LP-Rekursdifferenz beim Setzen der Koordinate auf das gegenüberliegende gerundete Ende. Dreiecke markieren unbeschränkte Grenzen.

## 2 · Fehlerzerlegung und direkte Mitgliedschaft

![02 fehler je runde](02_fehler_je_runde.png)

Je Anlage wird der quadrierte Labelfehler nach dem Längenanteil der Strecke vom Cache-Label zum Vorschlag innerhalb und außerhalb der L2-Box aufgeteilt. Die beiden Anteile addieren sich zur MSE. Der Abstand vom Vorschlag zur L2-Box steht separat als untere Schranke für den Abstand zur exakten Menge.

| Modell | ε | Runde | σ zum Cache | Fehleranteil in der Box | RMS-Abstand zur Box |
|---|---:|---|---:|---:|---:|
| K37 | 0 | Runde 1 | 0.3317 | 20.9% | 3.0120 |
| GNN + E3 | 0 | Runde 1 | 0.2569 | 13.7% | 3.0529 |
| GNN ohne E3 | 0 | Runde 1 | 0.2682 | 19.7% | 3.0450 |
| Netz 2 + E3 | 0 | Runde 1 | 0.2661 | 10.4% | 3.0275 |
| Netz 2 ohne E3 | 0 | Runde 1 | 0.2788 | 14.4% | 3.1054 |
| Kontrolle | 0 | Runde 1 | 0.2781 | 9.8% | 2.9912 |
| Unrolling | 0 | Runde 1 | 0.2867 | 16.3% | 3.0341 |
| Kern-Ridge | 0 | Runde 1 | 0.3286 | 16.4% | 3.0998 |
| K37 | 0 | Runde 2–3 | 0.2550 | 54.9% | 0.1766 |
| GNN + E3 | 0 | Runde 2–3 | 0.2220 | 50.1% | 0.1693 |
| GNN ohne E3 | 0 | Runde 2–3 | 0.2401 | 58.1% | 0.1628 |
| Netz 2 + E3 | 0 | Runde 2–3 | 0.2314 | 55.3% | 0.1658 |
| Netz 2 ohne E3 | 0 | Runde 2–3 | 0.2349 | 57.4% | 0.1627 |
| Kontrolle | 0 | Runde 2–3 | 0.2263 | 54.7% | 0.1632 |
| Unrolling | 0 | Runde 2–3 | 0.2410 | 48.8% | 0.1840 |
| Kern-Ridge | 0 | Runde 2–3 | 0.2539 | 50.3% | 0.1893 |
| K37 | 0 | Runde ≥ 4 | 0.3781 | 77.6% | 0.1259 |
| GNN + E3 | 0 | Runde ≥ 4 | 0.3710 | 78.2% | 0.1285 |
| GNN ohne E3 | 0 | Runde ≥ 4 | 0.4014 | 76.7% | 0.1661 |
| Netz 2 + E3 | 0 | Runde ≥ 4 | 0.3758 | 76.7% | 0.1328 |
| Netz 2 ohne E3 | 0 | Runde ≥ 4 | 0.3831 | 76.7% | 0.1341 |
| Kontrolle | 0 | Runde ≥ 4 | 0.3763 | 77.7% | 0.1277 |
| Unrolling | 0 | Runde ≥ 4 | 0.3756 | 77.4% | 0.1254 |
| Kern-Ridge | 0 | Runde ≥ 4 | 0.3754 | 78.1% | 0.1266 |
| K37 | 0.01 | Runde 1 | 0.3317 | 35.1% | 3.0004 |
| GNN + E3 | 0.01 | Runde 1 | 0.2569 | 25.6% | 3.0411 |
| GNN ohne E3 | 0.01 | Runde 1 | 0.2682 | 32.7% | 3.0335 |
| Netz 2 + E3 | 0.01 | Runde 1 | 0.2661 | 21.1% | 3.0151 |
| Netz 2 ohne E3 | 0.01 | Runde 1 | 0.2788 | 24.0% | 3.0938 |
| Kontrolle | 0.01 | Runde 1 | 0.2781 | 20.5% | 2.9786 |
| Unrolling | 0.01 | Runde 1 | 0.2867 | 28.5% | 3.0223 |
| Kern-Ridge | 0.01 | Runde 1 | 0.3286 | 29.1% | 3.0881 |
| K37 | 0.01 | Runde 2–3 | 0.2550 | 73.1% | 0.1201 |
| GNN + E3 | 0.01 | Runde 2–3 | 0.2220 | 70.7% | 0.1075 |
| GNN ohne E3 | 0.01 | Runde 2–3 | 0.2401 | 76.5% | 0.1033 |
| Netz 2 + E3 | 0.01 | Runde 2–3 | 0.2314 | 74.8% | 0.1028 |
| Netz 2 ohne E3 | 0.01 | Runde 2–3 | 0.2349 | 76.2% | 0.1021 |
| Kontrolle | 0.01 | Runde 2–3 | 0.2263 | 74.3% | 0.1017 |
| Unrolling | 0.01 | Runde 2–3 | 0.2410 | 68.5% | 0.1227 |
| Kern-Ridge | 0.01 | Runde 2–3 | 0.2539 | 68.7% | 0.1295 |
| K37 | 0.01 | Runde ≥ 4 | 0.3781 | 91.6% | 0.0819 |
| GNN + E3 | 0.01 | Runde ≥ 4 | 0.3710 | 91.3% | 0.0828 |
| GNN ohne E3 | 0.01 | Runde ≥ 4 | 0.4014 | 91.3% | 0.0905 |
| Netz 2 + E3 | 0.01 | Runde ≥ 4 | 0.3758 | 90.3% | 0.0907 |
| Netz 2 ohne E3 | 0.01 | Runde ≥ 4 | 0.3831 | 91.0% | 0.0882 |
| Kontrolle | 0.01 | Runde ≥ 4 | 0.3763 | 91.2% | 0.0850 |
| Unrolling | 0.01 | Runde ≥ 4 | 0.3756 | 91.7% | 0.0797 |
| Kern-Ridge | 0.01 | Runde ≥ 4 | 0.3754 | 91.3% | 0.0841 |

Direkte Prüfung der Modellvorschläge auf der geschichteten L3-Stichprobe. Grenzfälle bleiben separat, falls die Höhenschranken keine eindeutige Entscheidung liefern.

| Modell | Runde | n | Treffer ε=0 | Treffer ε=1 % | Offen (0 / 1 %) | In Box, Höhe unterschritten (0 / 1 %) | Median Höhenverlust (Schranken) |
|---|---|---:|---:|---:|---:|---:|---:|
| K37 | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 6 | 906–906 |
| GNN + E3 | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 4 | 878.2–878.2 |
| GNN ohne E3 | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 6 | 883.5–883.5 |
| Netz 2 + E3 | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 4 | 882.6–882.6 |
| Netz 2 ohne E3 | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 3 | 883.6–883.6 |
| Kontrolle | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 8 | 881.9–881.9 |
| Unrolling | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 5 | 887.5–887.5 |
| Kern-Ridge | Runde 1 | 334 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 910.5–910.5 |
| K37 | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 19–19 |
| GNN + E3 | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 1 | 19.01–19.01 |
| GNN ohne E3 | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 1 | 18.6–18.6 |
| Netz 2 + E3 | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 2 | 18.6–18.6 |
| Netz 2 ohne E3 | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 21.08–21.08 |
| Kontrolle | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 1 | 17.8–17.8 |
| Unrolling | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 2 | 17.01–17.01 |
| Kern-Ridge | Runde 2–3 | 333 | 0.0 % | 0.0 % | 0 / 0 | 0 / 0 | 21.36–21.36 |
| K37 | Runde ≥ 4 | 333 | 1.5 % | 2.4 % | 0 / 0 | 7 / 18 | 13.31–13.31 |
| GNN + E3 | Runde ≥ 4 | 333 | 1.5 % | 2.1 % | 0 / 0 | 8 / 23 | 13.29–13.29 |
| GNN ohne E3 | Runde ≥ 4 | 333 | 1.5 % | 1.5 % | 0 / 0 | 5 / 20 | 13.7–13.7 |
| Netz 2 + E3 | Runde ≥ 4 | 333 | 1.8 % | 2.1 % | 0 / 0 | 4 / 19 | 14.67–14.67 |
| Netz 2 ohne E3 | Runde ≥ 4 | 333 | 2.4 % | 3.3 % | 0 / 0 | 4 / 10 | 12.55–12.55 |
| Kontrolle | Runde ≥ 4 | 333 | 1.5 % | 2.1 % | 0 / 0 | 5 / 19 | 13.47–13.47 |
| Unrolling | Runde ≥ 4 | 333 | 2.4 % | 3.3 % | 0 / 0 | 5 / 19 | 10.03–10.03 |
| Kern-Ridge | Runde ≥ 4 | 333 | 1.2 % | 2.4 % | 0 / 0 | 4 / 13 | 13.67–13.67 |

## 3 · Struktur der Boxen

![03 boxstruktur](03_boxstruktur.png)

| Anlagen | Runde | n Koordinaten | Anteil endlich | Mittlere endliche Breite in u (ε=1 %) |
|---:|---|---:|---:|---:|
| 20 | Runde 1 | 5880 | 79.9% | 0.2908 |
| 20 | Runde 2–3 | 11760 | 46.6% | 0.6347 |
| 20 | Runde ≥ 4 | 95600 | 63.3% | 0.1415 |
| 30 | Runde 1 | 8820 | 67.4% | 0.6265 |
| 30 | Runde 2–3 | 17640 | 27.8% | 0.6194 |
| 30 | Runde ≥ 4 | 184590 | 50.6% | 0.5923 |
| 40 | Runde 1 | 11760 | 50.2% | 0.936 |
| 40 | Runde 2–3 | 23520 | 18.4% | 0.8956 |
| 40 | Runde ≥ 4 | 170800 | 29.1% | 1.025 |
| 50 | Runde 1 | 14700 | 42.1% | 1.142 |
| 50 | Runde 2–3 | 29400 | 15.7% | 1.156 |
| 50 | Runde ≥ 4 | 203300 | 33.8% | 0.9177 |

ε=0 · Median L2-/L3-Breite in λ bei 13771 endlichen Paaren mit positiver L3-Breite 1. L2 zusätzlich unbeschränkt in 2065 Koordinaten.

ε=0.01 · Median L2-/L3-Breite in λ bei 13771 endlichen Paaren mit positiver L3-Breite 1. L2 zusätzlich unbeschränkt in 2065 Koordinaten.

L5 enthält 600 Szenarien an gespeicherten B&C-Punkten. Größte absolute B&C-Lücke der ausgewählten Referenzläufe 0.04084.

## 4 · Label-Rauschen

![04 labelrauschen](04_labelrauschen.png)
Die beiden Wiederholungen verwenden das historische normierte Orakel. Ihre Werte allein geben noch keinen Aufschluss über die Mitgliedschaft in der unnormierten Optimalmenge. Die Modellfehler verwenden dieselben Zustände aus L6.

## 5 · Zweidimensionale Schnitte und Ankervariation

![05a schnitt gen101 20 100 50 00093](05a_schnitt_gen101_20_100_50_00093.png)
![05a schnitt gen101 20 100 50 00232](05a_schnitt_gen101_20_100_50_00232.png)
![05a schnitt gen101 20 100 50 00436](05a_schnitt_gen101_20_100_50_00436.png)
![05a schnitt gen102 20 100 50 00026](05a_schnitt_gen102_20_100_50_00026.png)

Die Polygone zeigen Schnitte im dargestellten Rechteck. Die übrigen Koordinaten sind beim ermittelten unnormierten Optimum fixiert. Marker sind Projektionen der Vorschläge auf die beiden Achsen.
![05b treppe gen101 20 100 50 00093](05b_treppe_gen101_20_100_50_00093.png)
![05b treppe gen101 20 100 50 00232](05b_treppe_gen101_20_100_50_00232.png)
![05b treppe gen101 20 100 50 00436](05b_treppe_gen101_20_100_50_00436.png)

## 6 · Änderungen der Daten

![06 glattheit](06_glattheit.png)

| Zustand | Änderung | Median Verschiebung endlicher Boxgrenzen in u | Geänderter Endlichkeitsstatus |
|---|---|---:|---:|
| gen101_20_100_50/00093 | q | 0.003147 | 0 |
| gen101_20_100_50/00093 | c | 0 | 0 |
| gen101_20_100_50/00232 | q | 0.004211 | 0 |
| gen101_20_100_50/00232 | c | 0 | 0 |
| gen101_20_100_50/00436 | q | 0.003554 | 0 |
| gen101_20_100_50/00436 | c | 5.551e-16 | 0 |

## 7 · Online-Cuts am B&C-Punkt

![07 online an ystern](07_online_an_ystern.png)

| Verfahren | Instanzen mit KP | Cuts bis KP | Median rel. Höhenverlust | Median RMS-Abstand zur Box in u | Median B&C-Zeit gelöster KP (s) |
|---|---:|---:|---:|---:|---:|
| Lbb | 12 | 13165 | 19.820% | 2.64 | 45.0 |
| GNN + E3 | 12 | 12404 | 19.627% | 2.661 | 19.1 |
| Netz 2 ohne E3 | 12 | 12788 | 18.457% | 2.659 | 37.9 |
| K37 | 12 | 12350 | 19.605% | 2.734 | 18.0 |
| Orakel σ 0,1 | 12 | 12738 | 18.703% | 2.577 | 6.6 |

Gezeigt sind gültige Zeilen mit positivem θ-Faktor bis zum gespeicherten KP-Stand 0,5 %. Die Normierung für die Online-Höhe ist max(|Qₛ(y*)|, 1), für u gilt θ=0, da kein Anker gespeichert ist. B&C-Zeiten verwenden gelöste Stände. Rohdaten enthalten auch die spätere Bahn.

## 8 · Güte und Kosten

![08 guete und kosten](08_guete_und_kosten.png)
Die Zeit je Vorschlag stammt aus dem Vorschlagsprotokoll des gesamten Laufs. Modelle ohne passenden Online-Arm haben keinen Messpunkt.

## Learnings

Die Folgerungen für das nächste Netzkonzept werden nach der Auswertung des vollständigen Laufs ergänzt.
