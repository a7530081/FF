"""Static dependency sensitivity. Each bit is a separate what-if case, never a grant."""
from collections import defaultdict, deque


def evaluate(chain, aliases, sources):
    if not sources <= chain.keys():
        raise ValueError("unknown source")
    missing = sorted(chain.keys() - sources)
    # Bit zero is the unmodified graph. Each other bit enables exactly one
    # absent row. Intermediate unions never combine two separate scenarios.
    mask = (1 << (len(missing) + 1)) - 1
    allowed = {key: mask for key in sources}
    allowed.update({key: 1 << i for i, key in enumerate(missing, 1)})
    values = dict.fromkeys(chain, 0)
    waiting = defaultdict(set)
    requirements = {}
    for key, row in chain.items():
        if row['prevJoin'] not in ('any', 'all') or not set(row['prev']) <= chain.keys():
            raise ValueError('invalid dependency')
        groups = [{p} | (set(aliases.get(p, ())) & chain.keys()) for p in row['prev']]
        requirements[key] = groups
        for group in groups:
            for parent in group:
                waiting[parent].add(key)
    todo = deque(k for k in chain if not requirements[k])
    queued = set(todo)
    while todo:
        node = todo.popleft()
        queued.remove(node)
        groups = requirements[node]
        either = chain[node]['prevJoin'] == 'any' and bool(groups)
        active = 0 if either else mask
        for group in groups:
            satisfied = 0
            for parent in group:
                satisfied |= values[parent]
            if either:
                active |= satisfied
            else:
                active &= satisfied
        active &= allowed[node]
        if values[node] == active:
            continue
        values[node] = active
        for child in waiting[node]:
            if child not in queued:
                queued.add(child)
                todo.append(child)
    base = {k for k, v in values.items() if v & 1}
    gains = {k: set() for k in missing}
    for key in chain.keys() - base:
        flags = values[key]
        while flags:
            bit = flags & -flags
            gains[missing[bit.bit_length() - 2]].add(key)
            flags ^= bit
    return base, gains


def waves(chain, aliases, sources, base, reference=None):
    """Count parallel layers of absent rows, with free closure of registered rows."""
    seen = set(base)
    remaining = chain.keys() - sources
    bands = []

    def ready(key):
        row = chain[key]
        join = any if row['prevJoin'] == 'any' else all
        return not row['prev'] or join(
            p in seen or not seen.isdisjoint(aliases.get(p, ())) for p in row['prev'])

    while remaining:
        frontier = {k for k in remaining if ready(k)}
        if not frontier:
            break
        remaining -= frontier
        seen.update(frontier)
        before = len(seen)
        while newly := {k for k in sources - seen if ready(k)}:
            seen.update(newly)
        if reference and seen != reference(chain.keys() - remaining, chain, aliases):
            raise ValueError("layer closure differs")
        bands.append((len(frontier), len(seen) - before))
    if reference and seen != reference(set(chain), chain, aliases):
        raise ValueError("full closure differs")
    return dict(bands=bands, blocked_existing=len(sources - seen), blocked_missing=len(remaining))


def summary(chain, aliases, sources, categories, reference=None):
    base, gains = evaluate(chain, aliases, sources)
    if reference:
        if base != reference(sources, chain, aliases):
            raise ValueError("baseline differs")
        for key, observed in gains.items():
            if observed != reference(sources | {key}, chain, aliases) - base:
                raise ValueError(f"dependency change differs for {key}")
        print(f"Matched reference for baseline and {len(gains)} single-source cases.")
    labels = {i: name for name, group in categories.items() for i in group}
    cases = []
    covered = set()
    for key in sorted(gains, key=lambda i: (-len(gains[i]), i)):
        if not gains[key]:
            continue
        downstream = gains[key] & sources
        covered |= downstream
        cases.append(dict(id=key, category=labels[key], existing=sorted(downstream)))
    return dict(waves=waves(chain, aliases, sources, base, reference), registered=len(sources), linked=len(base), missing=len(gains),
                no_change=sum(not g for g in gains.values()), cases=cases,
                affected_existing=len(covered), remaining_existing=len(sources - base - covered))
