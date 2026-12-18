# Stand Nachmessung Saat 3 (WS08)

Auftrag `netz_sslp/AUFTRAG_SAAT3.md`, Paket cbb34606.

## Block 0: Stand prüfen

- 18.12.2026 10:29. **Bestanden.**
- Keine python.exe lief.
- `modelle_saat3.json` nennt 6 Arme (UB_A3, UB_B3, UB_C3, UB_D3, UB_C3T3, UB_Aalt), alle Modelldateien vorhanden.
- `20261217-200127_bauform_O`: 108/108 Ordner mit bnc.jsonl; `20261217-220745_bauform_T3`: 48/48.

## Block 1: Online-Lauf Saat 3

- Beginn 10:29, Ende 11:47 (allein, eigenes Fenster). **Bestanden.** Lauf `gesamtzeit/laeufe/20261218-102934_bauform_S3`
  (`<S3>`), 6 Arme × gen201–212 = 72 Jobs.
- Prüfungen: 72/72 Rückgabe 0 (`meta.json`); `bnc_fertig` in allen 72 Ordnern.
- `netz_sslp.saat3 <S3>` Rückgabe 0 → `<S3>/ERGEBNIS_SAAT3.md`, `<S3>/ergebnis_saat3.json`. Kein Entscheid (nur Zahlen):

| Vergleich | Saat 1 | Saat 2 | Saat 3 | 3 Saaten roh | schneller | lastbereinigt | schneller |
|---|--:|--:|--:|--:|--:|--:|--:|
| C/A (Attention weg) | 1,106 | 0,990 | 0,954 | 1,015 | 5/12 | 1,015 | 5/12 |
| D/C (Verlauf auf C) | 0,957 | 1,093 | 0,971 | 1,005 | 8/12 | 1,005 | 8/12 |
| B/A (Kontrolle) | 1,045 | 1,027 | 0,997 | 1,023 | 6/12 | 1,022 | 6/12 |
| C3T3/C3 (T3 auf C) | 0,956 | 1,018 | 1,079 | 1,016 | 5/12 | 1,016 | 5/12 |

- Last: A_alt neu / A_alt in Stufe 1+2 = **1,301** (A_alt in diesem Lauf 30 % langsamer). Die Lastprobe zeigt das nicht
  (Median 1,99 s gegen 2,16 s in Stufe 1+2).
- `cuts.npz` nicht committet (bleiben liegen). Korrekturen: keine. **Paket abgeschlossen.**
