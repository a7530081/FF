"""Greedy planning estimates. No entry in a plan is a claim of quest completion."""


def marginal(groups):
    pending = {frozenset(keys): tuple(ids) for keys, ids in groups.items()}
    universe = [q for ids in pending.values() for q in ids]
    if not all(pending) or len(set(universe)) != len(universe):
        raise ValueError("invalid or duplicate planning input")
    chosen = set()
    batches = []
    while pending:
        def rank(extra):
            gain = sum(len(v) for k, v in pending.items() if k <= chosen | extra)
            return (-gain / len(extra), len(extra), sorted(extra))
        extra = min({k - chosen for k in pending}, key=rank)
        chosen.update(extra)
        ready = [k for k in pending if k <= chosen]
        ids = sorted(q for k in ready for q in pending.pop(k))
        batches.append(dict(addReasons=sorted(extra), potential=ids, count=len(ids)))
    if sorted(q for batch in batches for q in batch["potential"]) != sorted(universe):
        raise ValueError("coverage mismatch")
    return batches
