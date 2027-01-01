"""
STEP 1: Flying blind.

A normal tool-calling bot with NO observability. Run it and try to answer:
  - Did it call the tool? What did the tool return?
  - Where did the time go? What did it cost?
  - Why did it invent a closing time for Hall D?

Run:  python step1_no_langfuse.py
"""

import time

from dotenv import load_dotenv

load_dotenv()

from openai import OpenAI

import llm
from helpdesk import DEMO_QUESTIONS, SYSTEM_PROMPT_V1, TOOLS, run_tool_call


def answer(question: str) -> str:
    client = llm.get_client(OpenAI)
    model = llm.get_model()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT_V1},
        {"role": "user", "content": question},
    ]
    for _ in range(3):  # at most 3 model calls per question
        response = client.chat.completions.create(model=model, messages=messages, tools=TOOLS)
        message = response.choices[0].message
        if not message.tool_calls:
            return message.content
        messages.append(message)
        messages += [run_tool_call(call) for call in message.tool_calls]
    return "Sorry, I could not answer that."


if __name__ == "__main__":
    print(f"Model provider: {llm.provider_name()} ({llm.get_model()})")
    for question in DEMO_QUESTIONS:
        start = time.time()
        reply = answer(question)
        # This one line is all most teams have in production.
        print(f"\nQ: {question}\nA: {reply}\n[log] 200 OK in {time.time() - start:.1f}s")
