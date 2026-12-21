# S2: Eichung RLS auf Entwicklungsinstanzen (10/20/10/100, K = 3)

Saaten 2001–2024 (24 Instanzen), Grenze 3600 s. Maß: Gesamtzeit RLS (eigener Frühabbruch, dann B&C) bis zum Optimum, SGM mit Shift 10 s; nicht gelöst = Grenze.

| Kandidat | SGM s | / C&L-Standard | schneller als Standard | gelöst |
|---|---|---|---|---|
| lbc | 382.3 | 1.000 | 0/24 | 14/24 |
| lbc-K5-d0.5 | 382.9 | 1.001 | 3/24 | 14/24 |
| lbc-K20-d0.5 | 382.6 | 1.001 | 5/24 | 14/24 |
| lbc-K10-d0.2 | 440.1 | 1.147 | 2/24 | 14/24 |

- Regel: Standard bleibt, solange kein Kandidat das Maß um mehr als 10 % senkt und dabei auf mindestens 8 von 12 Instanzen schneller ist → **lbc**
