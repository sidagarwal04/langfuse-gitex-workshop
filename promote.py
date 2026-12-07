"""
Move the "production" label to a prompt version. Same as clicking it in the UI.

  python promote.py 2   # ship v2
  python promote.py 1   # roll back / reset before the session
"""

import sys

from dotenv import load_dotenv

load_dotenv()

from langfuse import get_client

version = int(sys.argv[1])
get_client().update_prompt(name="help-desk", version=version, new_labels=["production"])
print(f"production -> help-desk v{version}")
