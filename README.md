# Flying Blind vs Seeing Everything: Debug, Version and Evaluate an AI Agent with Langfuse

A 60-minute, demo-led workshop. One AI agent, run twice: first with no observability, then with Langfuse. Same code, same prompt, same model. The only thing that changes is what you can see and what you can do about it.

**Level:** Intermediate · **Duration:** 60 minutes · **Format:** Presenter-led demo, attendees follow along on the screen (no laptop required)

**Stack:** TypeScript, Node.js 22, Express, React, OpenAI, Langfuse Cloud (tracing, prompt management, datasets, experiments)

Built on the official [Langfuse workshop](https://langfuse.com/workshop) ([langfuse/langfuse-workshop](https://github.com/langfuse/langfuse-workshop), MIT). This version trims the 9-module self-paced course into one hour and reframes it as a before/after story.

![The AI engineering loop](docs/images/AI-engineering-loop.png)

---

## What you will see

| Minute | Section | The point |
| --- | --- | --- |
| 0 to 5 | 1. The agent and the problem | Meet Specs, a tool-calling support agent |
| (pre-done) | 2. Setup | Presenter runs this the day before |
| 5 to 15 | 3. Act 1: Flying blind | 4 questions you cannot answer from logs |
| 15 to 27 | 4. Act 2: Turn on tracing | About 20 lines of code, every step visible |
| 27 to 35 | 5. Act 3: Monitor real traffic | Cost, latency and bad answers across 60+ traces |
| 35 to 43 | 6. Act 4: Change the prompt without a deploy | Promote v2, roll back, zero redeploys |
| 43 to 55 | 7. Act 5: Prove the change worked | Dataset of 25 cases, baseline vs v2 scores |
| 55 to 60 | 8. Scorecard and Q&A | Apply the loop to your own app |

---

## 1. The agent and the problem

The sample app is the **Dad IT Support Agent**. Dad opens a chat to get iPhone help. The agent, **Specs**, answers with step-by-step instructions.

![The sample app](docs/images/sample_app.png)

Under the hood it is a normal OpenAI tool-calling loop:

- **1 system prompt** that tells Specs who it is talking to
- **2 local tools:** `get_support_context` (which iPhone and apps Dad has) and `search_help_library` (step-by-step guides)
- **Up to 6 model calls per turn**, looping until the model stops asking for tools

![How Specs handles a ticket](docs/images/specs_illustration.png)

Every real AI product looks like this. A prompt, a model, some tools, a loop. One user message can turn into 3 or 4 LLM calls and several tool calls. When the answer is wrong, the question is always: **which of those steps went wrong?**

The repo runs the same agent in two modes:

```bash
npm run demo:blind      # no Langfuse. One log line per request.
npm run demo:observed   # Langfuse tracing + prompt management on.
```

The switch lives in one block in `src/server/index.ts`. Nothing else in the agent changes.

---

## 2. Setup

> **Presenter note:** this section is done the day before the session. Attendees can skip it and follow on screen. It is here so anyone can reproduce the demo afterwards. Full checklist with timings: [PRESENTER_SETUP.md](PRESENTER_SETUP.md).

### Prerequisites

- Node.js `^20.19.0` or `>=22.12.0` (`node -v`)
- An OpenAI API key
- A free [Langfuse Cloud](https://cloud.langfuse.com) account with a new, empty project. Use Cloud, not self-hosted, so the UI matches.

### Install

```bash
git clone https://github.com/sidagarwal04/langfuse-gitex-workshop.git
cd langfuse-gitex-workshop
npm ci
cp .env.example .env
```

Fill in `.env`:

```bash
OPENAI_API_KEY=sk-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com   # or https://us.cloud.langfuse.com
```

### Seed Langfuse (run each once)

```bash
npm run prompt:publish                      # prompt v1, label "production"
npm run langfuse:seed:otel                  # 60+ realistic traces with scores, for dashboards
npm run dataset:seed                        # 25-item eval dataset
npm run dataset:run -- --name v1-baseline   # baseline experiment on v1
npm run prompt:publish:v2                   # prompt v2 with rules, label "staging"
```

`langfuse:seed:otel` is not idempotent. Running it twice doubles the traffic.

### Smoke test

```bash
npm run demo:observed
```

Open [http://127.0.0.1:3333](http://127.0.0.1:3333), click a suggestion chip, and confirm a trace named `dad-it-support-chat-turn` appears in Langfuse under **Tracing**.

---

## 3. Act 1: Flying blind

Start the app with no observability:

```bash
npm run demo:blind
```

The server banner confirms it:

```
 MODE: BLIND (no Langfuse). You only get the log lines below.
```

Keep the terminal next to the browser. Ask Specs 3 things:

1. **A normal question:** click the chip *"How do I turn Bluetooth on on my iPhone?"*
2. **A vague question:** type `My phone is not working.`
3. **An out-of-scope question:** type `How do I make a chocolate cake?`

Specs answers all 3. The vague one gets generic steps instead of a clarifying question. The cake one gets a recipe from an iPhone support agent.

Now look at everything the team has in production:

```
[app] POST /api/chat 200 6214ms  q="How do I turn Bluetooth on on my iPhone?"  answer_chars=412
[app] POST /api/chat 200 7840ms  q="My phone is not working."  answer_chars=1088
[app] POST /api/chat 200 5102ms  q="How do I make a chocolate cake?"  answer_chars=903
```

Try to answer these from that log:

| Question | What the log tells you |
| --- | --- |
| Why did the cake question get a recipe? Did it call a tool? | Nothing |
| Why did the vague question take 7.8 seconds? | Only the total |
| How much did those 3 answers cost? | Nothing |
| Which prompt produced this answer, and did yesterday's edit cause it? | Nothing |

And if you want to fix it, the only path is: edit `SYSTEM_PROMPT` in `src/server/support-agent.ts`, redeploy, ask the same questions by hand, and hope you did not break Bluetooth while fixing cake.

**That is flying blind:** you know something is wrong, you cannot see why, and you cannot prove a fix.

---

## 4. Act 2: Turn on tracing

Stop the server (`Ctrl+C`) and restart it in observed mode:

```bash
npm run demo:observed
```

```
 MODE: OBSERVED. Traces go to https://cloud.langfuse.com
```

### The code that makes the difference

About 20 lines across 3 files. **Register the exporter once** (`src/server/index.ts`):

```ts
import { NodeSDK } from "@opentelemetry/sdk-node";
import { LangfuseSpanProcessor } from "@langfuse/otel";

const langfuseSpanProcessor = new LangfuseSpanProcessor();
const sdk = new NodeSDK({ spanProcessors: [langfuseSpanProcessor] });
sdk.start();
```

**Wrap the OpenAI client** so every model call becomes a generation with tokens, cost and latency (`src/server/support-agent.ts`):

```ts
import { observeOpenAI } from "@langfuse/openai";

const openai = observeOpenAI(new OpenAI({ apiKey: env.openaiApiKey }), { langfusePrompt });
```

**Mark the agent root and group turns** into users and sessions:

```ts
import { observe, propagateAttributes } from "@langfuse/tracing";

return propagateAttributes(
  { userId, sessionId: request.sessionId, traceName: "dad-it-support-chat-turn", tags: [...] },
  async () => { /* the same agent loop as before */ }
);

export const runSupportConversation = observe(runSupportConversationInner, {
  name: "dad-it-support-chat-turn",
  asType: "agent"
});
```

**Wrap each tool** (`src/server/tools.ts`):

```ts
const searchHelpLibraryTool = observe(async (input) => { /* unchanged */ }, {
  name: "search_help_library",
  asType: "tool"
});
```

The agent loop itself does not change. In blind mode these wrappers are silent no-ops, which is why the same code runs both ways.

### Ask the same 3 questions again

Then open **Langfuse → Tracing** and click the cake trace. You now see:

- **The trace tree:** agent root → generation → `get_support_context` tool → generation → `search_help_library` tool → final generation
- **Every input and output**, including the exact system prompt sent and what each tool returned
- **Tokens, cost and latency per step**, so the 7.8 seconds splits into each model call
- **The prompt version** (`dad-it-support-agent` v1) linked to every generation
- **Sessions:** open **Sessions** to replay a multi-turn conversation as Dad saw it

Back to the 4 questions from Act 1. Each one is now a click away. The cake answer happened because the prompt never tells Specs what is out of scope, and you can read the exact prompt it received.

---

## 5. Act 3: Monitor real traffic

One trace answers "what happened here". Production needs "what is happening everywhere". The setup seeded 60+ realistic chat turns, including out-of-scope asks, ALL-CAPS frustration and follow-ups.

Walk through:

1. **Dashboards:** cost, token usage and latency over time, by model and by trace name.
2. **Tracing with filters:** filter on tags, users, latency above 5 seconds, or scores. Sort by cost to find your most expensive conversations.
3. **Scores on traces:** open a seeded trace with a low score and read why it failed.
4. **Error analysis:** group the bad traces. They fall into a few repeatable buckets: answering out-of-scope requests, answering vague requests without asking, long unstructured replies, speaking as a family member.

That list of buckets is the input to the fix in the next act. You found it from data, not from one angry user.

---

## 6. Act 4: Change the prompt without a deploy

Open **Langfuse → Prompts → `dad-it-support-agent`**. There are 2 versions:

- **v1** with label `production`: the original prompt, the one running right now
- **v2** with label `staging`: the same prompt plus a Rules section written from the error analysis

```text
Rules:
- Keep the reply to a short numbered list.
- If he asks for something other than IT help, say so briefly, point him back to his phone, and ask one short redirect question. Do not answer that request.
- If you can't tell what he needs, ask one short clarifying question before giving any steps.
- Use clear instructions on what to tap
- You are the support agent. Do not speak as someone in his family.
```

Use the version diff to show exactly what changed.

### Promote v2

Add the `production` label to **v2**. The app fetches the prompt by label with a 5-second cache, so there is nothing to restart.

Wait 5 seconds, then in the app ask `How do I make a chocolate cake?` again. Specs now declines and steers Dad back to his phone. Ask `My phone is not working.` Specs now asks what is wrong first.

Open the new trace. The generation now links to **v2**.

### Roll back

Move `production` back to **v1**. Ask the cake question again and the recipe returns. Rollback took 1 click, not a revert PR.

**Blind vs observed:** a prompt edit used to be a code change plus a deploy. Now it is a versioned, labelled, linked-to-traces change that anyone on the team can ship or undo.

Leave `production` on **v2** for the next act.

---

## 7. Act 5: Prove the change worked

v2 fixed the 2 questions we tried by hand. Did it break anything else? Eyeballing 2 answers does not generalize.

### The dataset

Open **Langfuse → Datasets → `dad-it-support-workshop`**. 25 items, each with:

- an **input** (Dad's message)
- an **ideal answer**
- an **expected behavior:** `reply`, `ask_follow_up` or `defer_question`

### The evaluators

`scripts/run-dataset.ts` runs the real agent on every item and scores each answer twice:

- **`behavior_match`:** a decision model classifies what Specs did (replied, asked, deferred) and the score is 1 if it matches the expected behavior, else 0
- **`correctness`:** an LLM-as-a-judge checks the answer keeps every material fact in the ideal answer, so a prompt that fixes deferring but drops real help shows up as a regression

### Run the experiment on v2

```bash
npm run dataset:run -- --name v2-rules
```

With `EXPERIMENT_CONCURRENCY=5` this takes a couple of minutes for 25 items. The terminal prints a summary table when it finishes.

### Compare

**Datasets → `dad-it-support-workshop` → Experiments.** You see `v1-baseline` (from setup) and `v2-rules` side by side with average `behavior_match` and `correctness`. Open the compare view and check:

- which items improved (out-of-scope and vague requests should flip to 1)
- which items regressed (if any, read them before shipping)
- whether cost or latency per item moved

Now you have evidence, item by item, linked to prompt version and traces. That is the decision to ship v2.

---

## 8. Scorecard and Q&A

| | Flying blind | With Langfuse |
| --- | --- | --- |
| Why was this answer wrong? | Guess from one log line | Read the trace tree, step by step |
| Where did the 7.8 seconds go? | Total only | Latency per model call and tool |
| What did it cost? | Wait for the monthly bill | Cost per step, per user, per session |
| Which prompt produced it? | Check git history and hope | Version linked to every generation |
| How do I fix the prompt? | Edit code, redeploy | New version, move a label |
| How do I undo it? | Revert PR, redeploy | Move the label back |
| Did the fix break anything? | Try a few questions by hand | 25-case experiment, scored, compared |

### Apply it to your app this week

1. Add the span processor and wrap your LLM client. That alone gives you traces, cost and latency.
2. Wrap your tools and agent entry point with `observe`, and set `userId` and `sessionId`.
3. Move your system prompt into Langfuse and fetch it by label.
4. Turn 20 real failures from your traces into a dataset.
5. Before every prompt or model change, run the dataset and compare.

### Go deeper

- Full self-paced workshop: [langfuse.com/workshop](https://langfuse.com/workshop)
- Docs: [Observability](https://langfuse.com/docs/observability/overview), [Prompt management](https://langfuse.com/docs/prompt-and-skill-management/overview), [Evaluation](https://langfuse.com/docs/evaluation/overview)
- Concepts: [Langfuse Academy](https://langfuse.com/academy)

---

## Repo layout

- `src/server/index.ts`: Express API and the blind/observed switch
- `src/server/support-agent.ts`: the agent loop, prompt fetch, tracing wrappers
- `src/server/tools.ts`: the 2 tools, wrapped with `observe`
- `src/client/`: the React chat UI
- `scripts/`: prompt publish and promote, dataset seed and run, trace seeding
- `data/`: the 25-item dataset and the seeded traffic
- `PRESENTER_SETUP.md`: day-before checklist and backup plan
- `PRESENTER_NOTES.md`: minute-by-minute run sheet

## License

MIT. The sample app, data and seed scripts come from [langfuse/langfuse-workshop](https://github.com/langfuse/langfuse-workshop) (MIT). See [LICENSE](LICENSE).
