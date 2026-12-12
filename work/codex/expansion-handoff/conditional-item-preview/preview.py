"""Read-only fixed-item display. Host supplies authoritative character and current quest context."""
from dataclasses import dataclass
import json
from pathlib import Path


def load_catalog(path):
    return {int(q):row for q,row in json.loads(Path(path).read_bytes()).items()}


@dataclass(frozen=True)
class Context:
    character: str
    quest: int
    sex: int | None = None
    flags: int | None = None


def preview(catalog, character, quest, context, *, enabled=False):
    if enabled is not True or not isinstance(context, Context) or not isinstance(character, str) or not character.strip():
        return None
    if (type(quest) is not int or type(context.quest) is not int or context.character != character
            or context.quest != quest or quest not in catalog):
        return None
    row = catalog[quest]
    slots = row["slots"]
    if row["type"] == 3:
        if type(context.sex) is not int or context.sex not in (0, 1):
            return {"status":"OPEN-profile", "display":(), "contextSlot":None}
        chosen = tuple(dict(v) for v in slots if v["slot"] == context.sex)
        return {"status":"profile-display", "display":chosen, "contextSlot":None}
    if row["type"] == 5:
        visible = tuple(dict(v) for v in slots)
        flags = context.flags
        if type(flags) is not int or flags not in (0, 2, 4, 6):
            return {"status":"OPEN-index", "display":visible, "contextSlot":None}
        index = (flags >> 1) & 3
        status = "indexed-candidate" if any(v["slot"] == index for v in slots) else "empty-index"
        return {"status":status, "display":visible, "contextSlot":index}
    return None

