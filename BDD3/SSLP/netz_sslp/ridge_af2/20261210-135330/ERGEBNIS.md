# Ridge-Pipeline, Stufe A.F2: neue Familien einzeln zum Kern A–D (Ziel λ_c)

Lauf `20261210-135330`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Daten aus `netz_sslp/ridge_daten/20261209-222232`. Dauer 13 min (Merkmale 6 min). Verfahren und Vorab-Regel im Kopf von `netz_sslp/ridge_af2.py`, Merkmale in `netz_sslp/ridge_merkmale_e.py`.

Familien: E1: e1_steig, e1_streu, e1_nbind, e1_abst, e1_ncut; E2: e2_nbruch, e2_bruchbed, e2_frei, e2_anteil; E3: e3_ab, e3_auf; E4: e4_aehnl, e4_naechst, e4_wmax, e4_da; E5: e5_dx, e5_kipp, e5_norm; E6: e6_da, e6_cut, e6_h, e6_bindet; E7: e7_anstieg, e7_gesamt, e7_ncuts.

## σ zum Label λ_c (alle Trainingszustände, außerhalb der Stichprobe) und Lernfehler

| Modell | Merkmale | σ Runde 1 | σ Runde 2–3 | σ Runde ≥ 4 | σ Runde alle | Lernfehler ≥ 4 |
|---|--:|--:|--:|--:|--:|--:|
| kern | 26 | 0.099 | 0.311 | 0.237 | 0.241 | 0.224 |
| kern_E1 | 31 | 0.082 | 0.311 | 0.236 | 0.240 | 0.220 |
| kern_E2 | 30 | 0.101 | 0.316 | 0.238 | 0.243 | 0.222 |
| kern_E3 | 28 | 0.098 | 0.313 | 0.231 | 0.237 | 0.218 |
| kern_E4 | 30 | 0.117 | 0.303 | 0.237 | 0.240 | 0.222 |
| kern_E5 | 29 | 0.094 | 0.302 | 0.238 | 0.241 | 0.223 |
| kern_E6 | 30 | 0.078 | 0.309 | 0.237 | 0.241 | 0.221 |
| kern_E7 | 29 | 0.082 | 0.288 | 0.239 | 0.239 | 0.217 |

## Mastergewinn des Cuts an der Vorhersage (Bewertungsstichprobe)

500 Zustände; ΣG/ΣG*.

| Modell | Runde 1 | Runde 2–3 | Runde ≥ 4 | Runde alle | G = 0 (≥ 4) |
|---|--:|--:|--:|--:|--:|
| kern | 0.972 | 0.892 | 0.605 | 0.829 | 0.42 |
| kern_E1 | 0.972 | 0.892 | 0.611 | 0.832 | 0.40 |
| kern_E2 | 0.972 | 0.889 | 0.603 | 0.828 | 0.41 |
| kern_E3 | 0.965 | 0.893 | 0.621 | 0.832 | 0.39 |
| kern_E4 | 0.973 | 0.896 | 0.607 | 0.832 | 0.42 |
| kern_E5 | 0.970 | 0.896 | 0.600 | 0.829 | 0.41 |
| kern_E6 | 0.979 | 0.900 | 0.607 | 0.835 | 0.43 |
| kern_E7 | 0.980 | 0.896 | 0.618 | 0.838 | 0.40 |

## Vorab-Regel

Signifikant: ΣG gegenüber dem Kern mindestens 1% höher und 90-%-Intervall ganz über 0.

| Familie | Änderung ΣG | 90-%-Intervall | ΣG Runde ≥ 4 | σ ≥ 4 gegen Kern | Lernfehler ≥ 4 gegen Kern | signifikant |
|---|--:|--:|--:|--:|--:|---|
| E1 | +0.3% | [-0.4%; +1.0%] | +1.0% | -0.4% | -1.5% | nein |
| E2 | -0.2% | [-0.5%; +0.1%] | -0.3% | +0.6% | -0.5% | nein |
| E3 | +0.4% | [-0.3%; +1.3%] | +2.6% | -2.5% | -2.6% | nein |
| E4 | +0.3% | [-0.1%; +0.6%] | +0.3% | +0.0% | -0.8% | nein |
| E5 | -0.1% | [-0.7%; +0.7%] | -0.8% | +0.6% | -0.1% | nein |
| E6 | +0.7% | [+0.1%; +1.3%] | +0.3% | +0.1% | -1.3% | nein |
| E7 | +1.0% | [+0.2%; +1.9%] | +2.1% | +0.9% | -2.9% | ja |

**In die nächste Runde (Kombinationen): E7.**
