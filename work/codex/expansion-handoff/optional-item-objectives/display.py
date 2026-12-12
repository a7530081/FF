"""Read-only GetTodoArgs for the audited optional item branches. The host owns the snapshot."""
from dataclasses import dataclass
import json
from pathlib import Path

_BINDINGS=json.loads(Path(__file__).with_name("bindings.json").read_bytes())

@dataclass(frozen=True)
class Quantity:
    character: str
    signature: tuple
    count: int

@dataclass(frozen=True)
class Snapshot:
    character: str
    quest: int
    sequence: int
    slot: int
    seq_zero: int | None
    quantity: Quantity | None = None

def display(character,quest,sequence,slot,snapshot,*,enabled=False):
    if enabled is not True or not isinstance(snapshot,Snapshot) or type(character) is not str or not character:
        return None
    if any(type(x) is not int for x in (quest,slot,sequence,snapshot.quest,snapshot.slot,snapshot.sequence,snapshot.seq_zero)):
        return None
    if (character,quest,sequence,slot)!=(snapshot.character,snapshot.quest,snapshot.sequence,snapshot.slot):
        return None
    binding=_BINDINGS.get(str(quest),{}).get(str(slot))
    if binding is None or not (0<=sequence<=255 and 0<=snapshot.seq_zero<=255):
        return None
    if sequence==snapshot.seq_zero:
        return (0,0)
    result=snapshot.quantity
    if not isinstance(result,Quantity) or result.character!=character or type(result.count) is not int or result.count<0:
        return None
    signature=result.signature
    expected=binding["signature"]
    if type(signature) is not tuple or len(signature)!=len(expected):
        return None
    if any(type(x) is not type(y) or x!=y for x,y in zip(signature,expected)):
        return None
    return (result.count,*binding["tail"])
