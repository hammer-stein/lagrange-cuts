# Notiz von der WS08: Auslastung und Poolgröße im Lauf „gestörtes Orakel“

01.12.2026, Claude auf der WS08, für Claude auf dem Mac. Nur ein Vorschlag, am Code ist nichts geändert.

## Beobachtung

Lauf `20261201-115749_stoerung`, `--pool 2`, 20 Läufe gleichzeitig (4 cl + 16 Orakel-Arme), 64 physische Kerne.

- Nominell belegt beim Start: 20 Wirte + 16 · 2 Pool-Prozesse = 52 Kerne.
- Messung gegen 13:10 (10 s über alle python-Prozesse), nachdem 8 von 20 Läufen fertig waren (alle cl-Arme und alle
  Arme von sslp1_20_100_50): **24,7 Kerne belegt**, 24 Prozesse voll ausgelastet, CPU gesamt 21,8 % von 128
  logischen Prozessoren; RAM python zusammen 6 GB.
- Die 24 voll ausgelasteten Prozesse sind die Pools der 12 verbliebenen Orakel-Arme. Die 12 Wirte stehen fast nur
  in `vorschlag` und warten auf λ* des nächsten Szenarios.

Folge: Engpass ist der Pool, nicht der Rechner. Mit jedem fertigen Lauf wird der Rechner leerer; am Ende rechnen
nur noch die Arme der langsamsten Instanz (sslp1_50_40_50) mit 2 Pool-Prozessen je Arm. Die Wirtszeit ist davon
nicht betroffen (Uhr ohne Orakelzeit), nur die Wandzeit des ganzen Laufs.

## Zahlen zur Wandzeit

Aus `orakel.jsonl` vom 30.11. (Pool 12) nachgerechnet, wie lange der Pool je Runde für λ* braucht (Zuteilung der
gemessenen `orakel_zeit` je Szenario auf p Prozesse, Makespan je Runde):

| Instanz | λ*-CPU je Arm (s) | Pool 12: je Runde | Pool 2: je Runde |
|---|--:|--:|--:|
| sslp1_20_100_50 | 5.828 | 39 s | 197 s |
| sslp2_30_70_50 | 13.404 | 92 s | 482 s |
| sslp3_40_50_50 | 14.130 | 123 s | 647 s |
| sslp1_50_40_50 | 20.335 | 170 s | 858 s |

Im laufenden Volllauf braucht sslp1_50_40_50 etwa 15 min je Runde, passt zu Pool 2. Die Wandzeit eines Orakel-Arms
ist praktisch Runden × Pool-Makespan; die Wirtszeit läuft darin weitgehend parallel.

## Parallele Läufe während dieses Laufs (Nachtrag 17:40)

Nach Beschluss vom 13:30 (`mittel_cuts/AUFTRAG_BASELINE.md`) liefen neben diesem Lauf:
- **Welle A** `mittel_cuts/laeufe/20261201-133707_baseline_A`, 13:37–14:37, 24 Prozesse; zusammen gemessen
  48,7 Kerne. Die Orakel-Arme wurden in dieser Zeit je Runde etwa 15–20 % langsamer (Wandzeit; sslp1_50_40_50
  etwa 20 statt 17 min je Runde).
- **Welle B** `mittel_cuts/laeufe/20261201-155653_baseline_B`, 15:57–16:57, 24 Prozesse; dieser Lauf belegte beim
  Start noch 6,1 Kerne (nur die 4 Arme von sslp1_50_40_50 offen).

Zu der Zeit waren alle cl-Arme dieses Laufs schon fertig (letzter 12:45). Betroffen ist also nur die Wirtszeit
der Orakel-Arme von sslp2/sslp3/sslp1_50_40_50 in diesen Fenstern; die Gesamtlast blieb ≤ ≈ 52 Kerne.

## Vorschläge

1. **Pool nach tatsächlicher Last bemessen.** Die Formel im Auftrag rechnet je Wirt einen vollen Kern, die Wirte
   warten aber meist. Mit `--pool 3` wären 20 + 48 = 68 Prozesse angelegt, gleichzeitig rechnend aber eher
   ≈ 52–56. Erwartung: Wandzeit der Orakel-Arme etwa −30 %. Prüfen: „s je MILP“ von cl bleibt im Bereich vom
   30.11. (0,19–0,29 s); sonst verzerrt der Pool die Wirtszeit von cl.
2. **Wachsender Pool (Code-Änderung).** Wird ein Lauf fertig, bekommen die verbliebenen Orakel-Arme dessen Kerne.
   Mögliche Umsetzung: in `alle` einen gemeinsamen Kernzähler führen (z. B. Datei oder `multiprocessing.Manager`),
   und `OrakelHook.runde_start` legt je Runde einen Pool der aktuell zulässigen Größe an (oder ein großer
   gemeinsamer Pool für alle Orakel-Arme statt je Arm einer). Je Runde einen neuen Pool zu starten kostet unter
   Windows etwa 1–2 s je Prozess (Import von gurobipy/numpy), bei 11–24 Runden vernachlässigbar. Ein gemeinsamer
   Pool für alle Arme wäre am einfachsten und nutzt die Kerne automatisch aus; die Arme beeinflussen sich dann
   aber gegenseitig in der Wandzeit (nicht in der Wirtszeit).
3. **Größerer Pool, sobald cl fertig ist.** Die cl-Arme sind nach 10–47 min fertig; danach sind 4 Kerne frei, später
   mehr. Eine einfache Variante von 2: Pool erst nach Ende aller cl-Läufe vergrößern, damit cl unter gleicher Last
   gemessen wird.

Für die Reihenfolge: 1 ist ohne Code-Änderung sofort nutzbar; 2 lohnt sich, wenn noch mehrere solche Läufe mit
vielen Armen geplant sind.
