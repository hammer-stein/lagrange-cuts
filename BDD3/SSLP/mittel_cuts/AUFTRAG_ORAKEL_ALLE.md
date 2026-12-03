# Auftrag für Claude auf der WS08: Orakel für alle (SSLP, Szenarienmittel-Cuts Schritt 4b)

Stand 03.12.2026, geschrieben von Claude auf dem Mac des Nutzers. Regeln wie in `netz_sslp/AUFTRAG_IOR.md` (Abschnitt
„Regeln“) und `mittel_cuts/AUFTRAG_BASELINE.md`.
- Umgebung `.venv-g10` (Gurobi 10.0.3), Lizenz über `GRB_LICENSE_FILE` = `C:\Users\ufvsr\Documents\gurobi.lic`.
- Verfahren, Arme und Regeln: `mittel_cuts/PROTOKOLL.md`, Abschnitt „Schritt 4b“.
- Code: `sslp_wirte/lg.py`, `mittel_cuts/orakel.py`, `mittel_cuts/baseline.py`, `mittel_cuts/nacht_4b.py`.

## Ziel

Ein Nachtlauf ohne Zwischenfreigabe; der Nutzer hat ihn vorab freigegeben. Der Treiber `mittel_cuts.nacht_4b` rechnet:
- **Teil A, etwa 4–5 h:** die 4 Testinstanzen mit je 5 Armen (`lg`, λ̄-Arm, Orakel für alle mit σ = 0 / 0,1 / 0,3).
  Danach schreibt er den Bericht `mittel_cuts/laeufe/ERGEBNIS_o4b_teilA.md` und committet Teil A **lokal**.
- **Teil B, etwa 16–20 h, direkt danach:** die 12 Instanzen mit |S| = 200 mit je 3 Armen. Danach schreibt er den
  Gesamtbericht `ERGEBNIS_o4b_gesamt.md` und macht einen zweiten lokalen Commit.

Gesamt etwa 20–25 h. Belegung: bis zu etwa 63 Orakel-Prozesse und 6–12 rechnende Wirte, also fast alle 64
physischen Kerne. **Nichts anderes daneben starten.**

## Phasen

### Phase 0: Stand prüfen (nur lesen)

- `git pull`.
- `.venv-g10\Scripts\python.exe -c "from mittel_cuts.baseline import konfig; print(konfig('lg_sicher_v0.5_b0.2_oa_s0.1', 1))"`
  muss eine Konfiguration mit `'orakel_auswahl': 'alle'` und `'orakel_sigma': 0.1` ausgeben.
- Läuft noch etwas anderes? Sind fast alle physischen Kerne frei und mindestens 32 GB Speicher frei? Wenn nicht: nicht
  starten, sondern melden.

### Phase 1: Rauchtest (etwa 10–20 min)

Aus `BDD3\SSLP`:

```powershell
$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"
.venv-g10\Scripts\python.exe -m mittel_cuts.nacht_4b --nur-a --instanzen-a sslp1_20_100_50 --zeit 120 --pool-a 4 --kein-commit --praefix rauch4b
```

Erwartet:
- Im Treiber-Log steht „Teil A fertig“ ohne „FEHLER“.
- In `mittel_cuts\laeufe\*_rauch4b_A_sslp1_20_100_50\` haben alle 5 Arme die Rückgabe 0.
- `ERGEBNIS_rauch4b_teilA.md` enthält die Tabelle „Robustheit (Schritt 4b …)“.

Danach alle `*rauch4b*`-Ordner und -Dateien in `mittel_cuts\laeufe\` löschen (nicht committen).

**Wenn der Rauchtest so aussieht, ohne Rückfrage mit Phase 2 weitermachen.** Bei einem Fehler nicht starten, sondern
melden.

### Phase 2: Nachtlauf starten

So starten, dass der Lauf unabhängig von deiner Sitzung weiterläuft:

```powershell
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:GRB_LICENSE_FILE="C:\Users\ufvsr\Documents\gurobi.lic"; .venv-g10\Scripts\python.exe -m mittel_cuts.nacht_4b' -WorkingDirectory <Pfad zu BDD3\SSLP>
```

- Fortschritt steht in `mittel_cuts\laeufe\<zeit>_o4b_treiber.log`: Start und Ende je Instanz, Berichte, Commits.
- Verbindung trennen ist in Ordnung, **abmelden beendet den Lauf**; kein Ruhezustand, kein Neustart.
- Bricht ein einzelner Arm ab, läuft der Treiber weiter und vermerkt „FEHLER“ im Log. Nicht selbst neu starten,
  sondern melden.

### Phase 3: Rückgabe

- **Nach Teil A**, sobald im Log „Teil A fertig und lokal committet“ steht: dem Nutzer melden (Rückgaben, Dauer,
  Commit). Pushen nur nach seiner Rückfrage; ein Push stört Teil B nicht.
- **Nach Teil B**, sobald im Log „Teil B fertig und lokal committet“ steht: ebenso melden und nach Rückfrage pushen.
- Schlägt ein Commit des Treibers fehl (steht im Log): die Ordner `mittel_cuts/laeufe/*_o4b_*`, die Berichte
  `ERGEBNIS_o4b_*.md` und das Treiber-Log von Hand committen.

## Regeln (zusätzlich zu `AUFTRAG_IOR.md`)

- Keine Code-Änderungen ohne Rücksprache und keine weiteren Rechenläufe.
- Nur die Dateien des Laufs committen (`*_o4b_*`, `ERGEBNIS_o4b_*.md`, Treiber-Log). Vor jedem Push fragen.
