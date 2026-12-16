# Paket BNC: λ-Köpfe mit B&C-Punkten (U-B+RKMp), offline: `20261216-145900_BNCP`

Plan `netz_sslp/PLAN_BNC_POSITIV.md`; Verfahren im Kopf von `netz_sslp/nacht_bnc.py`. Bezug T-Lauf `netz_sslp/nacht/20261216-005905_T` (U-B je Faltung {'0': 'U-B05', '1': 'U-B20', '2': 'U-B05'}). Exakt auf der Stichprobe des Nachtlaufs (zertifizierte Zustände, Runde ≥ 2; spät = Runde ≥ 4), Faltungsmodell der Testinstanz.

## B&C-Punkte

- Master-MIPs (je Instanz und Runde): 231, Status {'2': 231}, im Mittel 5.00 Lösungen, Median 0.77 s, größte 5.9 s.
- Rekurs-MILPs 57715, neue Cache-Zeilen 14126, Wandzeit 17.8 s.
- Anteil gültiger Punkte (Nenner > 1e-4 · |Q|): R 0.62, K1 0.80, K2 0.82, K3 0.79, K4 0.88, K5 0.90, M1 0.50, M2 0.63, M3 0.78, M4 0.87, M5 0.90

## Maße je Arm (alle / spät)

Relative Höhe auf [−3, 1] geklemmt; R gerundeter Anker, K Mittel der 5 Kippungen, M Mittel der Pool-Lösungen; soft-min τ 0.1; Leitmaß ersatz = Mittel aus h Anker und G/G(λ*).

Positivteil = Mittel über die gültigen B&C-Punkte von min(max(h̃, 0), 1).

| Arm | h Anker | soft-min Kern | h R | h K | h M | soft-min alle | Positivteil | G/G(λ*) | Leitmaß |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| szen_ohne_e3 | -0.533 / -1.687 | -1.021 / -2.056 | -0.364 / -1.276 | -0.673 / -1.384 | -0.785 / -1.684 | -2.026 / -2.787 | 0.180 / 0.039 | 0.289 / 0.060 | -0.117 / -0.812 |
| lam_stern | 0.999 / 0.998 | 0.625 / 0.707 | 0.510 / 0.108 | 0.163 / -0.274 | 0.146 / -0.269 | -1.184 / -1.782 | 0.480 / 0.292 | 1.000 / 1.000 | 1.000 / 0.999 |
| U-B | -0.053 / -0.822 | -0.347 / -1.126 | 0.029 / -0.437 | -0.346 / -0.911 | -0.376 / -1.057 | -1.587 / -2.370 | 0.242 / 0.085 | 0.470 / 0.161 | 0.216 / -0.325 |
| U-B+RKMp | -0.041 / -0.798 | -0.349 / -1.097 | -0.001 / -0.533 | -0.351 / -0.927 | -0.382 / -1.069 | -1.611 / -2.394 | 0.244 / 0.084 | 0.448 / 0.130 | 0.211 / -0.330 |

## Vorfilter

- U-B+RKMp gegen U-B, Leitmaß spät: -0.330 gegen -0.325, relativ -1.5%, Faltungen besser 1/3 (285 Zustände).
- U-B+RKMp gegen Netz 2 überwacht: relativ +59.3%, Faltungen besser 3/3.
- **Vorfilter (relativ ≥ -10% gegen U-B): erfüllt, U-B+RKMp geht online.**

Block O: `python -m gesamtzeit.lauf alle --stufe 5 --netz13 netz_sslp/nacht/20261216-145900_BNCP/online --arme reih_zent_b0.05_netz_szen,reih_zent_b0.05_netz_szen_U-B,reih_zent_b0.05_netz_szen_U-B+RKMp --label bncp_O --pool-wirt 36`
