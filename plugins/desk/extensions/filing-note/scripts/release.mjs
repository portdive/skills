import { spawnSync } from "node:child_process";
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
  const metadata = JSON.parse(packageBytes);
  const names = metadata.boardFiles;
  if (
    !Array.isArray(names) || names.length > 128 || !names.every(safePath) ||
    new Set(names.map(name => name.toLowerCase())).size !== names.length ||
    !required.every(name => names.includes(name))
  ) {
    throw new Error("Invalid boardFiles inventory");
  }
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
  const manifest = JSON.parse(files.get("board.json"));
  if (manifest.version !== metadata.version) {
    throw new Error("Package and Board release versions differ");
  }
  checkChangelog(files.get("CHANGELOG.md").toString("utf8"), manifest.version);
  return { manifest, files };
}

function git(cwd, ...args) {
  const result = spawnSync("git", args, { cwd, maxBuffer: limit + 1024 });
  return result.status === 0 ? result.stdout : undefined;
}

function sourceCommit(root, files) {
  const commit = git(root, "rev-parse", "--verify", "HEAD")?.toString().trim();
  const prefix = git(root, "rev-parse", "--show-prefix")?.toString().trimEnd();
  if (!commit || prefix === undefined) {
    return null;
  }
  return [...files].every(([name, bytes]) => git(root, "show", `${commit}:${prefix}${name}`)?.equals(bytes)) ? commit : null;
}

function runCheck(root, args) {
  const result = spawnSync(process.execPath, args, { cwd: root, encoding: "utf8" });
  if (result.status !== 0) {
    throw new Error((result.stdout + result.stderr).trim() || "Package verification could not run");
  }
}

async function main(args) {
  if (args.length > 1 || (args.length === 1 && args[0] !== "--check")) {
    throw new Error("Usage: node scripts/release.mjs [--check]");
  }
  const { manifest, files } = await readRelease(defaultRoot);
  if (args[0] === "--check") {
    console.log("Checked portable files and changelog.");
    return;
  }
  runCheck(defaultRoot, ["scripts/build.mjs", "--check"]);
  runCheck(defaultRoot, ["--test", "tests/package.test.mjs"]);
  const framed = [...files].map(([name, bytes]) => `${name}\0${sha256(bytes)}\n`).join("");
  const record = {
    schema: 1,
    id: manifest.id,
    version: manifest.version,
    api: manifest.api,
    digest: sha256(framed),
    source_commit: sourceCommit(defaultRoot, files),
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
