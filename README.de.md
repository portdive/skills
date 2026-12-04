# `portdive`-Skills

[English](README.md)

Dieser öffentliche Marktplatz bietet Skills für Codex und Claude Code. Das Plugin **desk** enthält **filing-note**. Es prüft, ob der angeforderte Bericht vorliegt. Ein Analyst prüft die Belege, ein unabhängiger Prüfer hinterfragt sie, und derselbe Analyst nimmt einmal Stellung. Der Portfoliomanager entscheidet über jeden Einwand. Fehlt der Bericht, nennt der Assistent den Prüfzeitpunkt und den nächsten Termin.

## Installation

Die Marktplatzversion `v0.1.0` enthält das Plugin `desk` in Version 0.1.0. Die Installation erfolgt über den öffentlichen Tag. Zum Einsatz brauchst du ein Workbook mit der in Version 0.4.0 eingeführten Übergabe von Berichtsanalysen. Den Zugriff auf ein persönliches Workbook vergibt dessen Herausgeber. Die Analysen bleiben im privaten Speicher des ausgewählten Workbooks.

Führe in Codex diese Terminalbefehle aus und öffne danach eine neue Sitzung in deinem Workbook.

```sh
codex plugin marketplace add portdive/skills@v0.1.0
codex plugin add desk@portdive
```

Gib in Claude Code diese Befehle in der Workbook-Sitzung ein.

```text
/plugin marketplace add portdive/skills@v0.1.0
/plugin install desk@portdive
```

## Verwendung

Gib in Claude Code `/desk:filing-note $NVDA 10-Q Q3 FY2027` ein, in Codex `$filing-note $NVDA 10-Q Q3 FY2027`. Beide verstehen `NVDA` und `$NVDA`. Der Desk prüft, was sich durch den Bericht an deiner These ändert. Eine fertige Analyse liefert eine private Referenz, die ein weiterer beauftragter Skill prüfen kann. [Übergabe zwischen Skills](plugins/desk/skills/filing-note/references/handoff.md)

Die Skill-Anweisungen sind auf Englisch. Wählst du im Setup **Deutsch**, erklärt der Assistent die Fragen, Befunde und die Entscheidung des Portfoliomanagers auf Deutsch. Ohne Sprachwahl gilt Englisch. Originalzitate, Quellen, Kennungen und Bestätigungstexte bleiben erhalten. Fehlt eine unabhängige Sitzung, zeigt der Assistent die ausstehende Übergabe an. Über echte Transaktionen entscheidest du selbst.

Für die vollständige Prüfung muss der Assistent unabhängige Sitzungen starten, die Workbook-Befehle ausführen und die privaten Beiträge der Analysten einreichen können. Das Workbook liest sie über die Standardeingabe oder aus einer lokalen JSON-Datei. Fehlt eine Berechtigung, zeigt der Assistent den offenen Schritt an und kann ihn später fortsetzen.

## Aktualisierungen

Die Installation bleibt auf dem angegebenen Tag. Wähle die nächste kompatible Version unter [Releases](https://github.com/portdive/skills/releases). Entferne in Codex das installierte Plugin und den Marktplatz und wiederhole die Installation mit dem neuen Tag. Ersetze in Claude Code den Tag des Marktplatzes und aktualisiere das Plugin. Starte die Workbook-Sitzung neu und prüfe die installierte Version.

Wer den Marktplatz pflegt, kann die Installation eines Tags mit beiden installierten Programmen lokal prüfen. Der Test verwendet temporäre Einstellungen und vergleicht den installierten Skill bytegenau mit dem eingecheckten Stand.

```sh
python3 -B verify_install.py
```

Vor einer Freigabe den geänderten Skill in beiden Programmen mit echten Sitzungen prüfen. [Freigabetest für die Filing Note](evals/filing-note/README.md)

## Lizenz

Du kannst die [MIT-Lizenz](LICENSE-MIT) oder die [Apache-Lizenz 2.0](LICENSE-APACHE) wählen. Die Urheberangabe steht in [NOTICE](NOTICE).
