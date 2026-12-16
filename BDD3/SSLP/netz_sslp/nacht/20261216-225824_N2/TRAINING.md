# Nachtlauf 2: Training und Schranken

Lauf `20261216-225824_N2`, 2026-12-16 23:57. Regeln `PLAN_NACHT2.md`, Abschnitt 4. Prüfmenge PRUEF4 = gen101, gen105, gen109, gen110 (je Größe eine), außerhalb der Lernmenge.

Hart (Arm entfällt bzw. Rückfall): T2, T3, T4, T7. Berichtet: T1, T5, T6.

## Überwachte Netze (Ziel λ*, Prüfmaß = MSE je Instanz gemittelt, kleiner ist besser)

| Netz | Saat | E* | Epochen | Abbruch | Prüfmaß Ep. 1 | geglättet bei E* | Verlust Ep. 1 → E* | T1 E*≥15 | T2 −5 % | T3 Plateau | T4 Verlust −10 % |
|---|--:|--:|--:|---|--:|--:|---|---|---|---|---|
| Netz 2 neu | 1 | 8 | 33 | geduld (max 100) | 0.1200 | 0.1110 | 0.1701 → 0.1225 | **nein** | ja | ja | ja |
| Netz 2 neu | 2 | 9 | 34 | geduld (max 100) | 0.1255 | 0.1175 | 0.1715 → 0.1180 | **nein** | ja | ja | ja |
| Netz 2 neu (gewählt) | 3 | 14 | 39 | geduld (max 100) | 0.1223 | 0.1095 | 0.1642 → 0.1146 | **nein** | ja | ja | ja |
| Netz 2 ohne Attention | 1 | 8 | 33 | geduld (max 100) | 0.1196 | 0.1114 | 0.1643 → 0.1230 | **nein** | ja | ja | ja |
| Netz 2 ohne Attention | 2 | 9 | 34 | geduld (max 100) | 0.1274 | 0.1153 | 0.1724 → 0.1172 | **nein** | ja | ja | ja |
| Netz 2 ohne Attention (gewählt) | 3 | 12 | 37 | geduld (max 100) | 0.1224 | 0.1104 | 0.1625 → 0.1179 | **nein** | ja | ja | ja |

| Netz | T5 Saatenspanne | T6 neu / alte Regel (Prüfmaß PRUEF4) | alte Regel E* | T7 numpy–torch | hart ok |
|---|--:|--:|--:|--:|---|
| Netz 2 neu | 7.3 % (ja) | 0.944 (ja) | 18 | 5.4e-07 (ja) | ja |
| Netz 2 ohne Attention | 4.5 % (ja) | 0.975 (ja) | 18 | 5.3e-07 (ja) | ja |

## λ-Köpfe (Prüfziel = Höhe auf PRUEF4, größer ist besser; Rundenmittel über die Epochen)

| Kopf | Zelle | R* | Abbruch | vor Training | Runde 1 | Runde R* | T1 R*≥6 | T2 (U +5 %, SU +1 %) | T3 Plateau | T7 numpy–torch | hart ok |
|---|---|--:|---|--:|--:|--:|---|---|---|--:|---|
| SU-A | SU-A | 8 | plateau | -0.2921 | 0.1519 | 0.2651 | ja | ja | ja | 6.0e-07 (n 913, ja) | ja |
| U-B | U-B05 | 10 | plateau | -2.3710 | -0.2904 | -0.2346 | ja | ja | ja | 9.9e-07 (n 913, ja) | ja |

Rundenmittel je Kopf (Durchgang 1 / Durchgang 2, Durchgang 2 in der Stichprobe):

- SU-A: 0.152 0.211 0.240 0.245 0.250 0.265 0.265 0.265 / 0.333 0.386 0.410 0.413 0.419 0.426 0.434 0.436
- U-B: -0.290 -0.293 -0.258 -0.291 -0.241 -0.209 -0.235 -0.188 -0.218 -0.235 / -0.109 -0.005 0.063 0.071 0.095 0.086 0.073 0.110 0.086 0.105

## Arme für Block O

| Arm | Modell | modell2 | Übergabe |
|---|---|---|--:|
| Netz 2 neu | `netz_sslp/nacht/20261216-225824_N2/online/szen_neu.npz` | – | – |
| Netz 2 alt (E* = 3) | `netz_sslp/netz13/20261213-150129_netz13/modelle/szen_ohne_e3_alle.npz` | – | – |
| Netz 2 ohne Attention | `netz_sslp/nacht/20261216-225824_N2/online/szen0_neu.npz` | – | – |
| Kern-Ridge | `netz_sslp/netz13/20261213-150129_netz13/modelle/kern_alle.npz` | – | – |
| SU-A | `netz_sslp/nacht/20261216-225824_N2/online/SU-A.npz` | – | – |
| U-B | `netz_sslp/nacht/20261216-225824_N2/online/U-B.npz` | – | – |
| Misch U-B → N2 (1 %) | `netz_sslp/nacht/20261216-225824_N2/online/U-B.npz` | `netz_sslp/nacht/20261216-225824_N2/online/szen_neu.npz` | 1.0 |
| Misch U-B → N2 (2 %) | `netz_sslp/nacht/20261216-225824_N2/online/U-B.npz` | `netz_sslp/nacht/20261216-225824_N2/online/szen_neu.npz` | 2.0 |
| Misch U-B → N2 (0,5 %) | `netz_sslp/nacht/20261216-225824_N2/online/U-B.npz` | `netz_sslp/nacht/20261216-225824_N2/online/szen_neu.npz` | 0.5 |
| Misch SU-A → N2 (1 %) | `netz_sslp/nacht/20261216-225824_N2/online/SU-A.npz` | `netz_sslp/nacht/20261216-225824_N2/online/szen_neu.npz` | 1.0 |

Dazu RLS (veröffentlicht) und Lbb.

## Lernkurven

SVG in `training/`: je Netz und Saat Prüfmaß (roh, geglättet) und Trainingsverlust, senkrechte Linie bei E*; je Kopf die Rundenmittel.

- Netz 2 neu Saat 1: Prüfmaß alle 5 Epochen 0.1159 0.1176 0.1147 0.1167 0.1222 0.1374
- Netz 2 neu Saat 2: Prüfmaß alle 5 Epochen 0.1224 0.1195 0.1190 0.1236 0.1269 0.1356
- Netz 2 neu Saat 3: Prüfmaß alle 5 Epochen 0.1148 0.1106 0.1106 0.1141 0.1560 0.1494 0.1839
- Netz 2 ohne Attention Saat 1: Prüfmaß alle 5 Epochen 0.1146 0.1200 0.1140 0.1157 0.1207 0.1357
- Netz 2 ohne Attention Saat 2: Prüfmaß alle 5 Epochen 0.1226 0.1169 0.1174 0.1218 0.1323 0.1340
- Netz 2 ohne Attention Saat 3: Prüfmaß alle 5 Epochen 0.1142 0.1121 0.1123 0.1165 0.1947 0.1977 0.1596
