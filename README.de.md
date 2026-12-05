# `portdive`-Skills für den Investment-Desk

[English](README.md)

Was ändert ein neuer Quartalsbericht an deiner Investmentthese? Das Plugin `desk` bringt den Skill `filing-note` in Claude Code und Codex. Ein Analyst prüft den Bericht anhand deiner These. Ein unabhängiger Challenger hinterfragt die Befunde, und derselbe Analyst nimmt einmal Stellung. Der Portfoliomanager entscheidet über jeden Einwand und dokumentiert die Quellen in deinem Workbook. Steht der Bericht noch aus, erfährst du, wann der Desk zuletzt nachgesehen hat und wann die nächste Prüfung ansteht.

**Keine Anlageberatung.** `portdive` unterstützt die Investmentanalyse mit simulierten Portfolios. Keine personalisierten Kauf-, Verkaufs- oder Halteempfehlungen. Deine Anlageentscheidungen triffst du selbst. [Über `portdive`](https://portdive.com/)

## Vor dem Start

Öffne dein bereits eingerichtetes Workbook. Sichere ausstehende Änderungen, damit du mit einem sauberen Git-Arbeitsverzeichnis beginnst. Der Skill nutzt die Befehle zur Berichtsprüfung, die mit Workbook 0.4.0 eingeführt wurden. Die Version steht in der Datei `workbook-release.toml` im Hauptverzeichnis deines Workbooks. Der Skill legt die Analyse im privaten Speicher deines Workbooks ab und antwortet in der beim Setup gewählten Sprache. Für eine vollständige Prüfung muss der Assistent unabhängige Sitzungen starten und deren Beiträge im Workbook ablegen können. Ist eine Rolle gerade nicht verfügbar, nennt er den nächsten Schritt für die Fortsetzung.

## Claude Desktop

Du kannst `desk` direkt in der App installieren. Dafür brauchst du die Claude Code CLI nicht.

1. Öffne in der Seitenleiste **Customize** und dann **Plugins**. Wähle **Add** → **Add marketplace** → **Add from a repository**.
2. Gib `https://github.com/portdive/skills` ein und synchronisiere den Marktplatz. Dieser Weg verwendet den Standardbranch. Für eine bestimmte Veröffentlichung verwende die Claude-Code-Befehle mit Tag weiter unten. Wähle **desk** und füge das Plugin hinzu.
3. Öffne den Tab **Code**. Starte eine neue **Local**-Sitzung und wähle den Ordner deines Workbooks aus. Damit die Plugins mit Claude Code synchronisiert werden, melde dich mit deinem Claude-Konto an und verwende eine unterstützte Version.
4. Tippe `/`, um `desk:filing-note` zu finden. Für den Quartalsbericht von NVIDIA schickst du diese Zeile im Chat.

```text
/desk:filing-note $NVDA 10-Q Q3 FY2027
```

[Plugin-Anleitung von Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude)

## Codex Desktop

1. Öffne in der ChatGPT-Desktop-App **Plugins** in der Seitenleiste. Wähle **Add** → **Add a marketplace**, falls deine App diese Option anbietet. Andernfalls verwende den Codex-CLI-Befehl mit Tag weiter unten, starte die App neu und fahre bei Schritt 3 fort.
2. Gib unter **Source** den Namen `portdive/skills` ein. Möchtest du die Version festlegen, trage unter **Git ref** den Tag `v0.2.0` ein, sobald er unter [Releases](https://github.com/portdive/skills/releases) erscheint. Wähle **Add marketplace**.
3. Wähle im Plugin-Verzeichnis **portdive skills** und installiere **desk**. Fehlt der Marktplatz, starte die App neu. Du kannst ihn auch mit dem ersten Codex-CLI-Befehl unten hinzufügen und das Verzeichnis danach erneut öffnen.
4. Starte einen neuen lokalen Codex-Chat im Ordner deines Workbooks. Tippe `$`, wähle `filing-note` und ergänze Ticker und Bericht. Das Dollarzeichen wählt den Skill aus. Für den Ticker genügt `NVDA`.

```text
$filing-note NVDA 10-Q Q3 FY2027
```

[Marktplatz-Anleitung von OpenAI](https://developers.openai.com/plugins/build/plugins#build-your-own-curated-plugin-list)

## Optionale Berichtsnotiz im Board

Workbook 0.4.0 liefert die private Berichtsnotiz im Chat. Ab Workbook 0.5.1 ist auch die optionale Board-Ansicht verfügbar.
Unterstützt dein eingerichtetes Workbook den Bereich `filing-reviews` der
Board Extension API 1, kannst du eine zweisprachige Ansicht aktivieren. Sie
zeigt zuerst die festgehaltene Antwort und danach die freigegebenen Belege.
Berechtigung und Prüfstand kommen aus dem Workbook. Nur der Eigentümer
bestätigt die Prüfsumme und führt die Installation oder das Update aus.
Die bestehende Berichtsprüfung funktioniert auch ohne die Erweiterung.

Beide Marktplatzinstallationen enthalten das lokale Paket. Relativ zum
installierten Skill `filing-note` liegt es unter `../../extensions/filing-note`.
Du kannst auch dasselbe Skills-Repository und denselben Release-Ref wie beim
Marktplatz verwenden. Die [Anleitung zur Board-Erweiterung](plugins/desk/extensions/filing-note/README.md)
beschreibt beide Wege und die Versionsprüfung per Prüfsumme.

## Updates und Lizenz

Legst du einen Tag fest, bleibt deine Installation auf diesem Stand. Für einen Versionswechsel entfernst du in Codex das Plugin und den Marktplatz und fügst sie mit dem neuen Tag wieder hinzu. In Claude Code änderst du den Marktplatz-Tag und aktualisierst das Plugin. Starte anschließend eine neue Sitzung. [Releases](https://github.com/portdive/skills/releases) · [Änderungsprotokoll](CHANGELOG.md)

Wer den Marktplatz pflegt, kann mit `python3 -B verify_install.py` einen lokalen Kandidaten in beiden Programmen installieren. Nach der Veröffentlichung prüft `python3 -B verify_install.py --published` vom ausgecheckten Release-Tag aus die Installation über GitHub. Eine abgeschlossene Analyse erhält eine private Referenz. Ein anderer beauftragter Skill prüft Fragestellung, These, Berichte, Stichtag und gegebenenfalls das genaue Wertpapier, bevor er die Entscheidung des Portfoliomanagers übernimmt. [Freigabetest](evals/filing-note/README.md) · [Übergabe zwischen Skills](plugins/desk/skills/filing-note/references/handoff.md)

Du kannst die [MIT-Lizenz](LICENSE-MIT) oder die [Apache-Lizenz 2.0](LICENSE-APACHE) wählen. Die Urheberangabe steht in [NOTICE](NOTICE).

## Installation per CLI

Diese Befehle legen den Marktplatz auf `v0.2.0` fest. Verwende sie, sobald der Tag veröffentlicht ist.

**Claude Code** — gib diese Zeilen in einer Claude-Code-Sitzung im Terminal ein.

```text
/plugin marketplace add portdive/skills@v0.2.0
/plugin install desk@portdive
```

**Codex CLI** — führe diese Zeilen in deiner Shell aus.

```sh
codex plugin marketplace add portdive/skills@v0.2.0
codex plugin add desk@portdive
```

Starte danach eine neue Sitzung in deinem Workbook und verwende das NVIDIA-Beispiel für dein Programm von oben.
