# Auftrag für Claude auf der WS08: Orakel-Wechsel für Nachtlauf 2

Stand 17.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Sofort beginnen.**
- Hintergrund: Nutzerentscheid 17.12. (`netz_sslp/nacht/AUSWERTUNG_NACHT2.md`, Abschnitt 8): Künftig zwei
  Wechselmethoden, Paper-Regel (Haupt) und **Orakel-Wechsel** = je Verfahren und Instanz der Stand mit der kleinsten
  Gesamtzeit unter **allen Phasenenden**; dazu eine **Nachmessung** des gewählten Stands. Verfahren im Kopf von
  `gesamtzeit/orakel_staende.py`.
- Regeln wie in `netz_sslp/AUFTRAG_BNC.md` (Nichts löschen, Selbstkorrektur, Anhalten, Commit, Push), soweit dieser
  Auftrag nichts anderes sagt. Fortschritt in `netz_sslp/nacht/STAND_ORAKEL2.md`, Korrekturen in
  `netz_sslp/nacht/KORREKTUREN_ORAKEL2.md`.
- Kurzform: `$G` = `.venv-g10\Scripts\python.exe`. Alle Befehle aus `BDD3\SSLP`.

Rauchtest auf dem Mac (17.12.): U-B und Netz 2 neu auf gen211, Pool 8, 5,5 min, 10 Jobs mit Rückgabe 0, Nachmessung und
Bericht vollständig. Trockenlauf über alle 12 Arme × 12 Instanzen: 1.030 Phasenenden mit Wirtszeit unter dem bisher
besten Stand (RLS 202, Lbb 161, NLrb-Arme je 46–102). Die Rauchordner liegen nicht im Repo.

Dauer etwa 0,5–1,5 h (Obergrenze der B&C-Rechenzeit 94 CPU-Stunden; die Kappung am besten Stand kürzt stark).

## Nichts löschen

Wie in `AUFTRAG_BNC.md`: **weder `cuts.npz` noch andere Dateien löschen.** Der Lauf braucht die `cuts.npz` aller 144
Ordner des O-Laufs, auch die von RLS (`cl`) und Lbb (`lg`), die nur auf der WS08 liegen.

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. Es läuft nichts anderes: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.
2. `cuts.npz` in allen 144 Arm-/Instanzordnern des O-Laufs lesbar:
   ```powershell
   $G -c "from pathlib import Path; from gesamtzeit.lauf import cuts_ok; o=Path('gesamtzeit/laeufe/20261217-000211_nacht2_O'); print(sum(cuts_ok(p) for a in o.iterdir() if a.is_dir() for p in a.iterdir() if p.is_dir()))"
   ```
   → 144.
3. Dichte Stände `gesamtzeit\laeufe\20261217-022203_nacht2_S\meta.json` vorhanden.

## Block 1: Orakel (Zeitmessung, allein, etwa 0,5–1,5 h)

Selbstkorrektur nur in `gesamtzeit/orakel_staende.py`, und nur für Fehler, die den Ablauf stoppen. **Nicht erlaubt:**
Kandidaten, Kappung, Limits, Nachmessung, Arme, Instanzen oder Tests ändern.
1. Im eigenen Fenster, allein:
   ```powershell
   $G -m gesamtzeit.orakel_staende alle gesamtzeit/laeufe/20261217-000211_nacht2_O --s gesamtzeit/laeufe/20261217-022203_nacht2_S --pool 60 --label nacht2_orakel
   ```
   Ohne `--arme`: alle 12 Arme einschließlich RLS und Lbb. Unten `<R>` = `gesamtzeit\laeufe\<zeit>_nacht2_orakel`.
   Bricht der Lauf ab: einmal `$G -m gesamtzeit.orakel_staende alle --fortsetzen <R>`.
2. **Prüfungen** (stehen oben in `<R>\ERGEBNIS_ORAKEL.md`): Rückgaben ≠ 0: 0; Nachmessung fehlt: 0. Nicht gelöste
   Nachmessungen sind kein Grund zum Anhalten, aber zu nennen.
3. Commit und Push: `<R>` (ohne Dateien über 90 MB), `STAND_ORAKEL2.md`, `KORREKTUREN_ORAKEL2.md`.

## Block 2: Bericht (etwa 10 min)

`netz_sslp\nacht\BERICHT_ORAKEL2.md`, nur berichten, aus `<R>\ERGEBNIS_ORAKEL.md`:
- Orakel je Verfahren: SGM Nachmessung und erste Messung, 2./1., Orakel / Paper-Regel, Phase und Lücke am Orakel-Stand;
- Vergleich mit Orakel-Wechsel: bester Arm, Kandidaten, ausgeschlossene Arme;
- gegen RLS und Lbb: Paper-Regel und Orakel nebeneinander;
- Auffälligkeiten (z. B. Orakel-Stände mit großer Lücke, Unterschiede von 2./1. zwischen den Verfahren), Laufzeit,
  Last (`lastprobe.jsonl`).

Commit und Push.

## Push

Wie in `AUFTRAG_BNC.md`: Die WS08 pusht nach jedem Block selbst, ohne Rückfrage: erst `git pull --no-rebase --no-edit`,
dann `git push`. Scheitert der Push an einem Konflikt, nicht erzwingen, sondern anhalten und melden.
