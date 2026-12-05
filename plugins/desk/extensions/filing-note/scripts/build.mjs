import { spawnSync } from "node:child_process";
import { lstat, mkdtemp, readFile, rename, rm, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const require = createRequire(import.meta.url);
const artifact = join(root, "board.json");

function compile(output) {
  const compiler = join(root, "node_modules", "typescript", "lib", "tsc.js");
  const result = spawnSync(process.execPath, [compiler, "--project", "tsconfig.json", "--outDir", output], {
    cwd: root,
    stdio: "inherit",
  });
  if (result.error) {
    throw result.error;
  }
  if (result.status !== 0) {
    throw new Error("TypeScript compilation failed. Install the authoring dependencies with npm ci --ignore-scripts.");
  }
}

async function generate() {
  const output = await mkdtemp(join(tmpdir(), "workbook-board-extension-"));
  try {
    await writeFile(join(output, "package.json"), '{"type":"commonjs"}\n');
    compile(output);
    const { readExtension } = require(join(output, "scripts", "contract.js"));
    return readExtension(require(join(output, "extension.js")).default);
  } finally {
    await rm(output, { recursive: true, force: true });
  }
}

async function checkedInArtifact() {
  try {
    if (!(await lstat(artifact)).isFile()) {
      throw new Error("board.json must be a regular file");
    }
    return await readFile(artifact);
  } catch (error) {
    if (error.code === "ENOENT") {
      return undefined;
    }
    throw error;
  }
}

async function main(args) {
  if (args.length > 1 || (args.length === 1 && args[0] !== "--check")) {
    throw new Error("Usage: node scripts/build.mjs [--check]");
  }
  const checking = args[0] === "--check";
  const manifest = await generate();
  const contents = Buffer.from(JSON.stringify(manifest, null, 2) + "\n");
  const current = await checkedInArtifact();
  if (!current?.equals(contents)) {
    if (checking) {
      throw new Error("Run npm run build and commit the regenerated board.json");
    }
    const staging = await mkdtemp(join(root, ".board-build-"));
    try {
      const completed = join(staging, "board.json");
      await writeFile(completed, contents);
      await rename(completed, artifact);
    } finally {
      await rm(staging, { recursive: true, force: true });
    }
  }
  console.log(`${checking ? "Checked" : "Built"} ${manifest.id} ${manifest.version}.`);
}

main(process.argv.slice(2)).catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
