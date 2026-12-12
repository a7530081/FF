"""Read-only review aid. Matching a key supplies no layer activation or spawn authority."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _rows():
    d=json.loads(Path(__file__).with_name("filters.json").read_bytes())
    return {(c,t,asset):tuple(keys) for c,t,asset,keys in d}


def candidates(cfc,territory,root_digest,*,enabled=False):
    if enabled is not True or type(cfc) is not int or type(territory) is not int or type(root_digest) is not str:
        return None
    return _rows().get((cfc,territory,root_digest))


def observed_key(cfc,territory,root_digest,key,*,enabled=False):
    keys=candidates(cfc,territory,root_digest,enabled=enabled)
    if keys is None or type(key) is not int or key<=0:
        return None
    return key in keys
