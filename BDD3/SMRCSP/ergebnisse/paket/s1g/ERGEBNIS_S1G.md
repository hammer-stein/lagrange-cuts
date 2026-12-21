# S1G: Größenwahl und Gate G-SMRCSP (K = 3)

Kandidaten 10/10/10/100, 10/20/10/100, 10/20/20/100, 15/20/20/200 (|J|/|J_B|/T/N), Saaten 1–10, Grenze 3600 s.

| Klasse | lbc: SGM / Median / gelöst | bbc: SGM / Median / gelöst | ef: SGM / Median / gelöst | dx-L-muster: SGM / Median / gelöst | dx-SB-muster: SGM / Median / gelöst |
|---|---|---|---|---|---|
| 10/10/10/100 | 1370.8 / 3600.0 / 2/10 | 3600.0 / 3600.0 / 0/10 | 453.4 / 3600.0 / 4/10 | 3491.4 / 3600.0 / 1/10 | 1518.0 / 3600.0 / 2/10 |
| 10/20/10/100 | 277.9 / 233.6 / 8/10 | 3600.0 / 3600.0 / 0/10 | 831.4 / 3600.0 / 3/10 | 3600.0 / 3600.0 / 0/10 | 819.1 / 2072.6 / 5/10 |
| 10/20/20/100 | 932.3 / 3600.0 / 4/10 | 3600.0 / 3600.0 / 0/10 | 1517.0 / 3600.0 / 2/10 | 3600.0 / 3600.0 / 0/10 | 2537.3 / 3600.0 / 2/10 |
| 15/20/20/200 | 3014.3 / 3600.0 / 1/10 | 3600.0 / 3600.0 / 0/10 | 3600.0 / 3600.0 / 0/10 | 3600.0 / 3600.0 / 0/10 | 3600.0 / 3600.0 / 0/10 |

- Größe: **10/20/10/100** (keine Klasse im Band: unter den Klassen, in denen RLS mindestens die Hälfte löst, der Median am nächsten am Band (log-Abstand))
- Gate: RLS/BBC = 0.080 (nötig ≤ 0,5), RLS/EF = 0.342 (nötig ≤ 0,8) → **bestanden**

## FEHLER: gelöste Arme mit abweichendem Optimum

- smrcsp_10_20_20_100_k3_s2 lbc: 431.3300 statt 432.2300
- smrcsp_10_20_20_100_k3_s2 dx-SB-muster: 431.3300 statt 432.2300
