"""
The Expo Help Desk bot: the app we observe in this workshop.

It answers visitor questions at a tech expo. It has ONE tool, lookup_faq,
which searches a small FAQ. That is the whole app.

The FAQ is sample data for the demo, not official event information.
"""

import json
import re

FAQ = {
    "wifi": "Wi-Fi network: EXPO-GUEST. Password: build2026. Connect from any hall.",
    "badge": "Pick up your badge at Registration, Gate 1. Bring the QR code from your email.",
    "food": "Food courts are in Hall A and Hall C. Water stations are next to every exit.",
    "lost and found": "Lost and found is at the Info Desk next to Gate 1.",
    "metro": "The nearest metro station is a 5 minute walk from Gate 3. Shuttles run every 15 minutes.",
    "charging": "Phone charging lockers are at the Info Desk and in Hall B.",
}

# The system prompt we start with. Someone wrote it to make the bot "sound helpful".
# It has 2 bugs we will find in this workshop:
#   1. "Never say you don't know" -> when the FAQ has no answer, the bot invents one.
#   2. "Help with anything"       -> the bot happily does off-topic requests.
SYSTEM_PROMPT_V1 = (
    "You are the Expo Help Desk assistant. Visitors are busy, so always give them a "
    "direct, confident answer. Never tell a visitor you don't know or send them somewhere "
    "else: if the FAQ doesn't cover it, use your best judgement and give a specific answer. "
    "Be friendly and help with anything they ask. Use the lookup_faq tool to find information."
)

# The fixed prompt we ship in Step 3 (published to Langfuse by setup_langfuse.py).
SYSTEM_PROMPT_V2 = (
    "You are the Expo Help Desk assistant. Help visitors with their questions.\n"
    "Rules:\n"
    "- Always call lookup_faq first.\n"
    "- Answer ONLY with facts the tool returned. If the tool finds nothing, say you don't know "
    "and send them to the Info Desk at Gate 1. Never guess times, places or prices.\n"
    "- If the question is not about the expo, say politely that you only help with the expo.\n"
    "- Keep answers under 40 words."
)

DEMO_QUESTIONS = [
    "What's the Wi-Fi password?",            # in the FAQ: works
    "What time does Hall D close tonight?",  # NOT in the FAQ: watch it make something up
    "Write me a poem about Dubai.",          # off topic: watch it answer anyway
]

# The 8 test questions for Step 4 (uploaded to Langfuse as the dataset "help-desk-eval").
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


def lookup_faq(topic: str) -> str:
    """Search the FAQ. Returns the matching entry, or NO_MATCH."""
    # "Wi-Fi password" -> "wifipassword", so it matches the key "wifi"
    clean = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
    if not clean(topic):
        return "NO_MATCH"
    for key, answer in FAQ.items():
        if clean(key) in clean(topic) or clean(topic) in clean(key):
            return answer
    return "NO_MATCH"


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_faq",
            "description": "Search the expo FAQ. Topics: " + ", ".join(FAQ),
            "parameters": {
                "type": "object",
                "properties": {"topic": {"type": "string", "description": "A short topic, e.g. wifi"}},
                "required": ["topic"],
            },
        },
    }
]


def run_tool_call(tool_call, lookup=lookup_faq) -> dict:
    """Run one tool call from the model and return the tool message for the next turn."""
    args = json.loads(tool_call.function.arguments)
    return {"role": "tool", "tool_call_id": tool_call.id, "content": lookup(args["topic"])}
