# `portdive` skills

[Deutsch](README.de.md)

This public marketplace distributes optional agent skills for Codex and Claude Code. The **desk** plugin includes **filing-note**. It verifies an issuer filing, convenes independent research and challenge, keeps one reply from the original Analyst and hands the evidence to the PM for a decision. A missing filing yields a dated status and next check.

## Install

Marketplace `v0.1.0` contains the `desk` plugin at version 0.1.0. Install it from the public tag. To run it, use a workbook that supports the filing-note handoff introduced in workbook 0.4.0. Access to a personal workbook is granted by its publisher. The notes stay in the selected workbook’s private storage.

In Codex, run these terminal commands and start a fresh session in your workbook.

```sh
codex plugin marketplace add portdive/skills@v0.1.0
codex plugin add desk@portdive
```

In Claude Code, run these commands in the workbook session.

```text
/plugin marketplace add portdive/skills@v0.1.0
/plugin install desk@portdive
```

## Use

In Claude Code, enter `/desk:filing-note $NVDA 10-Q Q3 FY2027`. In Codex, enter `$filing-note $NVDA 10-Q Q3 FY2027`. Both accept `NVDA` or `$NVDA`. The desk asks what the filing changes in your thesis. A completed note returns a private reference that another authorized skill can verify. [Skill handoff](plugins/desk/skills/filing-note/references/handoff.md)

The skill instructions are maintained in English. The guide reads the selected workbook’s language and uses it for the conversation and the PM decision. English is the default. References, filing identifiers and original quotations remain traceable. The guide can resume from a pending handoff when an independent session becomes available. The owner makes real trading decisions.

For a full review, enable independent agent sessions and let the host run the workbook commands and submit private research packets. The workbook accepts a packet through standard input or from a local JSON file. A restricted session can hand back the pending step and resume it later.

## Updates

A tag pin keeps an installation on that version. Choose the next compatible skills tag from [Releases](https://github.com/portdive/skills/releases). To replace a pin in Codex, remove the installed plugin and its marketplace, then repeat the install commands with the new tag. In Claude Code, replace the marketplace pin and update the plugin. Restart the workbook session and check the installed version.

Maintainers can rehearse the tagged installation from a committed checkout with both clients installed. The check compares the installed skill bytes with the checkout and uses disposable settings.

```sh
python3 -B verify_install.py
```

Before releasing a changed skill, run its behavioral evaluation in both hosts. [Filing-note release evaluation](evals/filing-note/README.md)

## License

Choose either the [MIT License](LICENSE-MIT) or [Apache License 2.0](LICENSE-APACHE). Attribution is in [NOTICE](NOTICE).
