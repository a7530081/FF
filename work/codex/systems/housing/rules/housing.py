"""Single-owner domain model. Identity, inventory and geometry come from the caller."""
from dataclasses import dataclass, field
from math import isfinite


@dataclass
class Estate:
    owner: str
    plot: tuple
    location: str = "outside"
    furnishings: dict = field(default_factory=dict)

    @classmethod
    def claim(cls, actor, plot, vacant):
        if not actor or plot not in vacant:
            raise ValueError("Unavailable plot or owner")
        vacant.remove(plot)
        return cls(actor, plot)

    def travel(self, actor, destination):
        exits = {"outside": {"yard"}, "yard": {"outside", "inside"}, "inside": {"yard"}}
        if actor != self.owner or destination not in exits[self.location]:
            raise ValueError("Invalid transition")
        self.location = destination

    def place(self, actor, token, item, position, inventory, catalog, allowed):
        if actor != self.owner or self.location not in {"inside", "yard"}:
            raise ValueError("Outside owner placement area")
        if item not in catalog[self.location] or token in self.furnishings or inventory.get(item, 0) < 1:
            raise ValueError("Unavailable furniture")
        if len(position) != 4 or not all(isfinite(n) for n in position) or not allowed(self.plot, self.location, position):
            raise ValueError("Invalid placement")
        self.furnishings[token] = (self.location, item, tuple(position))
        inventory[item] -= 1

    def retrieve(self, actor, token, inventory):
        area, item, _ = self.furnishings[token]
        if actor != self.owner or area != self.location:
            raise ValueError("Inaccessible furniture")
        inventory[item] = inventory.get(item, 0) + 1
        del self.furnishings[token]
