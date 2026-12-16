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
