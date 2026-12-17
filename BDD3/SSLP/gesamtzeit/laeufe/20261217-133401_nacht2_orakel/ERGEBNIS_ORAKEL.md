# Orakel-Wechsel: `20261217-133401_nacht2_orakel`

Quelle `gesamtzeit/laeufe/20261217-000211_nacht2_O`, dichte Stände `gesamtzeit/laeufe/20261217-022203_nacht2_S`, Rechner Windows-10-10.0.26300-SP0, Gurobi 10.0.3. Kandidaten: alle Phasenenden (Phase = |S| bearbeitete Szenarien, RLS eine Runde). Orakel = kleinste Gesamtzeit (Wirt + B&C) der ersten Messung; berichtet wird die **Nachmessung** desselben Stands (zweites, unabhängiges B&C). SGM mit Shift 10 s. Verfahren im Kopf von `gesamtzeit/orakel_staende.py`. Die Nachmessungen laufen gemeinsam am Ende, meist bei geringerer Last als die ersten Messungen; diese Verschiebung trifft alle Verfahren gleich. Aussagekräftig ist darum der Unterschied von 2./1. zwischen den Verfahren, nicht sein Absolutwert.

## Prüfungen

- Rückgaben ≠ 0: 0 von 1171
- Nachmessung fehlt: 0
- Nachmessung nicht gelöst (Limit 3600 s): 0

## Orakel je Verfahren

| Arm | Orakel (Nachmessung) | 1. Messung | 2./1. (SGM) | 2./1. je Instanz | Paper-Regel | Orakel / Paper | Phase Orakel / Paper (Median) | Lücke am Orakel-Stand (Median) | Kandidaten / gerechnet |
|---|--:|--:|--:|---|--:|--:|---|--:|---|
| Misch U-B → N2 (0,5 %) | 294 | 285 | 1.031 | 0.92–1.17 | 585 | 0.510 | 6 / 11 | 0.68 % | 927 / 49 |
| Misch U-B → N2 (2 %) | 295 | 281 | 1.046 | 1.00–1.14 | 567 | 0.528 | 5 / 10 | 0.78 % | 1098 / 47 |
| U-B | 295 | 282 | 1.047 | 0.89–1.25 | 564 | 0.532 | 6 / 12 | 0.66 % | 807 / 56 |
| Misch U-B → N2 (1 %) | 299 | 284 | 1.052 | 1.00–1.15 | 560 | 0.542 | 5 / 10 | 0.92 % | 1033 / 46 |
| Misch SU-A → N2 (1 %) | 320 | 319 | 1.004 | 0.89–1.17 | 652 | 0.499 | 7 / 13 | 1.29 % | 1116 / 95 |
| SU-A | 365 | 353 | 1.032 | 0.93–1.21 | 644 | 0.573 | 9 / 15 | 0.74 % | 1069 / 102 |
| Kern-Ridge | 388 | 370 | 1.047 | 0.90–1.21 | 660 | 0.594 | 6 / 12 | 1.26 % | 962 / 66 |
| Netz 2 ohne Attention | 390 | 382 | 1.019 | 0.93–1.19 | 679 | 0.581 | 6 / 12 | 1.65 % | 1064 / 67 |
| Netz 2 alt (E* = 3) | 395 | 386 | 1.024 | 0.93–1.18 | 653 | 0.611 | 6 / 12 | 1.21 % | 1115 / 67 |
| Netz 2 neu | 397 | 382 | 1.038 | 0.92–1.23 | 682 | 0.588 | 6 / 12 | 1.32 % | 1078 / 72 |
| Lbb | 424 | 428 | 0.991 | 0.94–1.11 | 645 | 0.663 | 8 / 14 | 1.19 % | 298 / 158 |
| RLS (veröffentlicht) | 519 | 511 | 1.015 | 0.95–1.17 | 801 | 0.652 | 12 / 18 | 1.99 % | 214 / 202 |

## Vergleich mit Orakel-Wechsel (Nachmessung)

Bester Arm (kleinstes SGM): **Misch U-B → N2 (0,5 %)**. Ausschluss: exakter Wilcoxon einseitig auf log(t + 10), Holm über die Arme, α = 0,05; Vorzeichentest und Bootstrap (95 %) dazu. RLS und Lbb sind Bezüge.

| Arm | SGM (s) | / bester | 95 %-Intervall | schneller als bester | p Wilcoxon (Holm) | p Vorzeichen | Status |
|---|--:|--:|---|--:|--:|--:|---|
| Misch U-B → N2 (0,5 %) | 294 | 1.000 | – | – | – | – | bester |
| Misch U-B → N2 (2 %) | 295 | 1.003 | [0.96; 1.05] | 7/12 | 0.485 (1.000) | 0.806 | Kandidat |
| U-B | 295 | 1.005 | [0.93; 1.09] | 6/12 | 0.604 (1.000) | 0.613 | Kandidat |
| Misch U-B → N2 (1 %) | 299 | 1.017 | [0.97; 1.07] | 5/12 | 0.339 (1.000) | 0.387 | Kandidat |
| Misch SU-A → N2 (1 %) | 320 | 1.087 | [0.98; 1.20] | 4/12 | 0.065 (0.259) | 0.194 | Kandidat |
| SU-A | 365 | 1.233 | [1.10; 1.42] | 1/12 | 0.000 (0.004) | 0.003 | ausgeschlossen |
| Kern-Ridge | 388 | 1.311 | [1.15; 1.50] | 1/12 | 0.001 (0.005) | 0.003 | ausgeschlossen |
| Netz 2 ohne Attention | 390 | 1.317 | [1.14; 1.53] | 2/12 | 0.002 (0.015) | 0.019 | ausgeschlossen |
| Netz 2 alt (E* = 3) | 395 | 1.335 | [1.18; 1.52] | 1/12 | 0.000 (0.004) | 0.003 | ausgeschlossen |
| Netz 2 neu | 397 | 1.340 | [1.16; 1.55] | 2/12 | 0.003 (0.017) | 0.019 | ausgeschlossen |
| Lbb | 424 | 1.430 | [1.21; 1.69] | 1/12 | – | – | Bezug |
| RLS (veröffentlicht) | 519 | 1.742 | [1.51; 1.98] | 1/12 | – | – | Bezug |

Gegen die Bezüge, Paper-Regel und Orakel nebeneinander (SGM-Verhältnis Arm / Bezug, schneller, Wilcoxon zweiseitig):

| Arm | / RLS Paper | / RLS Orakel | schneller (Orakel) | p | / Lbb Paper | / Lbb Orakel | schneller (Orakel) | p |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Misch U-B → N2 (0,5 %) | 0.734 | 0.574 | 11/12 | 0.001 | 0.909 | 0.699 | 11/12 | 0.002 |
| Misch U-B → N2 (2 %) | 0.712 | 0.576 | 12/12 | 0.000 | 0.881 | 0.702 | 11/12 | 0.002 |
| U-B | 0.708 | 0.577 | 11/12 | 0.001 | 0.876 | 0.703 | 10/12 | 0.003 |
| Misch U-B → N2 (1 %) | 0.703 | 0.584 | 12/12 | 0.000 | 0.871 | 0.712 | 11/12 | 0.002 |
| Misch SU-A → N2 (1 %) | 0.817 | 0.624 | 12/12 | 0.000 | 1.011 | 0.761 | 10/12 | 0.007 |
| SU-A | 0.806 | 0.708 | 11/12 | 0.001 | 0.998 | 0.863 | 10/12 | 0.027 |
| Kern-Ridge | 0.826 | 0.752 | 12/12 | 0.000 | 1.023 | 0.917 | 9/12 | 0.092 |
| Netz 2 ohne Attention | 0.849 | 0.756 | 12/12 | 0.000 | 1.052 | 0.921 | 8/12 | 0.064 |
| Netz 2 alt (E* = 3) | 0.818 | 0.766 | 11/12 | 0.001 | 1.013 | 0.934 | 9/12 | 0.092 |
| Netz 2 neu | 0.853 | 0.769 | 11/12 | 0.001 | 1.056 | 0.937 | 8/12 | 0.110 |

## Je Instanz (Orakel-Stand: Phase, Wirt + B&C 1. → 2. Messung)

| Instanz | Netz 2 neu | Netz 2 alt (E* = 3) | Netz 2 ohne Attention | Kern-Ridge | SU-A | U-B | Misch U-B → N2 (1 %) | Misch U-B → N2 (2 %) | Misch U-B → N2 (0,5 %) | Misch SU-A → N2 (1 %) | RLS (veröffentlicht) | Lbb |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| gen201_20_100_50 | P13: 745 → 854 | P8: 709 → 840 | P8: 646 → 767 | P9: 627 → 758 | P16: 846 → 896 | P12: 815 → 874 | P7: 700 → 798 | P13: 699 → 796 | P7: 699 → 817 | P9: 673 → 790 | P17: 683 → 799 | P14: 637 → 707 |
| gen202_20_100_50 | P6: 217 → 233 | P6: 223 → 230 | P6: 221 → 229 | P5: 224 → 237 | P8: 250 → 274 | P5: 206 → 233 | P5: 206 → 209 | P5: 206 → 209 | P5: 212 → 218 | P7: 218 → 224 | P11: 336 → 346 | P7: 277 → 278 |
| gen203_20_100_50 | P6: 305 → 287 | P6: 321 → 303 | P7: 302 → 319 | P7: 339 → 355 | P8: 257 → 310 | P6: 255 → 318 | P6: 275 → 311 | P6: 267 → 289 | P6: 275 → 311 | P7: 348 → 331 | P12: 453 → 469 | P7: 313 → 315 |
| gen204_30_70_50 | P8: 472 → 524 | P6: 416 → 434 | P6: 418 → 431 | P7: 481 → 488 | P8: 355 → 368 | P5: 322 → 336 | P5: 381 → 389 | P5: 381 → 388 | P5: 380 → 351 | P6: 336 → 350 | P12: 563 → 574 | P7: 539 → 515 |
| gen205_30_70_50 | P6: 364 → 371 | P6: 442 → 451 | P6: 461 → 473 | P5: 408 → 429 | P10: 450 → 457 | P5: 293 → 299 | P5: 340 → 351 | P5: 323 → 327 | P5: 292 → 299 | P9: 441 → 445 | P13: 673 → 680 | P8: 468 → 470 |
| gen206_30_70_50 | P7: 428 → 437 | P7: 436 → 446 | P7: 468 → 483 | P7: 419 → 425 | P8: 298 → 302 | P5: 252 → 262 | P4: 255 → 262 | P4: 256 → 262 | P5: 269 → 271 | P6: 310 → 325 | P13: 484 → 490 | P9: 436 → 436 |
| gen207_40_50_50 | P6: 421 → 518 | P5: 447 → 447 | P5: 390 → 398 | P6: 406 → 485 | P10: 409 → 417 | P6: 342 → 343 | P6: 345 → 384 | P6: 344 → 383 | P6: 342 → 343 | P8: 362 → 375 | P11: 564 → 571 | P8: 523 → 489 |
| gen208_40_50_50 | P4: 291 → 301 | P4: 289 → 298 | P4: 290 → 298 | P4: 285 → 290 | P8: 246 → 250 | P4: 174 → 177 | P4: 196 → 198 | P4: 195 → 196 | P4: 172 → 174 | P7: 241 → 245 | P8: 436 → 415 | P6: 314 → 316 |
| gen209_40_50_50 | P5: 480 → 442 | P7: 486 → 553 | P5: 486 → 465 | P7: 461 → 516 | P9: 533 → 498 | P6: 351 → 356 | P6: 415 → 475 | P6: 413 → 473 | P7: 431 → 467 | P8: 506 → 476 | P13: 766 → 766 | P7: 500 → 486 |
| gen210_50_40_50 | P6: 391 → 399 | P5: 415 → 403 | P5: 394 → 402 | P5: 343 → 341 | P9: 301 → 305 | P6: 267 → 237 | P4: 218 → 223 | P4: 218 → 222 | P6: 257 → 260 | P7: 277 → 246 | P12: 545 → 544 | P8: 466 → 439 |
| gen211_50_40_50 | P4: 236 → 237 | P4: 224 → 224 | P3: 252 → 236 | P4: 228 → 229 | P9: 241 → 245 | P3: 147 → 148 | P3: 97 → 98 | P3: 97 → 97 | P3: 97 → 97 | P7: 131 → 132 | P8: 254 → 257 | P5: 287 → 288 |
| gen212_50_40_50 | P6: 484 → 474 | P5: 451 → 421 | P5: 455 → 422 | P4: 398 → 357 | P12: 363 → 360 | P7: 288 → 328 | P6: 332 → 331 | P6: 332 → 331 | P7: 350 → 352 | P8: 283 → 266 | P13: 633 → 600 | P8: 564 → 539 |
