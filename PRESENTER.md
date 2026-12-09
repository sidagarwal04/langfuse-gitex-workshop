# Presenter guide

## Present from the browser

```bash
source .venv/bin/activate
pip install -r requirements.txt   # adds Flask for the UI
python workshop_ui.py             # opens http://127.0.0.1:5055
```

In the UI:
1. **Step A (Prepare):** click "Prepare everything". It checks the keys, stores both prompts, writes the exam, makes the original prompt live, records the "before" score and clears the screen. Do this the night before.
2. Rehearse Steps C0 to C6.
3. Right before you go on stage, click "Prepare everything" again. It skips what already exists, puts the original prompt back live and clears your rehearsal results.
4. **Step B (Setup check):** everything green.

On screen the prompts are called **Original** (Langfuse version 1) and **Fixed** (Langfuse version 2). The exam runs show up in Langfuse as `original-prompt HH:MM` and `fixed-prompt HH:MM`.

Run order on the day: **C0** (13 slides adapted from the GITEX talk) → **C1** (meet the bot) → **A** (Prepare, live: explain what it sets up) → **B** (Setup check) → **C2 to C6** → **D** (optional clean up). Run Prepare once before the session too, so the live click only takes seconds. In C5, switch the live prompt to Original, run the exam, switch to Fixed, run it again. About 30 to 60 seconds per run. Tick "Also record a backup before score" in Prepare only if you worry about the Wi-Fi.
- Arrow keys or a presentation clicker (Page Up / Page Down) move through the slides, then roll straight into Step C1.
- **F** puts the slides in full screen for the projector.
- **N** shows or hides the speaker notes under the slides. They are hidden by default. The short "Note:" lines on Steps C1 to C5 are always visible and written for the audience.
- The last slide has a "Start the demo" button.

Browser zoom 125% for Steps C1 to C6.

The terminal flow below still works if the UI misbehaves.

## Day before (about 15 min)

1. In Langfuse Cloud, create a fresh project, e.g. `gitex-2026-demo`. Create a Full access API key with a 30-day expiry.
2. Install the workshop:
   ```bash
   git clone https://github.com/sidagarwal04/langfuse-gitex-workshop.git
   cd langfuse-gitex-workshop
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env        # fill in the OpenAI key and the 2 Langfuse keys
   ```
3. Check the bot runs: `python step1_no_langfuse.py`
4. Create the prompts and dataset. Run this ONCE: `python setup_langfuse.py`
5. Record the baseline: `python step4_evaluation.py v1-baseline`
6. Rehearse the full flow (steps 1 to 4 below).
7. **Reset:** `python promote.py 1`. In **Prompts → help-desk**, production must be on v1 and staging on v2. If production is left on v2, the bugs won't show up in Step 1.

## Stage layout

- Terminal with the venv active (`source .venv/bin/activate`), font size up
- Editor: `step1_no_langfuse.py` and `step2_with_tracing.py` side by side
- Langfuse tabs: Tracing, Prompts → help-desk, Datasets → help-desk-eval
- Browser zoom 125%, notifications off

## Run sheet

| Time | Do | Say |
| --- | --- | --- |
| 0:00 | Show `helpdesk.py`: FAQ, tool, prompt v1 | "1 model, 1 tool, 6 FAQ entries. As simple as it gets." |
| 0:05 | `python step1_no_langfuse.py` | Let the Hall D time and the poem land. "Which of these did the tool actually support?" |
| 0:10 | Point at `[log] 200 OK` | Ask the 4 questions from the README table. Wait for the silence. |
| 0:15 | Side-by-side diff of step 1 and step 2 | "4 lines. Nothing else changed." |
| 0:20 | `python step2_with_tracing.py`, open the Hall D trace | Expand the tree. Click the tool: `NO_MATCH`. Click the last generation: it answered anyway. "That's the bug." |
| 0:26 | Click into a generation | Tokens, cost, latency, full prompt. |
| 0:30 | Prompts → help-desk, diff v1 vs v2 | "The fix is 4 rules." |
| 0:33 | `python step3_prompt_management.py` | Prints v1, still broken. |
| 0:35 | Move production to v2 in the UI, run step 3 again | "Same code. No deploy." Show v2 linked in the trace. |
| 0:39 | `python promote.py 1`, run, `python promote.py 2` | "Rollback is one move." |
| 0:42 | Datasets → help-desk-eval | 8 questions, expected behavior. |
| 0:45 | Show the 2 evaluators in `step4_evaluation.py` | "One judge, one plain Python check." |
| 0:47 | `python step4_evaluation.py v2-with-rules` | Runs in well under a minute. |
| 0:50 | Experiments: compare v1-baseline with v2-with-rules | Open 1 row that flipped from 0 to 1. "Ship on evidence." |
| 0:55 | Scorecard, Monday checklist, Q&A | |

## If something breaks

| Problem | Fix |
| --- | --- |
| No trace shows up | Check `LANGFUSE_BASE_URL` matches your region (EU vs US). Wait 10 seconds and refresh. |
| `auth_check` fails in setup | Wrong keys or wrong region in `.env`. |
| Step 3 still shows v1 after the label move | Check the label really moved in the UI. Then rerun: `cache_ttl_seconds=0` means no caching. |
| In the trace, the model skipped the tool for Hall D | Same bug, different shape: it guessed without checking. Point at the missing tool span. |
| The model happens to behave in Step 1 | LLMs vary. Run it once more, or use the trace from your rehearsal. |
| Venue Wi-Fi | Phone hotspot. OpenAI and Langfuse both need internet. |

## Likely questions

- **Other frameworks?** Langfuse has integrations for LangChain, LlamaIndex, OpenAI Agents and more, and any OpenTelemetry instrumentation works.
- **Does it slow my app down?** Traces are sent in the background in batches. Your request doesn't wait on Langfuse.
- **Self-hosting?** Langfuse is open source and can be self-hosted. The same code works, only the keys and base URL change.

## Clean up (optional, Step D)

Step D in the UI deletes the workshop's traces, both prompts and the 8 exam questions, clears the scores saved on this laptop and resets the browser. Tick the confirm box, then "Delete everything". When it finishes, "Take me to Step A" jumps back to the start.

It can't delete the dataset itself or its old experiment runs (the Langfuse API doesn't allow it). For a fully empty project: Langfuse, Datasets, help-desk-eval, Delete.

