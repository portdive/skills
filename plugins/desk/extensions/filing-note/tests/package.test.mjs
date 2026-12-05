import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { copyFile, mkdir, mkdtemp, readFile, rm, symlink, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { checkChangelog, readRelease, sourceCommit } from "../scripts/release.mjs";

const root = fileURLToPath(new URL("../", import.meta.url));
const fixture = JSON.parse(await readFile(join(root, "fixtures", "filing-review.json"), "utf8"));
const { manifest, files } = await readRelease(root);

test("portable files contain the full authoring, review and install kit", () => {
  for (const required of [
    ".gitattributes", ".github/workflows/package.yml", "CHANGELOG.md", "LICENSE-APACHE", "LICENSE-MIT", "NOTICE", "README.md",
    "board.json", "extension.ts", "fixtures/filing-review.json", "package-lock.json", "package.json",
    "scripts/build.mjs", "scripts/contract.ts", "scripts/release.mjs", "tests/package.test.mjs", "tsconfig.json",
  ]) {
    assert.ok(files.has(required), `Missing ${required}`);
  }
});

test("fixture matches the filing reader’s declarations and both translations", () => {
  assert.equal(manifest.id, fixture.extension);
  assert.deepEqual(fixture.locales, ["en", "de"]);
  assert.deepEqual(manifest.modes, ["simulated", "real"]);
  assert.deepEqual(fixture.expect.sections, ["answer", "evidence"]);
  const metadata = JSON.parse(files.get("package.json"));
  const lock = JSON.parse(files.get("package-lock.json"));
  assert.equal(metadata.engines.workbook, ">=0.5.1");
  assert.deepEqual(lock.packages[""].engines, metadata.engines);
  assert.equal(lock.version, manifest.version);
  assert.equal(metadata.license, "MIT OR Apache-2.0");
  assert.equal(manifest.license, metadata.license);
  const visibleSeats = manifest.presentation.seats ?? Object.keys(manifest.presentation.packets);
  for (const [seat, field] of Object.entries({
    analyst: "claim", challenger: "objections", "analyst-reply": "responses", risk: "assessment", pm: "ruling",
  })) {
    assert.ok(visibleSeats.includes(seat), seat);
    assert.ok(manifest.presentation.packets[seat]?.some(row => row.key === field), seat);
  }
  assert.equal(manifest.id, JSON.parse(files.get("package.json")).name);
  assert.equal(manifest.version, JSON.parse(files.get("package-lock.json")).packages[""].version);
  assert.equal(manifest.api, 1);
  assert.deepEqual(manifest.owners, [
    { name: "@holgo99", contact: "https://github.com/holgo99" },
  ]);
  assert.deepEqual(manifest.maintainers, [
    { name: "@holgo99", contact: "https://github.com/holgo99" },
  ]);
  assert.equal(manifest.author, "portdive");
  assert.equal(manifest.slot, "filing-reviews");
  assert.deepEqual(manifest.modes, fixture.modes);
  assert.deepEqual(manifest.requires, ["filing-review-records"]);
  assert.deepEqual(manifest.fields, []);
  assert.deepEqual(manifest.actions, []);
  assert.deepEqual(manifest.presentation.sections.map(section => section.key), fixture.expect.sections);
  for (const localized of [manifest.title, manifest.description, ...manifest.features,
    ...manifest.presentation.sections.map(section => section.label), ...Object.values(manifest.presentation.labels),
    ...Object.values(manifest.presentation.packets).flatMap(rows => rows.map(row => row.label))]) {
    assert.ok(fixture.locales.every(locale => localized[locale]?.trim()));
  }
  for (const state of ["open", "adjudicated", "reopened", "missingExtension"]) {
    assert.ok(fixture.expect[state].trim());
  }
  assert.equal(fixture.expect.writesRecords, false);
});

test("changelog requires the current version and actual notes", () => {
  assert.throws(() => checkChangelog("## 0.1.0\n\nEarlier notes.", manifest.version), /matching the package/u);
  assert.throws(() => checkChangelog(`## ${manifest.version}\n\n<!-- Empty -->\n`, manifest.version), /requires release notes/u);
});

function build(cwd, status, pattern, ...args) {
  const result = spawnSync(process.execPath, ["scripts/build.mjs", ...args], { cwd, encoding: "utf8" });
  assert.equal(result.status, status, result.stdout + result.stderr);
  assert.match(result.stdout + result.stderr, pattern);
}

test("portable rebuilds match bytes and reject invalid filing presentation", async t => {
  const copy = await mkdtemp(join(tmpdir(), "filing-note-package-"));
  t.after(() => rm(copy, { recursive: true, force: true }));
  for (const name of files.keys()) {
    const destination = join(copy, name);
    await mkdir(dirname(destination), { recursive: true });
    await copyFile(join(root, name), destination);
  }
  await symlink(join(root, "node_modules"), join(copy, "node_modules"), "junction");
  const artifact = join(copy, "board.json");
  await rm(artifact);
  build(copy, 0, /Built filing-note/u);
  assert.deepEqual(await readFile(artifact), files.get("board.json"));
  await writeFile(artifact, Buffer.concat([files.get("board.json"), Buffer.from("\n")]));
  build(copy, 1, /regenerated board.json/u, "--check");

  const source = definition => writeFile(
    join(copy, "extension.ts"),
    `import type { BoardExtension } from "./scripts/contract";\nexport default ${JSON.stringify(definition)} as const satisfies BoardExtension;\n`,
  );
  const revised = structuredClone(manifest);
  revised.title = { en: "A fictional filing decision" };
  revised.owners = [{ name: "Fictional package owner" }];
  revised.maintainers = [{ name: "Fictional package maintainer", contact: "Filing tools desk" }];
  revised.presentation.seats = ["analyst-reply", "pm"];
  await source(revised);
  build(copy, 0, /Built filing-note/u);
  const revisedArtifact = JSON.parse(await readFile(artifact, "utf8"));
  assert.deepEqual(revisedArtifact, revised);

  await source({ ...revised, owners: [] });
  build(copy, 1, /TypeScript compilation failed/u);
  await source({ ...revised, maintainers: [{ name: "Repeated" }, { name: " Repeated " }] });
  build(copy, 1, /requires unique names/u);
  await source({ ...revised, owners: Array.from({ length: 17 }, (_, index) => ({ name: `Owner ${index}` })) });
  build(copy, 1, /requires 1–16 contacts/u);
  await source({ ...revised, owners: [{ name: "Owner", contact: "Two\nlines" }] });
  build(copy, 1, /requires 1–500 printable characters/u);

  revised.presentation.sections.reverse();
  await source(revised);
  build(copy, 1, /must begin with the filing answer/u);
  revised.presentation.sections.reverse();
  revised.presentation.packets.risk.push({ key: "reason", label: { en: "Wrong seat" } });
  await source(revised);
  build(copy, 1, /TypeScript compilation failed/u);
  revised.presentation.packets.risk.pop();
  revised.presentation.labels["unknown-key"] = { en: "Unknown" };
  await source(revised);
  build(copy, 1, /TypeScript compilation failed/u);
  assert.deepEqual(JSON.parse(await readFile(artifact, "utf8")), revisedArtifact);
});

test("portable evidence rejects host-incompatible names, JSON and changelog bytes", async t => {
  const copy = await mkdtemp(join(tmpdir(), "filing-note-inventory-"));
  t.after(() => rm(copy, { recursive: true, force: true }));
  for (const [name, bytes] of files) {
    await mkdir(dirname(join(copy, name)), { recursive: true });
    await writeFile(join(copy, name), bytes);
  }
  const metadata = JSON.parse(files.get("package.json"));
  for (const extra of ["Scripts/extra.txt", "scripts", "aUX.txt", "../extras", "README.MD"]) {
    await writeFile(join(copy, "package.json"), JSON.stringify({
      ...metadata, boardFiles: [...metadata.boardFiles, extra],
    }));
    await assert.rejects(readRelease(copy), /inventory|Conflicting portable/u);
  }
  await writeFile(join(copy, "package.json"), files.get("package.json"));
  for (const name of ["package.json", "board.json"]) {
    await writeFile(join(copy, name), files.get(name).toString().replace("{", '{"version":"9.9.9",'));
    await assert.rejects(readRelease(copy), /Duplicate JSON member/u);
    await writeFile(join(copy, name), files.get(name));
  }
  await writeFile(join(copy, "CHANGELOG.md"), Buffer.concat([files.get("CHANGELOG.md"), Buffer.from([255])]));
  await assert.rejects(readRelease(copy), /encoded data/u);
});

test("evidence attributes only regular files in the exact Git tree", async t => {
  const checkout = await mkdtemp(join(tmpdir(), "filing-note-provenance-"));
  t.after(() => rm(checkout, { recursive: true, force: true }));
  const folder = join(checkout, "plugins", "reader");
  await mkdir(folder, { recursive: true });
  const bytes = Buffer.from("fictional revision");
  const inventory = new Map([["record", bytes]]);
  const git = (...args) => {
    const result = spawnSync("git", args, { cwd: checkout, encoding: "utf8" });
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  };
  await writeFile(join(folder, "record"), bytes);
  // A package copied from a plugin cache has no independent commit witness.
  assert.equal(sourceCommit(folder, inventory), null);
  git("init", "-q");
  git("add", ".");
  git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
      "-c", "commit.gpgSign=false", "commit", "-qm", "Synthetic package");
  assert.equal(sourceCommit(folder, inventory), git("rev-parse", "HEAD"));
  assert.equal(sourceCommit(folder, new Map([["record", Buffer.from("changed")]])), null);
});
