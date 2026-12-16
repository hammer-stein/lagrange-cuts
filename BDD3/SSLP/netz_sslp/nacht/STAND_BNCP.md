# Paket BNCP WS08: Stand

Auftrag `netz_sslp/AUFTRAG_BNCP.md` (Paket b29ab64, gepullt 16.12.). Korrekturen in `KORREKTUREN_BNCP.md`.

## Block 0: Stand

- BNC Block 2 abgeschlossen und gepusht (7af09f0); kein python.exe läuft.
- BNC-Lauf `nacht/20261216-121054_BNC`: `punkte_bnc.npz`, `punkte_bnc.json`, `cache` 12 Dateien.
- T-Lauf `nacht/20261216-005905_T` vollständig (meta, entscheid, runden.jsonl, zeitprobe, punkte.npz, sk.npy, q1.npz,
  cache 12, U-B-Modelle F0/F1/F2, online U-B_F0..F2); `netz13/20261213-150129_netz13/daten.npz` vorhanden.
- `cuts.npz` im BNC-O-Lauf: 48 (bleiben stehen).
- torch 2.8.0+cpu; Zelle `U-B05+RKMp` → Punkte RKM, Positivteil, `KAPPA_P` 1,0; `vorbereiten --variante RKMp
  --punkte-von` vorhanden; Werkzeuge kompilieren.
- **Bestanden.**

## Block 1: Offline U-B+RKMp (`netz_sslp/nacht/20261216-145900_BNCP`)

- `vorbereiten` 14:59 (`--variante RKMp --punkte-von …_BNC`): U-B je Faltung {0: U-B05, 1: U-B20, 2: U-B05} (wie verlangt),
  `"punkte": "RKMp"`, `punkte_bnc.npz` (byte-gleich mit BNC) und Cache 12 Dateien. Kein `punkte`-Schritt.
- `runden` 14:59–15:06 im eigenen Fenster (6 Runden × 3 Trainings, Runden 1–5 je 2739 MILPs, Nachschärfen 913), ohne
  Fehler. Prüfziel (Kern-soft-min + Positivteil) je Faltung: F0 −2,53 → 0,39 → 0,65; F1 −1,41 → 0,51 → 0,61;
  F2 −1,62 → 0,65 → 0,67 (Runde 1 Start → Runde 1 Ende → Runde 6 Ende).
- `bewerten` 666 Zustände × 4 Arme × 14 Punkte (41 s), `bericht` → `ERGEBNIS.md`, `vorfilter.json`, `online/`.

| Arm (spät) | h Anker | soft-min Kern | h R | h K | h M | Positivteil | G/G(λ*) | Leitmaß |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Netz 2 überwacht | −1,687 | −2,056 | −1,276 | −1,384 | −1,684 | 0,039 | 0,060 | −0,812 |
| U-B | −0,822 | −1,126 | −0,437 | −0,911 | −1,057 | 0,085 | 0,161 | −0,325 |
| U-B+RKMp | −0,798 | −1,097 | −0,533 | −0,927 | −1,069 | 0,084 | 0,130 | −0,330 |
| λ* | 0,998 | 0,707 | 0,108 | −0,274 | −0,269 | 0,292 | 1,000 | 0,999 |

- **Vorfilter:** U-B+RKMp gegen U-B −0,330 gegen −0,325 = **−1,5 %** (1/3 Faltungen; Schwelle ≥ −10 %) → **erfüllt,
  U-B+RKMp geht online**. Gegen Netz 2 überwacht +59,3 % (3/3). Positivteil spät gleich U-B (0,084 gegen 0,085).
- O mit 3 Armen: Netz 2, U-B, U-B+RKMp, `--pool-wirt 36`. Korrekturen Block 1: keine.

## Block 2: O online gen12 (`gesamtzeit/laeufe/20261216-150826_bncp_O`)

- Befehl aus `online/befehl.txt` (Netz 2, U-B, U-B+RKMp), 3 × 12 = 36 Jobs, `--pool-wirt 36`. Beginn 15:08:26, allein,
  eigenes Fenster.
- Ende 17:44:51. **Prüfungen bestanden:** 36/36 Rückgaben 0; `cuts.npz` und `bnc_fertig` in allen 36 Arm-/Instanzordnern.
  Keine Datei > 90 MB. Korrekturen Block 2: keine.
- Beschreibend (SGM mit Shift 10 s, Wirt + B&C, B&C-Limit 3600 s; „≥“ = nicht alle Stände in 3600 s gelöst, Regelwertung
  erst in Block 4):

| Arm | Stand | B&C gelöst | SGM Wirt (s) | SGM Wirt + B&C (s) | BNC-O (zum Vergleich) |
|---|--:|--:|--:|--:|--:|
| Netz 2 | 0,25 | 12/12 | 299 | 339 | 347 |
| Netz 2 | 0,5 | 12/12 | 230 | 357 | 352 |
| Netz 2 | 1,0 | 11/12 | 150 | ≥ 494 | ≥ 473 (10/12) |
| U-B | 0,25 | 11/12 | 239 | ≥ 356 | ≥ 364 (11/12) |
| U-B | 0,5 | 9/12 | 139 | ≥ 641 | ≥ 634 (9/12) |
| U-B | 1,0 | 7/12 | 91 | ≥ 900 | ≥ 915 (7/12) |
| U-B+RKMp | 0,25 | 11/12 | 228 | ≥ 383 | – |
| U-B+RKMp | 0,5 | 7/12 | 120 | ≥ 885 | – |
| U-B+RKMp | 1,0 | 7/12 | 88 | ≥ 870 | – |

- U-B und Netz 2 reproduzieren das BNC-O auf wenige Prozent (Lastrauschen). U-B+RKMp ist im Wirt etwas schneller als U-B,
  der B&C-Teil bleibt aber bei gleicher Lücke so langsam wie bei U-B (Stand 0,5 sogar 7/12 gegen 9/12).

## Block 3: Dichte Stände (`gesamtzeit/laeufe/20261216-174542_bncp_S`)

- Beginn 17:45:42, allein, eigenes Fenster (Python-PID 37708). Arme: Netz 2, U-B, U-B+RKMp.
- Ende 18:47:05 (61 min). **Prüfungen bestanden:** 155/155 Rückgaben 0; `ERGEBNIS.md` geschrieben; B&C-Optimum gegen z*
  größte relative Abweichung 8,0e-9 über 152 Stände (Schwelle 1e-6). Korrekturen Block 3: keine.
- Beschreibend (SGM, Bezug KP 0,5 % je Arm; Regelwertung in Block 4):

| Arm | KP 0,25 % | KP 0,35 % | KP 0,5 % | Paper | bester Stand je Instanz |
|---|--:|--:|--:|--:|--:|
| Netz 2 | 339 (12/12) | 332 (12/12) | 357 (12/12) | 1699 (7/12) | 295 |
| U-B | 375 (11/12) | 454 (11/12) | 757 (9/12) | 1318 (8/12) | 234 |
| U-B+RKMp | 404 (11/12) | 816 (9/12) | 1164 (7/12) | 1702 (7/12) | 252 |

## Block 4: Regel und Bericht

- `regel` 18:50 → `gesamtzeit/laeufe/20261216-150826_bncp_O/REGEL_BNC.md`, `regel_bnc.json`. Netz 2 beste Regel unten
  KP 0,35 % (413 s), oben KP 0,25 % (536 s). **U-B+RKMp trägt nicht:** streng KP 0,25 % 0,977 × Netz 2, 7/12; günstig
  KP 0,15 % 0,666, 5/12 (U-B: 0,907, 8/12 / 0,654, 6/12). Diagnose Median B&C / Netz 2: L0,75 2,12, L1 3,52.
- Bericht `netz_sslp/nacht/BERICHT_BNCP.md`. Korrekturen Block 4: keine. Paket BNCP abgeschlossen.
