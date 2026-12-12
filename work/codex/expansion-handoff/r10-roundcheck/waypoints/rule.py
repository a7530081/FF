"""Validate the observed actor and source Level only; do not launch a duty or mutate progress."""
from pathlib import Path
import json

_ENTRIES = {row["quest"]: row for row in json.loads(Path(__file__).with_name("entrances.json").read_bytes())}

def match_entrance(quest, sequence, territory, actor, level, *, enabled=False):
    if enabled is not True or any(type(v) is not int for v in (quest, sequence, territory, actor, level)):
        return None
    row = _ENTRIES.get(quest)
    if row is None or (sequence, territory, actor, level) != (
        row["sequence"], row["territory"], row["actor"], row["level"]
    ):
        return None
    return row["cfc"]
