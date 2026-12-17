import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const mobileRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const repositoryRoot = resolve(mobileRoot, "..");
const backendPython = resolve(repositoryRoot, "backend/.venv/bin/python");
const python = process.env.PYTHON ?? (existsSync(backendPython) ? backendPython : "python3");
const schemaScript = resolve(repositoryRoot, "backend/scripts/export_openapi.py");
const generatedPath = resolve(mobileRoot, "src/api/schema.d.ts");
const checkOnly = process.argv.includes("--check");

const result = spawnSync(python, [schemaScript], {
  cwd: resolve(repositoryRoot, "backend"),
  encoding: "utf8",
  maxBuffer: 256 * 1024 * 1024,
  env: {
    ...process.env,
    PYTHONPATH: [resolve(repositoryRoot, "backend"), process.env.PYTHONPATH]
      .filter(Boolean)
      .join(":"),
  },
});

if (result.error) throw result.error;
if (result.status !== 0) {
  process.stderr.write(result.stderr);
  process.exit(result.status ?? 1);
}

const schema = JSON.parse(result.stdout);
const generated = astToString(await openapiTS(schema));

if (checkOnly) {
  const current = await readFile(generatedPath, "utf8").catch(() => "");
  if (current !== generated) {
    console.error("OpenAPI types are stale. Run `npm run gen:api`.");
    process.exitCode = 1;
  }
} else {
  await mkdir(dirname(generatedPath), { recursive: true });
  await writeFile(generatedPath, generated);
}
