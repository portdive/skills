# Filing Note Board extension

Filing Note is an optional presentation for the workbook’s existing filing
reviews. It puts the recorded answer first and keeps evidence from the current
and earlier rounds accessible. The workbook supplies the authorized records and
controls when a question, an accepted decision or a historical round appears.

Die optionale Berichtsnotiz ergänzt die vorhandenen Berichtsprüfungen im
Workbook-Board. Die festgehaltene Antwort steht zuerst. Belege aus der aktuellen
und früheren Runden bleiben erreichbar. Das Workbook stellt die zugelassenen
Belege bereit und kennzeichnet frühere Antworten als Verlauf.

## Publisher responsibility / Zuständigkeit

| Role / Rolle | Party / Zuständig |
| --- | --- |
| Author / Urheber | portdive |
| Owner / Projektverantwortung | [@holgo99](https://github.com/holgo99) |
| Maintainer / Projektpflege | [@holgo99](https://github.com/holgo99) |

The manifest records authorship, ownership and maintenance separately in
`author`, `owners`, and `maintainers`.

Das Manifest führt Urheberschaft, Projektverantwortung und Projektpflege
getrennt als `author`, `owners` und `maintainers`.

## Install / Installieren

Use an initialized workbook that supports the `filing-reviews` slot in Board
extension API 1. The extension supports both Real and Simulated when the
workbook permits access to filing-review records. Only the owner accepts the
package digest and chooses whether to install it. The filing-note skill also
delivers the private note in chat on workbook 0.4.0. Board extension support starts in 0.5.1.

Verwende ein eingerichtetes Workbook mit dem Bereich `filing-reviews` in Board
Extension API 1. Die Erweiterung unterstützt Real und Simuliert, wenn das
Workbook Zugriff auf die Berichtsprüfungen gewährt. Nur der Eigentümer bestätigt
die Prüfsumme und führt die Installation aus. Der Skill funktioniert auch mit
der privaten Notiz im Chat ab Workbook 0.4.0. Board-Erweiterungen werden ab 0.5.1 unterstützt.

The package declares `engines.workbook` in `package.json`. Check the version
in the recipient’s `workbook-release.toml` before installing or updating.
If the workbook imports its runtime separately, use the installed runtime’s
verified publisher tag and matching commit. If neither source establishes
the minimum, continue with the private note and skip the Board installation or update.
The v0.5.1 installer checks the API, slot and capabilities. The owner or
guiding skill checks the version floor.

Prüfe vor Installation und Update die Version in `workbook-release.toml`
gegen `engines.workbook`. Bei separat eingebundener Laufzeit kannst du den
verifizierten Release-Tag des Herausgebers und den zugehörigen Commit der
installierten Laufzeit verwenden. Lässt sich die Mindestversion auf keinem
Weg belegen, nutze die private Notiz und überspringe Installation oder Update
der Board-Erweiterung. In v0.5.1 prüft der Installer API, Bereich und
Fähigkeiten. Die Mindestversion prüft der Eigentümer oder der begleitende Skill.

From the recipient workbook checkout, use the same source, ref and ID for
inspection and installation. Run these commands after the release ref exists,
or set `SOURCE` and `REF` to a reviewed local Git checkout and ref. Set
`DIGEST` to the exact package SHA-256 from the inspection.

```sh
SOURCE=https://github.com/portdive/skills.git
REF=v0.2.0
python3 scripts/board_extensions.py inspect "$SOURCE" --ref "$REF" --id filing-note
python3 scripts/board_extensions.py install "$SOURCE" --ref "$REF" --id filing-note --digest "$DIGEST"
```

For a local package, use the directory containing this README as `SOURCE` and
omit `--ref` from both commands. From the installed skill’s directory, the
sibling package is `../../extensions/filing-note`. You may copy the complete
package to a location you control. The plugin and the Board package have
separate installation states.

Für eine lokale Installation setze `SOURCE` auf das Verzeichnis mit dieser
README und lasse `--ref` in beiden Befehlen weg. Relativ zum installierten Skill
liegt das Paket unter `../../extensions/filing-note`. Du kannst das vollständige
Paket in ein eigenes Verzeichnis kopieren. Die Installation des Plugins und
die Freigabe der Board-Erweiterung erfolgen getrennt.

## Update / Aktualisieren

Start with the same stored source and extension ID. Choose the next Git
release ref, review its changelog and digest, and use that same ref in the
update. A folder-based installation reads the stored folder and uses both
commands without a ref. Disabling or removing the reader restores the native
presentation of stored reviews.

Nutze dieselbe gespeicherte Quelle und Erweiterungs-ID. Wähle den nächsten
Git-Release-Ref, prüfe Änderungsprotokoll und Prüfsumme und übergib denselben
Ref beim Update. Bei Installation aus einem Ordner liest das Workbook den
gespeicherten Ordner. In beiden Befehlen entfällt dann der Ref. Nach dem
Deaktivieren oder Entfernen zeigt das Workbook die gespeicherten
Berichtsprüfungen in seiner eingebauten Ansicht.

```sh
python3 scripts/board_extensions.py check-update filing-note --ref "$NEW_REF"
python3 scripts/board_extensions.py update filing-note --ref "$NEW_REF" --digest "$NEW_DIGEST"
```

## Workbook records and presentation / Workbook-Daten und Ansicht

The workbook’s research writer retains accepted packets and rounds. The
native Board and the extension are rebuildable, read-only projections of the same
workbook-wide review. Owner decisions are scoped to the portfolio mode and
the adjudicated round. Retrying, rebuilding, or disabling the extension must
never dispatch seats, publish pending findings, or change review records.

Das Workbook speichert die angenommenen Beiträge und Prüfrunden über den
zuständigen Research-Befehl. Die eingebaute Ansicht und die Erweiterung
zeigen dieselbe workbookweite Berichtsprüfung schreibgeschützt an und
lassen sich daraus neu erzeugen. Entscheidungen des Eigentümers gelten
für den jeweiligen Portfoliomodus und die entschiedene Runde. Wiederholen,
Neuerzeugen oder Deaktivieren der Erweiterung darf weder Rollen beauftragen
noch ausstehende Befunde veröffentlichen oder Prüfungsdaten verändern.

See `architecture.toml` at the consuming workbook’s root for its selective
event sourcing contract. Run the verifier from that workbook. It uses fictional
records. Select the command for the source you actually inspected.

Der Host-Prüflauf verwendet fiktive Daten. Starte ihn im empfangenden Workbook.
Wähle den Befehl für die Quelle, deren Prüfsumme du kontrolliert hast.

**Git release / Git-Release**

```sh
python3 -B scripts/verify_board_extension.py "$SOURCE" --ref "$REF" --id filing-note
```

**Package directory / Paketordner**

```sh
python3 -B scripts/verify_board_extension.py "$SOURCE" --id filing-note
```

Compare the verifier’s `digest` with the one from inspection. A successful
check of a different digest does not verify your copy.

Vergleiche den ausgegebenen `digest` mit der Prüfsumme aus der Paketprüfung.
Beide müssen übereinstimmen, damit das Ergebnis für deine Kopie gilt.

## Authoring

```sh
npm ci --ignore-scripts
npm run build
npm test
npm run --silent evidence
```

The locked TypeScript compiler checks the source. The build evaluates trusted
authoring code and serializes the declared object to `board.json`. The Board
reads the JSON. Section order and wording belong to the extension within the
host’s approved vocabulary. Each released seat’s evidence has its own
ordered packet components and labels. English is the required fallback. Keep the answer
first, and use only the authorized sections, labels and seat names exposed by
the filing reader. Changes to source, generated output, fixtures and the
changelog belong in the same release. The evidence command emits the package
digest and checks, with a Git commit when the portable bytes match it. The
included workflow runs these checks when the package is its own GitHub repository.

The [fixture](fixtures/filing-review.json) describes fictional review states.
The package test checks declarations and the build. Host integration tests
exercise how a workbook renders its records.

Licensed under [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE). Attribution
is recorded in [NOTICE](NOTICE).
