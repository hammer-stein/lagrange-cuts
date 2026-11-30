# BDD3 für CFL-S – verbindliche Konzept- und Verfahrensspezifikation

Stand: 30.10.2026 · Schritte 1–3 einschließlich Datenentscheidung und Abschlusskontrolle abgeschlossen · Status: verbindlicher Implementierungsplan, bereit für Schritt 4. Schritt 4 nicht begonnen.

## Säulenübersicht

| Säule | Unveränderlicher Kern für die anschließende Implementierungsrecherche |
|---|---|
| **S1** | Ausschließlich CFL-S aus dem Paper; Originalinstanzen und Szenarien werden unverändert übernommen. |
| **S2** | Zweistufiges Modell mit binären Standortentscheidungen, stetigem Transport und szenarioweiser Benders-Zerlegung. |
| **S3** | Klassische LP-Cuts, klassische Zulässigkeits-Cuts, SB- und Lagrange-Optimalitäts-Cuts mit vollständiger Ganzzahligkeit der Kopievariablen. |
| **S4** | Wurzelverfahren in der Reihenfolge LP → SB → Lagrange; danach Branch-and-Cut mit klassischen Benders-Cuts an ganzzahligen Kandidaten. |
| **S5** | Multiplikatorsuche nach dem regularisierten Schnittflächenverfahren des Papers, ausgehend von aktuellen LP-Dualwerten. |
| **S6** | Jeder Cut und jede Schranke besitzt eine korrekte mathematische Grundlage; innere Lösungswerte und Schranken werden getrennt behandelt. |
| **S7** | Vereinfachter Kern zuerst; die zugehörigen Paper-Erweiterungen werden separat, später zuschaltbar implementiert. Keine Übernahme von BDD4. |

**Bedeutung der Festlegung:** Externe Repositories dürfen in Recherche und Implementierung die technische Umsetzung dieser Säulen erleichtern. Sie dürfen weder das Modell noch die Cut-Familie, die Multiplikatorsuche oder die Phasenfolge ersetzen. Eine andere Methode benötigt einen gesonderten Nutzerauftrag. Die Säulen sind damit eine Leitplanke für die Umsetzung, keine Behauptung, dass spätere Forschung unveränderlich bleiben müsse.

Die nachstehenden B-Nummern bezeichnen bereits feststehende **mathematische und verfahrensbezogene Bausteine**, wie es die Projektgliederung verlangt. Softwarebausteine – Klassen, Dateien, APIs, Callback-Technik und Solverbindung – sind seit Schritt 2 in Abschnitt 13 festgelegt. Erweiterungen mit Status **Alternative** sind für die spätere Implementierung vorgesehen, im ersten Kernprofil jedoch ausgeschaltet.

## 0. Auftrag, Quellen und Verbindlichkeit

### 0.1 Vier getrennte Arbeitsschritte

1. **Abgeschlossen:** Konzept, Mathematik, Abläufe, Säulen, Erweiterungen und Prüfkriterien festlegen.
2. **Beauftragt und abgeschlossen:** Implementierungsbausteine recherchieren und den Säulen zuordnen; separater Abschlussstand.
3. **Abgeschlossen, nach getrenntem Schritt-2-Abschluss:** gesamten Implementierungsplan prüfen und technische/numerische Festlegungen schließen.
4. **Noch nicht beauftragt:** implementieren und anhand dieser Spezifikation abnehmen.

Bestehender Projektcode und bisherige Projektmodelle wurden nicht untersucht und sind keine Grundlage dieser Datei. GitHub-Repositories dienen seit Schritt 2 ausschließlich der technischen Ausgestaltung; die mathematische Grundlage bleibt das Paper. Die beigefügten kleinen Rechenprüfungen sind ausschließlich mathematische Kontrollen, keine begonnene BDD-Implementierung.

### 0.2 Quellenbasis und Kennzeichnung

**[P] Primärquelle:** Rahmaniani, Ahmed, Crainic, Gendreau und Rei, *The Benders Dual Decomposition Method*, CIRRELT-2019-27, Juli 2019, [Autorenpreprint](https://www.cirrelt.ca/documentstravail/cirrelt-2019-27.pdf). Lokale Prüfkopie: `tmp/bdd3_schritt1/paper-cirrelt-2019-27.pdf`.

Die Zeitschriftenfassung erschien 2020 in *Operations Research* 68(3), 878–895, [DOI: 10.1287/opre.2019.1892](https://doi.org/10.1287/opre.2019.1892). **Ihr vollständiger Text wurde hier nicht unabhängig abgeglichen.** [U,K] Verbindlicher Methodenstand für Schritt 4 ist der lokal gesicherte Autorenpreprint CIRRELT-2019-27. Der Journalabgleich ist keine Voraussetzung für die Implementierung oder deren Abnahme gegen diese MD. Er wäre erst vor einem zusätzlichen Anspruch auf Replikation exakt der Journalfassung erforderlich. Gleichungs- und Seitenverweise beziehen sich auf den Preprint; dessen gedruckte Seitenzahl entspricht der PDF-Seitennummer minus eins. Spätere Quellenfunde ändern diesen Vertrag nicht automatisch.

Kennzeichnungen:

- **[P]** direkt im Preprint beschriebener Inhalt.
- **[U]** ausdrückliche Projektentscheidung des Nutzers.
- **[M]** mathematische Ableitung beziehungsweise Korrektheitsanforderung.
- **[K]** hier explizit festgelegte Konvention, wo der Papertext keinen vollständigen ausführbaren Ablauf vorgibt; keine Behauptung über den ursprünglichen Code.
- **[O]** noch nicht nachgewiesene externe oder empirische Tatsache; deren Umgang und erforderlicher Nachweis sind festgelegt, sie ist keine frei gebliebene Konzeptentscheidung.

Eine [K]-Konvention ist sichtbar von einer Paper-Aussage zu unterscheiden. Widersprüche werden dokumentiert, nicht durch fremden Code stillschweigend aufgelöst. Die Spezifikation enthält bewusst keine Behauptung bitgenauer Reproduktion der publizierten Laufzeiten oder Cut-Sequenzen.

**Verbindlichkeit nach dem Abschlussauftrag [U]:** Die Empfehlungen der Datenrecherche werden durch B1.4 zu Projektentscheidungen. Diese MD ist die maßgebliche Vorgabe für Schritt 4; frühere Rechercheberichte, Manifeste und Prüfberichte bleiben datierte Nachweise ihres damaligen Stands. Ihre früheren Formulierungen „empfohlen“, „noch zu entscheiden“ oder „Originaldaten fehlen“ setzen die hier getroffenen Entscheidungen nicht zurück. Unbewiesene historische oder empirische Aussagen werden dadurch nicht zu bewiesenen Tatsachen.

### 0.3 Quellenkarte

| Inhalt | Fundstelle im Preprint |
|---|---|
| Grundmodell, Master, klassisches Benders | §1, Gleichungen (1.1)–(1.3) |
| Kopie-LP, klassische Optimalitäts- und Zulässigkeits-Cuts | §2, (2.1)–(2.4) |
| Ganzzahlige Kopien und verstärkte/Lagrange-Optimalitäts-Cuts | §2.1, insbesondere (2.5)–(2.8), Proposition 1, Theorem 1 |
| Konvexifizierungsaussage | §2 und Anhang A.4, Theorem 2 |
| Spielbeispiel | §3 und Anhang C |
| Drei Phasen und regularisierte Multiplikatorsuche | §4.1, (4.1)–(4.2) |
| Teilintegralität und davon getrennte Variablenfixierung | §4.2, Proposition 3, (4.3), Anhang A.5 |
| Korrektur ungenauer innerer Solves | §4.3, Proposition 4, (4.4), Anhang A.6 |
| Gewinnung oberer Schranken | §4.4 |
| Instanzen, BDD1–4, Parameter, Ausführungsumgebung | §§5.1–5.2 |
| Wurzel- und Gesamtversuche | §§6.1–6.2, Tabellen 1–4 |
| CFL-S-Modell | Anhang D.2; dort als (B.4)–(B.7) nummeriert |

## S1. Problemumfang und unveränderte Benchmarkdaten

**Säulenaussage [U]:** Implementiert wird CFL-S, nicht zusätzlich CFL, FMCND, SNI oder SSLP. Die Originalgruppen und Originalinstanzen einschließlich ihrer stochastischen Nachfrage werden 1:1 verwendet.

### B1.1 – Testumfang und Datentreue · Status: aktiv

[P] Der Preprint verwendet 16 CFL-S-Instanzen aus vier Gruppen:

| Gruppe | Instanzkennungen | Szenarien je Instanz |
|---|---|---:|
| 101–104 | 101, 102, 103, 104 | 250 |
| 111–114 | 111, 112, 113, 114 | 250 |
| 121–124 | 121, 122, 123, 124 | 250 |
| 131–134 | 131, 132, 133, 134 | 250 |

[P] Grundlage sind CAP-Instanzen aus der OR-Library mit 50 Kunden und 25 bis 50 potenziellen Standorten. Die verwendeten stochastischen Nachfrageszenarien stammen laut §5.1 aus Bodur et al. (2017), *Strengthened Benders Cuts for Stochastic Integer Programs with Continuous Recourse*.

**Keine Neugenerierung als Ersatz:** Gleiche Verteilung, gleiche Szenarienanzahl oder ähnliche Mittelwerte ergeben noch keine identischen Instanzen. Eine frei gewählte Zufallszahlinitialisierung stellt keine 1:1-Replikation her.

Für jede Instanz müssen später unverändert und nachvollziehbar vorliegen:

- Standort- und Kundenreihenfolge;
- Öffnungskosten, Standortkapazitäten und Transportkosten;
- alle 250 vollständigen Nachfragevektoren;
- Szenariowahrscheinlichkeiten und Szenarioreihenfolge;
- Einheiten und gegebenenfalls die vom Originalformat vorgeschriebene Kostenumrechnung;
- Herkunft, Dateiprüfsummen und Referenzoptimum beziehungsweise dessen Zertifizierungsstatus.

**Verbindlicher Datenstand 30.10.2026:** Das von Merve Bodur zum Paper verlinkte Originalarchiv ist vollständig gesichert. Alle 16 Instanzen, die ausdrücklich vorgeschriebene Auswahl der ersten 250 Szenarien, Gewichte und Basiskosten wurden geprüft. Die Kapazitäten sind innerhalb jeder Instanz gleich: 58.268 bei 101–104 und 131–134, 5.000 bei 111–114, 15.000 bei 121–124. Verwendet wird die in B1.4 festgelegte, zum Roh-RHS-Modell äquivalente Darstellung d=max(r,0) mit D_max=D_eff. Die Originaldateien und die Szenarioauswahl bleiben unverändert. Details und die Grenze der historischen BDD-Run-Identität stehen in B1.4 und `cfls-datenrecherche.md`.

### B1.2 – Dateninvarianten · Status: aktiv

[M] Vor einem Versuch sind die folgenden Invarianten für die **Modellarrays nach der expliziten Abbildung in B1.4** zu prüfen. Die gespeicherten Roh-RHS r dürfen negative Werte enthalten und werden separat auf Endlichkeit und Identität geprüft:

\[
p_s>0,\quad \sum_s p_s=1,\quad d_j^s\ge0,\quad u_i\ge0,
\quad f_i\ge0,\quad c_{ij}\ge0.
\]

Im festgelegten Originalprofil gilt dokumentiert \(p_s=1/250\); Nullgewichte sind dort ein Importfehler. Einheiten oder Wahrscheinlichkeiten werden nicht stillschweigend „repariert“. Eine künftig ausdrücklich freigegebene andere Datenquelle mit Nullgewichten müsste gesondert spezifiziert werden; deren Szenarien dürften wegen harter Zulässigkeitsbedingungen nicht automatisch entfernt werden.

Das Datenschema bleibt allgemein genug für unterschiedliche Kapazitäten \(u_i\). Falls sie in bestimmten Originalinstanzen identisch sind, ist das eine Eigenschaft dieser Daten und keine zusätzliche Gleichheitsnebenbedingung.

Synthetische Kleinbeispiele dienen ausschließlich der Korrektheitsprüfung. Sie werden nicht in Benchmarkmittelwerte aufgenommen.

## S2. CFL-S-Modell und Zerlegung

**Säulenaussage [P,U]:** Ein gemeinsamer binärer Standortvektor wird vor Kenntnis des Szenarios entschieden; danach sind szenariospezifische, stetige Transporte zulässig. Kunden dürfen von mehreren Standorten versorgt werden.

### B2.1 – Notation und vollständiges Modell · Status: aktiv

| Symbol | Bedeutung |
|---|---|
| \(N\) | Standorte, \(n=|N|\) |
| \(M\) | Kunden, \(m=|M|\) |
| \(S\) | Szenarien |
| \(y_i\in\{0,1\}\) | Standort \(i\) geöffnet |
| \(x_{ij}^s\ge0\) | in Szenario \(s\) über Standort \(i\) bediente Nachfragemenge von Kunde \(j\) |
| \(f_i,u_i,c_{ij}\) | Öffnungskosten, Kapazität, Transportkosten pro Mengeneinheit |
| \(r_j^s,d_j^s,p_s\) | gespeicherte Roh-RHS, effektive Nachfrage d=max(r,0) und Szenariowahrscheinlichkeit |
| \(z_i\) | lokale Kopie der Standortentscheidung in einem Unterproblem |
| \(\theta_s\) | Mastervariable zur Unterschätzung der ungewichteten Szenariokosten |
| \(y^k\) | aktueller Masterpunkt; der Stern im Paper bezeichnet ebenfalls einen aktuellen Punkt, nicht zwingend das globale Optimum |
| \(Z^*\) | optimaler Zielfunktionswert des gesamten ganzzahligen Problems |

[P,M,K] Definiere \(D_{\max}=\max_{s\in S}\sum_{j\in M}d_j^s=D_{eff}\) mit d=max(r,0). Es erfolgt weder eine Betragsbildung noch ein Aufrunden von D_max. B1.4 begründet diese Konkretisierung bei negativen Roh-RHS. Das vollständige Modell lautet:

\[
\begin{aligned}
\min_{y,x}\quad & f^\top y+\sum_{s\in S}p_s\sum_{i\in N,j\in M}c_{ij}x_{ij}^s,\\
\text{s.t.}\quad &\sum_{i\in N}x_{ij}^s\ge d_j^s &&(j\in M,s\in S),\\
&\sum_{j\in M}x_{ij}^s\le u_i y_i &&(i\in N,s\in S),\\
&\sum_{i\in N}u_i y_i\ge D_{\max},\\
&y\in\{0,1\}^n,\quad x^s\ge0.
\end{aligned} \tag{CFL}
\]

Es gibt alle Standort-Kunden-Verbindungen, keine ganzzahligen Zuordnungen, keine Nachfrageausfälle gegen Strafkosten und keine zusätzlichen Kapazitätsentscheidungen. Künstliche Schlupfvariablen für eine Zulässigkeitsprüfung gehören nicht zum wirtschaftlichen Originalmodell.

Setze

\[
Y^{LP}=\{y\in[0,1]^n:u^\top y\ge D_{\max}\},\qquad
Y^{IP}=Y^{LP}\cap\{0,1\}^n.
\]

„IP“ steht hier für *Integer Programming*; das Superskript kennzeichnet die ganzzahlige Menge. Sämtliche Bedingungen von \(Y^{LP}\), insbesondere die Gesamtkapazität und die Obergrenzen, werden bei der Kopiebildung auf \(z\) übertragen.

### B2.2 – Szenariokosten und Master · Status: aktiv

[P,M] Für einen gegebenen Punkt \(y\):

\[
Q_s(y)=\min_{x\ge0}\left\{\sum_{ij}c_{ij}x_{ij}:\sum_i x_{ij}\ge d_j^s,\ \sum_j x_{ij}\le u_i y_i\right\}. \tag{Q}
\]

[K] Die szenarioweise Umsetzung verwendet **Multi-Cuts**: eine Variable \(\theta_s\) und eigene Cuts je Szenario. Diese explizite Ausgestaltung passt zur im Paper beschriebenen Behandlung mehrerer Unterprobleme; der Preprint legt die Softwareorganisation der Szenarioaggregation nicht vollständig offen. Sie ist keine verifizierte Aussage über dessen Originalcode.

\[
\min_{y,\theta}\ f^\top y+\sum_s p_s\theta_s,
\qquad y\in Y^{LP}\text{ bzw. }Y^{IP},\quad \theta_s\ge0,
\quad \text{bisherige Cuts}. \tag{MP}
\]

Die Schranke \(\theta_s\ge0\) folgt aus nichtnegativen Transportkosten und verhindert einen anfangs unbeschränkten Master. Sie darf nicht entfallen. Wahrscheinlichkeiten gehen **genau einmal** ein: im Masterziel und bei der Gesamtbewertung. Die Unterprobleme und ihre Cuts verwenden ungewichtete \(Q_s\).

### B2.3 – Relativ vollständige Rekursivität · Status: aktiv

[M] Die Gesamtkapazitätsbedingung in (CFL) macht jedes \(y\in Y^{LP}\) für jedes Szenario transportseitig zulässig. Begründung: Jede Kundennachfrage ist beliebig auf alle Standorte aufteilbar; daher reicht bei vollständigem Verbindungsnetz die insgesamt verfügbare Kapazität aus. Man kann die Kunden nacheinander aus den noch verfügbaren Standortkapazitäten bedienen. Dies funktioniert auch für fraktionales \(y\).

Folgen:

1. Klassische Zulässigkeits-Cuts bleiben als definierter Mechanismus erhalten, treten im korrekt formulierten regulären CFL-S-Lauf aber nicht auf.
2. Ein vermeintlich unzulässiges Szenario bei \(y\in Y^{LP}\) ist zunächst ein Anlass zur Daten-, Modell- oder Numerikdiagnose.
3. Die Kapazitätsbedingung wird nicht entfernt, um künstlich Zulässigkeits-Cuts zu erzeugen.
4. Sind selbst bei allen geöffneten Standorten die Kapazitäten unzureichend, ist die Eingabe unzulässig. Eine solche Instanz wird nicht durch Nachfragekürzung verändert.

## S3. Cut-Familien und vollständige Ganzzahligkeit

**Säulenaussage [P,U]:** Alle Kopievariablen sind in den SB- und Lagrange-Unterproblemen binär. Die klassischen Unterprobleme bleiben LPs. Zulässigkeits-Cuts werden ausschließlich klassisch erzeugt.

### B3.1 – Einheitliche Vorzeichen und kopiertes LP · Status: aktiv

Für das jeweilige Szenario schreibe \(W_sx+T_sz\ge h_s\) für Nachfrage- und Kapazitätsbedingungen. Insbesondere ist die Kapazitätszeile \(-\sum_jx_{ij}+u_i z_i\ge0\).

\[
X_s^{LP}=\{(x,z):x\ge0,\ z\in Y^{LP},\ W_sx+T_sz\ge h_s\},
\quad X_s^{IP}=X_s^{LP}\cap\{z\in\{0,1\}^n\}.
\]

[P] Am aktuellen Masterpunkt \(y^k\) wird gelöst:

\[
\min\{c^\top x:(x,z)\in X_s^{LP},\ z=y^k\}. \tag{LP-copy}
\]

Die Multiplikatorkonvention wird über die Lagrange-Zielfunktion definiert:

\[
c^\top x-\lambda^\top(z-y^k)=c^\top x+\lambda^\top(y^k-z).
\]

Der Dualwert \(\widehat\lambda_s\) muss damit eine Steigung bezüglich der rechten Seite \(y^k\) sein. Das Vorzeichen einer konkreten Solver-API ist später anhand dieser Konvention zu testen. Die Multiplikatoren der Gleichungen sind grundsätzlich frei im Vorzeichen.

### B3.2 – Klassischer LP-Optimalitäts-Cut · Status: aktiv

[P,M] Für ein optimal gelöstes (LP-copy) lautet der Cut:

\[
\boxed{\theta_s\ge Q_s(y^k)+\widehat\lambda_s^\top(y-y^k).} \tag{LP-cut}
\]

Seine rechte Seite ist eine affine Unterschätzung der konvexen LP-Wertfunktion auf \(Y^{LP}\). Am Erzeugungspunkt besteht Gleichheit.

Gleichwertige Kontrollform: Für das direkte Transport-LP gilt mit \(\alpha_j\ge0\), \(\mu_i\ge0\)

\[
\max_{\alpha,\mu}\left\{\sum_j d_j^s\alpha_j-\sum_i u_i y_i\mu_i:
\alpha_j-\mu_i\le c_{ij}\right\}. \tag{transport-dual}
\]

Jede dual zulässige Lösung liefert \(\theta_s\ge\sum_j d_j^s\alpha_j-\sum_i u_i\mu_i y_i\). Wegen redundanter kopierter Masterbedingungen und dualer Mehrdeutigkeit muss ihre Steigung nicht identisch mit jedem möglichen \(\widehat\lambda_s\) des Kopie-LPs sein. **Für die SB-Initialisierung ist das Kopie-LP nach dem Paper maßgeblich.**

### B3.3 – Klassischer Zulässigkeits-Cut · Status: aktiv

[P] Falls das Szenario am Masterpunkt tatsächlich unzulässig ist, wird das stetige Hilfs-LP gelöst:

\[
V_s(y^k)=\min_{x,z,v}\left\{\mathbf1^\top v:
 z\in Y^{LP},\ W_sx+T_sz+v\ge h_s,\ z=y^k,\ x,v\ge0\right\}. \tag{FEAS-LP}
\]

Für die zu \(z=y^k\) gehörende optimale Steigung \(\widehat\beta_s\) folgt:

\[
\boxed{0\ge V_s(y^k)+\widehat\beta_s^\top(y-y^k).} \tag{FEAS-cut}
\]

[M] Das Hilfs-LP misst Verletzungen der Rekursbedingungen. Es gibt keine Strafzahlung im Originalproblem. Für jeden zulässigen Punkt ist \(V_s(y)=0\); die konvexe Wertfunktion liegt über ihrem Subgradienten-Cut, weshalb die Ungleichung gültig ist. Bei \(V_s(y^k)>0\) schneidet sie den aktuellen Punkt ab.

Die Kopien sind hier **stetig**, ebenso \(x,v\). Es erfolgt weder eine MILP-Verstärkung noch eine Lagrange-Suche für Zulässigkeit. Die im Paper enthaltenen verstärkten Zulässigkeitsprobleme sind auch im später erweiterten Projektprofil ausgeschlossen [U].

Voraussetzung ist \(y^k\in Y^{LP}\): Die Masterbedingungen werden in (FEAS-LP) nicht durch Schlupfvariablen aufgeweicht. Ein außerhalb der Mastermenge liegender Punkt darf daher nicht ohne gesonderte Diagnose durch diesen Ablauf geschickt werden.

### B3.4 – Ganzzahliges Lagrange-Unterproblem · Status: aktiv

[P] Für festes \(\lambda\in\mathbb R^n\) definiere

\[
g_s(\lambda)=\min_{(x,z)\in X_s^{IP}}\{c^\top x-\lambda^\top z\},
\qquad D_s(\lambda;y^k)=g_s(\lambda)+\lambda^\top y^k. \tag{L-oracle}
\]

Der zugehörige Cut lautet

\[
\boxed{\theta_s\ge g_s(\lambda)+\lambda^\top y.} \tag{L-cut}
\]

Bei exakt optimalem \((\bar x,\bar z)\) ist der Achsenabschnitt \(g_s(\lambda)=c^\top\bar x-\lambda^\top\bar z\).

**Gültigkeitsbeweis [M]:** Für jedes \(y\in Y^{IP}\) ist \((x_s(y),z=y)\) eine zulässige Wahl im inneren Minimierungsproblem. Also

\[
g_s(\lambda)\le Q_s(y)-\lambda^\top y,
\quad\text{somit}\quad g_s(\lambda)+\lambda^\top y\le Q_s(y).
\]

Das gilt für **jedes** \(\lambda\), nicht nur für einen optimalen Multiplikator. Die Suche nach besseren Multiplikatoren verbessert die Stärke; sie begründet nicht erst die Gültigkeit.

Der Cut ist global gültig für das ganzzahlige Originalproblem. Er kann bei fraktionalem \(y\) über dem klassischen \(Q_s(y)\) liegen – gerade darin besteht die Verstärkung. „Gültig“ darf deshalb nicht fälschlich als „liegt auch überall unter der stetigen LP-Wertfunktion“ getestet werden.

Die Öffnungskosten \(f\) gehören nicht in dieses Unterproblem: Sie bleiben im Master. Alle \(z_i\) sind binär. Eine selektive Relaxierung wäre BDD4 und ist nicht vorgesehen.

### B3.5 – SB-Cut und seine Beziehung zum LP-Cut · Status: aktiv

[P] SB verwendet \(\lambda=\widehat\lambda_s\) aus dem aktuellen Kopie-LP und löst einmal (L-oracle). Die Steigung bleibt fest; der Achsenabschnitt wird durch die Ganzzahligkeit angehoben.

[M] Bei exakt gelösten Problemen gilt mit \(g_s^{LP}\) als stetiger Version von \(g_s\):

\[
g_s^{LP}(\widehat\lambda_s)
=Q_s(y^k)-\widehat\lambda_s^\top y^k,
\quad g_s(\widehat\lambda_s)\ge g_s^{LP}(\widehat\lambda_s).
\]

Der SB-Cut dominiert somit den parallelen LP-Cut. Ist \(y^k\) selbst binär, ist \(z=y^k\) zulässig; dann stimmen beide Cutwerte am Anker überein. Eine Anhebung bei dieser identischen Steigung ist dort nicht möglich.

Bei vorzeitigem MILP-Abbruch muss diese Dominanz für die zertifizierte MILP-Schranke noch nicht sichtbar sein. Dann bleibt zumindest der vorhandene klassische Cut gültig; es darf kein vermeintlich stärkerer Cut aus dem inneren Incumbent konstruiert werden.

### B3.6 – Was die Konvexifizierung garantiert · Status: aktiv

[P,M] Die unbeschränkte Multiplikatorsuche beschreibt für das jeweilige ganzzahlige Unterproblem dessen Konvexifizierung. Der im Paper formulierte exakte Wurzelabschluss bezieht sich auf die entsprechende vollständige Struktur und die theoretisch vollständige Cut-Erzeugung.

Für die hier festgelegte **szenarioweise** Zerlegung folgt daraus keine allgemeine Garantie, dass die Wurzellücke null wird. Die Konvexifizierung jedes Szenarios mit anschließend gemeinsamem \(y\) kann schwächer sein als die Konvexifizierung des gesamten gekoppelten Problems. Unterschiedliche Szenarien können bei demselben fraktionalen \(y\) unterschiedliche Mischungen ganzzahliger Standortvektoren nutzen.

Zusätzlich werden Multiplikatorsuche und Root-Schleifen praktisch begrenzt. Eine verbleibende Wurzellücke ist daher kein Widerspruch zur Cut-Gültigkeit. Branch-and-Cut bleibt Bestandteil des Lösungsverfahrens.

## S4. Äußere Phasen und Branch-and-Cut

**Säulenaussage [P]:** Die aufwendigen BDD-Cuts werden an der Wurzel erzeugt. Der Ablauf ist LP → SB → Lagrange. Anschließend bleibt die ganzzahlige Suche zur Schließung der Restlücke verfügbar.

### B4.1 – Initialisierung und eine äußere Iteration · Status: aktiv

[K] Eine äußere Iteration bezeichnet einen vollständigen Durchlauf mit einem gemeinsamen Masterpunkt:

1. aktuellen Master lösen und \(y^k,\theta^k\) sowie seine gültige untere Schranke bestimmen;
2. Szenarien am unveränderten \(y^k\) bearbeiten;
3. gemäß aktueller Phase Cuts erzeugen und verletzte Cuts übernehmen;
4. Master mit den neuen Cuts erneut lösen; erst dessen Schranke bewertet die äußere Verbesserung.

Zähler werden nicht pro Szenario oder pro innerem Multiplikatorschritt erhöht. Szenarien können nacheinander bearbeitet werden; für die Papervergleichbarkeit gilt zunächst ein Thread.

[M] Ist der aktuelle Mastervektor bereits binär und sind alle seine Szenarien vollständig geprüft, wird sein tatsächlicher Gesamtwert unmittelbar als UB-Kandidat verwendet. Das gehört auch zum Kern und benötigt keinen Kandidatenpool. Ein nur näherungsweise ganzzahliger Vektor wird vor einer UB-Übernahme auf den tatsächlich verwendeten binären Vektor festgelegt und dessen Zulässigkeit/Kosten erneut abgesichert.

Vor dem ersten Master-Solve sind \(Y^{LP}\) und \(\theta_s\ge0\) vorhanden. Eine Anfangs-UB ist mathematisch nicht Voraussetzung der Cut-Erzeugung. [K] Für die Implementierung ist seit Schritt 3 die einmalige vollständige Bewertung des all-open-Vektors als gemeinsame Startkonvention festgelegt (B6.7). Dies ist keine im Paper nachgewiesene Startheuristik. Bis zur vollständigen Bewertung bleibt UB unendlich.

### B4.2 – Phase 1: klassische LP-Cuts · Status: aktiv

- Masterdomäne: \(Y^{LP}\).
- Pro Szenario: (LP-copy); bei Zulässigkeit (LP-cut), sonst (FEAS-LP) und (FEAS-cut).
- Keine ganzzahligen Lagrange-Unterprobleme, keine Multiplikatorsuche.
- Cuts bleiben bei jedem Phasenwechsel erhalten.

### B4.3 – Phase 2: SB-Cuts · Status: aktiv

- Masterdomäne weiterhin \(Y^{LP}\).
- Am aktuellen \(y^k\) wird je Szenario der aktuelle LP-Dualvektor \(\widehat\lambda_s\) ermittelt.
- Mit festem \(\widehat\lambda_s\) wird das vollständig ganzzahlige (L-oracle) gelöst.
- Sein gültiger Achsenabschnitt ergibt den SB-Cut.
- Bei Unzulässigkeit bleibt es beim klassischen Zulässigkeits-Cut.

**Übergang 1 → 2:** Liegen LP-Werte bereits am exakt gleichen Punkt für exakt das gleiche Szenariomodell vor, können sie weiterverwendet werden. Das ist der Fall, in dem die Steigung des letzten LP-Cuts zum ersten SB-Cut gehört. Wurde der Masterpunkt inzwischen geändert, ist ein neues LP nötig.

**Innerhalb Phase 2:** Nach dem SB-Cut entsteht gegebenenfalls ein neuer Masterpunkt; dafür werden neue LP-Dualwerte berechnet. Dies ist kein Rücksprung in Phase 1, sondern Bestandteil der SB-Erzeugung. Ein zusätzlicher klassischer Cut ist zulässig und bei exaktem SB parallel dominiert. [K] Bei schwächerer zertifizierter SB-Schranke bleibt der klassische Cut ausdrücklich als Rückfall verfügbar.

### B4.4 – Phase 3: Lagrange-Cuts · Status: aktiv

- Masterdomäne weiterhin \(Y^{LP}\).
- Am aktuellen Punkt je Szenario: LP-Dualwerte ermitteln oder identische gültige Ergebnisse wiederverwenden.
- Mit diesen Werten den SB-Startsolve durchführen beziehungsweise wiederverwenden.
- Multiplikatorsuche nach S5 ausführen.
- Den besten im Suchlauf verfügbaren **zertifizierten** Cut am aktuellen Anker übernehmen, soweit er verletzt ist [K].

**Übergang 2 → 3:** Der aktuelle LP-Dualvektor ist der Start. Der zuletzt in Phase 2 verwendete Vektor ist nur dann derselbe Start, wenn er zum unveränderten aktuellen Punkt gehört. Es gibt keine festgeschriebene „letzte Steigung für alle weiteren Iterationen“.

[K] Jeder neue Masterpunkt beginnt eine neue lokale Multiplikatorsuche mit seinem LP-Start. Ein szenarioübergreifendes oder ankerübergreifendes Gedächtnis ist nicht Bestandteil des Kerns. Vorhandene äußere Master-Cuts bleiben selbstverständlich erhalten.

### B4.5 – Phasenwechsel und äußeres Abbrechen · Status: aktiv

[P] Nach drei aufeinanderfolgenden äußeren Iterationen ohne Verbesserung der Wurzelschranke endet die aktuelle Phase; Phase 1 wechselt zu 2, Phase 2 zu 3, Phase 3 beendet die Wurzelverstärkung.

[K] „Verbesserung“ wird anhand der nach dem jeweiligen Cut-Durchlauf neu berechneten Master-Schranke gemessen. Der Zähler wird beim Phasenwechsel zurückgesetzt. Eine bloße Veränderung von \(y\), von \(\lambda\) oder der Zahl der Cuts gilt nicht als Verbesserung. Die absolute/relative Verbesserungstoleranz ist in B6.5 verbindlich festgelegt.

Falls keine verletzten Cuts mehr gefunden werden, zählt eine erneute unveränderte Iteration als ohne Verbesserung. Eine spätere Optimierung darf solche identischen Wiederholungen überspringen, wenn sie denselben Phasenübergang erzeugt und die protokollierte Logik nachvollziehbar bleibt.

Ein Gesamtzeitlimit oder eine erreichte globale Gap-Toleranz kann früher stoppen. Ein Zeitlimit wird nicht als nachgewiesene Optimalität ausgegeben. Root-only-Versuche enden nach der Wurzelphase und starten keinen Baum.

### B4.6 – Branch-and-Cut nach der Wurzel · Status: aktiv

[P] Alle Wurzelcuts bleiben erhalten; die Standortvariablen werden als binär durchgesetzt. Bei jedem potenziellen ganzzahligen Incumbent werden die tatsächlichen Szenariokosten kontrolliert.

1. Kandidaten \(y\) auf Ganzzahligkeit und Masterzulässigkeit prüfen.
2. Szenario-LPs lösen.
3. Bei tatsächlicher Unzulässigkeit einen klassischen Zulässigkeits-Cut setzen und den Kandidaten verwerfen.
4. Bei unterschätzten Szenariokosten die verletzten klassischen Optimalitäts-Cuts setzen.
5. Einen Kandidaten erst nach vollständiger Prüfung als zulässige Originalproblem-Lösung bewerten.

Die im Master stehenden \(\theta_s\) sind keine ungeprüften tatsächlichen Transportkosten. Ein Kandidat kann als Standortvektor bereits eine gültige Originalproblem-UB liefern, obwohl seine bisherige \(\theta\)-Belegung noch durch Cuts korrigiert werden muss.

Die BDD-spezifische SB-/Lagrange-Verstärkung wird gemäß Paper ausschließlich an der Wurzel eingesetzt. Klassische Cuts an ganzzahligen Kandidaten reichen bei stetigem Rekurs für die weitere exakte Benders-Logik. Die konkrete Callback-Realisierung steht in B4.8/B4.9. Solverinterne Schnitte und Presolve sind separat zu dokumentierende Einstellungen; sie dürfen die eigene Benders-Prüfung nicht ersetzen.

### B4.7 – Gesamtablauf als verbindliches Pseudoprogramm · Status: aktiv

```text
Lade und prüfe eine Originalinstanz.
Bilde Y_LP, D_max, Szenario-Unterprobleme und Master mit theta_s >= 0.
Initialisiere gültige LB und gegebenenfalls vollständig geprüfte UB.

Für Phase in [LP, SB, LAGRANGE]:
    Setze den äußeren Stagnationszähler auf null.
    Solange nicht drei Iterationen stagnieren und kein Gesamtstopp gilt:
        Löse den aktuellen kontinuierlichen Master -> y^k, theta^k, LB_vorher.
        Für jedes Szenario s:
            Löse/verwende das zum aktuellen Punkt gehörende Kopie-LP.
            Falls unzulässig:
                Erzeuge ausschließlich einen klassischen Zulässigkeits-Cut.
            Sonst:
                Phase LP: klassischer Optimalitäts-Cut.
                Phase SB: ganzzahliger Oracle-Solve bei aktuellem LP-Lambda.
                Phase LAGRANGE: SB-Start und lokale Suche gemäß S5.
                Verwende ausschließlich einen nach S6 gültigen Cut-Achsenabschnitt.
            Übernimm verletzte Cuts.
        Optional E2: prüfe qualifizierte Pool-Kandidaten vollständig.
        Löse den aktualisierten Master -> LB_nachher.
        Aktualisiere Stagnationszähler, globale Schranken und Protokoll.

Falls Root-only oder Gesamtstopp: gib Schranken und Status aus.
Sonst: starte/setze Branch-and-Cut mit allen bisherigen Cuts fort.
Prüfe jeden ganzzahligen Kandidaten mit klassischen Szenario-LPs.
Beende nach nachgewiesener Gap-Toleranz oder Ressourcenlimit.
```

Eine Phase darf nicht aufgrund des Zeitablaufs fälschlich als mathematisch ausgeschöpft protokolliert werden. Nicht zu Ende bearbeitete Szenariodurchläufe sind kenntlich zu machen.

## S5. Suche nach Lagrange-Multiplikatoren

**Säulenaussage [P,U]:** Für jedes Szenario und den aktuellen Masterpunkt wird die in §4.1 beschriebene quadratisch regularisierte Schnittflächenmethode verwendet. Das illustrative Subgradientenbeispiel aus Anhang C ist kein Ersatz für dieses experimentelle Verfahren.

### B5.1 – Lokales konkaves Dualproblem · Status: aktiv

\[
\max_{\lambda\in\mathbb R^n}D_s(\lambda;y^k)
=\max_\lambda\min_{(x,z)\in X_s^{IP}}
\{c^\top x+\lambda^\top(y^k-z)\}. \tag{LD}
\]

[M] Als Minimum affiner Funktionen ist \(D_s\) konkav. Ein exakt optimaler innerer Punkt liefert den **Supergradienten** \(y^k-\bar z\) der konkaven Maximierungsfunktion. Bei Formulierung als Minimierung von \(-D_s\) spricht man entsprechend von einem Subgradienten. Diese Vorzeichenunterscheidung ist im späteren Code zu erhalten.

[M] Das unregularisierte Maximum muss an einem fraktionalen Masterpunkt nicht endlich sein: Liegt \(y^k\) außerhalb der konvexen Hülle der im ganzzahligen Unterproblem zulässigen Standortvektoren, kann (LD) nach oben unbeschränkt sein, obwohl das klassische Transport-LP zulässig ist. Beispiel: drei Standorte mit Kapazität zwei und Gesamtnachfrage drei. Der LP-Master erlaubt \(y^k=(0{,}5,0{,}5,0{,}5)\), während ganzzahlig mindestens zwei Standorte geöffnet sein müssen. Für \(\lambda=-a\mathbf1\) wächst \(D_s\) mindestens linear mit \(a/2\). Jeder bei endlichem Multiplikator korrekt erzeugte Cut bleibt trotzdem gültig. Das regularisierte Suchproblem mit mindestens einer Modellfläche und \(\delta_t>0\) hat einen endlichen Optimalwert; die begrenzte Suche ist nicht mit einer garantierten endlichen Lösung von (LD) gleichzusetzen.

### B5.2 – Regularisiertes Multiplikatorproblem · Status: aktiv

[P] Ein bisher gefundener zulässiger innerer Punkt \((x^v,z^v)\) erzeugt

\[
D_s(\lambda;y^k)\le c^\top x^v+(y^k-z^v)^\top\lambda.
\]

Die rechte Seite ist eine **obere** affine Schranke an die konkave Dualfunktion. Sie ist kein Benders-Cut im äußeren Master. Das innere Suchmodell lautet:

\[
\begin{aligned}
\max_{\lambda,\eta}\quad &\eta-\frac{\delta_t}{2}\|\lambda-\lambda^{t-1}\|_2^2,\\
\text{s.t.}\quad &\eta\le c^\top x^v+(y^k-z^v)^\top\lambda
\quad\text{für alle bisher im Suchlauf aufgenommenen }v.
\end{aligned} \tag{PROX}
\]

[P] \(\delta_t=10^{-2}/(t+1)\). Das Zentrum ist der **vorherige Multiplikator**, nicht ein laufender Mittelwert von Masterpunkten, kein Kernpunkt und nicht automatisch der beste bisherige Multiplikator. Das ist eine wichtige Grenze für spätere Repo-Übernahmen.

[M] Ein innerer zulässiger, aber nicht optimaler MILP-Punkt reicht für diese obere Modellfläche aus. Für den äußeren Benders-Cut reicht derselbe Punkt allein dagegen nicht aus; dort gilt S6. Der regularisierte Zielfunktionswert von (PROX) ist ebenfalls kein gültiger Cut-Achsenabschnitt.

### B5.3 – Innere Iteration · Status: aktiv

```text
Eingabe: Szenario s, fester aktueller Anker y^k, aktueller LP-Dualvektor lambda_hat.
Setze lambda^0 = lambda_hat.
Löse das ganzzahlige Oracle bei lambda^0 (SB-Start).
Speichere eine zulässige innere Lösung als erste obere Modellfläche.
Speichere den gültigen SB-Cut und seinen zertifizierten Wert am Anker.

Für t = 1, ..., kappa:
    Löse PROX mit Zentrum lambda^(t-1) und delta_t.
    Erhalte lambda^t.
    Löse das ganzzahlige Oracle bei lambda^t.
    Sichere den unteren Oracle-Bound als Grundlage des äußeren Cuts.
    Falls eine zulässige innere Lösung vorliegt:
        ergänze ihre obere Modellfläche in PROX.
    Behalte den Cut mit bestem zertifiziertem Wert am festen Anker.
    Prüfe die Verbesserung gegenüber dem vorherigen inneren Schritt.
    Stoppe nach Paper-Heuristik, Iterationslimit oder Ressourcenlimit.

Gib den besten gültigen Cut dieses Suchlaufs zurück.
```

[K] \(t=0\) bezeichnet den SB-Start, \(t\ge1\) die Multiplikatorupdates. \(\kappa=10\) begrenzt hier die Updates; somit höchstens elf Oracle-Solves einschließlich Start, sofern kein Ergebnis wiederverwendet wird. Der Papertext spezifiziert die Zählweise des Starts nicht eindeutig. Diese Konvention ist zu protokollieren und vor einem strikten Vergleich mit dem Originalcode nochmals abzugleichen.

[K] Kann kein zulässiger innerer Punkt für die nächste Modellfläche gewonnen werden, endet der Suchlauf mit dem besten bereits verfügbaren gültigen Cut. Ein Solverfehler wird nicht als reguläre Stagnation interpretiert. Bei aktiviertem E1 werden die dort fixierten Komponenten zusätzlich in (PROX) festgehalten.

### B5.4 – Abbruchkriterien und ihre Aussage · Status: aktiv

[P] Der Papertext verwendet \(\gamma=0{,}1\), bezeichnet als Verbesserung von \(\gamma\%\), also **0,1 % = 0,001 relativ**, und \(\kappa=10\). Er beschreibt das Ende der Suche, wenn der neue Multiplikator den Cut gegenüber dem vorigen Schritt nicht ausreichend anhebt.

[K] Bewertet wird der zertifizierte Wert des Cuts **am unveränderten Anker**:

\[
\ell_t=L_s(\lambda^t)+(\lambda^t)^\top y^k.
\]

Hier ist \(L_s\le g_s\) die innere untere Schranke, bei exaktem Solve \(L_s=g_s\). Ein Rückgang beendet die Suche ebenfalls; zurückgegeben wird trotzdem der beste vorherige Cut.

[K] Der Preprint nennt keine vollständige Formel für nullnahe oder negative Werte. Seit Schritt 3 gilt verbindlich B6.5: Verbesserung größer als 1e−7 + 0,001 max(1, |ℓ_(t−1)|). Diese Ergänzung ist keine wörtlich replizierte Paperregel.

Diese Stopps sind **Rechenzeitheuristiken**, keine Optimalitätszertifikate für (LD). Insbesondere sind folgende Regeln nicht als Optimalitätsnachweis zulässig:

- kleines \(\|z^t-z^{t-1}\|\);
- kleiner Schritt \(\|\lambda^t-\lambda^{t-1}\|\);
- eine einzelne geringe Verbesserung;
- die Annahme, dass ein fertiger Cut \(z=y^k\) erfordert.

[M] Bei einem exakt gelösten inneren Problem ist \(z=y^k\) hinreichend für Null-Supergradient und damit Dualoptimalität, aber nicht notwendig. Bei fraktionalem \(y^k\) und binärem \(z\) ist diese Gleichheit meist unmöglich. Am Knick einer konkaven Funktion kann null in der konvexen Hülle mehrerer Supergradienten liegen, obwohl keiner einzeln null ist.

## S6. Zertifizierte Cuts, Schranken und numerische Verantwortung

**Säulenaussage [M,U]:** Eine stärkere Zahl ist nur dann eine Verbesserung, wenn sie weiterhin ein gültiges Zertifikat ist. Ein Zeitlimit oder eine heuristische Suche darf niemals eine ungültige untere Schranke erzeugen.

### B6.1 – Innerer MILP-Bound und Incumbent · Status: aktiv

Für das Minimierungsproblem (L-oracle) seien

\[
L_s(\lambda)\le g_s(\lambda)\le U_s(\lambda),
\qquad U_s(\lambda)=c^\top\bar x-\lambda^\top\bar z
\]

eine nachgewiesene untere Schranke und der Wert einer zulässigen inneren Lösung.

Der sichere Cut ist

\[
\boxed{\theta_s\ge L_s(\lambda)+\lambda^\top y.} \tag{certified-cut}
\]

Wird ein verschobenes Oracle mit Ziel \(c^\top x-\lambda^\top(z-y^k)\) gelöst, enthält dessen Bound bereits \(\lambda^\top y^k\). Der Cut lautet dann \(\theta_s\ge L_s^{shift}+\lambda^\top(y-y^k)\). Die beiden Formen dürfen nicht vermischt werden.

[P,M] Die Korrektur aus Proposition 4 ist äquivalent: Aus \(\varepsilon_{abs}=U_s-L_s\) folgt

\[
\theta_s\ge c^\top\bar x+\lambda^\top(y-\bar z)-\varepsilon_{abs}
=L_s+\lambda^\top y.
\]

**0,5 % ist ein Solverabbruchparameter, kein additiver Fehler von 0,005 Zielfunktionseinheiten.** Die tatsächliche absolute Differenz muss aus den Solverwerten kommen. Bei unbekanntem Bound wird kein Cut aus dem Incumbent allein erzeugt. Der letzte gültige klassische/SB-Cut bleibt nutzbar.

Numerische Solver-Bounds sind Zertifikate im Rahmen der dokumentierten numerischen Toleranzen, keine automatisch rational exakt bewiesenen Werte. Erforderlich sind konsistente Skalierung, Prüfung von Zulässigkeit/Dualzulässigkeit und ein klarer Umgang mit Solverstatus und nichtendlichen Werten. Ein beliebiger pauschaler Sicherheitsabschlag ersetzt diese Prüfungen nicht.

### B6.2 – Globale Schranken · Status: aktiv

Eine Originalproblem-UB entsteht aus einem einzigen gemeinsamen, binären und vollständig geprüften Standortvektor:

\[
UB(y)=f^\top y+\sum_s p_sQ_s(y),\qquad y\in Y^{IP}. \tag{UB}
\]

Zulässige, noch nicht optimale Transportlösungen liefern ebenfalls eine gültige, eventuell schlechtere UB. Soll die genaue Kandidatenbewertung verwendet werden, werden die stetigen Rekurs-LPs optimal gelöst.

Die Wurzel-LB ist der optimale Wert des aktuellen kontinuierlichen Masters beziehungsweise eine gesicherte Solver-Untergrenze. Im Suchbaum ist die **globale** Branch-and-Bound-Untergrenze maßgeblich, nicht die Zielfunktion irgendeines gerade bearbeiteten Knotens. Die beste UB wird nur mit vollständig geprüften zulässigen Lösungen aktualisiert.

Ein innerer Wert \(U_s(\lambda)\) ist eine obere Schranke für das **innere Minimierungsproblem**, aber keine globale Originalproblem-UB. Ebenso wenig sind ein einzelner Szenariokostenwert, ein fraktionaler Masterpunkt oder ein ungeprüfter Pool-Vektor eine globale UB.

Die Werte \(D_s\), \(L_s\) und die obere Modellfläche aus (PROX) sind von der globalen LB/UB zu trennen. Ein Solve des ursprünglichen Kopie-LPs pro Multiplikatoriteration ist nicht erforderlich: Die untere Oracle-Schranke stammt aus dem jeweiligen MILP-Solve.

### B6.3 – Fehler- und Abbruchfälle · Status: aktiv

| Ereignis | Verbindliches Verhalten |
|---|---|
| LP optimal, primal und dual konsistent | klassischen Cut erzeugen |
| LP unzulässig, Punkt ist masterzulässig | klassischen Zulässigkeitsmechanismus/Diagnose ausführen |
| MILP optimal | optimalen Wert und zugehörige Lösung getrennt speichern |
| MILP Zeitlimit, endlicher gültiger Bound | Cut aus dem Bound erlaubt; Güte/Abbruchstatus dokumentieren |
| MILP Incumbent, aber kein verwertbarer Bound | daraus keinen äußeren Cut erzeugen |
| kein Incumbent für nächste PROX-Modellfläche | lokale Suche beenden oder gültiges vorhandenes Ergebnis nutzen |
| numerisch unklarer oder inkonsistenter Status | keine behauptete Optimalität und keinen ungesicherten Cut; Diagnose |
| Gesamtzeit-/Speicherlimit | beste gültige Schranken und unvollständigen Status ausgeben |
| globale LB größer als geprüfte UB jenseits Toleranz | Korrektheitsfehler; Ergebnis nicht als Erfolg akzeptieren |

[K] Die beste nachgewiesene globale LB und UB werden monoton geführt. Cut-Löschung ist kein Bestandteil des ersten Konzeptes. Unverletzte oder doppelte Cuts dürfen später technisch vermieden werden, ohne die mathematische Familie zu verändern.

## S7. Vereinfachter Kern und später zuschaltbare Paper-Erweiterungen

**Säulenaussage [U]:** Zunächst wird der BDD3-Kern getestet. Die folgenden Erweiterungen gehören zum späteren Implementierungsumfang, werden jedoch separat einschaltbar. Sie ändern nicht die Kernmethode.

### B7.1 – Zwei klar benannte Profile · Status: aktiv

| Bestandteil | `BDD3-Kern` | `BDD3-Paper-Erweiterungen` |
|---|---|---|
| CFL-S, identische Originaldaten, Multi-Cut-Master | aktiv | identisch |
| LP → SB → Lagrange an der Wurzel | aktiv | aktiv |
| vollständig binäre Kopien | aktiv | aktiv |
| klassische Zulässigkeits-Cuts | aktiv | aktiv |
| Branch-and-Cut / klassische Prüfung ganzzahliger Kandidaten | aktiv | aktiv |
| E1: sichere Variablen-/Multiplikatorfixierung | aus | einschaltbar |
| E2: Kandidatenpool für bessere UB | aus | einschaltbar |
| E3: frühes Beenden innerer MILPs bei 0,5 % mit Korrektur | aus | einschaltbar |
| verstärkte/Lagrange-Zulässigkeits-Cuts | ausgeschlossen | ausgeschlossen |
| selektive Ganzzahligkeit wie BDD4 | ausgeschlossen | ausgeschlossen |

[K] Im Kern werden innere MILPs bis zum nach Solvermaßstab nachgewiesenen Optimum gelöst, soweit das Ressourcenlimit dies erlaubt. Auch bei einem ungeplanten Abbruch gilt stets S6. Das erweiterte Profil aktiviert die geplante frühere Beendigung. Somit sind sowohl die Vereinfachung als auch die Abweichung von der experimentellen Paper-Konfiguration sichtbar.

Das erweiterte Profil bezeichnet **BDD3 für CFL-S im vereinbarten Umfang mit klassischen Zulässigkeits-Cuts**, nicht sämtliche im Artikel vorgeschlagenen Methoden. Es ist erst nach Daten- und Quellenabgleich als Replikationskonfiguration zu kennzeichnen.

### B7.2 / E1 – Fixierung nach Proposition 3 · Status: Alternative; später implementieren

[P] Für das jeweilige Szenario und den aktuellen Punkt werden anhand des LP-Starts ausgewählt:

\[
F_s^k=\{i:y_i^k\ge1-\widetilde\varepsilon,\ \widehat\lambda_{s,i}\ge\upsilon\},
\qquad \widetilde\varepsilon=0{,}01,\quad\upsilon=100.
\]

Fixiert werden in der lokalen Suche

\[
\lambda_i=\widehat\lambda_{s,i},\qquad z_i=1\quad(i\in F_s^k).
\]

Alle übrigen \(z_i\) bleiben **binär**. Dies ist keine partielle Ganzzahligkeit und damit kein Wechsel zu BDD4. Das Vorzeichen \(\widehat\lambda_i\ge100\) gilt genau für die in B3.1 definierte Konvention. Es darf nicht ohne Begründung in einen Absolutbetrag oder in „stark negativ“ umgeändert werden.

**Spezifischer Gültigkeitsnachweis für CFL-S [M]:** Erhöht man eine Kopie \(z_i\) auf eins, bleiben bestehende Transporte zulässig: Standortkapazität und Gesamtöffnungskapazität werden größer, keine andere Modellbedingung wird verschärft. Bei \(\lambda_i\ge0\) sinkt außerdem der Term \(-\lambda_i z_i\) oder bleibt gleich. Zu jeder inneren zulässigen Lösung gibt es deshalb eine mindestens ebenso gute Lösung mit diesen Fixierungen. Für einen so fixierten Multiplikator bleibt das innere Minimum unverändert.

Das bloße Fixieren einer Variablen in einem Minimierungsproblem ist allgemein **keine** Relaxierung. Entscheidend ist hier die nachgewiesene Monotonie zusammen mit dem Vorzeichen. Die Einschränkung der **äußeren Multiplikatorsuche** kann dagegen die beste erreichbare Anhebung verringern. Gültigkeit und identische Cut-Stärke sind unterschiedliche Aussagen.

[K] Die Auswahl wird pro Szenario und neuem Anker neu vorgenommen und während dieses Suchlaufs konstant gehalten. Nach einer Modelländerung wäre die Monotonie erneut nachzuweisen. Solange Fixierung oder Vorzeichenprüfung nicht verifiziert ist, bleibt E1 ausgeschaltet.

### B7.3 / E2 – Pool ganzzahliger Kandidaten · Status: Alternative; später implementieren

[P] Innere MILP-Lösungen liefern binäre Standortvektoren \(\bar z\). Diese werden gesammelt. Ein Vektor wird erst ab \(\tau=3\) Vorkommen als Kandidat vollständig bewertet.

Ablauf:

1. Binären Vektor nach geprüfter Ganzzahligkeit eindeutig identifizieren; keine beliebige Rundung eines unzulässigen Vektors.
2. Häufigkeit seiner tatsächlichen Erzeugung in inneren Solves zählen.
3. Ab drei Vorkommen denselben Vektor in **allen** Szenarien prüfen und bewerten.
4. \(f^\top\bar z\) genau einmal und \(p_sQ_s(\bar z)\) je Szenario addieren.
5. Bei Verbesserung UB aktualisieren; aus den zugehörigen optimalen LP-Lösungen klassische Optimalitäts-Cuts erzeugen.

[M] Für CFL-S garantiert die kopierte Gesamtkapazitätsbedingung zwar bereits die theoretische Rekurszulässigkeit aller Szenarien. Die Kosten der anderen Szenarien sind dadurch noch nicht bekannt. Ein einzelnes Szenario ersetzt keine vollständige UB-Bewertung.

Eine frühzeitige Verwerfung während der Bewertung ist zulässig, wenn eine nachgewiesene Untergrenze für die Gesamtkosten bereits mindestens die bestehende UB erreicht. Bei nichtnegativen restlichen Kosten genügen hierzu Öffnungskosten plus bisher exakt berechnete, gewichtete Szenariokosten. Eine Summe bloßer oberer Schätzungen für bereits bearbeitete Szenarien wäre für diesen Ausschluss nicht hinreichend.

[K] Für den späteren Ablauf wird jedes neu ausgeführte innere Solve-Ergebnis höchstens einmal gezählt; Wiederverwendung eines gespeicherten Ergebnisses erhöht die Häufigkeit nicht. Identische Vektoren in verschiedenen Szenarien zählen als verschiedene Erzeugungen. Bereits vollständig bewertete Vektoren werden nicht erneut kostenintensiv bewertet. Diese Details sind im Paper nicht vollständig beschrieben und werden als Projektkonvention protokolliert.

### B7.4 / E3 – Kontrolliert ungenaue innere Solves · Status: Alternative; später implementieren

[P] Die Experimente verwenden eine Subproblem-Gap von 0,5 %. Die mathematische Rechtfertigung liefert Proposition 4. Aktivierung bedeutet:

- frühere MILP-Beendigung anhand der dokumentierten Solver-Gap;
- äußere Cuts ausschließlich mit gültigem Bound oder äquivalenter absoluter Fehlerkorrektur;
- tatsächlichen absoluten und relativen inneren Gap protokollieren;
- zulässige Incumbents weiterhin als obere Modellflächen für (PROX) nutzen.

Die relative Solver-Gap kann wegen des konstanten Terms \(\lambda^\top y^k\) von der Wahl des verschobenen oder unverschobenen Ziels abhängen. [K] Die gespeicherte Schnittstellendefinition verwendet das **unverschobene** Oracle \(g_s\); die Solverkonvention ist in B6.5 festgelegt und auszuweisen. Dass sie genau der Originalimplementierung entspricht, ist derzeit nicht nachgewiesen.

Klassische LP-Cuts benötigen weiterhin eine ausreichend genau primal-dual gelöste LP-Aufgabe. Ein MIP-Gap von 0,5 % ist keine sinnvolle pauschale LP-Dualgenauigkeit.

## 8. Parameter, Versuchstypen und Auswertung

Diese Festlegungen sind keine zusätzlichen Säulen, sondern die dokumentierte Ausgestaltung der obigen Methode.

### 8.1 Paperparameter und ihre Zuordnung

| Parameter | Paperwert | Verwendung/Status |
|---|---:|---|
| \(\delta_t\) | \(10^{-2}/(t+1)\) | Regularisierung in Phase 3; Indexkonvention B5.3 |
| \(\kappa\) | 10 | Grenze der lokalen Multiplikatoriteration |
| \(\gamma\) | 0,1 % | minimale innere Anhebung; Normierung in B6.5 |
| äußere Stagnation | 3 Iterationen | je Wurzelphase |
| Subproblem-Gap | 0,5 % | E3; im vereinfachten Kern ausgeschaltet |
| Gesamt-Gap | 1 % | Beendigung des vollständigen Vergleichsverfahrens |
| \(\widetilde\varepsilon\) | 0,01 | E1, Nähe zur oberen Schranke |
| \(\upsilon\) | 100 | E1, Multiplikatorschwelle |
| \(\tau\) | 3 | E2, Mindesthäufigkeit |
| \(\varepsilon_0,\varepsilon_1\) | 0,01 und 0,1 | gehören zur partiellen Ganzzahligkeit; **für BDD3 nicht verwenden** |
| Threads | 1 | Papervergleich; keine parallele Szenariobearbeitung im Referenzprofil |

[K] Numerische Toleranzen, Gesamt-Gap und Stagnationsnormierung sind seit Schritt 3 in B6.5 festgelegt. Referenz-Gap, eigener globaler Gap und innerer Solver-Gap sind getrennt definiert.

### 8.2 Drei getrennte Versuchszwecke

1. **Korrektheitsversuche:** kleine exakt kontrollierbare Beispiele, enge Toleranzen, Vergleich mit Enumeration/direktem Gesamtmodell. Keine Laufzeitaussage über die Originalbenchmarks.
2. **Erste Kernversuche:** unveränderte ausgewählte Originalinstanzen mit ausgeschalteten E1–E3. Kürzere Limits sind möglich, müssen als solche ausgewiesen werden. Keine reduzierte Szenarienmenge unter dem Namen einer Originalinstanz.
3. **Replikationsversuche:** alle 16 Instanzen, Originaldaten, fest dokumentierte Erweiterungsprofile und Paperparameter.

[P] §6.1 setzt für Root-only-Vergleiche eine Stunde an. §6.2 verwendet für vollständige Läufe zehn Stunden mit höchstens fünf Stunden für die Wurzelbearbeitung. Diese Experimente werden getrennt ausgewertet; ein Root-only-Lauf ist nicht der Wurzelteil eines identisch budgetierten Zehnstundenlaufs.

[P] Die ursprüngliche Umgebung war C++ mit CPLEX 12.7.0 unter Linux, Xeon E7-8837 mit 2,67 GHz, 32 GB RAM, ein Thread. Ein anderer Solver oder ein MacBook M1 mit 8 GB kann dieselbe Mathematik ausführen, gewährleistet aber weder gleiche Laufzeiten noch dieselben Suchpfade. Ein Leistungs- oder Speicherbedarf für eine vollständige Suite ist ohne Messung nicht zertifiziert.

[M] Bei 25–50 Standorten und 50 Kunden enthält ein Szenario 1.250–2.500 kontinuierliche Transportvariablen sowie 25–50 binäre Kopien im Lagrange-Oracle. 250 Szenarien ergeben im direkten Gesamtmodell 312.500–625.000 Transportvariablen. Diese Größenrechnung ist keine RAM-Prognose: Suchbaum, Cuts, Presolve und Modellhaltung können den Speicherbedarf wesentlich verändern.

### 8.3 Messgrößen

Für ein bekanntes, verifiziertes positives Referenzoptimum \(Z^*\):

\[
\text{Root-LB-Lücke}=100\frac{Z^*-LB_{root}}{Z^*},\qquad
\text{Root-UB-Lücke}=100\frac{UB_{root}-Z^*}{Z^*}. \tag{reference-gaps}
\]

Die erste Zahl misst die Qualität der unteren Schranke; die zweite die Qualität der besten tatsächlich gefundenen zulässigen Lösung. Ist keine UB vorhanden, lautet das Ergebnis „keine zulässige Lösung“, nicht null Prozent. Ist \(Z^*\) unbekannt, wird kein vermeintlicher Abstand zum wahren Optimum angegeben.

Für die vorhandenen rationalen Referenzintervalle werden nach B6.8 Intervallgrenzen der Referenzlücken berechnet. Ein gerundet angezeigter Referenzwert wird nicht als mathematisch exaktes Z* eingesetzt. Fehlt eine Referenz, bleiben die Referenzfelder `null` mit Grund; der operative LB/UB-Gap wird trotzdem berichtet.

Der operative Algorithmus verwendet die aktuelle nachgewiesene Lücke zwischen LB und UB, ohne \(Z^*\) vorauszusetzen. Gruppenergebnisse sind Mittelwerte der einzelnen Instanzmetriken; nicht erst Kosten mitteln und daraus einen Gap bilden. Bei fehlenden Werten müssen Anzahl und Umgang explizit angegeben werden.

Zu protokollieren sind mindestens:

- Datenidentität, Profil, aktive Erweiterungen, Solver/Version, Hardware, Threads, Limits und Toleranzen;
- Zeit und Schranken nach jeder Phase sowie am Ende;
- Zahl äußerer Iterationen, Cut-Arten, LP-/MILP-/PROX-Solves;
- zertifizierter Bound und Incumbent pro innerem MILP einschließlich Solverstatus;
- Phase-3-Start, Abbruchgrund, beste erreichte Anhebung und Zahl der Updates;
- global beste UB, Wurzel-LB, globale End-LB und gültiger Endstatus;
- für E1 Anzahl fixierter Komponenten, für E2 Pool-/Bewertungszahlen;
- Referenzoptimum, dessen Herkunft und die daraus abgeleiteten Vergleichslücken.

## 9. Nachgerechnetes Spielbeispiel und Grenzen seiner Aussage

Das Spielbeispiel testet Vorzeichen, Cut-Anhebung und Schrankenlogik. Es repräsentiert nicht die Szenariokopplung, Transportstruktur, Datenformate, Laufzeit oder Speicherlast des Hauptproblems.

[P] Die Aufgabe aus §3 lautet:

\[
\min x:\quad x+15y\ge8,\quad3x+10y\ge13,\quad x+10y\ge7,
\quad2x-10y\ge-1,\quad2x-70y\ge-49,
\quad x\ge0,\ y\in\{0,1\}.
\]

[M] Ihre LP-Rekursfunktion ist genau

\[
Q(y)=\max\left\{0,8-15y,\frac{13-10y}{3},7-10y,5y-\frac12,35y-\frac{49}{2}\right\}.
\]

Das Maximum steht hier für die kleinste Zahl \(x\), die **alle** unteren Schranken gleichzeitig erfüllt. Das Unterproblem bleibt eine Minimierung.

| Prüffall | Nachgerechnetes Ergebnis |
|---|---|
| ganzzahliger Punkt \(y=0\) | \(Q(0)=8\) |
| ganzzahliger Punkt \(y=1\) | \(Q(1)=10{,}5\) |
| vollständige LP-Relaxierung | \(y=0{,}58\), Wert \(2{,}4\) |
| Anker \(y^k=0{,}65\) | \(Q(y^k)=2{,}75\), mögliche LP-Steigung 5 |
| klassischer Cut dort | \(\theta\ge-0{,}5+5y\) |
| \(g(5)\) | \(\min\{8,10{,}5-5\}=5{,}5\), innerer Punkt \((x,z)=(10{,}5,1)\) |
| SB-Cut | \(\theta\ge5{,}5+5y\), Anhebung um **6** |
| verschobener Wert \(D(5;0{,}65)\) | \(5{,}5+5\cdot0{,}65=8{,}75\) |
| \(\lambda=2{,}5\) | beide binären Punkte liefern denselben **inneren Zielfunktionswert** 8 |
| Lagrange-Cut | \(\theta\ge8+2{,}5y\) |
| verschobener Wert \(D(2{,}5;0{,}65)\) | \(9{,}625\) |
| ganzzahliges Gesamtoptimum | 8 bei \(y=0\) |

[M] Beim Gleichstand bei \(\lambda=2{,}5\) bleiben die ursprünglichen Variablenwerte \(x=8\) bei \(z=0\) und \(x=10{,}5\) bei \(z=1\). Der Wert 8 ist im zweiten Fall \(x-\lambda z\), nicht \(x\).

**Korrigierte Inkonsistenzen des Preprints:**

1. §3 nennt eine Anhebung um 6,125; aus beiden Cut-Gleichungen folgt 6. Die 6,125 sind der neue Masterwert bei \(y=0{,}125\) in Anhang C.1.
2. Anhang C.2 beschreibt beim ersten inneren Solve sinngemäß \(x=5{,}5\). Das ist der Zielfunktionswert \(x-5z\); die ursprüngliche Variable ist 10,5.
3. Bei (A.5) mit bereits enthaltenem \(5\bar y\) ist der vollständige Zielfunktionswert 8,75; 5,5 bezeichnet den unverschobenen Achsenabschnitt.
4. Das anfängliche Masterproblem (A.1) ist ohne untere Schranke an \(\theta\) unbeschränkt. Für eine ausführbare Implementierung ist diese Schranke erforderlich. Mit \(\theta\ge0\) kann die konkrete anfängliche Punktfolge von der Darstellung abweichen.

Daher werden die obigen algebraischen Referenzwerte getestet. Eine bis auf jeden Zwischenpunkt identische Nachbildung der gedruckten Toy-Sequenz ist kein Abnahmekriterium.

## 10. Prüfplan und bereits erfolgte Konzeptkontrolle

### 10.1 Mathematische Abnahmekriterien

| Prüfung | Erwartung |
|---|---|
| direktes Kleinmodell vs. Szenariozerlegung | identischer ganzzahliger Zielfunktionswert |
| Wahrscheinlichkeitsskalierung | genau einmalige Gewichtung |
| Kopie-LP vs. festes Transport-LP | gleiche optimale Kosten am selben Punkt |
| LP-Cut am Erzeugungspunkt | Gleichheit innerhalb LP-Toleranz |
| LP-Cut über fraktionaler Domäne | gültige Unterschätzung |
| SB bei LP-optimalem Multiplikator | bei exaktem Solve mindestens paralleler LP-Cut |
| ganzzahliger Anker | SB und klassischer Cut bei gleicher Steigung dort gleich |
| beliebiger Lagrange-Multiplikator | Cut unter \(Q_s(y)\) an allen enumerierbaren binären zulässigen Punkten |
| vorzeitiger innerer Abbruch | Cut aus Bound gültig; Incumbent allein nicht als Cut zertifizieren |
| verschobene/unverschobene Darstellung | identischer äußerer Cut |
| innere Modellfläche | obere Schranke an \(D_s\), keine Verwechslung mit äußerem Cut |
| Fixierung E1 | gleicher innerer Optimalwert unter nachgewiesenen Voraussetzungen |
| effektive Gesamtkapazität D_eff | Szenariozulässigkeit an jedem zulässigen Masterpunkt; Roh-RHS-Äquivalenz gesondert geprüft |
| Pool-Kandidat | globale UB erst nach vollständiger Kostenbewertung |
| Ganzzahligkeit | alle nicht fixierten Kopien binär; keine unbemerkte BDD4-Relaxierung |
| Phasenübergang | neue LP-Dualwerte bei neuem Anker, alle gültigen Cuts bleiben erhalten |
| endgültige Schranken | \(LB\le Z^*\le UB\) im vollständig kontrollierbaren Kleinfall |

Für einen klassischen Zulässigkeits-Cut ist ein gesonderter künstlicher Rekurs-Testfall mit unzulässigem, aber für dessen Testmaster zulässigem Punkt erforderlich. Ein regulärer CFL-S-Benchmarklauf mit (B.7) eignet sich dafür gerade nicht. Der Test verändert weder die Originalinstanzen noch das produktive Mastermodell.

### 10.2 Umfang der Prüfung in Schritt 1

Die Modell- und Cut-Gleichungen wurden aus der Primärquelle rekonstruiert und algebraisch gegengeprüft. Insbesondere wurden die Gültigkeitsrichtung der inneren Bounds, die vollständige Kopieintegralität, die Fixierungsvoraussetzungen, die Rolle der Szenariogewichte und die Toy-Rechnungen geprüft.

Zusätzliche unabhängige Rechenprüfungen und ihr ausführbarer Nachweis stehen in `tmp/bdd3_schritt1/pruefung.py` und `tmp/bdd3_schritt1/pruefbericht.md`. Sie verwenden synthetische Kleinstmodelle und direkte LP-/Enumerationsrechnungen, keinen vorhandenen Projektcode und keine bereits implementierte BDD-Schleife. Die Ergebnisse sind keine Performanceprüfung der Originalinstanzen und kein End-to-End-Test einer noch nicht existierenden Implementierung.

**Prüfergebnis:** Die ausgeführten Prüfgruppen sind erfolgreich. Dazu zählen 10.368 Prüfungen klassischer Cuts auf einem fraktionalen Raster, 80 Szenario-/Multiplikatorkombinationen mit vollständiger Enumeration der zulässigen binären Punkte sowie exakte rationale Rechnungen zum Spielbeispiel. Die detaillierten Resultate und die Quellenprüfsumme stehen im Prüfbericht.

### 10.3 Zusätzliche Kontrolle in Schritt 3

Die neuen numerischen Zertifikatsformeln wurden unabhängig gegen direkt gelöste kleine LPs geprüft: 9.801 klassische Cutprüfungen, weitere 9.801 nach absichtlicher Störung der Dualwerte, 1.250 FEAS-Wertfunktionsprüfungen sowie 101 Master-Zertifikate. Hinzu kommen exakte rationale Kontrollen für PROX, ein unbeschränktes fraktionales Dualproblem und die Bound-Korrektur sowie Gap-Grenzfälle. Alle 13 Prüfgruppen bestanden. Säulenübersicht und sieben Säulenaussagen sind gegenüber Schritt 1 unverändert; der Schritt-2-Snapshot ist unverändert erhalten.

Nachweis: `tmp/bdd3_schritt3/pruefung.py`, `pruefergebnisse.json` und `pruefbericht.md`. Diese Prüfung verwendet SciPy/HiGHS und rationale Arithmetik. Sie bestätigt keine bereits funktionierende Gurobi-Anbindung, keinen ausgeführten Callback und keine Laufzeit auf Originalinstanzen. Diese Abnahmetore bleiben ausdrücklich Teil von Schritt 4.

### 10.4 Abschlusskontrolle nach den endgültigen Entscheidungen

Am 30.10.2026 wurden die 13 Formel-/Integritätsprüfgruppen erneut erfolgreich ausgeführt. Zehn zusätzliche Abschlussprüfgruppen bestätigen alle acht Entscheidungsfestlegungen, 43 eindeutige Bausteine mit aufgelösten Verweisen, unveränderte Säulen und Originaldaten sowie die konkretisierte Datenrepräsentation. Alle 16 Dateien wurden erneut gelesen und geprüft; die 2.347 negativen Rohwerte und die drei D_eff-Abweichungen sind bestätigt. Die vier Referenzzertifikate wurden unabhängig mit rationaler Arithmetik erneut kontrolliert: duale Zulässigkeit, exakte Zielfunktionswerte und Kapazitäten sämtlicher 250 Szenarien. Die neuen Referenzgap-Intervallformeln bestanden 909 rationale Testfälle.

Nachweise stehen unter `tmp/bdd3_abschluss/`, zusammengefasst in `pruefbericht.md`. Frühere Prüfergebnisse bleiben unverändert. Diese Abschlusskontrolle prüft die Spezifikation und ihre Datengrundlage; die Implementierungsabnahme aus B7.6 steht planmäßig noch aus.

## 11. Verbindlicher Abschluss der acht offenen Punkte

Die Nummern A1–A8 beziehen sich auf die zuletzt besprochene Liste. Alle acht **Vorgehensentscheidungen sind geschlossen**. Eine Entscheidung über den Umgang mit fehlender Evidenz ersetzt deren späteren Nachweis nicht.

| ID | Thema | Verbindliche Entscheidung | Späterer Nachweis |
|---|---|---|---|
| A1 | negative Originalnachfragen | Bodur-Archiv, unveränderte Rohdaten; Modellnachfrage d=max(r,0), keine Beträge; B1.4 | Importtests aller 16 Dateien gegen gesicherte Prüfsummen und Audit |
| A2 | Gesamtkapazität im Master | D_max=D_eff in Master und Kopiedomäne; keine Rundung; B2.1/B1.4 | insbesondere cap113/114/124 mit D_eff>D_raw testen |
| A3 | historische BDD-Dateninterpretation | reproduziert wird das veröffentlichte Bodur-RHS-Problem mit dokumentierter Masterverstärkung; `bdd_run_identity: unconfirmed` bleibt sichtbar | historische Run-Identität ist kein Start-/Abnahmetor dieses Implementierungsauftrags; keine Behauptung identischer publizierter BDD-Tabellenläufe |
| A4 | zwölf fehlende Referenzoptima | vier vorhandene rationale Intervalle als Referenzen; weitere Referenzen unabhängig und getrennt ermitteln; ohne Nachweis nur LB/UB und operative Gap berichten; B6.8 | neue Zertifikate oder dokumentierte Referenzintervalle, keine erfundenen Punktoptima |
| A5 | finale Journalfassung | CIRRELT-2019-27 ist verbindlicher Methodenstand; Abschnitt 0.2 | Journalabgleich nur für einen später zusätzlich gewünschten Journal-Replikationsanspruch |
| A6 | Umgebung und Lizenz | neue native ARM64-Umgebung, Python 3.12 und gurobipy 13.0.1; Funktions-/Größentest vor Integration; B2.4 | tatsächlich installierte Versionen, Lizenzbetrieb und LP/MILP/QP-/Callbacktests |
| A7 | tatsächliche Implementierungsprüfung | gestufte Abnahme von Daten und kleinen Oracles über drei Phasen/Baum zu E1–E3; B7.6 | ausführbare Tests gegen unabhängige kleine Gesamtmodelle; keine Ersetzung durch die Entwurfsprüfung |
| A8 | M1 mit 8 GB | sequenzielles Startprofil, ein Thread, dokumentierte Speichergrenzen; zuerst vier kurze Gruppenvertreter; B6.7 | reale Laufzeiten, Prozessspeicherspitze, Swap und Abbruchgründe; keine vorab zugesagte Lösbarkeit der ganzen Suite |

Numerik, Cut-Zertifikate, aktuelle LP-Starts, Poolzählung und Phasengrenzen bleiben durch B3.7, B4.8/B4.9, B5.5 und B6.4–B6.7 festgelegt. Es gibt keinen weiteren Konzeptentscheid vor Schritt 4. Dessen erster Arbeitsgang ist die neue Umgebung samt Prüfungen; historische Autorenantworten und zwölf noch unbekannte Optimalwerte werden dafür nicht abgewartet.

**Zulässige Ergebnisbezeichnung:** „BDD3 gemäß CIRRELT-2019-27 mit dokumentierten Implementierungskonventionen, auf den veröffentlichten Bodur-CFL-S-Daten, erste 250 Szenarien, wertäquivalente positive RHS und effektive Masterkapazität.“ „Bitgenaue Replikation der BDD-Papertabellen“ ist nicht belegt. Die Verwendung identischer Originaldateien und Szenarien ist dagegen nachgewiesen. Es werden weder andere Instanzgruppen noch neue Szenarien als Ersatz eingeführt.

## 12. Übergang zu Schritt 2: erlaubte und unerlaubte Übernahmen

**Erlaubt:** Komponenten zur Modellbildung, LP-/MILP-Anbindung, sicheren Bound-Auslese, Callback-Verwaltung, Datenvalidierung, Protokollierung und Tests. Jede Übernahme erhält einen Quellen- und Lizenznachweis sowie die Zuordnung zur betroffenen Säule.

**Nicht ohne neuen Auftrag erlaubt:** anderes Standortmodell, aggregierte/neu erzeugte Szenarien als Ersatz, SSLP statt CFL-S, teilweise ganzzahlige Kopien, andere Multiplikatoralgorithmen, Lernmodelle, laufende Mittelwerte als Anker, Kernpunktverfahren, zusätzliche Problemheuristiken oder verstärkte Zulässigkeits-Cuts.

Vor Verwendung eines Softwarebausteins sind seine mathematischen Annahmen gegen diese Datei zu prüfen. Namensähnlichkeit zu „Benders“, „Lagrange“ oder „BDD“ reicht nicht aus.

Die in Schritt 1 zunächst leere Softwarezuordnung ist seit Schritt 2 befüllt:

| Säule | Implementierungsbereich | Festlegung |
|---|---|---|
| S1 | Datenquelle, Import, Identitätsprüfung | B1.3/B1.4; Quelle und Semantik festgelegt, produktiver Adapter in Schritt 4 zu testen |
| S2 | Master-/Szenariomodelle, Datenrepräsentation | B2.4 |
| S3 | Oracles und Cutobjekte | B3.7 |
| S4 | Phasen, Root-only, Branch-and-Cut | B4.8 |
| S5 | lokales PROX-Modell | B5.5 |
| S6 | Bounds, Status, Protokollierung | B6.4–B6.7 |
| S7 | Schalter für E1–E3 | B7.5 |

**Abschluss von Schritt 1 bleibt bestehen:** Säulen und mathematische Verfahrensbeschreibung werden durch die Recherche nicht ersetzt.

## 13. Schritt 2 – konkrete Implementierungsbausteine

**Abgrenzung [U,K]:** Die folgenden Bausteine gestalten S1–S7 aus. Sie ersetzen keine Säule. Es entsteht hier ein Bauplan; die genannten Python-Dateien werden erst in Schritt 4 angelegt. Herkunft und Übernahmegrenzen sind in `tmp/bdd3_schritt2/recherche.md` mit festgehaltenen Git-Commits dokumentiert.

### B1.3 – Datenadapter und Herkunftsnachweis · Status: aktiv

Ein unveränderliches `Instance`-Objekt enthält `instance_id`, geordnete Standort-/Kunden-/Szenario-IDs, `f[n]`, `u[n]`, `c[n,m]`, `r_raw[S,m]`, `d[S,m]`, `p[S]`, `D_raw`, `D_max=D_eff` und einen Herkunftsverweis. Reihenfolge: Standort vor Kunde in c, Szenario vor Kunde in d. S ist im Originalprofil genau 250, die Gewichte sind 1/250. Keine implizite Transposition oder Sortierung nach Kosten. Numerische Modellarrays verwenden Float64 ohne zusätzliche Dezimalrundung; die unveränderten Quelltexte bleiben für exakte Nachprüfungen erhalten.

Ein Datenmanifest enthält Quell-URL, Commit oder Archivversion, Rohdatei-SHA-256, Formatversion, Szenarioauswahl, nachgewiesene Umrechnung/Transformation, Prüfsumme der normalisierten Arrays, Referenzwert und dessen Zertifizierungsstatus. Rohdateien bleiben unverändert. Der Modell-Fingerabdruck umfasst alle modellwirksamen Daten einschließlich Reihenfolge, Gewichten und D_max.

Zwei Formate sind strikt zu unterscheiden:

1. **OR-Library-Rohformat:** Kosten für die vollständige ursprüngliche Kundennachfrage. Für mengenbezogene c_ij einmal durch die ursprüngliche Nachfrage dividieren; niemals durch die stochastische Nachfrage. Bei null ursprünglicher Nachfrage ist die Kostenumrechnung ohne zusätzliche Formatinformation nicht definiert: Import abbrechen.
2. **Bodur-Autorenformat (Produktivquelle):** enthält nachweislich Kosten pro Einheit; keine zweite Division. Sieben aufeinanderfolgende Arrays: f[n], c[n*m], T[m+n,n], W[m+n,n*m], H[5000,m+n], obere z-Bounds[n], A[1,n]. c wird mit Index i*m+j in [n,m] überführt; H[0:250,0:m] sind r_raw. Die letzten n H-Komponenten sind null; T enthält m Nullzeilen und danach diag(u); W enthält Nachfragezeilen mit +1 und Kapazitätszeilen mit −1; A[0]=u, obere z-Bounds=1. Der Adapter prüft diese Struktur und genau sieben Blöcke mit anschließend nur Leerraum. Kein `eval`, keine heuristische Tokenreparatur. Die großen strukturellen T/W-Blöcke nach Prüfung verwerfen und die Modelle aus f/u/c/d aufbauen; die Rohdatei bleibt vollständig erhalten.

Das OR-Library-Format dient dem Quellenabgleich, nicht als Ersatz für fehlende stochastische Szenarien. Ein produktiver BCompose-Adapter gehört nicht zum Lieferumfang; dessen Dateien bleiben Recherchematerial.

**Historischer Recherchebefund aus Schritt 2, inzwischen durch B1.4 ergänzt:** Im Autorenrepository BCompose existieren passende Dateinamen und ein Parser. Die untersuchte cap101-Datei enthält in den ersten 250 Nachfragevektoren 131 negative Werte. Der externe Modellcode nimmt Beträge; dieser Zusammenhang ist noch kein Nachweis, dass genau diese Verarbeitung die Paperinstanzen erzeugt. Außerdem stehen 1.499 ungültige `#NUM!`-Werte in nicht ausgewählten Kostenblöcken. Solche ungültigen Zahlen werden nicht in null umgewandelt. Davon getrennt ist die ausdrücklich festgelegte positive Teilfunktion gültiger negativer Bodur-RHS in B1.4. Der BCompose-Kandidat bleibt `unverified_candidate` und wird nicht als Produktivquelle geladen.

Ein Referenzoptimum wird nur mit Quelle und Status `proven_optimum` als bekannter exakter Z*-Wert bezeichnet. Die vorhandenen rationalen Einschließungen erhalten `certified_interval`; beste bekannte Lösungen `best_known_feasible`, fehlende Referenzen `unknown`. Diese Fälle und ihre Auswertung sind in B6.8 verbindlich unterschieden.

Der Import prüft außerdem positive Dimensionen, exakte Arrayformen, eindeutige IDs, endliche Zahlen und die Invarianten aus B1.2. Das Datenobjekt übernimmt keine vom Parser ergänzten NaN-/Nullwerte. Eine fehlende oder ungeklärte Wahrscheinlichkeitsdefinition führt zu einem nicht freigegebenen Datensatz, nicht zu stiller Normierung.

### B1.4 – Verbindliche Originalquelle und Modellrepräsentation · Status: aktiv

Die ausführliche Untersuchung steht in `cfls-datenrecherche.md`; Rohdaten und Nachweise unter `tmp/bdd3_datenrecherche/`. Primärquelle ist das von [Merve Bodur](https://mervebodur.github.io/research/) zum Paper verlinkte [STOCHIPCUTS-Archiv](https://drive.google.com/file/d/1a9NGWfOfBntu35XMyHa00lKy9UjbVvx5/view), SHA-256 `122c06d84086ff726290fb4729e44e00ffce020a47e4701e1f473b9ef1a4e1f4`. Es enthält alle 16 Dateien und schreibt die Verwendung der ersten K von 5.000 Szenariozeilen vor. Hier K=250 und p=1/250. Sämtliche T-/W-Strukturen wurden geprüft; f/u stimmen mit der OR-Library überein, c enthält bereits deren in Kosten pro Einheit umgerechnete Werte.

**Verbindliche Entscheidung [U,M,K]:** Die Original-RHS r enthalten in den ausgewählten Szenarien 2.347 negative Nachfrageeinträge. Wegen x≥0 ist die Bedingung Σ_i x_ij≥r_j exakt äquivalent zu Σ_i x_ij≥max(r_j,0). Die Ersetzung durch abs(r_j) wäre dagegen ein anderes Problem. Die Rohdateien bleiben unverändert. Implementiert wird ausschließlich die getrennt ausgewiesene effektive Modellrepräsentation d=max(r,0), ohne zusätzliche Kostenumrechnung oder neue Zufallsziehung. Dies ist eine dokumentierte modellbezogene Äquivalenz, keine stille Reparatur der Originaldaten. Keine auswählbare Betragsvariante im Implementierungsumfang.

Für vollständige Rekursivität wird verbindlich D_max=D_eff=max_s Σ_j max(r_j^s,0) in Master und sämtlichen Kopiedomänen verwendet. Bei cap113, cap114 und cap124 ist D_eff größer als die maximale rohe Summe D_raw. Die stärkere Gesamtzeile ist bereits durch die Szenariobedingungen des vollständigen Originalmodells impliziert, verändert also dessen zulässige Menge und Optimum nicht. Sie kann jedoch die anfängliche fraktionale Masterdomäne und den Algorithmusverlauf ändern. D_raw bleibt ein protokollierter Vergleichswert, keine alternative Laufkonfiguration. D_eff wird nicht aufgerundet; Originalpräzision und Reihenfolge bleiben erhalten.

**Referenzprüfung:** Die positive Teilfunktion reproduziert bei cap101–104 die ganzzahlig dargestellten Archiv-Referenzwerte bis auf weniger als eine Kosteneinheit. Unabhängige rationale Zertifikate schließen die vier Optima in Intervalle von höchstens 1,1·10⁻⁹ Breite ein. Angezeigte Werte: 733.827,316767; 788.996,975489; 822.072,540972; 839.963,377950. Diese Werte gelten für das veröffentlichte Roh-RHS-Modell beziehungsweise seine äquivalente positive Teilfunktion, nicht für die Betragsvariante. Die anderen zwölf Optima sind weiterhin offen.

**Verbleibende Evidenzgrenze:** BCompose verwendet nachweisbar abs-Nachfragen, auch in zeitnahen Quellständen von 2019. Es ist nicht abschließend nachgewiesen, welcher Stand die publizierten BDD-Tabellen erzeugte. Quellenstatus daher `author_archive_verified`, historische BDD-Run-Identität `unconfirmed`. Diese Grenze wird berichtet und blockiert Schritt 4 nicht. Eine Autorenanfrage gehört nicht zum Auftrag.

**Manifestvertrag:** `source_archive_sha256`, individuelle Rohdatei-Prüfsumme aus `datenaudit.json`, `scenario_indices=0..249`, `probability=1/250`, `demand_transform=positive_part`, `capacity_rhs=effective_max`, `D_raw`, `D_eff`, Zahl negativer ausgewählter Werte, `data_source_status=author_archive_verified`, `bdd_run_identity=unconfirmed` sowie Methodenstand und Spezifikationshash speichern. Der normalisierte Fingerabdruck umfasst IDs, Formen, alle Modellarrays in festgelegter Reihenfolge und D_eff; Hashbildung versionsfest mit Float64 in Little-Endian/C-Reihenfolge und separat eindeutig kodierten Metadaten. Rohdateihash und Modellhash sind verschiedene Felder. Jede semantische Änderung erzeugt einen anderen Modellhash.

Die Quelle ist für diesen Implementierungsumfang freigegeben; der neue Adapter muss sie in Schritt 4 erneut reproduzieren. Die Datenaudit-Skripte und das frühere Recherchemanifest mit `active_transformation: null` bleiben historische Nachweise. Das neue Laufmanifest muss die jetzt entschiedene Transformation ausdrücklich ausweisen. Es wurde weiterhin keine produktive BDD-Implementierung begonnen.

### B2.4 – Sprache, kleine Modulstruktur und Modellhaltung · Status: aktiv

[U,K] Neue, eigenständige Python-Implementierung mit direktem `gurobipy`, ohne Benders-Framework. Festgelegte Zielbasis: natives ARM64-Python 3.12 und `gurobipy==13.0.1` in einer neuen Projektumgebung `.venv-bdd3`. Python-Patchstand sowie aufgelöste NumPy-/pytest-Versionen werden beim ersten erfolgreichen Aufbau exakt festgehalten und für alle Vergleichsläufe eingefroren. Die tatsächlich gemeldete Gurobi-Version muss zur Bindung passen. Vorhandener Projektcode und dessen Umgebung bleiben unberücksichtigt; eine regulär konfigurierte Gurobi-Lizenz darf genutzt werden, ohne Lizenzschlüssel in Logs aufzunehmen.

**Verbindliches erstes Abnahmetor in Schritt 4:** Interpreterarchitektur, Import und Versionen prüfen; je ein kleines LP mit Pi-Werten, binäres MILP mit Bound/Incumbent und freies konvexes QP lösen. Zusätzlich ein originales 50-Standort-/50-Kunden-Szenario als Kopie-LP und ein binäres Oracle mit Zeitlimit aufbauen/aufrufen, um eine für die Hauptmodellgröße unzureichende Lizenz zu erkennen. Beim Oracle genügt hier ein regulärer Solverstart/-status ohne Lizenz-/Größenfehler; seine optimale Lösung ist kein Lizenztest. Die getrennten Umgebungen und verschachtelten Callback-Solves prüft anschließend B7.6. Fehlt eine passende Lizenz oder ist das festgelegte Paket auf dem Gerät nicht installierbar, wird dies als konkretes Umgebungshindernis gemeldet; keine heimliche Solverumstellung oder Verkleinerung des Originalmodells. Datenadapter und solverunabhängige Prüfungen können dennoch fertiggestellt werden. Eine notwendige Versionsabweichung erfordert einen dokumentierten neuen Basisstand und Wiederholung aller betroffenen Tests.

Geplante Struktur unter einem neuen Paket `bdd3_cfls/`:

| Datei | Verantwortung | Säulen |
|---|---|---|
| `data.py` | Formatadapter, Instance, Manifest und Dateninvarianten | S1 |
| `models.py` | Master, Kopie-LP, FEAS-LP, binäres Oracle; stabile Variablen-/Zeilenreferenzen | S2, S3 |
| `oracles.py` | Parametrisierung, Solve, geprüfte Resultate und klassische Szenariobewertung | S3, S6 |
| `cuts.py` | Cutdarstellung, Auswertung, Zertifikat und Einfügen | S3, S6 |
| `lagrangian.py` | genau eine lokale PROX-Suche nach S5 | S5 |
| `algorithm.py` | äußere Phasen, Root-only und MIPSOL-Callback | S4 |
| `extensions.py` | E1-Fixierung und E2-Pool; E3 konfiguriert den Oracle-Solve | S7 |
| `results.py` | Konfiguration, Deadline, Status, Messwerte, Ausgabe | S6, S7 |
| `cli.py` | ein Instanzlauf, explizites Profil, geordnete Suite | S1, S4 |

Diese Aufteilung ist keine Aufforderung zu abstrakten Basisklassen oder einem Plugin-System. Funktionen und wenige Datenklassen genügen. Standardbibliothek plus NumPy für Daten; Gurobi für LP, MILP und QP; pytest später für Abnahmetests. Keine Abhängigkeit von SIP_LAG, BCompose oder BendersLib zur Laufzeit.

**Modellhaltung:** Szenarien sequenziell bearbeiten. Je ein wiederverwendbares Kopie-LP, FEAS-LP und binäres Oracle reichen aus, weil sich bei CFL-S die Nachfrage-RHS ändert, c und u aber szenariounabhängig bleiben. Kein Bestand von 250 kompletten Solvermodellen. Das lokale PROX-Modell gehört nur zu einem Szenario und Anker und wird danach verworfen. Die Szenariodaten selbst bleiben vollständig vorhanden.

Das Kopie-LP enthält explizit die Gleichungen `z_i = y_anchor_i`; ihre `Pi`-Werte sind das Lambda nach B3.1. z bleibt stetig. Das binäre Oracle enthält dieselbe physische Struktur und Y^IP, aber **keine** Kopiegleichungen; Ziel cTx − λTz. Das FEAS-LP ist ein eigenes stetiges Modell mit genau den in B3.3 definierten Schlupfvariablen, nicht das ganzzahlige Oracle mit künstlichen Strafen.

Kosten stehen ausschließlich an den in S2 festgelegten Stellen: f im Master bzw. in der vollständigen UB-Bewertung, c im Szenariooracle, p im Master bzw. in der vollständigen Erwartungswertsumme. Keine f-Kosten im Oracle und keine p-Skalierung seiner Cuts.

Bei jedem Wechsel explizit setzen: Szenarionachfrage, Kopie-RHS bzw. Lambda-Zielkoeffizienten, E1-Bounds, Gap-Parameter und verbleibende Zeit. Vor E1 alle z-Bounds auf [0,1] zurücksetzen. Ein Wiederverwendungs-Cache darf nur bei exakt gleichem Datenfingerabdruck, Szenario, Anker/Lambda und Fixierungszustand treffen. Der erste Kern benötigt keinen ankerübergreifenden Cache.

### B3.7 – Oracle-Resultate und Cuts · Status: aktiv

Resultate sind Daten, keine noch lebenden Gurobi-Variablen. Für jeden Solve speichern:

- Typ, Szenario, Datenfingerabdruck, Anker oder Lambda, Fixierungsmenge;
- Solverstatus, Laufzeit, Lösungsanzahl und Qualitätsprüfung;
- bei LP: primaler Wert, duales Zertifikat, Lambda bzw. Beta, Zulässigkeitsresiduen;
- bei MILP: unterer Bound L, optionaler Incumbent U und dessen getrennt geprüfter Punkt; niemals ein mehrdeutiges Feld `objective` als beides;
- Abbruchgrund und Gültigkeitsstatus der einzelnen Informationen.

`Cut` enthält `(scenario, kind, intercept, slope, anchor, certificate)`. Für Optimalität ist `theta_s >= intercept + slope @ y`; für Zulässigkeit `0 >= intercept + slope @ y`. Das Zertifikat verweist auf das erzeugende Oracle und dessen Modellfingerabdruck. `kind` unterscheidet LP, FEAS, SB und LAGRANGE. Keine Wahrscheinlichkeit in intercept/slope; keine nachträgliche Rundung von Koeffizienten.

[K] Nach beendetem MILP den endlichen `ObjBoundC` für L verwenden. `ObjVal`, X und andere Lösungsattribute nur bei `SolCount > 0` auslesen. Der ungerundete Bound ist vorzuziehen, weil das Lambda-Ziel im Allgemeinen nicht ganzzahlig ist. Status `OPTIMAL` allein beweist bei positiver MIPGap keine exakte Lösung. L und U bleiben auch dann getrennte Felder.

Der innere Punkt liefert nach Prüfung die PROX-Fläche `(cTx, y_anchor − z)`. Dafür reicht ein zulässiger Incumbent. Ein endlicher L ohne Incumbent kann einen äußeren Cut liefern, aber keine neue PROX-Fläche. Ein Incumbent ohne endlichen L kann eine Fläche und später einen UB-Kandidaten liefern, aber keinen zertifizierten SB-/Lagrange-Cut. Gibt es beides nicht, bleiben bisherige Cuts erhalten.

LP-Cuts setzen einen primal-dual überprüften kontinuierlichen Solve voraus. Das in B3.1 theoretisch identische Paar primaler Optimalwert/Dualsteigung wird numerisch nicht aus einem vorzeitig abgebrochenen primalen Punkt zusammengesetzt. Details der Dualprüfung und Toleranzen stehen in B6.5/B6.6.

### B4.8 – Äußere Steuerung und Callback · Status: aktiv

Zustände: `INITIALIZE → ROOT_LP → ROOT_SB → ROOT_LAGRANGE → TREE → FINISHED`; Root-only lässt TREE aus. Ressourcenabbruch kann aus jedem Zustand erfolgen. Kein Rücksprung von ROOT_SB nach ROOT_LP, nur weil für einen neuen Anker ein neues Kopie-LP gelöst wird.

1. Daten prüfen, Deadline starten und den vollständig geöffneten Vektor einmal über alle Szenarien bewerten. Nur eine vollständig geprüfte Summe ergibt die Anfangs-UB. Reicht die Zeit nicht, bleibt UB unendlich und der Lauf endet entsprechend.
2. Kontinuierlichen Master lösen. Pro äußerer Iteration den Anker einfrieren; Szenarien stets in Originalreihenfolge bearbeiten.
3. LP-Phase: klassische Cuts. SB-Phase: aktuelles LP und binäres Oracle. Lagrange-Phase: aktuelles LP, SB-Start und PROX-Suche. Als Rückfall immer den gültigen klassischen Cut behalten; stärkeren Cut anhand seines Werts am selben Anker wählen. Bei exaktem Gleichstand zuerst den klassischen, dann den früher erzeugten Cut wählen [K].
4. Verletzte Cuts als normale Zeilen einfügen. Master nach dem Durchlauf erneut lösen. Nur ein vollständiger Durchlauf mit anschließendem Master-Solve darf die reguläre Stagnationszählung verändern.
5. Am Wurzelende alle gültigen Cuts und Daten in einen neu gebauten binären Master übernehmen. Den kontinuierlichen Master vorher freigeben; kein zweiter wachsender Master im Speicher. Die globale LB wird mindestens auf dem zuletzt zertifizierten Wurzelwert gehalten.
6. `LazyConstraints=1`; Callback an `GRB.Callback.MIPSOL`, Lösung mit `cbGetSolution` auslesen. Für jeden Kandidaten klassische Szenario-LPs und gegebenenfalls FEAS-LP lösen. Verletzte Cuts mit `cbLazy` einreichen. Es gibt keine SB-/PROX-Suche im Baum und im Kern keine eigene MIPNODE-Separation.
7. Jeden neuen Kandidaten erneut prüfen. Ein Cut, der schon einmal als Lazy-Cut übergeben wurde, darf bei erneuter Verletzung nicht wegen eines globalen Duplikatfilters unterdrückt werden. Speicherung/Statistik darf Duplikate erkennen; erforderliche Callback-Separation bleibt aktiv.
8. Tatsächliche UB aus dem geprüften binären Standortvektor und vollständigen Szenariokosten führen. Die Callback-Zielfunktion mit noch ungeprüften theta-Werten ist keine Originalproblem-UB.

Master und separat zu lösende Oracles erhalten getrennte Solverumgebungen; keine gleichzeitigen Zugriffe auf dasselbe Modell. Die Funktionsfähigkeit verschachtelter separater Solves im Callback wird vor dem großen Modell durch einen kleinen Integrationstest nachgewiesen. Es ist keine parallele Szenariobearbeitung vorgesehen.

Während der Masteroptimierung dessen Bound über die zum Callback-Ereignis gehörenden `cbGet`-Informationen lesen, nicht über `master.ObjBoundC`. Attribute eines separat fertig gelösten Oracle-Modells sind davon zu unterscheiden. Bei Zeitlimit, Ausnahme oder ungeklärtem LP-Status während der Kandidatenprüfung Callback-Master kontrolliert beenden; unvollständig geprüften Kandidaten nicht als UB übernehmen. Die genaue Abbruchzertifizierung steht in B4.9.

Solverinterne Presolve-/Cut-/Heuristikparameter bleiben zunächst auf den dokumentierten Versionsdefaults. Der Bericht enthält Version, Threadzahl, Seed und alle expliziten Abweichungen. Solche internen Solververfahren ändern nicht die Verpflichtung zur vollständigen Benders-Prüfung.

### B5.5 – PROX als lokales konvexes QP · Status: aktiv

Die numerische Umsetzung minimiert äquivalent

`delta_t / 2 * sum((lambda_i − previous_lambda_i)^2) − eta`.

Lambda und eta sind vorzeichenfrei: Untergrenze explizit minus unendlich. Gurobis Standard-Untergrenze null wäre hier falsch. Die einzigen zusätzlichen Lambda-Beschränkungen sind die aktivierten E1-Gleichheiten. Keine frei erfundenen Boxgrenzen und keine Deckelung von eta durch Q_LP.

Mindestens eine überprüfte innere Lösung muss als Fläche vorhanden sein. Bei δ_t > 0 ist das QP endlich lösbar, auch wenn das unregularisierte Dualproblem unbeschränkt wäre. Pro Iteration das Zentrum auf das unmittelbar vorherige Lambda und δ_t auf 0,01/(t+1) setzen; Flächen dieses lokalen Suchlaufs behalten. Ein optimal gelöstes QP liefert nur das nächste Lambda, keinen äußeren Bound. Kann das QP nicht zuverlässig gelöst werden, lokale Suche beenden und besten bisherigen Cut zurückgeben.

SB-Start t=0, danach höchstens zehn Updates. Bei jedem neuen Anker und Szenario Flächen und Zentrum neu initialisieren. Historische Master-Cuts bleiben erhalten, historische PROX-Flächen werden nicht über Anker hinweg gesammelt. Keine Level-Methode, kein Subgradientenschritt und keine Gradientensummen-Abbruchregel aus einem Repository.

Für den tatsächlichen Start beziehungsweise die Fortsetzung der lokalen Suche müssen sowohl ein endlicher zertifizierter Oracle-Bound als auch eine geprüfte innere Lösung vorliegen. Fehlt eines, endet die Suche mit dem besten schon verfügbaren Cut einschließlich des klassischen Rückfalls. Ein neuer endlicher Bound darf vorher noch einen besseren Cut liefern; ein fehlender Bound wird nicht durch den Incumbent ersetzt. So bleibt auch der Vergleich aufeinanderfolgender ℓ-Werte vollständig definiert.

### B6.4 – Ressourcen, Ergebnisdateien und Zertifikatskette · Status: aktiv

Ein Lauf führt eine monotone Echtzeit-Deadline für das Gesamtbudget und eine zusätzliche Wurzeldeadline. Vor jedem verschachtelten Solve dessen TimeLimit auf die verbleibende zulässige Zeit setzen. Keine erneute volle Zeitzuweisung pro Szenario; keine Fortsetzung nach erschöpftem Budget. Solveraufrufe können technisch etwas nachlaufen, weshalb tatsächliche verstrichene Zeit mitgeschrieben wird.

Ergebnisse unter einem neuen Laufverzeichnis mit eindeutiger Kennung, niemals in vorhandene Ergebnisdateien schreiben. Drei Formate genügen: `manifest.json` (Konfiguration/Versionen/Hashes), `iterations.jsonl` (ereignisweise Datensätze), `summary.json` (Endstatus und Messgrößen). Solverprotokolle separat. Nach jedem abgeschlossenen äußeren Durchlauf Summary atomar ersetzen; das ist eine Fortschrittssicherung, noch keine zugesicherte Wiederaufnahme laufender Solverzustände.

Zu jedem inneren Suchschritt mindestens Szenario, Anker-ID, t, Lambda, L/U, verschobener Cutwert, δ, Fixierungen, Status und Laufzeit loggen. Keine riesigen Transportmatrizen in jedem Logeintrag; für kleine Prüfbeispiele vollständig, ansonsten Qualitätswerte und Verweis auf das Solve-Ergebnis. Speicher für PROX benötigt nur cTx und z je zulässigem Punkt, nachdem dessen x-Zulässigkeit überprüft wurde.

Globalen LB niemals aus einem einzelnen Szenariobound ableiten. UB niemals aus dem Master-Theta-Wert oder einem einzelnen inneren Punkt ableiten. `infeasible`, `unbounded`, `time_limit`, `memory_limit`, `numerical_failure`, `completed_root`, `gap_reached` sind unterscheidbare Ausgänge. Nichtendliche Bounds werden als fehlend/±unendlich behandelt, nicht durch null ersetzt.

### B7.5 – Profile und Erweiterungsschalter · Status: aktiv

Zwei benannte Methodenprofile:

| Profil | E1 Fixierung | E2 Pool | E3 innerer Gap |
|---|---:|---:|---:|
| `core` | aus | aus | aus; MIPGap=0, MIPGapAbs=0 |
| `bdd3_extensions` | an | an | an; MIPGap=0,005, MIPGapAbs=0 |

Die drei Schalter bleiben einzeln aktivierbar, damit ihr Beitrag später kontrolliert werden kann. Der Profilname und die tatsächlichen Schalterwerte werden beide protokolliert. `bdd3_extensions` bedeutet den hier spezifizierten erweiterten BDD3-Ansatz; es behauptet wegen offener Daten-/Originalcodekonventionen keine bitgenaue Replikation.

E1 entscheidet am aktuellen LP-Anker; Fixierungen gelten nur lokal und werden beim nächsten Aufruf zurückgesetzt. E2 zählt nur wirklich ausgeführte Solves mit geprüftem binären Ergebnis. Ein Bitvektor identifiziert einen Kandidaten; kein gerundeter Fließkomma-String. Ab τ=3 vollständige Bewertung, höchstens einmal je Vektor. Eine vorzeitige Verwerfung benötigt eine sichere untere Teilsumme; numerisch nur mit unteren LP-Schranken, nicht mit primalen oberen Kostenwerten. E3 ändert nur die Beendigungsgenauigkeit des inneren MILP; die Bound-Korrektur gilt in beiden Profilen.

### 13.8 Quellenzuordnung und ausdrücklich verworfene Übernahmen

| Baustein | Inspiration / maßgebliche Grundlage | Übernahmeentscheidung |
|---|---|---|
| B1.3/B1.4 | Bodur-Originalarchiv und Datenbeschreibung; OR-Library-Abgleich; BCompose nur historischer Vergleich | eigener Bodur-Adapter mit nachgewiesener Struktur und expliziter positiver Teilfunktion |
| B2.4 | BCompose-Master/Kopien; kleines deterministisches Gurobi-Beispiel | kleine eigenständige Fabriken; keine CPLEX-/SAV-Exportkette |
| B3.7 | SIP_LAGs getrennte Solverrückgaben; Gurobi ObjBoundC/Pi | strengere Resultatverträge; kein Incumbent als unterer Bound |
| B4.8 | Gurobi-Benders-Beispiel und offizielle cbLazy-Dokumentation | MIPSOL/Lazy-Prinzip; eigenes klassisches FEAS-LP |
| B5.5 | ausschließlich Paper §4.1 und Gurobi-QP | keine der abweichenden Repo-Suchen übernehmen |
| B6.4 | BendersLib-Ergebnisobjekte, offizielle Solverstatus/-parameter | wenige eigene Datenklassen; keine Frameworkabhängigkeit |
| B7.5 | Paper §§4.2–4.4 | E1–E3 transparent zuschaltbar |

BCompose hat einen nachvollziehbaren Autorenbezug, aber in den geprüften Dateien eine Level-Suche und zusätzliche Modellbestandteile. SIP_LAG enthält BDD-Aufrufe/-Ergebnisse, jedoch keine auffindbare Definition der aufgerufenen BDD-Methode in der geprüften Klassenhierarchie. Beide werden **nicht** als vollständige BDD3-Vorimplementierung bezeichnet. Beim untersuchten Stand wurde für beide keine passende Projektlizenz gefunden; keine wörtliche Codeübernahme. Die zwei anderen Beispiele besitzen MIT bzw. Apache-2.0; eine spätere tatsächliche Übernahme müsste deren Lizenzpflichten erfüllen.

**Historischer Abschlussstand Schritt 2:** Die Softwarebausteine wurden den unveränderten Säulen zugeordnet und separat gesichert. Die anschließende Kontrolle und Vervollständigung steht in Abschnitt 14. Offene Originalquellen werden nicht durch Repository-Konventionen ersetzt.

## 14. Schritt 3 – abgeschlossener Ausführungsvertrag und Gesamtkontrolle

Die nachfolgenden Festlegungen schließen die technischen/numerischen [O]-Punkte aus Schritt 1. Sie sind **[K] Projektkonventionen**, soweit nicht ausdrücklich [M] angegeben. Sie ändern S1–S7 nicht. Änderungen gegenüber dem separat gesicherten Schritt-2-Stand werden in `tmp/bdd3_schritt3/pruefbericht.md` nachvollziehbar zusammengefasst.

### B6.5 – Numerische Regeln und eindeutige Gap-Formeln · Status: aktiv

Alle Beträge in Zielfunktionseinheiten; Prozentwerte werden intern als Anteile gespeichert.

| Einstellung | Festlegung |
|---|---|
| Gurobi FeasibilityTol | 1e−8 |
| Gurobi OptimalityTol | 1e−8 |
| Gurobi IntFeasTol | 1e−8 |
| LP-Methode | dualer Simplex, Method=1; liefert Basis und Dualwerte |
| PROX-QP | Method=2; nur verlässlich optimal gelöstes QP für den nächsten Suchschritt |
| Threads / Seed | 1 / 0, für alle Modelle explizit setzen |
| Cut-Verletzung | ε_cut(a,b) = 1e−6 + 1e−9 max(1, |a|, |b|) |
| primal-duale Wertkonsistenz | ε_val(a,b) = 1e−7 + 1e−9 max(1, |a|, |b|) |
| äußere LB-Verbesserung | ΔLB > 1e−7 + 1e−8 max(1, |LB_alt|) |
| innere Cut-Anhebung | Δℓ > 1e−7 + 0,001 max(1, |ℓ_alt|) |
| globale Ziel-Gap | 0,01, außer explizit strengerem Korrektheitstest |

Für einen Optimalitäts-Cut ist a dessen rechte Seite am zu prüfenden y und b der aktuelle theta_s-Wert. Er wird eingefügt, wenn a−b > ε_cut(a,b). Beim Zulässigkeits-Cut ist b=0. Der Test entscheidet über Separation, nicht über mathematische Gültigkeit. Bei einem numerisch gelösten LP muss der zertifizierte Cutwert am Anker bis ε_val mit dem primalen Optimum übereinstimmen; größere Differenzen sind ein Diagnosefall, kein normaler schwacher LP-Cut.

Die innere Anhebung vergleicht aufeinanderfolgende zertifizierte Werte ℓ_t und ℓ_(t−1) am **selben** Anker, nicht den bisherigen Bestwert als Vergleichsnenner. Bei fehlender ausreichender Anhebung stoppen; ausgegeben wird weiterhin der beste Cut. Negative Werte und null sind durch max(1, |ℓ_alt|) definiert. Die Formel ist eine explizite Vervollständigung der Paper-Heuristik und kein Dualoptimalitätstest.

Für endliche globale Schranken zunächst LB ≤ UB + ε_val(LB,UB) prüfen. Eine größere Verletzung ist ein Fehler. Danach

\[
\operatorname{gap}_{global}=\frac{\max(0,UB-LB)}{\max(1,|UB|)}.
\]

Bei fehlender endlicher UB ist die Gap unendlich. Kleine innerhalb der Toleranz invertierte Schranken dürfen nur für die Anzeige auf Gap null geklemmt werden; die Originalwerte bleiben im Protokoll. Kein `abs(UB−LB)`, das echte Schrankenfehler verstecken würde. Abbruch als `gap_reached` setzt zwei gültige globale Schranken voraus.

Davon getrennt: Gurobis innere relative MIPGap bezieht sich auf den **unverschobenen** Incumbent und hat die vom Solver definierte Null-/Unendlichbehandlung. E3 verwendet genau diesen Solverparameter 0,005. Die absolute Korrektur eines Cuts bleibt U−L; keine Umrechnung dieser Gap in einen pauschalen Abschlag. Referenzlücken zu einem nachgewiesenen positiven Z* bleiben die Formeln aus Abschnitt 8.3 und werden mit 100 multipliziert.

### B6.6 – Duale LP-Zertifikate einschließlich Variablenbounds · Status: aktiv

[M] Gurobis Pi-Werte allein dürfen nicht mit beliebigen primalen Kosten zusammengesetzt werden. Bei Variablenbounds gehören deren Beiträge zum dualen Achsenabschnitt. Die folgenden kleinen, problemspezifischen Rekonstruktionen machen diese Prüfung eindeutig und benötigen kein zusätzliches Optimierungsverfahren.

**Kopie-LP:** Schreibe Nachfrage als Σ_i x_ij ≥ d_j, Standortkapazität als −Σ_j x_ij + u_i z_i ≥ 0 und Gesamtkapazität als uTz ≥ D_max. Die zugehörigen nichtnegativen Dualwerte heißen α_j, μ_i, ρ; zur Kopiegleichung gehört λ_i. Der duale Cut-Achsenabschnitt ist

\[
a=d^T\alpha+D_{max}\rho+
\sum_i\min\{0,-\lambda_i-u_i(\mu_i+\rho)\}. \tag{LP-certificate}
\]

Die Summe ist der Beitrag der Bounds 0 ≤ z_i ≤ 1. Voraussetzung ist α,μ,ρ ≥ 0 und μ_i ≥ α_j−c_ij für alle i,j. Dann gilt a+λTy ≤ Q_s(y) auf Y^LP. Bei einem optimalen dualen Punkt ist am Anker Gleichheit erreicht.

[K] Zur Beseitigung bloßen numerischen Dualrauschens α und ρ auf mindestens null setzen und μ_i durch max(0, μ_i, max_j(α_j−c_ij)) ersetzen. Lambda unverändert aus der Kopiegleichung nehmen. Dies erzeugt ein dual zulässiges Zertifikat der gleichen LP-Aufgabe; kein neuer Multiplikatorsuchalgorithmus. Nur wenn die Abweichung zum primalen optimalen Wert innerhalb ε_val liegt, darf dieses Lambda als aktueller LP-Start für SB/PROX gelten. Größere Korrekturen lösen eine Diagnose aus. Bound- und Cutberechnung bleiben Fließkommarechnungen mit dokumentierten Toleranzen, keine Behauptung rationaler Exaktheit.

**FEAS-LP:** Für die mit je eigenem Schlupf versehenen Nachfrage-/Standortkapazitätszeilen gilt zusätzlich 0 ≤ α_j ≤ 1 und 0 ≤ μ_i ≤ 1 sowie μ_i ≥ α_j. Gleichung (LP-certificate) gilt mit β statt λ und ohne Transportkosten in den Dualbedingungen. Numerische Rekonstruktion: α auf [0,1] klemmen, μ auf [0,1] klemmen und mindestens auf max_j α_j setzen, ρ auf mindestens null. Nur ein primal-dual geprüfter positiver Wert liefert einen verletzten klassischen Zulässigkeits-Cut. Für den isolierten diagnostischen Test ohne globale Kapazitätszeile entfällt der ρ-Term; das produktive CFL-S-Modell bleibt unverändert.

**Kontinuierlicher Master:** Alle Zeilen als A_y y + A_theta theta ≥ b speichern, y∈[0,1]^n und theta≥0. Dualwerte π≥0 müssen für jede Szenariospalte Σ_r π_r A_theta[r,s] ≤ p_s erfüllen. Die hier verwendeten Optimalitätszeilen haben genau eine theta-Komponente mit Koeffizient eins; Zulässigkeits-/Kapazitätszeilen haben keine. Nach Klemmen von π auf mindestens null gegebenenfalls die Multiplikatoren der Optimalitätszeilen eines Szenarios gemeinsam so verkleinern, dass ihre Summe höchstens p_s beträgt. Der duale Wert

\[
LB_{master}=b^T\pi+\sum_i\min\{0,f_i-(A_y^T\pi)_i\}
\]

ist eine gültige untere Schranke; bei einem optimalen LP mit konsistenten Dualwerten stimmt er mit dem primalen Wert bis ε_val überein. Diese Größe ist die Wurzel-LB, nicht der Wert eines lediglich primal zulässigen Masterpunkts. Es werden keine künstlichen oberen theta-Bounds hinzugefügt. Nichtendliche Werte, grobe Dualabweichungen oder erheblich verletzte Bedingungen: keine neue zertifizierte Zahl ausgeben.

### B4.9 – Kandidatenprüfung und sichere Abbrüche · Status: aktiv

Der Callback unterscheidet den rohen Gurobi-Kandidaten y_raw von einem daraus innerhalb IntFeasTol eindeutig abgeleiteten binären Vektor y_bin. Rundung allein beweist weder Masterzulässigkeit noch korrekte Kosten.

- Für die tatsächliche Originalproblem-UB ausschließlich y_bin verwenden, seine Kapazität prüfen und alle Transport-LPs mit diesem Vektor bewerten.
- Klassische Cuts aus diesen geprüften LPs erzeugen und **am rohen Callback-Punkt** einschließlich seiner theta-Werte auf Verletzung testen. Ein gültiger Cut muss nicht am gerade geprüften Punkt entstanden sein, um global gültig zu bleiben.
- Ein Kandidat ohne eingereichten verletzten Cut darf erst akzeptiert werden, wenn alle Szenarien geprüft sind und ihre Kosten an y_bin die jeweiligen theta-Werte höchstens um ε_cut übersteigen. Gibt es einen größeren Kostendefekt, aber aufgrund von Rundung/Skalierung keine hinreichende Cutverletzung am Rohpunkt, kontrolliert mit `numerical_failure` abbrechen. Niemals stillschweigend akzeptieren oder Koeffizienten verfälschen, um künstlich eine Verletzung zu erzwingen.
- Zulässigkeits-Cuts ebenfalls am Rohpunkt auswerten. Erweist sich y_bin als kapazitätsunzulässig, obwohl der Rohpunkt als integer gemeldet wurde, ist das zunächst ein numerischer Diagnosefall, keine Erlaubnis, die Masterdomäne zu verändern.

Für normale CFL-S-Daten garantiert die Gesamtkapazitätszeile vollständigen Rekurs. Ein als unzulässig gemeldetes Szenario bei masterzulässigem y ist deshalb ein zu untersuchender Daten-/Modell-/Numerikbefund. Ein tatsächlich nachgewiesenes FEAS-Zertifikat darf weiterhin verwendet werden; bloßer Status `INF_OR_UNBD` genügt dafür nicht. Zur Unterscheidung gegebenenfalls einmal mit `DualReductions=0` neu lösen, sofern das Budget reicht. Bleibt der Status ungeklärt, keine mathematische Unzulässigkeit behaupten.

Bei geprüften zulässigen Daten ist auch das binäre Oracle mit endlichem Lambda zulässig und nach unten beschränkt: all-open ist zulässig und z ist beschränkt, während c und x nichtnegativ sind. Ein dort gemeldetes `INFEASIBLE` oder `UNBOUNDED` ist deshalb ein Diagnosefehler. Daraus weder einen unendlichen Cut noch eine Unzulässigkeit des Originalproblems ableiten.

**Unterbrechung einer Kandidatenprüfung:** Exception abfangen, Abbruchgrund speichern, Master mit `terminate()` beenden. Keine ungeprüfte Lösung als UB übernehmen. Da der Solver den gerade vorliegenden Kandidaten intern möglicherweise noch als Incumbent verbucht, werden seine nach diesem Abbruch gelieferten Zielfunktions-/Boundwerte nicht als Originalzertifikate verwendet. Konservativer Rückfall: letzte zertifizierte Wurzel-LB und zuletzt vollständig geprüfte Originalproblem-UB. Ein vermeintlicher Status OPTIMAL aus einem unterbrochenen Callback überschreibt den Fehlerstatus nicht.

**Regulärer Baumlauf:** Gültige globale Baum-Bounds dürfen die Wurzel-LB verbessern, solange alle bisherigen Kandidaten vollständig getrennt/geprüft wurden. Zusätzlich zum MIPSOL-Callback darf `MIP` ausschließlich für Fortschritt, Deadline und Zertifikats-Gap beobachtet werden; dort keine neue Cut-Familie einführen. Für den Master `MIPGap=0` und `MIPGapAbs=0` setzen, damit die eigene geprüfte Originalproblem-Gap das 1-%-Abbrechen entscheidet. Ein vorzeitiges Ende ist bei erfüllter eigener Gap ein gültiges Toleranzzertifikat, kein Beweis exakter Optimalität.

Außerhalb eines fehlgeschlagenen Callbacks sind regulär gelieferte globale Solver-Bounds nach Zeit-/Speicherabbruch nutzbar, wenn die bisherige Callback-Prüfung vollständig und fehlerfrei war. Für jeden Bericht muss sichtbar sein, welcher Fall vorliegt.

### B6.7 – Anfangslösung, Ressourcenprofile und Speicher · Status: aktiv

Die Startkonvention ist verbindlich **all-open**: y_i=1 für alle Standorte. Zunächst Gesamtzulässigkeit aus Daten prüfen, danach alle 250 Szenariokosten bewerten. Bei zu kleiner Gesamtkapazität schon in der Datenprüfung mit `infeasible_data` beenden. Diese Start-UB wird in allen verglichenen Methodenprofilen identisch verwendet. Ihre Zeit zählt zum Gesamt- und Wurzelbudget; keine versteckte Vorrechnung außerhalb der Messung.

Methodenprofil (`core`/Erweiterungen) und Ressourcenprofil sind getrennte Konfigurationsfelder:

| Ressourcenprofil | Gesamtzeit | Wurzelbudget | Szenarien / Zweck |
|---|---:|---:|---|
| `smoke_original` | 600 s | 300 s | unveränderte 250 Szenarien einer verifizierten Originalinstanz; erster Lauf, kein Paperzeitvergleich |
| `paper_root` | 3.600 s | 3.600 s | Root-only; kein Baum |
| `paper_full` | 36.000 s | 18.000 s | vollständiger Lauf mit Baum |
| `correctness` | 60 s | höchstens 60 s | ausdrücklich synthetische Kleinstfälle, eigene strengere globale Gap von null |

Wurzelzeitbudget erschöpft, aber Gesamtzeit verbleibend: bisherige gültige Cuts übernehmen und bei Nicht-Root-only in den Baum wechseln. Dies ist ein **budgetbedingter Phasenabbruch**, keine Stagnation. Nicht abgeschlossene innere Suchläufe dürfen bereits vorhandene zertifizierte Cuts beitragen. Numerische Fehler werden nicht durch einen bloßen Wechsel in die nächste Phase kaschiert.

M1/8-GB-Startprofil: ein Instanzlauf gleichzeitig, ein Thread, sequenzielle Szenarien, nur die in B2.4 genannten Modelle. In den zwei Gurobi-Umgebungen `SoftMemLimit=2` GB je Umgebung; zusammen eine geplante Solvergrenze von ungefähr 4 GB. SoftMemLimit ist keine harte Grenze des gesamten Prozessspeichers und kann überschritten werden. Daten, Python, Betriebssystem und Solverübergänge benötigen zusätzlichen Speicher. Kein Versprechen, dass jede Originalinstanz innerhalb dieses Budgets gelöst wird. `MEM_LIMIT` ist ein regulär dokumentierter Ressourcenabbruch, kein Anlass, heimlich Szenarien oder Integralität zu reduzieren.

**Festgelegte Messfolge [K]:** Nach bestandenen kleinen Integrationstests zunächst `core × smoke_original` für cap101, cap111, cap121 und cap131 in dieser Reihenfolge, jeweils als eigener Prozess mit allen 250 Szenarien. Jeder Lauf erhält unabhängig 600 s insgesamt und 300 s Wurzelzeit. Die Auswahl deckt die vier Gruppen ab; sie behauptet keine Rangfolge ihrer Schwierigkeit. Erfassen: Modellaufbauzeit separat, gesamte Algorithmuszeit einschließlich Start-UB, Zeit je Phase, bearbeitete Szenarien, Solverzeiten, erreichte LB/UB/Gap, Abbruchgrund und Prozessspeicherspitze. Unter macOS `ru_maxrss` ausdrücklich als Bytes in MiB umrechnen; zusätzlich, soweit zugänglich, Systemspeicherdruck und Swap vor/nach jedem Lauf berichten, ohne systemweite Werte allein dem Solver zuzuschreiben. Den Messprozess und seine Kinder eindeutig abgrenzen.

Zeitlimit mit konsistenten Schranken ist ein verwertbares Messergebnis, keine Korrektheitsverletzung. Lizenzfehler, Speicherabbruch oder ungeklärte Numerik stoppen die automatische Folge für Diagnose; fehlende Phasenabdeckung wird als solche ausgewiesen. Die Implementierung wird anhand kontrollierter Kleinmodelle abgenommen, nicht anhand einer unbelegten Erwartung, dass diese vier Originalfälle in 600 s gelöst werden. Erst danach weitere Originalinstanzen und aktivierte Erweiterungen messen. Die langen `paper_root`-/`paper_full`-Suites werden als ausführbare Profile bereitgestellt; ihr kompletter 16-Instanzen-Lauf ist keine Voraussetzung für die Fertigstellung des Codes und wird nicht als stiller Teil eines kurzen Funktionstests gestartet. Bei Speicherproblemen denselben Daten-/Methodenstand auf einem Gerät mit mehr RAM prüfen und die Hardwareabweichung protokollieren; keine zusätzliche algorithmische Variante einführen.

Keine weiteren willkürlichen Sekundenlimits je Oracle oder PROX-Schritt im Referenzprofil: jeder Solve erhält das aktuell verbleibende einschlägige Budget. Profilunterschiede werden nicht nach Betrachtung der Ergebnisse still angepasst. Die Solverzeit jeder Komponente sowie die reale Gesamtzeit messen; ursprüngliche Paperzeiten auf anderer Hardware sind keine Soll-Laufzeiten des M1.

### B6.8 – Referenzwerte und Vergleich ohne unbekannte Optima · Status: aktiv

[U,M,K] Referenzen werden getrennt vom Algorithmus geführt und beeinflussen weder seine Cuts noch seinen regulären Stopp. Jede Referenz trägt Daten-/Modellfingerabdruck, Quelle oder Rechenlauf, Datum, numerische beziehungsweise rationale Beweisart und Status. Ein Referenzwert für eine andere Nachfrageaufbereitung, Szenarioauswahl oder Kosteneinheit wird abgewiesen.

1. **cap101–104:** die vier Einträge `mode=raw_equivalent_positive_part` aus `tmp/bdd3_datenrecherche/rationale_zertifikate.json` übernehmen. `rational_lower` und `rational_upper` sind maßgeblich, nicht die daneben stehenden Float-Anzeigen; die vier abs-Einträge sind ausgeschlossen. Status `certified_interval`, Breite höchstens 1,1·10⁻⁹. Zertifikate vor Übernahme gegen Originaldaten erneut prüfen. Den darin enthaltenen binären Standortvektor und seine zulässige Zuordnung zusätzlich im neuen vollständigen Szenariomodell bewerten; der numerische Gesamtwert muss innerhalb ε_val mit dem Referenzintervall vereinbar sein. Dies testet Daten-/Kostenmodell unabhängig davon, ob BDD im kurzen Lauf die optimale Lösung findet. Referenzlösungen werden nicht als Startheuristik in BDD eingespeist: dort bleibt all-open verbindlich.
2. **cap111–114, cap121–124, cap131–134:** zunächst `unknown`. Separater Referenzpfad außerhalb der BDD-Zeitmessung: zuerst die bereits erprobte unkapazitierte Relaxierung mit anschließender Prüfung ihrer Lösung an allen 250 Kapazitätssystemen. Nur bei nachgewiesener enger Unter-/Obergrenze entsteht ein Referenzintervall; eine nicht zulässige Relaxierungslösung liefert keine Original-UB. Falls dieser Nachweis nicht gelingt, darf das unabhängige direkte Gesamt-MILP mit allen 250 Szenarien einen Referenzlauf liefern. Für solche zusätzlichen großen Läufe gilt ein eigenes dokumentiertes Budget von zunächst 3.600 s, ein Thread und dieselbe Speicherdisziplin; kein unbegrenzter Versuch, fehlende Optima vor Beginn des Kerns zu erzwingen. Sie folgen erst nach der Speicherprüfung, nicht im ersten Umgebungstest. Nach Zeit-/Speicherlimit bleiben erreichte gültige LB/UB als Intervall erhalten, einschließlich Solverstatus und numerischem Zertifikatsniveau. Eine nicht geschlossene Referenzlücke wird nicht zu einem Punktoptimum erklärt.
3. **Auswertung:** ohne Referenz ausschließlich algorithmische LB/UB, operativen Gap, Zeit und Status berichten. Bei Referenzintervall 0<L_ref≤Z*≤U_ref die Referenzlücken als Intervalle berichten. Für nichtnegative LB gilt

   `Root-LB-Lücke ∈ [100(1−LB/L_ref), 100(1−LB/U_ref)]`,

   `Root-UB-Lücke ∈ [100(UB/U_ref−1), 100(UB/L_ref−1)]`.

   Allgemein beide Endpunkte auswerten und Minimum/Maximum nehmen. Optional mit den bereits validierten Algorithmusschranken schneiden, wobei die Herkunft der verschärften Grenzen sichtbar bleibt. Materiell widersprüchliche Intervalle lösen eine Diagnose aus. Nur mathematisch gültige Nichtnegativität bzw. dokumentierte Rundungstoleranz darf eine Anzeige begrenzen; keine fehlerhaften Schranken verdecken. Ein einzelner gerundeter Prozentwert ist nur zulässig, wenn beide Intervallenden auf genau diesen Anzeigewert runden; Kennzeichnung „aus zertifiziertem Referenzintervall“ beibehalten.

Gruppenmittel von Referenzlücken nur mit ausgewiesener Anzahl/Instanzliste bilden; Methoden auf derselben Referenzabdeckung vergleichen. Bei Intervallen untere und obere Grenzen getrennt mitteln. Ohne Referenzen kein vermeintlicher Mittelwert über alle 16 Abstände zum Optimum. Breite Referenzintervalle erlauben entsprechend nur grobe Aussagen. Die vier vorhandenen engen Intervalle reichen für die erste Originaldaten-/Modellabnahme; zwölf weitere bewiesene Optima sind kein Voraussetzungstor für die Implementierung.

### B7.6 – Reihenfolge für die spätere Implementierung und Abnahme · Status: aktiv

Schritt 4 erfolgt erst nach neuem Nutzerauftrag. Die geplante Reihenfolge innerhalb dieses späteren Schritts ist:

1. **Grundlagen:** neue isolierte Umgebung und Lizenztest gemäß B2.4; Datenklassen, synthetische Fixtures und Bodur-Adapter gemäß B1.3/B1.4. Alle 16 Importe gegen Rohdateihashes, datenaudit.json, Szenarioreihenfolge, 2.347 negative Rohwerte, Einheiten und D_eff prüfen. Originalquelle und Semantik sind bereits festgelegt; es ist keine neue Datenentscheidung nötig.
2. **Mathematischer Kern:** direktes kleines CFL-S-Gesamtmodell als unabhängige Referenz, Transport-LP, Kopie-LP, FEAS-LP, vollständig binäres Oracle und alle Zertifikatsformeln. Noch keine große Suite.
3. **Root-Verfahren:** drei Phasen, lokales PROX, Stagnation, Deadlines und Protokoll; zunächst E1–E3 aus.
4. **Baum:** separater Mini-Integrationstest für MIPSOL, LazyConstraints, erneute Cutverletzung, interne Solves, Fehler- und Zeitabbruch; dann Verbindung mit den Wurzelcuts.
5. **Erweiterungen:** E1, E2 und E3 einzeln implementieren und prüfen, anschließend kombiniert. Standard bleibt zunächst core; Erweiterungen sind dennoch Teil des geplanten Lieferumfangs.
6. **Originalversuche:** nach bestandenem Adapter-/Modelltest vier Referenzzertifikate prüfen und die vier Gruppenvertreter gemäß B6.7 ausführen. Alle 16 Instanzen bleiben importierbar; für noch nicht gelaufene Fälle `not_run` statt erfundener Messwerte. Speicher-/Zeitbefund entscheidet über weitere Messungen. Große Paperbudget-Suiten und zusätzliche Referenzläufe sind getrennte Experimente; die ausführbaren Profile gehören zum Codeumfang.

| Abnahmetor | Erforderlicher Nachweis | Kein Ersatz dafür |
|---|---|---|
| Mathematik | Abschnitt 10; direkte Enumeration/Gesamtmodell für kleine Fälle; Dual-/Bound-/Vorzeichenprüfung | nur gleicher Zielfunktionswert in einem Zufallsfall |
| Ausführungsvertrag | echte Gurobi-Tests aller Phasen, Zwischenabbrüche und Callbackfälle | diese MD oder eine Prüfung ihrer Formeln allein |
| E1 | Fixierungswert gleich unfixiertem Oracle unter Voraussetzungen; Zustandsreset | Fixieren wegen großem Absolutbetrag von Lambda |
| E2 | Häufigkeit zählt echte Solves, alle Szenarien für UB, keine Cache-Doppelzählung | ein guter innerer Punkt in einem Szenario |
| E3 | absichtlich vorzeitig beendete Oracles, gültige Bound-Cuts, Incumbent nur als obere Fläche | Status OPTIMAL bei 0,5 % ohne Boundvergleich |
| Originaldaten | alle 16 Manifeste, 250 identifizierte Szenarien, belegte Kosten-/Nachfrageaufbereitung | passende Dateinamen oder neu erzeugte ähnliche Szenarien |
| Vergleich | gleiche Daten/Start-UB/Ressourcen, dokumentierte Software; Referenzintervalle oder Optima gemäß B6.8, sonst fehlende Referenz offen ausweisen | deterministische CAP-Optima oder beste bekannte Lösung als stochastisches Optimum |

**Definition der Fertigstellung von Schritt 4:** Neuer eigenständiger Code einschließlich aller drei einzeln schaltbaren Erweiterungen, eingefrorene Umgebung, dokumentierter Einzellauf-/Suite-Aufruf, vollständige Originaldatenmanifeste und reproduzierbare Tests. Die Abnahmetore oben müssen mit tatsächlichen Ergebnissen belegt sein. Kleine End-to-End-Fälle prüfen core und Erweiterungsprofile gegen Enumeration/direktes Gesamtmodell mit strenger Gap; Phasenübergänge zusätzlich gezielt testen, damit ein früher erfolgreicher Stopp nicht fehlende Phasenabdeckung verdeckt. Fehlerfälle umfassen fehlenden Incumbent/Bound, Ressourcenende im Oracle, PROX und Callback, erneute Lazy-Verletzung sowie Zustandsreset zwischen Szenarien/Ankern. Testergebnisse, vier Original-Smoke-Messungen und verbleibende Ressourcenbeschränkungen werden getrennt berichtet. Ein ungelöstes Originalproblem nach regulärem Zeitlimit verhindert keine Softwareabnahme; ein ungeklärter Lizenz-, Gültigkeits-, Integrations- oder Numerikfehler dagegen schon. Keine Behauptung, alle Originalfälle gelöst zu haben, wenn lediglich der Code fertig ist.

**Gesamtergebnis:** Konzept, Datenquelle, Nachfrageabbildung, Masterdomäne, Algorithmen, Softwarebausteine, Numerik, Ressourcen und Abnahme sind verbindlich festgelegt. Alle acht Empfehlungen sind umgesetzt; es bleibt keine vor Schritt 4 zu treffende Entwurfsentscheidung. Historische BDD-Run-Identität und Journalgleichheit werden ausdrücklich nicht behauptet und sind keine Voraussetzungen für diesen festgelegten Implementierungsumfang. Solverfunktion und Laufzeit werden in Schritt 4 gemessen, nicht durch diese MD vorweggenommen. S1–S7 bleiben unverändert. Schritt 4 kann nach gesondertem Nutzerauftrag beginnen.
