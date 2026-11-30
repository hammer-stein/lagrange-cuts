# CFL-S: Datenlücke und möglichst papergetreue Schließung

Stand: **30.10.2026**. Ergänzung zu `bdd3-cfls-spezifikation.md`, nach Abschluss der Schritte 1–3. Die Untersuchung betrifft Datenherkunft und Datensemantik; sie beginnt keine BDD-Implementierung. Vorhandener lokaler Implementierungscode wurde nicht gelesen. S1–S7 bleiben unverändert.

## 1. Ergebnis und Empfehlung

**Die Beschaffungslücke ist geschlossen:** Das öffentlich von Merve Bodur ausdrücklich zum Paper von 2017 verlinkte Archiv enthält alle 16 gesuchten CAP-Instanzen, eine Formatbeschreibung, 5.000 bereits erzeugte Szenarien je Instanz und Referenzschranken für vier 250-Szenario-Instanzen. Die Beschreibung legt ausdrücklich fest, die ersten K Zeilen zu verwenden. Für unseren Versuch ist K=250. Eine neue Zufallserzeugung oder eine vermutete Szenarioauswahl ist damit unnötig.

**Die bisher größte Unsicherheit ist jetzt eine konkrete semantische Differenz:** Das Archiv enthält negative Nachfragewerte. Im veröffentlichten linearen Modell sind negative Nachfrageuntergrenzen wegen nichtnegativer Transporte redundant. BCompose verwendet dagegen deren Absolutbeträge und schafft dadurch zusätzliche positive Nachfrage. Das sind unterschiedliche Optimierungsprobleme. Die Referenzwerte des Bodur-Archivs stützen klar die erste Interpretation.

**Empfohlen wird daher:** das Bodur-Archiv als primäre Datenquelle; unveränderte Rohdateien archivieren; erste 250 Szenarien, Gewichte 1/250, vorhandene Kosten pro Einheit. In der späteren nichtnegativen Modellrepräsentation die mathematisch äquivalente effektive Nachfrage `max(d_raw, 0)` ausdrücklich dokumentieren. Für die vollständig rekursive Masterdomäne die maximale Summe dieser effektiven Nachfragen verwenden. Keine Betragsbildung und keine Neugenerierung als Standard.

Das liefert eine sehr gut belegte, **wertäquivalente Umsetzung der veröffentlichten Bodur-Instanzen**. Ob die BDD-Tabellen von Rahmaniani et al. intern die Bodur-Modellsemantik oder die im zugehörigen öffentlichen Repository sichtbare Betragsvariante verwenden, ist damit noch nicht abschließend bewiesen. Eine Behauptung identischer BDD-Tabelleninstanzen wäre daher weiterhin zu stark. Die Empfehlung wird hier festgehalten; keine Datenkonfiguration einer produktiven Implementierung wurde aktiviert.

## 2. Belegbare Quellenkette

1. Der [BDD-Autorenpreprint](https://www.cirrelt.ca/documentstravail/cirrelt-2019-27.pdf), §5.1, nennt die CAP-Gruppen 101–134 und verweist für die 250 Szenarien auf Bodur et al. (2017).
2. [Merve Bodurs Forschungsseite](https://mervebodur.github.io/research/) verlinkt unter „Data and Online Supplements“ ausdrücklich die Daten zu *Strengthened Benders Cuts for Stochastic Integer Programs with Continuous Recourse*.
3. Dieser Link führt zu [STOCHIPCUTS_Instances.zip](https://drive.google.com/file/d/1a9NGWfOfBntu35XMyHa00lKy9UjbVvx5/view). Das Archiv wurde heruntergeladen, nicht nur sein Dateiname gefunden.
4. Enthalten sind `CAP1.zip`, `CAP2.zip`, `SNIP.zip` und `Stochipcuts_DataExplanation.pdf`. Für diesen Auftrag wurden ausschließlich die CAP-Daten ausgewertet. Das Erläuterungsdokument ist auf den 6. November 2014 datiert; die Forschungsseite ordnet das Archiv dem später publizierten Paper zu. Diese Versionsinformation bleibt im Herkunftsnachweis sichtbar.
5. Die deterministischen Basiskomponenten wurden unabhängig mit den [OR-Library-CAP-Dateien](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html) verglichen.

Archivgröße: 25.907.775 Byte. SHA-256:

`122c06d84086ff726290fb4729e44e00ffce020a47e4701e1f473b9ef1a4e1f4`

Lokaler Quellenordner: `tmp/bdd3_datenrecherche/`. Er enthält das vollständige Archiv, die unverändert extrahierten 16 Rohdateien, die Erläuterung, die OR-Library-Vergleichsdateien und die Prüfprotokolle. Die ursprüngliche Webseite wurde ebenfalls gesichert. Dadurch bleibt der untersuchte Stand nachvollziehbar, selbst wenn ein Weblink später geändert wird.

Das [Journal-Supplement von Bodur et al.](https://pubsonline.informs.org/doi/suppl/10.1287/ijoc.2016.0717/suppl_file/ijoc.2016.0717-sm.pdf) wurde zusätzlich über die Webansicht geprüft. Es enthält Ablaufdarstellungen und Ergebnistabellen. Der entscheidende Datenfund ist jedoch das separate Autorenarchiv, nicht dieses Supplement. Ein direkter lokaler Download des Verlagssupplements war mit HTTP 403 gesperrt; die gesichtete Webfassung wurde nicht als lokal vorhandene Datei ausgegeben.

## 3. Was für alle 16 Instanzen geklärt wurde

Jede Datei enthält sieben aufeinanderfolgende Arrays/Matrizen. Ihre Bedeutung folgt der mitgelieferten Beschreibung: Öffnungskosten, Rekurskosten, T, W, 5.000 RHS-Szenarien, obere Bounds der binären Variablen und die Kapazitätszeile A. Die Szenario-RHS bestehen aus 50 Nachfragewerten und den Nullen der Standortkapazitätszeilen.

Der Audit prüft die **vollständigen T-/W-Strukturen**, nicht nur Dimensionen: genau die Nachfrage- und Kapazitätsbedingungen des vorgesehenen CFL-S-Modells, ohne unerwartete zusätzliche Verknüpfungen. Kosten, Kapazitäten, Öffnungskosten und Kunden-/Standortreihenfolge werden unabhängig gegen die OR-Library abgeglichen.

| Gruppe | Standorte | Kunden | Kapazität je Standort | Szenarien im Archiv / verwendet |
|---|---:|---:|---:|---:|
| 101–104 | 25 | 50 | 58.268 | 5.000 / erste 250 |
| 111–114 | 50 | 50 | 5.000 | 5.000 / erste 250 |
| 121–124 | 50 | 50 | 15.000 | 5.000 / erste 250 |
| 131–134 | 50 | 50 | 58.268 | 5.000 / erste 250 |

Alle Standortkapazitäten sind innerhalb der jeweiligen Instanz tatsächlich gleich. Das ist hier ein überprüfter Datenbefund, keine zusätzlich eingeführte Modellrestriktion.

**Kosteninterpretation:** Die OR-Library gibt Zuweisungskosten für die vollständige deterministische Kundennachfrage an. Für jede der 16 Autorenmatrizen gilt bis auf gewöhnliche Fließkommarundung:

\[
c_{ij}^{Autorenarchiv}
=\frac{C_{ji}^{OR\text{-}Library}}{d_j^{deterministisch}}.
\]

Die Autorenmatrix enthält also bereits Kosten pro Einheit. Sie darf **nicht nochmals dividiert** und nicht durch die stochastischen Nachfragen skaliert werden. Öffnungskosten und Kapazitäten stimmen mit der OR-Library überein. Die Formulierung in der Datenbeschreibung verwendet gleichgewichtete Szenarien.

Für jede Rohdatei und OR-Library-Datei sind Prüfsummen, Dimensionen, Vergleichsergebnisse und relevante Kennzahlen in `datenaudit.json` gespeichert. Alle 16 Struktur-/Kosten-/Kapazitätsprüfungen bestanden. Die 200.000 ausgewählten Nachfrageeinträge enthalten insgesamt **2.347 negative Werte**; sämtliche eingelesenen Originalzahlen sind endlich.

## 4. Negative Nachfragen: drei unterschiedliche Bedeutungen

Sei r ein im Originalarchiv gespeicherter Nachfragewert. Die Bedingung im Modell lautet

\[
\sum_i x_{ij}^{s}\ge r,\qquad x_{ij}^{s}\ge0.
\]

Da die linke Seite nichtnegativ ist, gilt exakt:

\[
\sum_i x_{ij}^{s}\ge r
\quad\Longleftrightarrow\quad
\sum_i x_{ij}^{s}\ge\max(r,0).
\]

Damit ist die positive Teilfunktion **keine heuristische Datenbereinigung**: Bei diesem Modell ersetzt sie eine redundante negative Untergrenze durch die bereits geltende Untergrenze null. Das gilt nur wegen der konkret geprüften ≥-Form und der Nichtnegativität der Transporte. Bei einer Nachfragegleichung oder einem anderen Modell wäre die Schlussfolgerung nicht automatisch richtig.

| Interpretation | Beispiel r=−20 | Bedeutung |
|---|---:|---|
| Original-RHS r unverändert | Untergrenze −20 | kein Transport für diesen Kunden erforderlich |
| Effektive Nachfrage max(r,0) | Untergrenze 0 | exakt gleiche Rekursbedingung |
| Absolutbetrag abs(r) | Untergrenze +20 | zusätzliche positive Nachfrage; anderes Problem |

**Die Absolutwertvariante ist deshalb nicht durch die Originaldatei allein gerechtfertigt.** Auch eine Normalverteilungsbeschreibung erlaubt keine automatische Entscheidung zwischen Abschneiden, Spiegeln oder erneutem Ziehen. Da konkrete Szenarien vorliegen, wird überhaupt nicht neu erzeugt.

### Die Gesamtkapazitätszeile benötigt besondere Aufmerksamkeit

Die Datenbeschreibung berechnet b als Maximum der Szenario-Nachfragesummen. Bei negativen Rohwerten sind zwei Größen zu unterscheiden:

\[
D_{raw}=\max_s\sum_j r_j^s,
\qquad
D_{eff}=\max_s\sum_j\max(r_j^s,0).
\]

Für drei der 16 Instanzen sind sie verschieden:

| Instanz | D_raw | D_eff | Maximum bei Absolutbeträgen |
|---|---:|---:|---:|
| cap113 | 73.003,74561 | 73.399,04723 | 73.794,34884 |
| cap114 | 70.917,40869 | 71.064,58376 | 71.211,75884 |
| cap124 | 71.257,43017 | 71.289,87349 | 71.322,31681 |

Bei den anderen 13 Instanzen stimmen diese drei Maxima überein; ihre Transportkosten unterscheiden sich zwischen positiver Teilfunktion und Betrag trotzdem.

**Mathematische Folgerung:** Jeder zulässige Punkt des vollständigen Originalmodells erfüllt bereits `uᵀy ≥ D_eff`. Das folgt durch Summieren der nichtnegativen Nachfragebedingungen und der Standortkapazitäten. Die stärkere Masterzeile ändert daher weder zulässige Lösungen noch Optimalwert des vollständigen Modells. Sie stellt die in unserer Spezifikation benötigte vollständige Rekursivität sicher.

Sie kann jedoch die anfängliche fraktionale Masterdomäne und damit Dualwerte, Cutfolge und Laufzeit ändern. Für eine exakt identische algorithmische Replikation muss diese Konvention sichtbar bleiben. Nur Rohwerte zu übernehmen und zugleich ungeprüft vollständige Rekursivität zu behaupten wäre für diese drei Instanzen falsch. Bei einem wörtlichen Vergleichsmodell mit D_raw müssen gegebenenfalls klassische Zulässigkeits-Cuts möglich bleiben.

## 5. Vergleich mit BCompose: wertvolle Verbindung, aber keine Identitätsgarantie

Die bereits geprüfte BCompose-Datei cap101 enthält dieselben Öffnungskosten und dieselbe erste Kostenmatrix. Ihre **sämtlichen 5.000 Nachfragezeilen** stimmen mit dem Bodur-Archiv bis auf dezimale Rundung überein: maximale absolute Differenz rund 0,000005, identisches Vorzeichenmuster. Damit ist der Zusammenhang zwischen beiden Datenquellen konkret nachgewiesen. Dieser vollständige Vergleich wurde für cap101 durchgeführt; er wird nicht als Vergleich aller 16 BCompose-Dateien ausgegeben.

Die Datei ist im Repository seit einem [Commit vom 25. April 2019](https://github.com/Ragheb2464/BCompose/commit/5de973abf145397348e2ff1e3b95583a17661bd2) nachweisbar, also zeitlich nahe der BDD-Publikation. Bereits die damalige [Subproblemformulierung](https://github.com/Ragheb2464/BCompose/blob/5de973abf145397348e2ff1e3b95583a17661bd2/examples/interface_FL/utils/subproblem_formulation.h) verwendet `fabs` für Nachfragebedingungen. Die damalige Masterdatei summiert dagegen Rohwerte; im später geprüften Stand verwendet auch sie Beträge. Der Code enthält außerdem zusätzliche Formulierungsentscheidungen. Das unterstreicht, dass ein Repositorystand nicht ohne Ausführungsnachweis mit einem konkreten Paperlauf gleichgesetzt werden darf.

Die 1.499 `#NUM!`-Tokens des BCompose-Kostenpools sind **kein Befund des Bodur-Originalarchivs**. Sie liegen in den zusätzlichen Kostenblöcken des erweiterten BCompose-Formats. Für unseren CFL-S-Import ist dieser große und problematischere Pool unnötig.

Für BDD-Tabellen bleibt daher eine eng begrenzte Frage offen: Wurde im tatsächlich verwendeten Benchmarkprogramm die ursprüngliche RHS-Semantik beibehalten oder wurden Beträge genommen? Code und Datenherkunft liefern starke Indizien, aber keinen vollständigen Nachweis der Run-Konfiguration.

## 6. Referenzwerte: unabhängige Prüfung statt bloßer Plausibilität

Die Archivbeschreibung nennt für K=250 untere und obere Schranken für cap101–104. Es sind **keine exakt angegebenen Optima**, und die Tabelle zeigt nur ganze Zahlen.

Zunächst wurden zwei direkte, vollständige Referenz-MILPs für cap101 mit je 60 Sekunden untersucht. Beide endeten mit Zeitlimit und relativ breiten Schranken. Diese Versuche allein erlaubten keine Entscheidung; sie sind in `referenzvergleich.json` unverändert dokumentiert.

Anschließend wurde ein stärkerer unabhängiger Nachweis konstruiert: Kapazitäten zunächst weglassen und das dadurch entstehende kleine Standortproblem lösen. Da die Transportkosten szenariounabhängig sind, kann für **diese Relaxierung** mit den mittleren effektiven Nachfragen gerechnet werden. Danach wird die gefundene Standort-/Zuordnungsentscheidung gegen die Kapazitäten **aller 250 Original-Szenarien** geprüft. Ist sie zulässig, treffen eine untere Schranke aus der Relaxierung und eine zulässige Lösung des vollständigen Modells zusammen. Diese Aggregation wird ausschließlich für den Datenprüfnachweis eingesetzt, nicht als Ersatz der 250 Szenarien in BDD.

Für alle vier Instanzen und beide Interpretationen gelang dieser Nachweis. Zusätzlich wurden duale Untergrenzen und vollständige zulässige Zuordnungen mit **rationaler Arithmetik** nachgeprüft. Die resultierenden Intervalle sind höchstens 1,1·10⁻⁹ Kosteneinheiten breit. Gurobi, bestehender Projektcode oder eine neue Benders-Implementierung waren dafür nicht erforderlich.

| Instanz | Archiv LB | Archiv UB, ganzzahlig dargestellt | Original-RHS / äquivalente positive Teilfunktion | Betragsvariante |
|---|---:|---:|---:|---:|
| cap101 | 733.517 | 733.827 | 733.827,316767 | 735.025,663522 |
| cap102 | 788.640 | 788.997 | 788.996,975489 | 790.988,163755 |
| cap103 | 821.890 | 822.072 | 822.072,540972 | 825.213,356575 |
| cap104 | 839.486 | 839.963 | 839.963,377950 | 841.570,384699 |

Die Originalinterpretation trifft die dargestellten Archiv-UBs jeweils bis auf **weniger als eine Kosteneinheit**. Weil die Tabelle keine Nachkommastellen und keine Rundungsregel nennt, behandeln wir ihre gedruckten Zahlen nicht als exakte rationale Schranken. Die Betragsvariante liegt dagegen ungefähr 1.198 bis 3.141 Kosteneinheiten höher. Sie ist damit kein bloßer Rundungsunterschied.

**Schlussfolgerung:** Herkunft, ausgewählte Szenarien, Einheiten und Original-RHS-Interpretation sind durch mehrere voneinander unabhängige Prüfungen gestützt. Die alten Archiv-UBs liegen praktisch beim tatsächlich nachgewiesenen Optimalwert dieser vier Originalinstanzen. Für die anderen zwölf Instanzen wurde hier kein entsprechender Optimalitätsnachweis erbracht.

Nachweise: `kapazitaetspruefung.py/.json` und `rationale_zertifikate.py/.json`. Die rationalen Zertifikate enthalten unter anderem die Dualwerte, einen binären Standortvektor, eine Kundenzuordnung und die überprüften Intervallgrenzen. Die Gleichheit von Relaxierung und Originalproblem wird erst nach der Szenariokapazitätsprüfung behauptet.

## 7. Konkreter Weg für die spätere Umsetzung

1. **Primärquelle festlegen:** gespeichertes Bodur-Archiv mit SHA-256 verwenden. BCompose nur als Vergleichsquelle, nicht als Standardlieferant.
2. **Rohdaten unverändert erhalten:** Originaldateien mit allen 5.000 Zeilen und Dokumentation archivieren; ausgewählte Szenarien über Indizes 0–249 referenzieren. Keine Umordnung, keine neu gezogenen Szenarien, keine still geänderten Zahlen.
3. **Modellrepräsentation nachvollziehbar ableiten:** f, u und vorhandene c übernehmen; p=1/250; r_raw zusätzlich speichern; für das vereinbarte nichtnegative CFL-S-Modell d_eff=max(r_raw,0). Die Herleitung und die Zahl betroffener Einträge im Manifest festhalten.
4. **Gesamtkapazität offen ausweisen:** D_eff für die vollständig rekursive Masterdomäne. Die Äquivalenz des Gesamtproblems und die mögliche Änderung des Wurzelverlaufs ausdrücklich dokumentieren. D_raw zusätzlich als Vergleichswert speichern.
5. **Vier harte Referenzfälle nutzen:** cap101–104 mit den rational abgesicherten Werten als spätere Daten-/Modellabnahme. Für die weiteren zwölf keine nicht vorhandenen Optima erfinden.
6. **Exakten BDD-Tabellenanspruch separat schließen:** bei Bedarf gezielte Autorenbestätigung zu Rohwerten versus Beträgen, verwendeter D_max-Zeile, Dateipräzision und Referenzwerten anfordern. Bis dahin die gewählte Variante als wertäquivalente Reproduktion der veröffentlichten Bodur-Daten bezeichnen.

Ein geeigneter Datensatzstatus lautet beispielsweise `author_archive_verified`, ergänzt um ein eigenes Feld `bdd_run_identity: unconfirmed`. Das vermeidet sowohl die überholte Aussage „Originaldaten nicht gefunden“ als auch eine unberechtigte Behauptung vollständiger BDD-Run-Identität.

### Präzise Punkte für eine mögliche Autorenanfrage

Es wurde niemand kontaktiert. Eine spätere Anfrage kann jetzt konkret statt allgemein sein:

- Wurden für CFL-S die ersten 250 RHS-Zeilen des verlinkten STOCHIPCUTS-Archivs benutzt, und mit welcher Dezimalpräzision?
- Blieben negative Nachfrageuntergrenzen unverändert, wurden sie bei null abgeschnitten oder als Absolutbeträge verwendet?
- Beruhte die Master-Kapazitätszeile auf Rohsummen, positiven Teilen oder Beträgen; wurde zusätzlich aufgerundet?
- Gibt es die ursprünglichen 16 Referenzwerte bzw. ein archiviertes Benchmarkprogramm und dessen Run-Konfiguration?

Mit dem cap101-Vergleich (733.827,316767 gegenüber 735.025,663522) und den konkreten Quell-Hashes wäre diese Frage direkt überprüfbar. Neue Szenarien zu erzeugen ist nach dem Archivfund keine sinnvolle erste Ersatzmaßnahme mehr.

## 8. Abschlussstatus

| Punkt | Ergebnis |
|---|---|
| Originale Autoren-Datenquelle auffindbar | ja, vollständig heruntergeladen und gesichert |
| Alle 16 Instanzen vorhanden | ja |
| Szenarioauswahl | erste 250, ausdrücklich dokumentiert |
| Gewichte | gleichverteilt, ausdrücklich formuliert |
| Öffnungskosten, Kapazitäten, Transportkosteneinheiten | alle 16 gegen OR-Library geprüft |
| Negative Nachfragen | Originalbefund; Rekursäquivalenz der positiven Teilfunktion bewiesen |
| Vollständige Rekursivität | D_eff erforderlich; drei Abweichungen zu D_raw identifiziert |
| Referenzwerte | vier Instanzen rational eng eingeschlossen; übrige zwölf weiterhin offen |
| Identische BDD-Tabelleninstanzen | durch öffentliche Quellen noch nicht abschließend nachgewiesen |
| Schritt 4 | nicht begonnen; nur Datenaudit und unabhängige Referenzrechnungen |

Der verbleibende Klärungsbedarf ist damit wesentlich kleiner: **keine fehlende Szenariensammlung mehr, sondern eine konkrete Frage zur historischen Dateninterpretation im BDD-Benchmark.**
