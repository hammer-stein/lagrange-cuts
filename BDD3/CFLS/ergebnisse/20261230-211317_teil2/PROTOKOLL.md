# Protokoll CFL-S Teil 2 (Suite 20261230-211317_teil2)

- 30.12.2026 21:13:34: Block 1 gestartet auf Stand 65fe7d4e, `training --parallel 32`.
- 31.12. 00:23: Lernpfad cap121-b2 nach zwei Versuchen abgestürzt, cap134-b2 nach einem (zweiter Versuch seit 30.12.
  23:47). Grund beide Male: Lagrange-Unterproblem ohne Lösung in der Restzeit der Suche (Status 9).
- 31.12. 00:39: cap121-b2 unverändert neu gestartet (Versuch 3, `versuch3.log`).
- 31.12. nach 01:15 (Ja des Nutzers): Korrektur in `SSLP/netz_sslp/orakel_labels.py`, `iterlag_separation`: Bei
  Status 9 ohne Lösung endet die Suche mit dem besten Stand (Grund `zeit`), ohne bisheriges λ* kein Vorschlag. Andere
  Fehler brechen weiter ab. Neuer Test `CFLS/tests/test_orakel_zeitlimit.py`; CFLS, SMRCSP, FMCND, SNIP grün.
  Versuch 3 beendet, cap121-b2 mit der Korrektur fortgesetzt (Versuch 4, `versuch4.log`).

## Codestand je Lernpfad

- **Alte Fassung:** alle Orakelaufrufe von cap101, 102, 103, 104, 111, 112, 113, 114, 122, 123, 124, 131, 132, 133, 134
  (-b2), solange ihr Prozess von vor der Korrektur läuft. Startet einer davon später neu, gilt ab dann die Korrektur.
- **Korrigierte Fassung:** cap121-b2 ab Orakelaufruf 22; Aufrufe 1 bis 21 stammen aus dem Cache der alten Fassung.
- 31.12. etwa 02:40: cap113-b2 nach Orakelaufruf 49 aus demselben Grund abgestürzt (alte Fassung) und von der Kette
  selbst neu gestartet. Ab Aufruf 50 läuft er mit der Korrektur, Aufrufe 1 bis 49 stammen aus der alten Fassung.
- 31.12. 02:12: cap121-b2 ist über die alte Absturzstelle (Aufruf 22) hinaus. cap104-b2 ist fertig (alte Fassung).
- Die Korrektur ist als ac5d8240 auf main; der Checkout bleibt bis zum Ende von Block 1 auf 65fe7d4e.
- 31.12. 14:16: cap121-b2 (Versuch 4) fertig: 127 Runden, 3.190 Zustände, `fertig=True`, 0 Abweichungen vom Cache.
  Offen ist nur noch cap113-b2.

## Block 1 fertig, Block 2 gestartet (31.12.2026)

- cap113-b2 fertig: 130 Runden, 3.219 Zustände, 0 Abweichungen vom Cache.
- 14:41 bis 15:26: Packen (62.172 Zustände) und Training der Saaten 1 bis 3, Rückgabe 0, `modelle.json` ist da.
- 15:26: Checkout per `git pull --ff-only` von 65fe7d4e auf ac5d8240 (inhaltsgleiche Dateien vorher beiseitegelegt).
  Tests CFLS, SMRCSP (68), FMCND (67), SNIP (5) bestanden. `S3_SCHLECHT` = 1,5.
- 15:28:30: Block 2 gestartet (`teil2`, cmd-PID 23320, `konsole_teil2.log`), Stand ac5d8240.
