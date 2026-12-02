# Kontrolle M4 und Kombination M3 + M4: Auswertung (02.12.2026)

Läufe `20261202-134404_komb_1` (6 Instanzen × 8 Arme) und `…150144_komb_2` (10 Instanzen × 4 Arme, verkürzt nach
Teil 1, siehe Protokoll „Nachtrag nach Teil 1“), WS08, alle Rückgaben 0. Berichte: `laeufe/20261202-134404_komb_1/
ERGEBNIS.md` (Teil 1, alle 8 Arme) und `laeufe/ERGEBNIS_20261202-134404_komb_1+20261202-150144_komb_2.md` (16 Instanzen,
4 Arme).

## Vorab-Regel R1 (16 Instanzen, gegen `lg` im selben Lauf)

| Arm | SGM-Verhältnis | schlechtestes Einzelverhältnis | Instanzen > 1,25 | 1 % erreicht (`lg` 11/16) | mittlere Endlücke (`lg` 0,80 %) | R1 |
|---|--:|--:|--:|--:|--:|---|
| `lg_sicher_v0.5` (M3) | 1,138 | 3,61 | 1 | 10/16 | 0,96 % | nicht erfüllt |
| `lg_sicher_v0.5_b0.2` (M3 + M4) | **1,000** | 1,20 | 0 | **13/16** | **0,74 %** | **erfüllt** |

Kontrolle bei gleicher Batchgröße: `lg_b0.2` gegen `lg` 1,071 (auf 0 von 11 Instanzen schneller); `lg_sicher_v0.5_b0.2`
gegen `lg_b0.2` 0,934 (8 schneller, 5 langsamer).

**Erstmals erfüllt ein λ̄-Arm R1: M3 + M4 (`lg_sicher_v0.5_b0.2`).** Er ist nach Protokoll der Sieger für Schritt 4.

## Befunde

1. **Der größere Batch allein hilft Lbb nicht.** `lg_b0.2` ist auf keiner der 11 Instanzen, die beide lösen,
   schneller (1,07–1,10). Der Bezug `lg` (β = 5 %) bleibt der Goldstandard.
2. **M3 macht den Verlust durch den größeren Batch wett.** Bei gleichem Batch ist λ̄ mit M3 schneller als die
   Kontrolle (0,934). Ohne M3 bringt λ̄ bei gleichem Batch nichts (Teil 1: `lg_sicher_b0.2` 1,000).
3. **Der Gleichstand mit `lg` kommt aus den schweren Instanzen.** Auf den 11 Instanzen, auf denen beide 1 %
   erreichen, ist die Kombination langsamer (SGM 1,10; nur 1 von 11 schneller, höchstens 1,20). Auf
   `sslp1_50_40_50` und `sslp1_50_40_200` erreicht nur die Kombination 1 %: `lg` bleibt dort bei 1,08 bzw. 1,11 %
   stehen, die Kombination kommt auf 0,65 bzw. 0,89 %. R1 ist damit erfüllt, aber knapp (SGM genau 1,000; Grenze
   1,10) und dank zweier Instanzen, auf denen `lg` knapp über 1 % endet.
4. **Die Kombination ist robuster als M3 allein.** M3 mit β = 5 % hat die bekannten Ausreißer: `sslp2_30_70_50`
   (Verhältnis 3,61, 1 % nicht erreicht) und eine frühere Konvergenz bei größerer Lücke (Endlücken 1,73 und 1,85 %
   auf den beiden `sslp1_50_40`-Instanzen, `lg` 1,08 und 1,11 %). Mit β = 20 % verschwinden beide: Die Kombination
   endet dort bei 0,65 und 0,89 % und hat kein Einzelverhältnis über 1,25. Befund 6 aus Schritt 3 (λ̄-Cuts
   verschlechtern die Endschranke) gilt mit größerem Batch nicht mehr.
5. **Weniger λ̄-Arbeit.** Mit β = 20 % gibt es je Iteration weniger unbearbeitete Szenarien: 14.663 λ̄-MILPs
   (13 % der MILP-Zeit) gegen 24.046 (25 %) bei M3 allein. Ein λ̄-MILP kostet hier 0,37–0,40 s (Last 40–48 Kerne;
   Startpunkt-Lauf mit 32 Kernen 0,30 s).

## Folgerung

- Nach Protokoll ist `lg_sicher_v0.5_b0.2` (sichere Regel, Top-50 % nach Vorhersage, Batch 20 %) die
  Spezifikation für Schritt 4 (Orakel λ̄ gegen λ*).
- Für eine spätere Aussage: Lbb + λ̄ ist im SGM gleich schnell wie Lbb (vorab festgelegte Nichtunterlegenheit
  erfüllt), erreicht häufiger 1 % (13 gegen 11 von 16) und endet im Mittel mit kleinerer Lücke; auf Instanzen, die
  beide lösen, ist es etwa 10 % langsamer.
- Für Schritt 4 bleibt der Preis der λ̄-MILPs der Engpass (Startpunkt-Auswertung). Das Orakel zeigt, wie viel
  bessere Steigungen je MILP bringen.
