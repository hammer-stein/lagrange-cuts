# FMCND-Paket 20261223-042632_paket_b_s2

Gurobi 10.0.3, Python 3.11.18, Rechner Windows-10-10.0.26300-SP0 (128 logische Kerne). Lücken in % zum EF-Wert (F-O2), Zeiten in s. In Klammern Rahmaniani et al. (2020).

## EF (F-O2): 0 fertig, 50 bewiesen optimal

## S1a: Wurzel (Tab. 1 und 4), 0 fertige Aufträge

Je Instanz Median über die Seeds, je Netz Mittel über 5 Instanzen.

## S2: RLS auf E (40 fertige Aufträge, Grenze 7.200 s)

| Kandidat | gelöst | SGM Gesamtzeit | Wurzel-LB-Lücke (Mittel) |
|---|---|---|---|
| R1 | 10/20 | 2.070,7 | 5,26 |
| R2 | 15/20 | 1.289,1 | 4,60 |

**Regel S2: R2** (SGM R2/R1 = 0.623 (<= 0,95))

### Einzelinstanzen S2

| Instanz | R1 Zeit (s) | R1 gel. | R1 Wurzel-LB % | R2 Zeit (s) | R2 gel. | R2 Wurzel-LB % |
|---|---:|---|---:|---:|---|---:|
| r04.1-c0.2-s16 | 61,1 | ja | 0,01 | 52,1 | ja | 0,01 |
| r04.3-c0.2-s16 | 216,7 | ja | 8,90 | 196,9 | ja | 7,13 |
| r04.5-c0.2-s16 | 1.631,0 | ja | 4,72 | 303,1 | ja | 5,14 |
| r04.7-c0.2-s16 | 7.200,9 | nein | 4,46 | 7.200,3 | nein | 3,83 |
| r04.9-c0.2-s16 | 7.205,3 | nein | 17,29 | 4.586,3 | ja | 14,85 |
| r05.1-c0.2-s16 | 8.283,0 | nein | 0,77 | 1.436,4 | ja | 0,24 |
| r05.3-c0.2-s16 | 6.452,8 | ja | 5,44 | 1.858,1 | ja | 4,55 |
| r05.5-c0.2-s16 | 8.201,6 | nein | 5,98 | 7.200,1 | nein | 4,26 |
| r05.7-c0.2-s16 | 122,0 | ja | 0,04 | 100,5 | ja | 0,03 |
| r05.9-c0.2-s16 | 408,5 | ja | 12,36 | 374,9 | ja | 12,39 |
| r07.1-c0.2-s16 | 94,6 | ja | 0,00 | 107,9 | ja | 0,00 |
| r07.3-c0.2-s16 | 707,8 | ja | 1,55 | 384,3 | ja | 2,08 |
| r07.5-c0.2-s16 | 1.602,5 | ja | 4,53 | 569,5 | ja | 4,03 |
| r07.7-c0.2-s16 | 8.830,9 | nein | 1,07 | 3.778,6 | ja | 0,75 |
| r07.9-c0.2-s16 | 7.200,1 | nein | 12,06 | 7.418,8 | nein | 10,82 |
| r08.1-c0.2-s16 | 7.723,7 | nein | 1,12 | 4.924,8 | ja | 0,34 |
| r08.3-c0.2-s16 | 5.317,8 | ja | 1,60 | 2.330,0 | ja | 1,10 |
| r08.5-c0.2-s16 | 8.022,0 | nein | 2,68 | 8.966,3 | nein | 1,90 |
| r08.7-c0.2-s16 | 7.678,7 | nein | 2,34 | 3.833,5 | ja | 2,09 |
| r08.9-c0.2-s16 | 7.315,7 | nein | 18,41 | 7.238,7 | nein | 16,53 |

## Urteile

```
URTEIL S2: halt mindestens ein S2-Auftrag fehlgeschlagen
```

