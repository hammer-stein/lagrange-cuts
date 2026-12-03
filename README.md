# lagrange-cuts (Arbeitskopie für Läufe auf der WS08)

Privates Repo. Es enthält nicht das ganze Projekt, sondern nur, was die aktuellen Läufe auf der IOR-Arbeitsstation
`ior-sop-ws08` (WS08) brauchen, plus die Projektnotizen. Was ins Repo darf, regelt die Positivliste in `.gitignore`.

## Ablauf für jeden WS08-Lauf

1. **Vorbereiten (Mac):** Alles für den Lauf zusammenstellen, also Code, Daten, Anleitung und einen Auftrag für Claude
   auf der WS08 mit Phasen und Halt zur Absprache. Dann in `.gitignore` freigeben und pushen.
2. **Holen und starten (WS08):** `git pull`, Auftrag lesen, Phase für Phase nach Freigabe des Nutzers.
3. **Zurück (WS08 → Mac):** Nur die Ergebnisse des Laufs committen und nach Rückfrage pushen; auf dem Mac `git pull`
   und auswerten.
4. **Aufräumen (Mac):** Was kein Folgeschritt mehr braucht, aus dem Repo nehmen (`git rm --cached`, lokal bleibt es).

## Aktuelle Läufe

1. **Orakel für alle (SSLP, Szenarienmittel-Cuts Schritt 4b, Nachtlauf ohne Zwischenfreigabe):** Auftrag
   `BDD3/SSLP/mittel_cuts/AUFTRAG_ORAKEL_ALLE.md`, Protokoll `BDD3/SSLP/mittel_cuts/PROTOKOLL.md` (Abschnitt
   „Schritt 4b“). Belegt fast alle Kerne, nichts daneben starten.

Frühere Läufe: Orakel-PoC Schritt 4 (`BDD3/SSLP/mittel_cuts/AUFTRAG_ORAKEL.md`), zentrierte Suche online (`BDD3/SSLP/netz_sslp/AUFTRAG_ZENTRIERT_ONLINE.md`), Kontrolle M4 und Kombination M3 + M4 (`BDD3/SSLP/mittel_cuts/AUFTRAG_KOMBINATION.md`), Startpunkt der λ̄-MILPs (`BDD3/SSLP/mittel_cuts/AUFTRAG_STARTPUNKT.md`), Modifikationen der λ̄-Phase (`BDD3/SSLP/mittel_cuts/AUFTRAG_MODIFIKATIONEN.md`), Baselines Szenarienmittel-Cuts (`BDD3/SSLP/mittel_cuts/AUFTRAG_BASELINE.md`), gestörtes Orakel (`BDD3/SSLP/netz_sslp/AUFTRAG_ORAKEL_STOERUNG.md`), Orakel-Labels und Spann-Tests (`BDD3/SSLP/netz_sslp/AUFTRAG_IOR.md`), Orakel-Online-Test
(`BDD3/SSLP/netz_sslp/AUFTRAG_ORAKEL_ONLINE.md`). Die Orakel-Labels (`BDD3/SSLP/netz_sslp/orakel_labels/`) bleiben im
Repo, weil auf ihnen Netze trainiert und getestet werden.

Fremdes Material steht unter dem Recht seiner Urheber und ist nur für den eigenen Gebrauch hier. Das betrifft die
20 SSLP-Instanzen von Chen & Luedtke.
