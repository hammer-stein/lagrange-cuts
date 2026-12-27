# CFL-S-Paket: BDD3- und RLS-Replikation (Gurobi 10)

Stand 18.12.2026. Plan und Begründungen: `today/plan-cfls-replikation.md`. Auftrag für die WS08: `AUFTRAG_WS08.md`.

## Was das Paket rechnet

- **Instanzen:** die 16 Bodur-Instanzen cap101–cap134 (CFL-S, |S| = 250).
  - Daten bitgleich in `BDD3/PROX/daten/bodur_original`, SHA-256-Prüfung beim Laden.
  - Orakel (wahres Optimum) in `BDD3/PROX/daten/orakel.json` und den rationalen Zertifikaten.
- **BDD3** (Rahmaniani et al., OR 2020) mit dem Wirt `BDD3/PROX/bdd3_cfls` (PROX pur):

  | Konfiguration | Profil | δ₀ | Rolle |
  |---|---|---|---|
  | K1 | `core` + E2 | 1e-3 | Wirt bisher ([K12], [K14]) |
  | K2 | `bdd3_extensions` (E1 + E2 + E3) | 1e-2 | wörtlich wie im Paper (§5) |
  | K3 | `bdd3_extensions` | 1e-3 | wörtlich bis auf δ₀ |

- **RLS** (Chen & Luedtke, IJOC 2022), Einstellung LBC:
  - Rechnung: RstrMIP, δ = 0,5, K = 10, Frühabbruch, danach B&C mit Benders-Lazy-Cuts bis 1 %.
  - Kern: der Nachbau `BDD3/SSLP/sslp_wirte` (Nachbau-Kern) mit dem CFL-S-Wirt `cfls/wirt.py`.
  - Der C&L-Originalcode wird nicht verwendet.
- **Seeds:** 0, 1, 2 als Gurobi-Seed. BDD3 bekommt sie über `Config.seed`, RLS über die Umgebung aller Modelle.
- **Threads:** ein Thread je Auftrag (wie im Paper).
- **Speicher:** Gurobi `SoftMemLimit` 8 GB je Auftrag.

## Stufen

1. **Stufe A, Wurzel (Tab. 1 und 4):** K1, K2, K3 × 16 Instanzen × 3 Seeds = 144 Aufträge.
   - Profil `paper_root`: 1 h, nur Wurzel.
   - Ausgewiesen werden BD, BDD1 und BDD3. BD und BDD1 sind exakte Zwischenstände desselben Laufs ([K15]).
2. **Regel (vorab festgelegt):** wählt K\*, ohne dass jemand eingreift (`paket.regel`).
   - L_K = Gruppenmittel über die 4 Instanzen der Mediane über die Seeds der BDD3-Wurzellücke zum Orakel.
   - d(K) = Σ |ln(L_K / L_Paper)| über die 4 Gruppen.
   - Gültig ist K, wenn:
     - BDD3 bei allen Instanzen unter BDD1 liegt, und
     - die Wurzel-UB-Lücke in jeder Gruppe höchstens 1,5 % beträgt.
   - Gewählt wird K2, wenn d(K2) ≤ 1,1 · min d. Sonst das kleinste d, wobei bei K1 ≈ K3 (innerhalb 10 %) K3 gewinnt.
   - Gibt es keine gültige Konfiguration, hält der Treiber an.
3. **Stufe B, Gesamtlauf (Tab. 2):** BDD3 K\* und RLS × 16 Instanzen × 3 Seeds = 96 Aufträge.
   - BDD3 mit Profil `paper_full`: 10 h, Wurzel höchstens 5 h, Ziel 1 %.
   - RLS mit 10 h, Ziel 1 %.

## Befehle (aus `BDD3/CFLS`, Python von `BDD3/SSLP/.venv-g10`)

```
python -m cfls.paket rauch --instanz cap101 --zeit 600     # Rauchtest: BDD3 K2 (600 s mit Baum) und RLS (600 s)
python -m cfls.paket anlegen                               # legt ergebnisse/<zeit>_cfls mit Stufe A an
python -m cfls.paket starten ergebnisse/<suite> --parallel 48 [--fortsetzen]
python -m cfls.paket auswerten ergebnisse/<suite>          # ERGEBNIS.md jederzeit neu (auch während des Laufs)
python -m pytest                                           # Wirttests (Benders, Gültigkeit der RLS-Cuts, B&C-Optimum)
```

- Jeder Auftrag liegt in einem eigenen Ordner `A/<instanz>__bdd3_<K>__s<seed>` bzw. `B/...`.
- **BDD3-Auftrag:**
  - `auftrag.json`, `status.json`, `ergebnis.json`, `stdout.log`;
  - `lauf/<laufname>/` mit `summary.json`, `iterations.jsonl` und dem Masterprotokoll. Ankerdateien sind aus.
- **RLS-Auftrag:**
  - `auftrag.json`, `status.json`, `ergebnis.json`, `stdout.log`;
  - zusätzlich `wurzel.json`, `wurzel.txt` (Runden), `bnc.log`, `rls.json` und `cuts.npz`.

## Abweichungen vom Paper (gewollt)

- **Solver:** Gurobi 10.0.3 statt CPLEX 12.7, die Rechner unterscheiden sich.
  - Für BDD3 zählen deshalb die Lücken.
  - Die Zeiten sind nur als Größenordnung vergleichbar.
- **δ₀ und E3:** Beide sind die Achsen der Wahl in Stufe A (E3 = innere MILPs mit 0,5 % Lücke).
  - E1 greift auf CFL-S nie (README PROX, Offene Punkte).
- **RLS ist im Paper von Rahmaniani nicht enthalten.**
  - Bezug für RLS ist BDD3 auf denselben Instanzen und demselben Rechner (SGM mit Shift 10 s, Siege).

## WS08-Gesamtpaket S0–S2

Die PowerShell-Befehle für S0–S2 stehen im [WS08-Auftrag](AUFTRAG_WS08.md). `cfls.stufen` führt S0 und S2 (Eichung
RLS) aus, die BDD3-Konfigurationswahl (S1) steht in `cfls.paket`.

## Paket C (25.12.2026): Potenzialprobe + Training → S3 → S4 → Hauptlauf, durchlaufend

**Zweigeteilt ab 26.12.2026 (Nutzerentscheid; seit 27.12.: Probe 6 Instanzen mit Laufzeit-Hebeln, Lerndaten nach der Probe angehalten, siehe `BDD3/AUFTRAG_TEIL1_ALLE.md`):** `teil1` = Lerndatenaufnahme (bis zum Packen, leere Lernpfade mit
`leer.json` vermerkt) parallel zur Potenzialprobe auf 12 Instanzen, ausgewertet mit Paper-Regel und Orakel-Wechsel →
`teil1.json`, Halt. `teil2` (nur auf Wort des Nutzers) = Netztraining, S3 → S4 → Hauptlauf. `gesamt` entfällt.

Auftrag `AUFTRAG_PAKET_C.md`, Pipeline `cfls/paket_c.py` auf dem gemeinsamen Treiber `../SSLP/netz_sslp/paket_c.py`
(wie FMCND: Arme, Stände, B&C aus dem Cut-Protokoll mit LP-Prüfung, Orakel-Wechsel vorbereitet, Potenzialprobe mit
Tor vor dem Netztraining, Rückfall mit Varianten), y\* aus `cfls/training.py`. Ersetzt S3, S4, Hauptlauf und
Orakel-Wechsel des alten Entwurfs (`cfls.stufen`, `cfls/wechsel.py`, entfernt): Dieser rechnete den Orakel-Wechsel
gesondert nach dem Hauptlauf aus Präfixen, ließ NLrb und die Lernpfade mit K = 10 gegen RLS\* mit K = 20 laufen und
stoppte NLrb am Paper-Stand.

- **Arme:** BDD3 K3 (`paper_full` im Hauptlauf), RLS\* = R2 aus `s2.json` (K = 20, δ = 0,5, α = 1, Frühabbruch),
  NLrb Saaten 1–3 mit K und δ von RLS\*; Lernpfade ebenso.
- **Mengen:** L = Block 2, E = Block 3 (S3 mit ≥ 9/16 und Faktor ≤ 0,90), P = Block 1, T = Block 4; Probe auf
  cap101/104/111/121/122/123-b3 (R2 in S2 gelöst, 131–134 wegen der Orakelkosten draußen).
- **Rauchtest** (`CFLS_RAUCH=1`, Mac, synthetische Instanzen): ganze Pipeline in etwa 6 min, alle Urteile, Orakel-Schritt
  ab den gespeicherten Ständen, Schranken verträglich.
