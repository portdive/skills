import { spawnSync } from "node:child_process";
import { visit } from "jsonc-parser";
import { createHash } from "node:crypto";
import { lstat, readFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const defaultRoot = fileURLToPath(new URL("../", import.meta.url));
const required = ["package.json", "board.json", "extension.ts", "CHANGELOG.md", "README.md"];
const reserved = /^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])$/u;
const limit = 2 * 1024 * 1024;

function sha256(data) {
  return createHash("sha256").update(data).digest("hex");
}

function safePath(name) {
  return typeof name === "string" && name.length < 241 && name.split("/").every(part => {
    const lower = part.toLowerCase();
    return Boolean(part) && !/[^a-zA-Z0-9_.-]/u.test(part) && !part.endsWith(".") &&
      ![".", "..", ".git", "node_modules"].includes(lower) &&
      !reserved.test(lower.split(".")[0]);
  });
}

// The workbook reads strict UTF-8 JSON and rejects duplicate object members.
const utf8 = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });

function decodeJson(bytes) {
  const text = utf8.decode(bytes);
  const value = JSON.parse(text);
  const objects = [];
  visit(text, {
    onObjectBegin() { objects.push(new Set()); },
    onObjectProperty(name) {
      const current = objects.at(-1);
      if (current.has(name)) throw new Error(`Duplicate JSON member: ${name}`);
      current.add(name);
    },
    onObjectEnd() { objects.pop(); },
  });
  return value;
}

function checkPortablePrefixes(names) {
  const files = new Set(names);
  const spellings = new Map();
  for (const name of names) {
    let path = "";
    for (const part of name.split("/")) {
      path = path ? path + "/" + part : part;
      const key = path.toLowerCase();
      if ((spellings.has(key) && spellings.get(key) !== path) || (path !== name && files.has(path))) {
        throw new Error(`Conflicting portable package paths at ${path}`);
      }
      spellings.set(key, path);
    }
  }
}

async function regularFile(root, name) {
  let path = root;
  for (const part of name.split("/")) {
    path = join(path, part);
    if ((await lstat(path)).isSymbolicLink()) {
      throw new Error(`${name} must be a regular package file`);
    }
  }
  const info = await lstat(path);
  if (!info.isFile() || info.size > limit) {
    throw new Error(`${name} must be a regular package file no larger than 2 MiB`);
  }
  return readFile(path);
}

export function checkChangelog(text, version) {
  const headings = [...text.matchAll(/^## (\S+)[ \t]*\r?$/gm)];
  if (headings[0]?.[1] !== version || new Set(headings.map(match => match[1])).size !== headings.length) {
    throw new Error("CHANGELOG.md must open with a unique ## <version> matching the package");
  }
  const notes = text.slice(headings[0].index + headings[0][0].length, headings[1]?.index);
  if (!/[\p{L}\p{N}]/u.test(notes.replace(/<!--[\s\S]*?-->/gu, ""))) {
    throw new Error("The current CHANGELOG.md version requires release notes");
  }
}

export async function readRelease(root) {
  const packageBytes = await regularFile(root, "package.json");
  const metadata = decodeJson(packageBytes);
  const names = metadata.boardFiles;
  if (
    !Array.isArray(names) || names.length > 128 || !names.every(safePath) ||
    new Set(names.map(name => name.toLowerCase())).size !== names.length ||
    !required.every(name => names.includes(name))
  ) {
    throw new Error("Invalid boardFiles inventory");
  }
  checkPortablePrefixes(names);
  const files = new Map();
  let total = 0;
  for (const name of [...names].sort()) {
    const contents = name === "package.json" ? packageBytes : await regularFile(root, name);
    total += contents.byteLength;
    if (total > 8 * limit) {
      throw new Error("Portable files must total no more than 16 MiB");
    }
    files.set(name, contents);
  }
  const manifest = decodeJson(files.get("board.json"));
  if (manifest.version !== metadata.version) {
    throw new Error("Package and Board release versions differ");
  }
  checkChangelog(utf8.decode(files.get("CHANGELOG.md")), manifest.version);
  return { manifest, files };
}

function git(cwd, ...args) {
  const result = spawnSync("git", args, { cwd, maxBuffer: limit + 1024 });
  return result.status === 0 ? result.stdout : undefined;
}

export function sourceCommit(root, files) {
  const commit = git(root, "rev-parse", "--verify", "HEAD")?.toString().trim();
  const prefix = git(root, "rev-parse", "--show-prefix")?.toString().trimEnd();
  if (!commit || prefix === undefined) {
    return null;
  }
  const entries = git(root, "ls-tree", "-r", "-z", commit, "--", ".");
  if (!entries) return null;
  const regular = new Set(entries.toString().split("\0").flatMap(entry => {
    const row = /^100(?:644|755) blob [a-f0-9]+\t(.+)$/u.exec(entry);
    return row ? [row[1]] : [];
  }));
  return [...files].every(([name, bytes]) =>
    regular.has(name) && git(root, "show", `${commit}:${prefix}${name}`)?.equals(bytes)) ? commit : null;
}

function runCheck(root, args) {
  const result = spawnSync(process.execPath, args, { cwd: root, encoding: "utf8" });
  if (result.status !== 0) {
    throw new Error((result.stdout + result.stderr).trim() || "Package verification could not run");
  }
}

async function main(args) {
  const expectedCommit = args[0] === "--expect-commit" && args.length === 2 ? args[1] : undefined;
  if (!(args.length === 0 || (args.length === 1 && args[0] === "--check") || /^[a-f0-9]{40}$/.test(expectedCommit ?? ""))) {
    throw new Error("Usage: node scripts/release.mjs [--check | --expect-commit SHA]");
  }
  const { manifest, files } = await readRelease(defaultRoot);
  if (args[0] === "--check") {
    console.log("Checked portable files and changelog.");
    return;
  }
  runCheck(defaultRoot, ["scripts/build.mjs", "--check"]);
  runCheck(defaultRoot, ["--test", "tests/package.test.mjs"]);
  const framed = [...files].map(([name, bytes]) => `${name}\0${sha256(bytes)}\n`).join("");
  const checked = await readRelease(defaultRoot);
  if (checked.files.size !== files.size || [...files].some(([name, bytes]) => !checked.files.get(name)?.equals(bytes))) {
    throw new Error("Portable files changed during verification");
  }
  const commit = sourceCommit(defaultRoot, files);
  if (expectedCommit && commit !== expectedCommit) throw new Error("Portable files differ from the expected Git commit");
  const record = {
    schema: 1,
    id: manifest.id,
    version: manifest.version,
    api: manifest.api,
    digest: sha256(framed),
    source_commit: commit,
    board_sha256: sha256(files.get("board.json")),
    checks: [
      "strict-types", "generated-artifact", "package-inventory", "changelog", "fictional-fixture", "portable-rebuild",
    ],
  };
  console.log(JSON.stringify(record, null, 2));
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
