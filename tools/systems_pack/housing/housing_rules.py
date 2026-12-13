"""Housing rules (single owner). Default-off: every entry point refuses unless OF_HOUSING=1.

Identity, inventory and geometry are supplied by the trusted host, never by the client.
Derived from work/codex/systems/housing/rules.patch (Codex pack, static evidence only).
Not registered anywhere; no caller exists in the front or the .NET host yet.
"""
import os
from dataclasses import dataclass, field
from math import isfinite

SWITCH = "OF_HOUSING"
_EXITS = {"outside": {"yard"}, "yard": {"outside", "inside"}, "inside": {"yard"}}


def enabled(env=None):
    return (os.environ if env is None else env).get(SWITCH) == "1"


def _gate(env):
    if not enabled(env):
        raise PermissionError(SWITCH + " is off")


@dataclass
class Estate:
    owner: str
    plot: tuple
    location: str = "outside"
    furnishings: dict = field(default_factory=dict)

    @classmethod
    def claim(cls, actor, plot, vacant, env=None):
        _gate(env)
        if not actor or plot not in vacant:
            raise ValueError("Unavailable plot or owner")
        vacant.remove(plot)
        return cls(actor, plot)

    def travel(self, actor, destination, env=None):
        _gate(env)
        if actor != self.owner or destination not in _EXITS[self.location]:
            raise ValueError("Invalid transition")
        self.location = destination

    def place(self, actor, token, item, position, inventory, catalog, allowed, env=None):
        _gate(env)
        if actor != self.owner or self.location not in {"inside", "yard"}:
            raise ValueError("Outside owner placement area")
        if item not in catalog[self.location] or token in self.furnishings or inventory.get(item, 0) < 1:
            raise ValueError("Unavailable furniture")
        if len(position) != 4 or not all(isfinite(n) for n in position) or not allowed(self.plot, self.location, position):
            raise ValueError("Invalid placement")
        self.furnishings[token] = (self.location, item, tuple(position))
        inventory[item] -= 1

    def retrieve(self, actor, token, inventory, env=None):
        _gate(env)
        area, item, _ = self.furnishings[token]
        if actor != self.owner or area != self.location:
            raise ValueError("Inaccessible furniture")
        inventory[item] = inventory.get(item, 0) + 1
        del self.furnishings[token]
