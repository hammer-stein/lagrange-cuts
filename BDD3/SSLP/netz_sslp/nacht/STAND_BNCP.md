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
