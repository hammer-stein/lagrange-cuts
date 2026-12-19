# Stand |S|=200-Lauf U-B (WS08)

Auftrag `netz_sslp/AUFTRAG_S200.md`, Paket f6ddd253.

## Block 0: Stand prüfen

- Beginn 18.12.2026 13:48, Ende 13:51. **Bestanden.**
- Keine python.exe lief.
- Freier Arbeitsspeicher 251.314.788 KB (≈ 240 GiB) ≥ 192 GB → Wirtspool bleibt 60.
- `<L>/online/UB_A1.npz` … `UB_A3.npz`, `UB_C1.npz` … `UB_C3.npz` vorhanden; `modelle_s200.json` mit 6 Armen.
- S200 und z\*: 12 Paare ohne Fehler (sslp1_50_40_200 −289,57 … sslp3_20_100_200 −853,98).
- Lizenz: `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`, vor jedem Start in der startenden Shell gesetzt.
- Korrekturen: keine.

## Block 1: Rauchtest

- Beginn 13:51, Ende 16:39. **Bestanden.**
- Online `gesamtzeit/laeufe/20261218-135144_s200_ub_rauch` (sslp1_20_100_200, A1, C1, RLS, Lbb, Wirt 120 s,
  B&C 120 s): 4/4 Rückgabe 0, jeder Ordner hat `bnc.jsonl` mit `paper`. Abbruch bei allen vier „zeit“ (120 s reichen
  bei |S| = 200 nicht bis zur Regel); B&C am Paper-Stand bei allen vier am Limit (Status 9).
- Orakel, erster Versuch: Abbruch vor dem ersten Job mit „reih_zent_b0.05_netz_UB_A1/sslp1_20_100_200: Paper-Stand
  3662 ist kein Phasenende“. Endet der Wirt vor der Regel („zeit“), liegt der Paper-Stand am Endstand mitten in einer
  Phase; `--paper-zuerst` verlangte ein Phasenende. Block 2 sieht „zeit“ ausdrücklich vor, Block 3 träfe es also auch.
- **Korrektur 1** (`gesamtzeit/orakel_staende.py`, `alle`, Zweig `paper_zuerst`): Ist der Paper-Stand kein Phasenende,
  wird er als zusätzlicher Kandidat aus dem Verlauf angehängt (Phase = letzte volle Phase + 1, Ziel `paper`). Regel,
  Limits, Kappe und Kandidaten unverändert; der Paper-Stand ist derselbe, den der Online-Lauf gelöst hat.
- Orakel, zweiter Versuch `gesamtzeit/laeufe/20261218-135647_s200_orakel_rauch` ab 13:56: Die 4 Paper-Stände laufen mit
  vollem Limit 3.600 s (online bei 120 s ungelöst). Der Rauchtest dauert darum länger als die geplanten 10 min.
- Orakel-Rauch fertig 16:38: Rückgaben ≠ 0: 0 von 8, Nachmessung fehlt: 0, Zeile „Paper-Stand zuerst“ vorhanden.
  Paper-Stand bei A1 in 3.523 s gelöst (Orakel P2 → 2.769 s Nachmessung), bei C1, RLS, Lbb nicht in 3.600 s. „Nicht
  gelöst: 4“ und die 240 s der übrigen Arme folgen aus der Rauch-Kappe 120 + 120 = 240 s; im Volllauf ist die Kappe
  7.200 + 3.600 = 10.800 s ≥ jedem Paper-Wert.
- Bericht `netz_sslp.s200_ub bericht` Rückgabe 0, `ERGEBNIS_S200.md` und `ergebnis_s200.json` im Rauchordner.
- Rauchordner nicht committet. Korrekturen: 1 (siehe oben).

## Block 2: Online-Lauf

- Beginn 16:39, Lauf `gesamtzeit/laeufe/20261218-163912_s200_ub` (`<O10>`), Konsole `gesamtzeit/laeufe/konsole_s200_ub.log` (allein, eigenes Fenster, `--pool-wirt 60`, `GRB_LICENSE_FILE` vorher gesetzt).
- Ende 18.12. 19:02 (`meta.json` „ende“). **Bestanden.**
- 96/96 Rückgaben 0 (`meta.json`, „rueckgaben“); `cuts.npz` und `bnc_fertig` in allen 96 Arm-/Instanzordnern.
- Abbruch des Wirts (`ergebnis.json`, „abbruch“):

  | Arm | paper | kein_cut | zeit | frueh |
  |---|--:|--:|--:|--:|
  | UB_A1 | 11 | 1 | 0 | – |
  | UB_A2 | 12 | 0 | 0 | – |
  | UB_A3 | 12 | 0 | 0 | – |
  | UB_C1 | 11 | 1 | 0 | – |
  | UB_C2 | 11 | 1 | 0 | – |
  | UB_C3 | 12 | 0 | 0 | – |
  | Lbb | 11 | 1 | 0 | – |
  | RLS | – | – | 1 | 11 |

  RLS endet an seinem Frühabbruch, auf sslp2_50_40_200 am Wirtslimit 7.200 s („zeit“).
- `cuts.npz` zusammen 48 MB, nicht committet (bleiben liegen). Korrekturen: keine.
- Geprüft und committet am 19.12. 13:15; Block 3 noch nicht gestartet.

## Block 3: Orakel mit Wirts-Nachlauf, nur Saat 1

- Überarbeiteter Block 3 gepullt (7b4afa05, `--nachlauf`); Korrektur 1 aus Block 1 ist im neuen Code erhalten.
- Beginn 19.12. 21:19 (allein, eigenes Fenster, `--pool 60`, `GRB_LICENSE_FILE` vorher gesetzt; vorher keine
  python.exe, 252 GB frei). Lauf `gesamtzeit/laeufe/20261219-211952_s200_orakel` (`<OR>`), Konsole
  `gesamtzeit/laeufe/konsole_s200_orakel.log`. Erste Paper-Stände nach weniger als 1 min mit Rückgabe 0 fertig.
