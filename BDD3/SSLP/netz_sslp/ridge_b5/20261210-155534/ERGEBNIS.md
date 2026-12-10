# Ridge-Pipeline, Stufe B5: Familien schrittweise zum Kern (vierte Stichprobe)

Lauf `20261210-155534`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), 500 Zustände, unbenutzt in Schritt 1 und B2–B4. Dauer 9 min. Verfahren und Regel im Kopf von `netz_sslp/ridge_b5.py`.

| Stufe | Merkmale | σ alle | Lernfehler ≥ 4 | ΣG/ΣG* 1 | ΣG/ΣG* 2–3 | ΣG/ΣG* ≥ 4 | ΣG/ΣG* alle | MILPs ≥ 4 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| kern | 26 | 0.241 | 0.224 | 0.968 | 0.902 | 0.672 | 0.860 | 2.46 |
| E7 | 29 | 0.239 | 0.217 | 0.979 | 0.900 | 0.684 | 0.867 | 2.23 |
| E37 | 31 | 0.231 | 0.211 | 0.982 | 0.903 | 0.691 | 0.871 | 2.26 |
| E367 | 35 | 0.230 | 0.209 | 0.982 | 0.902 | 0.691 | 0.871 | 2.29 |
| E3467 | 39 | 0.230 | 0.208 | 0.981 | 0.904 | 0.690 | 0.871 | 2.24 |

## Schritte (ΣG alle Runden; 90-%-Cluster-Bootstrap über Instanzen)

| Schritt | Änderung ΣG | 90-%-Intervall | Runde ≥ 4 | gegen Kern | Verbesserung |
|---|--:|--:|--:|--:|---|
| kern → E7 | +0.77% | [-0.1%; +1.6%] | +1.8% | +0.8% | ja |
| E7 → E37 | +0.47% | [-0.1%; +1.0%] | +1.0% | +1.2% | ja |
| E37 → E367 | -0.03% | [-0.4%; +0.3%] | -0.0% | +1.2% | nein |
| E367 → E3467 | -0.02% | [-0.5%; +0.4%] | -0.1% | +1.2% | nein |

**Gewählte Stufe: E37.**

Prüfung: Master-Wiederaufbau größte relative Abweichung 1.5e-14.
