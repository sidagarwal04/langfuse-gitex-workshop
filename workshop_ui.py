"""
The workshop in a browser: one page, one button per step.

Every button calls the SAME code as the step files (step1 ... step4), so what
the audience sees on screen is exactly what the scripts do.

Run:  python workshop_ui.py
Open: http://127.0.0.1:5055
"""

import json
import os
import time
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, jsonify, request, send_from_directory
from langfuse import get_client

import llm
import step1_no_langfuse as step1
import step2_with_tracing as step2
import step3_prompt_management as step3
import step4_evaluation as step4
from helpdesk import DEMO_QUESTIONS, FAQ, SYSTEM_PROMPT_V1, SYSTEM_PROMPT_V2, TEST_QUESTIONS

ROOT = Path(__file__).parent
RUNS_FILE = ROOT / ".workshop_runs.json"  # experiment results, so the v1 baseline survives a restart
PROMPT_NAME = "help-desk"
DATASET_NAME = "help-desk-eval"
PORT = int(os.getenv("WORKSHOP_UI_PORT", "5055"))

app = Flask(__name__, static_folder=None)
langfuse = get_client()


# ---------------------------------------------------------------- helpers

def ok(**data):
    return jsonify({"ok": True, **data})


def fail(message, status=500):
    return jsonify({"ok": False, "error": str(message)}), status


def trace_url(trace_id):
    try:
        return langfuse.get_trace_url(trace_id=trace_id)
    except Exception:
        return None


def get_prompt(**kwargs):
    return langfuse.get_prompt(
        PROMPT_NAME, cache_ttl_seconds=0, max_retries=0, fetch_timeout_seconds=10, **kwargs
    )


def production_version():
    try:
        return get_prompt(label="production").version
    except Exception:
        return None


def load_runs():
    try:
        return json.loads(RUNS_FILE.read_text())
    except Exception:
        return []


def save_runs(runs):
    RUNS_FILE.write_text(json.dumps(runs, indent=2))


def parse(value):
    """Observation input/output come back as strings. Turn JSON strings into objects."""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception:
            return value
    return value


def summarize_generation_output(output):
    """Short, human line for what a model call decided."""
    out = parse(output)
    if isinstance(out, dict):
        calls = out.get("tool_calls") or []
        if calls:
            parts = []
            for call in calls:
                fn = call.get("function", call)
                args = parse(fn.get("arguments", "{}"))
                topic = args.get("topic") if isinstance(args, dict) else args
                parts.append(f'calls {fn.get("name", "tool")}("{topic}")')
            return "; ".join(parts)
        if out.get("content"):
            return out["content"]
    return out if isinstance(out, str) else json.dumps(out)[:400]


def tool_input_topic(value):
    val = parse(value)
    if isinstance(val, dict):
        args = val.get("args") or []
        kwargs = val.get("kwargs") or {}
        if args:
            return str(args[0])
        if "topic" in kwargs:
            return str(kwargs["topic"])
    return str(val)


# ---------------------------------------------------------------- pages

@app.get("/")
def index():
    return send_from_directory(ROOT / "ui", "index.html")


@app.get("/ui/<path:name>")
def ui_files(name):
    return send_from_directory(ROOT / "ui", name)


# ---------------------------------------------------------------- setup + status

@app.get("/api/status")
def status():
    info = {
        "provider": None,
        "llm_ready": False,
        "llm_error": None,
        "model": None,
        "langfuse_base_url": os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com"),
        "langfuse_auth": False,
        "langfuse_error": None,
        "production_version": None,
        "prompt_versions": [],
        "dataset_items": None,
    }
    try:
        info["provider"] = llm.provider_name()
    except RuntimeError as exc:
        info["llm_error"] = str(exc)
    else:
        try:
            info["model"] = llm.get_model()
            info["llm_ready"] = True
        except RuntimeError as exc:
            info["llm_error"] = str(exc)
    try:
        info["langfuse_auth"] = bool(langfuse.auth_check())
    except Exception as exc:
        info["langfuse_error"] = str(exc)
        return ok(**info)

    info["production_version"] = production_version()
    for version in (1, 2):
        try:
            get_prompt(version=version)
            info["prompt_versions"].append(version)
        except Exception:
            pass
    try:
        info["dataset_items"] = len(langfuse.get_dataset(DATASET_NAME).items)
    except Exception:
        info["dataset_items"] = None
    return ok(**info)


@app.post("/api/setup")
def setup():
    """Create whatever is missing: the 2 prompt versions and/or the 8-question dataset.
    Body {"only": "prompts"} or {"only": "dataset"} limits it to one part."""
    created = []
    only = (request.get_json(silent=True) or {}).get("only")
    try:
        if only != "dataset" and production_version() is None:
            langfuse.create_prompt(name=PROMPT_NAME, prompt=SYSTEM_PROMPT_V1, labels=["production"],
                                   commit_message="v1: original prompt")
            langfuse.create_prompt(name=PROMPT_NAME, prompt=SYSTEM_PROMPT_V2, labels=["staging"],
                                   commit_message="v2: stick to the FAQ, stay on topic, keep it short")
            created.append("prompt help-desk v1 (production) and v2 (staging)")
        try:
            existing = len(langfuse.get_dataset(DATASET_NAME).items) if only != "prompts" else -1
        except Exception:
            langfuse.create_dataset(name=DATASET_NAME, description="8 visitor questions with the expected behavior")
            existing = 0
        if existing == 0:  # new, or emptied by Clean up
            for question, expected in TEST_QUESTIONS:
                langfuse.create_dataset_item(dataset_name=DATASET_NAME, input=question, expected_output=expected)
            created.append(f"dataset {DATASET_NAME} ({len(TEST_QUESTIONS)} items)")
        langfuse.flush()
        return ok(created=created)
    except Exception as exc:
        return fail(exc)


# ---------------------------------------------------------------- the bot

@app.get("/api/bot")
def bot():
    return ok(faq=FAQ, questions=DEMO_QUESTIONS, prompt_v1=SYSTEM_PROMPT_V1, prompt_v2=SYSTEM_PROMPT_V2)


# ---------------------------------------------------------------- step 1: blind

@app.post("/api/step1")
def run_step1():
    question = request.json["question"]
    try:
        start = time.time()
        reply = step1.answer(question)
        return ok(question=question, answer=reply, seconds=round(time.time() - start, 1))
    except Exception as exc:
        return fail(exc)


# ---------------------------------------------------------------- step 2: traced

@app.post("/api/step2")
def run_step2():
    question = request.json["question"]
    try:
        trace_id = langfuse.create_trace_id()
        start = time.time()
        reply = step2.answer(question, langfuse_trace_id=trace_id)
        seconds = round(time.time() - start, 1)
        langfuse.flush()
        return ok(question=question, answer=reply, seconds=seconds, trace_id=trace_id, trace_url=trace_url(trace_id))
    except Exception as exc:
        return fail(exc)


@app.get("/api/trace/<trace_id>")
def get_trace(trace_id):
    """Read the trace back from Langfuse and return it as a simple tree."""
    try:
        response = langfuse.api.observations.get_many(
            trace_id=trace_id,
            fields="core,basic,time,io,model,usage,prompt,metrics",
            limit=100,
        )
    except Exception as exc:
        return fail(exc)

    nodes = []
    for obs in response.data:
        duration = None
        if obs.start_time and obs.end_time:
            duration = round((obs.end_time - obs.start_time).total_seconds(), 2)
        kind = (obs.type or "").upper()
        node = {
            "id": obs.id,
            "parent": obs.parent_observation_id,
            "type": kind,
            "name": obs.name,
            "start": obs.start_time.isoformat() if obs.start_time else "",
            "seconds": duration,
            "model": obs.model,
            "tokens": (obs.usage_details or {}).get("total"),
            "cost": obs.total_cost,
            "prompt_version": obs.prompt_version,
        }
        if kind == "TOOL":
            node["summary"] = f'lookup_faq("{tool_input_topic(obs.input)}") returned: {parse(obs.output)}'
            node["no_match"] = "NO_MATCH" in str(obs.output)
        elif kind == "GENERATION":
            node["summary"] = summarize_generation_output(obs.output)
        else:
            node["summary"] = parse(obs.output) if isinstance(parse(obs.output), str) else ""
        nodes.append(node)

    nodes.sort(key=lambda n: n["start"])
    total_cost = sum(n["cost"] or 0 for n in nodes if n["type"] == "GENERATION")
    total_tokens = sum(n["tokens"] or 0 for n in nodes if n["type"] == "GENERATION")
    root_done = any(n["parent"] is None and n["seconds"] is not None for n in nodes)
    return ok(nodes=nodes, total_cost=total_cost, total_tokens=total_tokens, complete=root_done)


# ---------------------------------------------------------------- step 3: prompt management

@app.get("/api/prompts")
def prompts():
    versions = []
    for version in (1, 2):
        try:
            p = get_prompt(version=version)
            versions.append({"version": p.version, "text": p.prompt, "labels": p.labels})
        except Exception:
            pass
    return ok(production=production_version(), versions=versions)


@app.post("/api/promote")
def promote():
    version = int(request.json["version"])
    try:
        langfuse.update_prompt(name=PROMPT_NAME, version=version, new_labels=["production"])
        return ok(production=version)
    except Exception as exc:
        return fail(exc)


@app.post("/api/step3")
def run_step3():
    question = request.json["question"]
    try:
        version = production_version()
        trace_id = langfuse.create_trace_id()
        start = time.time()
        reply = step3.answer(question, langfuse_trace_id=trace_id)
        seconds = round(time.time() - start, 1)
        langfuse.flush()
        return ok(question=question, answer=reply, seconds=seconds, prompt_version=version,
                  trace_id=trace_id, trace_url=trace_url(trace_id))
    except Exception as exc:
        return fail(exc)


# ---------------------------------------------------------------- step 4: evaluation

@app.get("/api/dataset")
def dataset():
    try:
        items = langfuse.get_dataset(DATASET_NAME).items
        return ok(items=[{"input": i.input, "expected": i.expected_output} for i in items])
    except Exception as exc:
        return fail(exc)


@app.get("/api/runs")
def runs():
    return ok(runs=load_runs())


@app.post("/api/step4")
def run_step4():
    try:
        version = production_version()
        label = {1: "original-prompt", 2: "fixed-prompt"}.get(version, f"version-{version}")
        run_name = f"{label} {datetime.now().strftime('%H:%M')}"
        result = langfuse.get_dataset(DATASET_NAME).run_experiment(
            name="help-desk",
            run_name=run_name,
            task=step4.task,
            evaluators=[step4.right_behavior, step4.short_answer],
            max_concurrency=4,
        )
        langfuse.flush()
        items = []
        for r in result.item_results:
            scores = {e.name: {"value": e.value, "comment": e.comment} for e in r.evaluations}
            items.append({
                "question": r.item.input,
                "expected": r.item.expected_output,
                "answer": r.output,
                "scores": scores,
                "trace_url": trace_url(r.trace_id) if r.trace_id else None,
            })
        run = {
            "run_name": run_name,
            "prompt_version": version,
            "at": datetime.now().isoformat(timespec="seconds"),
            "url": result.dataset_run_url,
            "items": items,
        }
        all_runs = load_runs()
        all_runs.append(run)
        save_runs(all_runs)
        return ok(run=run)
    except Exception as exc:
        return fail(exc)


@app.post("/api/runs/clear")
def clear_runs():
    save_runs([])
    return ok()


# ---------------------------------------------------------------- clean up (optional, after the workshop)

TRACE_ROOTS = ("help-desk", "experiment-item-run")  # live demo questions and exam runs


RUN_NAME_HINTS = ("help-desk", "original-prompt", "fixed-prompt", "version-", "v1-", "v2-")


SINCE = datetime(2024, 1, 1, tzinfo=timezone.utc)  # the experiments API needs a start time; this covers everything


def _pages(fetch, **kwargs):
    cursor = None
    for _ in range(200):
        page = fetch(limit=100, cursor=cursor, **kwargs)
        yield from page.data
        cursor = page.meta.cursor if page.meta else None
        if not cursor or not page.data:
            return


def workshop_experiments():
    """Experiments on the exam dataset, or named like the workshop's runs."""
    try:
        dataset_id = langfuse.get_dataset(DATASET_NAME).id
    except Exception:
        dataset_id = None
    return [
        e for e in _pages(langfuse.api.experiments.list, from_start_time=SINCE)
        if (dataset_id and e.dataset_id == dataset_id) or (e.name or "").startswith(RUN_NAME_HINTS)
    ]


def workshop_trace_ids():
    ids = set()
    # Langfuse's recommended route: every experiment item points at the trace to delete
    for exp in workshop_experiments():
        ids.update(i.trace_id for i in _pages(langfuse.api.experiments.list_items, experiment_id=exp.id, from_start_time=SINCE) if i.trace_id)
    for name in TRACE_ROOTS:
        cursor = None
        for _ in range(100):
            page = langfuse.api.observations.get_many(
                name=name, is_root_observation=True, fields="core", limit=100, cursor=cursor
            )
            ids.update(o.trace_id for o in page.data if o.trace_id)
            cursor = page.meta.cursor if page.meta else None
            if not cursor or not page.data:
                break
    return sorted(ids)


@app.get("/api/cleanup/preview")
def cleanup_preview():
    """Count what Clean up would delete, without deleting anything."""
    try:
        traces = len(workshop_trace_ids())
    except Exception as exc:
        return fail(exc)
    versions = [v for v in (1, 2) if _has_version(v)]
    try:
        items = len(langfuse.get_dataset(DATASET_NAME).items)
    except Exception:
        items = 0
    try:
        experiments = len(workshop_experiments())
    except Exception:
        experiments = 0
    return ok(traces=traces, experiments=experiments, prompt_versions=versions, dataset_items=items, local_runs=len(load_runs()))


def _has_version(version):
    try:
        get_prompt(version=version)
        return True
    except Exception:
        return False


@app.post("/api/cleanup/<part>")
def cleanup(part):
    try:
        if part == "traces":
            ids = workshop_trace_ids()
            for i in range(0, len(ids), 100):
                langfuse.api.trace.delete_multiple(trace_ids=ids[i:i + 100])
            return ok(deleted=len(ids))
        if part == "prompts":
            if not any(_has_version(v) for v in (1, 2)) and production_version() is None:
                return ok(deleted=0)
            langfuse.api.prompts.delete(PROMPT_NAME)  # every version
            return ok(deleted=1)
        if part == "dataset":
            try:
                items = langfuse.get_dataset(DATASET_NAME).items
            except Exception:
                return ok(deleted=0)
            for item in items:
                langfuse.api.dataset_items.delete(item.id)
            return ok(deleted=len(items))
        if part == "local":
            count = len(load_runs())
            save_runs([])
            return ok(deleted=count)
        return fail(f"Unknown part: {part}", 404)
    except Exception as exc:
        return fail(exc)


@app.post("/api/runs/reset")
def reset_runs():
    """Before the show: keep only the latest v1 ("before") score, hide rehearsal runs."""
    v1_runs = [r for r in load_runs() if r.get("prompt_version") == 1]
    save_runs(v1_runs[-1:])
    return ok(kept=len(v1_runs[-1:]))


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}"
    try:
        print(f"Model provider: {llm.provider_name()} ({llm.get_model()})")
    except RuntimeError as exc:
        print(f"Model provider: not ready. {exc}")
    print(f"\nWorkshop UI running at {url}  (Ctrl+C to stop)\n")
    if os.getenv("WORKSHOP_UI_NO_BROWSER") != "1":
        webbrowser.open(url)
    app.run(host="127.0.0.1", port=PORT, debug=False, threaded=True)
