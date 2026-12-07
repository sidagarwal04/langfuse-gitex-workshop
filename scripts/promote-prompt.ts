/**
 * Move the "production" label to a given prompt version.
 * Same thing as clicking the label in the Langfuse UI. Used by the presenter
 * setup to roll back after pre-running the v2 experiment.
 *
 * Usage: npm run prompt:promote -- 1
 */
import "../src/server/load-env";
import { LangfuseClient } from "@langfuse/client";
import { env } from "../src/server/env";

async function main() {
  const version = Number(process.argv[2]);
  if (!Number.isInteger(version) || version < 1) {
    throw new Error("Pass the prompt version to promote, e.g. npm run prompt:promote -- 1");
  }
  if (!env.langfusePublicKey || !env.langfuseSecretKey) {
    throw new Error("Langfuse credentials are required to promote a prompt.");
  }

  const langfuse = new LangfuseClient({
    publicKey: env.langfusePublicKey,
    secretKey: env.langfuseSecretKey,
    baseUrl: env.langfuseBaseUrl
  });

  const label = env.langfusePromptLabel || "production";
  await langfuse.prompt.update({
    name: env.langfusePromptName,
    version,
    newLabels: [label]
  });

  console.log(`"${label}" now points to ${env.langfusePromptName} v${version}.`);
}

void main();
