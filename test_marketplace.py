"""Contracts shared by the two install guides and the two plugin hosts."""

import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent
VERSION = r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"


def manifest(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def guide(name):
    return (ROOT / name).read_text(encoding="utf-8")


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        self.codex = manifest(".agents/plugins/marketplace.json")
        self.claude = manifest(".claude-plugin/marketplace.json")
        self.en = guide("README.md")
        self.de = guide("README.de.md")
        self.changelog = guide("CHANGELOG.md")
        self.tag = re.search(r"^## (v" + VERSION + r")$", self.changelog, re.M).group(1)

    def test_both_hosts_resolve_every_packaged_plugin(self):
        self.assertEqual(self.codex["name"], "portdive")
        self.assertEqual(self.claude["name"], self.codex["name"])
        folders = {path.name for path in (ROOT / "plugins").iterdir() if path.is_dir()}
        self.assertIn("desk", folders)
        for catalog in (self.codex, self.claude):
            self.assertCountEqual([row["name"] for row in catalog["plugins"]], sorted(folders))
        for name in sorted(folders):
            with self.subTest(plugin=name):
                path = Path("plugins", name)
                codex = next(row for row in self.codex["plugins"] if row["name"] == name)
                claude = next(row for row in self.claude["plugins"] if row["name"] == name)
                self.assertEqual(codex["source"], {"source": "local", "path": "./" + path.as_posix()})
                self.assertEqual(claude["source"], codex["source"]["path"])
                self.assertNotIn("version", codex)
                self.assertNotIn("version", claude)
                portable = manifest(path / "plugin.json")
                self.assertEqual(portable.pop("$schema"), "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
                self.assertEqual(portable, manifest(path / ".claude-plugin/plugin.json"))
                self.assertEqual(portable["name"], name)
                self.assertRegex(portable["version"], "^" + VERSION + "$")
                heading = "### " + name + " " + portable["version"]
                self.assertIn(heading, self.changelog.split("\n## ")[1].splitlines())

    def test_public_package_carries_both_license_choices(self):
        self.assertEqual(manifest("plugins/desk/plugin.json")["license"], "MIT OR Apache-2.0")
        for filename in ("LICENSE-MIT", "LICENSE-APACHE", "NOTICE"):
            self.assertEqual((ROOT / "plugins/desk" / filename).read_bytes(), (ROOT / filename).read_bytes())
            for doc in (self.en, self.de):
                self.assertIn("(" + filename + ")", doc)

    def test_guides_have_matching_examples_and_pin_the_cli_marketplace_release(self):
        def fenced(doc):
            return re.findall(r"^`{3}[^\n]*\n(.*?)^`{3}$", doc, re.M | re.S)
        self.assertEqual(fenced(self.en), fenced(self.de))
        commands = [line for block in fenced(self.en) for line in block.splitlines()]
        expected = "portdive/skills@" + self.tag
        for line in ("codex plugin marketplace add " + expected, "/plugin marketplace add " + expected,
                     "codex plugin add desk@portdive", "/plugin install desk@portdive"):
            self.assertIn(line, commands)
        for doc in (self.en, self.de):
            references = re.findall(r"portdive/skills@([A-Za-z0-9._/-]+)", doc)
            self.assertEqual(set(references), {self.tag})

    def test_guides_name_the_installed_skill_for_each_host(self):
        skill = ROOT / "plugins/desk/skills/filing-note/SKILL.md"
        text = skill.read_text(encoding="utf-8")
        front = re.match(r"^---\n(.*?)\n---\n", text, re.S).group(1)
        self.assertRegex(front, r"(?m)^name: filing-note$")
        self.assertRegex(front, r"(?m)^description: \S")
        for doc in (self.en, self.de):
            claude, after_claude = doc.split("## Claude Desktop\n")[1].split("## Codex Desktop\n")
            codex = after_claude.split("\n## ", 1)[0]
            self.assertIn("/desk:" + skill.parent.name + " $NVDA 10-Q Q3 FY2027", claude)
            self.assertIn("$" + skill.parent.name + " NVDA 10-Q Q3 FY2027", codex)
            self.assertNotIn("$NVDA", codex)

    def test_guides_show_the_disclaimer_before_install_and_leave_cli_last(self):
        for doc, notice, website, cli_heading in (
            (self.en, "Not financial advice", "https://portdive.com/en/", "CLI installation"),
            (self.de, "Keine Anlageberatung", "https://portdive.com/", "Installation per CLI"),
        ):
            intro = doc.split("## Claude Desktop")[0]
            self.assertIn(notice, intro)
            self.assertIn("(" + website + ")", intro)
            self.assertEqual(re.findall(r"^## (.+)$", doc, re.M)[-1], cli_heading)


if __name__ == "__main__":
    unittest.main()
