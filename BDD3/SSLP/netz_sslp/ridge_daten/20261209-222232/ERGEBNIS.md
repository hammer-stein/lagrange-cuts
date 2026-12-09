# Ridge-Pipeline, Schritt 1: Trainingsdaten

Lauf `20261209-222232`, ior-sop-ws08 (Windows-10-10.0.26300-SP0), 12 Instanzen (alle Zustände mit λ*), 9080 von 9080 Zuständen mit MILP-Teil. Dauer 2.3 h. ε = 0.01, γ = 1.0, bis zu 3 Aufstiege. Verfahren im Kopf von `netz_sslp/ridge_daten.py`.

## Prüfungen

- Merkmale: 26 Spalten (A 7, B 6, C 7, D 6); Rekurs-LP gegen gespeichertes Q^LP: größte Abweichung 2.3e-13.
- Master-Wiederaufbau: größte relative Abweichung vom gespeicherten Masterwert 1.5e-14.
- h(λ*)/h* per MILP: Median 1.000, Bereich 0.950–1.102; unter 0,99 (λ* selbst nicht in N_0,01, dann λ_c = λ*): 0.004.
- Startmodell (quad, α je Faltung {'0': 1000.0, '1': 10.0, '2': 1000.0}): σ zu λ* außerhalb der Stichprobe 0.254.
- Projektionslabel: c0 schon in N_0,01 0.00, Projektion bestätigt 1.00, Strecke 0.00, nichts bestätigt (λ*) 0.00.
- λ_c: Master steht nach dem λ*-Cut 0.00; λ_c ≠ λ* 0.93; Box berührt 0.006; Restlücke des Aufstiegs (Median, Anteil > 0,01) 6.8e-10 / 0.02.
- MILPs je Zustand: Mittel 30.8, Median 30, max 75; Zeit je Zustand Mittel 21.2 s, Summe 53.4 CPU-h.

## Labels je Runde

σ = RMS im slog-Raum über alle Koordinaten. G = Mastergewinn LB(Master + Cut) − LB(Master).

| Runde | Zustände | σ(λ̂0, λ*) | σ(λ_c, λ*) | σ(λ_p, λ̂0) | σ(λ_p, λ*) | λ_c ≠ λ* | G_c / G* Median | G_c / G* ≥ 1,05 | G_p / G* Median |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1 | 599 | 0.087 | 0.120 | 0.045 | 0.063 | 1.00 | 1.023 | 0.03 | 0.990 |
| 2–3 | 1160 | 0.308 | 0.129 | 0.220 | 0.185 | 0.91 | 1.010 | 0.13 | 0.990 |
| ≥ 4 | 7321 | 0.254 | 0.115 | 0.144 | 0.194 | 0.93 | 1.035 | 0.42 | 0.995 |
| alle | 9080 | 0.254 | 0.117 | 0.151 | 0.187 | 0.93 | 1.027 | 0.36 | 0.992 |

Zustände mit G* ≈ 0 (aus den Verhältnissen ausgenommen): 0.00.

