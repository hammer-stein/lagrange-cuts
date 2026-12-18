# Auftrag für Claude auf der WS08: Nachmessung Saat 3 (Attention, Verlauf, T3)

Stand 18.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Sofort beginnen.**

Die drei Bauform-Tests wurden online nur mit den Saaten 1 und 2 verglichen. Dabei zeigten die beiden Saaten jedes Mal in entgegengesetzte Richtungen. Jetzt läuft Saat 3 nach. Alle Modelle sind schon trainiert und liegen in `netz_sslp/nacht/20261217-182012_BF/online/`. Es wird nichts trainiert.

**Regeln** wie in `netz_sslp/AUFTRAG_BAUFORM.md` (Nichts löschen, Selbstkorrektur höchstens 3-mal und nur bei Fehlern, die den Ablauf stoppen, Anhalten und melden). Fortschritt in `netz_sslp/nacht/STAND_SAAT3.md`.

Kurzform: `$G` = `.venv-g10\Scripts\python.exe`. Alle Befehle aus `BDD3\SSLP`.

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`).
2. `netz_sslp\nacht\20261217-182012_BF\online\modelle_saat3.json` nennt 6 Arme: UB_A3, UB_B3, UB_C3, UB_D3, UB_C3T3, UB_Aalt. Alle Modelldateien liegen vor.
3. In `gesamtzeit\laeufe\20261217-200127_bauform_O\` und `gesamtzeit\laeufe\20261217-220745_bauform_T3\` hat jeder Arm-/Instanzordner eine `bnc.jsonl`.

## Block 1: Online-Lauf (Zeitmessung, allein, etwa 1–1,5 h)

1. Im eigenen Fenster starten:
   `$G -m gesamtzeit.lauf alle --stufe 8 --netz13 netz_sslp/nacht/20261217-182012_BF --modelle-datei modelle_saat3.json --pool-wirt 60 --label bauform_S3`
   - 6 Arme × gen201–212 = 72 Jobs.
   - Unten heißt dieser Lauf `<S3>`.
2. **Prüfungen:**
   - alle 72 Rückgaben 0 (`<S3>\meta.json`);
   - `bnc_fertig` in jedem Ordner.
3. `$G -m netz_sslp.saat3 <S3>` erzeugt `<S3>\ERGEBNIS_SAAT3.md` und `<S3>\ergebnis_saat3.json`.
4. Commit und Push von `<S3>` (ohne `cuts.npz`) und `STAND_SAAT3.md`. Die `cuts.npz` bleiben liegen.

Ein Entscheid wird nicht getroffen. Der Bericht gibt nur die Zahlen aus.
