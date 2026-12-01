# Literatur: Etablierte Klassen, auf denen gesuchte Lagrange-Multiplikatoren sich lohnen

Stand: 22.10.2026 · Zweck: Kandidaten für S0 (Einsatzklasse) in `lagrange-cuts-ml-notizen.md`

Gesucht waren Arbeiten, die auf etablierten Klassen zeigen, dass eine echte Multiplikatorsuche (Bundle oder verwandte stabilisierte Verfahren) besser ist als billige Cuts (Benders, SB). Keine Arbeit sagt wörtlich „Bundle ist das beste Verfahren“. Es gibt zwei Arten von Belegen:

1. **Lagrange-Cuts gegen SB/Benders in Benders-Verfahren.** Die Frage dort ist, wo die Steigung des LP-Duals nicht reicht. Das ist die Frage von S0.
2. **Bundle gegen andere Löser des Lagrange-Duals.** Die Frage dort ist, mit welchem Verfahren man die Multiplikatoren sucht.

## 1 Klassen, auf denen SB die Steigung verfehlt

| Klasse | Quelle der Instanzen | Beleg | Ergebnis |
|---|---|---|---|
| **CFL-S**: stochastische kapazitierte Standortplanung, binäre erste Stufe, stetige zweite | OR-Library CAP, stochastische Fassung | Rahmaniani et al. 2020 (BDD), Tab. 1 und 4 | Wurzellücke: Benders 18,6 %, nur SB 17,8 %, mit Lagrange-Cuts 1,2–1,5 %. Branch-and-Cut: Benders löst 0/16, BDD 15/16. Wurzel aber etwa 31-mal langsamer (1 878 s gegen 60 s). |
| **FMCND**: Fixkosten-Mehrgüter-Netzwerkdesign, stochastische Nachfrage | R-Instanzen r04–r10 (Crainic et al.) | Rahmaniani et al. 2020 | Wurzellücke: Benders 20,7 %, nur SB 16,4 %, mit Lagrange-Cuts 5,8–6,0 %. Branch-and-Cut: 14/35 gegen 26–27/35 gelöst. |
| **SNIP**: stochastische Netzwerk-Interdiktion, binäre erste Stufe, stetige zweite | Pan, Morton 2008 | Rahmaniani et al. 2020; Chen, Luedtke 2022 | Nur SB bringt nichts (29,67 % gegen 29,68 %). Lagrange 20,7 % (BDD) bzw. von 28,0 % auf 3,0 % (Chen, Luedtke, eingeschränkte Suche). Das Lagrange-Verfahren von BDD schließt keine 75 % der Lücke, exakte Separation schafft oft keine Iteration pro Stunde. Die Wahl des Suchverfahrens zählt hier. |
| **SSLP** (Modell nach Ntaimo, Sen; Instanzen bei Chen, Luedtke selbst erzeugt, nicht SIPLIB: 24 Instanzen, m = 20–50, \|S\| ∈ {50, 200}, Dateien in `rchen234/SIP_LAG`; Kapazität in den Dateien 1,5 · Σ d / m statt Σ d / m wie im Paper; Korrektur 18.11.2026) | Ntaimo, Sen 2005 | Chen, Luedtke 2022 | LP-Lücke 44,4 % → 0,7 % mit Lagrange-Cuts an der Wurzel (gebrochene Masterpunkte). Ihr BDD3-Nachbau liegt je Instanz als Schrankenverlauf im Repo vor (nur Ergebnisse, kein Code). Ein SB-Vergleich ist nur als Grafik berichtet. Laut Bansal, Küçükyavuz 2024 sind auf SSLP Integer-L-Shaped-Cuts im Wechselverfahren schneller als die eingeschränkte Lagrange-Suche. |
| **DCAP** (SIPLIB), gemischt-ganzzahlige erste Stufe | Ahmed, Garcia 2003 | Kim, Zavala 2018 (DSP) | Benders mit relaxierter zweiter Stufe: Lücke bis 86 % (dcap332), duale Zerlegung 0,05–0,15 %. Das ist Lagrange gegen LP, nicht gegen SB. |
| **GEP**: Erzeugungsausbau, mehrstufig | Zou et al. 2019; Jin et al. 2011 | Bansal, Küçükyavuz 2024 | „Default Lagrangian cuts outperform the other combinations“. Gelöst mit BFGS, nicht mit Bundle. SB ist nicht verglichen. |
| **SMKP** (SIPLIB), mehrstufig erweitert | Angulo, Ahmed, Dey 2016 | Bansal, Küçükyavuz 2024 | Gegenbeispiel: Lagrange-Cuts allein haben 52–68 % Lücke, im Wechsel mit Benders 2–4 %. |
| **CLSP, CFLP**: Losgrößen und Standortplanung, mehrstufig | eigene Instanzen | Füllner, Sun, Rebennack (IJOC) | Lagrange mit Level-Bundle. Normierte Lagrange-Cuts geben bessere untere Schranken als SB auf CLSP. Auf CFLP sind sie nur mit bestimmten Kernpunkten sehr stark, dann aber sehr langsam. |

## 2 Bundle gegen andere Löser des Lagrange-Duals

| Klasse | Beleg | Ergebnis |
|---|---|---|
| FMCND (Lagrange-Relaxation, deterministisch) | Crainic, Frangioni, Gendron 2001, Discrete Appl. Math. 112 | Bundle insgesamt besser als Subgradient: schneller, robuster gegenüber Relaxation, Instanz und Startparametern. |
| FMCND | Frangioni, Gorgone, Gendron 2017, Math. Program. Comput. (CIRRELT-2015-41) | Bundle mit Disaggregation ist oft am besten bei hoher Genauigkeit. Subgradient-Verfahren sind bei loser Toleranz konkurrenzfähig. Kleine Instanzen: LP-Löser am besten. Große: Der Master des Bundles wird teuer. |
| SIPLIB DCAP und SSLP, stochastisches Unit Commitment | Kim, Zavala 2018 (DSP) | Schnittebenen per Innere-Punkte-Verfahren (stabilisiert, bundle-verwandt): bis 199-mal schneller als Subgradient, bis 7-mal schneller als Simplex-Schnittebenen. Subgradient erreicht die optimale Schranke nicht. |
| Stochastisches Unit Commitment (hydro-thermisch, VEAG) | Gröwe-Kuska, Kiwiel, Nowak, Römisch, Wegner, um 2002 | Proximales Bundle (NOA 3.0) als Löser der Wahl, ohne direkten Vergleich. |
| Unit Commitment | Borghetti et al. 2003; van Ackooij, Malick 2016 (Ann. Oper. Res. 238); Kim, Petra, Zavala 2019 | Bundle ist der Standard für Lagrange-Zerlegung im Unit Commitment, warm gestartet und asynchron parallel. |

## 3 Einordnung für das Projekt

- **Die stärksten Kandidaten sind CFL-S, SNIP und FMCND.** Alle drei haben eine binäre erste Stufe, sind etabliert, und SB-Cuts bringen dort wenig oder nichts, während gesuchte Multiplikatoren viel bringen. CFL-S ist SSLP am nächsten (Standortplanung).
- **Die Gewinne liegen an gebrochenen Masterpunkten.** Gemessen wurden sie an der Wurzel, also im LP-relaxierten Master. Das passt zum gebrochenen Anker x̂ in S1, also zu Methode A. Bei stetiger zweiter Stufe ist der Benders-Cut an binärem x^k schon exakt. Für Methode B gibt es dort deshalb keinen Spielraum.
- **Die Suche ist teuer.** Auf CFL-S kostet sie die 31-fache Wurzelzeit, und auf SNIP entscheidet das Suchverfahren über Erfolg oder Misserfolg. Das ist genau die Nische, in der ein Netz für die Steigung Wert hätte.
- **Gegenbeispiele:** SMKP (Lagrange allein schwach) und SSLP (nach Bansal, Küçükyavuz 2024 reichen billigere Cuts).

## 4 Nicht geprüft

- Volltext von Zou, Ahmed, Sun 2019 (Vergleich der Cut-Typen auf GEP).
- Die genaue Herkunft der CFL-S-Instanzen bei Rahmaniani et al.
- Zeitschriftenangaben von Kim, Zavala 2018 und Kim, Petra, Zavala 2019.
- Testklassen von Deng, Xie 2024.
- Lim, Linderoth, Luedtke, Wright 2019 (Subgradient, parallel, zwei SIPLIB-Familien): kein Bundle-Vergleich im Abstract.

## Quellen

- Rahmaniani et al., The Benders Dual Decomposition Method, CIRRELT-2018-03: https://cirrelt.ca/documentstravail/cirrelt-2018-03.pdf
- Chen, Luedtke, On Generating Lagrangian Cuts for Two-Stage Stochastic Integer Programs: https://arxiv.org/pdf/2106.04023
- Bansal, Küçükyavuz, A computational study of cutting-plane methods for multi-stage stochastic integer programs: https://arxiv.org/html/2405.02533v1
- Kim, Zavala, Algorithmic innovations and software for the dual decomposition method: https://optimization-online.org/wp-content/uploads/2015/06/4960.pdf
- Füllner, Sun, Rebennack, A new framework to generate Lagrangian cuts (IJOC-Fassung: doi 10.1287/ijoc.2024.1039): https://optimization-online.org/wp-content/uploads/2024/08/manuscriptOwnTemplate.pdf
- Crainic, Frangioni, Gendron 2001: https://arpi.unipi.it/handle/11568/178562
- Frangioni, Gorgone, Gendron, CIRRELT-2015-41: https://www.cirrelt.ca/DocumentsTravail/CIRRELT-2015-41.pdf
- Gröwe-Kuska et al., Power Management in a Hydro-Thermal System under Uncertainty by Lagrangian Relaxation: https://www.mathematik.hu-berlin.de/~romisch/papers/GrKNRW02.pdf
- van Ackooij, Malick 2016: https://link.springer.com/10.1007/s10479-015-2029-8
- Kim, Petra, Zavala 2019, asynchronous bundle-trust-region: https://redi.cedia.edu.ec/document/20292
- SIPLIB: https://www2.isye.gatech.edu/%7esahmed/siplib

## 5 Nachprüfung 01.12.2026: Wurde RLS auf SNIP übertroffen?

RLS = Restricted Lagrangian Cut Separation (Chen, Luedtke 2022). Geprüft im Volltext: Chen, Luedtke 2022; Chen, Luedtke 2022 (sparse disjunktive Cuts, arXiv:2111.07855); Luo, Gao 2024; ADPBA (arXiv:2312.16445); Deng, Xie 2024; Bansal, Küçükyavuz 2024 und 2026 (arXiv:2602.05974); Füllner, Sun, Rebennack 2024; Fang, Sin, Byeon 2025/26 (Disjunctive Benders, arXiv:2506.03561 v3).

- **Keine Arbeit vergleicht auf SNIP gegen RLS.** Die Nachfolger zur Lagrange-Separation testen auf SSLP, SSLPV, smcf (ADPBA), DCAP, CLSP, SMKP. SNIP kommt nach 2022 nur in zwei Arbeiten vor, beide ohne Lagrange-Cuts als Vergleich.
- **Auf SNIP ist RLS nicht das beste Lösungsverfahren.** Chen, Luedtke Tab. 4: Benders-Branch-and-Cut mit Gurobi-Presolve und -Cuts (BBC) löst 20/20 in 163 s im Mittel, mit RLS-Cuts an der Wurzel (LBC) 2 333 s. Nur ohne Gurobi-Cuts (Tab. 5) gewinnt LBC (20/20 gegen 9/20). Fang, Sin, Byeon: gewöhnliches Benders-B&C löst alle 70 Instanzen snipno 3/4 in 194 s im Mittel; „relatively easy under the BD framework“. RLS ist auf SNIP also die beste bekannte **Wurzelschranke** aus Lagrange-Cuts (28,0 % → 3,0 %), aber nicht nötig zum Lösen.
- **Auf SSLP ist RLS das robusteste Verfahren in den Vergleichen.** Chen, Luedtke Tab. 2: LBC löst 24/24, BBC 0/24, DSP 12/12 bei |S| = 50 (etwas schneller als LBC, 1 259 s gegen 1 496 s), aber nur 7/12 bei |S| = 200. SSLPV (Tab. 3): LBC 18/24, BBC 0/24, DSP 5/24. SSLP mit den Instanzen von Chen, Luedtke ist zudem der gemeinsame Prüfstand der Nachfolger (Luo, Gao; ADPBA).
- **Korrektur zu Abschnitt 1/3:** Bansal, Küçükyavuz 2024 nutzen andere SSLP-Instanzen (Ntaimo, Sen, SIPLIB) und ein Wechselverfahren; ihr Befund „billigere Cuts reichen“ gilt nicht für die Instanzen von Chen, Luedtke.
