# Konzept: Lauf |S| = 200 mit U-B (A und C), RLS und Lbb (Entwurf 18.12.2026)

Wunsch des Nutzers aus dem Nebenchat „T3 Training-Geschwindigkeit“. Dieses Konzept ist nur ein Entwurf: Es startet
nichts und ist nicht gepusht. Offene Entscheide des Nutzers stehen in Abschnitt 7.

## 1. Arme

| Arm | Modell | Netzart |
|---|---|---|
| UB_A (mit Attention) | `netz_sslp/nacht/20261217-182012_BF/online/UB_A1–3.npz` | szen |
| UB_C (ohne Attention, gewählte Bauform) | `…/online/UB_C1–3.npz` | szen0 |
| RLS (veröffentlicht, eigener Frühabbruch) | – | – |
| Lbb | – | – |

- Es gibt kein neues Training. Die Modelle sind auf |S| = 50 trainiert (gen101–112).
- Netz 2 als Brücke zum Lauf vom 14.12. ist nicht vorgesehen und wäre eine Frage an den Nutzer (Abschnitt 7).

## 2. Instanzen: dieselben 12 wie am 14.12.

Vorschlag: `sslp{1,2,3}_{20_100,30_70,40_50,50_40}_200`, wie in `gesamtzeit/laeufe/20261214-133813_s200_netz2`.

Gründe:
- **Brücke.** Netz 2 und Lbb (14.12.) sowie RLS (7.12., `20261207-205547_gesamtzeit`) liegen auf genau diesen
  Instanzen vor. Ihre Verläufe lassen sich nach der Paper-Regel nachrechnen (Abschnitt 3).
- **Keine Auswahl auf diesen Instanzen.** U-B, die Bauform und alle Entscheide stammen aus gen101–112 und gen201–212
  (|S| = 50). Die |S|=200-Instanzen haben nie eine Entscheidung über U-B beeinflusst. Für U-B sind sie also so frisch
  wie neue Instanzen.
- **z\* liegt vor** (`z_stern`). Bei frischen |S|=200-Instanzen müsste z\* erst berechnet werden. Das ist bei |S| = 200
  teuer und ohne Nutzen für die Frage.
- **Nachteil:** Es sind nur 12 Instanzen. Bei |S| = 50 wurde der Vorsprung gegen Lbb (≈ 11 %) erst mit 24 Instanzen
  signifikant. Bei |S| = 200 lässt sich ein Effekt dieser Größe mit 12 Instanzen womöglich nicht absichern. Mehr Saaten
  helfen dabei nicht, nur mehr Instanzen.

## 3. Was die alten |S|=200-Läufe unter der Paper-Regel zeigen (Mac, nachgerechnet)

Für die alten Verläufe habe ich den Stand bestimmt, an dem die Paper-Regel abbricht (Wirtszeit in s, Phase).

| Instanz | Netz 2 (14.12.) | Lbb (14.12.) | Lbb (7.12.) | RLS (7.12.) |
|---|--:|--:|--:|--:|
| sslp1_20_100 | 1319 (P10) | 1337 (P12) | 1174 | 2184 |
| sslp1_30_70 | 2065 (P11) | 2924 (P14) | 2310 | **3600** |
| sslp1_40_50 | 2233 (P10) | 2478 (P13) | 1978 | **3600** |
| sslp1_50_40 | 2471 (P11) | 2548 (P13) | 1999 | **3611** |
| sslp2_20_100 | 1540 (P10) | 1337 (P11) | 1183 | 2146 |
| sslp2_30_70 | 3352 (P12) | 3315 (P14) | 2640 | **3600** |
| sslp2_40_50 | 2462 (P11) | 2720 (P13) | 2176 | **3600** |
| sslp2_50_40 | 2901 (P11) | **3601** | 3238 | **3600** |
| sslp3_20_100 | 1988 (P11) | 1740 (P12) | 1463 | 2481 |
| sslp3_30_70 | 2393 (P11) | 2128 (P13) | 1723 | **3600** |
| sslp3_40_50 | 2282 (P10) | **3600** | 2951 | **3600** |
| sslp3_50_40 | 1544 (P9) | 1974 (P10) | 1620 | 3218 |

Fett: Hier hat das Wirtslimit von 3.600 s gegriffen, bevor die Abbruchregel kam.

**Wichtigster Punkt für den Lauf: Mit dem Wirtslimit 3.600 s erreicht RLS seinen eigenen Frühabbruch auf 9 von 12
Instanzen nicht.**
- Das war schon am 7.12. so, bei nur 12 Prozessen auf der WS08. Bei 60 gleichzeitigen Prozessen wird es eher mehr
  (Lbb lief am 14.12. bei Pool 48 etwa 1,2–1,3-mal so lang wie am 7.12.).
- Auch Lbb stieß am 14.12. zweimal an das Limit.
- Mit 3.600 s wäre der Vergleich also zum Teil ein Vergleich am Zeitlimit statt an der Paper-Regel.

**Vorschlag:** Wirtslimit 7.200 s für alle Arme; das B&C-Limit bleibt bei 3.600 s. Ein Job dauert damit höchstens 3 h.
Für die Arme gilt die Regel weiter gleich.

## 4. U-B bei |S| = 200

- **C (szen0):** Jedes Szenario wird für sich bewertet, die Eingaben haben dieselbe Form wie bei |S| = 50. Die Anzahl
  der Szenarien geht nur über den Phasenzähler ein (`ph_naechste = … · inst.S`), und der ist für |S| = 200 richtig
  gesetzt.
- **A (szen):** Die Attention läuft über die Szenarien eines Batchs. Bei |S| = 200 sind das mehr Szenarien als im
  Training. Dieselbe Attention-Form lief am 14.12. mit Netz 2 bei |S| = 200 ohne Fehler und war dort das schnellste
  Verfahren. Ob das auch für U-B gilt, misst erst der Lauf.
- **Rauchtest auf dem Mac** (`sslp1_20_100_200`, A3, B3, C3, D3, C3T3 und A_alt, Wirt 180 s, B&C 120 s): Alle laufen
  ohne Änderung, mit etwa 23 Szenarien je Aufruf (Abschnitt 8).
- **Verteilungsverschiebung:** Die Modelle haben nie |S| = 200 gesehen. Die Eingaben sind relativ skaliert (λ über sk,
  LB-Anstieg relativ), deshalb sollte das tragen. Das ist aber eine Annahme, keine Prüfung. Netz 2 hat die Übertragung
  von 50 auf 200 am 14.12. bestanden.

## 5. Regeln

- **Hauptmaß: Paper-Regel.** RLS mit eigenem Frühabbruch. B&C nur am Paper-Stand, Limit 3.600 s, nicht gelöst = 7.200 s
  (zensiert).
- **Dazu der Orakel-Wechsel**, mit neuer Messweise (siehe unten).

### Orakel: Messbedingungen gleich halten

**Lehre aus `nacht/AUSWERTUNG_BAUFORM.md` Abschnitt 3:**
- Dasselbe B&C lief im Orakel-Lauf etwa doppelt so lang wie im Online-Lauf (große B&C 2,6-mal), bei bitgleicher
  Knotenzahl.
- Die Kappe 1,5 × Paper-Wert war dafür zu knapp: 9 Paare blieben ohne Stand.
- Der Paper-Wert aus dem Online-Lauf ist mit Orakel-Kandidaten nicht vergleichbar.

**Vorschlag** (ersetzt `--frisch` und `FRISCH_ABSTAND`):

1. **Paper-Stand zuerst, ohne Kappe.** Im Orakel-Lauf wird für jedes Paar zuerst der Paper-Stand gerechnet, mit dem
   vollen Limit 3.600 s. Das ergibt den „Paper-Wert im Orakel-Lauf“, gemessen unter denselben Bedingungen wie alle
   Kandidaten.
2. **Kappe = dieser Paper-Wert.** Die übrigen Kandidaten werden nur gerechnet, solange sie besser sein können, wie
   bisher.
3. **Orakel ≤ Paper gilt damit per Bau.** Verglichen wird nur innerhalb des Orakel-Laufs: Orakel gegen Paper und
   Arm gegen Arm.
4. **Nachmessung** des Orakel-Stands bleibt.
5. **Zur Kontrolle der Messbedingungen** wird der Faktor B&C-Orakel-Lauf / B&C-Online-Lauf am Paper-Stand je Paar
   berichtet (gleiche Knoten). Er dient nur zur Einordnung und geht nicht in die Bewertung ein.

Die Wirtszeit stammt weiter aus dem Online-Lauf, das B&C aus dem Orakel-Lauf. Weil beide Teile für alle Arme gleich
behandelt werden, bleibt der Vergleich der Arme unter dem Orakel fair. Gemessen wird damit aber unter Orakel-Last, und
das B&C wiegt etwas schwerer als im Online-Lauf.

**Erwogen und verworfen:**
- *Kleinerer Pool, bis die B&C-Geschwindigkeit der des Online-Laufs entspricht.* Das braucht einen eigenen Eichlauf, und
  der Faktor schwankt je Instanz (1,0–3,1). Der Lauf würde zudem deutlich länger.
- *Alle Phasenenden schon im Online-Job lösen.* Das kostet je Job ein Vielfaches und verzerrt die Wirtszeiten der
  Nachbarjobs.

Eine Änderung am Code ist nötig, aber klein: In `orakel_staende.py` kommt ein Schalter für „Paper-Stand zuerst ohne
Kappe“. Danach folgt ein Rauchtest wie beim Bauform-Paket.

## 6. Saaten 1, 2 oder 3: Rechenzeit (WS08, Pool 60) und Aussage

### Grundlage der Schätzung

- **Online, je Job:**
  - U-B etwa 2.300 s Wirt bis zum Paper-Stand (Netz 2 am 14.12.: 1.300–3.400 s) plus B&C (Median 800 s, bis 3.600 s);
  - Lbb etwa 2.500 + 300 s;
  - RLS mit Wirtslimit 7.200 s etwa 4.000–7.200 s plus B&C.
  - Dazu Lastzuschlag ×1,25. Die Wandzeit bestimmt vor allem der längste Job: höchstens 3 h (7.200 s Wirt + 3.600 s
    B&C).
  - Vergleich: Am 14.12. liefen 48 Jobs mit 3 B&C-Ständen je Job in 3,5 h.
- **Orakel, je Paar:**
  - Bei |S| = 50 (Schlusslauf) waren es 6.740 Slot-Sekunden je Paar, zusammen 225 Slot-Stunden für 120 Paare.
  - Bei |S| = 200 sind die B&C früherer Stände größer und die Kappen in Sekunden länger. Ich schätze das 2- bis 4-Fache,
    also 13.000–27.000 Slot-Sekunden je Paar.
  - Die Unsicherheit ist groß: Die Zahl der Kandidaten hängt an der Kappe.

### Schätzung

| Variante | Arme | Jobs / Paare | Online | Orakel | zusammen |
|---|---|--:|--:|--:|--:|
| 1 Saat | A1, C1, RLS, Lbb | 48 | 2,5–3 h | 3–6 h | **6–9 h** |
| 2 Saaten | A1–2, C1–2, RLS, Lbb | 72 | 3–3,5 h | 4,5–9 h | **8–12 h** |
| 3 Saaten | A1–3, C1–3, RLS, Lbb | 96 | 3,5–4,5 h | 6–12 h | **10–16 h** |
| 3 Saaten online, Orakel nur für Saat 1 | wie 3 Saaten; Orakel A1, C1, RLS, Lbb | 96 / 48 | 3,5–4,5 h | 3–6 h | **7–10 h** |

Mit dem Wirtslimit 3.600 s statt 7.200 s wird es online etwa 1 h kürzer, mit dem Nachteil aus Abschnitt 3.

### Aussage je Variante

- **1 Saat:**
  - Gegen RLS und Lbb ist eine Aussage nur für dieses eine Modell möglich, nicht für die Bauform.
  - A gegen C ist nicht aussagekräftig. Bei |S| = 50 schwankte C/A je Saat zwischen 0,954 und 1,106, also um ±8 %.
    Das ist mehr als jeder Unterschied, den man zwischen A und C erwarten kann.
- **2 Saaten:**
  - Ein Widerspruch zwischen den Saaten wird sichtbar, aber nicht aufgelöst. Genau das ist bei |S| = 50 dreimal
    passiert (Attention, Verlauf, T3); erst Saat 3 hat entschieden.
  - Die Plan-Bedingung „auch die schlechteste Saat vorn“ ist mit 2 Saaten schwächer.
- **3 Saaten:**
  - Gleicher Standard wie im Schlusslauf bei |S| = 50 (Mittel der Saaten, schlechteste Saat).
  - A/C wird so gut messbar, wie es mit 12 Instanzen geht.
  - Das ist die einzige Variante, deren Ergebnis direkt neben das |S|=50-Ergebnis im Paper passt.
- **3 Saaten online, Orakel nur Saat 1:**
  - Das Hauptmaß (Paper-Regel) hat den vollen Standard.
  - Das Orakel gibt nur eine Einordnung für ein Modell je Bauform. Bei |S| = 50 lagen die Saaten unter dem Orakel nach
    der Reparatur eng beieinander (441 / 439 / 437 s).

**Empfehlung:** 3 Saaten online. Beim Orakel je nach verfügbarer Zeit alle 3 Saaten (10–16 h) oder nur Saat 1
(7–10 h, passt in eine Nacht).

## 7. Entscheide des Nutzers (18.12.)

1. **Saaten:** 3 Saaten online (A1–3, C1–3, RLS, Lbb = 96 Jobs). Das Orakel läuft nur für Saat 1 (A1, C1, RLS, Lbb =
   48 Paare). Dauer etwa 7–10 h.
2. **Wirtslimit 7.200 s, aber die Paper-Regel ist die Kappe.** Der Wirt stoppt online genau am Paper-Stand, RLS an
   seinem eigenen Frühabbruch. Die 7.200 s greifen nur, wenn die Regel bis dahin nicht feuert. Die Läufe können
   dadurch nur kürzer werden, nie länger.
   - Bisher lief der Wirt nach dem Paper-Stand weiter, bis zu seinem eigenen Ende oder zum Zeitlimit; die Paper-Regel
     wurde erst hinterher angewandt. Im Schlusslauf bei |S| = 50 lief U-B im Median 4-mal so lang wie bis zum
     Paper-Stand, Lbb 1,26-mal. Mit 7.200 s wäre das bei |S| = 200 reine Verschwendung.
   - Neu: der Schalter `paper_stopp` in `KonfigLG` (Lbb) und `KonfigR` (NLrb). Er prüft nach jeder Iteration dieselbe
     Regel wie `gesamtzeit.lauf.paper_index` und beendet den Wirt am Ende dieser Phase (Abbruch „paper“). Der Verlauf
     bis dahin bleibt bitgleich. Ohne den Schalter ändert sich nichts.
3. **Netz 2 läuft nicht mit.**
4. **Orakel:**
   - Zuerst wird für jedes Paar der Paper-Stand gelöst (Limit 3.600 s), danach die übrigen Phasenenden nach der
     Orakel-Wechselregel.
   - Gerechnet wird nichts, was die Kappe überschreitet: Kappe = Paper-Wert im Orakel-Lauf. Ein Kandidat mit Wirtszeit
     w bekommt höchstens das Limit Kappe − w, und mit jedem besseren Stand sinkt die Kappe.
   - ~~Weil der Wirt online am Paper-Stand stoppt, gibt es nur Kandidaten bis zum Paper-Stand.~~ Geändert am 19.12.,
     siehe Entscheid 6.
   - Neu: der Schalter `--paper-zuerst` in `gesamtzeit/orakel_staende.py`. Er ersetzt für diesen Lauf `--frisch` und
     `FRISCH_ABSTAND`.
5. **Paket:** nur bauen und prüfen, Push erst auf das Wort des Nutzers.
6. **Orakel mit Wirts-Nachlauf (19.12., nach Block 2):**
   - Anlass: Block 2 zeigt, dass alle 13 zensierten Zeiten auf sslp1/2_40_50 liegen. U-B und Lbb wechseln dort laut
     Paper-Regel bei 1,5–3 % Lücke, das B&C schafft es nicht in 3.600 s. Ein späterer Stand mit kleinerer Lücke könnte
     helfen, doch das Orakel hatte bisher nur Kandidaten bis zum Paper-Stand.
   - Gemeint war mit „nichts über der Kappe“ nur: nichts rechnen, was grundsätzlich nicht mehr besser werden kann. Das
     gilt für den Wirt genauso wie fürs B&C. Ein Stand mit Wirtszeit w kann die beste bekannte Gesamtzeit T_best nur
     schlagen, wenn w < T_best. Der Wirt darf also nach der Wechselregel nur noch so lange laufen, wie das B&C am
     Paper-Stand gedauert hat (Paper-Stand ungelöst: bis zum Wirtslimit 7.200 s).
   - Ablauf (`orakel_staende --paper-zuerst --nachlauf`):
     1. Paper-Stand aus den `cuts.npz` von Block 2 lösen, volles Limit 3.600 s.
     2. Wirt je Paar neu rechnen, gleiche Konfiguration wie Block 2, aber ohne Stopp: Nach der Paper-Regel (RLS: nach
        seinem Frühabbruch-Kriterium) bekommt er noch die B&C-Zeit aus Schritt 1 als Restbudget. Neuer Schalter
        `nachlauf` in `KonfigCL` (gilt für RLS, Lbb und NLrb), standardmäßig aus.
     3. Kandidaten = alle Phasenenden des Nachlaufs, auch die nach dem Paper-Stand. Limit je Kandidat T_best − w,
        T_best sinkt mit jedem besseren Stand. Wirtszeiten aus dem Nachlauf, B&C aus dem Orakel-Lauf.
     4. Nachmessung des gewählten Stands wie bisher.
   - Der Verlauf des Nachlaufs bis zum Paper-Stand ist bitgleich mit Block 2 (gleiche Master-Zeilen, geprüft je Paar,
     `nachlauf.gleich`). Sonst wird die Messung aus Schritt 1 beiseitegelegt (`vor_bnc_*`) und neu gerechnet.
   - Fortsetzen genau ab dem Stopp in Block 2 geht nicht: gesichert sind nur die Master-Zeilen, nicht der Zustand des
     Wirts. Deshalb wird die Wurzel wiederholt.
   - Hauptmaß bleibt Block 2 (Paper-Regel, Stopp am Paper-Stand), unverändert.
   - Dauer: etwa 6–9 h statt 3–6 h (Wurzel bis zum Paper-Stand im Median 2.600–2.900 s bei U-B und Lbb, 4.700 s bei
     RLS; Restbudget im Median 20–90 s, auf den 6 ungelösten Paaren bis 7.200 s).

## 8. Rauchtest |S| = 200 auf dem Mac (18.12.)

Lauf `gesamtzeit/laeufe/20261218-131256_s200_ub_rauch` (nicht im Repo): `sslp1_20_100_200`, Arme A3, B3, C3, D3, C3T3
und A_alt (`modelle_saat3.json`), Wirt 180 s, B&C 120 s.

- **Mechanik:**
  - Alle 6 Rückgaben 0, keine Warnungen.
  - Jeder Arm erzeugte etwa 660–670 Vorschläge in 28–29 Aufrufen, also etwa 23 Szenarien je Aufruf. Keiner davon war
    gekappt.
  - Die Vorschläge kosteten 11–12 s der 180 s Wirtszeit (etwa 6–7 %).
- **Lücke nach 180 s:** A3 2,66 %, C3 2,80 %, B3 2,61 %, D3 3,48 %, C3T3 1,96 %, A_alt 2,94 %. Das sind
  Einzelmessungen, kein Vergleich.
- **Eingaben:** Die Modelle laufen bei |S| = 200 ohne Änderung, auch die Attention (A, B) über die größeren Batches.
  Ob die Vorschläge dort so gut sind wie bei |S| = 50, zeigt erst der Lauf.

**Kette Stufe 10 → Orakel `--paper-zuerst` → Bericht** (Mac, `gen301_20_100_50`, A1, C1, RLS, Lbb, Wirt 900 s, B&C
300 s; Läufe `20261218-133053_s200_ub_rauch`, `…_s200_orakel_rauch`, nicht im Repo): alle Rückgaben 0.
- Der Wirt endete bei C1 und Lbb am Paper-Stand (Abbruch „paper“, Wirtsende = Paper-Stand). A1 war vorher von selbst
  fertig („kein_cut“), RLS endete an seinem Frühabbruch.
- Orakel: zuerst die 4 Paper-Stände mit vollem Limit, danach nur Kandidaten mit Limit Kappe − Wirtszeit (15–66 s).
  Es gab keine Kandidaten nach dem Paper-Stand.
- Der Stopp feuert auf allen 252 vorhandenen Verläufen (Schlusslauf, Bauform-Lauf, |S| = 200 vom 14.12.) genau dort, wo
  `paper_index` hinterher wechseln würde.

**Orakel mit Wirts-Nachlauf (Mac, 19.12., `gen301_20_100_50`, A1, C1, RLS, Lbb):**
- Kette `orakel_staende --paper-zuerst --nachlauf` auf dem Rauchlauf von oben (`20261219-142251_s200_orakel_nachlauf_rauch`):
  Rückgaben 50/50 gleich 0, `nachlauf_gleich` 4/4, Orakel ≤ Paper (0,30–0,63). Das B&C am Paper-Stand dauerte hier
  unter 1 s, darum rechnete kein Wirt über den Paper-Stand hinaus.
- Darum zusätzlich der Wirt allein mit festem Restbudget 60 s:
  - Lbb: Regel bei 288 s, Ende 348 s, 3 Phasenenden nach dem Paper-Stand (309, 330, 340 s).
  - RLS: Frühabbruch-Kriterium bei 277 s, Ende 337 s, 2 Phasenenden danach.
  - U-B A1 endete schon vor der Regel („kein_cut“), es gab nichts zu verlängern.
  - In allen drei Fällen sind die Master-Zeilen bis zum Paper-Stand gleich denen des Online-Laufs.

## 9. Paket (gebaut und geprüft, nicht gepusht)

- `sslp_wirte/paper_stopp.py` (neu), dazu der Schalter `paper_stopp` in `sslp_wirte/lg.py` und `reihung/wirt.py`. Er
  ist standardmäßig aus; Konfigurationsnamen und alte Läufe ändern sich nicht.
- `gesamtzeit/lauf.py`: Stufe 10. Instanzen s200, Arme aus `<L>/online/modelle_s200.json` plus RLS und Lbb, Wirtslimit
  7.200 s, `paper_stopp` für alle außer RLS.
- `gesamtzeit/orakel_staende.py`: `--paper-zuerst`.
- `netz_sslp/s200_ub.py` (Bericht), `netz_sslp/AUFTRAG_S200.md` (WS08-Auftrag, Blöcke 0–4),
  `netz_sslp/nacht/20261217-182012_BF/online/modelle_s200.json`.
