"""Offline estate transactions. A caller supplies verified eligibility, price and storage limits."""
from dataclasses import dataclass, field
from housing import Estate

@dataclass
class EstateService:
    enabled: bool = False
    estates: dict = field(default_factory=dict)
    storage: dict = field(default_factory=dict)
    attendants: dict = field(default_factory=dict)

    def purchase(self, actor, plot, quote, purse, catalogue, eligible, available):
        if not self.enabled or not actor or not eligible or plot in self.estates:
            raise ValueError("purchase unavailable")
        if (not isinstance(plot,tuple) or len(plot)!=3 or plot not in available
                or plot[1:] not in catalogue):
            raise ValueError("unknown ward or occupied parcel")
        if type(quote) is not int or quote <= 0 or purse.get(actor,0) < quote:
            raise ValueError("invalid quote or balance")
        estate = Estate(actor,plot)
        purse[actor] -= quote
        available.remove(plot)
        self.estates[plot] = estate
        return estate

    def accessible(self, actor, plot):
        estate = self.estates.get(plot)
        if not self.enabled or not estate or estate.owner != actor or estate.location not in ("yard","inside"):
            raise ValueError("estate inaccessible")
        return estate

    def store(self, actor, plot, token, capacity):
        estate = self.accessible(actor,plot)
        held = self.storage.get((plot,estate.location),{})
        furniture = estate.furnishings.get(token)
        if not furniture or furniture[0] != estate.location or token in held or len(held) >= capacity:
            raise ValueError("item or storage unavailable")
        self.storage.setdefault((plot,estate.location),{})[token] = furniture[1]
        del estate.furnishings[token]

    def withdraw(self, actor, plot, token, inventory):
        estate = self.accessible(actor,plot)
        held = self.storage.get((plot,estate.location),{})
        if token not in held:
            raise ValueError("item not in this storage")
        item = held[token]
        inventory[item] = inventory.get(item,0) + 1
        del held[token]

    def assign_attendant(self, actor, plot, slot, permitted_slots, base, permitted_bases, service_authorized):
        self.accessible(actor,plot)
        if not service_authorized or slot not in permitted_slots or base not in permitted_bases or (plot,slot) in self.attendants:
            raise ValueError("attendant unavailable")
        self.attendants[plot,slot] = base

    def station_retainer(self, actor, plot, slot, permitted_slots, retainer, roster, pose, poses):
        estate = self.accessible(actor,plot)
        if (estate.location != "yard" or roster.get(retainer) != actor or pose not in poses
                or slot not in permitted_slots or (plot,slot) in self.attendants
                or any(isinstance(v,tuple) and v[:2] == ("retainer",retainer) for v in self.attendants.values())):
            raise ValueError("retainer cannot be stationed")
        self.attendants[plot,slot] = ("retainer",retainer,pose)

    def dismiss_retainer(self, actor, plot, slot, retainer):
        estate = self.accessible(actor,plot)
        current = self.attendants.get((plot,slot))
        if estate.location != "yard" or not isinstance(current,tuple) or current[:2] != ("retainer",retainer):
            raise ValueError("no matching yard retainer")
        del self.attendants[plot,slot]
