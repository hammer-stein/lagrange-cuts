# Ridge-Pipeline, Stufe A.F2, Kombination: Kern + E1,3,4,6,7 gegen Kern (Ziel λ_c)

Lauf `20261210-142521_kombi_E13467`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Merkmale E aus `netz_sslp/ridge_af2/20261210-135330`. Dauer 4 min. Verfahren im Kopf von `netz_sslp/ridge_af2_kombi.py`.

## σ zum Label λ_c und Lernfehler

| Modell | Merkmale | σ Runde 1 | σ Runde 2–3 | σ Runde ≥ 4 | σ Runde alle | Lernfehler ≥ 4 |
|---|--:|--:|--:|--:|--:|--:|
| kern | 26 | 0.099 | 0.311 | 0.237 | 0.241 | 0.224 |
| kern_E13467 | 44 | 0.087 | 0.283 | 0.231 | 0.232 | 0.208 |

## Mastergewinn des Cuts an der Vorhersage (500 Zustände), ΣG/ΣG*

| Modell | Runde 1 | Runde 2–3 | Runde ≥ 4 | Runde alle |
|---|--:|--:|--:|--:|
| kern | 0.972 | 0.892 | 0.605 | 0.829 |
| kern_E13467 | 0.984 | 0.901 | 0.633 | 0.846 |

## Vergleich gegen den Kern

ΣG +1.9% [+1.2%; +2.8%] (90-%-Cluster-Bootstrap über Instanzen), Runde ≥ 4 +4.5%; einzeln besser / schlechter 223 / 129.

**Signifikante Verbesserung gegenüber dem Kern** (Regel: ΣG ≥ +1% und Intervall ganz über 0).
