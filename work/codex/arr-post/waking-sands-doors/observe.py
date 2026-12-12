"""Offline comparison of trusted observations. Never opens a door or changes a quest."""
import json
from pathlib import Path

DATA=json.loads((Path(__file__).parent/"doors.json").read_bytes())


def match(quest,sequence,step,source,arrival,*,enabled=False):
    if enabled is not True or type(step) is not str or type(quest) is not int or type(sequence) is not int:
        return None
    if type(source) is not dict or type(arrival) is not dict:
        return None
    row=DATA["steps"].get(step)
    if not row or (row["quest"],row["seq"])!=(quest,sequence):
        return None
    for key in ("session","actor","event"):
        value=source.get(key)
        if type(value) is not str or not value.strip() or arrival.get(key)!=value:
            return None
    if source.get("allowed") is not True or arrival.get("confirmed") is not True:
        return None
    door=DATA["doors"][str(row["door"])]
    for actual,expected in ((source,dict(zone=door["from"],instance=door["instance"],base=row["door"],resolvedWarp=door["warp"])),
                            (arrival,dict(zone=door["to"],pop=door["pop"]))):
        if any(type(actual.get(k)) is not int or actual[k]!=v for k,v in expected.items()):
            return None
    start=source.get("order")
    end=arrival.get("order")
    if type(start) is not int or type(end) is not int or start<0 or start>=end:
        return None
    return dict(quest=quest,sequence=sequence,step=step,warp=door["warp"],arrival=door["pop"],
                sameZone=door["from"]==door["to"],questProgress=False)


class Observations:
    """Dedupe by the host's one-off interaction token within one observation run."""
    def __init__(self):
        self.used=set()

    def add(self,quest,sequence,step,source,arrival,*,enabled=False):
        result=match(quest,sequence,step,source,arrival,enabled=enabled)
        if result is None:
            return None
        key=tuple(source[k] for k in ("session","actor","event"))
        if key in self.used:
            return None
        self.used.add(key)
        return result
