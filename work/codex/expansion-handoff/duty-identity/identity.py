"""Disabled read-only review filter. Never authorizes spawning, credit, or victory."""
from functools import lru_cache
import json
from pathlib import Path


@lru_cache(maxsize=1)
def _matches():
    return frozenset(tuple(r) for r in json.loads(Path(__file__).with_name("identities.json").read_bytes()))


def has_reference(cfc,territory,name,base,model,*,enabled=False):
    """True only identifies a corroborated review candidate. Unknown and omitted pairs return None."""
    key=(cfc,territory,name,base,model)
    if enabled is not True or any(type(x) is not int or x<0 for x in key):
        return None
    return True if key in _matches() else None
