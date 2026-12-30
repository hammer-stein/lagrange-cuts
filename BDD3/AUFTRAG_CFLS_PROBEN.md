# Auftrag für Claude auf der WS08: CFL-S, Auswertung der Wechselregel B (31.12.2026)

Geschrieben von Claude auf dem Mac. Regel: `WECHSELREGEL_B.md` (vor den Ergebnissen festgelegt, nicht ändern).
**Erst starten, wenn der Hauptlauf aus `AUFTRAG_CFLS_TEIL2.md` fertig ist** (`$S\bericht.json` ist da, kein Python-Prozess
läuft mehr). Die Proben brauchen den Rechner allein, sonst passen ihre Zeiten nicht zu den gespeicherten Wurzelzeiten.

Neue Wurzeln werden nicht gerechnet. Gelesen werden `cuts.npz`, `wurzel.json` und `ergebnis.json` der Läufe, geschrieben
wird nur unter `$S\proben_B\` und `$S\bericht_proben_<Stufe>.json`. In den Laufordnern nichts ändern und nichts löschen.
`netz_sslp\paket_c.py` ist unverändert, der eingefrorene Hauptlauf bleibt gültig.

Der Stand bringt nur neue Dateien und Texte. Ein `git pull` während des Hauptlaufs (etwa um Zwischenstände zu pushen)
ändert also keinen Code, den der Lauf benutzt.

| Schritt | Umfang | Dauer bei 32 Prozessen (Schätzung) |
|---|---|---|
| Tests, Plan | – | 5 min |
| S3 | 32 Aufträge (16 Instanzen × RLS\*, NLrb Saat 1) | 0,5–1 h |
| Hauptlauf | 128 Aufträge (32 Instanzen × RLS\*, NLrb Saat 1–3) | 1–2 h bei Wurzeln wie in Teil 1, sonst entsprechend mehr |

Die Obergrenze aus den echten Wurzelzeiten nennt `plan` vor dem Rechnen (alle Proben gescheitert). Je Auftrag sind die
Proben zusammen höchstens so lang wie die Wurzel bis zum Paper-Stand.

```powershell
cd C:\Users\ufvsr\Documents\lagrange-cuts\BDD3\CFLS
$G = "..\SSLP\.venv-g10\Scripts\python.exe"
$env:GRB_LICENSE_FILE = "C:\Users\ufvsr\Documents\gurobi.lic"
$env:PYTHONUTF8 = "1"
$S = "ergebnisse\<Suite aus Teil 2>"
Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='gurobi_cl.exe'" | Select ProcessId, CreationDate, CommandLine
git pull --ff-only
& $G -m pytest -q tests
& $G ..\SSLP\netz_sslp\proben.py plan cfls.paket_c $S S3
& $G ..\SSLP\netz_sslp\proben.py plan cfls.paket_c $S H
Start-Process cmd -ArgumentList "/c $G ..\SSLP\netz_sslp\proben.py rechnen cfls.paket_c $S S3 --parallel 32 > $S\konsole_proben_S3.log 2>&1 && $G ..\SSLP\netz_sslp\proben.py rechnen cfls.paket_c $S H --parallel 32 > $S\konsole_proben_H.log 2>&1" -WorkingDirectory $PWD
```

- Ein Abbruch wird mit demselben Befehl fortgesetzt; fertige Aufträge (`proben.json`) bleiben.
- Hielt der Hauptlauf nach S3 an, nur S3 auswerten.
- Zeigt `plan` für den Hauptlauf mehr als 12 h, vor dem Start dem Nutzer melden.
- **Kontrolle:** Je Auftrag wird auch das B&C am Paper-Stand wiederholt. `Kontrolle B&C hier/Lauf` ist das Verhältnis der
  Zeiten bei gleicher Knotenzahl. Liegt der Median außerhalb 0,7–1,3, liefen die Proben unter anderen Bedingungen als der
  Lauf (auf SSLP kam das schon vor, Faktor 2): im Bericht nennen, nichts umrechnen.

**Bericht:** die Zeilen `REGEL B …` für S3 und Hauptlauf mit beiden Bezügen (RLS\* mit B, RLS\* mit veröffentlichter
Regel), unverträgliche Schranken, Kontrolle. S3 ist keine unabhängige Prüfung (6 der 16 Instanzen dienten zur Auswahl der
Regel), der Hauptlauf schon. Für Commit und Push gilt `AUFTRAG_CFLS_TEIL2.md`.
