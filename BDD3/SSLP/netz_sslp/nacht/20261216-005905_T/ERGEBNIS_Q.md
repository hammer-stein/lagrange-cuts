# Nachtlauf Block Q: `20261216-005905_T`

Verfahren im Kopf von `netz_sslp/nacht_q.py`. Leitmaß aus Block M: **ersatz**. Maße größer = besser, „spät“ = Runde ≥ 4.

## Q1: exaktes Δ_j am gerundeten Anker

| Arm | Leitmaß spät | h Anker spät | G/G(λ*) spät | Treffer 1 % spät |
|---|--:|--:|--:|--:|
| kern_q1 | -0.813 | -1.702 | 0.070 | 0.024 |
| kern_delta_q1 | -0.769 | -1.644 | 0.101 | 0.030 |
| lam_stern | 0.999 | 0.998 | 1.000 | 0.877 |

## Q2: Q̂

| Arm | Leitmaß spät | h Anker spät | G/G(λ*) spät | Treffer 1 % spät |
|---|--:|--:|--:|--:|
| kern_alle | -0.813 | -1.702 | 0.070 | 0.024 |
| kern_qhat_delta | -0.810 | -1.689 | 0.068 | 0.030 |
| kern_qhat_grad | -0.782 | -1.643 | 0.077 | 0.024 |
| grad | -1.461 | -2.921 | 0.000 | 0.000 |
| lam_stern | 0.999 | 0.998 | 1.000 | 0.877 |

**Regel Q:** Δ_j exakt +5.4% gegen Kern-Ridge (Schwelle +5 %) → Q2 läuft.

## Q̂-Fehler auf zurückgehaltenen exakten Q1-Paaren (20 % der Zustände je Instanz)

- Q_s: mittlerer relativer Fehler 8.581%, Korrelation 0.819.
- Δ_j: Korrelation 0.802, Vorzeichen richtig 99.1%, Fehler / Streuung 2.89.

