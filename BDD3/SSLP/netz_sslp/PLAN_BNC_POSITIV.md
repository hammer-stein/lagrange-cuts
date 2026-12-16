# Plan: λ-Kopf mit Positivteil an den B&C-Punkten (16.12.2026)

Folgepaket zu `PLAN_BNC_PUNKTE.md`. Stand: gebaut und auf dem Mac rauchgetestet, auf der WS08 nicht gerechnet.

## Anlass

Paket BNC, Block 1 (`nacht/20261216-121054_BNC`): U-B+RKM (soft-min über Kern ∪ R ∪ K ∪ M) fällt im Vorfilter durch
(Leitmaß spät −41,8 % gegen U-B). Ursache ist die Form des Ziels, nicht die Rechnung (Prüfung der WS08 und Auswertung
auf dem Mac, 16.12.):
- Selbst λ* (am Anker optimal) liegt an den Kippungen K in 40–48 % der Zustände unter dem Master (Cut dort nicht aktiv),
  an M2–M5 in 36 %, an R in 22 %; an y*, ŷ_next und M1 nur in 2–3 %.
- soft-min von λ* (τ 0,05, spät): Kern +0,73; + M1 +0,71; + R +0,25; + K1 −0,06; + K (5) −1,24; alle 14 −1,76.
- Ein Cut, der am Anker straff ist, kann an den ganzzahligen Nachbarn in den am stärksten fraktionalen Koordinaten nicht
  zugleich aktiv sein. Das Minimum bestraft etwas Unmögliches und zieht das Netz vom Anker weg.

Paket BNC, Block 2 (`gesamtzeit/laeufe/20261216-122100_bnc_O`, Auswertung auf dem Mac 16.12.) bestätigt, dass das
B&C-Problem der λ-Köpfe an den Cuts liegt, nicht nur an der Lücke beim Wechsel:
- B&C-Zeit bei gleicher Lücke (je Instanz log-log zwischen den 3 Ständen interpoliert, an den Lücken der gelösten Netz-2-
  Stände): U-B / Netz 2 im Median 2,45 (11/12 Punkte > 1, 7 Instanzen); Mischform / Netz 2 1,99 (12/16 > 1). Die nach dem
  Umschalten hinzukommenden Netz-2-Cuts heben den Nachteil der U-B-Cuts nicht auf.
- Gesamtzeit (SGM, Wirt + B&C, ungelöst = Wirt + 3.600 s) bei KP 0,25 %: Netz 2 348, U-B 366 (1,05, 7/12 schneller),
  Mischform 329 (0,943, 6/12), RLS veröffentlicht 745. Bei KP 0,5/1 % verlieren U-B und Mischform deutlich (U-B 636/918
  gegen 354/475). Keine feste Regel erreicht ≤ 0,90 × Netz 2.
- Die Diagnose mit festem Limit (BNC Block 3) wird das nur schärfen; sie ist zurückgestellt und wird nachgeholt.

## Ziel (Nutzer 16.12.: „Kern + Positivteil“)

Je Zustand: soft-min_τ über den Kern {ŷ, y*, ŷ_next} wie U-B, plus κ mal das Mittel des Positivteils über die gültigen
B&C-Punkte:

  z = soft-min_τ(h̃_Kern) + κ · mittel_{q ∈ R ∪ K ∪ M, gültig} min(max(h̃_q, 0), 1).

- Belohnt wird Anhebung an B&C-Punkten, wo der Cut aktiv werden kann; wo er dort nicht aktiv ist (h̃ < 0), kostet es
  nichts. Der Anker behält sein Gewicht.
- **κ = 1**, ohne Wahl: eine Einheit relativer Höhe an einem mittleren B&C-Punkt zählt so viel wie am Kern. Auf den
  Daten von Block 1 streut der Positivteil etwa 6-mal weniger als der Kern (0,2 gegen 1,3), der Anker bleibt also
  bestimmend. Spielraum: λ* erreicht im Positivteil 0,48 (spät 0,29), U-B 0,24 (spät 0,085).
- Alles andere wie U-B+RKM: τ je Faltung von U-B (F0 0,05, F1 0,2, F2 0,05), Ebene U, 6 Runden, 5 Epochen, Nachschärfen
  913, Punkte und Cache aus Paket BNC (keine neue Rechnung der Punkte).

Zelle `U-B05+RKMp` / `U-B20+RKMp` (Zusatz „p“ = Positivteil statt soft-min), Arm **U-B+RKMp**.

## Messung

- **Offline, Vorfilter wie BNC:** geht online, wenn das Leitmaß (spät) höchstens 10 % hinter U-B liegt. Neu im Bericht:
  der Positivteil an den B&C-Punkten je Arm.
- **Fällt der Vorfilter, endet das Paket nach Block 1** (O nur mit Bezugsarmen bringt nichts Neues).
- **O gen12, allein:** Netz 2, U-B, U-B+RKMp (36 Jobs, etwa 2 h). Netz 2 und U-B laufen wegen des
  Lastrauschens im selben Lauf neu mit. RLS, Lbb und die Mischform nicht erneut (Ergebnisse aus Paket BNC).
- **Dichte Stände** wie BNC: KP {0,05; 0,1; 0,15; 0,25; 0,35; 0,5} %, Paper-Regel, gemeinsames T_cap, Diagnose-Stände
  L0,75 und L1 mit festem Limit 1.800 s (etwa 1 h).
- **Regel wie BNC (vorab):** U-B+RKMp trägt, wenn ihre beste feste KP-Regel ≤ 0,90 × Netz 2 mit dessen bester liegt und
  ≥ 7/12 schneller ist (streng bei Zensur); Regelwahl im Nachhinein ausgewiesen. Diagnose: B&C-Zeit bei gleicher Lücke
  gegen U-B.

## Ablauf

Auf der WS08 sofort nach BNC Block 2 (BNC Block 3/4 zurückgestellt, Nutzerentscheid 16.12.). Etwa 30 min offline, dann (nur nach
Vorfilter) O etwa 2 h und dichte Stände etwa 1 h.
