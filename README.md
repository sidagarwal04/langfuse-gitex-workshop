# Flying Blind vs Seeing Everything: Your First Hour with Langfuse

One small AI bot. Four Python files. First you run it blind, then you turn on Langfuse and fix it step by step.

**Level:** Beginner to intermediate · **Duration:** 60 minutes · **Format:** Presenter-led demo, follow along on screen

**Stack:** Python 3.10+, OpenAI, Langfuse Cloud (Python SDK v5)

---

## Run it in the browser (recommended for presenting)

Every step has a button, the explanation sits next to it, and traces render inline. It runs the same code as the step files.

```bash
pip install -r requirements.txt
python workshop_ui.py      # opens http://127.0.0.1:5055
```

Use the left rail or the arrow keys to move between steps. Step A ("Prepare everything") does all the setup in one click: it creates the prompts and the exam, makes the original prompt live and records the "before" score. The terminal scripts below still work if you prefer them.

---

## What you will see

| Minute | Section | The point |
| --- | --- | --- |
| 0 to 5 | 1. Meet the bot | A help desk bot with 1 tool |
| (pre-done) | 2. Setup | Presenter runs this the day before |
| 5 to 15 | 3. Step 1: Flying blind | It invents answers and you can't see why |
| 15 to 30 | 4. Step 2: Turn on tracing | 4 lines of code, every step visible |
| 30 to 42 | 5. Step 3: Fix the prompt, no deploy | Move a label, the bot behaves |
| 42 to 55 | 6. Step 4: Prove it with evals | 8 test questions, scored, v1 vs v2 |
| 55 to 60 | 7. Scorecard and Q&A | What to add to your app on Monday |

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
| `step1_no_langfuse.py` | The bot with no observability |
| `step2_with_tracing.py` | The same bot plus 4 Langfuse lines |
| `step3_prompt_management.py` | The prompt comes from Langfuse, not the code |
| `step4_evaluation.py` | Scores the bot on 8 test questions |
| `setup_langfuse.py` | Presenter only: creates the prompts and the dataset |
| `promote.py` | Moves the `production` label from the terminal |

---

## 2. Setup

> **Presenter note:** done the day before. Attendees skip this section. It is here so anyone can rerun the workshop at home.

You need: Python 3.10+, an OpenAI API key, and a free [Langfuse Cloud](https://cloud.langfuse.com) project.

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
OPENAI_API_KEY=sk-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com   # US region: https://us.cloud.langfuse.com
```

Create the prompts and the dataset, then record a baseline:

```bash
python setup_langfuse.py               # prompt v1 = production, v2 = staging, 8-item dataset
python step4_evaluation.py v1-baseline # baseline scores for v1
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
python step4_evaluation.py v2-with-rules
```

8 questions take well under a minute.

**Compare:** go to **Datasets → help-desk-eval → Experiments**. Put `v1-baseline` next to `v2-with-rules`. v1 gets the `dont_know` and `decline` questions wrong. v2 should get them right without breaking the 4 `answer` questions. Click any row to open its trace.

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

### Go deeper

- Full self-paced workshop: [langfuse.com/workshop](https://langfuse.com/workshop)
- [Python SDK](https://langfuse.com/docs/observability/sdk/overview), [Prompt management](https://langfuse.com/docs/prompt-management/overview), [Experiments via SDK](https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk)

---

The earlier TypeScript version, built on the official Langfuse workshop app, is on the [`full-app`](https://github.com/sidagarwal04/langfuse-gitex-workshop/tree/full-app) branch.
