# `portdive` desk skills

[Deutsch](README.de.md)

What does a new company filing change in your investment thesis? The `desk` plugin gives Claude Code and Codex a skill called `filing-note`. An Analyst reads the filing against your thesis, an independent Challenger tests the findings, and the original Analyst replies once. The Portfolio Manager rules on each objection and records the sources in your workbook. If the filing is still outstanding, you get the time of the check and when to look again.

**Not financial advice.** `portdive` supports investment research using simulated portfolios. No personalized buy, sell, or hold recommendations. You make your own investment decisions. [About `portdive`](https://portdive.com/en/)

## Before you start

Open your own initialized workbook and save any outstanding changes so you start with a clean Git working tree. The skill uses the filing-review commands introduced in workbook 0.4.0. You can check the version in the workbook’s root `workbook-release.toml`. It writes the note to the workbook’s private storage and answers in the language selected during setup. A full review needs independent agent sessions and permission to submit their research to the workbook. If a seat is unavailable, the skill gives you the next step so you can resume.

## Claude Desktop

You can install `desk` from the app without installing the Claude Code CLI.

1. In the sidebar, open **Customize**, then **Plugins**. Choose **Add** → **Add marketplace** → **Add from a repository**.
2. Enter `https://github.com/portdive/skills` and sync the marketplace. This installs from the repository’s default branch. For the specific release, use the tagged Claude Code commands below. Select **desk** and add it.
3. Open the **Code** tab. Start a new **Local** session and select your workbook folder. Desktop plugins sync to Claude Code when signed in with your Claude account on a supported version.
4. Type `/` to find `desk:filing-note`. To review NVIDIA’s quarterly filing, send this in the chat.

```text
/desk:filing-note $NVDA 10-Q Q3 FY2027
```

[Claude’s plugin guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude)

## Codex Desktop

1. In the ChatGPT desktop app, open **Plugins** in the sidebar. Choose **Add** → **Add a marketplace** if your app offers it. Otherwise use the tagged Codex CLI command below, reopen the app and continue at step 3.
2. Enter `portdive/skills` under **Source**. To pin the release, enter `v0.2.0` under **Git ref** once the tag appears in [Releases](https://github.com/portdive/skills/releases). Choose **Add marketplace**.
3. In the Plugins Directory, select **portdive skills**, choose **desk** and install it. If the marketplace is missing, restart the app. You can also register it with the first Codex CLI command below, then reopen the directory.
4. Start a new local Codex chat in your workbook folder. Type `$` to select `filing-note`, then add the ticker and filing. The dollar sign selects the skill. Enter the ticker as `NVDA`.

```text
$filing-note NVDA 10-Q Q3 FY2027
```

[OpenAI’s marketplace guide](https://developers.openai.com/plugins/build/plugins#build-your-own-curated-plugin-list)

## Optional Filing Note Board reader

Workbook 0.4.0 delivers the private filing note in chat. Workbook 0.5.1 adds the optional Board reader. If your initialized
workbook supports the `filing-reviews` slot in Board extension API 1, you can
opt in to a bilingual reader with the recorded answer first and its released
evidence close by. The Board follows the workbook’s authority and review
state. Only the owner accepts the digest and runs the Board install or update.
Your existing review works if the extension is absent or unavailable.

Both marketplace installs carry the local package. From the installed
`filing-note` skill directory it is at `../../extensions/filing-note`. You
can also install from the same Skills repository and release ref used for
the marketplace. The [Board extension guide](plugins/desk/extensions/filing-note/README.md)
shows both paths and digest-pinned updates.

## Updates and license

A tag pin keeps your installation on the selected release. To change it in Codex, remove the installed plugin and marketplace, then add them again with the new tag. In Claude Code, replace the marketplace pin and update the plugin. Start a fresh session to use the update. [Releases](https://github.com/portdive/skills/releases) · [Changelog](CHANGELOG.md)

Maintainers can run `python3 -B verify_install.py` to install a local candidate in both hosts. After publication, check out the released tag and run `python3 -B verify_install.py --published` to verify installation from GitHub. A completed note also has a private reference. A calling skill checks the question, thesis, filing, cutoff and requested Risk listing before reusing the PM’s decision. [Evaluation](evals/filing-note/README.md) · [Skill handoff](plugins/desk/skills/filing-note/references/handoff.md)

Choose either the [MIT License](LICENSE-MIT) or [Apache License 2.0](LICENSE-APACHE). Attribution is in [NOTICE](NOTICE).

## CLI installation

These commands pin the marketplace to `v0.2.0`. Use them once that tag is published.

**Claude Code** — enter these in a Claude Code terminal session.

```text
/plugin marketplace add portdive/skills@v0.2.0
/plugin install desk@portdive
```

**Codex CLI** — run these in your shell.

```sh
codex plugin marketplace add portdive/skills@v0.2.0
codex plugin add desk@portdive
```

Start a new session in your workbook and use the NVIDIA example for your host above.
