# Orakel-Wechsel Nachtlauf 2 WS08: Stand

Auftrag `netz_sslp/AUFTRAG_ORAKEL_NACHT2.md` (Paket 1850ffc, gepullt 17.12.). Korrekturen in `KORREKTUREN_ORAKEL2.md`.

## Block 0: Stand

- `git pull` d37b4e6 → 1850ffc. Kein python.exe läuft.
- `cuts.npz` lesbar in 144/144 Arm-/Instanzordnern von `gesamtzeit/laeufe/20261217-000211_nacht2_O`.
- `gesamtzeit/laeufe/20261217-022203_nacht2_S/meta.json` vorhanden.
- **Bestanden.**

## Block 1: Orakel (`gesamtzeit/laeufe/20261217-133401_nacht2_orakel`)

- Befehl laut Auftrag (alle 12 Arme, `--s …_nacht2_S`, `--pool 60`, Label `nacht2_orakel`), eigenes Fenster, allein.
  Beginn 13:34:01.
- Ende 14:54:44 (1 h 21 min). **Prüfungen bestanden** (`ERGEBNIS_ORAKEL.md`): Rückgaben ≠ 0: 0 von 1.171;
  Nachmessung fehlt: 0; Nachmessung nicht gelöst: 0. Keine Datei > 90 MB. Korrekturen Block 1: keine.
- Gepusht dd3fd8b.

## Block 2: Bericht

- `nacht/BERICHT_ORAKEL2.md` aus `ERGEBNIS_ORAKEL.md`: Orakel bester Arm Misch U-B → N2 (0,5 %), SGM 294 s (Nachmessung);
  Kandidaten Misch 2 %, U-B, Misch 1 %, Misch SU-A → N2; Netz-2-Arme, Kern-Ridge und SU-A ausgeschlossen. 2./1.
  NLrb 1,004–1,052, RLS 1,015, Lbb 0,991.
- **Paket abgeschlossen.** Nichts gelöscht.
