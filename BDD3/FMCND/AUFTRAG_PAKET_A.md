# Auftrag für Claude auf der WS08: FMCND – Paket A (Reproduktion BDD3: S0 + S1)

Stand 20.12.2026. Nach der verbindlichen Dreiteilung (`codex_pakete/STRUKTUR.md`): **Paket A** reproduziert ausschließlich die veröffentlichten Ergebnisse von **Rahmaniani et al. (OR 2020)** (`BDD3` gegen Tab. 1, Tab. 4 und Tab. 2) inkl. Gate `G-FMCND`. **HALT nach S1.** Paket B (RLS-Eichung) und Paket C (NLrb + `S4`) folgen gesondert.

## Grundlagen

- **Plan und Regeln:** `today/plan-fmcnd-replikation.md` (§7) und `BDD3/FMCND/README.md`.
- **Treiber:** `python -m fmcnd.paket` (Modus `--nur-s1` für Paket A).
- **Ausgabe:** `BDD3/FMCND/ergebnisse/<suite>/` mit `meta.json`, `URTEIL.txt`, `wahl_s1.json`, `ERGEBNIS.md`, `lauf.log` und je Auftrag `ergebnis.json` / `status.json`.
- **Rohdaten (ohne Lizenz, nicht im Repo):** `fmcnd.holen` lädt die BCompose-Dateien lokal nach `daten/bcompose/` und prüft jede Datei gegen `daten/sha256.json`.

## Umgebung

Alle Befehle in PowerShell aus `BDD3\FMCND`:

```powershell
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
# $env:GRB_LICENSE_FILE muss lokal auf die gültige Gurobi-Lizenz zeigen
```

Gurobi **10.0.3**, **1 Thread** je Auftrag. Neben dem Lauf keine weiteren rechenintensiven Prozesse.

## Ablauf

### Block 0: Stand prüfen (ca. 5 min)
1. Kein anderer Python-Prozess aktiv (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`).
2. Freien Arbeitsspeicher ablesen:
   ```powershell
   $frei = [Math]::Floor((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB)
   ```
3. Rohdaten laden & SHA-256 prüfen:
   ```powershell
   & $G -m fmcnd.holen
   ```

### Block 1: S0 Bestand & Speicher (ca. 15 min)
```powershell
& $G -m fmcnd.paket bestand
& $G -m pytest -q tests/test_paket_a.py tests/test_r0.py tests/test_wirt.py
& $G -m fmcnd.paket speicher --nur-s1 --frei-gb $frei
```
*(Falls `test_rls_wirt.py` ebenfalls grün ist, darf auch `& $G -m pytest -q` laufen.)*

| Ergebnis | Weiter |
|---|---|
| `URTEIL S0-bestand: ok` **und** `URTEIL S0: ok parallel=<P>` **und** Tests grün | Block 2 mit `$Parallel = <P>` |
| `halt` oder Test rot | **Halt**, Bericht (Ursache in `PROTOKOLL` / Antwort) |

### Block 2: S1 Replikation BDD3 + Gate `G-FMCND` + Tab. 2 (`--nur-s1`)
```powershell
& $G -m fmcnd.paket anlegen --label paket_a
# $Suite auf den ausgegebenen Suite-Pfad setzen, z. B. ergebnisse\20261220-150000_paket_a
& $G -m fmcnd.paket starten $Suite --nur-s1 --parallel $Parallel --fortsetzen
```

Was `starten --nur-s1` automatisch macht:
1. **EF-Referenzen (`F-O2`):** `P` (30 Instanzen: `r04–r09`, Korrelation `0`, 16 Szenarien, Limit 4 h) und `E` (20 Instanzen, Limit 2 h).
2. **S1a (Tab. 1 & 4):** `K1`, `K2`, `K3` (je `BD`, `BDD1`, `BDD3`, Seeds `0–2`, 1 h Wurzel) auf `P`, verschränkt gestartet.
3. **Wahlregel `K*` & Gate `G-FMCND`:**
   - Gültig: alle Netzwerte vorhanden und je Netz `BDD3 < BDD1` (Mittel).
   - Wahl: `d(K) = Σ |ln(L_K(n) / L_Paper(n))|`; Vorrang `K1`, dann `K2` innerhalb `10 %`, sonst bestes gültiges `K`.
   - Gate `G-FMCND`:
     - `G1`: `BD` je Netz innerhalb `±3 pp` von Tab. 1
     - `G2`: Rangfolge `BD > BDD1 > BDD3` in jedem Netz
     - `G3`: Mittel `BDD3 <= 0,5 · Mittel BD`
4. **S1b (Tab. 2):** Teilmenge `r04 / r05 / r07` (15 Instanzen), `BDD3 K*` und `BD`, Seed `0`, 10 h Limit (5 h Wurzel).

| Ergebnis | Weiter |
|---|---|
| `URTEIL S1: K*=… d=… tab2=…` | **HALT: Ende Paket A.** Bericht erstellen & kleine Ergebnisdateien committen/pushen (auf Wort des Nutzers) |
| `URTEIL S1: halt …` | **HALT** mit Bericht (`wahl_s1.json`, `ERGEBNIS.md`, fehlgeschlagene Aufträge) |

## Erlaubt / Nicht erlaubt

- **Erlaubt:** Fortsetzen nach Abbruch (`--fortsetzen`), Parallelzahl bei Speicherknappheit senken (protokollieren), rein technische Ablauf-/Pfad-Fixes mit Test.
- **Nicht erlaubt:** Methode, `KONFIG_BDD3` (`K1–K3`), Wahlregel, Gate-Schwellen, Instanzmengen oder `daten/sha256.json` ändern; BCompose-Rohdaten ins Repo committen; `cuts.npz` oder Ergebnisse löschen; `S2`/`S3`/`S4` starten.

## Abschlussbericht Paket A

Kurz auf Deutsch (in `ERGEBNIS.md` + Abschlussmeldung):
- `K*`, `d(K1–K3)`, Gate `G1–G3` mit Zahlen;
- Tab.-1-Vergleich (`BD`, `BDD1`, `BDD3`, Zeit, UB) und Tab.-2-Vergleich (`r04/r05/r07`);
- Auffälligkeiten (nicht bewiesene EF-Optima, fehlgeschlagene Aufträge, Speicher).
