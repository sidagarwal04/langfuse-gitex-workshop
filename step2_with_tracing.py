"""
STEP 2: Turn on the lights.

The SAME bot as step 1. Only the 4 lines marked  # <-- LANGFUSE  changed.
Every question now becomes a trace in Langfuse: each model call, the tool
call and what it returned, tokens, cost and latency.

Run:  python step2_with_tracing.py
"""

import os
import time

from dotenv import load_dotenv

load_dotenv()

from langfuse import get_client, observe  # <-- LANGFUSE (1) the SDK
from langfuse.openai import OpenAI  # <-- LANGFUSE (2) drop-in OpenAI client, traces every call

from helpdesk import DEMO_QUESTIONS, SYSTEM_PROMPT_V1, TOOLS, lookup_faq, run_tool_call

client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-5.5-2026-04-23")

traced_lookup_faq = observe(name="lookup_faq", as_type="tool")(lookup_faq)  # <-- LANGFUSE (3) trace the tool


@observe(name="help-desk", as_type="agent")  # <-- LANGFUSE (4) one trace per question
def answer(question: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT_V1},
        {"role": "user", "content": question},
    ]
    for _ in range(3):  # at most 3 model calls per question
        response = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        message = response.choices[0].message
        if not message.tool_calls:
            return message.content
        messages.append(message)
        messages += [run_tool_call(call, traced_lookup_faq) for call in message.tool_calls]
    return "Sorry, I could not answer that."


if __name__ == "__main__":
    for question in DEMO_QUESTIONS:
        start = time.time()
        reply = answer(question)
        print(f"\nQ: {question}\nA: {reply}\n[log] 200 OK in {time.time() - start:.1f}s")
    get_client().flush()  # send everything before the script exits
    print(
        f"\nSame answers as step 1. The difference: {len(DEMO_QUESTIONS)} traces were just sent to Langfuse."
        "\nOpen Langfuse > Tracing and click the Hall D trace to see every step."
    )
