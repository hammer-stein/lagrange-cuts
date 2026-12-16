# Bericht Paket BNCP (WS08, 16.12.2026): λ-Kopf mit Positivteil an den B&C-Punkten

Auftrag `netz_sslp/AUFTRAG_BNCP.md`, Plan `netz_sslp/PLAN_BNC_POSITIV.md`, Verlauf `netz_sslp/nacht/STAND_BNCP.md`.
Nur Bericht, keine Bewertung über die vorab festgelegte Regel hinaus. Korrekturen: keine (`KORREKTUREN_BNCP.md`).

| Block | Lauf | Zeit | Ergebnis | Commit |
|---|---|---|---|---|
| 0 | Stand | vor 14:59 | bestanden | 3aeac1c |
| 1 | `nacht/20261216-145900_BNCP` | 14:59–15:07 | Vorfilter erfüllt (−1,5 %) | 95fc34b |
| 2 | `gesamtzeit/laeufe/20261216-150826_bncp_O` | 15:08–17:44 | 36/36 Rückgabe 0 | 93fc922 |
| 3 | `gesamtzeit/laeufe/20261216-174542_bncp_S` | 17:45–18:47 | 155/155 Rückgabe 0, z*-Abw. 8,0e-9 | c524dba |
| 4 | `REGEL_BNC.md` im O-Lauf, dieser Bericht | 18:50 | U-B+RKMp trägt nicht | dieser |

## 1. Vorfilter (Block 1)

Ziel U-B+RKMp = soft-min über den Kern {ŷ, y*, ŷ_next} + 1 · Mittel min(max(h̃, 0), 1) über die gültigen B&C-Punkte
(R, K = 5, M = 5; Punkte und Cache aus BNC übernommen, byte-gleich). τ je Faltung von U-B (0,05 / 0,2 / 0,05).
Bewertung 666 Zustände × 4 Köpfe × 14 Punkte; Mittel spät (Runde ≥ 4):

| Arm (spät) | h Anker | soft-min Kern | h R | h K | h M | Positivteil | G/G(λ*) | Leitmaß |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Netz 2 überwacht | −1,687 | −2,056 | −1,276 | −1,384 | −1,684 | 0,039 | 0,060 | −0,812 |
| U-B | −0,822 | −1,126 | −0,437 | −0,911 | −1,057 | 0,085 | 0,161 | −0,325 |
| U-B+RKMp | −0,798 | −1,097 | −0,533 | −0,927 | −1,069 | 0,084 | 0,130 | −0,330 |
| λ* | 0,998 | 0,707 | 0,108 | −0,274 | −0,269 | 0,292 | 1,000 | 0,999 |

- Leitmaß U-B+RKMp gegen U-B **−1,5 %** (1/3 Faltungen; Schwelle ≥ −10 %) → **erfüllt**. Gegen Netz 2 +59,3 %.
- Der Positivteil steigt durch das Training nicht: spät 0,084 gegen 0,085 bei U-B. h R sinkt (−0,533 gegen −0,437),
  Anker und Kern steigen leicht. Der Zusatzterm ändert den Kopf an den B&C-Punkten also kaum.

## 2. Regel (Block 4, vorab festgelegt)

Beste feste KP-Regel des Arms ≤ 0,90 × Netz 2 mit dessen bester und ≥ 7/12 Instanzen schneller. Zensierte Stände als
Intervall [Wirt + Limit, Kappe 7200 s]; „streng“ = Arm oben, Netz 2 unten; „günstig“ = Arm unten, Netz 2 oben.
Netz 2 beste Regel: unten KP 0,35 % (413 s), oben KP 0,25 % (536 s).

| Arm | streng: Regel | / Netz 2 | schneller | günstig: Regel | / Netz 2 | schneller | Ergebnis |
|---|---|--:|--:|---|--:|--:|---|
| U-B (Bezug) | KP 0,25 % | 0,907 | 8/12 | KP 0,15 % | 0,654 | 6/12 | trägt nicht |
| **U-B+RKMp** | KP 0,25 % | 0,977 | 7/12 | KP 0,15 % | 0,666 | 5/12 | **trägt nicht** |

- Die Regelwahl je Arm geschieht im Nachhinein auf denselben 12 Instanzen (Auswahl aus 6 KP-Regeln). Auch mit dieser
  günstigen Auswahl scheitert U-B+RKMp: streng am Verhältnis (0,977 > 0,90), günstig an der Anzahl (5/12 < 7/12).
- U-B+RKMp liegt in beiden Lesarten hinter U-B (0,977 gegen 0,907; 0,666 gegen 0,654).

Feste Regeln je Arm (SGM in s, unten / oben; in Klammern zensiert / fehlend):

| Arm | KP 0,05 % | KP 0,1 % | KP 0,15 % | KP 0,25 % | KP 0,35 % | KP 0,5 % | Paper |
|---|--:|--:|--:|--:|--:|--:|--:|
| Netz 2 | 449 / 1168 (4/0) | 490 / 1076 (2/2) | 478 / 1049 (2/2) | 422 / 536 (0/2) | 413 / 682 (0/3) | 444 / 733 (0/3) | 521 / 1699 (5/0) |
| U-B | 418 / 919 (3/0) | 385 / 856 (3/0) | 351 / 598 (2/0) | 375 | 454 | 853 / 1140 (1/3) | 483 / 1318 (4/0) |
| U-B+RKMp | 457 / 977 (3/0) | 397 / 877 (3/0) | 357 / 640 (2/0) | 404 | 816 (0/1) | 1231 / 1644 (1/3) | 504 / 1702 (5/0) |

**Paper-Regel (C&L) je Arm, beschreibend:** Netz 2 521–1699 s, U-B 483–1318 s, U-B+RKMp 504–1702 s. Bei allen drei
Armen ist die Paper-Regel deutlich langsamer als die beste KP-Regel (4–5 zensierte Instanzen je Arm).

## 3. Diagnose: B&C-Zeit bei gleicher Lücke (festes Limit 1800 s)

| Stand | Arm | gelöst | SGM Wirt (s) | SGM B&C (s) | Median B&C / U-B | Median B&C / Netz 2 |
|---|---|--:|--:|--:|--:|--:|
| L0,75 | Netz 2 | 11/12 | 448 | 21 | 0,35 (11) | 1,00 (11) |
| L0,75 | U-B | 12/12 | 250 | 50 | 1,00 (12) | 2,90 (11) |
| L0,75 | U-B+RKMp | 12/12 | 267 | 49 | 0,92 (12) | 2,12 (11) |
| L1 | Netz 2 | 11/12 | 305 | 36 | 0,32 (10) | 1,00 (11) |
| L1 | U-B | 11/12 | 185 | ≥ 103 | 1,00 (11) | 3,22 (10) |
| L1 | U-B+RKMp | 12/12 | 200 | 113 | 1,33 (11) | 3,52 (11) |

- Der Abstand im B&C bei gleicher Lücke bleibt: U-B+RKMp braucht im Median 2,1× (L0,75) bzw. 3,5× (L1) so lange
  wie Netz 2, ähnlich wie U-B (2,9× / 3,2×). Gegen U-B uneinheitlich: 0,92 bei L0,75, 1,33 bei L1.
- Den Vorteil im Wirt behält U-B+RKMp (267 / 200 s gegen 448 / 305 s bei Netz 2), wie U-B.
- Eine Annäherung der B&C-Zeit bei gleicher Lücke an Netz 2 durch den Positivteil zeigt sich hier nicht. Dazu passt Block 1: der Positivteil selbst ist durch das Training nicht
  gestiegen.

## 4. Vergleich U-B und Netz 2 mit dem BNC-O-Lauf (Lastrauschen)

Gleiche Köpfe, gleicher Befehl, aber BNC-O mit 4 Armen und `--pool-wirt 60`, BNCP-O mit 3 Armen und `--pool-wirt 36`.
SGM (s), Wirt / Wirt + B&C (B&C-Limit 3600 s; ≥ = nicht alle gelöst):

| Arm | Stand | BNCP-O | BNC-O | Wirt BNCP / BNC |
|---|--:|--:|--:|--:|
| Netz 2 | 0,25 | 299 / 339 | 319 / 347 | 0,94 |
| Netz 2 | 0,5 | 230 / 357 | 246 / 352 | 0,93 |
| Netz 2 | 1,0 | 150 / ≥ 494 (11/12) | 160 / ≥ 473 (10/12) | 0,94 |
| U-B | 0,25 | 239 / ≥ 356 (11/12) | 255 / ≥ 364 (11/12) | 0,94 |
| U-B | 0,5 | 139 / ≥ 641 (9/12) | 149 / ≥ 634 (9/12) | 0,93 |
| U-B | 1,0 | 91 / ≥ 900 (7/12) | 98 / ≥ 915 (7/12) | 0,93 |

- Die Wirtszeiten liegen in BNCP um 6–7 % niedriger, gleichmäßig über Arme und Stände. Das passt zur geringeren Last
  (36 statt 60 Prozesse). Die Gesamtzeiten mit B&C weichen um höchstens 5 % ab, die Anzahl gelöster Stände ist bis
  auf eine Instanz gleich.
- Die Vergleiche innerhalb eines O-Laufs bleiben damit belastbar. Absolute Zeiten zwischen BNC und BNCP sollten nur
  mit dieser Verschiebung von etwa 6 % verglichen werden.

## 5. Zusammenfassung

- U-B+RKMp besteht den Vorfilter knapp (−1,5 % gegen U-B), **trägt aber nach der Regel nicht** (streng 0,977 × Netz 2,
  7/12; günstig 0,666, 5/12). Es ist in beiden Lesarten nicht besser als U-B.
- Der Positivteil ändert die Höhen an den B&C-Punkten kaum (0,084 gegen 0,085) und verkürzt die B&C-Zeit bei
  gleicher Lücke nicht (2–3,5× Netz 2 wie U-B).
- BNC Block 3/4 bleiben zurückgestellt; die `cuts.npz` der O-Läufe von BNC und BNCP sind nicht gelöscht.
