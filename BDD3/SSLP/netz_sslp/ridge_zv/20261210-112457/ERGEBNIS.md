# Ridge-Pipeline, Stufe A.ZV: Wahl der Zielvariable

Lauf `20261210-112457`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Daten aus `netz_sslp/ridge_daten/20261209-222232`. Dauer 0.1 h. Ridge quad, alle Familien A–D, 3 Faltungen über Instanzen. Verfahren und Vorab-Regel im Kopf von `netz_sslp/ridge_zv.py`.

## Modelle

- stern: α je Faltung {'0': 1000.0, '1': 10.0, '2': 1000.0}, σ zum eigenen Label (alle Zustände, außerhalb der Stichprobe) 0.254
- p1: α je Faltung {'0': 10.0, '1': 10.0, '2': 100.0}, σ zum eigenen Label (alle Zustände, außerhalb der Stichprobe) 0.129
- c: α je Faltung {'0': 10000.0, '1': 10.0, '2': 1000.0}, σ zum eigenen Label (alle Zustände, außerhalb der Stichprobe) 0.241

## Mastergewinn der Vorhersagen auf der Bewertungsstichprobe

500 Zustände auf 12 Instanzen. G = LB(Master + Cut an λ̂) − LB(Master); Bezug G* = Gewinn des Cuts an λ* selbst (Obergrenze im Sinne des Labels, nicht des Gewinns).

| ZV | Runde | Zustände | ΣG/ΣG* | G/G* Median | G/G* 10 % | G/G* 90 % | h(λ̂)/h* Median | s je Vorhersage |
|---|---|--:|--:|--:|--:|--:|--:|--:|
| stern | 1 | 35 | 0.945 | 0.942 | 0.899 | 0.977 | 0.94 | 1.0 |
| stern | 2–3 | 57 | 0.874 | 0.876 | 0.645 | 0.950 | 0.87 | 0.6 |
| stern | ≥ 4 | 408 | 0.527 | 0.037 | 0.000 | 0.760 | 0.11 | 0.5 |
| stern | alle | 500 | 0.789 | 0.241 | 0.000 | 0.917 | 0.35 | 0.5 |
| p1 | 1 | 35 | 0.948 | 0.950 | 0.917 | 0.972 | 0.95 | 0.9 |
| p1 | 2–3 | 57 | 0.891 | 0.869 | 0.724 | 0.969 | 0.86 | 0.5 |
| p1 | ≥ 4 | 408 | 0.596 | 0.194 | 0.000 | 0.829 | 0.32 | 0.4 |
| p1 | alle | 500 | 0.818 | 0.394 | 0.000 | 0.937 | 0.47 | 0.4 |
| c | 1 | 35 | 0.972 | 0.961 | 0.930 | 1.009 | 0.96 | 1.0 |
| c | 2–3 | 57 | 0.892 | 0.894 | 0.706 | 0.975 | 0.88 | 0.5 |
| c | ≥ 4 | 408 | 0.605 | 0.133 | 0.000 | 0.862 | 0.21 | 0.5 |
| c | alle | 500 | 0.830 | 0.342 | 0.000 | 0.958 | 0.39 | 0.5 |

## Vorab-Regel

Die aufwendigere ZV ersetzt die bisher gewählte nur bei ΣG mindestens 3% höher und 90-%-Intervall des Cluster-Bootstraps über Instanzen ganz über 0. Reihenfolge: stern → p1 → c.

| Vergleich | Änderung ΣG | 90-%-Intervall | Einzeln besser / schlechter | Urteil |
|---|--:|--:|--:|---|
| p1 gegen stern | +3.6% | [+2.6%; +5.1%] | 289 / 78 | ersetzt |
| c gegen p1 | +1.4% | [+0.1%; +2.4%] | 190 / 181 | bleibt p1 |

**Gewählte Zielvariable: p1.**

Prüfung: Master-Wiederaufbau größte relative Abweichung 1.5e-14.
