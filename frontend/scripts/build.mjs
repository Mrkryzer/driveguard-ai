import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendDir = path.resolve(__dirname, "..");
const tmpDir = path.join(frontendDir, ".tmp");
fs.mkdirSync(tmpDir, { recursive: true });

// Keep Workbox Rollup temp bundling inside workspace to avoid OS temp EPERM
process.env.TEMP = tmpDir;
process.env.TMP = tmpDir;
process.env.TMPDIR = tmpDir;

const { build } = await import("vite");
await build({ root: frontendDir });
