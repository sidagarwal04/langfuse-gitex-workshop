import { config } from "dotenv";
import path from "node:path";
import { fileURLToPath } from "node:url";

const currentDir = path.dirname(fileURLToPath(import.meta.url));

// WORKSHOP_MODE comes from the npm script (demo:blind / demo:observed),
// so keep the shell value even though .env wins for everything else.
const modeFromShell = process.env.WORKSHOP_MODE;

// This module lives in src/server during development and dist/server after build.
// In both cases, ../../.env points at the repository-level workshop config.
config({
  path: path.resolve(currentDir, "../../.env"),
  override: true,
  quiet: true
});

if (modeFromShell) {
  process.env.WORKSHOP_MODE = modeFromShell;
}
