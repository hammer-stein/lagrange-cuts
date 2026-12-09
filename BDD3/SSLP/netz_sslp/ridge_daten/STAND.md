# Stand Ridge-Daten (Schritt 1) auf der WS08

Auftrag: `netz_sslp/AUFTRAG_RIDGE_DATEN.md` (Paket 8ad47c8). Am 09.12.2026 vom Nutzer freigegeben, direkt nach Gesamtzeit Stufe 2 zu starten und ohne Rückfrage durchzulaufen; Ergebnisse committen, aber nicht pushen.

## Phase 0: Stand prüfen

- 09.12.2026 22:20: bestanden.
  - `git pull` ergab 3349923, darin ist 8ad47c8 enthalten.
  - `schaetzen` beginnt mit „9080 Zustände auf 12 Instanzen“.
  - Kein anderer python.exe läuft, Stufe 2 ist fertig. Frei sind 64 physische Kerne bei etwa 2 % Last und 238,5 GB Speicher.

## Phase 1: Rauchtest

- Beginn 09.12.2026 22:20: `alle --je 4 --teile 1 --parallel 12 --label rauch`.
- Ende 22:22: bestanden, keine Korrekturen.
  - „Lauf fertig“ erschien, alle 24 Jobs (12 Merkmale, 12 MILP) haben Rückgabe 0, 48 von 48 Zuständen.
  - Rekurs-LP gegen Q^LP: 0,0e+00. Master-Wiederaufbau: 1,2e-15.
  - h(λ*)/h*: Median 1,000 (0,996–1,000).
  - Projektion bestätigt 1,00 (c0 0,00 + Projektion 1,00 + Strecke 0,00).
  - Box berührt: 0,000.
- Den Rauchordner `20261209-222021_rauch` habe ich gelöscht.

## Phase 2: Lauf

- Start 09.12.2026 22:22:32, Ordner `netz_sslp/ridge_daten/20261209-222232`, Start-Process mit GRB_LICENSE_FILE aus der startenden Shell; Merkmal-Jobs sofort angelaufen.
- Ende 10.12.2026 00:39: Der Treiber ist fertig, `meta.json` meldet `fehler: []`. Der Lauf dauerte 2,3 h (8.193 s).
  - Alle 48 MILP-Teile sind da, 9.080 von 9.080 Zuständen.
- Korrekturen: keine. Fortsetzungen: keine.

## Phase 3: Rückgabe

- `ERGEBNIS.md` hat der Treiber geschrieben.
- Prüfungen:
  - Rekurs-LP: 2,3e-13. Master-Wiederaufbau: 1,5e-14.
  - h(λ*)/h*: Median 1,000.
  - Projektion bestätigt 1,00.
  - Box berührt 0,006.
- Labels über alle Runden:
  - σ(λ̂0, λ*) = 0,254, σ(λ_c, λ*) = 0,117, σ(λ_p, λ*) = 0,187.
  - G_c/G* hat Median 1,027, G_p/G* Median 0,992.
- Der Commit erfolgt nur lokal. Pushen erst nach Rückfrage beim Nutzer (Anweisung vom 09.12.).
