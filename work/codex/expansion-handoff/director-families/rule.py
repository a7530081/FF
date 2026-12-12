"""Opt-in check for native quest InstanceContent result predicates. No state mutation."""


def accepts_instance(rows, quest, sequence, director, content, *, enabled=False):
    if not enabled or director != "DIRECTOR_RESULT_ID_INSTANCE_CONTENT":
        return False
    if any(type(arg) is not int for arg in (quest, sequence, content)):
        return False
    return any((r["quest"], r["sequence"], r["content"]) == (quest, sequence, content) for r in rows)
