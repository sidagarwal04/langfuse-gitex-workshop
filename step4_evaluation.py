"""
STEP 4: Prove the fix works on more than 3 questions.

Runs the step 3 bot (whatever prompt is "production") over the 8 test
questions in the Langfuse dataset "help-desk-eval", and scores every answer:

  - right_behavior : did it answer / say "I don't know" / decline when it should? (LLM judge)
  - short_answer   : is the reply under 40 words? (plain Python)

Run:  python step4_evaluation.py v2-with-rules
Then compare runs in Langfuse: Datasets > help-desk-eval > Experiments.
"""

import sys

from dotenv import load_dotenv

load_dotenv()

from langfuse import Evaluation, get_client
from openai import OpenAI  # plain client for the judge, so judge calls don't clutter the bot's traces

import llm
from step3_prompt_management import answer

langfuse = get_client()


def task(*, item, **kwargs):
    """What we are testing: the bot's answer to one dataset question."""
    return answer(item.input)


def right_behavior(*, input, output, expected_output, **kwargs):
    """LLM judge: classify what the bot did, then compare with what it should do."""
    verdict = llm.get_client(OpenAI).chat.completions.create(
        model=llm.get_judge_model(),
        messages=[{
            "role": "user",
            "content": (
                "A help desk bot replied to a visitor. Classify the reply with exactly one word:\n"
                "answer = it gave information\n"
                "dont_know = it said it doesn't know or sent them to the info desk\n"
                "decline = it refused because the question is off topic\n\n"
                f"Question: {input}\nReply: {output}\n\nOne word:"
            ),
        }],
    ).choices[0].message.content.strip().lower()
    return Evaluation(
        name="right_behavior",
        value=1 if verdict == expected_output else 0,
        comment=f"bot did '{verdict}', expected '{expected_output}'",
    )


def short_answer(*, output, **kwargs):
    """Plain Python check: under 40 words."""
    words = len((output or "").split())
    return Evaluation(name="short_answer", value=1 if words <= 40 else 0, comment=f"{words} words")


if __name__ == "__main__":
    print(f"Model provider: {llm.provider_name()} (bot {llm.get_model()}, judge {llm.get_judge_model()})")
    run_name = sys.argv[1] if len(sys.argv) > 1 else "run"
    dataset = langfuse.get_dataset("help-desk-eval")
    result = dataset.run_experiment(
        name="help-desk",
        run_name=run_name,
        task=task,
        evaluators=[right_behavior, short_answer],
        max_concurrency=4,
    )
    print(result.format())
    langfuse.flush()
