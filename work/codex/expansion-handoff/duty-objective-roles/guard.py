"""Optional audit of host observations. Never emits a clear or infers a death."""
from dataclasses import dataclass
import json
from pathlib import Path

_INDEX={r["cfc"]:r for r in json.loads(Path(__file__).with_name("objectives.json").read_bytes())}


@dataclass(frozen=True)
class Session:
    actor: int
    attempt: int
    instance: int
    quest: int
    stage: int
    cfc: int
    content: int
    territory: int


@dataclass(frozen=True)
class Mark:
    session: Session
    todo: int
    sub: int
    text: int
    completed: bool


@dataclass(frozen=True)
class Death:
    session: Session
    name: int
    base: int
    defeated: bool


@dataclass(frozen=True)
class Clear:
    session: Session
    won: bool


def valid_session(s):
    return type(s) is Session and all(type(v) is int and v>0 for v in vars(s).values())


def agrees(expected,marks,death,clear,*,enabled=False):
    """True requires an independent win, a death and matching objective history. None means unknown."""
    if enabled is not True or not valid_session(expected):
        return None
    row=_INDEX.get(expected.cfc)
    if row is None or not row["candidate"]:
        return None
    if (expected.quest,expected.stage,expected.content,expected.territory)!=tuple(row["binding"]):
        return False
    if type(marks) not in (list,tuple) or type(death) is not Death or type(clear) is not Clear:
        return None
    if len(marks)!=len(row["texts"]):
        return False
    if any(type(m) is not Mark for m in marks):
        return None
    if any(not valid_session(e.session) or e.session!=expected for e in (*marks,death,clear)):
        return False
    if clear.won is not True or death.defeated is not True:
        return False
    for i,m in enumerate(marks):
        if any(type(n) is not int for n in (m.todo,m.sub,m.text)):
            return False
        if m.completed is not True or (m.todo,m.sub,m.text)!=(row["todo"],i,row["texts"][i]):
            return False
    return (type(death.name) is int and type(death.base) is int
            and [death.name,death.base]==row["candidate"])
