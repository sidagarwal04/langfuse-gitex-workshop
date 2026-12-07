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

from helpdesk import SYSTEM_PROMPT_V1, SYSTEM_PROMPT_V2, TEST_QUESTIONS

langfuse = get_client()
assert langfuse.auth_check(), "Langfuse keys or LANGFUSE_BASE_URL are wrong. Check .env"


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
