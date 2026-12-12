"""Evaluate a proposed job-quest item interaction from the host's authoritative event-item state."""


def inspect(stages, quest, sequence, target, offered, holdings, flags=(), *, enabled=False):
    if not enabled or any(type(v) is not int for v in (quest,sequence,target)):
        return None
    stage=next((s for s in stages if (s["quest"],s["seq"])==(quest,sequence)),None)
    if stage is None:
        return None
    node=next((n for n in stage["nodes"] if n["target"]==target),None)
    if node is None or node.get("bit") in flags:
        return None
    needed={i:q for i,q in node["items"]}
    if offered!=needed or any(type(i) is not int or type(q) is not int for i,q in offered.items()):
        return None
    if any(type(holdings.get(i)) is not int or holdings[i]<q for i,q in needed.items()):
        return None
    return stage["mode"]


def finish(stages, quest, sequence, target, offered, holdings, flags, credit, *, enabled=False, confirmed=False):
    mode=inspect(stages,quest,sequence,target,offered,holdings,flags,enabled=enabled)
    key=(quest,sequence)
    if mode is None or mode=="use-guard-only" or confirmed is not True or key in credit:
        return None
    # Only the host settles the inventory; showing an item can leave it available for later steps.
    return frozenset(credit)|{key}
