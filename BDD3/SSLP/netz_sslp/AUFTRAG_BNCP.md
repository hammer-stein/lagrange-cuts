# Auftrag für Claude auf der WS08: Paket BNCP (λ-Kopf mit Positivteil an den B&C-Punkten)

Stand 16.12.2026, geschrieben von Claude auf dem Mac des Nutzers. **Sofort beginnen.** Paket BNC ist nach Block 2
angehalten; Block 3 und 4 von BNC sind zurückgestellt (Nutzerentscheid 16.12. nach Auswertung von Block 2, Begründung in
`PLAN_BNC_POSITIV.md`, Abschnitt „Anlass“). In `STAND_BNC.md` vermerken: „Block 3/4 zurückgestellt, weiter mit BNCP“.
Die `cuts.npz` von `gesamtzeit\laeufe\20261216-122100_bnc_O` bleiben stehen (Block 3 wird später nachgeholt).
- Plan und Ziel: `netz_sslp/PLAN_BNC_POSITIV.md` (Nutzerentscheid 16.12.: „Kern + Positivteil“). Verfahren im Kopf von
  `netz_sslp/nacht_bnc.py`, Ziel in `netz_sslp/hoehe_torch.py` (`Hoehe.ziel`, Zusatz „p“, `KAPPA_P = 1`).
- Regeln wie in `netz_sslp/AUFTRAG_BNC.md` (Nichts löschen, Selbst entscheiden, Selbstkorrektur, Anhalten, Commit,
  Push), soweit dieser Auftrag nichts anderes sagt. Fortschritt in `netz_sslp/nacht/STAND_BNCP.md`, Korrekturen in
  `netz_sslp/nacht/KORREKTUREN_BNCP.md`.
- Kurzform wie dort: `$G` = `.venv-g10\Scripts\python.exe -m netz_sslp.nacht_bnc`, `$TP` = `.venv-torch\Scripts\python.exe`.
  Alle Befehle aus `BDD3\SSLP`.

Unterschied zu BNC: dieselben B&C-Punkte und derselbe Cache (aus dem BNC-Lauf übernommen, **keine** neue Punktrechnung);
nur das Trainingsziel ist anders. Ziel je Zustand: soft-min über den Kern {ŷ, y*, ŷ_next} wie U-B plus 1 · Mittel über
die gültigen B&C-Punkte von min(max(h̃, 0), 1). Zelle `U-B05+RKMp` (F0, F2) / `U-B20+RKMp` (F1), Arm **U-B+RKMp**.

Rauchtest auf dem Mac (16.12.): vorbereiten mit `--punkte-von`, 2 Runden × 1 Epoche, Bewertung von 30 Zuständen, Bericht
(beide Wege: Vorfilter erfüllt → Befehl mit 3 Armen; nicht erfüllt → „kein O“), O 40 s auf gen101 mit Rückgabe 0.

Dauer: offline etwa 45 min; nur wenn der Vorfilter erfüllt ist, dazu O etwa 2–2,5 h und dichte Stände etwa 1–1,5 h
(beide allein).

## Block 0: Stand prüfen (etwa 5 min)

`git pull`, dann prüfen:
1. BNC Block 2 abgeschlossen und gepusht; es läuft nichts anderes (`Get-CimInstance Win32_Process -Filter "Name='python.exe'"`).
2. BNC-Lauf `netz_sslp\nacht\20261216-121054_BNC\` mit `punkte_bnc.npz`, `punkte_bnc.json`, `cache\` (12 Dateien).
3. T-Lauf `netz_sslp\nacht\20261216-005905_T\` wie in Block 0 von BNC (Datenordner mit `daten.npz`, U-B-Modelle).

## Block 1: Offline, Zelle U-B+RKMp und Vorfilter (etwa 45 min)

Selbstkorrektur nur in `netz_sslp/nacht_bnc.py` und `netz_sslp/hoehe_torch.py`.
1. `$G vorbereiten --variante RKMp --punkte-von netz_sslp\nacht\20261216-121054_BNC` → Laufordner
   `netz_sslp\nacht\<zeit>_BNCP` (unten `<P>`). U-B je Faltung muss `{0: U-B05, 1: U-B20, 2: U-B05}` sein; `meta.json`
   hat `"punkte": "RKMp"`; `<P>` hat `punkte_bnc.npz` und den Cache des BNC-Laufs.
2. **Kein** `punkte`-Schritt.
3. `$G runden <P> --torch-python $TP --prozesse 56 --threads 16` (etwa 30–40 min, 6 Runden wie BNC).
4. `$G bewerten <P> --torch-python $TP --prozesse 56`.
5. `$G bericht <P>` → `<P>\ERGEBNIS.md`, `<P>\vorfilter.json`, `<P>\online\befehl.txt`.

**Vorfilter (vorab):** U-B+RKMp geht online, wenn ihr Leitmaß (spät) höchstens 10 % hinter U-B liegt. Das Programm
entscheidet. **Fällt der Vorfilter** (`befehl.txt` = „kein O …“), endet das Paket hier: `netz_sslp\nacht\BERICHT_BNCP.md`
mit der Tabelle aus `ERGEBNIS.md` (auch Spalte Positivteil) und dem Prüfziel-Verlauf je Faltung (`modelle\*RKMp*.jsonl`),
dann Commit und Push. Keine Blöcke 2–4.

## Block 2: O online gen12 (nur nach Vorfilter; Zeitmessung, allein, etwa 2–2,5 h)

Selbstkorrektur nur im Abschnitt „Start“ von `gesamtzeit/lauf.py`.
1. Den Befehl aus `<P>\online\befehl.txt` mit `.venv-g10\Scripts\python.exe` statt `python` im eigenen Fenster starten.
   Arme: Netz 2, U-B, U-B+RKMp (36 Jobs zugleich, `--pool-wirt 36`). Netz 2 und U-B laufen neu mit (gleiche Last).
2. **Prüfungen:** alle Rückgaben 0; `cuts.npz` in jedem Arm-/Instanzordner.

## Block 3: Dichte Stände (nur nach Vorfilter; Zeitmessung, allein, etwa 1–1,5 h)

Selbstkorrektur nur in `gesamtzeit/switch_staende.py`. `<O>` = `gesamtzeit\laeufe\<zeit>_bncp_O`, `<ARME>` = alle drei
Arme aus `<O>\meta.json`, kommagetrennt. Ein Lauf, kein Lbb-Lauf:
```powershell
.venv-g10\Scripts\python.exe -m gesamtzeit.switch_staende alle <O> --arme <ARME> --ziele 0.05,0.1,0.15,0.25,0.35,0.5,paper --t-ref-arme <ARME> --diagnose L0.75,L1 --diagnose-arme <ARME> --diagnose-limit 1800 --pool 50 --label bncp_S
```
**Prüfungen** wie BNC Block 3.

## Block 4: Regel und Bericht (nur nach Vorfilter)

1. `$G regel <O> gesamtzeit\laeufe\<zeit>_bncp_S` → `<O>\REGEL_BNC.md`, `<O>\regel_bnc.json`.
2. `netz_sslp\nacht\BERICHT_BNCP.md`, nur berichten: Vorfilter mit den Maßen (auch Positivteil); Regel für U-B+RKMp
   („trägt / offen (zensiert) / trägt nicht“, beste Regel, Verhältnis zu Netz 2, Anzahl schneller, streng und günstig;
   Regelwahl im Nachhinein ausgewiesen); Diagnose B&C-Zeit bei gleicher Lücke gegen U-B und Netz 2; Paper-Regel je Arm;
   Vergleich U-B und Netz 2 mit dem BNC-O-Lauf (Lastrauschen).
