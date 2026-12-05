#!/usr/bin/env node
// Fails when the built service worker precache does not match the built web app.
// Every built file that matches the workbox globPatterns in apps/web/vite.config.ts
// must be listed in sw.js (except sw.js and the workbox runtime itself), and every
// listed entry must exist on disk. Usage: node .github/scripts/check-sw-precache.mjs [distDir]
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { extname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = resolve(fileURLToPath(new URL("../..", import.meta.url)));
const distDir = resolve(process.argv[2] ?? join(repoRoot, "apps/web/dist"));
const problems = [];

const viteConfig = readFileSync(
  join(repoRoot, "apps/web/vite.config.ts"),
  "utf8",
);
const glob = viteConfig.match(/globPatterns:\s*\[\s*'([^']+)'/)?.[1] ?? "";
const extList = glob.match(/\*\.\{([^}]+)\}/)?.[1];
if (!extList)
  problems.push(
    "could not read workbox globPatterns from apps/web/vite.config.ts",
  );
const exts = new Set((extList ?? "").split(",").map((ext) => `.${ext.trim()}`));

const swPath = join(distDir, "sw.js");
if (!existsSync(swPath)) problems.push(`missing ${swPath}`);
const workboxRuntime = existsSync(distDir)
  ? readdirSync(distDir).filter((name) => /^workbox-.*\.js$/.test(name))
  : [];
if (workboxRuntime.length === 0)
  problems.push("no workbox-*.js runtime next to sw.js");

function listFiles(dir, base = dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = join(dir, entry.name);
    return entry.isDirectory()
      ? listFiles(full, base)
      : [relative(base, full).split(sep).join("/")];
  });
}

if (problems.length === 0) {
  const listed = [
    ...readFileSync(swPath, "utf8").matchAll(/url:"([^"]+)"/g),
  ].map((match) => match[1]);
  const precache = new Set(listed);
  if (precache.size === 0) problems.push("sw.js lists no precache entries");

  for (const url of precache) {
    if (!existsSync(join(distDir, url)))
      problems.push(`precache entry without a built file: ${url}`);
  }

  const isWorkboxRuntime = (file) =>
    file === "sw.js" || /^workbox-[^/]*\.js$/.test(file);
  const expected = listFiles(distDir).filter(
    (file) => exts.has(extname(file)) && !isWorkboxRuntime(file),
  );
  for (const file of expected) {
    if (!precache.has(file))
      problems.push(`built file missing from precache: ${file}`);
  }

  if (problems.length === 0) {
    console.log(
      `Service worker precache OK: ${expected.length} built files covered (${distDir})`,
    );
  }
}

if (problems.length > 0) {
  for (const problem of problems) console.error(`FAIL ${problem}`);
  process.exit(1);
}
