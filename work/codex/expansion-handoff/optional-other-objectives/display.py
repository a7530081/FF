"""The host supplies this character's observed state. Returns only the callback's displayed values."""
from dataclasses import dataclass
import json
from pathlib import Path


_TABLE=json.loads(Path(__file__).with_name("rows.json").read_bytes())


@dataclass(frozen=True)
class Snapshot:
    character: str
    quest: int
    sequence: int
    counters: dict
    seq_zero: int | None = None
    daily_supply_returns: tuple | None = None
    custom_counts: tuple | None = None


def display(character,quest,sequence,index,snapshot,*,enabled=False):
    if (enabled is not True or not isinstance(snapshot,Snapshot) or not isinstance(character,str) or not character.strip()
            or snapshot.character!=character or type(quest) is not int or type(sequence) is not int or type(index) is not int
            or type(snapshot.quest) is not int or type(snapshot.sequence) is not int
            or (snapshot.quest,snapshot.sequence)!=(quest,sequence) or not 0<=sequence<=255):
        return None
    row=_TABLE.get(str(quest),{}).get(str(index))
    if row is None:return None
    kind=row["kind"]
    if kind=="always-zero-pair":
        return 0,0
    if type(snapshot.seq_zero) is not int or not 0<=snapshot.seq_zero<=255:
        return None
    if sequence==snapshot.seq_zero:
        return 0,0

    def counter(field,maximum):
        v=snapshot.counters.get(field) if isinstance(snapshot.counters,dict) else None
        return v if type(v) is int and 0<=v<=maximum else None

    if kind=="threshold":
        value=counter("AH",15)
        return None if value is None else (value,row["below"] if value<row["threshold"] else 0)
    if kind=="counter-gate":
        low=counter("AL",15)
        value=counter(row["field"],15)
        if low is None or value is None:return None
        return (0 if low<1 and value>=1 else value),1
    if kind=="daily-supply":
        value=counter("UI16A",65535)
        tail=snapshot.daily_supply_returns
        if value is None or type(tail) is not tuple or any(type(v) is not int for v in tail):
            return None
        return (value,*tail)
    if kind=="custom-count":
        pair=snapshot.custom_counts
        if type(pair) is not tuple or len(pair)!=2 or any(type(v) is not int or v<0 for v in pair):
            return None
        current,total=pair
        return current,0 if current==total else total
    return None

