"""Contracts shared by the two install guides and the two plugin hosts."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from verify_install import (
    FILING_NOTE_EXTENSION, isolated_environment, release_tag, run, strict_json, validate_install, verify_filing_note_payload, verify_published_tag,
)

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

    def test_desk_installs_the_portable_filing_reader(self):
        desk = ROOT / "plugins/desk"
        package = desk / FILING_NOTE_EXTENSION
        portable = manifest(package / "package.json")
        payload = {f"{FILING_NOTE_EXTENSION}/{name}": (package / name).read_bytes() for name in portable["boardFiles"]}
        for name in ("plugin.json", "LICENSE-MIT", "LICENSE-APACHE", "NOTICE"):
            payload[name] = (desk / name).read_bytes()
        verify_filing_note_payload(payload, manifest(".workbook/extensions.json"))
        floor = portable["engines"]["workbook"].removeprefix(">=")
        self.assertEqual(floor, "0.5.1")
        skill = (desk / "skills/filing-note/SKILL.md").read_text(encoding="utf-8")
        for contract in (floor, "engines.workbook", "workbook-release.toml", "filing-review-records"):
            self.assertIn(contract, skill)
        for doc in (self.en, self.de):
            self.assertIn("0.4.0", doc)
            self.assertIn(floor, doc)
        index = manifest(".workbook/extensions.json")
        entry, = [entry for entry in index["extensions"] if entry["id"] == "filing-note"]
        sibling = {"id": "test-sibling", "path": "plugins/another/extensions/test-sibling"}
        verify_filing_note_payload(payload, {"extensions": [sibling, entry]})
        for broken in ([entry, entry], [sibling], [entry, {**sibling, "path": "../bad"}]):
            with self.assertRaises(ValueError):
                verify_filing_note_payload(payload, {"extensions": broken})
        # The plugin can update its skills while shipping the same companion release.
        plugin = json.loads(payload["plugin.json"])
        verify_filing_note_payload({**payload, "plugin.json": json.dumps({**plugin, "version": "0.2.1"}).encode()}, index)
        for doc in (self.en, self.de):
            self.assertIn(f"(plugins/desk/{FILING_NOTE_EXTENSION}/README.md)", doc)

    def test_duplicate_json_and_linked_cache_members_are_refused(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            strict_json(b'{"extensions": [], "extensions": []}')
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            cache = home / "desk"
            cache.mkdir()
            ordinary = home / "ordinary"
            ordinary.write_bytes(b"identical")
            try:
                (cache / "file").symlink_to(ordinary)
            except OSError as error:
                self.skipTest(f"symlink unavailable on this runner: {error}")
            with self.assertRaisesRegex(ValueError, "regular files"):
                validate_install(cache, home, {"file": b"identical"})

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


class ReleaseTagTests(unittest.TestCase):
    tag = "v0.1.0"
    ref = "refs/tags/" + tag

    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.repo = Path(scratch.name)
        cls.env = isolated_environment(cls.repo, published=False)
        git = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
        run([*git, "init", "-q"], cls.env, cls.repo)
        run([*git, "commit", "-qm", "Other commit", "--allow-empty"], cls.env, cls.repo)
        cls.other_commit = run([*git, "rev-parse", "HEAD"], cls.env, cls.repo).strip()
        run([*git, "commit", "-qm", "Release commit", "--allow-empty"], cls.env, cls.repo)
        run([*git, "tag", "-a", cls.tag, "-m", "Test release"], cls.env, cls.repo)
        run([*git, "tag", "v0.1.1"], cls.env, cls.repo)
        cls.commit = run([*git, "rev-parse", "HEAD"], cls.env, cls.repo).strip()
        cls.tag_object = run([*git, "rev-parse", cls.ref], cls.env, cls.repo).strip()

    def github_receipt(self, commit=None, verified=True):
        return {"tag": self.tag, "sha": self.tag_object, "object": {"type": "commit", "sha": commit or self.commit},
                "verification": {"verified": verified, "reason": "valid" if verified else "unsigned"}}

    def test_release_workflow_rejects_another_tag_name(self):
        with self.assertRaisesRegex(ValueError, "does not match the committed changelog"):
            release_tag("## v0.1.0\n", "v0.1.1")

    def test_lightweight_tag_fails_before_calling_github(self):
        with patch("verify_install.github_tag") as github:
            with self.assertRaisesRegex(ValueError, "must be a signed annotated tag"):
                verify_published_tag(self.repo, self.env, "refs/tags/v0.1.1", self.commit)
            github.assert_not_called()

    def test_tag_pointing_to_a_different_checkout_fails_before_calling_github(self):
        with patch("verify_install.github_tag") as github:
            with self.assertRaisesRegex(ValueError, "Check out that tag"):
                verify_published_tag(self.repo, self.env, self.ref, self.other_commit)
            github.assert_not_called()

    def test_a_github_receipt_for_a_different_commit_fails(self):
        with patch("verify_install.github_tag", return_value=self.github_receipt(commit=self.other_commit)):
            with self.assertRaisesRegex(ValueError, "does not match the fetched tag"):
                verify_published_tag(self.repo, self.env, self.ref, self.commit)

    def test_an_unsigned_annotated_tag_fails(self):
        with patch("verify_install.github_tag", return_value=self.github_receipt(verified=False)):
            with self.assertRaisesRegex(ValueError, "unsigned"):
                verify_published_tag(self.repo, self.env, self.ref, self.commit)

    def test_an_exact_github_verified_tag_passes(self):
        with patch("verify_install.github_tag", return_value=self.github_receipt()) as github:
            with redirect_stdout(StringIO()) as output:
                verify_published_tag(self.repo, self.env, self.ref, self.commit)
            github.assert_called_once_with(self.tag_object)
            self.assertIn(self.commit, output.getvalue())


if __name__ == "__main__":
    unittest.main()
