# Presenter run sheet (60 minutes)

One line to repeat all session: **same code, same prompt, same model. The only thing that changes is what you can see.**

## 0:00 to 0:05 · The agent and the problem

- Quick poll: who has shipped an LLM feature? Who has been asked "why did the bot say that?" and could not answer?
- Show the app. Specs = 1 prompt, 2 tools, a loop of up to 6 model calls.
- Show the AI engineering loop image: trace, monitor, version, evaluate, repeat. Today we walk it once.

## 0:05 to 0:15 · Act 1: Flying blind

- Terminal: `npm run demo:blind`. Point at the `MODE: BLIND` banner.
- Ask: Bluetooth chip, `My phone is not working.`, `How do I make a chocolate cake?`
- Let the cake recipe land. Get the laugh.
- Point at the 3 log lines. Ask the room the 4 questions from the README table. Wait for silence.
- Close: "To fix it I edit code, redeploy, and test by hand. That is flying blind."

## 0:15 to 0:27 · Act 2: Turn on tracing

- `Ctrl+C`, `npm run demo:observed`. Banner now says `OBSERVED`.
- Editor: show the switch block in `index.ts`, then `observeOpenAI`, `propagateAttributes`, `observe` in `support-agent.ts` and `tools.ts`. Keep it under 3 minutes.
- Ask the same 3 questions.
- Langfuse Tracing: open the cake trace. Expand the tree. Click a generation: system prompt, tokens, cost. Click a tool span: input and output.
- Point at the prompt version link (v1).
- Sessions: replay one conversation.
- Revisit the 4 questions. Each is now one click.

## 0:27 to 0:35 · Act 3: Monitor real traffic

- Dashboards: cost and latency over time.
- Tracing filters: latency > 5s, sort by cost, filter by score.
- Open a low-scored seeded trace, read the reason.
- Name the failure buckets: out of scope, vague requests, long replies, family voice. "This list writes our next prompt."

## 0:35 to 0:43 · Act 4: Change the prompt without a deploy

- Prompts → `dad-it-support-agent`: v1 production, v2 staging. Show the diff.
- Add `production` to v2. Count 5 seconds out loud.
- App: cake question again → declines. `My phone is not working.` → asks what is wrong.
- Trace now links to v2.
- Roll back to v1, show the recipe return, then promote v2 again. Leave it on v2.

## 0:43 to 0:55 · Act 5: Prove the change worked

- "We fixed 2 answers. Did we break the other 23?"
- Terminal 2: `npm run dataset:run -- --name v2-rules`. Start it first, talk while it runs.
- While it runs: Datasets → 25 items, expected behavior field, the 2 evaluators.
- When done (or if slow, use `v2-rules-backup`): Experiments → compare with `v1-baseline`.
- Read 1 improved item and 1 regressed item if there is one. "Ship on evidence, not vibes."

## 0:55 to 1:00 · Scorecard and Q&A

- Scorecard table from the README.
- The 5 steps to apply this week.
- QR or link to the Stepwik lab and the repo.

## Likely questions

- **Self-hosting?** Langfuse is open source and can be self-hosted. This demo uses Cloud so the UI matches the docs.
- **Other frameworks?** Langfuse is OpenTelemetry-based with integrations for LangChain, LlamaIndex, Vercel AI SDK, OpenAI Agents and more.
- **Overhead?** Spans are exported in the background and batched. The request path does not wait on Langfuse.
- **Python?** Same concepts, `@observe` decorator and the Python SDK.
