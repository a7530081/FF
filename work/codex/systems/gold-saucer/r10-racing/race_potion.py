"""Offline proposal for confirmed use of native race item 1 by a single runner."""
from dataclasses import dataclass, replace
from fractions import Fraction

RECOVERY_BONUS = {41: 50, 42: 65, 43: 80}

@dataclass(frozen=True)
class Racer:
    race: str
    bird: int
    pickup: str
    held: int
    stamina: Fraction
    maximum: Fraction
    # None means the host could not resolve recovery modifiers at this instant.
    recovery_abilities: tuple[int, ...] | None

@dataclass(frozen=True)
class UsedItem:
    race: str
    bird: int
    pickup: str
    item: int
    confirmed: bool

def apply_potion(racer, event, *, enabled=False):
    """Returns a new state only for an accepted use and a quantitatively resolved recovery."""
    if enabled is not True or event.confirmed is not True or not racer.race or not racer.pickup:
        return None
    if type(racer.bird) is not int or racer.bird<=0 or type(event.bird) is not int:
        return None
    if (event.race,event.bird,event.pickup)!=(racer.race,racer.bird,racer.pickup):
        return None
    if type(event.item) is not int or type(racer.held) is not int or event.item!=1 or racer.held!=1:
        return None
    if type(racer.maximum) not in (int,Fraction) or type(racer.stamina) not in (int,Fraction):
        return None
    if racer.maximum<=0 or not 0<=racer.stamina<racer.maximum:
        return None
    modifiers=racer.recovery_abilities
    if not isinstance(modifiers,tuple) or len(modifiers)>1:
        return None
    if modifiers and (type(modifiers[0]) is not int or modifiers[0] not in RECOVERY_BONUS):
        return None
    bonus=RECOVERY_BONUS[modifiers[0]] if modifiers else 0
    restored=Fraction(racer.maximum)*(100+bonus)/1000
    # No evidence establishes whether a near/full runner can consume this item or how overheal rounds.
    if racer.stamina+restored>racer.maximum:
        return None
    return replace(racer,stamina=racer.stamina+restored,held=0,pickup="")
