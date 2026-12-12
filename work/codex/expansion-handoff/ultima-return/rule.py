"""Read-only projections of 70058's stage-seven IsAcceptEvent and IsAnnounce callbacks."""
from typing import NamedTuple


class EventView(NamedTuple):
    accept: bool | None
    announce: bool


def stage_seven(quest, sequence, base, *, kind=None, territory=None, flag1=None, enabled=False):
    if enabled is not True or any(type(x) is not int for x in (quest, sequence, base)):
        return None
    if quest != 70058 or sequence != 7 or base <= 0:
        return None
    if base != 5020000:
        return EventView(base in (1006669, 1006670, 2002544, 2012580, 1039201), base == 2012580)
    if type(kind) is not int:
        return EventView(None, True)
    if kind != 1:
        return EventView(True, True)
    if type(territory) is not int or territory <= 0:
        return EventView(None, True)
    if territory != 212:
        return EventView(False, True)
    return EventView(not flag1 if type(flag1) is bool else None, True)
