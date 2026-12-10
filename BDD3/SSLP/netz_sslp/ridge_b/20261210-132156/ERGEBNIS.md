# Ridge-Pipeline, Stufe B: Z3 um die Ridge-Vorhersage

Lauf `20261210-132156`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Zustände aus `netz_sslp/ridge_daten/20261209-222232`, Vorhersagen aus `netz_sslp/ridge_zv/20261210-112457`. Dauer 9 min. Verfahren und Vorab-Regel im Kopf von `netz_sslp/ridge_b.py`.

500 Zustände auf 12 Instanzen. ΣG/ΣG*: Gewinn des eingefügten Cuts relativ zum Cut an λ*; q = h(Cut)/h*; ohne Cut G = q = 0.

## Runde 1 (n = 35)

| Arm | ΣG/ΣG* | G/G* Median | G = 0 | q Median | q ≥ 0,9 | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_c | 0.972 | 0.961 | 0.00 | 0.96 | 0.94 | 1.00 | 1.04 |
| Z3_p1 | 0.948 | 0.950 | 0.00 | 0.95 | 0.94 | 1.00 | 0.97 |
| Z3_s0.1 | 0.885 | 0.884 | 0.00 | 0.88 | 0.34 | 1.00 | 0.57 |
| Z3_s0.3 | 0.652 | 0.647 | 0.00 | 0.66 | 0.00 | 1.03 | 0.20 |
| RLS | 0.815 | 0.829 | 0.00 | 7.38 | 0.89 | 3.71 | 0.21 |

## Runde 2–3 (n = 57)

| Arm | ΣG/ΣG* | G/G* Median | G = 0 | q Median | q ≥ 0,9 | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_c | 0.892 | 0.894 | 0.00 | 0.88 | 0.40 | 1.00 | 0.60 |
| Z3_p1 | 0.891 | 0.869 | 0.00 | 0.86 | 0.37 | 1.00 | 0.49 |
| Z3_s0.1 | 0.850 | 0.838 | 0.00 | 0.85 | 0.11 | 1.00 | 0.40 |
| Z3_s0.3 | 0.527 | 0.511 | 0.00 | 0.56 | 0.00 | 1.11 | 0.12 |
| RLS | 0.618 | 0.624 | 0.00 | 0.60 | 0.02 | 3.63 | 0.38 |

## Runde ≥ 4 (n = 408)

| Arm | ΣG/ΣG* | G/G* Median | G = 0 | q Median | q ≥ 0,9 | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_c | 0.670 | 0.473 | 0.00 | 0.49 | 0.01 | 2.53 | 1.23 |
| Z3_p1 | 0.653 | 0.467 | 0.00 | 0.52 | 0.02 | 2.25 | 0.98 |
| Z3_s0.1 | 0.600 | 0.446 | 0.00 | 0.55 | 0.02 | 2.57 | 1.29 |
| Z3_s0.3 | 0.277 | 0.270 | 0.00 | 0.39 | 0.00 | 3.76 | 1.12 |
| RLS | 0.381 | 0.346 | 0.00 | 0.38 | 0.00 | 4.47 | 1.23 |

## Runde alle (n = 500)

| Arm | ΣG/ΣG* | G/G* Median | G = 0 | q Median | q ≥ 0,9 | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_c | 0.850 | 0.567 | 0.00 | 0.56 | 0.12 | 2.25 | 1.15 |
| Z3_p1 | 0.836 | 0.556 | 0.00 | 0.61 | 0.12 | 2.02 | 0.92 |
| Z3_s0.1 | 0.783 | 0.558 | 0.00 | 0.60 | 0.05 | 2.28 | 1.14 |
| Z3_s0.3 | 0.492 | 0.324 | 0.00 | 0.44 | 0.00 | 3.27 | 0.94 |
| RLS | 0.614 | 0.396 | 0.00 | 0.42 | 0.07 | 4.32 | 1.06 |

## Vergleiche (ΣG, alle Runden; 90-%-Cluster-Bootstrap über Instanzen)

| Vergleich | Änderung ΣG | 90-%-Intervall | Einzeln besser / schlechter |
|---|--:|--:|--:|
| Z3_c gegen Z3_s0.3 | +72.6% | [+65.6%; +81.8%] | 394 / 106 |
| Z3_c gegen RLS | +38.4% | [+25.3%; +54.8%] | 350 / 150 |
| Z3_c gegen Z3_s0.1 | +8.6% | [+5.7%; +10.7%] | 311 / 189 |
| Z3_p1 gegen Z3_c | -1.7% | [-2.6%; -0.3%] | 233 / 267 |

## Vorab-Regel

Freigabe außer ΣG(Z3_c) mindestens 3% unter ΣG(Z3_s0.3) mit 90-%-Intervall ganz unter 0: Änderung +72.6% [+65.6%; +81.8%].

**Freigabe für den Online-Test.**

Prüfung: Master-Wiederaufbau größte relative Abweichung 1.5e-14.
