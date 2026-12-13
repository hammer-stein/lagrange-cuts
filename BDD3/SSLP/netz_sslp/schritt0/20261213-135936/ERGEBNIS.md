# Netzverfahren, Schritt 0: Eichung des Offline-Maßes auf NLrb-Zuständen

Lauf `20261213-135936`, wlan-cl-kit-cs-172-17-94-111.scc.kit.edu (macOS-15.8.3-arm64-arm-64bit), Zustände aus `netz_sslp/nlrb_daten/20261210-120044`, Labels aus `netz_sslp/nlrb_labels/20261210-190747`, 42 je Instanz. Dauer 10 min. Verfahren und Vorab-Regel im Kopf von `netz_sslp/schritt0.py`.

K37 außerhalb der Stichprobe (je Faltung auf 8 Instanzen angepasst, α F0 1000, F1 1000, F2 10000): σ zu λ* alle 0.365, Runde ≥ 4 0.378.

504 Zustände auf 12 Instanzen. q = h(Cut)/h* (0 ohne Cut); ΣG/ΣG*: Gewinn des eingefügten Cuts relativ zum Cut an λ*.

## Runde alle (n = 504)

| Arm | q Median | q Mittel | q ≥ 0,9 | ohne Cut | ΣG/ΣG* | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_K37 | 0.337 | 0.358 | 0.07 | 0.37 | 0.818 | 2.58 | 1.30 |
| Z3_s0.1 | 0.350 | 0.370 | 0.05 | 0.37 | 0.739 | 2.89 | 1.36 |
| Z3_s0.2 | 0.190 | 0.288 | 0.01 | 0.43 | 0.592 | 3.13 | 0.94 |
| Z3_s0.3 | 0.109 | 0.263 | 0.02 | 0.47 | 0.496 | 3.30 | 0.80 |
| Z3_s0.5 | 0.068 | 0.255 | 0.02 | 0.48 | 0.401 | 3.44 | 0.68 |
| Lbb | 0.000 | 0.512 | 0.05 | 0.55 | 0.590 | 2.56 | 0.63 |
| Z3_s0 | 1.000 | 1.005 | 0.96 | 0.01 | 1.000 | 1.05 | 1.34 |

## Runde 1 (n = 37)

| Arm | q Median | q Mittel | q ≥ 0,9 | ohne Cut | ΣG/ΣG* | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_K37 | 0.906 | 0.865 | 0.59 | 0.00 | 0.914 | 1.08 | 0.75 |
| Z3_s0.1 | 0.859 | 0.817 | 0.22 | 0.00 | 0.859 | 1.16 | 0.53 |
| Z3_s0.2 | 0.728 | 0.677 | 0.00 | 0.03 | 0.717 | 1.24 | 0.28 |
| Z3_s0.3 | 0.607 | 0.569 | 0.00 | 0.03 | 0.597 | 1.54 | 0.24 |
| Z3_s0.5 | 0.484 | 0.627 | 0.05 | 0.03 | 0.447 | 1.73 | 0.18 |
| Lbb | 3.063 | 4.518 | 0.57 | 0.05 | 0.716 | 3.68 | 0.29 |
| Z3_s0 | 1.000 | 1.000 | 1.00 | 0.00 | 1.000 | 1.00 | 1.46 |

## Runde 2–3 (n = 63)

| Arm | q Median | q Mittel | q ≥ 0,9 | ohne Cut | ΣG/ΣG* | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_K37 | 0.614 | 0.598 | 0.02 | 0.00 | 0.770 | 1.59 | 0.69 |
| Z3_s0.1 | 0.586 | 0.601 | 0.05 | 0.00 | 0.605 | 1.67 | 0.73 |
| Z3_s0.2 | 0.428 | 0.451 | 0.00 | 0.03 | 0.383 | 2.75 | 0.69 |
| Z3_s0.3 | 0.421 | 0.437 | 0.00 | 0.05 | 0.322 | 3.68 | 0.67 |
| Z3_s0.5 | 0.441 | 0.431 | 0.00 | 0.05 | 0.380 | 4.16 | 0.59 |
| Lbb | 0.522 | 0.457 | 0.00 | 0.11 | 0.418 | 4.02 | 0.70 |
| Z3_s0 | 1.000 | 1.000 | 1.00 | 0.00 | 1.000 | 1.00 | 1.19 |

## Runde ≥ 4 (n = 404)

| Arm | q Median | q Mittel | q ≥ 0,9 | ohne Cut | ΣG/ΣG* | MILPs Mittel | Zeit Mittel (s) |
|---|--:|--:|--:|--:|--:|--:|--:|
| Z3_K37 | 0.159 | 0.274 | 0.02 | 0.46 | 0.369 | 2.87 | 1.44 |
| Z3_s0.1 | 0.158 | 0.292 | 0.03 | 0.46 | 0.287 | 3.24 | 1.53 |
| Z3_s0.2 | 0.000 | 0.227 | 0.02 | 0.53 | 0.226 | 3.36 | 1.04 |
| Z3_s0.3 | 0.000 | 0.208 | 0.02 | 0.58 | 0.205 | 3.40 | 0.87 |
| Z3_s0.5 | 0.000 | 0.194 | 0.02 | 0.59 | 0.182 | 3.48 | 0.74 |
| Lbb | 0.000 | 0.154 | 0.01 | 0.67 | 0.161 | 2.23 | 0.65 |
| Z3_s0 | 1.000 | 1.006 | 0.95 | 0.01 | 1.000 | 1.06 | 1.35 |

## Äquivalentes σ von K37 (Runde ≥ 4; lineare Interpolation über die Eichpunkte, 90-%-Cluster-Bootstrap über Instanzen)

| Maß | σ 0.1 | σ 0.2 | σ 0.3 | σ 0.5 | K37 | äquivalentes σ | 90-%-Intervall |
|---|--:|--:|--:|--:|--:|--:|--:|
| q Median | 0.158 | 0.000 | 0.000 | 0.000 | 0.159 | < 0.1 | [< 0.1; 0.20] |
| q Mittel | 0.292 | 0.227 | 0.208 | 0.194 | 0.274 | 0.13 | [< 0.1; 0.15] |
| ΣG/ΣG* | 0.287 | 0.226 | 0.205 | 0.182 | 0.369 | < 0.1 | [< 0.1; < 0.1] |

## Vorab-Regel

q (Median, Runde ≥ 4) gilt als Freigabemaß, wenn das äquivalente σ von K37 in [0.25; 0.45] liegt: < 0.1.

**q ist kein verlässliches Freigabemaß; es fehlt noch ein Offline-Maß, das online vorhersagt.**

Prüfung: Master-Wiederaufbau größte relative Abweichung 3.6e-11; Richtungen je Zustand 0–10.
Prüfung Z3 um λ* ungestört gegen G*: größte relative Abweichung 1.8e+05, q Median 1.000, MILPs Mittel 1.05.
