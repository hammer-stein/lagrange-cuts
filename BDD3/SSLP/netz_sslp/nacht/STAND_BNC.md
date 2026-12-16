# Paket BNC WS08: Stand

Auftrag `netz_sslp/AUFTRAG_BNC.md` (Paket bd2bc8a, gepullt 16.12. 12:10). Korrekturen in `KORREKTUREN_BNC.md`.

## Block 0: Stand (12:12)

- Kein python.exe läuft.
- T-Lauf `nacht/20261216-005905_T` vollständig: meta, entscheid, runden.jsonl, zeitprobe, punkte.npz, sk.npy, q1.npz,
  `cache` 12 Dateien, `modelle/U-B05_szen_F0`, `U-B20_szen_F1`, `U-B05_szen_F2`, `online/U-B_F0..F2`. Datenordner
  `netz13/20261213-150129_netz13` mit `daten.npz`.
- `cuts.npz` Lbb im alten O-Lauf `20261216-030156_nacht_O/lg`: 12/12 lesbar.
- torch 2.8.0+cpu. Neue Werkzeuge kompilieren.
- **Bestanden.**

## Block 1: Offline U-B+RKM (`netz_sslp/nacht/20261216-121054_BNC`)

- `vorbereiten` 12:10: aus `20261216-005905_T`, U-B je Faltung {0: U-B05, 1: U-B20, 2: U-B05} (wie verlangt), Nachschärfen 913.
- `punkte` 12:11 (18 s): 231 Master-MIPs (alle Status 2, im Mittel 5 Lösungen, min. 5), 57715 Rekurs-MILPs, 14126 neue
  Cache-Zeilen. Gültig: R 0,623; K1–K5 0,801 / 0,823 / 0,786 / 0,877 / 0,898; M1–M5 0,499 / 0,632 / 0,778 / 0,868 / 0,897.
  Prüfungen (kein Abbruch θ̂ > Q, jedes MIP ≥ 1 Lösung, jeder Punkttyp > 0): **bestanden**.
- `runden` ab 12:12, eigenes Fenster (56 Prozesse, 16 Threads).
- `runden` fertig 12:19 (6 Runden × 3 Trainings, Runden 1–5 je 2739 MILPs, Nachschärfen 913). `bewerten` 666 Zustände ×
  4 Arme × 14 Punkte (42 s), `bericht` → `ERGEBNIS.md`, `vorfilter.json`, `online/befehl.txt`.

| Arm (spät) | h Anker | soft-min Kern | h R | h K | h M | G/G(λ*) | Leitmaß |
|---|--:|--:|--:|--:|--:|--:|--:|
| Netz 2 überwacht | −1,687 | −2,056 | −1,276 | −1,384 | −1,684 | 0,060 | −0,812 |
| U-B | −0,822 | −1,126 | −0,437 | −0,911 | −1,057 | 0,161 | −0,325 |
| U-B+RKM | −1,036 | −1,365 | −0,556 | −0,966 | −1,130 | 0,106 | −0,461 |
| λ* | 0,998 | 0,707 | 0,108 | −0,274 | −0,269 | 1,000 | 0,999 |

- **Vorfilter:** U-B+RKM gegen U-B −0,461 gegen −0,325 = **−41,8 %** (0/3 Faltungen; Schwelle ≥ −10 %) → **nicht erfüllt,
  U-B+RKM geht nicht online**. Gegen Netz 2 überwacht +43,2 % (3/3). Auch an den eigenen Trainingspunkten R, K, M liegt
  U-B+RKM unter U-B.
- O mit 4 Armen: Netz 2, U-B, Mischform U-B → Netz 2 (`U-B-N2`), RLS veröffentlicht (`cl`). Korrekturen Block 1: keine.
- **Prüfung auf Nachfrage** (`20261216-121054_BNC/pruefung/PRUEFUNG.md`): kein Fehler in Lauf oder Bewertung (U-B
  reproduziert T-Lauf +60,0 %, Q0 gegen Cache 20.559 Treffer ohne Unterschreitung). Ursache ist das Ziel: bei 14 Punkten
  liegt das Minimum spät in 64 % (U-B+RKM) an der Klemme −3, der Anker verliert im soft-min sein Gewicht; Ankerhöhe
  spät fällt in allen Faltungen.

## Block 2: O online gen12 (`gesamtzeit/laeufe/20261216-122100_bnc_O`)

- Befehl aus `online/befehl.txt` (Arme Netz 2, U-B, U-B-N2 mit Umschaltung bei LB-Anstieg je Phase < 1 %, `cl`),
  4 × 12 = 48 Jobs, `--pool-wirt 60`. Beginn 12:21:00, allein, eigenes Fenster.
- Ende 14:53:05 (2 h 32 min). Prüfungen: Rückgaben 48/48 = 0; `cuts.npz` und `bnc_fertig` in allen 48 Arm-/Instanzordnern;
  Mischform: `umgeschaltet` je Instanz vorhanden, keine `null`. **Bestanden.** Korrekturen Block 2: keine.
- Umschaltung U-B → Netz 2: 10× Phase 3, 2× Phase 4 (gen110, gen112); Wirtsuhr 75–138 s (Median 93 s); ΔLB der Phase
  0,43–0,88 %.
- Beschreibend (B&C je Stand, Limit 3.600 s; SGM Shift 10 s; „≥“ = Limit als Zeit eingesetzt; keine Regelauswertung):

| Arm | Stand | gelöst | SGM Wirt (s) | SGM Wirt + B&C (s) |
|---|--:|--:|--:|--:|
| RLS (`cl`) | Ende | 12/12 | 732 | 744 |
| Netz 2 | 0,25 | 12/12 | 319 | 347 |
| Netz 2 | 0,5 | 12/12 | 246 | 352 |
| Netz 2 | 1,0 | 10/12 | 160 | ≥ 473 |
| U-B | 0,25 | 11/12 | 255 | ≥ 364 |
| U-B | 0,5 | 9/12 | 149 | ≥ 634 |
| U-B | 1,0 | 7/12 | 98 | ≥ 915 |
| Mischform | 0,25 | 12/12 | 294 | 327 |
| Mischform | 0,5 | 10/12 | 149 | ≥ 476 |
| Mischform | 1,0 | 6/12 | 98 | ≥ 915 |

- Stände 0,5/1,0 der Mischform fallen meist mit dem Umschaltpunkt zusammen (Wirtszeit dort gleich U-B); Stand 0,25 erreicht
  die Mischform auf 10/12 Instanzen später als U-B.
- `cuts.npz` bleiben (Block 3). **Block 3 auf Anweisung des Nutzers vorerst nicht gestartet** (Nutzer wertet Block 2 aus
  und entscheidet, ob Block 3 nötig ist).

## Block 3/4 zurückgestellt, weiter mit BNCP

Nutzerentscheid 16.12. nach Auswertung von Block 2 (`PLAN_BNC_POSITIV.md`, „Anlass“). Die `cuts.npz` des O-Laufs bleiben
stehen; Block 3 wird später nachgeholt. Stand des Folgepakets in `STAND_BNCP.md`.
