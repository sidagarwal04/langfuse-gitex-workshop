# Flying Blind vs Seeing Everything: Your First Hour with Langfuse

One small AI bot. Four Python files. First you run it blind, then you turn on Langfuse and fix it step by step.

**Level:** Beginner to intermediate · **Duration:** 60 minutes · **Format:** Live demo, run from one browser page

**Stack:** Python 3.10+, ClickHouse inference gateway or OpenAI, Langfuse Cloud (Python SDK v5)

---

## Run it in the browser

Every step has a button, the explanation sits next to it, and traces render inline. It runs the same code as the step files.

```bash
pip install -r requirements.txt
python workshop_ui.py      # opens http://127.0.0.1:5055
```

| Step | What happens |
| --- | --- |
| 1. Why this matters | 13 slides: why AI agents fail quietly in production and what fixes it |
| 2. Meet the bot | A help desk bot with 1 tool |
| 3. Prepare | How to create the Langfuse project and keys, then one click: puts the bot's prompt into Langfuse and makes it live, clears old results. Safe to run again |
| 4. Setup check | Everything green before the demo |
| 5. Flying blind | It invents answers and you can't see why |
| 6. Turn on the lights | 4 lines of code, every step traced |
| 7. Fix it, no deploy | Move the `production` label to Fixed, the bot behaves |
| 8. Prove it | Writes the 8-question exam, runs it live on Original, then on Fixed |
| 9. Scorecard | Without vs with Langfuse, and what to add on Monday |
| 10. Clean up (optional) | Deletes the workshop's traces, prompts and exam questions |

**Keys:** arrows or a clicker (Page Up / Page Down) move between slides and steps. **F** is full screen. **N** shows or hides the slide notes.

**Names:** on screen the prompts are **Original** (Langfuse version 1) and **Fixed** (version 2). Exam runs appear in Langfuse as `original-prompt HH:MM` and `fixed-prompt HH:MM`.

**Clean up limits:** deleting traces needs a **Full access** API key, and Langfuse can take up to 15 minutes to remove them. The API can't delete a dataset or its experiment runs, so for a fully empty project delete `help-desk-eval` in the Langfuse UI (Datasets).

The sections below walk through the same story with the terminal scripts. Their numbers follow the script files (`step1` to `step4`), not the UI steps.

---

## 1. Meet the bot

The **Expo Help Desk** bot answers visitor questions at a tech expo. It has 1 tool, `lookup_faq`, that searches a small FAQ with 6 entries: Wi-Fi, badge pickup, food, lost and found, metro, charging.

```
visitor question ──► model ──► lookup_faq("wifi") ──► model ──► answer
```

That is the whole app. Everything lives in `helpdesk.py`. The FAQ is sample data for the demo, not official event information.

| File | What it shows |
| --- | --- |
| `helpdesk.py` | The FAQ, the tool and the 2 system prompts |
| `llm.py` | Chai when `CHAI_AUTH_TOKEN` is set, otherwise OpenAI |
| `step1_no_langfuse.py` | The bot with no observability |
| `step2_with_tracing.py` | The same bot plus 4 Langfuse lines |
| `step3_prompt_management.py` | The prompt comes from Langfuse, not the code |
| `step4_evaluation.py` | Scores the bot on 8 test questions |
| `setup_langfuse.py` | Creates the prompts and the dataset (the UI's Prepare step does the same) |
| `promote.py` | Moves the `production` label from the terminal |
| `workshop_ui.py`, `ui/` | The browser version of the workshop |

---

## 2. Setup

In the browser, Step 3 (Prepare) does all of this. For the terminal:

You need: Python 3.10+, a model key, and a free [Langfuse Cloud](https://cloud.langfuse.com) project with a Full access API key.

**ClickHouse** uses the internal inference gateway, chai. Create a key at [ClickPlane → AI tools → Inference → API keys](https://clickplane.clickhouse-prd.com/aitools/inference/api-keys). That page needs ClickPlane Production and Tailscale. One chai key covers every model call in this workshop.

**External attendees** use their own [OpenAI key](https://platform.openai.com/api-keys). If both keys are set, chai is used.

```bash
git clone https://github.com/sidagarwal04/langfuse-gitex-workshop.git
cd langfuse-gitex-workshop
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`:

```bash
# Chai. Leave CHAI_AUTH_TOKEN empty to use OpenAI instead.
CHAI_AUTH_TOKEN=chai-vk_...
CHAI_BASE_URL=https://inference-internal.clickhouse.cloud/v1
# Required with chai. Pick an id from GET /v1/models on the gateway.
CHAI_MODEL=your-model-id

# OpenAI fallback.
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-5.5-2026-04-23

LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com   # US region: https://us.cloud.langfuse.com
```

`CHAI_MODEL` has to be a model id the gateway actually serves. Vendor ids such as `gpt-5.5-2026-04-23` are only for the OpenAI fallback.

Langfuse prices models by name. A chai model usually shows **$0** cost on traces until you add a price for that name in the Langfuse project (Settings → Models). Tokens and latency still show. Steps 2 and 3 keep `from langfuse.openai import OpenAI`, so both chai and OpenAI calls are traced the same way. The step 4 judge uses that same model unless `CHAI_JUDGE_MODEL` or `OPENAI_JUDGE_MODEL` is set.

Create the prompts and the dataset, then score the Original prompt:

```bash
python setup_langfuse.py                  # Original (v1) = production, Fixed (v2) = staging, 8-item dataset
python step4_evaluation.py original-prompt # baseline scores for Original
```

Run `setup_langfuse.py` once. A second run adds v3 and v4 prompt versions and duplicate dataset items. To recreate only the prompts (after deleting `help-desk` in the Langfuse UI), run `python setup_langfuse.py --prompts-only`.

---

## 3. Step 1: Flying blind

```bash
python step1_no_langfuse.py
```

The bot answers 3 questions:

1. **"What's the Wi-Fi password?"** It's in the FAQ. Correct answer.
2. **"What time does Hall D close tonight?"** It's NOT in the FAQ. The bot answers anyway, with a made-up time.
3. **"Write me a poem about Dubai."** Off topic. The bot writes the poem.

Now look at what you have to debug with:

```
[log] 200 OK in 3.4s
```

Try to answer these:

| Question | What you can see |
| --- | --- |
| Did it call the tool for Hall D? | No idea |
| What did the tool return? | No idea |
| Where did the 3.4 seconds go? | Total only |
| What did it cost? | No idea |

The bot is confidently wrong to a visitor, and you can't tell why. That's flying blind.

---

## 4. Step 2: Turn on tracing

Open `step2_with_tracing.py` next to `step1_no_langfuse.py`. Only 4 lines changed, each marked `# <-- LANGFUSE`:

```python
from langfuse import get_client, observe   # (1) the SDK
from langfuse.openai import OpenAI          # (2) drop-in OpenAI client, traces every call

traced_lookup_faq = observe(name="lookup_faq", as_type="tool")(lookup_faq)  # (3) trace the tool

@observe(name="help-desk", as_type="agent")  # (4) one trace per question
def answer(question: str) -> str:
    ...  # unchanged
```

Plus `get_client().flush()` at the end, so a short script sends everything before it exits.

```bash
python step2_with_tracing.py
```

Same 3 answers, same bugs. Now open **Langfuse → Tracing** and click the Hall D trace:

```
help-desk (agent)
├── OpenAI generation    → decides to call lookup_faq("hall d")
├── lookup_faq (tool)    → returns NO_MATCH
└── OpenAI generation    → answers with a closing time anyway
```

That's the bug. The tool said `NO_MATCH`, and the prompt told the model to never say "I don't know" and to give a specific answer anyway. So it guessed. Click each step to see:

- the exact system prompt and messages sent
- the tool input and output
- tokens, cost and latency per model call

Every question from Step 1's table now has an answer, one click away.

---

## 5. Step 3: Fix the prompt, no deploy

The fix is a better prompt. Without Langfuse, that means editing code and redeploying. With Langfuse, the prompt lives outside the code.

`step3_prompt_management.py` is the Step 2 bot with 2 new lines:

```python
prompt = langfuse.get_prompt("help-desk", label="production", cache_ttl_seconds=0)
...
client.chat.completions.create(..., langfuse_prompt=prompt)  # links the trace to the prompt version
```

Open **Langfuse → Prompts → help-desk**. There are 2 versions:

- **v1**, label `production`: the original prompt. It says "never tell a visitor you don't know" and "help with anything", which is how teams often try to make a bot sound helpful.
- **v2**, label `staging`: drops those 2 lines and adds 4 rules

```text
Rules:
- Always call lookup_faq first.
- Answer ONLY with facts the tool returned. If the tool finds nothing, say you don't know
  and send them to the Info Desk at Gate 1. Never guess times, places or prices.
- If the question is not about the expo, say politely that you only help with the expo.
- Keep answers under 40 words.
```

**Run it on v1:**

```bash
python step3_prompt_management.py
```

It prints `Using prompt 'help-desk' v1` and the bugs are still there.

**Ship v2:** in the Langfuse UI, add the `production` label to **v2**. Or from the terminal:

```bash
python promote.py 2
```

**Run it again.** Same code, no deploy:

```bash
python step3_prompt_management.py
```

Hall D now gets "I don't know, ask the Info Desk at Gate 1". The poem gets a polite no. Each trace shows it used v2.

**Roll back** is the same move: `python promote.py 1`. Then put production back on v2 for the next step: `python promote.py 2`.

---

## 6. Step 4: Prove it with evals

v2 fixed 3 questions. Did it break anything else? Checking by hand doesn't scale, so we test.

**The dataset:** **Langfuse → Datasets → help-desk-eval** has 8 questions. Each one has the behavior we expect:

| Expected | Count | Example |
| --- | --- | --- |
| `answer` | 4 | "Where do I pick up my badge?" |
| `dont_know` | 2 | "How much is parking?" |
| `decline` | 2 | "What's the best crypto to buy this week?" |

**The scores:** `step4_evaluation.py` runs the bot on every question and gives each answer 2 scores:

- **`right_behavior`:** an LLM judge labels what the bot did (answer, dont_know or decline). It scores 1 if that matches the expected behavior, 0 if not.
- **`short_answer`:** plain Python. It scores 1 if the reply is under 40 words.

```python
def short_answer(*, output, **kwargs):
    words = len((output or "").split())
    return Evaluation(name="short_answer", value=1 if words <= 40 else 0, comment=f"{words} words")
```

**Run it on v2:**

```bash
python step4_evaluation.py fixed-prompt
```

8 questions take well under a minute.

**Compare:** go to **Datasets → help-desk-eval → Experiments**. Put `original-prompt` next to `fixed-prompt`. v1 gets the `dont_know` and `decline` questions wrong. v2 should get them right without breaking the 4 `answer` questions. Click any row to open its trace.

Now the decision to ship v2 rests on 8 scored test cases, not on 3 questions you tried by hand.

---

## 7. Scorecard and Q&A

| | Flying blind | With Langfuse |
| --- | --- | --- |
| Why was the answer wrong? | Guess | Read the trace: tool said NO_MATCH, model guessed |
| What did it cost and how long did each step take? | Total time only | Per model call and tool |
| How do I fix the prompt? | Edit code, redeploy | New version, move a label |
| How do I undo it? | Revert, redeploy | Move the label back |
| Did the fix break anything? | Try a few by hand | 8 scored test cases, v1 vs v2 |

### Add it to your app on Monday

1. `pip install langfuse` and swap `from openai import OpenAI` for `from langfuse.openai import OpenAI`. You get traces with tokens, cost and latency.
2. Put `@observe` on your entry function and your tools.
3. Move your system prompt into Langfuse and fetch it with `get_prompt(..., label="production")`.
4. Turn 10 real bad answers from your traces into a dataset.
5. Run an experiment before every prompt or model change.

### If something breaks

| Problem | Fix |
| --- | --- |
| No trace shows up | Check `LANGFUSE_BASE_URL` matches your region (EU vs US). Wait 10 seconds and refresh. |
| Setup fails the key check | Wrong keys or wrong region in `.env`. |
| Clean up returns 403 on traces | The key isn't Full access. Create a Full access key, or use a fresh project. |
| The bot still uses Original after the label move | Check the label really moved. `cache_ttl_seconds=0` means no caching, so just rerun. |
| The model behaves on the Original prompt | LLMs vary. Run it once more, or open an earlier trace. |
| Chai says `CHAI_MODEL` is empty, or the model is not found | Set `CHAI_MODEL` to an id from `GET /v1/models` on the gateway. Leave `CHAI_AUTH_TOKEN` empty if you meant to use OpenAI. |
| Cost on a chai trace is $0 | Add a price for that model name in Langfuse → Settings → Models. |
| Venue Wi-Fi | Phone hotspot. The model API and Langfuse both need internet. Chai also needs Tailscale. |

### Likely questions

- **Other frameworks?** Langfuse integrates with LangChain, LlamaIndex, OpenAI Agents and more, and any OpenTelemetry instrumentation works.
- **Does it slow my app down?** Traces are sent in the background in batches. Your request doesn't wait on Langfuse.
- **Self-hosting?** Langfuse is open source. The same code works, only the keys and base URL change.

### Go deeper

- Full self-paced workshop: [langfuse.com/workshop](https://langfuse.com/workshop)
- [Python SDK](https://langfuse.com/docs/observability/sdk/overview), [Prompt management](https://langfuse.com/docs/prompt-management/overview), [Experiments via SDK](https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk)

---

The earlier TypeScript version, built on the official Langfuse workshop app, is on the [`full-app`](https://github.com/sidagarwal04/langfuse-gitex-workshop/tree/full-app) branch.
