"""Verify native installs of a locally tagged candidate or the published GitHub tag."""

import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.error import URLError
from urllib.request import Request, urlopen
import zipfile

ROOT = Path(__file__).resolve().parent
REPOSITORY = "portdive/skills"
PLUGIN = "desk@portdive"
PACKAGE = "plugins/desk"
LICENSE_FILES = ("LICENSE-MIT", "LICENSE-APACHE", "NOTICE")
FILING_NOTE_EXTENSION = "extensions/filing-note"
FILING_NOTE_PACKAGE = f"{PACKAGE}/{FILING_NOTE_EXTENSION}"


def run(argv, env, cwd, *, text=True):
    return subprocess.run(argv, cwd=cwd, env=env, text=text, check=True, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, timeout=120).stdout


def isolated_environment(scratch, published):
    env = os.environ.copy()
    for key in ("GIT_ASKPASS", "GIT_CONFIG_PARAMETERS", "GITHUB_TOKEN", "GH_TOKEN", "OPENAI_API_KEY",
                "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN",
                "CLAUDE_CODE_PLUGIN_SEED_DIR", "NETRC", "CURL_HOME"):
        env.pop(key, None)
    home = str(scratch / "home")
    env.update(HOME=home, USERPROFILE=home, GH_CONFIG_DIR=str(scratch / "gh"),
               GIT_CONFIG_GLOBAL=str(scratch / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_COUNT="0", GIT_ALLOW_PROTOCOL="https" if published else "file",
               GIT_TERMINAL_PROMPT="0", CODEX_HOME=str(scratch / "codex"),
               CLAUDE_CONFIG_DIR=str(scratch / "claude"), CLAUDE_CODE_PLUGIN_PREFER_HTTPS="1",
               CLAUDE_CODE_PLUGIN_CACHE_DIR=str(scratch / "claude" / "plugins"), DISABLE_TELEMETRY="1")
    for folder in ("home", "codex", "claude"):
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


def strict_json(raw):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate JSON member in package")
        return obj
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def tagged_package(repo, env, ref):
    archive = run(["git", "archive", "--format=zip", ref, PACKAGE], env, repo, text=False)
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        packaged = {}
        for member in files.infolist():
            if member.is_dir():
                continue
            if stat.S_ISLNK(member.external_attr >> 16):
                raise ValueError("tagged plugin files must be portable regular files")
            packaged[member.filename.removeprefix(PACKAGE + "/")] = files.read(member)
    for filename in LICENSE_FILES:
        original = run(["git", "show", f"{ref}:{filename}"], env, repo, text=False)
        if packaged.get(filename) != original:
            raise ValueError(f"tagged plugin must include a copy of the repository's {filename}")
    verify_filing_note_payload(packaged, strict_json(run(
        ["git", "show", f"{ref}:.workbook/extensions.json"], env, repo, text=False)),
    )
    return packaged


def verify_filing_note_payload(packaged, index):
    entries = index.get("extensions") if isinstance(index, dict) else None
    if not isinstance(entries, list):
        raise ValueError("the Skills repository requires an extension index")
    paths = {}
    for entry in entries:
        if (not isinstance(entry, dict) or set(entry) != {"id", "path"} or
                not isinstance(entry["id"], str) or not re.fullmatch(r"[a-z][a-z0-9]*(?:[-.][a-z0-9]+)*", entry["id"]) or
                not isinstance(entry["path"], str) or entry["id"] in paths):
            raise ValueError("invalid or duplicate extension index entry")
        path = entry["path"]
        if len(path) >= 241 or any(
                not re.fullmatch(r"[a-zA-Z0-9_.-]+", part) or part.endswith(".") or
                part.lower() in {".git", "node_modules"} or
                re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", part.lower().split(".")[0])
                for part in path.split("/")):
            raise ValueError("invalid extension index path")
        paths[entry["id"]] = path
    if paths.get("filing-note") != FILING_NOTE_PACKAGE:
        raise ValueError("the Skills repository must discover the exact filing-note package by ID")
    prefix = FILING_NOTE_EXTENSION + "/"
    payload = {name.removeprefix(prefix): raw for name, raw in packaged.items() if name.startswith(prefix)}
    metadata = strict_json(payload["package.json"])
    manifest = strict_json(payload["board.json"])
    if set(metadata["boardFiles"]) != set(payload) or len(metadata["boardFiles"]) != len(payload):
        raise ValueError("the desk plugin and filing-note portable inventories differ")
    if manifest["id"] != "filing-note" or metadata["name"] != manifest["id"] or metadata["version"] != manifest["version"]:
        raise ValueError("filing-note package identity or version differs from the Board manifest")
    for role in ("owners", "maintainers"):
        contacts = manifest.get(role)
        if not isinstance(contacts, list) or not contacts or not all(isinstance(row, dict) and row.get("name") for row in contacts):
            raise ValueError(f"the installed filing-note extension has no declared {role}")
    if any(payload.get(name) != packaged.get(name) for name in LICENSE_FILES):
        raise ValueError("the filing-note package must retain desk licensing and attribution")


def validate_install(path, application_home, expected):
    path = Path(path).resolve(strict=True)
    if not path.is_relative_to(application_home.resolve()):
        raise ValueError(f"installed plugin is outside its isolated host directory: {path}")
    actual = {}
    for file in path.rglob("*"):
        if file.is_symlink() or not (file.is_dir() or file.is_file()):
            raise ValueError("installed package members must be regular files or directories")
        if file.is_file():
            actual[file.relative_to(path).as_posix()] = file.read_bytes()
    if actual != expected:
        changed = sorted(name for name in set(actual) | set(expected) if actual.get(name) != expected.get(name))
        raise ValueError(f"installed payload differs from the tagged package in {', '.join(changed)}")
    return path


def github_tag(tag_object):
    url = f"https://api.github.com/repos/{REPOSITORY}/git/tags/{tag_object}"
    request = Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "portdive-skills"})
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except URLError as error:
        raise ValueError(f"GitHub's verification for tag object {tag_object} is unavailable: {error.reason}") from None


def verify_published_tag(repo, env, ref, checkout):
    tag = ref.removeprefix("refs/tags/")
    tag_object = run(["git", "rev-parse", "--verify", ref], env, repo).strip()
    if run(["git", "cat-file", "-t", tag_object], env, repo).strip() != "tag":
        raise ValueError(f"published {tag} must be a signed annotated tag")
    released = run(["git", "rev-parse", "--verify", ref + "^{commit}"], env, repo).strip()
    if released != checkout:
        raise ValueError(f"published {tag} points to {released}. Check out that tag before verifying it.")
    receipt = github_tag(tag_object)
    target = receipt.get("object", {})
    if (receipt.get("tag"), receipt.get("sha"), target.get("type"), target.get("sha")) != (
            tag, tag_object, "commit", checkout):
        raise ValueError(f"GitHub's tag object for {tag} does not match the fetched tag and checked-out commit")
    verification = receipt.get("verification") or {}
    if verification.get("verified") is not True or verification.get("reason") != "valid":
        raise ValueError(f"GitHub has not verified the signature on {tag}: {verification.get('reason', 'unavailable')}")
    print(f"GitHub verified the signature on {tag} ({tag_object}), which points to {released}.")


def verify(scratch, tag, *, published=False, with_consumer=False):
    env = isolated_environment(scratch, published)
    ref = "refs/tags/" + tag
    if published:
        repo = scratch / "published.git"
        remote = "https://github.com/" + REPOSITORY + ".git"
        try:
            run(["git", "clone", "--bare", "--depth", "1", "--branch", tag, remote, str(repo)], env, scratch)
        except subprocess.CalledProcessError:
            raise ValueError(f"Cannot fetch {tag} anonymously. Check that {REPOSITORY} is public and the tag exists.") from None
        checkout = run(["git", "rev-parse", "--verify", "HEAD"], env, ROOT).strip()
        verify_published_tag(repo, env, ref, checkout)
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
    print("Both installed caches include the exact portable filing-note Board extension and its license files.")
    return paths


def linked_skill(path, label):
    match = re.search(r"\[" + re.escape(label) + r"\]\(([^)]+)\)", path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path.name} has no link for {label}")
    return (path.parent / match[1]).resolve(strict=True)


def release_tag(changelog, expected_tag):
    match = re.search(r"^## (v[0-9]+\.[0-9]+\.[0-9]+)$", changelog, re.M)
    if not match:
        raise ValueError("the committed changelog has no release version")
    tag = match[1]
    if expected_tag is not None and tag != expected_tag:
        raise ValueError(f"release tag {expected_tag} does not match the committed changelog version {tag}")
    return tag


def rehearse(scratch, *, published=False, expected_tag=None, book=None, review=None, expected_scope=None):
    env = os.environ.copy()
    changelog = run(["git", "show", "HEAD:CHANGELOG.md"], env, ROOT)
    tag = release_tag(changelog, expected_tag)
    release = scratch / ("published" if published else "candidate")
    release.mkdir()
    verify(release, tag, published=published)
    if published and not book:
        return
    rehearsal = scratch / "with-consumer"
    rehearsal.mkdir()
    resolved = []
    for install in verify(rehearsal, tag, with_consumer=True):
        consumer = install / "skills/note-reader/SKILL.md"
        producer = linked_skill(consumer, "filing-note")
        protocol = linked_skill(consumer, "filing-note handoff")
        if (producer != (install / "skills/filing-note/SKILL.md").resolve() or
                linked_skill(producer, "handoff contract") != protocol or linked_skill(protocol, "filing-note") != producer):
            raise ValueError("the installed caller, producer and handoff links disagree")
        companion = linked_skill(producer, "optional Filing Note Board extension")
        if companion != install / FILING_NOTE_EXTENSION / "README.md":
            raise ValueError("the installed filing-note skill does not link to its packaged Board extension")
        checker = linked_skill(protocol, "scope checker")
        if checker != producer.parent / "scripts/note_scope.py":
            raise ValueError("the installed handoff links to the wrong scope checker")
        if book:
            cli = [sys.executable, "-B", "scripts/research_review.py"]
            reference = json.loads(run([*cli, "note-ref", review], env, book))["reference"]
            note = json.loads(run([*cli, "read-note", reference], env, book))
            if expected_scope is not None:
                scoped_note = json.loads(run([sys.executable, "-B", str(checker), reference, *expected_scope], env, book))
                if scoped_note != note:
                    raise ValueError("the installed scope checker returned a different note")
            resolved.append(note)
            if note["reference"] != reference or note["review_id"] != review or not note["sources"]:
                raise ValueError("the verified note did not return the requested research")
    print("Both installed test consumers resolved the producer and its handoff contract.")
    if book:
        if resolved[0] != resolved[1]:
            raise ValueError("the installed consumers resolved different notes")
        print("Both paths resolved the same settled workbook review in fresh processes.")
        if expected_scope is not None:
            print("Both installed scope checkers matched the independently supplied filing scope.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published", action="store_true", help="verify the published tag at this checkout")
    parser.add_argument("--tag", help="require the published tag to match this name")
    parser.add_argument("--chain", nargs=2, metavar=("SYNTHETIC_WORKBOOK", "REVIEW"),
                        help="also resolve a completed private filing review in a synthetic workbook")
    parser.add_argument("--expect-scope", nargs=argparse.REMAINDER, help="scope checker arguments for the synthetic caller")
    args = parser.parse_args()
    if args.expect_scope is not None and (not args.chain or not args.expect_scope):
        parser.error("--expect-scope requires --chain and the caller's expected scope")
    if args.tag and not args.published:
        parser.error("--tag requires --published")
    with tempfile.TemporaryDirectory() as tmp:
        book, review = args.chain or (None, None)
        try:
            rehearse(Path(tmp).resolve(), published=args.published, expected_tag=args.tag,
                     book=Path(book).resolve() if book else None, review=review, expected_scope=args.expect_scope)
        except ValueError as error:
            parser.exit(1, f"{error}\n")
