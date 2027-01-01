"""Model access for the workshop.

Chai first: when CHAI_AUTH_TOKEN is set, every call goes to ClickHouse's
OpenAI-compatible inference gateway. Otherwise the call falls back to OpenAI
with OPENAI_API_KEY. If neither key is set, the helpers raise.

Steps 2 and 3 pass the class from `langfuse.openai` into get_client() so the
Langfuse drop-in still traces each completion. Step 1 and the step 4 judge
pass the class from `openai`. The kwargs are the same either way.
"""

import os

CHAI_BASE_URL_DEFAULT = "https://inference-internal.clickhouse.cloud/v1"
OPENAI_MODEL_DEFAULT = "gpt-5.5-2026-04-23"


def _which() -> str:
    if os.getenv("CHAI_AUTH_TOKEN", "").strip():
        return "chai"
    if os.getenv("OPENAI_API_KEY", "").strip():
        return "openai"
    raise RuntimeError(
        "No model key set. Set CHAI_AUTH_TOKEN (ClickHouse inference gateway) "
        "or OPENAI_API_KEY (OpenAI)."
    )


def provider_name() -> str:
    """'Chai' or 'OpenAI'. For logs and the workshop status pill."""
    return "Chai" if _which() == "chai" else "OpenAI"


def _chai_base_url() -> str:
    return os.getenv("CHAI_BASE_URL", CHAI_BASE_URL_DEFAULT).strip() or CHAI_BASE_URL_DEFAULT


def get_model() -> str:
    if _which() == "chai":
        model = os.getenv("CHAI_MODEL", "").strip()
        if not model:
            raise RuntimeError(
                "CHAI_AUTH_TOKEN is set but CHAI_MODEL is empty. "
                f"Set CHAI_MODEL to a model id from GET {_chai_base_url()}/models."
            )
        return model
    return os.getenv("OPENAI_MODEL", OPENAI_MODEL_DEFAULT).strip() or OPENAI_MODEL_DEFAULT


def get_judge_model() -> str:
    if _which() == "chai":
        chosen = os.getenv("CHAI_JUDGE_MODEL", "").strip()
        return chosen or get_model()
    chosen = os.getenv("OPENAI_JUDGE_MODEL", "").strip()
    return chosen or get_model()


def _client_kwargs() -> dict:
    if _which() == "chai":
        return {
            "api_key": os.environ["CHAI_AUTH_TOKEN"].strip(),
            "base_url": _chai_base_url(),
        }
    return {"api_key": os.environ["OPENAI_API_KEY"].strip()}


def get_client(client_cls=None):
    """Build the OpenAI-compatible client for the active provider.

    client_cls is the OpenAI class to construct. Pass
    `langfuse.openai.OpenAI` when the call should be traced, or `openai.OpenAI`
    when it should not. Defaults to `openai.OpenAI`.
    """
    get_model()
    if client_cls is None:
        from openai import OpenAI

        client_cls = OpenAI
    return client_cls(**_client_kwargs())
