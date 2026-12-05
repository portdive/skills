# Changelog

## v0.2.0

### desk 0.2.0

- Ship the optional Filing Note Board extension with English and German presentation, a changelog, and reproducible TypeScript author checks.
- Support opt-in installation and digest-pinned updates from either the local package directory or the Skills repository in Board hosts that support filing reviews.
- Identify the owner and maintainer roles separately from the extension author.
- Keep the existing filing-note skill and its machine handoff on the workbook 0.4.0 baseline.

### Deutsch

- Die optionale Berichtsnotiz zeigt die festgehaltene Antwort zuerst und hält die Belege aktueller und früherer Runden bereit.
- Das Paket weist Projektverantwortliche und Pflegende getrennt vom Urheber aus.
- Installation und Updates sind sowohl aus einem lokalen Paketordner als auch aus dem Skills-Repository möglich. Die geprüfte Paketprüfsumme gilt für die gewählte Quelle. Der bestehende Skill und seine Übergabe funktionieren weiterhin ab Workbook 0.4.0.

## v0.1.0

### desk 0.1.0

- Initial public `desk` plugin for Codex and Claude Code.
- Added issuer filing reviews with an independent challenge, an immutable Analyst response, PM adjudication and owner-language reporting.
- A calling skill can verify that the PM decided its question for the same thesis, filings, evidence cutoff and Risk listing. A missing match leaves the decision with the original review. Identical authorized starts use one review ID.
