# Ridge-Pipeline, Stufe A.F: Ablation nach Merkmalsfamilien (Ziel λ_c)

Lauf `20261210-125727`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Daten aus `netz_sslp/ridge_daten/20261209-222232`. Dauer 6 min. Verfahren und Vorab-Regel im Kopf von `netz_sslp/ridge_af.py`.

## σ zum Label λ_c (alle Trainingszustände, außerhalb der Stichprobe)

| Modell | Spalten | Runde 1 | Runde 2–3 | Runde ≥ 4 | Runde alle | α je Faltung |
|---|--:|--:|--:|--:|--:|---|
| C_lin | 7 | 0.340 | 0.462 | 0.327 | 0.348 | {'0': 1.0, '1': 1.0, '2': 0.1} |
| CA_lin | 14 | 0.283 | 0.422 | 0.274 | 0.297 | {'0': 10.0, '1': 1.0, '2': 0.1} |
| CAB_lin | 20 | 0.258 | 0.411 | 0.260 | 0.283 | {'0': 100.0, '1': 10.0, '2': 0.1} |
| CABD_lin | 26 | 0.091 | 0.361 | 0.250 | 0.259 | {'0': 100.0, '1': 10.0, '2': 0.1} |
| C_quad | 35 | 0.206 | 0.416 | 0.302 | 0.314 | {'0': 100.0, '1': 0.1, '2': 100.0} |
| CA_quad | 119 | 0.089 | 0.375 | 0.249 | 0.261 | {'0': 100.0, '1': 0.1, '2': 100.0} |
| CAB_quad | 230 | 0.111 | 0.363 | 0.242 | 0.255 | {'0': 1000.0, '1': 10.0, '2': 1000.0} |
| CABD_quad | 377 | 0.099 | 0.311 | 0.237 | 0.241 | {'0': 10000.0, '1': 10.0, '2': 1000.0} |

## Mastergewinn der Vorhersagen (Bewertungsstichprobe)

500 Zustände auf 12 Instanzen; ΣG/ΣG* mit G* = Gewinn des Cuts an λ*.

| Modell | Runde 1 | Runde 2–3 | Runde ≥ 4 | Runde alle | G = 0 (Runde ≥ 4) |
|---|--:|--:|--:|--:|--:|
| C_lin | 0.764 | 0.710 | 0.406 | 0.633 | 0.65 |
| CA_lin | 0.875 | 0.811 | 0.545 | 0.750 | 0.46 |
| CAB_lin | 0.900 | 0.804 | 0.521 | 0.748 | 0.45 |
| CABD_lin | 0.977 | 0.839 | 0.548 | 0.796 | 0.45 |
| C_quad | 0.850 | 0.731 | 0.409 | 0.672 | 0.65 |
| CA_quad | 0.974 | 0.819 | 0.568 | 0.795 | 0.45 |
| CAB_quad | 0.964 | 0.821 | 0.583 | 0.797 | 0.42 |
| CABD_quad | 0.972 | 0.892 | 0.605 | 0.830 | 0.42 |

## Vorab-Regel

Einfachstes Modell mit σ (alle und Runde ≥ 4) höchstens 2% über dem vollen Modell CABD_quad und ΣG höchstens 1% darunter.

| Modell | σ alle / voll | σ ≥ 4 / voll | ΣG / voll | 90-%-Intervall ΣG (gegen voll) | erfüllt |
|---|--:|--:|--:|--:|---|
| C_lin | 1.442 | 1.381 | 0.763 | [-26.8%; -21.8%] | nein |
| CA_lin | 1.232 | 1.156 | 0.904 | [-11.3%; -7.2%] | nein |
| CAB_lin | 1.175 | 1.097 | 0.902 | [-11.6%; -7.7%] | nein |
| CABD_lin | 1.076 | 1.055 | 0.960 | [-5.9%; -2.5%] | nein |
| C_quad | 1.301 | 1.276 | 0.810 | [-24.2%; -15.4%] | nein |
| CA_quad | 1.085 | 1.052 | 0.959 | [-5.8%; -2.5%] | nein |
| CAB_quad | 1.056 | 1.023 | 0.961 | [-5.4%; -2.4%] | nein |
| CABD_quad | 1.000 | 1.000 | 1.000 | [+0.0%; +0.0%] | ja |

**Gewähltes Modell: CABD_quad.**

Prüfung: Master-Wiederaufbau größte relative Abweichung 1.5e-14.
