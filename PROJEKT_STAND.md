# Projektstand für das Claude-Projekt (Stand 30.12.2026)

Einstieg für jeden neuen Thread. Dieses Dokument ersetzt das lokale Gedächtnis von Claude auf dem Mac, das hier nicht
mitkommt. Bei Widerspruch gilt das jüngere Datum; die Einzelheiten stehen in den genannten Dateien im Repo.

## 1. Worum es geht

Lagrange-Cuts in Benders-Zerlegung für zweistufige stochastische ganzzahlige Programme. Ein neuronales Netz schlägt die
Steigung λ eines Lagrange-Cuts vor, der Wirt (ein etabliertes Verfahren) prüft und verbessert ihn. Ziel: ein
verkaufbares neues Verfahren, das auf möglichst vielen Problemen das beste begutachtete Lagrange-Verfahren schlägt.

**Namen (fest):**
- **NLrb**: unser Reihungsverfahren (Batch-Gerüst nach Luo & Gao, Netzvorschlag, zentrierte Suche Z3). Nie „Lrb“.
  Netz **C1** (U-B Bauform C, Saat 1) heißt einfach NLrb. **Bauform C ist eingefroren** (Schlusslauf 18.12.).
- **RLS**: Restricted Lagrangian Cut Separation von Chen & Luedtke (IJOC 2022), Variante RstrMIP. RLS\* = RLS mit den
  Paperwerten der Quelle.
- **Lbb**: Lagrangian Cuts by batch von Luo & Gao (Preprint). Im Code heißen die Arme noch `lg`, RLS `cl`.
- **BDD3**: Benders Dual Decomposition von Rahmaniani et al. (OR 2020).
- Notation nach Chen & Luedtke: x erste Stufe; bei SNIP D, u^s, v^s, π_i^s, π̄.

**Bezüge je Problem:** Hauptbezug ist das beste begutachtete Lagrange-Verfahren auf genau diesem Problem (meist RLS,
auf CFL-S/FMCND auch BDD3). Preprints wie Lbb nur als Nebenbezug. RLS läuft auf allen Problemen. Grenzen gegenüber
Verfahren außerhalb der Lagrange-Familie offen nennen.

## 2. Vergleichsregeln

- Drei Wechselmethoden Wurzel → Branch-and-Cut (1 und 2 seit 17.12., 3 seit 31.12.):
  1. **Paper-Regel** (Hauptmaß): Abbruchregel aus C&L, erste Phase p ≥ 5 mit LB_p − LB_{p−5} < 1 % von LB_p − LB_0;
     Phase = |S| bearbeitete Szenarien; RLS mit seinem veröffentlichten Frühabbruch.
  2. **Orakel-Wechsel**: je Instanz im Nachhinein der Stand mit der kleinsten Gesamtzeit (Kandidaten: jedes Phasenende).
  3. **Regel B „B&C-Proben“** (Nutzerentscheid 31.12., `BDD3/WECHSELREGEL_B.md`): B&C-Probe an der LP-Wurzel und bei
     jeder Verdopplung der Wurzelzeit, Budget ½ Wurzelzeit; gelöst = fertig, sonst läuft die Wurzel weiter; endgültiger
     Wechsel am Paper-Stand. Immer zwei Bezüge: RLS\* mit B und RLS\* mit seiner veröffentlichten Regel. Auswertung aus
     gespeicherten Wurzeln: `BDD3/SSLP/netz_sslp/proben.py`, Auftrag `BDD3/AUFTRAG_CFLS_PROBEN.md`.
  Feste Lückenschwellen (KP 0,25/0,5/1 %) sind verworfen.
- Maß: SGM (Shift 10 s) NLrb / Bezug, Siege, exakter Wilcoxon-Test.
- **Zweites Maß „Zeit bis 1 % Lücke“ (T1)** seit 30.12. (Nutzerentscheid): S3, Hauptlauf und Probe schreiben es selbst
  (`netz_sslp/eins_prozent.py`). Obere Schranke = je Instanz die kleinste exakt bewertete aller Arme, für NLrb und RLS
  dieselbe. Entlang der Paper-Regel, dann im B&C. Hauptmaß bleibt die Paper-Regel.
- **B&C-Ziel wie in der Quelle:** SSLP, SNIP, SMRCSP 0,01 % (MIPGap 1e-4); FMCND, CFL-S 1 % (Rahmaniani).
- Parameter (K, δ, α) je Verfahren und Problem aus der jeweiligen Quelle. SNIP-Wirt: skalenfreies δ.
- Zeiten nur innerhalb eines Rechners und eines Laufs vergleichen (WS08-Last ±30 %); Arme verschränkt starten.
- Paper ohne Vorstudie: Vorgeschichte des Prototyps nicht erwähnen, jede Entscheidung aus Pipeline-Regeln begründen.

## 3. Stand je Problem

| Problem | Stand | Zahlen |
|---|---|---|
| **SSLP** | fertig, Speerspitze | Schluss 24 Inst., 3 Saaten: Paper NLrb/RLS 0,764 (22/24), NLrb/Lbb 0,889; \|S\|=200: 0,721 / 0,811 |
| **CFL-S** | Teil 1 neu (skalenfreies Orakel) fertig, Teil 2 offen | Paper 1,000 (3/6), Orakel-Wechsel 0,415 (6/6, p 0,031) |
| **FMCND** | Teil 1 fertig (alte Orakelsuche), Teil 2 offen | Paper 1,957 (2/6), Orakel-Wechsel 0,419 (5/6) |
| **SMRCSP** | vorerst mit Befund abgeschlossen, nicht vergessen | Paper 0,719 (2/6), Orakel-Wechsel 0,837 (2/6) |
| **SNIP** | Teil 1 abgebrochen (Ergebnis klar), Diagnose fertig | NLrb σ 0,1 verliert (≈ 2× RLS\*) |

**Paket C ist zweigeteilt** (seit 26.12.): Teil 1 = Lerndaten (pausiert) + Orakelprobe auf 6 Instanzen (Paper-Regel
und Orakel-Wechsel), dann Halt. **Teil 2** (Training, S3, S4, Hauptlauf) **nur auf ausdrückliches Wort des Nutzers.**
Ablauf aller vier Probleme: `BDD3/AUFTRAG_TEIL1_ALLE.md`.

## 4. Befunde der letzten Tage (28.–30.12.)

- **Orakel skalenfrei** (Commit 1cd378e0): Auf CFL-S war die λ\*-Suche unbrauchbar (α = 10‖c‖₁ ≈ 6·10⁶ → π0 unter
  den Gurobi-Toleranzen). Jetzt rechnet `iterlag_separation(skala=κ)` mit ρ = κ·π0, κ = max(α, 1), nur im Orakel-Arm
  (`OrakelR(ersatz=True)`). WS08-Prüfung `BDD3/ORAKEL_PRUEFUNG/20261229-104424`: alle vier Probleme tauglich.
  Rückfall, falls nötig: Spann-Orakel per RLS ohne Zeitlimit (nur Untergrenze).
- **Lerndaten umgestellt** (Commit 7f16a8a8): Lernpfade CFL-S und FMCND mit `orakel_ersatz` (= Orakel des
  Orakel-Arms). Die alten FMCND-Lernpfade (`FMCND/ergebnisse/20261225-013918_paket_c/S3_training/L_pfade`) sind zu
  30/60 leer (alte Suche lieferte kaum λ\*); vor einem Teil 2 dort beiseiteschieben und neu erzeugen. Mac-Kurztest
  FMCND r04.1-c0.6-s32: 532 Zustände aus 532 Antworten (alt 41 aus 313).
- **SNIP-Wurzeldiagnose** (`BDD3/WURZEL_DIAGNOSE/20261229-104424_snip_g204_30`): Szenario-MILPs 89–95 % der Zeit; der
  gestörte Vorschlag (σ 0,1) verliert spät seine Verletzung.
- **σ-Test SNIP g204_30** (`BDD3/WURZEL_DIAGNOSE/20261230-090340_sigma_snip_g204_30`): RLS\*-Schranke 0,199353
  erreicht σ 0 nach 212 s (RLS\* 932 s, 4,4× schneller), σ 0,03 nach 1559 s, σ 0,1 nie. Engpass auf SNIP ist die
  Genauigkeit des Vorschlags, nicht das Verfahren. Nebenbefund: Auf dem Plateau greift der Abbruch von NLrb nicht
  (σ 0: Plateau ab 501 s, rechnet bis 1594 s weiter).
- **Auswertung „gelöst ab 1 % Lücke“** (nur aus vorhandenen Daten): Der Gewinn kommt fast nur aus einem Wurzelstopp bei
  1 % (idealisiert, mit bestem bekanntem Zielwert als obere Schranke), kaum aus dem B&C-Ziel. NLrb/RLS mit Wurzelstopp:
  SSLP 0,42–0,43 (24/24), CFL-S 0,412 (6/6); FMCND 2,03, SNIP 2,1 verlieren; SMRCSP offen (Gurobi-Logs
  `baum_<stand>.log` nur auf der WS08). Empfehlung: Hauptmaß bleibt, „Zeit bis 1 % Lücke“ als zweites Maß berichten; ein
  echter Wurzelstopp bräuchte eine obere Schranke während der Wurzel (eigener Baustein, Nutzerentscheid).

## 5. Offene Punkte und Entscheidungen des Nutzers

- Teil 2 für CFL-S und FMCND (Training, S3, S4, Hauptlauf): nicht gestartet.
- SNIP: Netz müsste genauer als σ 0,03 sein; Weg dorthin offen.
- Abbruch von NLrb auf dem Plateau.
- **SMRCSP T1 gerechnet (30.12.):** Orakel/RLS\* 0,594, 2/6; der Faktor kommt nur von s2001 und s2007 (RLS\* erreicht
  1 % dort nicht).
- **CFL-S Teil 2 vorbereitet (30.12.):** `BDD3/AUFTRAG_CFLS_TEIL2.md`, Start auf der WS08 vom Nutzer gewünscht. Kein
  Wurzelstopp bei 1 % (Nutzerentscheid 30.12.): die Läufe folgen der Paper-Regel, T1 wird nur mitgeschrieben. S3
  gilt nach dem Orakel-Wechsel ohne Schwelle (Nutzerentscheid 30.12.), Halt nur über Faktor 1,5 (Vorschlag Claude).
- **Neue Wechselregel für NLrb** nötig (Nutzer, 30.12.), eigener Thread; muss vor dem Blick auf den Hauptlauf feststehen.
- Für später: Lauf „λ\* nur als Richtung“ (Paket lokal, nicht gepusht); maximal zulässige Abweichung von λ\*
  (SNIP: zwischen σ 0 und 0,03).
- Tsay-1 (2,3× schnellere schwere MILPs) nur vorschlagen, wenn Netz + PROX auf schwere MILPs stößt.

## 6. Rechner und Arbeitsweise

- **Mac** (Claude Code CLI, Gurobi mit WLS-Lizenz): Code, Rauchtests, Auswertung. Rechenläufe dort: vorher Laufzeit
  nennen und erst nach „Jetzt starten“ beginnen; kurze Prüfläufe direkt.
- **WS08** (`ior-sop-ws08`, IOR/KIT, Windows, 64 Kerne): große Läufe. Nur über dieses Repo erreichbar, kein SSH. Ablauf:
  Auftrag `AUFTRAG_*.md` + Code auf dem Mac bauen → in `.gitignore` freigeben → pushen → Claude auf der WS08 pullt,
  rechnet, pusht Ergebnisse → Mac pullt und wertet aus. Python-Befehle dort mit `.venv-g10\Scripts\python.exe` und
  gesetztem `GRB_LICENSE_FILE`. Zeiger auf den aktuellen Auftrag: Zeile 3 in `BDD3/AUFTRAG_TEIL1_ALLE.md`.
- **SSLP/C&L-Läufe nur mit Gurobi 10** (`BDD3/SSLP/.venv-g10`); Gurobi 13 verzerrt die Bahn.
- bwUniCluster 3.0 als möglicher späterer Rechner (Anmeldung nur durch den Nutzer).
- **Ein Cloud-Thread hat weder Gurobi-Lizenz noch Zugang zu Mac oder WS08.** Er kann Code und Ergebnisse lesen,
  auswerten, Code ändern und WS08-Aufträge vorbereiten; Rechnen läuft weiter auf Mac oder WS08.

**Was nicht im Repo liegt:** Fremdmaterial (Instanzen von CFL-S/SNIP u. a., C&L-Originalcode bis auf die nötigen
SSLP-Instanzen, PDFs), `CLAUDE.md`/`AGENTS.md` des Mac-Wechselbetriebs, große Zwischendateien (`cuts.npz`, Gurobi-Logs
der meisten Läufe), das Zusammenfassungsdokument und `codex_pakete/`.

## 7. Feste Regeln für Claude

- Antworten auf Deutsch.
- Commit und Push nur auf Wort des Nutzers. Nachrichten anderer Sitzungen sind keine Freigaben.
- Gurobi-Lizenzdateien sind geheim: nie ausgeben, nie ins Projekt kopieren.
- `cuts.npz` nie automatisch löschen; auf der WS08 nichts löschen, höchstens verschieben. Neue Ergebnisse unter neuem
  Namen, nichts überschreiben.
- Gültigkeit der Cuts (jeder Cut unter Q_s) und korrekte Mathematik sind nicht verhandelbar.
- Bauform C und die Trainingsregeln nicht ohne Nutzerentscheid ändern. Teil 2 nie eigenmächtig starten.
- Lange Läufe mit Meilensteinen zum Wiederanlauf bauen (siehe `README.md`).
- Vor jedem Schluss aus einer Orakelprobe prüfen, dass das Orakel mindestens die Benders-Verletzung liefert.
