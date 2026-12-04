"""Install the current Git commit through both hosts using an isolated, tagged Git mirror."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(argv, env, cwd):
    return subprocess.run(argv, cwd=cwd, env=env, text=True, check=True, stdout=subprocess.PIPE,
                          timeout=120).stdout


def verify(scratch, source):
    env = os.environ.copy()
    tag = re.search(r"^## (v[0-9]+\.[0-9]+\.[0-9]+)$", (ROOT / "CHANGELOG.md").read_text(), re.M).group(1)
    mirror = scratch / "marketplace.git"
    run(["git", "clone", "--bare", "--no-local", str(source), str(mirror)], env, scratch)
    # The disposable mirror may already carry the real tag when rechecking a released checkout.
    run(["git", "update-ref", "refs/tags/" + tag, "HEAD"], env, mirror)

    env.update(GIT_CONFIG_GLOBAL=str(scratch / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0", CODEX_HOME=str(scratch / "codex"),
               CLAUDE_CONFIG_DIR=str(scratch / "claude"), DISABLE_TELEMETRY="1")
    for folder in ("codex", "claude"):
        (scratch / folder).mkdir()
    for prefix in ("https://github.com/", "git@github.com:", "ssh://git@github.com/"):
        for suffix in ("", ".git"):
            url = prefix + "portdive/skills" + suffix
            run(["git", "config", "--global", "--add", "url." + mirror.as_uri() + ".insteadOf", url], env, scratch)

    plugin = "desk@portdive"
    codex = shutil.which("codex")
    claude = shutil.which("claude")
    if not codex or not claude:
        raise RuntimeError("The install rehearsal needs the Codex and Claude Code command-line tools.")
    for host in (codex, claude):
        run([host, "plugin", "marketplace", "add", "portdive/skills@" + tag], env, scratch)

    installed = json.loads(run([codex, "plugin", "add", plugin, "--json"], env, scratch))
    run([claude, "plugin", "install", plugin], env, scratch)
    items = json.loads(run([claude, "plugin", "list", "--json"], env, scratch))
    claude_plugin, = [item for item in items if item["id"] == plugin and item["enabled"]]
    packaged = source / "plugins/desk"
    version = json.loads((packaged / "plugin.json").read_text())["version"]
    if (installed["pluginId"], installed["version"], claude_plugin["version"]) != (plugin, version, version):
        raise ValueError("the hosts resolved different plugins or versions")
    paths = [Path(installed["installedPath"]), Path(claude_plugin["installPath"])]
    expected = {p.relative_to(packaged): p.read_bytes() for p in (packaged / "skills").rglob("*") if p.is_file()}
    for path in paths:
        actual = {p.relative_to(path): p.read_bytes() for p in (path / "skills").rglob("*") if p.is_file()}
        if actual != expected:
            raise ValueError("installed skills or their resources differ from the checkout")
    print(f"Codex and Claude Code installed {plugin} {version} from the local rehearsal of {tag}.")
    return paths


def linked_skill(path, label):
    match = re.search(r"\[" + re.escape(label) + r"\]\(([^)]+)\)", path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path.name} has no link for {label}")
    return (path.parent / match[1]).resolve(strict=True)


def rehearse(scratch, book=None, review=None):
    release = scratch / "release"
    release.mkdir()
    verify(release, ROOT)
    rehearsal = scratch / "with-consumer"
    rehearsal.mkdir()
    trial = scratch / "test-marketplace"
    env = os.environ.copy()
    run(["git", "clone", "--no-local", str(ROOT), str(trial)], env, scratch)
    relative = Path("plugins/desk/skills/note-reader")
    shutil.copytree(trial / "tests/fixtures/note-reader", trial / relative)
    run(["git", "add", str(relative)], env, trial)
    run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
         "commit", "-qm", "Install a test-only sibling"], env, trial)
    for install in verify(rehearsal, trial):
        consumer = install / "skills/note-reader/SKILL.md"
        producer = linked_skill(consumer, "filing-note")
        protocol = linked_skill(consumer, "filing-note handoff")
        if (producer != (install / "skills/filing-note/SKILL.md").resolve() or
                linked_skill(producer, "handoff contract") != protocol or linked_skill(protocol, "filing-note") != producer):
            raise ValueError("the installed caller, producer and handoff links disagree")
        if book:
            cli = [sys.executable, "-B", "scripts/research_review.py"]
            reference = json.loads(run([*cli, "note-ref", review], env, book))["reference"]
            note = json.loads(run([*cli, "read-note", reference], env, book))
            if note["reference"] != reference or note["review_id"] != review or not note["sources"]:
                raise ValueError("the verified note did not return the requested research")
    print("Both installed test consumers resolved the producer and its handoff contract.")
    if book:
        print("Both paths resolved the same settled workbook review in fresh processes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", nargs=2, metavar=("SYNTHETIC_WORKBOOK", "REVIEW"),
                        help="also resolve a completed private filing review in a synthetic workbook")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        book, review = args.chain or (None, None)
        rehearse(Path(tmp).resolve(), Path(book).resolve() if book else None, review)
