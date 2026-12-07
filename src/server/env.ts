import "./load-env";

// "blind"    = the app runs exactly the same, but nothing is sent to Langfuse.
// "observed" = tracing + prompt management on (needs Langfuse keys in .env).
export type WorkshopMode = "blind" | "observed";

const rawMode = (process.env.WORKSHOP_MODE ?? "observed").trim().toLowerCase();

export const env = {
  port: Number(process.env.PORT ?? 8787),
  workshopMode: (rawMode === "blind" ? "blind" : "observed") as WorkshopMode,
  openaiApiKey: process.env.OPENAI_API_KEY ?? "",
  openaiModel: process.env.OPENAI_MODEL ?? "gpt-5.5-2026-04-23",
  langfusePublicKey: process.env.LANGFUSE_PUBLIC_KEY ?? "",
  langfuseSecretKey: process.env.LANGFUSE_SECRET_KEY ?? "",
  langfuseBaseUrl: process.env.LANGFUSE_BASE_URL ?? "https://cloud.langfuse.com",
  langfusePromptName: process.env.LANGFUSE_PROMPT_NAME ?? "dad-it-support-agent",
  langfusePromptLabel: process.env.LANGFUSE_PROMPT_LABEL ?? "production",
  workshopPromptVariant: process.env.WORKSHOP_PROMPT_VARIANT ?? "default",
  datasetName: process.env.DATASET_NAME ?? "dad-it-support-workshop",
  experimentConcurrency: Number(process.env.EXPERIMENT_CONCURRENCY ?? 5)
};

export function isLangfuseConfigured() {
  return Boolean(env.langfusePublicKey && env.langfuseSecretKey);
}

export function isLangfuseEnabled() {
  return env.workshopMode === "observed" && isLangfuseConfigured();
}
