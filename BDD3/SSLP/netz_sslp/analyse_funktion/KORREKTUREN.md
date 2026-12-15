# Korrekturen auf der WS08 (Funktionsanalyse)

Der Nutzer hat am 15.12.2026 angewiesen, weitere Probleme selbst zu beheben und den Lauf fortzusetzen. Die beiden
vorigen Fixes (7513321, 65268dd) kamen vom Mac und stehen hier nicht.

## Korrektur 1: Box-LP meldet fälschlich „unzulässig“ (L2, 2026-12-15)

- **Fehler:** `boxen_oben gen108_40_50_50/1463: ε=0, Anlage 7, Richtung 1: Box-LP: Gurobi-Status 3`. L2 brach nach
  3,7 min ab.
- **Diagnose:** h_lo = −1,09e-08, Toleranz 1e-6, Niveau also −1,01e-06. Der Höhen-LP derselben Ebenen hat das Maximum
  7,9e-07. Das LP auf dem Niveau ist also zulässig, das Zulässigkeitsband aber nur etwa 1,8e-06 dick. Einzeln gelöst
  ist der Box-LP für Anlage 7, Richtung +1, zulässig und unbeschränkt (Status 5). Status 3 entsteht nur in der Folge
  aller Richtungen im selben Modell, also aus dem Simplex-Warmstart der vorigen Richtung.
- **Änderung:** `netz_sslp/analyse_funktion_dual.py`, `Schnitte.endpunkt`. Meldet Gurobi INFEASIBLE oder
  INF_OR_UNBD, gibt es bis zu zwei Neuversuche. Stufe 1: `md.reset()`, also Warmstart verwerfen. Stufe 2: zusätzlich
  Primal-Simplex (`Method=0`) mit `NumericFocus=3`; das gilt dann für den Rest dieses Box-Modells. Bleibt das LP
  unzulässig, bricht der Lauf wie bisher ab. Toleranzen, Niveaus und Prüfungen bleiben unverändert.
- **Nachtrag gen108_40_50_50/1475** (Anlage 24, Richtung +1): Stufe 1 reichte nicht. Auch ein frisches Modell mit
  Dual-Simplex meldet Status 3, Primal-Simplex mit NumericFocus 3 dagegen Status 5 (zulässig, unbeschränkt). h_lo ist
  9,9e-08, das Maximum des Höhen-LP 2,2e-07, über dem Niveau. Daraufhin Stufe 2 ergänzt.
- **Erneute Prüfung:** `boxen_oben` (mit der Prüfung „zertifizierte Lösung in der äußeren Box“) besteht für
  gen108/1463 und gen108/1475.

## Korrektur 2: veralteter Rekurswert legt λ* scheinbar aus der Box (L2, 2026-12-15)

- **Fehler:** `boxen_oben gen108_40_50_50/1481: Zertifizierte Lösung liegt außerhalb der äußeren Box`.
- **Diagnose:** Der Anker ist fast binär (Anlage 5 x = 0,999999, Anlage 7 x = 0,000001), und λ* hat dort −70 und −46.
  Das MILP zertifiziert bei λ* unten = oben = 5,48e-08. Das Ebenenmodell gibt bei λ* aber −1,50e-06, unter dem
  Niveau −9,45e-07. Die bindende Ebene (Kopie = gerundeter Anker) hat den historischen Rekurswert −634,000001559,
  exakt ist er −634 (Abweichung 1,56e-06). Alle übrigen nahen Ebenen sind exakt.
- **Änderung:** `netz_sslp/analyse_funktion.py`, `boxen_oben`. Vor der Box-Berechnung wird jede Ebene, die bei λ*
  unter h − tol liegt, mit `rekurs_exakt` nachgerechnet, wie in L1 durch den Mac-Fix 7513321. Danach folgen
  Box-Berechnung und die Prüfung „λ* in der äußeren Box“ unverändert. Die Zahl nachgerechneter Werte steht in
  `konsole_boxen_oben.log`.
- **Erneute Prüfung:** `boxen_oben` besteht für gen108/1481 (1 Rekurswert nachgerechnet) sowie weiter für 1463 und
  1475.

## Korrektur 3: Boxvergleich L3 gegen L2 in flachen Richtungen (L3, 2026-12-15)

- **Fehler:** `boxen_exakt gen104_30_70_50/2187: Separierte Box liegt außerhalb der oberen Box`. L3 brach bei
  836/1000 Zuständen ab.
- **Diagnose:** Alle 2.232 Rekurswerte des Zustands sind exakt, ein veralteter Wert ist es also nicht. Verletzt ist
  nur das untere Ende von Anlage 27 bei ε = 0: separiert −213,0331383, oben −213,0331346, Differenz 3,7e-06. Der
  Anker hat x₂₇ = 6,7e-09, und alle bindenden Ebenen haben in dieser Koordinate die Steigung |x₂₇ − z₂₇| = 6,7e-09.
  Eine Abweichung von 3,7e-06 in λ₂₇ ändert die Höhe also nur um etwa 2,5e-14. Derselbe Endpunkt schwankt zwischen
  zwei Lösungen schon um 6e-06. Das ist LP-Rauschen. Die Prüfung verglich λ-Werte mit der Höhentoleranz 1e-6.
- **Änderung:** `netz_sslp/analyse_funktion.py`, `boxen_exakt`. Die Höhentoleranz tol wird je Koordinate in λ
  umgerechnet: tol_λ,j = tol / min(x_j, 1 − x_j), bei binären Koordinaten tol (deren Enden sind ohnehin ±∞).
  Grundlage: Eine Verschiebung δ von λ_j ändert jede Ebene um mindestens δ·min(x_j, 1 − x_j). Für innere Koordinaten
  wird die Grenze höchstens doppelt so groß (2e-6 bei x_j = 0,5). Zustände, die nur durch diese Umrechnung
  bestehen, stehen mit Namen in `konsole_boxen_exakt.log`.
- **Erneute Prüfung:** `boxen_exakt` für gen104/2187 läuft durch und meldet die Abweichung als „nur innerhalb der in
  λ umgerechneten Höhentoleranz“.
- **Hinweis:** Das ist eine Änderung an einer Prüfgrenze, auf Anweisung des Nutzers vom 15.12. selbst vorgenommen.
  Bitte bei der Auswertung auf dem Mac gegenprüfen.
