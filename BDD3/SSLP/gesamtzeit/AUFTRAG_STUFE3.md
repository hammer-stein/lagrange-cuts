# Auftrag für Claude auf der WS08: Nachtkette Gesamtzeit Stufe 3 (Online-Test Ridge, SSLP, |S| = 50)

Stand 10.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“), soweit dieser Auftrag nichts anderes sagt.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Frage, Arme, Ablauf und Vorab-Regeln: `reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe 3“.
- Kette: `gesamtzeit/kette_stufe3.py` (Ablauf im Kopf der Datei).

## Wichtig vorab: kein `git pull` im Arbeitsordner

Auf der WS08 läuft noch der NLrb-Datenlauf (`netz_sslp.nlrb_daten`, Auftrag `netz_sslp/AUFTRAG_NLRB_DATEN.md`), fertig
etwa um 0 Uhr. Er darf keinen neuen Code abbekommen. Darum:
- **kein `git pull`, kein `git checkout`, kein `git merge`** im Arbeitsordner;
- diesen Auftrag und das Kettenskript nur mit `git fetch` und `git show origin/main:…` lesen;
- den Pull macht die Kette selbst, sobald der Datenlauf fertig ist.

## Ziel

Du startest einmal die Kette `kette_stufe3.py` aus einer Kopie außerhalb des Repos. Sie läuft über Nacht ohne Nutzer
und ohne dich:
1. Sie wartet, bis der NLrb-Datenlauf fertig ist (Prüfung alle 5 min).
2. Dann `git pull`.
3. Labels λ_c und Merkmale E3/E7 auf allen NLrb-Zuständen, etwa 2–3 h mit 60 Prozessen.
4. Zwei Ridge-Modelle nur auf NLrb-Daten: NLrb-K7 und NLrb-K37 (Minuten).
5. Stufe 3: 60 Jobs zugleich, etwa 1,5–3 h. Arme: NLrb-Ridge NLrb-K7 (bindend), NLrb-K37 und RLS-K7
   (beschreibend), Lbb, RLS.
6. Bericht und lokaler Commit, **kein Push**.

**Ausweichlauf:** Ist der Datenlauf um 08:00 nicht fertig oder scheitert Schritt 3 oder 4, rechnet die Kette Stufe 3
ohne NLrb-Arme mit RLS-K7 (bindend) und RLS-K37 (beschreibend), Lbb und RLS (48 Jobs). Der Bericht nennt oben den
Grund.

Stand laufend in `gesamtzeit/laeufe/STAND_STUFE3.md`, Ausgaben der Schritte in `gesamtzeit/laeufe/kette_<zeit>/`.

## Phase 0: Stand prüfen (nur lesen)

Aus dem Repo-Ordner (PowerShell):

```powershell
git fetch
git show origin/main:BDD3/SSLP/gesamtzeit/AUFTRAG_STUFE3.md
```

Prüfen:
- Läuft der NLrb-Datenlauf noch? Gemeint ist ein Treiber `netz_sslp.nlrb_daten alle` mit seinen Jobs; nachsehen mit
  `Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Select-Object CommandLine`.
- Welcher Ordner gehört zum Datenlauf? Der neueste Ordner in `BDD3\SSLP\netz_sslp\nlrb_daten\` ohne `rauch` im Namen.
  Wie viele Instanzen haben schon `fertig.json`?
- Läuft sonst nichts Rechenintensives?
- Sind im Arbeitsordner keine geänderten versionierten Dateien (`git status`)? Unversionierte Dateien sind in
  Ordnung.

**Anhalten und melden**, wenn etwas anderes läuft oder versionierte Dateien geändert sind. Dann würde der Pull der
Kette scheitern.

## Phase 1: Kette kopieren und prüfen

```powershell
New-Item -ItemType Directory -Force $env:USERPROFILE\kette_stufe3
cmd /c "git show origin/main:BDD3/SSLP/gesamtzeit/kette_stufe3.py > %USERPROFILE%\kette_stufe3\kette_stufe3.py"
BDD3\SSLP\.venv-g10\Scripts\python.exe -c "import ast,os; ast.parse(open(os.path.expandvars(r'%USERPROFILE%\kette_stufe3\kette_stufe3.py'), encoding='utf-8').read()); print('ok')"
```

`cmd /c` mit `>` kopiert die Datei byte-genau; PowerShells `>` würde sie in UTF-16 umschreiben. Die letzte Zeile muss
`ok` ausgeben.

## Phase 2: Kette starten

`<SSLP>` ist der volle Pfad zu `BDD3\SSLP`, `<DATEN>` der Datenlauf-Ordner aus Phase 0, relativ zu `BDD3\SSLP`, also
`netz_sslp\nlrb_daten\<zeit>`.

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; & "<SSLP>\.venv-g10\Scripts\python.exe" "$env:USERPROFILE\kette_stufe3\kette_stufe3.py" --sslp "<SSLP>" --daten "<DATEN>"'
```

Nach etwa einer Minute prüfen:
- Das Fenster zeigt „Kette gestartet …“ und „Datenlauf …: k/12 Instanzen fertig“.
- `BDD3\SSLP\gesamtzeit\laeufe\STAND_STUFE3.md` enthält dieselben Zeilen.

Dann dem Nutzer melden: Kette läuft, Datenlauf-Ordner, Stand k/12, Frist 08:00. Fertig.

Regeln für den Betrieb:
- **Das Fenster nicht schließen.** Die Verbindung zu trennen ist in Ordnung, **abmelden beendet die Kette** (und den
  Datenlauf). Kein Ruhezustand, kein Neustart.
- Die Kette nicht zweimal starten.
- Keine Code-Änderungen.
- Außer der Kette keine Rechenläufe.

## Morgens: Rückgabe (wenn der Nutzer fragt)

- `STAND_STUFE3.md` lesen. Am Ende steht „Kette fertig; lokaler Commit (kein Push)“ oder ein Fehler.
- Dem Nutzer melden:
  - Haupt- oder Ausweichlauf, und beim Ausweichlauf der Grund;
  - Laufordner;
  - Rückgaben;
  - die Urteile zu G1 und Schaden aus `ERGEBNIS.md`;
  - den Anteil des Vorschlags an der Wirtszeit;
  - den Commit.
- **Pushen nach Rückfrage** (vorher `git pull`).
- Danach die `cuts.npz` unter `gesamtzeit\laeufe\<lauf>\` löschen.
- **Ist die Kette mit einem Fehler stehen geblieben:** melden, nichts selbst neu starten.
