"""Two visits to one territory. Observation checks only. Requires the sibling duty-return gate."""
from dataclasses import dataclass
from gate import Arrival, Result, returned


@dataclass(frozen=True)
class Visit:
    instance: int
    result_order: int
    arrival_order: int
    result: Result
    arrival: Arrival


def same_zone_pair(actor, attempt, quest, first, second, *, enabled=False):
    """Compare two separately confirmed visits. Orders come from a single host event stream."""
    if enabled is not True or type(quest) is not int or quest not in (70907,70481):
        return None
    for v in (first,second):
        if type(v) is not Visit or type(v.arrival) is not Arrival:
            return None
        if not all(type(k) is int and k>0 for k in (v.instance,v.result_order,v.arrival_order)):
            return None
    if first.instance==second.instance or first.arrival.seq_zero!=second.arrival.seq_zero:
        return None
    if not first.result_order<first.arrival_order<second.result_order<second.arrival_order:
        return False
    for stage,visit in [(3,first),(5,second)]:
        verdict=returned(actor,attempt,quest,stage,visit.instance,visit.result,visit.arrival,enabled=True)
        if verdict is not True:
            return verdict
    return first.arrival.territory==second.arrival.territory


def reentry(actor,attempt,quest,stage,observed_actor,observed_attempt,slot,source,level,territory,ui8al,
            *,enabled=False,seq_zero=None):
    """A separate source check. Returns (IsAcceptEvent, IsAnnounce). Never signals arrival."""
    if enabled is not True or any(type(n) is not int for n in
            (actor,attempt,quest,stage,observed_actor,observed_attempt,slot,source,level,territory,ui8al,seq_zero)):
        return None
    if actor<=0 or attempt<=0 or (actor,attempt)!=(observed_actor,observed_attempt):
        return None
    if stage not in (3,4,5) or not 0<=seq_zero<=255 or seq_zero==stage or not 0<=ui8al<=255:
        return None
    if quest==70907:
        expected=((22,31,33)[stage-3],2014847,11860629,1192)
    elif quest==70481:
        expected=((18,20,30)[stage-3],1048145,10416084,1191)
    else:
        return None
    if (slot,source,level,territory)!=expected:
        return None
    return ui8al<1,False
