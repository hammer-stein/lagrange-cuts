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

## Aktueller Lauf

Orakel-Labels und Spann-Tests auf SSLP: Auftrag `BDD3/SSLP/netz_sslp/AUFTRAG_IOR.md`, Technik
`BDD3/SSLP/netz_sslp/ORAKEL_LAUF.md`. Die Ergebnisse (`BDD3/SSLP/netz_sslp/orakel_labels/`) bleiben danach im Repo,
weil auf ihnen Netze trainiert und getestet werden.

Fremdes Material steht unter dem Recht seiner Urheber und ist nur für den eigenen Gebrauch hier. Das betrifft die
8 SSLP-Instanzen von Chen & Luedtke.
