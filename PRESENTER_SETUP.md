# Presenter setup (do this the day before)

Total time: about 30 minutes, most of it waiting on the 2 experiment runs. Do it on the laptop you will present from, on the network you trust most.

## 1. Accounts and keys (5 min)

1. **Langfuse Cloud:** create a fresh project, e.g. `gitex-2026-demo`. A clean project keeps the trace list readable on stage.
   - Copy the public and secret keys from **Settings → API Keys**.
   - Note the region. EU is `https://cloud.langfuse.com`, US is `https://us.cloud.langfuse.com`.
   - Check **Organization Settings → General → AI Features** is on.
2. **OpenAI:** create a dedicated key for the demo with a spend limit. Setup runs the agent about 50 times for the 2 experiments, plus the judge calls, so set a small cap and check usage after step 5.

## 2. Install (3 min)

```bash
node -v                     # needs ^20.19.0 or >=22.12.0
git clone https://github.com/sidagarwal04/langfuse-gitex-workshop.git
cd langfuse-gitex-workshop
npm ci
cp .env.example .env        # then fill in the 3 keys and LANGFUSE_BASE_URL
```

If you upgrade Node after installing, run `npm ci` again. An old Node silently skips Vite's binary and `npm run dev` fails later.

## 3. Smoke test blind mode (2 min)

```bash
npm run demo:blind
```

Open http://127.0.0.1:3333, click a chip, get an answer. Confirm the terminal shows `MODE: BLIND` and one `[app] POST /api/chat 200` line. `Ctrl+C`.

## 4. Seed Langfuse (15 min, run each command once, in this order)

```bash
# 4.1 Prompt v1 -> label "production"
npm run prompt:publish

# 4.2 60+ realistic traces with scores, so dashboards are not empty. NOT idempotent.
npm run langfuse:seed:otel

# 4.3 25-item eval dataset
npm run dataset:seed

# 4.4 Baseline experiment on v1 (a couple of minutes)
npm run dataset:run -- --name v1-baseline

# 4.5 Prompt v2 with the Rules section -> label "staging"
npm run prompt:publish:v2
```

## 5. Pre-run the v2 experiment as a backup (5 min)

If venue Wi-Fi dies during Act 5, you still have a v2 run to compare.

```bash
npm run prompt:promote -- 2                      # production -> v2
npm run dataset:run -- --name v2-rules-backup
npm run prompt:promote -- 1                      # production back to v1. Do not skip this.
```

Check in **Prompts → dad-it-support-agent** that `production` sits on **v1** and `staging` on **v2**. If production is left on v2, Act 1 and Act 4 will not show the bug.

## 6. Smoke test observed mode (2 min)

```bash
npm run demo:observed
```

Ask one chip question. Confirm a `dad-it-support-chat-turn` trace with tool spans shows up in Langfuse within about 10 seconds. `Ctrl+C`.

## 7. Stage layout (morning of)

Open and arrange before you go on:

- **Terminal 1:** in the repo, font size up, ready to run `npm run demo:blind`
- **Terminal 2:** ready for `npm run dataset:run -- --name v2-rules`
- **Browser tab 1:** http://127.0.0.1:3333 (the app)
- **Browser tabs 2 to 6 in Langfuse:** Tracing, Sessions, Dashboards, Prompts → `dad-it-support-agent`, Datasets → `dad-it-support-workshop` → Experiments
- **Editor:** `src/server/index.ts` (the switch) and `src/server/support-agent.ts` (the wrappers)
- Browser zoom at 125% or more, dark mode off for projectors, notifications off

## Backup plan

| If this fails | Do this |
| --- | --- |
| Venue Wi-Fi | Phone hotspot. Langfuse and OpenAI need internet, the app does not. |
| OpenAI slow or down | Show the seeded traces and the 2 pre-run experiments. Acts 2 to 5 still work from data. |
| Live experiment too slow | Skip waiting. Compare `v1-baseline` with `v2-rules-backup`. |
| Prompt label change not picked up | The cache is 5 seconds. Wait 10, then ask again. Worst case restart `npm run demo:observed`. |
| Seeded traffic doubled | Harmless. It only makes the dashboard busier. |

## Reset after the session

```bash
npm run prompt:promote -- 1     # if you want to run the demo again
```

Then revoke the demo OpenAI key.
