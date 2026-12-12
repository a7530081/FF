"""Read-only GetTodoArgs for quest 69264, native slot 1. Inputs come from the host."""
from dataclasses import dataclass

@dataclass(frozen=True)
class CountResult:
    character: str
    item: int
    mode: str
    first_flag: bool
    second_flag: bool
    count: int

@dataclass(frozen=True)
class Snapshot:
    character: str
    quest: int
    sequence: int
    seq_zero: int | None
    quantity: CountResult | None = None

def display(character, quest, sequence, slot, snapshot, *, enabled=False):
    if enabled is not True or not isinstance(snapshot, Snapshot):
        return None
    if type(character) is not str or not character or character!=snapshot.character:
        return None
    if any(type(v) is not int for v in (quest,sequence,slot,snapshot.quest,snapshot.sequence,snapshot.seq_zero)):
        return None
    if quest!=69264 or slot!=1 or (quest,sequence)!=(snapshot.quest,snapshot.sequence):
        return None
    if not (0<=sequence<=255 and 0<=snapshot.seq_zero<=255):
        return None
    if sequence==snapshot.seq_zero:
        return (0,0)
    result=snapshot.quantity
    if not isinstance(result,CountResult) or result.character!=character or type(result.item) is not int or result.item!=5768:
        return None
    if result.mode!="NUM_OF_ITEMS_FILTER_NQ_OR_HQ" or result.first_flag is not False or result.second_flag is not True:
        return None
    if type(result.count) is not int or result.count<0:
        return None
    return (result.count,2,5768,False)
