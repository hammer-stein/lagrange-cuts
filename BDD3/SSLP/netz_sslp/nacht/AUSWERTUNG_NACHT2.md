# Nachtlauf 2: Auswertung auf dem Mac (17.12.2026)

Quellen: `nacht/BERICHT_NACHT2.md` (WS08), `gesamtzeit/laeufe/20261217-000211_nacht2_O/ERGEBNIS_NACHT2.md`, Rohdaten
(`bnc.jsonl`, `staende.json` je Arm und Instanz), dichte Stände `20261217-022203_nacht2_S`. Regeln vorab:
`netz_sslp/PLAN_NACHT2.md`.

## 1. Lauf

- Sauber: 144/144 und 388/388 Rückgaben 0, z* über alle Arme auf 3,3e-8 einig, keine zensierte Zeit, kein Rückfall,
  keine Korrektur, alle 12 Arme. Dauer etwa 4 h statt 7–8,5 h.
- Mischformen haben in allen 48 Fällen übergeben. Der Paper-Stand lag immer mindestens 4 Netz-2-Phasen nach der
  Übergabe.

## 2. Ergebnis (Hauptvergleich, Paper-Regel, bindend)

| Gruppe | Arme | SGM (s) | / bester |
|---|---|--:|--:|
| Kandidaten | Misch U-B → N2 1 % (bester), U-B, Misch 2 %, Misch 0,5 % | 560–585 | 1,00–1,04 |
| ausgeschlossen (Holm p ≤ 0,032) | SU-A, Misch SU-A → N2, Netz 2 alt, Kern-Ridge, Netz 2 ohne Attention, Netz 2 neu | 644–682 | 1,15–1,21 |
| Bezüge | Lbb (Paper-Regel) 645, RLS 801 | | |

1. **Es entscheidet der λ-Kopf U-B, nicht das Netz danach.** Alle vier Kandidaten beginnen mit U-B. Ob danach U-B
   weiterläuft oder Netz 2 übernimmt, ändert fast nichts (U-B / Misch 1 % = 1,006, 6/12). Die Arme ohne U-B-Start
   liegen 15–21 % dahinter.
2. **Misch 1 % und Misch 2 % sind praktisch derselbe Arm.** U-B springt in den ersten Phasen um mehr als 2 % je Phase;
   Misch 2 % übergibt immer in Phase 3, Misch 1 % in 8/12 ebenfalls (sonst Phase 4); die Zeiten liegen in 9/12 innerhalb
   von 1 %.
3. **Gegen RLS** ist jeder NLrb-Arm signifikant schneller (bester Arm 0,703, 11/12, p 0,001). **Gegen Lbb mit
   derselben Regel** ist der Vorsprung nicht gesichert: bester Arm 0,871 (9/12, p 0,052), U-B 0,876 (p 0,204). Die
   überwachten Netze (Netz 2 neu/alt, ohne Attention, Kern-Ridge) liegen mit 1,01–1,06 gleichauf mit Lbb. Auf den
   Instanzen mit 20 Servern und 100 Kunden (gen201–203) ist Lbb sogar am schnellsten (SGM 469 s gegen 518–552 s).
4. **Die Paper-Regel kostet die NLrb-Arme ihren Wurzelvorsprung.** Sie feuert spät (Phase 10–12, Lücke meist < 1 %);
   das B&C danach dauert im Median nur 2–7 s. Am KP-Stand 0,25 % (Phase 6–7) sind dieselben Arme 30–40 % schneller
   (U-B 340 statt 564 s). Lbb gewinnt durch die Paper-Regel dagegen (645 statt 796 s wie veröffentlicht).

## 3. Nebenvergleich (KP 0,25 %)

- Bester Arm U-B (340 s), Misch 1 % gleichauf (342 s, 1,008). Ausgeschlossen nur SU-A. Alle NLrb-Arme gegen Lbb wie
  veröffentlicht und RLS 0,43–0,61, je 11–12/12.
- **Schwanz:** Am KP-Stand hat U-B den längsten Einzelfall (gen201: 1.321 s, davon B&C 977 s); Misch 1 % bleibt dort
  bei 702 s (größtes B&C 307 s). Am Paper-Stand gibt es diesen Schwanz nicht (U-B größter Fall 817 s, Misch 796 s).
  Das passt zur Diagnose bei gleicher Lücke: B&C nach U-B bei L1 6,3 × Netz 2 (213 gegen 34 s), Misch 1 % 1,4 ×.

## 4. Training

- **Überwachte Netze:** Das Prüfmaß fällt nur um 9–10 % (0,122 → 0,110) und ist bei Epoche 8–14 am besten; danach
  steigt es deutlich (Überanpassung). Mehr Epochen sind also nicht der Hebel. Online: Netz 2 neu gegen alt 1,043
  (6/12, p 0,42), mit gegen ohne Attention 0,996 (p 0,85). Weder das neue Training noch die Attention zeigen eine
  Wirkung; Kern-Ridge ist gleichauf. Die Familie „λ* nachahmen“ ist mit 12 Lerninstanzen ausgereizt.
- **U-B:** Das Rundenmittel von Durchgang 1 schwankt stark (−0,29 … −0,19), Durchgang 2 steigt stetig (−0,11 →
  0,11). Auf den frischen Instanzen erreicht U-B die Stände mit kleiner Lücke (am Paper-Stand in 4/12 unter 0,02 %)
  und mit kleinem B&C. Auf gen12 war das B&C von U-B am KP-Stand noch 344–390 s im Mittel. Ob das am neuen Training
  oder an den Instanzen liegt, trennt dieser Lauf nicht (alter U-B-Kopf lief nicht mit).

## 5. Fehler in der Auswertung der dichten Stände (nur beschreibend, Hauptergebnis unberührt)

- `switch_staende` lässt Stände mit Lücke > 2 % weg (`MAX_LUECKE`), auch wenn O sie schon gerechnet hat. Betroffen
  sind 0,25/0,35/0,5 bei den Netz-2-artigen Armen auf gen207, gen209, gen212. Dort steht im Bericht „fehlt“, gewertet
  bis 7.200 s; die Spalte „beste Regel oben“ ist darum zu hoch (Netz 2 neu bei 0,25: 577 s statt 454 s aus O).
- Kopf und Spalten von `ERGEBNIS.md` der dichten Stände nennen T_ref „KP 0,5 %“; gerechnet wurde mit dem Paper-Stand.

## 6. Folgerung

- Nach dem Hauptvergleich ist die NLrb-Gruppe mit U-B-Start vorn; nach dem Leitprinzip (Einfachheit) ist **U-B allein**
  der natürliche Kandidat: gleich schnell wie die Mischform (1,006), bester Arm im Nebenvergleich, ein Modell statt
  zwei. Für die Mischform spricht nur der kleinere B&C-Schwanz bei früher Regel (KP 0,25 %).
- Der Vorsprung gegen Lbb unter der Paper-Regel ist auf 12 Instanzen nicht gesichert (p 0,052). Für eine belastbare
  Aussage gegen Lbb braucht es mehr Instanzen oder eine Regel, die den Wurzelvorsprung nicht verschenkt.

## 7. Entscheidung des Nutzers (17.12.)

**U-B allein** ist ab jetzt der λ-Vorschlag von NLrb. Die Mischformen (U-B → Netz 2) und die überwachten Netze (Netz 2,
Kern-Ridge) laufen nur noch als Bezug, wenn ein Vergleich sie braucht.

## 8. Entscheidung des Nutzers zu den Wechselregeln (17.12.)

Für alle künftigen Vergleiche gelten fest zwei Wechselmethoden:
1. **Hauptmethode: Paper-Regel** (C&L). Etabliert; ein Vergleich auf derselben Regel wie im Paper wirft keine Fragen auf.
2. **Orakel-Wechsel:** je Instanz der Stand mit der kleinsten Gesamtzeit im Nachhinein; Kandidaten sind **alle
   Phasenenden**, für alle Verfahren gleich (Nutzer 17.12.). Er zeigt den Unterschied bei
   optimalem Wechsel. Daraus folgt die Forschungsfrage, eine Regel zu finden, die nahe an diesem Optimum liegt (offen,
   ob wir sie selbst beantworten).

Feste KP-Schwellen (KP* 0,25 %, KP 0,5 %) sind verworfen: Sie könnten als auf bestimmte Verfahren oder Instanzen
abgestimmt gelten. Abschnitt 3 und die KP-Spalten oben bleiben als Protokoll dieses Laufs stehen.

Orakel-Wechsel in diesem Lauf (bester Stand je Instanz aus KP-Gitter 0,1–0,5 %, Paper-Stand und Mischform-Regeln, ohne
L-Stände): U-B 298 s, Misch 0,5 % 300, Misch 1 % 306, Misch 2 % 310, SU-A 373, Misch SU-A 392, Kern-Ridge 412, Netz 2 neu
418, Netz 2 alt 418, ohne Attention 437 (Paper-Regel: 561–683 s). Für RLS und Lbb gibt es noch kein Orakel, weil B&C
nur am Paper-Stand (und bei Lbb am Ende) gerechnet wurde.
