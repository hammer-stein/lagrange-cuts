# Vergleich 20261221-181028_cl_r2

Gurobi 10.0.3, NumPy 2.4.6, Python 3.11.18, 1 Thread je Lauf, 60 parallel, Rechner Windows-10-10.0.26300-SP0. Stufe: r2. Rückgabe ok: 60/60. Höchster Speicher je Lauf: 0 MB.

| Auftrag | ok | Größe | eigen | C&L |
|---|---|---|---|---|
| instance0_30__bbc | True | LP-Schranke | 0.1682322341 | 0.1682322341 |
| | | Optimum, gelöst | 0.21642916, True | 0.21642916, True |
| | | Zeit, B&C-Zeit, Knoten | 110 s, 62 s, 644 | 72 s, 39 s, – |
| instance0_30__lbc | True | Zeit, B&C-Zeit, Knoten | 1966 s, 35 s, 225 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 10, 1.61 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 52 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_30__rstrmip20 | True | Lücke bei 600 s | 10.66 % | 11.26 % |
|  |  | Lücke bei 1800 s | 1.78 % | 1.38 % |
|  |  | Lücke bei 3600 s | 1.62 % | 1.34 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 549.5, 10.663), (2, 890.3, 5.788), (3, 1199.8, 3.469), (4, 1445.7, 2.402), (5, 1580.0, 1.933)] | [(1, 378.9, 11.261), (2, 615.2, 6.639), (3, 832.4, 4.169), (4, 1048.7, 2.814), (5, 1211.7, 2.252)] |
| instance0_50__bbc | True | LP-Schranke | 0.1334277670 | 0.1334277670 |
| | | Optimum, gelöst | 0.18243860, True | 0.18243860, True |
| | | Zeit, B&C-Zeit, Knoten | 217 s, 156 s, 2494 | 165 s, 117 s, – |
| instance0_50__lbc | True | Zeit, B&C-Zeit, Knoten | 3544 s, 106 s, 631 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 24, 2.00 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 88 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_50__rstrmip20 | True | Lücke bei 600 s | – | 15.68 % |
|  |  | Lücke bei 1800 s | 5.04 % | 4.01 % |
|  |  | Lücke bei 3600 s | 2.19 % | 2.52 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 620.4, 15.152), (2, 1004.5, 9.849), (3, 1293.5, 7.655), (4, 1554.1, 5.036), (5, 1811.6, 4.28)] | [(1, 360.8, 15.683), (2, 609.1, 10.774), (3, 877.0, 8.12), (4, 1156.0, 6.273), (5, 1437.3, 4.85)] |
| instance0_70__bbc | True | LP-Schranke | 0.1065466147 | 0.1065466147 |
| | | Optimum, gelöst | 0.15010833, True | 0.15010833, True |
| | | Zeit, B&C-Zeit, Knoten | 280 s, 211 s, 4353 | 213 s, 157 s, – |
| instance0_70__lbc | True | Zeit, B&C-Zeit, Knoten | 3386 s, 122 s, 981 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 26, 2.74 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 151 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_70__rstrmip20 | True | Lücke bei 600 s | – | 18.82 % |
|  |  | Lücke bei 1800 s | 5.34 % | 5.43 % |
|  |  | Lücke bei 3600 s | 3.03 % | 2.92 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 644.5, 19.062), (2, 893.1, 13.284), (3, 1161.3, 10.601), (4, 1405.8, 8.142), (5, 1577.6, 6.29)] | [(1, 562.1, 18.825), (2, 764.9, 13.423), (3, 960.2, 10.421), (4, 1197.0, 8.527), (5, 1441.6, 6.641)] |
| instance0_90__bbc | True | LP-Schranke | 0.0837756102 | 0.0837756102 |
| | | Optimum, gelöst | 0.12148547, True | 0.12148547, True |
| | | Zeit, B&C-Zeit, Knoten | 223 s, 144 s, 2533 | 179 s, 116 s, – |
| instance0_90__lbc | True | Zeit, B&C-Zeit, Knoten | 2874 s, 99 s, 1075 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 25, 3.51 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 177 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance0_90__rstrmip20 | True | Lücke bei 600 s | 22.35 % | 22.13 % |
|  |  | Lücke bei 1800 s | 6.99 % | 6.05 % |
|  |  | Lücke bei 3600 s | 3.01 % | 3.44 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 586.5, 22.35), (2, 874.4, 15.603), (3, 1161.7, 11.668), (4, 1427.3, 10.459), (5, 1583.0, 8.704)] | [(1, 426.9, 22.131), (2, 683.7, 16.256), (3, 883.1, 12.324), (4, 1136.8, 10.289), (5, 1380.0, 8.178)] |
| instance1_30__bbc | True | LP-Schranke | 0.1613420147 | 0.1613420147 |
| | | Optimum, gelöst | 0.20712105, True | 0.20712105, True |
| | | Zeit, B&C-Zeit, Knoten | 94 s, 55 s, 692 | 81 s, 51 s, – |
| instance1_30__lbc | True | Zeit, B&C-Zeit, Knoten | 1481 s, 26 s, 261 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 14, 1.47 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 39 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance1_30__rstrmip20 | True | Lücke bei 600 s | 9.51 % | 5.27 % |
|  |  | Lücke bei 1800 s | 1.57 % | 1.58 % |
|  |  | Lücke bei 3600 s | 1.57 % | 1.58 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 439.4, 9.505), (2, 675.0, 4.85), (3, 846.3, 2.909), (4, 976.7, 2.308), (5, 1059.4, 1.883)] | [(1, 355.3, 9.511), (2, 567.7, 5.271), (3, 731.3, 3.35), (4, 836.5, 2.47), (5, 903.7, 2.047)] |
| instance1_50__bbc | True | LP-Schranke | 0.1254328909 | 0.1254328909 |
| | | Optimum, gelöst | 0.17551246, True | 0.17551246, True |
| | | Zeit, B&C-Zeit, Knoten | 240 s, 187 s, 3594 | 215 s, 173 s, – |
| instance1_50__lbc | True | Zeit, B&C-Zeit, Knoten | 2315 s, 77 s, 1480 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 15, 5.50 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 107 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance1_50__rstrmip20 | True | Lücke bei 600 s | 14.47 % | 15.22 % |
|  |  | Lücke bei 1800 s | 5.98 % | 6.08 % |
|  |  | Lücke bei 3600 s | 5.25 % | 5.26 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 515.3, 14.472), (2, 831.4, 10.427), (3, 1133.8, 8.376), (4, 1370.5, 7.215), (5, 1524.0, 6.419)] | [(1, 408.7, 15.218), (2, 742.4, 10.729), (3, 1097.8, 8.908), (4, 1377.0, 7.727), (5, 1674.7, 6.742)] |
| instance1_70__bbc | True | LP-Schranke | 0.0970743507 | 0.0970743507 |
| | | Optimum, gelöst | 0.13595945, True | 0.13595945, True |
| | | Zeit, B&C-Zeit, Knoten | 194 s, 140 s, 2842 | 162 s, 110 s, – |
| instance1_70__lbc | True | Zeit, B&C-Zeit, Knoten | 2518 s, 78 s, 993 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 21, 2.66 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 90 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance1_70__rstrmip20 | True | Lücke bei 600 s | 17.40 % | 12.57 % |
|  |  | Lücke bei 1800 s | 3.72 % | 3.26 % |
|  |  | Lücke bei 3600 s | 2.43 % | 2.87 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 475.7, 17.405), (2, 742.0, 12.376), (3, 965.4, 8.576), (4, 1163.6, 6.609), (5, 1385.3, 5.435)] | [(1, 332.4, 18.041), (2, 539.8, 12.573), (3, 752.1, 8.501), (4, 908.4, 6.604), (5, 1048.4, 5.349)] |
| instance1_90__bbc | True | LP-Schranke | 0.0746425112 | 0.0746425112 |
| | | Optimum, gelöst | 0.11335257, True | 0.11335257, True |
| | | Zeit, B&C-Zeit, Knoten | 251 s, 177 s, 3514 | 213 s, 155 s, – |
| instance1_90__lbc | True | Zeit, B&C-Zeit, Knoten | 2972 s, 205 s, 3222 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 26, 4.90 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 224 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance1_90__rstrmip20 | True | Lücke bei 600 s | 22.78 % | 16.72 % |
|  |  | Lücke bei 1800 s | 7.13 % | 6.37 % |
|  |  | Lücke bei 3600 s | 4.81 % | 5.49 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 461.1, 22.782), (2, 718.5, 16.813), (3, 912.0, 13.301), (4, 1111.4, 10.678), (5, 1299.7, 9.746)] | [(1, 318.3, 22.904), (2, 495.3, 16.724), (3, 649.7, 13.466), (4, 773.3, 11.413), (5, 936.7, 9.619)] |
| instance2_30__bbc | True | LP-Schranke | 0.1703622425 | 0.1703622425 |
| | | Optimum, gelöst | 0.21975323, True | 0.21975323, True |
| | | Zeit, B&C-Zeit, Knoten | 128 s, 87 s, 1014 | 108 s, 75 s, – |
| instance2_30__lbc | True | Zeit, B&C-Zeit, Knoten | 1614 s, 17 s, 262 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 11, 1.17 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 22 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance2_30__rstrmip20 | True | Lücke bei 600 s | 9.78 % | 5.82 % |
|  |  | Lücke bei 1800 s | 0.76 % | 1.00 % |
|  |  | Lücke bei 3600 s | 0.76 % | 1.00 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 495.1, 9.777), (2, 779.5, 5.529), (3, 993.4, 3.363), (4, 1142.3, 2.235), (5, 1324.3, 1.665)] | [(1, 274.4, 9.96), (2, 454.4, 5.819), (3, 607.5, 3.474), (4, 730.9, 2.608), (5, 836.6, 1.903)] |
| instance2_50__bbc | True | LP-Schranke | 0.1347198313 | 0.1347198313 |
| | | Optimum, gelöst | 0.18459193, True | 0.18459193, True |
| | | Zeit, B&C-Zeit, Knoten | 204 s, 155 s, 2308 | 118 s, 78 s, – |
| instance2_50__lbc | True | Zeit, B&C-Zeit, Knoten | 2106 s, 40 s, 589 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 21, 2.18 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 32 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance2_50__rstrmip20 | True | Lücke bei 600 s | 14.87 % | 9.01 % |
|  |  | Lücke bei 1800 s | 3.66 % | 2.72 % |
|  |  | Lücke bei 3600 s | 2.00 % | 2.17 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 517.0, 14.87), (2, 764.8, 8.598), (3, 1036.7, 6.197), (4, 1336.2, 4.922), (5, 1531.0, 4.178)] | [(1, 301.5, 14.803), (2, 491.2, 9.013), (3, 684.3, 6.441), (4, 910.7, 4.758), (5, 1098.6, 3.91)] |
| instance2_70__bbc | True | LP-Schranke | 0.1078191448 | 0.1078191448 |
| | | Optimum, gelöst | 0.15145153, True | 0.15145153, True |
| | | Zeit, B&C-Zeit, Knoten | 179 s, 125 s, 1130 | 142 s, 97 s, – |
| instance2_70__lbc | True | Zeit, B&C-Zeit, Knoten | 2571 s, 57 s, 610 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 30, 1.84 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 86 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance2_70__rstrmip20 | True | Lücke bei 600 s | 17.44 % | 11.70 % |
|  |  | Lücke bei 1800 s | 2.84 % | 2.27 % |
|  |  | Lücke bei 3600 s | 2.02 % | 1.88 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 502.9, 17.436), (2, 753.2, 12.64), (3, 956.4, 8.906), (4, 1128.9, 6.302), (5, 1311.3, 4.957)] | [(1, 355.2, 17.283), (2, 542.2, 11.702), (3, 689.5, 8.192), (4, 813.0, 6.065), (5, 957.8, 4.954)] |
| instance2_90__bbc | True | LP-Schranke | 0.0851077233 | 0.0851077233 |
| | | Optimum, gelöst | 0.12702685, True | 0.12702685, True |
| | | Zeit, B&C-Zeit, Knoten | 246 s, 183 s, 3754 | 170 s, 118 s, – |
| instance2_90__lbc | True | Zeit, B&C-Zeit, Knoten | 2768 s, 62 s, 1070 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 32, 4.56 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 141 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance2_90__rstrmip20 | True | Lücke bei 600 s | 24.59 % | 17.66 % |
|  |  | Lücke bei 1800 s | 6.38 % | 5.94 % |
|  |  | Lücke bei 3600 s | 4.34 % | 4.94 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 464.0, 24.593), (2, 785.2, 18.412), (3, 982.2, 14.026), (4, 1202.6, 11.596), (5, 1391.7, 9.804)] | [(1, 304.2, 24.305), (2, 518.6, 17.656), (3, 655.7, 13.904), (4, 794.5, 11.391), (5, 930.9, 9.568)] |
| instance3_30__bbc | True | LP-Schranke | 0.1669306140 | 0.1669306140 |
| | | Optimum, gelöst | 0.21576913, True | 0.21576913, True |
| | | Zeit, B&C-Zeit, Knoten | 132 s, 92 s, 811 | 126 s, 93 s, – |
| instance3_30__lbc | True | Zeit, B&C-Zeit, Knoten | 1648 s, 30 s, 270 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 11, 1.62 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 33 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance3_30__rstrmip20 | True | Lücke bei 600 s | 9.73 % | 5.21 % |
|  |  | Lücke bei 1800 s | 1.63 % | 1.84 % |
|  |  | Lücke bei 3600 s | 1.63 % | 1.84 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 509.6, 9.728), (2, 772.8, 5.3), (3, 1007.9, 3.309), (4, 1209.3, 2.703), (5, 1310.3, 2.318)] | [(1, 322.6, 9.699), (2, 522.8, 5.21), (3, 685.7, 3.493), (4, 763.9, 2.916), (5, 838.6, 2.509)] |
| instance3_50__bbc | True | LP-Schranke | 0.1310239240 | 0.1310239240 |
| | | Optimum, gelöst | 0.17671154, True | 0.17671154, True |
| | | Zeit, B&C-Zeit, Knoten | 137 s, 77 s, 744 | 91 s, 42 s, – |
| instance3_50__lbc | True | Zeit, B&C-Zeit, Knoten | 2295 s, 18 s, 161 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 18, 0.70 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 8 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance3_50__rstrmip20 | True | Lücke bei 600 s | 11.18 % | 12.58 % |
|  |  | Lücke bei 1800 s | 2.71 % | 2.45 % |
|  |  | Lücke bei 3600 s | 0.59 % | 0.83 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 569.5, 11.177), (2, 906.6, 6.732), (3, 1266.7, 4.504), (4, 1490.5, 3.394), (5, 1737.4, 2.712)] | [(1, 399.1, 12.581), (2, 625.2, 7.941), (3, 921.4, 5.395), (4, 1231.2, 3.808), (5, 1488.9, 3.012)] |
| instance3_70__bbc | True | LP-Schranke | 0.1035330214 | 0.1035330214 |
| | | Optimum, gelöst | 0.14455815, True | 0.14455815, True |
| | | Zeit, B&C-Zeit, Knoten | 178 s, 115 s, 1466 | 168 s, 114 s, – |
| instance3_70__lbc | True | Zeit, B&C-Zeit, Knoten | 2490 s, 62 s, 773 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 22, 2.13 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 87 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance3_70__rstrmip20 | True | Lücke bei 600 s | 17.92 % | 12.63 % |
|  |  | Lücke bei 1800 s | 3.63 % | 2.99 % |
|  |  | Lücke bei 3600 s | 2.72 % | 2.62 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 543.4, 17.916), (2, 748.3, 12.337), (3, 991.9, 8.795), (4, 1232.4, 6.977), (5, 1407.9, 5.115)] | [(1, 377.8, 18.208), (2, 560.8, 12.634), (3, 729.6, 9.203), (4, 912.3, 6.369), (5, 1107.5, 4.886)] |
| instance3_90__bbc | True | LP-Schranke | 0.0802637560 | 0.0802637560 |
| | | Optimum, gelöst | 0.12052335, True | 0.12052335, True |
| | | Zeit, B&C-Zeit, Knoten | 306 s, 235 s, 5178 | 292 s, 232 s, – |
| instance3_90__lbc | True | Zeit, B&C-Zeit, Knoten | 2389 s, 128 s, 2019 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 22, 5.58 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 233 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance3_90__rstrmip20 | True | Lücke bei 600 s | 22.39 % | 17.50 % |
|  |  | Lücke bei 1800 s | 7.21 % | 7.64 % |
|  |  | Lücke bei 3600 s | 5.85 % | 5.90 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 503.6, 22.385), (2, 738.9, 16.484), (3, 1010.5, 12.91), (4, 1251.6, 10.315), (5, 1420.5, 8.887)] | [(1, 349.8, 23.198), (2, 519.9, 17.504), (3, 818.8, 13.546), (4, 1028.7, 11.271), (5, 1201.4, 9.623)] |
| instance4_30__bbc | True | LP-Schranke | 0.1686638371 | 0.1686638371 |
| | | Optimum, gelöst | 0.21869456, True | 0.21869456, True |
| | | Zeit, B&C-Zeit, Knoten | 132 s, 88 s, 983 | 103 s, 67 s, – |
| instance4_30__lbc | True | Zeit, B&C-Zeit, Knoten | 1953 s, 29 s, 402 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 11, 2.20 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 27 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance4_30__rstrmip20 | True | Lücke bei 600 s | – | 11.73 % |
|  |  | Lücke bei 1800 s | 3.10 % | 2.12 % |
|  |  | Lücke bei 3600 s | 2.20 % | 2.12 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 710.0, 11.454), (2, 1091.6, 6.747), (3, 1376.7, 4.491), (4, 1560.1, 3.609), (5, 1722.5, 3.103)] | [(1, 401.7, 11.726), (2, 658.8, 6.014), (3, 934.2, 4.148), (4, 1143.5, 3.068), (5, 1294.3, 2.746)] |
| instance4_50__bbc | True | LP-Schranke | 0.1314699813 | 0.1314699813 |
| | | Optimum, gelöst | 0.18625869, True | 0.18625869, True |
| | | Zeit, B&C-Zeit, Knoten | 193 s, 139 s, 3378 | 219 s, 174 s, – |
| instance4_50__lbc | True | Zeit, B&C-Zeit, Knoten | 3155 s, 133 s, 1843 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 26, 4.91 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.01 %, 103 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance4_50__rstrmip20 | True | Lücke bei 600 s | – | 18.33 % |
|  |  | Lücke bei 1800 s | 7.85 % | 6.97 % |
|  |  | Lücke bei 3600 s | 5.06 % | 5.09 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 659.1, 17.189), (2, 1012.2, 12.103), (3, 1408.0, 9.316), (4, 1670.3, 7.847), (5, 1886.0, 6.594)] | [(1, 445.0, 18.334), (2, 704.4, 12.358), (3, 1043.2, 9.483), (4, 1383.9, 8.238), (5, 1685.8, 6.97)] |
| instance4_70__bbc | True | LP-Schranke | 0.1034274480 | 0.1034274480 |
| | | Optimum, gelöst | 0.14717110, True | 0.14717110, True |
| | | Zeit, B&C-Zeit, Knoten | 181 s, 119 s, 1311 | 136 s, 82 s, – |
| instance4_70__lbc | True | Zeit, B&C-Zeit, Knoten | 3059 s, 107 s, 849 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 26, 1.41 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 74 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance4_70__rstrmip20 | True | Lücke bei 600 s | – | 20.17 % |
|  |  | Lücke bei 1800 s | 4.91 % | 3.81 % |
|  |  | Lücke bei 3600 s | 1.28 % | 1.40 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 619.7, 19.111), (2, 915.5, 13.671), (3, 1171.0, 9.204), (4, 1386.2, 7.412), (5, 1534.3, 5.946)] | [(1, 437.3, 20.171), (2, 669.6, 13.8), (3, 867.7, 9.814), (4, 1053.9, 7.363), (5, 1278.5, 5.858)] |
| instance4_90__bbc | True | LP-Schranke | 0.0810725518 | 0.0810725518 |
| | | Optimum, gelöst | 0.12243414, True | 0.12243414, True |
| | | Zeit, B&C-Zeit, Knoten | 252 s, 181 s, 6336 | 295 s, 235 s, – |
| instance4_90__lbc | True | Zeit, B&C-Zeit, Knoten | 3317 s, 157 s, 1680 | Ø 2333, 71, 1231 (Tab. 4) |
| | | Runden bis Frühabbruch, Lücke danach | 28, 4.57 % | – |
| | | Tab. 5: gelöst, Lücke, B&C-Zeit | True, 0.00 %, 207 s | Ø 2385, 71, 4236 (Tab. 5) |
| instance4_90__rstrmip20 | True | Lücke bei 600 s | – | 26.10 % |
|  |  | Lücke bei 1800 s | 9.70 % | 7.99 % |
|  |  | Lücke bei 3600 s | 4.26 % | 4.80 % |
| | | erste Runden (Runde, s, Lücke %) | [(1, 620.9, 25.335), (2, 1000.3, 18.036), (3, 1226.0, 13.616), (4, 1461.2, 11.018), (5, 1637.5, 9.702)] | [(1, 430.6, 26.097), (2, 698.6, 19.24), (3, 866.7, 14.781), (4, 1096.5, 11.984), (5, 1301.4, 10.058)] |

## Tabellen (Mittel über die Instanzen dieser Suite)

| Größe | eigen | C&L (gleiche Instanzen) | C&L Paper (20) |
|---|---|---|---|
| Tab. 1 nach RstrMIP K = 20, 60 min, min / max / Ø | 0.6 / 5.9 / 2.8 % (20) | 0.8 / 5.9 / 3.0 % | 0,8 / 5,9 / 3,0 % |
| Tab. 4 BBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 20/20, 194 s, 136 s, 2454 | 20/20, 163 s, –, – | 20/20, 163 s, 116 s, 3348 |
| Tab. 4 LBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 20/20, 2521 s, 79 s, 970 | – | 20/20, 2333 s, 71 s, 1231 |
| Tab. 5 LBC gelöst, Ø Zeit, Ø B&C-Zeit, Ø Knoten | 20/20, 2541 s, 99 s, 1678 | – | 20/20, 2385 s, 71 s, 4236 |

## Regel

- (a) Modell gleich (LP-Schranke rel. ≤ 1e-06, Optimum rel. ≤ 0.0001, gelöst) in 20/20: **erfüllt**
- (b) Tab. 1: Lücke nach 60 min je Instanz ≤ C&L + 1.5 pp und im Mittel ≤ C&L + 1.0 pp (Mittel eigen 2.83 % gegen C&L 3.00 %): **erfüllt**
- (c) Tab. 4: LBC löst 20/20, BBC 20/20, Ø-Zeit LBC/BBC ≥ 3 (eigen 13.0; C&L 14,3): **erfüllt**
- Tab. 5 (Befund): LBC ohne Presolve/Cuts gelöst 20/20 (C&L 20/20)
- **Replikation bestanden** (a ∧ b ∧ c)
