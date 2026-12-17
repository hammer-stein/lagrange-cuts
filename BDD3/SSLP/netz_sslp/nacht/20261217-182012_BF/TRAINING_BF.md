# Bauform-Lauf U-B: Training und Schranken

Lauf `20261217-182012_BF`, 2026-12-17 19:56. Plan `netz_sslp/PLAN_BAUFORM.md`. Prüfmenge PRUEF4 (gen101, gen105, gen109, gen110), Durchgang 1 lernt auf den übrigen 8, Durchgang 2 auf allen 12 (Endmodell).

Hart (sonst Modell aus Durchgang 1): T2 Prüfziel +5 %, T7 numpy = torch. Berichtet: T1 R* ≥ 6, T3 Plateau.

## Zwilling (Online-Eingaben gegen Lerndaten)

22797 Zustände, Grenze 0.0001: d_prev 4.8e-07, c_runde 8.8e-08, e7 1.5e-08, h 4.8e-07, h_lam 4.8e-07, h_da 0.0e+00, h_lb1 1.0e-08, h_lb2 1.0e-08 → bestanden. Anteil mit vorletztem Cut 0.90, mit LB-Anstieg vorletzte Runde 0.90, drittletzte 0.85.

## Köpfe (Prüfziel = Höhe auf PRUEF4, größer ist besser; Rundenmittel über die Epochen)

| Kopf | Variante | Saat | Eingaben | R* | Abbruch | vor Training | Runde 1 | Runde R* | T1 | T2 | T3 | T7 | Endmodell |
|---|---|--:|--:|--:|---|--:|--:|--:|---|---|---|--:|---|
| A1 | A: mit Attention, ohne Verlauf | 1 | 29 | 6 | plateau | -2.2211 | -0.2768 | -0.1731 | ja | ja | ja | 5.4e-07 (n 913) | Durchgang 2 |
| A2 | A: mit Attention, ohne Verlauf | 2 | 29 | 7 | plateau | -2.3496 | -0.3282 | -0.2692 | ja | ja | ja | 8.6e-07 (n 913) | Durchgang 2 |
| A3 | A: mit Attention, ohne Verlauf | 3 | 29 | 8 | plateau | -2.2140 | -0.3225 | -0.2155 | ja | ja | ja | 9.2e-07 (n 913) | Durchgang 2 |
| B1 | B: mit Attention, mit Verlauf | 1 | 33 | 6 | plateau | -2.3639 | -0.1878 | -0.1770 | ja | ja | ja | 7.4e-07 (n 913) | Durchgang 2 |
| B2 | B: mit Attention, mit Verlauf | 2 | 33 | 7 | plateau | -2.2072 | -0.1722 | -0.0996 | ja | ja | ja | 6.4e-07 (n 913) | Durchgang 2 |
| B3 | B: mit Attention, mit Verlauf | 3 | 33 | 6 | plateau | -2.2905 | -0.1647 | -0.0864 | ja | ja | ja | 7.6e-07 (n 913) | Durchgang 2 |
| C1 | C: ohne Attention, ohne Verlauf | 1 | 29 | 6 | plateau | -2.2999 | -0.2769 | -0.1607 | ja | ja | ja | 6.7e-07 (n 913) | Durchgang 2 |
| C2 | C: ohne Attention, ohne Verlauf | 2 | 29 | 7 | plateau | -2.4174 | -0.3082 | -0.2303 | ja | ja | ja | 1.2e-06 (n 913) | Durchgang 2 |
| C3 | C: ohne Attention, ohne Verlauf | 3 | 29 | 7 | plateau | -2.3967 | -0.2706 | -0.2156 | ja | ja | ja | 5.5e-07 (n 913) | Durchgang 2 |
| D1 | D: ohne Attention, mit Verlauf | 1 | 33 | 6 | plateau | -2.4400 | -0.1715 | -0.1398 | ja | ja | ja | 5.7e-07 (n 913) | Durchgang 2 |
| D2 | D: ohne Attention, mit Verlauf | 2 | 33 | 7 | plateau | -2.3609 | -0.1711 | -0.1064 | ja | ja | ja | 7.1e-07 (n 913) | Durchgang 2 |
| D3 | D: ohne Attention, mit Verlauf | 3 | 33 | 8 | plateau | -2.1366 | -0.1863 | -0.1511 | ja | ja | ja | 2.0e-06 (n 913) | Durchgang 2 |

Rundenmittel je Kopf (Durchgang 1 / Durchgang 2):

- A1: -0.277 -0.179 -0.199 -0.173 -0.164 -0.173 / -0.081 -0.022 0.061 0.058 0.078 0.080
- A2: -0.328 -0.269 -0.249 -0.278 -0.243 -0.244 -0.269 / -0.093 0.031 0.022 0.065 0.085 0.076 0.104
- A3: -0.323 -0.239 -0.208 -0.214 -0.273 -0.194 -0.230 -0.216 / -0.106 -0.036 0.005 0.026 0.093 0.094 0.088 0.098
- B1: -0.188 -0.126 -0.139 -0.078 -0.078 -0.177 / -0.033 0.074 0.111 0.130 0.136 0.139
- B2: -0.172 -0.151 -0.093 -0.115 -0.081 -0.085 -0.100 / -0.037 0.083 0.118 0.152 0.171 0.180 0.192
- B3: -0.165 -0.092 -0.123 -0.072 -0.087 -0.086 / -0.016 0.077 0.106 0.108 0.159 0.149
- C1: -0.277 -0.204 -0.157 -0.161 -0.136 -0.161 / -0.139 -0.018 0.067 0.075 0.054 0.047
- C2: -0.308 -0.217 -0.211 -0.266 -0.223 -0.206 -0.230 / -0.116 -0.007 0.033 0.076 0.072 0.078 0.100
- C3: -0.271 -0.191 -0.148 -0.207 -0.204 -0.180 -0.216 / -0.076 -0.007 0.034 0.045 0.046 0.098 0.084
- D1: -0.172 -0.092 -0.095 -0.084 -0.081 -0.140 / -0.040 0.027 0.138 0.155 0.149 0.178
- D2: -0.171 -0.162 -0.118 -0.119 -0.096 -0.112 -0.106 / -0.007 0.068 0.113 0.144 0.176 0.150 0.183
- D3: -0.186 -0.147 -0.136 -0.155 -0.138 -0.122 -0.128 -0.151 / 0.011 0.032 0.076 0.131 0.164 0.160 0.181 0.192

## Arme für Block O (Stufe 8, B&C nur am Paper-Stand)

| Arm | Modell | Netzart |
|---|---|---|
| UB_A1 | `netz_sslp/nacht/20261217-182012_BF/online/UB_A1.npz` | szen |
| UB_B1 | `netz_sslp/nacht/20261217-182012_BF/online/UB_B1.npz` | szen |
| UB_C1 | `netz_sslp/nacht/20261217-182012_BF/online/UB_C1.npz` | szen0 |
| UB_D1 | `netz_sslp/nacht/20261217-182012_BF/online/UB_D1.npz` | szen0 |
| UB_A2 | `netz_sslp/nacht/20261217-182012_BF/online/UB_A2.npz` | szen |
| UB_B2 | `netz_sslp/nacht/20261217-182012_BF/online/UB_B2.npz` | szen |
| UB_C2 | `netz_sslp/nacht/20261217-182012_BF/online/UB_C2.npz` | szen0 |
| UB_D2 | `netz_sslp/nacht/20261217-182012_BF/online/UB_D2.npz` | szen0 |
| UB_Aalt | `netz_sslp/nacht/20261216-225824_N2/online/U-B.npz` | szen |

