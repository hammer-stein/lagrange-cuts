# Orakel-Labels λ* auf einem anderen Rechner

Stand 26.11.2026. Zielrechner: Windows-Arbeitsstation am IOR, Zugang per Remote Desktop (Windows App). Die Befehle
unten sind für die Windows-Eingabeaufforderung (PowerShell); unter Linux/macOS gelten sie sinngemäß
(`.venv-g10/bin/python` statt `.venv-g10\Scripts\python.exe`).

Skripte: `netz_sslp/orakel_labels.py` (Labels) und `netz_sslp/spann_tests.py` (Tests danach), Beschreibung jeweils im Kopf der Datei; Start: `netz_sslp/start_orakel.py`. Das Paket
enthält nur, was der Lauf braucht: den Nachbau `sslp_wirte/`, `vorversuch_netz/erfassung.py`, die Erfassungsdaten
`vorversuch_netz/daten_v2/*.npz` (Fassung 2, 20 Trainingsinstanzen, 15.467 Separationen mit Cut) und die 8
C&L-Trainingsinstanzen (`daten/chen_luedtke/Instances/sslp/`). Die `gen…`-Instanzen erzeugt der Code aus dem Seed.
Die C&L-Instanzdateien sind nur für den eigenen Gebrauch bestimmt, nicht weitergeben.

## Übertragen

`orakel_paket.zip` vom Mac auf den Rechner bringen, z. B. über einen in der Windows App freigegebenen Mac-Ordner
(Verbindung bearbeiten → Ordner) oder über einen Cloud-Speicher der Uni. Dann entpacken (Rechtsklick → Alle
extrahieren) und in PowerShell in den Ordner `SSLP` wechseln.

## Einrichten (ohne Administratorrechte)

Gurobi **10.0.3** verwenden (Gurobi 13 verzerrt C&L RstrMIP auf SSLP); das braucht **Python 3.11**. Lizenz: eigene
Gurobi-Lizenz des Rechners (nicht `~/gurobi.lic` vom Mac kopieren), Datei `gurobi.lic` in `C:\Users\<Name>\`.

uv installieren (einmal; danach PowerShell neu öffnen):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Python 3.11 und die Umgebung anlegen:

```powershell
uv venv --python 3.11 .venv-g10
```

```powershell
uv pip install --python .venv-g10 -r netz_sslp\requirements-g10.txt
```

Ist das Ausführen von Skripten gesperrt, geht Python 3.11 auch über den Installer von python.org („Install for me
only“, ohne Administratorrechte), dann `py -3.11 -m venv .venv-g10` und
`.venv-g10\Scripts\python.exe -m pip install -r netz_sslp\requirements-g10.txt`.

## 1. Umgebung prüfen (wenige Sekunden)

```powershell
.venv-g10\Scripts\python.exe -m netz_sslp.orakel_labels einheit --name sslp2_20_100_50 --idx "[100, 400]" --aus rauch.npz --budget 60
```

```powershell
.venv-g10\Scripts\python.exe -c "import numpy as np; r=np.load('rauch.npz'); print(r['milps'], r['h'].round(2), r['grund'])"
```

Auf dem Mac (Gurobi 10.0.3, 1 Thread) ergab das MILPs [40 35], h [156.29 28.06], grund delta delta. Kleine
Abweichungen sind möglich (Gleichstände im MILP), große deuten auf eine andere Gurobi-Fassung.

## 2. Kostenmessung (Stichprobe, 100 Separationen je Variante)

`--parallel` = Zahl der Kerne, die genutzt werden dürfen (jede Einheit rechnet mit 1 Thread). Die Kernzahl zeigt der
Task-Manager (Leistung → CPU → Logische Prozessoren); einen oder zwei für die Bedienung frei lassen.

```powershell
.venv-g10\Scripts\python.exe netz_sslp\start_orakel.py probe --parallel 16
```

Drei Varianten auf derselben Stichprobe, alle mit δ = 0,001: die Hauptvariante (ganzer Raum wie C&L `IterativeLag`
mit Level-Schritt, α = 10·‖c‖₁) und zum Vergleich α = 1 (Paper) sowie der erfasste Spann wie C&L `IterRstrLag`
(α = 1). Tabelle danach:

```powershell
.venv-g10\Scripts\python.exe -m netz_sslp.orakel_labels bericht
```

Zu prüfen: Zeit je Separation (Hochrechnung), Anteil „zeit“ (Budget 120 s zu knapp?), Hauptvariante erreicht δ und
h* ≥ h bei α = 1.

## 3. Volllauf (α = 10·‖c‖₁, Beschluss 26.11.2026)

```powershell
.venv-g10\Scripts\python.exe netz_sslp\start_orakel.py alle --parallel 16
```

Arbeitseinheiten zu je 100 Separationen (rund 160), fertige werden beim Neustart übersprungen: Nach einem Abbruch
denselben Befehl einfach noch einmal starten. Ausgabe: `netz_sslp\orakel_labels\voll_ac10_d0.001\*.npz`, Protokoll
`netz_sslp\orakel_labels\<modus>.log`.

## 4. Spann-Tests (nach dem Volllauf)

Skript `netz_sslp/spann_tests.py` (Beschreibung im Kopf der Datei): Stichprobe von 25 Separationen je Instanz (500
insgesamt), je Separation rund 50 Szenario-MILPs und 10 Auswahl-MIPs.

```powershell
.venv-g10\Scripts\python.exe netz_sslp\start_orakel.py spann --parallel 16
```

Ausgabe und Bericht: `netz_sslp\orakel_labels\spann_tests\voll_ac10_d0.001\` (`BERICHT.md`). Wie beim Volllauf:
fertige Instanzen werden beim Neustart übersprungen.

## Zurück auf den Mac

Nur der Ordner `netz_sslp\orakel_labels\` (Labels, Spann-Tests, Protokolle), am einfachsten als Zip (Rechtsklick →
Senden an → ZIP-komprimierter Ordner).

**Während des Laufs:** Das Fenster der Windows App darf geschlossen werden (Verbindung trennen), die Sitzung rechnet
weiter. Nicht abmelden: Abmelden beendet die Rechnung. Der Rechner darf nicht in den Ruhezustand gehen oder neu starten
(z. B. für Windows-Updates).
