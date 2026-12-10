# Ridge-Pipeline, Stufe B3: Kern + E13467 gegen je eine Familie weniger

Lauf `20261210-145832`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), 500 frische Zustände (wie `netz_sslp/ridge_b2/20261210-144211`). Dauer 12 min. Verfahren im Kopf von `netz_sslp/ridge_b3.py`; keine Vorab-Regel.

## Modelle (σ zum Label λ_c, alle Trainingszustände)

| Modell | Merkmale | σ alle | σ ≥ 4 | Lernfehler ≥ 4 |
|---|--:|--:|--:|--:|
| E13467 | 44 | 0.232 | 0.231 | 0.208 |
| E3467 | 39 | 0.230 | 0.232 | 0.208 |
| E1367 | 40 | 0.232 | 0.231 | 0.209 |
| E1347 | 40 | 0.234 | 0.233 | 0.212 |
| E1346 | 41 | 0.235 | 0.230 | 0.212 |

## Z3 um die Vorhersage

| Arm | ΣG/ΣG* 1 | ΣG/ΣG* 2–3 | ΣG/ΣG* ≥ 4 | ΣG/ΣG* alle | MILPs ≥ 4 | Zeit ≥ 4 (s) |
|---|--:|--:|--:|--:|--:|--:|
| E13467 | 0.990 | 0.901 | 0.700 | 0.872 | 2.33 | 1.17 |
| E3467 | 0.993 | 0.907 | 0.705 | 0.876 | 2.18 | 1.09 |
| E1367 | 0.989 | 0.898 | 0.701 | 0.871 | 2.18 | 1.07 |
| E1347 | 0.984 | 0.898 | 0.702 | 0.869 | 2.19 | 1.08 |
| E1346 | 0.983 | 0.897 | 0.701 | 0.868 | 2.23 | 1.10 |

## Beitrag jeder Familie: E13467 gegen ohne sie (ΣG; 90-%-Cluster-Bootstrap über Instanzen)

| ohne | Änderung ΣG durch die Familie | 90-%-Intervall | Runde ≥ 4 | Einzeln besser / schlechter | ΔMILPs ≥ 4 |
|---|--:|--:|--:|--:|--:|
| E1 | -0.5% | [-0.8%; -0.3%] | -0.7% | 233 / 266 | +0.16 |
| E4 | +0.1% | [-0.1%; +0.4%] | -0.1% | 273 / 226 | +0.16 |
| E6 | +0.3% | [-0.1%; +0.8%] | -0.3% | 251 / 248 | +0.15 |
| E7 | +0.4% | [-0.4%; +1.2%] | -0.2% | 253 / 246 | +0.10 |

E3 siehe B2 (`netz_sslp/ridge_b2/20261210-144211`): E13467 gegen E1467 +0,8 % [+0,4; +1,2], Runde ≥ 4 +2,3 %.

Prüfung: Master-Wiederaufbau größte relative Abweichung 1.5e-14.
