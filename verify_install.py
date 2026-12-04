"""Verify native installs of a locally tagged candidate or the published GitHub tag."""

import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
REPOSITORY = "portdive/skills"
PLUGIN = "desk@portdive"
PACKAGE = "plugins/desk"
LICENSE_FILES = ("LICENSE-MIT", "LICENSE-APACHE", "NOTICE")


def run(argv, env, cwd, *, text=True):
    return subprocess.run(argv, cwd=cwd, env=env, text=text, check=True, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, timeout=120).stdout


def isolated_environment(scratch, published):
    env = os.environ.copy()
    for key in ("GIT_ASKPASS", "GIT_CONFIG_PARAMETERS", "GITHUB_TOKEN", "GH_TOKEN", "OPENAI_API_KEY",
                "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        env.pop(key, None)
    env.update(GIT_CONFIG_GLOBAL=str(scratch / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_COUNT="0", GIT_ALLOW_PROTOCOL="https" if published else "file",
               GIT_TERMINAL_PROMPT="0", CODEX_HOME=str(scratch / "codex"),
               CLAUDE_CONFIG_DIR=str(scratch / "claude"), DISABLE_TELEMETRY="1")
    for folder in ("codex", "claude"):
        (scratch / folder).mkdir()
    return env


def commit(repo, env, path, message):
    run(["git", "add", "--", str(path)], env, repo)
    run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
         "commit", "-qm", message], env, repo)


def candidate_mirror(scratch, env, tag, *, with_consumer):
    repo = scratch / "marketplace"
    run(["git", "clone", "--no-local", "--no-tags", str(ROOT), str(repo)], env, scratch)
    if with_consumer:
        path = Path(PACKAGE, "skills/note-reader")
        shutil.copytree(repo / "tests/fixtures/note-reader", repo / path)
        commit(repo, env, path, "Install a test-only sibling")
    run(["git", "tag", tag, "HEAD"], env, repo)
    run(["git", "switch", "-C", "rehearsal-default"], env, repo)
    path = Path(PACKAGE, "skills/filing-note/SKILL.md")
    with (repo / path).open("a", encoding="utf-8") as skill:
        skill.write("\nSynthetic default-branch content outside the release tag.\n")
    commit(repo, env, path, "Give the default branch different skill bytes")
    for prefix in ("https://github.com/", "git@github.com:", "ssh://git@github.com/"):
        for suffix in ("", ".git"):
            url = prefix + REPOSITORY + suffix
            run(["git", "config", "--global", "--add", "url." + repo.as_uri() + ".insteadOf", url], env, scratch)
    return repo


def tagged_package(repo, env, ref):
    archive = run(["git", "archive", "--format=zip", ref, PACKAGE], env, repo, text=False)
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        packaged = {name.removeprefix(PACKAGE + "/"): files.read(name)
                    for name in files.namelist() if not name.endswith("/")}
    for filename in LICENSE_FILES:
        original = run(["git", "show", f"{ref}:{filename}"], env, repo, text=False)
        if packaged.get(filename) != original:
            raise ValueError(f"tagged plugin must include a copy of the repository's {filename}")
    return packaged


def validate_install(path, application_home, expected):
    path = Path(path).resolve(strict=True)
    if not path.is_relative_to(application_home.resolve()):
        raise ValueError(f"installed plugin is outside its isolated host directory: {path}")
    actual = {file.relative_to(path).as_posix(): file.read_bytes() for file in path.rglob("*") if file.is_file()}
    if actual != expected:
        changed = sorted(name for name in set(actual) | set(expected) if actual.get(name) != expected.get(name))
        raise ValueError(f"installed payload differs from the tagged package in {', '.join(changed)}")
    return path


def verify(scratch, tag, *, published=False, with_consumer=False):
    env = isolated_environment(scratch, published)
    ref = "refs/tags/" + tag
    if published:
        repo = scratch / "published.git"
        remote = "https://github.com/" + REPOSITORY + ".git"
        run(["git", "clone", "--bare", "--depth", "1", "--branch", tag, remote, str(repo)], env, scratch)
        released = run(["git", "rev-parse", "--verify", ref + "^{commit}"], env, repo).strip()
        checkout = run(["git", "rev-parse", "--verify", "HEAD"], env, ROOT).strip()
        if released != checkout:
            raise ValueError(f"published {tag} points to {released}. Check out that tag before verifying it.")
    else:
        repo = candidate_mirror(scratch, env, tag, with_consumer=with_consumer)
    expected = tagged_package(repo, env, ref)
    version = json.loads(expected["plugin.json"])["version"]
    codex = shutil.which("codex")
    claude = shutil.which("claude")
    if not codex or not claude:
        raise RuntimeError("The install rehearsal needs the Codex and Claude Code command-line tools.")
    for host in (codex, claude):
        run([host, "plugin", "marketplace", "add", REPOSITORY + "@" + tag], env, scratch)
    installed = json.loads(run([codex, "plugin", "add", PLUGIN, "--json"], env, scratch))
    run([claude, "plugin", "install", PLUGIN], env, scratch)
    items = json.loads(run([claude, "plugin", "list", "--json"], env, scratch))
    claude_plugin, = [item for item in items if item["id"] == PLUGIN and item["enabled"]]
    if (installed["pluginId"], installed["version"], claude_plugin["version"]) != (PLUGIN, version, version):
        raise ValueError("the hosts resolved different plugins or versions")
    paths = (validate_install(installed["installedPath"], scratch / "codex", expected),
             validate_install(claude_plugin["installPath"], scratch / "claude", expected))
    source = "published GitHub tag" if published else "local candidate tag"
    commit_id = run(["git", "rev-parse", ref + "^{commit}"], env, repo).strip()
    print(f"Codex and Claude Code installed {PLUGIN} {version} from {source} {tag} at {commit_id}.")
    return paths


def linked_skill(path, label):
    match = re.search(r"\[" + re.escape(label) + r"\]\(([^)]+)\)", path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path.name} has no link for {label}")
    return (path.parent / match[1]).resolve(strict=True)


def rehearse(scratch, published=False, book=None, review=None):
    env = os.environ.copy()
    changelog = run(["git", "show", "HEAD:CHANGELOG.md"], env, ROOT)
    tag = re.search(r"^## (v[0-9]+\.[0-9]+\.[0-9]+)$", changelog, re.M).group(1)
    release = scratch / ("published" if published else "candidate")
    release.mkdir()
    verify(release, tag, published=published)
    if published and not book:
        return
    rehearsal = scratch / "with-consumer"
    rehearsal.mkdir()
    for install in verify(rehearsal, tag, with_consumer=True):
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
    parser.add_argument("--published", action="store_true", help="verify the published tag at this checkout")
    parser.add_argument("--chain", nargs=2, metavar=("SYNTHETIC_WORKBOOK", "REVIEW"),
                        help="also resolve a completed private filing review in a synthetic workbook")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        book, review = args.chain or (None, None)
        rehearse(Path(tmp).resolve(), args.published, Path(book).resolve() if book else None, review)
