# Problem Potenzialprobe (FMCND Paket C, WS08, Stand 25.12.2026 11:40)

Suite `ergebnisse\20261225-013918_paket_c`, Auftrag 497023d5 + abcbd4af. `gesamt` läuft seit 01:39
(EF auf L 60/60, Lernpfade etwa 28/60). Die Potenzialprobe wird **kein** Urteil `frei` liefern. Es gibt zwei
getrennte Befunde.

## 1. Absturz im Orakel-Pool (2 von 6 Aufträgen)

`S3_E\r04.5-c0.2-s16__orakel` und `S3_E\r07.7-c0.2-s16__orakel` stürzen in **beiden** Versuchen ab
(`stdout.log` liegt bei):

```
gurobipy.GurobiError: Element 0 of a double array is Nan or Inf.      (im Pool-Prozess)
TypeError: cannot pickle 'PyCapsule' object                           (beim Zurückgeben des Fehlers)
  reihung\orakel_r.py:112  r = f.result()   ← reihung\wirt.py:136 fragen ← reihung_lag (wirt.py:165)
  ← netz_sslp\paket_c.py:208 einzel
```

- Der eigentliche Gurobi-Fehler geht verloren: `GurobiError` lässt sich nicht picklen, darum kommt nur der
  PyCapsule-Fehler an. Ohne Rückverfolgung im Pool ist die Zeile in `suche` (`orakel_r._im_pool`) nicht bekannt.
- r04.5 stürzt sofort ab (01:41, kein `orakel_cache.jsonl`). r07.7 nach 17 Orakelaufrufen (01:50). Der letzte
  gespeicherte Aufruf von r07.7 hat λ\*-Einträge bis 2,2e10, im ganzen Cache max|π| = 1,28e11 (unbeschränktes Dual,
  vgl. abcbd4af). Vermutung: Diese Werte gehen als Start/Historie (`orakel_start: cache`, `hist`) in den nächsten
  Aufruf und werden dort als Koeffizient/Startwert zu Inf oder NaN.
- Die Lernpfade (`orakel_pool 1`, ohne Prozesspool) sind bisher nicht abgestürzt.
- Folge im Treiber: `ausfuehren` wirft `CalledProcessError` nach dem Ende aller Probe-Aufträge, `potenzial()` wirft,
  das Tor vor dem Netztraining meldet „Potenzialprobe fehlgeschlagen“ → `URTEIL GESAMT halt` nach dem Packen.
- Korrektur liegt in `..\SSLP\reihung\` (laut Auftrag auf der WS08 nicht erlaubt).

## 2. Die fertigen Orakel-Aufträge erreichen den Paper-Stand nicht

| Instanz | RLS\* gesamt (s) | RLS\* Paper-Runde | Orakel Abbruch | Orakel Paper-Runde | Wirtsuhr / Wand / Orakel (s) | Vorschläge |
|---|---:|---:|---|---:|---|---:|
| r05.3 | 2168 | 36 | zeit | 90 | 7200 / 10386 / 3039 | 0 |
| r08.3 | 1805 | 30 | zeit | 86 | 7200 / 16683 / 9477 | 0 |
| r08.7 | 3039 | 35 | zeit | 214 | 7200 / 27989 / 20733 | 0 |
| r04.5 | 251 | 31 | Absturz | – | – | – |
| r07.7 | 2616 | 39 | Absturz | – | – | – |
| r07.5 | 557 | 29 | läuft seit 01:39 (315 Orakelaufrufe) | | | |

- Alle drei fertigen Orakel-Aufträge enden an der Wirtsuhr ohne B&C (`kandidaten: {}`), also Zeit = 7200 s. RLS\*
  löst alle 6 in 250–3040 s. Schon damit ist der SGM-Faktor weit über 0,90.
- `vorschlaege: 0` in allen drei: Das Orakel liefert **nie** einen Vorschlag. Im Cache haben die meisten
  Szenario-Antworten `pi_exakt: null`:

  | Instanz | Szenario-Antworten | ohne π | max\|π\| | Gründe |
  |---|---:|---:|---:|---|
  | r05.3 | 200 | 200 | – | gleich 107, qp 91, delta 2 |
  | r08.3 | 179 | 179 | – | gleich 107, zeit 43, qp 29 |
  | r08.7 | 487 | 241 | 1,6e11 | gleich 252, delta 123, zeit 111, qp 1 |
  | r07.5 | 615 | 494 | 1,3e5 | gleich 316, zeit 170, qp 129 |
  | r07.7 | 47 | 43 | 1,3e11 | gleich 25, delta 21, zeit 1 |

- Die Runden werden gegen Ende sehr langsam (r05.3: Runde 74 bei 1035 s, Runde 89 bei 7126 s Wirtsuhr). Die
  LB steigt kaum noch (143 823 → 144 301), RLS\* erreicht 184 091 an der Wurzel. Die LB des Orakel-Arms bleibt
  also deutlich unter der RLS\*-Wurzelschranke.

## Beiliegend (gepusht)

Je Probe-Auftrag `auftrag.json`, `stdout.log`, soweit vorhanden `ergebnis.json` und `wurzel.json`;
`r07.7…__orakel\orakel_cache.jsonl` (13 KB, enthält die großen λ\* vor dem Absturz). `cuts.npz` bleiben auf der WS08.

## Stand auf der WS08

Der Lauf läuft weiter (Lernpfade). Ohne Nutzerentscheid hält er am Tor nach dem Packen. Mit einer Korrektur in
`reihung\` startet derselbe `gesamt`-Befehl neu, Fertiges wird übersprungen (die 3 fertigen Orakel-Aufträge
**auch**, ihr `ergebnis.json` liegt vor. Sollen sie neu gerechnet werden, muss der Auftrag das sagen, denn löschen
ist nicht erlaubt).
