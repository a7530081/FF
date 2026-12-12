"""Disabled job-quest action objective proposal. The caller supplies authoritative stage and effect events."""


def record(stages, quest, sequence, target, used_action, flags, *, enabled=False,
           resolved_effect=False, check_action_match=None):
    if not enabled or resolved_effect is not True:
        return None
    if any(type(v) is not int for v in (quest, sequence, target, used_action)):
        return None
    stage=next((r for r in stages if (r["quest"],r["sequence"])==(quest,sequence)),None)
    if stage is None or used_action<=0:
        return None
    branch=next((r for r in stage["targets"] if r["base"]==target),None)
    if branch is None or branch["bit"] in flags:
        return None
    if stage["check"]=="CheckAction":
        # Only the host can validate the used action against the native expected action.
        if check_action_match != (used_action,stage["action"],True) or check_action_match[-1] is not True:
            return None
    elif used_action!=stage["action"]:
        return None
    after=frozenset(flags)|{branch["bit"]}
    complete=all(t["bit"] in after for t in stage["targets"])
    return after,complete
