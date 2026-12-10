# Diagnosen: Ridge früh gegen spät (Ziel λ_c, volles Modell)

Lauf `20261210-133258`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Dauer 8 min. Verfahren im Kopf von `netz_sslp/ridge_diag.py`.

## D1 Tor je Runde: ΣG/ΣG* von Z3 (MILPs Mittel)

| Runde | n | Z3_c | Z3_s0.05 | Z3_s0.1 | Z3_s0.2 |
|---|--:|--:|--:|--:|--:|
| 1 | 35 | 0.972 (1.0) | 0.943 (1.0) | 0.885 (1.0) | 0.769 (1.0) |
| 2–3 | 57 | 0.892 (1.0) | 0.928 (1.0) | 0.850 (1.0) | 0.689 (1.0) |
| ≥ 4 | 408 | 0.670 (2.5) | 0.749 (1.7) | 0.599 (2.6) | 0.396 (3.3) |
| alle | 500 | 0.850 (2.2) | 0.876 (1.6) | 0.783 (2.3) | 0.625 (2.8) |

## D3 Lernfehler gegen Testfehler (σ zum Label λ_c, gemeinsames Modell)

| Runde | Zustände | Lernfehler | Testfehler | Verhältnis |
|---|--:|--:|--:|--:|
| 1 | 599 | 0.070 | 0.099 | 1.41 |
| 2–3 | 1160 | 0.253 | 0.311 | 1.23 |
| ≥ 4 | 7321 | 0.224 | 0.237 | 1.06 |
| alle | 9080 | 0.221 | 0.241 | 1.09 |

## D2 Getrennte Ridge für Runde ≥ 4

Runde ≥ 4 (7321 Zustände), σ zum Label außerhalb der Stichprobe: gemeinsames Modell 0.237, nur auf Runde ≥ 4 gelernt 0.235.
