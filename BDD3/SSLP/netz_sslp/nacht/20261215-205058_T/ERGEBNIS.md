# Nachtlauf Block T und M: `20261215-205058_T`

Exakte Bewertung außerhalb der Stichprobe auf den zertifizierten Zuständen der Funktionsanalyse mit Runde ≥ 2 (Spalten „spät“: Runde ≥ 4). Maße größer = besser: relative Höhe (auf [−3, 1] geklemmt) an Anker, y*, ŷ_next, soft-min (τ 0.1), Mastergewinn relativ zu λ*, Treffer der 1-%-Nahoptimalmenge. Verfahren: `netz_sslp/hoehe.py`, `hoehe_torch.py`, `nacht_t.py`.

## Maße je Arm (alle / spät)

| Arm | h Anker | h y* | h ŷ_next | soft-min | G/G(λ*) | Treffer 1 % | Treffer 0 |
|---|--:|--:|--:|--:|--:|--:|--:|
| szen_ohne_e3 | -0.533 / -1.687 | -0.379 / -1.351 | -0.595 / -1.709 | -1.021 / -2.056 | 0.289 / 0.060 | 0.017 / 0.033 | 0.012 / 0.024 |
| k37 | -0.489 / -1.599 | -0.359 / -1.450 | -0.543 / -1.639 | -0.956 / -2.012 | 0.332 / 0.093 | 0.012 / 0.024 | 0.008 / 0.015 |
| gnn | -0.512 / -1.702 | -0.397 / -1.539 | -0.587 / -1.746 | -1.016 / -2.123 | 0.323 / 0.077 | 0.011 / 0.021 | 0.008 / 0.015 |
| kern | -0.547 / -1.674 | -0.423 / -1.522 | -0.625 / -1.714 | -1.035 / -2.080 | 0.284 / 0.070 | 0.012 / 0.024 | 0.006 / 0.012 |
| lam_stern | 0.999 / 0.998 | 0.786 / 0.837 | 0.763 / 0.808 | 0.625 / 0.707 | 1.000 / 1.000 | 0.911 / 0.877 | 0.020 / 0.033 |
| sigma0.1 | -0.791 / -2.150 | -0.805 / -1.984 | -0.957 / -2.242 | -1.435 / -2.572 | 0.191 / 0.012 | 0.002 / 0.003 | 0.002 / 0.003 |
| sigma0.3 | -1.844 / -2.900 | -2.011 / -2.857 | -1.989 / -2.915 | -2.411 / -3.037 | 0.030 / 0.000 | 0.000 / 0.000 | 0.000 / 0.000 |
| SU-A | -0.057 / -0.863 | 0.109 / -0.525 | -0.205 / -0.906 | -0.531 / -1.274 | 0.383 / 0.115 | 0.023 / 0.045 | 0.018 / 0.036 |
| SU-B | -0.091 / -0.891 | 0.263 / -0.357 | -0.115 / -0.866 | -0.407 / -1.217 | 0.445 / 0.127 | 0.021 / 0.042 | 0.015 / 0.030 |
| SU-C | -0.097 / -0.905 | 0.255 / -0.384 | -0.127 / -0.895 | -0.416 / -1.237 | 0.447 / 0.129 | 0.020 / 0.039 | 0.015 / 0.030 |
| U-A | -0.007 / -0.777 | 0.134 / -0.433 | -0.194 / -0.816 | -0.507 / -1.161 | 0.364 / 0.125 | 0.020 / 0.039 | 0.018 / 0.036 |
| U-B | -0.067 / -0.856 | 0.321 / -0.201 | -0.068 / -0.814 | -0.358 / -1.142 | 0.466 / 0.144 | 0.012 / 0.024 | 0.009 / 0.018 |
| U-C | -0.023 / -0.776 | 0.309 / -0.268 | -0.041 / -0.743 | -0.326 / -1.081 | 0.467 / 0.146 | 0.015 / 0.030 | 0.012 / 0.024 |
| ensemble | -0.035 / -0.823 | 0.114 / -0.517 | -0.181 / -0.862 | -0.509 / -1.230 | 0.389 / 0.120 | 0.024 / 0.048 | 0.018 / 0.036 |

## Block M: welches Maß sagt online voraus?

Mittlere Rangkorrelation innerhalb der 12 Instanzen über die Online-Arme des Freigabelaufs (Netz 2, K37, GNN + E3, Orakel σ 0,1) zwischen Maß und Zeit; negativ = besseres Maß, kürzere Zeit.

| Maß | Gesamtzeit ohne Vorschlag | Wirt ohne Vorschlag | B&C |
|---|--:|--:|--:|
| h_anker | -0.02 | -0.33 | 0.10 |
| h_ystern | -0.07 | -0.32 | 0.15 |
| h_naechster | -0.18 | -0.53 | 0.25 |
| softmin | -0.13 | -0.45 | 0.23 |
| G_rel | -0.20 | -0.47 | 0.25 |
| treffer_1 | -0.19 | -0.29 | 0.11 |
| treffer_0 | -0.18 | -0.28 | 0.13 |

**Regel M:** bestes Maß G_rel (ρ -0.20); Leitmaß: **ersatz** (Ersatzregel: mittlerer Wert aus h Anker und G/G(λ*), kein Maß mit ρ ≤ −0,7)

## Regel T

| Ebene | Siegerzelle | Leitmaß spät | Netz 2 überwacht | relativ | Faltungen besser | trägt offline |
|---|---|--:|--:|--:|--:|---|
| SU | SU-A | -0.374 | -0.814 | +54.0% | 3/3 | ja |
| U | U-C | -0.315 | -0.814 | +61.3% | 3/3 | ja |

## T6: Ensemble und Kalibrierung (5 Saaten des SU-Siegers)

- Rangkorrelation Streuung ↔ Höhenverlust am Anker: ρ = -0.30 (618 Zustände), nicht kalibriert (Schwelle ρ ≥ 0,3).
- Gating (nur Streuung ≤ Median): h Anker -0.057 → -0.276, Treffer 1 % 0.003 → 0.003.
- Ensemble-Mittel h Anker -0.035 (Zeile „ensemble“ oben).
