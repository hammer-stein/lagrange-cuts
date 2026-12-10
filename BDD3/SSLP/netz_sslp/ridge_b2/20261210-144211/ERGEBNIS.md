# Ridge-Pipeline, Stufe B2: Z3 um drei Vorhersagen, frische Stichprobe

Lauf `20261210-144211`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Vorhersagen aus `netz_sslp/ridge_af2/20261210-142521_kombi_E13467` (kern, E13467) und diesem Lauf (E1467). 500 frische Zustände auf 12 Instanzen. Dauer 7 min. Verfahren und Vorab-Regel im Kopf von `netz_sslp/ridge_b2.py`.

| Arm | Runde | n | ΣG/ΣG* | G = 0 | q Median | MILPs Mittel | Zeit Mittel (s) |
|---|---|--:|--:|--:|--:|--:|--:|
| kern | 1 | 37 | 0.970 | 0.00 | 0.97 | 1.00 | 1.14 |
| kern | 2–3 | 73 | 0.896 | 0.00 | 0.88 | 1.00 | 0.64 |
| kern | ≥ 4 | 390 | 0.678 | 0.00 | 0.51 | 2.46 | 1.24 |
| kern | alle | 500 | 0.857 | 0.00 | 0.61 | 2.14 | 1.14 |
| E13467 | 1 | 37 | 0.990 | 0.00 | 0.99 | 1.00 | 1.20 |
| E13467 | 2–3 | 73 | 0.901 | 0.00 | 0.86 | 1.00 | 0.62 |
| E13467 | ≥ 4 | 390 | 0.705 | 0.00 | 0.51 | 2.20 | 1.14 |
| E13467 | alle | 500 | 0.873 | 0.00 | 0.63 | 1.94 | 1.07 |
| E1467 | 1 | 37 | 0.987 | 0.00 | 0.99 | 1.00 | 1.15 |
| E1467 | 2–3 | 73 | 0.897 | 0.00 | 0.86 | 1.00 | 0.54 |
| E1467 | ≥ 4 | 390 | 0.689 | 0.00 | 0.52 | 2.28 | 1.16 |
| E1467 | alle | 500 | 0.866 | 0.00 | 0.59 | 2.00 | 1.07 |

## Vergleiche (ΣG, alle Runden; 90-%-Cluster-Bootstrap über Instanzen)

| Vergleich | Änderung ΣG | 90-%-Intervall | ΣG Runde ≥ 4 | erfüllt (≥ +1 %, Intervall > 0) |
|---|--:|--:|--:|---|
| E13467 gegen kern | +1.9% | [+0.9%; +2.8%] | +4.0% | ja |
| E1467 gegen kern | +1.1% | [-0.1%; +2.2%] | +1.7% | nein |
| E13467 gegen E1467 | +0.8% | [+0.4%; +1.2%] | +2.3% | nein |

**Vorab-Regel: kern (Kombination auf frischer Stichprobe nicht bestätigt).**

Prüfung: Master-Wiederaufbau größte relative Abweichung 1.5e-14.
