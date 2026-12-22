# Stand SNIP C&L-Replikation (WS08)

## Block 0: Stand prüfen
- **Zeitpunkt:** 2026-12-21 16:54
- **Umgebung:** Gurobi 10.0.3 (`.venv-g10`), 128 logische Kerne, 255,9 GB RAM gesamt, **238 GB** (`FreePhysicalMemory`) frei, keine anderen `python.exe`-Prozesse aktiv.
- **Prüfung:**
  - `snip_wirt.bestand`: `URTEIL S0 bereit Gurobi=(10, 0, 3) Dateien=[]`
  - `vergleich.py --paper`: Tab. 1 `22.1 / 34.2 / 28.0 %` und `0.8 / 5.9 / 3.0 %`; Tab. 4 BBC `20/20, 163, 116 s`; Tab. 5 BBC `9/20, 4534 s` (alle exakt).
  - `lauf.py --liste`: `r0 (3)`, `r1 (12)`, `r2 (60)`, `tab5 (20)`.
- **Korrekturen:** keine.

## Block 1: R0 (Rauchtest)
- **Beginn:** 2026-12-21 16:53:42
- **Ende:** 2026-12-21 17:09:00 (Dauer: 15m 18s)
- **Suite:** `ergebnisse\20261221-165342_cl_r0`
- **Rückgaben:** 3/3 Rückgabe 0
- **URTEIL:** `URTEIL stufe=r0 bestanden=True a=True b=None c=None`
- **Befund:**
  - BBC `instance0_30`: 52 s (B&C 30 s, 644 Knoten) vs. C&L 72 s (B&C 39 s); LP-Schranke & Optimum exakt gleich.
  - BBC `instance0_50`: 108 s (B&C 79 s, 2494 Knoten) vs. C&L 165 s (B&C 117 s); LP-Schranke & Optimum exakt gleich.
  - RstrMIP K=20 `instance0_50` (900 s): Runde 1 nach 336,6 s (15,152 %) vs. C&L 360,8 s (15,683 %); Runden 1–4: `(1, 336.6, 15.152), (2, 555.5, 9.849), (3, 721.6, 7.655), (4, 900.0, 6.431)`.
- **Speicher & Parallelzahl für Block 3:**
  - `vergleich.py` meldete auf Windows `0 MB` je Lauf (kein `rusage`-RSS). Konservative Abschätzung auf Basis des gemessenen Aufbaus (~0,4 GB, Worst-Case-Spitze ≤ 1,0 GB je Lauf → `S = 3 × 1,0 GB = 3,0 GB`): `P = min(60, floor(0,8 × 238 / 3,0)) = 60` (bei 128 logischen Kernen und 238 GB freiem RAM ist `P = 60` sicher im Limit).
- **Korrekturen:** keine.

## Block 2: R1 (instance0 je Budget)
- **Beginn:** 2026-12-21 17:09:32
- **Ende:** 2026-12-21 18:10:11 (Dauer: 1h 0m 40s)
- **Suite:** `ergebnisse\20261221-170932_cl_r1`
- **Rückgaben:** 12/12 Rückgabe 0
- **URTEIL:** `URTEIL stufe=r1 bestanden=True a=True b=True c=True`
- **Befund:**
  - Tab. 1 nach 60 min (min / max / Ø): `1.6 / 3.0 / 2.5 %` (Mittel 2,46 %) vs. C&L `1.3 / 3.4 / 2.6 %` (Mittel 2,56 %) → (b) erfüllt.
  - Tab. 4 BBC: 4/4 gelöst, Ø 118 s (B&C 84 s, 2506 Knoten) vs. C&L 4/4, Ø 157 s.
  - Tab. 4 LBC: 4/4 gelöst, Ø 2873 s (B&C 96 s, 728 Knoten), Verhältnis LBC/BBC = 24,4 (≥ 3) → (c) erfüllt.
  - Tab. 5 LBC: 4/4 gelöst, Ø 2887 s (B&C 110 s, 1395 Knoten).
- **Korrekturen:** keine.

## Block 3: R2 (alle 20 Instanzen)
- **Beginn:** 2026-12-21 18:10:28
- **Ende:** 2026-12-21 19:11:37 (Dauer: 1h 1m 9s)
- **Suite:** `ergebnisse\20261221-181028_cl_r2`
- **Rückgaben:** 60/60 Rückgabe 0
- **URTEIL:** `URTEIL stufe=r2 bestanden=True a=True b=True c=True`
- **Befund:**
  - Tab. 1 nach 60 min (min / max / Ø): `0.6 / 5.9 / 2.8 %` (Mittel 2,83 %) vs. C&L `0.8 / 5.9 / 3.0 %` (Mittel 3,00 %) → (b) erfüllt.
  - Tab. 4 BBC: 20/20 gelöst, Ø 194 s (B&C 136 s, 2454 Knoten) vs. Paper 20/20, 163 s, 116 s, 3348.
  - Tab. 4 LBC: 20/20 gelöst, Ø 2521 s (B&C 79 s, 970 Knoten) vs. Paper 20/20, 2333 s, 71 s, 1231; Verhältnis LBC/BBC = 13,0 (Paper 14,3) → (c) erfüllt.
  - Tab. 5 LBC: 20/20 gelöst, Ø 2541 s (B&C 99 s, 1678 Knoten) vs. Paper 20/20, 2385 s, 71 s, 4236.
- **Korrekturen:** keine.

## Block 4: Tab. 5 (BBC ohne Presolve/Cuts)
- **Beginn:** 2026-12-21 19:11:54
- **Ende:** 2026-12-21 21:15:25 (Dauer: 2h 3m 31s)
- **Suite:** `ergebnisse\20261221-191154_cl_tab5`
- **Rückgaben:** 20/20 Rückgabe 0
- **URTEIL:** `URTEIL stufe=tab5 bestanden=True a=True b=None c=None`
- **Befund:**
  - Tab. 4 BBC: 20/20 gelöst, Ø 184 s (B&C 132 s, 2454 Knoten).
  - Tab. 5 BBC (ohne Presolve/Cuts): **15/20 gelöst**, Ø B&C-Zeit **3688 s**, Ø 897078 Knoten (vs. C&L Paper 9/20, ≥ 4534 s, ≥ 2923914 Knoten).
- **Korrekturen:** keine.

## Block 5: Bericht
- **Ende:** 2026-12-21 21:16
- **Bericht:** `ergebnisse\BERICHT_CL.md` erstellt. **HALT: Ende Paket A (SNIP vollständig bestanden).**
