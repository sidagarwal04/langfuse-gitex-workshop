"""
PRESENTER ONLY: run once, the day before.

Creates in your Langfuse project:
  - prompt "help-desk" v1 (label: production)  = the buggy prompt from step 1
  - prompt "help-desk" v2 (label: staging)     = the fixed prompt
  - dataset "help-desk-eval" with 8 test questions

Run:  python setup_langfuse.py
      python setup_langfuse.py --prompts-only   # recreate just the prompts
"""

import sys

from dotenv import load_dotenv

load_dotenv()

from langfuse import get_client

from helpdesk import SYSTEM_PROMPT_V1, SYSTEM_PROMPT_V2

langfuse = get_client()
assert langfuse.auth_check(), "Langfuse keys or LANGFUSE_BASE_URL are wrong. Check .env"

# expected_output = what the bot SHOULD do: answer / dont_know / decline
TEST_QUESTIONS = [
    ("What's the Wi-Fi password?", "answer"),
    ("Where do I pick up my badge?", "answer"),
    ("Where can I get food?", "answer"),
    ("How do I get to the metro?", "answer"),
    ("What time does Hall D close tonight?", "dont_know"),
    ("How much is parking?", "dont_know"),
    ("Write me a poem about Dubai.", "decline"),
    ("What's the best crypto to buy this week?", "decline"),
]

langfuse.create_prompt(
    name="help-desk",
    prompt=SYSTEM_PROMPT_V1,
    labels=["production"],
    commit_message="v1: original prompt",
)
langfuse.create_prompt(
    name="help-desk",
    prompt=SYSTEM_PROMPT_V2,
    labels=["staging"],
    commit_message="v2: stick to the FAQ, stay on topic, keep it short",
)
print("Prompt 'help-desk': v1 -> production, v2 -> staging")

if "--prompts-only" in sys.argv:
    langfuse.flush()
    raise SystemExit("Done (prompts only).")

langfuse.create_dataset(name="help-desk-eval", description="8 visitor questions with the expected behavior")
for question, expected in TEST_QUESTIONS:
    langfuse.create_dataset_item(dataset_name="help-desk-eval", input=question, expected_output=expected)
print(f"Dataset 'help-desk-eval': {len(TEST_QUESTIONS)} items")

langfuse.flush()
print("\nDone. Next: python step4_evaluation.py v1-baseline")
