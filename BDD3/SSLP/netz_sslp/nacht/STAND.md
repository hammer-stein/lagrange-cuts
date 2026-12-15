# Nachtlauf WS08: Stand

Auftrag `netz_sslp/AUFTRAG_NACHT.md`, Plan `netz_sslp/NACHTLAUF_PLAN.md`, Paket 122a868.

## Block 0: Stand prüfen

- Beginn 2026-12-15 19:39, Ende 19:41.
- Keine Python-Prozesse liefen vorher.
- `cuts_ok`: `20261214-133813_s200_netz2` 12/12, `20261213-184607_freigabe_netz13` 12/12.
- `nlrb_daten/20261210-120044/gen1*/zustaende.npz`: 12; `nlrb_labels/20261210-190747`: vorhanden;
  `analyse_funktion/ystern/*.npz`: 12; `netz13/20261213-150129_netz13/modelle/szen_ohne_e3_F0.npz`: vorhanden.
- Ergebnis: bestanden, S1 für beide Quellen. Korrekturen: keine.

## Block S1: Gewinn des Switch und Labels

### S1a, gen12 (`gesamtzeit/laeufe/20261215-193928_s1_gen`)

- Beginn 19:39:28, Ende 19:49:57 (10,5 min), allein auf der WS08.
- 39 gerechnete Stände (plus übernommene der Quelle), Rückgaben 39/39 mit 0; „Lauf fertig“.
- B&C-Optimum gegen z*: größte relative Abweichung 5,2e-16 über 34 Stände (≤ 1e-6). `labels.json` vorhanden.
- **Gewinn des besten Standes:** SGM 280 s gegen KP 0,5 % 360 s, Verhältnis **0,777**. Ohne besseren Stand:
  gen109, gen112; gen110 bester Stand nicht unter T_ref (1,000). Größter Gewinn gen105 (0,315).
- **Beste feste Regel:** KP 0,35 % (SGM 342 s, 0,951, 12/12 gelöst). KP 1 % und 1,5 % 0,972, KP 0,25 % 0,989.
  Alle Lückenregeln 3,0–4,2× (nur 6–7/12 im Limit gelöst, ungelöst = 7.200 s).
- Prüfungen bestanden.

### S1b, |S| = 200 (`gesamtzeit/laeufe/20261215-195015_s1_s200`)

- Beginn 19:50:15, Ende 20:50:22 (60 min), allein auf der WS08, eigenes Fenster.
- 31 gerechnete Stände, Rückgaben 31/31 mit 0; Lauf fertig (`meta.json` mit Ende, `ERGEBNIS.md` geschrieben).
- B&C-Optimum gegen z*: größte relative Abweichung 6,1e-9 über 22 Stände (≤ 1e-6). `labels.json` vorhanden.
- **Gewinn des besten Standes:** SGM 1.844 s gegen KP 0,5 % 2.288 s, Verhältnis **0,806**. Ohne besseren Stand:
  sslp1_40_50 und sslp2_40_50 (kein Stand gelöst), sslp1_50_40 (1,000). Beste Stände meist bei Lücke 1,25–1,5 %;
  sslp2_30_70 (Bezug ungelöst, 7.200 s) wird bei L1,25 in 4.508 s gelöst (0,626).
- **Beste feste Regel:** KP 0,5 % selbst (1,000, 10/12), gleichauf Lücke ≤ 0,25 % (1,000); KP 0,35 % 1,001,
  KP 0,25 % 1,020. Alle anderen Regeln 1,04–1,55.
- Prüfungen bestanden. Ende Block S1 20:51, Korrekturen: keine.
