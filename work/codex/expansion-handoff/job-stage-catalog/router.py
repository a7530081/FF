"""Offline adapter for trusted host events. Construct one router per serialized world worker."""
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Position:
    character: str
    attempt: str
    quest: int
    sequence: int


class Router:
    def __init__(self, stages, actions, items, battles, locations, rules, *, enabled=False):
        self.enabled = enabled
        self.actions, self.items, self.battles = actions, items, battles
        self.action_rule, self.item_rule, self.battle_rule = rules
        self.capabilities = {(s["quest"], s["sequence"]): {} for s in stages}
        if len(self.capabilities) != len(stages):
            raise ValueError("duplicate catalog stage")
        for r in actions:
            self.capabilities[r["quest"], r["sequence"]]["action"] = "credit"
        for r in items:
            mode = "guard" if r["mode"] == "use-guard-only" else "credit"
            self.capabilities[r["quest"], r["seq"]]["item"] = mode
        for quest, r in battles.items():
            self.capabilities[quest, r["sequence"]]["battle"] = "guard"
        for r in locations:
            self.capabilities[r["quest"], r["seq"]]["location"] = "guard"
        self.receipts = set()
        self.credit = set()
        self.flags = defaultdict(frozenset)
        self.instances = {}

    def dispatch(self, active, subject, receipt, kind, data):
        """active comes from the host log; subject and globally unique receipt come from its effect bus."""
        if (self.enabled is not True or active != subject or not active.character or not active.attempt
                or not isinstance(receipt, str) or not receipt or receipt in self.receipts or subject in self.credit):
            return "ignored"
        q, s = subject.quest, subject.sequence
        caps = self.capabilities.get((q, s), {})
        family = "battle" if kind in ("battle-entry", "battle-result") else kind
        if family not in caps:
            return "ignored"
        # A receipt belongs to the first matching host event, including an unsuccessful native predicate.
        self.receipts.add(receipt)
        flags = self.flags.get(subject, frozenset())
        if kind == "location":
            # Host calls JobLocationGate.Allows for this exact character, sequence and placement.
            binding = (data.get("character"), data.get("attempt"), data.get("quest"), data.get("seq"))
            current = (subject.character, subject.attempt, q, s)
            return "guard" if binding == current and data["permitted"] is True else "ignored"
        if kind == "battle-entry":
            prefix = self.battle_rule.entry(self.battles, q, s, data["scene"], data["answer"], enabled=True)
            instance = data["instance"]
            if prefix is None or not isinstance(instance, str) or not instance or instance in self.instances:
                return "ignored"
            self.instances[instance] = (subject, (*prefix, instance))
            return "guard"
        if kind == "battle-result":
            bound = self.instances.get(data["instance"])
            if bound is None or bound[0] != subject:
                return "ignored"
            valid = self.battle_rule.recognize(self.battles, q, s, bound[1], data["eventInstance"],
                                               data["family"], data["arg"], enabled=True)
            return "guard" if valid else "ignored"
        if kind == "action":
            outcome = self.action_rule.record(self.actions, q, s, data["target"], data["action"], flags,
                                              enabled=True, resolved_effect=data["resolved"],
                                              check_action_match=data.get("match"))
            if outcome is None:
                return "ignored"
            self.flags[subject], complete = outcome
            if not complete:
                return "partial"
        elif kind == "item":
            args = self.items, q, s, data["target"], data["offered"], data["holdings"], data["flags"]
            if self.item_rule.inspect(*args, enabled=True) is None:
                return "ignored"
            if self.item_rule.finish(*args, frozenset(), enabled=True, confirmed=data["confirmed"]) is None:
                return "guard"
        else:
            return "ignored"
        if len(caps) != 1:
            return "joint-condition-open"
        self.credit.add(subject)
        return "credit"

