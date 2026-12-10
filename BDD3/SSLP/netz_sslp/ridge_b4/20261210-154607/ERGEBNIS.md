# Ridge-Pipeline, Stufe B4: Kern + E3 gegen Kern + E3467 (dritte Stichprobe)

Lauf `20261210-154607`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), 500 Zustände, unbenutzt in Schritt 1, B2 und B3. Dauer 5 min. Verfahren im Kopf von `netz_sslp/ridge_b4.py`; keine Vorab-Regel.

| Arm | Merkmale | σ alle | σ ≥ 4 | Lernfehler ≥ 4 | ΣG/ΣG* 1 | ΣG/ΣG* 2–3 | ΣG/ΣG* ≥ 4 | ΣG/ΣG* alle | MILPs ≥ 4 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| E3 | 28 | 0.237 | 0.231 | 0.218 | 0.958 | 0.923 | 0.658 | 0.851 | 2.50 |
| E3467 | 39 | 0.230 | 0.232 | 0.208 | 0.980 | 0.926 | 0.671 | 0.863 | 2.32 |

E3467 gegen E3: ΣG +1.4% [+0.5%; +2.1%] (90-%-Cluster-Bootstrap über Instanzen), Runde ≥ 4 +1.9%, einzeln besser / schlechter 292 / 208.

Prüfung: Master-Wiederaufbau größte relative Abweichung 1.5e-14.
