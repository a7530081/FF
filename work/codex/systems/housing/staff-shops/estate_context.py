"""Server-side context verification. Use while the host holds its housing/character transaction."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Interaction:
    actor: str
    estate: tuple
    area: str
    slot: int
    instance: int
    npc: int
    in_range: bool

def verify_context(world,actor,estate_id,slot,instance,expected_base,current_interaction):
    # current_interaction must be a trusted server snapshot, never the request payload.
    with world.lottery.lock, world._at(actor,estate_id,'staff-shop') as estate:
        if (estate.location!='inside' or world.service.attendants.get((estate_id,slot))!=expected_base
                or type(instance) is not int or instance<=0):
            raise ValueError('not at the assigned indoor staff member')
        actual=current_interaction(actor)
        if actual!=Interaction(actor,estate_id,'inside',slot,instance,expected_base,True):
            raise ValueError('interaction or distance changed')
        return actual
