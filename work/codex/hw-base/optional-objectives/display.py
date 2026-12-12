"""Read two display arguments using a host-issued snapshot. There is no quest-log write operation."""
from dataclasses import dataclass
from .objective_args import objective_args


@dataclass(frozen=True)
class Snapshot:
    character: str
    quest: int
    sequence: int
    counters: dict
    seq_zero: int | None = None
    item_counts: dict | None = None


def display(character, quest, sequence, index, snapshot, *, enabled=False):
    if (enabled is not True or not isinstance(character,str) or not character.strip() or not isinstance(snapshot,Snapshot)
            or snapshot.character!=character or type(snapshot.quest) is not int or snapshot.quest!=quest
            or type(snapshot.sequence) is not int or snapshot.sequence!=sequence):
        return None
    return objective_args(quest,sequence,index,snapshot.counters,enabled=True,
                          seq_zero=snapshot.seq_zero,item_counts=snapshot.item_counts)

