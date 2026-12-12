"""Single-writer offline checkpoint for the reviewed action/item subset only."""
import json
from job_router import Position, Router


def transact(args, allowed, snapshot, active, subject, receipt, kind, data, *, enabled=False):
    # Caller atomically commits returned bytes with its authoritative quest position.
    if enabled is not True or kind not in ("action", "item") or active != subject:
        return snapshot, "ignored"
    if (active.quest, active.sequence, kind) not in allowed:
        return snapshot, "ignored"
    router = Router(*args, enabled=True)
    if router.capabilities.get((active.quest, active.sequence)) != {kind: "credit"}:
        return snapshot, "ignored"
    if snapshot is not None:
        doc = json.loads(snapshot)
        if doc["version"] != 1:
            raise ValueError("unsupported checkpoint")
        router.receipts.update(doc["receipts"])
        router.credit.update(Position(*row) for row in doc["credit"])
        for row, bits in doc["flags"]:
            router.flags[Position(*row)] = frozenset(bits)
    result = router.dispatch(active, subject, receipt, kind, data)
    def key(p):
        return (p.character, p.attempt, p.quest, p.sequence)
    doc = dict(version=1, receipts=sorted(router.receipts),
               credit=sorted(map(key, router.credit)),
               flags=sorted((key(p), sorted(bits)) for p, bits in router.flags.items() if bits))
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode(), result
