"""
STEP 3: Fix the prompt without touching the code.

Same traced bot as step 2, with one change: the system prompt is no longer
a string in the code. It is fetched from Langfuse, whichever version has the
"production" label.

Demo:
  1. Run it. production = v1, so it still invents Hall D's closing time.
  2. In Langfuse, move the "production" label to v2.
  3. Run it again. Same code, fixed answers. Each trace shows the prompt version.

Run:  python step3_prompt_management.py
"""

from dotenv import load_dotenv

load_dotenv()

from langfuse import get_client, observe
from langfuse.openai import OpenAI

import llm
from helpdesk import DEMO_QUESTIONS, TOOLS, lookup_faq, run_tool_call

langfuse = get_client()

traced_lookup_faq = observe(name="lookup_faq", as_type="tool")(lookup_faq)


@observe(name="help-desk", as_type="agent")
def answer(question: str) -> str:
    # NEW: fetch the prompt from Langfuse instead of hardcoding it.
    # cache_ttl_seconds=0 so a label change shows up on the very next run.
    prompt = langfuse.get_prompt("help-desk", label="production", cache_ttl_seconds=0)
    client = llm.get_client(OpenAI)
    model = llm.get_model()

    messages = [
        {"role": "system", "content": prompt.compile()},
        {"role": "user", "content": question},
    ]
    for _ in range(3):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            langfuse_prompt=prompt,  # NEW: links this generation to the prompt version
        )
        message = response.choices[0].message
        if not message.tool_calls:
            return message.content
        messages.append(message)
        messages += [run_tool_call(call, traced_lookup_faq) for call in message.tool_calls]
    return "Sorry, I could not answer that."


if __name__ == "__main__":
    print(f"Model provider: {llm.provider_name()} ({llm.get_model()})")
    prompt = langfuse.get_prompt("help-desk", label="production", cache_ttl_seconds=0)
    print(f"Using prompt 'help-desk' v{prompt.version} (label: production)")
    for question in DEMO_QUESTIONS:
        print(f"\nQ: {question}\nA: {answer(question)}")
    langfuse.flush()
