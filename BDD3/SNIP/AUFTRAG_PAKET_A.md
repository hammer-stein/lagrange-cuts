# Auftrag für Claude auf der WS08: SNIP – Paket A (Reproduktion Chen & Luedtke: S0 + S1)

Stand 20.12.2026. Nach der verbindlichen Dreiteilung (`codex_pakete/STRUKTUR.md`): **Paket A** reproduziert ausschließlich **Chen & Luedtke (IJOC 2022)** mit ihrem unveränderten Originalcode (`BDD3/SSLP/daten/chen_luedtke/*.py`, seit Commit `69baaf8c` im Repo, per `.gitattributes` `-text` bitgleich). **HALT nach S1.** Paket B (`[K4]`-Nachweis gegen die S1-Läufe, keine RLS-Eichung) und Paket C (NLrb + `S4`) folgen gesondert.

## Grundlagen

- **Detailauftrag & Entscheidungstabellen:** [AUFTRAG_CL_REPLIKATION.md](AUFTRAG_CL_REPLIKATION.md) (Blöcke 0–5).
- **Plan:** `today/plan-snip-replikation.md`.
- **Daten:** `daten/chen_luedtke/Instances_SNIP` und `Results_in_the_paper` (per `.gitattributes` `-text` bitgleich im Repo; SHA-256-Prüfung über `snip_wirt.bestand`).

## Umgebung

Alle Befehle in PowerShell aus `BDD3\SNIP`:

```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

Gurobi **10.0.3**, **1 Thread** je Auftrag. Neben dem Lauf keine weiteren rechenintensiven Prozesse.

## Ablauf

### Block 0: S0 Bestand (ca. 5 min)
```powershell
& $G -m snip_wirt.bestand
& $G repro_cl\vergleich.py --paper
& $G repro_cl\lauf.py --liste
```

| Ergebnis | Weiter |
|---|---|
| `URTEIL S0 bereit …` und Paper-Referenzwerte stimmen | Block 1 |
| `URTEIL S0 halt …` | **Halt**, Bericht |

### Blöcke 1–5: S1 Replikation (ca. 7–9 h, siehe [AUFTRAG_CL_REPLIKATION.md](AUFTRAG_CL_REPLIKATION.md))
1. **R0 (Rauchtest, ca. 20 min):** `& $G repro_cl\lauf.py --stufe r0 --parallel 3` → `vergleich.py` → Parallelzahl `P` nach Speicherregel.
2. **R1 (`instance0` je Budget, ca. 2–2,5 h):** `--stufe r1 --parallel 12` → `vergleich.py`.
3. **R2 (alle 20 Fokusinstanzen, ca. 2–2,5 h):** `--stufe r2 --parallel <P>` → `vergleich.py`.
4. **Tab. 5 (BBC ohne Presolve/Cuts, ca. 1,5–4 h):** `--stufe tab5 --parallel 20` → `vergleich.py`.
5. **Bericht:** `ergebnisse\BERICHT_CL.md` erstellen → **HALT: Ende Paket A.**

## Erlaubt / Nicht erlaubt

- **Erlaubt:** Fortsetzen abgebrochener Läufe (`--fortsetzen`), Parallelzahl nach Speicherregel, rein verhaltensneutrale Zusätze in `repro_cl\*.py` wie `[C1]` (mit Nachweis in `KORREKTUREN_CL.md`).
- **Nicht erlaubt:** Dateien unter `BDD3\SSLP\daten\chen_luedtke\` ändern; Stufen, Parameter (`K = 20`, `δ = 0,5`, `α = 0,1`), Limits oder Toleranzen ändern; Dateien löschen; `S2`/`S3`/`S4` starten.
