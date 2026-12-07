import "./load-env";
import { NodeSDK } from "@opentelemetry/sdk-node";
import { LangfuseSpanProcessor } from "@langfuse/otel";
import express from "express";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { z } from "zod";
import type { ChatRequest } from "../shared/types";
import { runSupportConversation } from "./support-agent";
import { env, isLangfuseConfigured, isLangfuseEnabled } from "./env";
import { DEFAULT_SUPPORT_CONTEXT } from "./support-data";

// ---------------------------------------------------------------------------
// The ONLY difference between "blind" and "observed" mode is this block.
// Same agent, same prompt, same model. Observed mode registers the Langfuse
// span processor, so every observe(...) wrapper in the agent emits a span.
// Blind mode registers nothing, so those wrappers are silent no-ops.
// ---------------------------------------------------------------------------
let langfuseSpanProcessor: LangfuseSpanProcessor | null = null;
let sdk: NodeSDK | null = null;

if (isLangfuseEnabled()) {
  langfuseSpanProcessor = new LangfuseSpanProcessor();
  sdk = new NodeSDK({ spanProcessors: [langfuseSpanProcessor] });
  sdk.start();
}

const requestSchema = z.object({
  sessionId: z.string().min(1),
  userId: z.string().optional(),
  messages: z
    .array(
      z.object({
        id: z.string(),
        role: z.union([z.literal("user"), z.literal("assistant")]),
        content: z.string().min(1),
        timestamp: z.string()
      })
    )
    .min(1)
});

const app = express();
app.use(express.json({ limit: "1mb" }));

app.get("/api/health", (_request, response) => {
  response.json({
    ok: true,
    provider: "openai",
    mode: env.workshopMode,
    tracingConfigured: isLangfuseEnabled()
  });
});

app.get("/api/support-context", (_request, response) => {
  response.json(DEFAULT_SUPPORT_CONTEXT);
});

app.post("/api/chat", async (request, response) => {
  const startedAt = Date.now();
  try {
    const payload = requestSchema.parse(request.body) as ChatRequest;
    const result = await runSupportConversation(payload);
    logTurn(payload, result.answer, Date.now() - startedAt);
    response.json(result);
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown server error";
    console.log(`[app] POST /api/chat 400 ${Date.now() - startedAt}ms  error="${message}"`);
    response.status(400).send(message);
  }
});

// What a typical team has in production before adding observability:
// one log line per request. Keep this terminal visible during Act 1.
function logTurn(payload: ChatRequest, answer: string, elapsedMs: number) {
  const lastUser = [...payload.messages].reverse().find((m) => m.role === "user");
  const question = (lastUser?.content ?? "").slice(0, 60);
  if (env.workshopMode === "blind") {
    console.log(
      `[app] POST /api/chat 200 ${elapsedMs}ms  q="${question}"  answer_chars=${answer.length}`
    );
  } else {
    console.log(
      `[app] POST /api/chat 200 ${elapsedMs}ms  q="${question}"  -> full trace in Langfuse`
    );
  }
}

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const clientDist = path.resolve(currentDir, "../../dist");

app.use(express.static(clientDist));
app.use((_request, response) => {
  response.sendFile(path.join(clientDist, "index.html"));
});

const server = app.listen(env.port, "127.0.0.1", () => {
  const banner =
    env.workshopMode === "blind"
      ? "MODE: BLIND (no Langfuse). You only get the log lines below."
      : isLangfuseConfigured()
        ? `MODE: OBSERVED. Traces go to ${env.langfuseBaseUrl}`
        : "MODE: OBSERVED requested, but LANGFUSE_* keys are missing in .env. Running blind.";
  console.log("\n==============================================================");
  console.log(` Dad IT Support Agent API on http://127.0.0.1:${env.port}`);
  console.log(` ${banner}`);
  console.log("==============================================================\n");
});

async function shutdown() {
  server.close();
  if (langfuseSpanProcessor) await langfuseSpanProcessor.forceFlush();
  if (sdk) await sdk.shutdown();
}

process.on("SIGINT", () => void shutdown());
process.on("SIGTERM", () => void shutdown());
