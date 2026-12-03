from __future__ import annotations

import json
import re

ANSWER_FORMAT = """Reply with JSON only, no prose and no code fences.
{"answer": <answer>}
For yes/no questions the answer is "yes" or "no".
For counting questions the answer is an integer.
For label questions the answer is the exact text, copied from the screen."""


def build_prompt(task: dict) -> str:
    return (
        f"{task['instruction']}\n\n"
        f"You are looking at a screenshot of a web application "
        f"({task['image_size'][0]}x{task['image_size'][1]}).\n"
        f"Focus on: {task['ask']}\n\n"
        f"{ANSWER_FORMAT}"
    )


_JSON = re.compile(r"\{.*?\}", re.S)


def parse_answer(raw: str) -> str:
    """Unparseable output is a first-class failure category, not a wrong answer."""
    if not raw or not raw.strip():
        return "unparseable"
    text = raw.strip().strip("`")
    if text.startswith("```"):
        text = text.strip("`")
        text = text.split("\n", 1)[-1] if "\n" in text else text
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        m = _JSON.search(text)
        if not m:
            return _shallow(text)
        try:
            obj = json.loads(m.group(0))
        except json.JSONDecodeError:
            return _shallow(text)
    if isinstance(obj, dict) and "answer" in obj:
        return str(obj["answer"]).strip()
    if isinstance(obj, dict):
        return "unparseable"
    return str(obj).strip()


_LABEL_OK = set("abcdefghijklmnopqrstuvwxyz0123456789 &.,'-/()$%:+")
_JUNK = set("<>{}=|\\[]`*#~^@")


def _shallow(text: str) -> str:
    t = text.strip().splitlines()[0].strip().strip('."').lower()
    if t in {"yes", "no"}:
        return t
    if t.isdigit():
        return t
    last = t.rstrip(".!").split()[-1] if t.split() else ""
    if last in {"yes", "no"}:
        return last
    if last.isdigit():
        return last
    # A short reply is only a label if it looks like one. Markup, code and prose
    # fragments must not be scored as correct label answers by accident.
    if len(t) <= 40 and not (set(t) & _JUNK) and set(t) <= _LABEL_OK:
        return t
    return "unparseable"
