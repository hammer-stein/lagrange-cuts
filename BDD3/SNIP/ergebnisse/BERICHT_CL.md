# Bericht: SNIP C&L-Replikation (Paket A, WS08)

Stand: 21.12.2026. Reproduktion von **Chen & Luedtke (IJOC 2022)** mit ihrem unveränderten Originalcode (`BDD3/SSLP/daten/chen_luedtke/*.py`), Gurobi 10.0.3 (`.venv-g10`), 1 Thread je Auftrag, auf der WS08 (128 logische Kerne, 255,9 GB RAM, 238 GB frei).

## 1. Übersicht je Stufe

| Stufe | Suite | Parallel | Rückgaben | URTEIL | Speicher (gemeldet) | Dauer |
|---|---|---:|---|---|---|---|
| R0 | `ergebnisse\20261221-165342_cl_r0` | 3 | 3/3 (0) | `URTEIL stufe=r0 bestanden=True a=True b=None c=None` | 0 MB *(Windows)* | 15m 18s |
| R1 | `ergebnisse\20261221-170932_cl_r1` | 12 | 12/12 (0) | `URTEIL stufe=r1 bestanden=True a=True b=True c=True` | 0 MB *(Windows)* | 1h 00m 40s |
| R2 | `ergebnisse\20261221-181028_cl_r2` | 60 | 60/60 (0) | `URTEIL stufe=r2 bestanden=True a=True b=True c=True` | 0 MB *(Windows)* | 1h 01m 09s |
| Tab. 5 | `ergebnisse\20261221-191154_cl_tab5` | 20 | 20/20 (0) | `URTEIL stufe=tab5 bestanden=True a=True b=None c=None` | 0 MB *(Windows)* | 2h 03m 31s |

Gesamtdauer S1: **4h 20m 38s**. Alle 95 Aufträge beendeten sich mit Rückgabe 0 ohne Fortsetzen.

## 2. Tabelle 1 (Wurzellücke nach RstrMIP K = 20, 60 min; R2, 20 Instanzen)

| Größe | Eigen (R2) | C&L Dateien / Paper |
|---|---|---|
| min / max / Ø | **0,6 / 5,9 / 2,8 %** *(Mittel 2,83 %)* | 0,8 / 5,9 / 3,0 % *(Mittel 3,00 %)* |

- **Instanzen über der Schwelle (`C&L + 1,5 pp`):** **keine (0/20)**.
- Kriterium **(a)** (LP-Schranke & Optimum exakt): 20/20 erfüllt.
- Kriterium **(b)** (Tab. 1): erfüllt (Mittel 2,83 % ≤ 3,00 % + 1,0 pp).

## 3. Tabelle 4 (BBC vs. LBC mit Presolve/Cuts; R2, 20 Instanzen)

| Verfahren | Gelöst | Ø Zeit | Ø B&C-Zeit | Ø Knoten | Paper (C&L) |
|---|---|---|---|---|---|
| **BBC** | **20/20** | **194 s** | **136 s** | **2454** | 20/20, 163 s, 116 s, 3348 |
| **LBC** | **20/20** | **2521 s** | **79 s** | **970** | 20/20, 2333 s, 71 s, 1231 |

- **Verhältnis LBC/BBC:** **13,0** (Paper: 14,3; Schwelle ≥ 3 → Kriterium **(c)** erfüllt).

## 4. Tabelle 5 (BBC und LBC ohne Presolve/Cuts; 20 Instanzen)

| Verfahren | Quelle | Gelöst | Ø Gesamtzeit | Ø B&C-Zeit | Ø Knoten | Paper (C&L) |
|---|---|---|---|---|---|---|
| **BBC** | `tab5` (`bbc5`) | **15/20** | – | **3688 s** | **897 078** | 9/20, ≥ 4534 s B&C, ≥ 2 923 914 Knoten |
| **LBC** | `r2` (`lbc`) | **20/20** | **2541 s** | **99 s** | **1678** | 20/20, 2385 s, 71 s B&C, 4236 Knoten |

Mit Gurobi 10.0.3 löst BBC ohne Presolve/Cuts 15/20 Instanzen (statt 9/20 bei C&L), bleibt aber im Mittel bei 3688 s B&C-Zeit und knapp 900k Knoten, während LBC alle 20/20 mit 99 s B&C-Zeit löst.

## 5. Lastvergleich R1 (12 parallel) vs. R2 (60 parallel) auf `instance0`

| Instanz | BBC R1 / R2 (Faktor) | LBC R1 / R2 (Faktor) | RstrMIP20 Runde-1-Zeit R1 / R2 (Faktor) |
|---|---|---|---|
| `instance0_30` | 59 s / 110 s (**1,86×**) | 1656 s / 1966 s (**1,19×**) | 329,1 s / 549,5 s (**1,67×**) |
| `instance0_50` | 121 s / 217 s (**1,79×**) | 3540 s / 3544 s (**1,00×**) | 370,2 s / 620,4 s (**1,68×**) |
| `instance0_70` | 164 s / 280 s (**1,71×**) | 3381 s / 3386 s (**1,00×**) | 383,5 s / 644,5 s (**1,68×**) |
| `instance0_90` | 127 s / 223 s (**1,76×**) | 2916 s / 2874 s (**0,99×**) | 348,4 s / 586,5 s (**1,68×**) |

Unter 60-facher Parallelität verlangsamt sich der reine Solver-Durchsatz um ca. **1,68–1,78×** gegenüber 12-facher Parallelität; die LBC-Gesamtzeiten bleiben wegen des 60-min-Wurzellimits bzw. der identischen Rundenzahl bis zum Frühabbruch nahezu unverändert (Ø 1,04×), und die erreichten Lücken nach 60 min sind auf `instance0` in R1 und R2 identisch (`1.62 / 2.19 / 3.03 / 3.01 %`).

## 6. Abweichungen und Korrekturen

- **[C1]** (bereits vorab in `repro_cl/auftrag.py` enthalten): verhaltensneutrale Initialisierung von `BendersCuts` (wird im Originalcode nie gelesen).
- **Eigene Korrekturen auf der WS08:** keine erforderlich.
- **Hinweis Speicheranzeige:** `vergleich.py` meldet unter Windows `0 MB` (`resource.getrusage` nicht verfügbar); bei 238 GB freiem RAM liefen 60 parallele Aufträge ohne Speicherprobleme durch.
