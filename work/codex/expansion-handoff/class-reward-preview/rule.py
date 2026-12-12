"""Describe type-six quest display slots for a known current job; no award operation."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name("reward-rows.json").read_bytes())


def preview(quest, job, *, enabled=False):
    if enabled is not True or type(quest) is not int or type(job) is not int or not 1 <= job <= 42:
        return None
    data = catalog()
    parent = data["quests"].get(str(quest))
    if parent is None:
        return None
    choices = [sub for sub in data["rows"][str(parent)] if job in data["categories"][str(sub["category"])]]
    if len(choices)>1:
        return None
    if not choices:
        return {"row":parent,"subrow":None,"items":[],"required":[]}
    sub, = choices
    return {"row":parent,"subrow":sub["id"],"items":[tuple(item) for item in sub["items"]],
            "required":[tuple(item) for item in sub["required"]]}

