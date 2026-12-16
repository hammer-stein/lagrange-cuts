# Block S2: Switch-Eingaben, `S2_20261216-095933`

Quellen: 20261215-193928_s1_gen, 20261215-195015_s1_s200, 20261216-060203_s1_O. 13603 Aufrufe, davon 877 „wechseln“ (≤ 1.05 × bester). Verfahren im Kopf von `gesamtzeit/switch_lernen.py`. SGM mit Shift 10 s.

## 20261215-193928_s1_gen (12 Instanzen, 12 Instanz × Arm)

| Regel | SGM (s) | / KP 0,5 % | / bester Stand |
|---|--:|--:|--:|
| KP 0,5 % (Bezug) | 360 | 1.000 | 1.287 |
| beste feste Regel (0.35, im Nachhinein gewählt) | 342 | 0.951 | 1.225 |
| logit, leave-one-instance-out | 657 | 1.825 | 2.349 |
| baum, leave-one-instance-out | 492 | 1.367 | 1.759 |
| bester Stand (Orakel) | 280 | 0.777 | 1.000 |

Baum auf allen Ständen:
```
kp1 ≤ -0.674
  ja: kp2 ≤ -0.629 → p 0.00, sonst 0.03
  nein: m ≤ 3.4 → p 0.31, sonst 0.08
```

Logit-Gewichte (standardisiert): kp1 +1.98, kp2 +1.11, d10 +0.67, leer +0.00, zeilen -1.17, zeit +1.85, m -0.83, S +0.00

## 20261215-195015_s1_s200 (10 Instanzen, 10 Instanz × Arm)

| Regel | SGM (s) | / KP 0,5 % | / bester Stand |
|---|--:|--:|--:|
| KP 0,5 % (Bezug) | 1952 | 1.000 | 1.296 |
| beste feste Regel (0.5, im Nachhinein gewählt) | 1952 | 1.000 | 1.296 |
| logit, leave-one-instance-out | 1952 | 1.000 | 1.296 |
| baum, leave-one-instance-out | 2072 | 1.061 | 1.375 |
| bester Stand (Orakel) | 1507 | 0.772 | 1.000 |

Baum auf allen Ständen:
```
kp1 ≤ 0.259
  ja: zeit ≤ 2.87 → p 0.26, sonst 0.03
  nein: d10 ≤ -0.931 → p 0.67, sonst 1.00
```

Logit-Gewichte (standardisiert): kp1 +0.62, kp2 +1.19, d10 +0.02, leer +0.00, zeilen +0.65, zeit +0.17, m -1.10, S +0.00

## 20261216-060203_s1_O (12 Instanzen, 48 Instanz × Arm)

| Regel | SGM (s) | / KP 0,5 % | / bester Stand |
|---|--:|--:|--:|
| KP 0,5 % (Bezug) | 645 | 1.000 | 2.289 |
| beste feste Regel (0.25, im Nachhinein gewählt) | 412 | 0.639 | 1.463 |
| logit, leave-one-instance-out | 924 | 1.433 | 3.280 |
| baum, leave-one-instance-out | 735 | 1.141 | 2.611 |
| bester Stand (Orakel) | 282 | 0.437 | 1.000 |

Baum auf allen Ständen:
```
kp2 ≤ -0.934
  ja: zeilen ≤ 3.17 → p 0.01, sonst 0.00
  nein: zeit ≤ 2.8 → p 0.13, sonst 0.45
```

Logit-Gewichte (standardisiert): kp1 +1.84, kp2 +0.36, d10 +0.66, leer +0.00, zeilen -0.42, zeit +1.48, m -0.46, S +0.00

## beide (34 Instanzen, 70 Instanz × Arm)

| Regel | SGM (s) | / KP 0,5 % | / bester Stand |
|---|--:|--:|--:|
| KP 0,5 % (Bezug) | 685 | 1.000 | 1.908 |
| beste feste Regel (0.25, im Nachhinein gewählt) | 505 | 0.737 | 1.407 |
| logit, leave-one-instance-out | 925 | 1.351 | 2.579 |
| baum, leave-one-instance-out | 659 | 0.962 | 1.836 |
| bester Stand (Orakel) | 359 | 0.524 | 1.000 |

Baum auf allen Ständen:
```
kp2 ≤ -0.934
  ja: zeit ≤ 2.66 → p 0.00, sonst 0.00
  nein: kp2 ≤ -0.931 → p 1.00, sonst 0.14
```

Logit-Gewichte (standardisiert): kp1 +1.85, kp2 +0.29, d10 +0.59, leer +0.00, zeilen -0.21, zeit +1.12, m -0.52, S -0.70

