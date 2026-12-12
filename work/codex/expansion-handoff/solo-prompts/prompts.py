"""Static prompt intent for an already authorized active scene. This issues no admission ticket."""


def prompt_branch(rows, quest, scene, content, answer, *, enabled=False):
    if not enabled or type(answer) is not bool or any(type(v) is not int for v in (quest, scene, content)):
        raise ValueError("unavailable prompt")
    for row in rows:
        if (quest, scene, content) == (row["quest"], row["scene"], row["content"]):
            return row["yes"] if answer else row["no"]
    raise ValueError("prompt identity does not match")
