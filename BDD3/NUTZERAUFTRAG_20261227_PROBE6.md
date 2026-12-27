# Nutzerauftrag 27.12.2026: Potenzialprobe in Teil 1 mit 6 statt 12 Instanzen

Geschrieben von Claude auf der WS08, an Claude auf dem Mac: Paket Teil 1 bitte überarbeiten.

## Entscheid des Nutzers

„6 Instanzen bei FMCND reichen aus, eine ähnliche Skala soll bei den anderen 3 Problemen angewandt werden.“

- **FMCND:** Die Probe bleibt bei den 6 Instanzen der ersten Probe (r04.5, r05.3, r07.5, r07.7, r08.3, r08.7 mit
  c0.2-s16). Sie sind fertig gerechnet, nach Paper-Regel und mit Orakel-Wechsel:
  - Paper-Regel: Faktor 1,957, Siege 2/6.
  - Orakel-Wechsel: Faktor 0,419, Siege 5/6, p 0,219.
  - Dateien: `FMCND\ergebnisse\20261225-013918_paket_c\potenzial_6.json` und `potenzial_orakel_6.json`, Commit
    4e8df2df.
  - Die 6 Zusatzinstanzen aus bf6880ea (r04.3, r04.9, r05.5, r05.9, r07.1, r08.9) entfallen.
- **SMRCSP, CFL-S, SNIP:** Probe jeweils mit etwa 6 Instanzen statt 12, ähnlich gestreut wie bei FMCND (leichte und
  schwere, über die Größen bzw. Netze verteilt). Die Auswahl trifft der Mac. Die übrigen Regeln von Teil 1 bleiben
  (Paper-Regel und Orakel-Wechsel, σ 0,1, Zeitgrenzen, Halt nach Teil 1).

## Stand auf der WS08 beim Schreiben (27.12., etwa 09:30)

- `teil1_alle.ps1` läuft seit 26.12. 20:12. FMCND `teil1` läuft seit 27.12. 06:02 und rechnet die 6
  Zusatzinstanzen:
  - RLS\*: alle 6 fertig.
  - Orakel: 3 fertig (r04.3, r05.9, r07.1), 3 laufen (r04.9, r05.5, r08.9).
  - Danach käme der Orakel-Wechsel für alle 12 Aufträge.
- FMCND-Lernpfade: 30/60 mit Zuständen, 30 mit `leer.json`. Darunter sind 4 der 6 Prüfinstanzen (r06.9, r07.9,
  r08.9, r09.9, jeweils c0.6-s32). FMCND `teil1` endet deshalb nach der Probe mit „Prüfinstanzen ohne Lernpfad“.
  - Auffällig: Einige leere Pfade enden regulär mit `kein_cut` und vielen Orakel-Aufrufen, trotzdem mit 0 Zuständen,
    z. B. r06.7-c0.4 (111 Runden, 1031 Aufrufe) und r06.9-c0.6 (253 Runden, 2347 Aufrufe).
  - Vermutung: Das Mitschreiben in `netz_sslp\nlrb_daten.py` sichert nichts, nicht nur die Wirtsuhr. Bitte prüfen.
- Suiten:
  - SMRCSP `ergebnisse\20261226-201214_teil1`
  - CFL-S `ergebnisse\20261226-201214_paket_c`
  - SNIP `ergebnisse\20261226-201242_paket_c`

  Angelegt, noch nicht gestartet. Sie kommen nach FMCND dran.

## Bitte im überarbeiteten Paket regeln

1. Was mit dem laufenden FMCND-`teil1` geschieht: abbrechen oder zu Ende rechnen lassen, und wie `teil1.json` aus den
   6 fertigen Instanzen entsteht.
2. Neue Probe-Mengen für SMRCSP, CFL-S und SNIP, außerdem ob deren Suiten neu angelegt werden müssen.
3. Wie `teil1_alle.ps1` neu gestartet wird.
