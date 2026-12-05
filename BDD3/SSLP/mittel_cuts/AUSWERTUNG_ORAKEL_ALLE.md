# Schritt 4b Teil A, Orakel für alle (NLbb mit Orakel): Auswertung (05.12.2026)

Lauf `laeufe/20261204-213711_o4b_A_*` (WS08, 04.12. 21:37 bis 05.12. 07:05; 4 Testinstanzen × 5 Arme, je Instanz
alle Arme gleichzeitig, Pools 7 / 6 / 4 / 3; alle 20 Rückgaben 0; kein Abbruch, der Orakel-Cache wurde nicht
gebraucht: überall „0 Treffer, 0 Abweichungen“). Bericht: `laeufe/ERGEBNIS_o4b_teilA.md`. Er wurde auf dem Mac
erzeugt: Auf der WS08 fehlt die C&L-Datei `sslp1_50_40_50_BnC.txt` (nicht im Repo, `.gitignore`), daher brach der
Bericht des Treibers ab; die Läufe selbst sind davon nicht betroffen. Regeln: `PROTOKOLL.md`, Abschnitt „Schritt 4b“.

**Determinismus:** Der σ = 0-Arm hat auf allen 4 Instanzen dieselben MILP-Zahlen bis 1 % wie im Reihungslauf
(726 / 926 / 841 / 572). Der Pfad ist also derselbe, nur die Zeiten unterscheiden sich durch die Last.

## Regeln

| Regel | Vergleich | SGM-Verhältnis | schlechtestes Einzel | schneller | Urteil |
|---|---|--:|--:|--:|---|
| O1 (Zwischenstand, 4 von 16 Instanzen) | `_oa` gegen λ̄-Arm | **0,574** | 0,87 | 4 / 4 | erfüllt |
| S1 | `_oa_s0.1` gegen λ̄-Arm | **1,199** | 2,27 | 3 / 4 | **nicht erfüllt** |
| σ = 0,3 (beschreibend) | `_oa_s0.3` gegen λ̄-Arm | 1,624 | 3,65 | 2 / 4 | – |

**Ergebnis nach Protokoll:** S1 gilt schon bei der kleinsten geprüften Störung nicht, σ_max liegt also unter 0,1.

## Zeit bis 1 % (s) und Verhältnis zu `lg`

| Arm | 20_100 | 50_40 | 30_70 | 40_50 | SGM | gegen `lg` |
|---|--:|--:|--:|--:|--:|--:|
| `lg` | 209 | – | 1090 | 410 | 768 | 1 |
| λ̄-Arm | 246 | 1580 | 980 | 446 | 645 | 0,840 |
| `_oa` (σ = 0) | 198 | 526 | 463 | 385 | 370 | **0,482** |
| `_oa_s0.1` | 237 | – | 968 | 420 | 773 | **1,007** |
| `_oa_s0.3` | 218 | – | – | 410 | 1047 | **1,364** |

- **σ = 0:** Die Korrektur trägt. In Schritt 4 (Auswahl nach λ̄) scheiterte O1 an `sslp1_50_40_50` (Einzel 2,42).
  Mit Auswahl nach λ* erreicht der Arm dort 1 % nach 526 s statt 1580 s und schließt die Lücke auf allen 4 Instanzen
  ganz (Endlücke 0,00 %).
- **σ = 0,1:** Der Gewinn ist weg. Der Arm ist so schnell wie `lg` (1,007) und langsamer als der λ̄-Arm. Auf
  `sslp1_50_40_50` erreicht er 1 % nicht (Endlücke 1,07 %, wie `lg` mit 1,08 %); auf den übrigen 3 Instanzen ist er
  nur 1–6 % schneller als der λ̄-Arm.
- **σ = 0,3:** schlechter als `lg`, 1 % nur auf 2 von 4 Instanzen.

## Mechanismus

| Arm | Iterationen (Mittel) | λ-Kandidaten | sicher aus | λ-MILPs | eingefügt | echt / vorhergesagt (Median) |
|---|--:|--:|--:|--:|--:|--:|
| `_oa` | 31 | 4470 | 1504 | 1498 | 1418 (95 %) | 1,00 |
| `_oa_s0.1` | 131 | 19950 | 16341 | 1913 | 1203 (63 %) | 0,35 |
| `_oa_s0.3` | 122 | 18820 | 16428 | 1267 | 650 (51 %) | 0,04 |
| λ̄-Arm | 116 | 17932 | 15372 | 1322 | 1302 (98 %) | 0,92 |

Mit λ* ist ein Cut-MILP fast immer ein voller Cut: Die Verletzung erreicht die Vorhersage, und nach 31 Iterationen
ist die Lücke zu. Schon eine kleine Störung zerstört das. Die Vorhersage aus dem inneren Modell ist nur eine obere
Schranke der Verletzung, und die echte Verletzung des gestörten λ erreicht im Median nur 35 % davon (σ = 0,3: 4 %).
Gleichzeitig fallen fast alle Szenarien unter die sichere Regel. Der Arm läuft danach mit so vielen Iterationen wie
der λ̄-Arm, aber mit schwächeren Cuts. NLbb nimmt die Steigung so, wie sie kommt (ein MILP bei λ', keine Korrektur);
was das Orakel nicht genau trifft, ist verloren.

## Gegenüberstellung mit NLrb (beschreibend, verschiedene Läufe)

Bezug ist `lg`, das in beiden Läufen mitläuft (Zeiten bis 1 %: 209 / – / 1090 / 410 hier, 223 / – / 1017 / 431 im
Vergleichslauf `reihung/laeufe/20261204-135647_vergleich`).

| Störung | NLbb (`_oa…`) gegen `lg` | NLrb (`reih_zent_b0.05_s…`) gegen `lg` |
|---|--:|--:|
| σ = 0 | 0,482 | 0,236 (Reihungslauf) |
| σ = 0,1 | 1,007 | 0,530 (Vergleichslauf), 0,591 (Reihungslauf) |
| σ = 0,3 | 1,364 | 0,755 (Vergleichslauf) |
| σ = 0,1 ohne zentrierte Suche (NLrb-Ablation A2) | – | 0,985 |

NLrb behält unter Störung den größten Teil seines Gewinns, NLbb verliert ihn ganz. Der Unterschied liegt in der
zentrierten Suche: Ohne sie (A2) landet NLrb bei σ = 0,1 genau dort, wo NLbb landet (0,985 gegen 1,007). Ein
gestörtes λ ohne Korrekturschritt bringt auf diesen Instanzen also nichts über `lg` hinaus, gleich in welchem
Verfahren.

## Folgerungen

1. **NLbb in der jetzigen Form trägt kein Netz.** Ein Netz trifft λ* nicht genauer als σ = 0,1; schon dort ist der
   Gewinn null.
2. **Die Obergrenze von NLbb ist echt** (O1-Zwischenstand 0,574, Lücke ganz geschlossen), aber sie liegt bei σ = 0
   weiterhin unter der von NLrb (0,482 gegen 0,236 im Verhältnis zu `lg`).
3. **Ein NLbb mit Korrekturschritt wäre die zentrierte Suche in Lbb**, also der Ausblick „NRLS und NLbb
   zusammenführen“ (Zusammenfassung, Abschnitt 4). Nach diesem Ergebnis ist sie keine Ergänzung, sondern die
   Bedingung dafür, dass NLbb mit einem Netz überhaupt etwas bringt.
4. **Teil B** (O1 auf allen 16 Instanzen, etwa 16–20 h) würde nur die Obergrenze bei σ = 0 bestätigen. Nach S1 hängt
   die Frage nach einem Netz nicht mehr daran. Vorschlag: zurückgestellt lassen.
