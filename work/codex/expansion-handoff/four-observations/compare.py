"""Match observed identifiers only. Does not dispatch events or grant credit."""
def match(index,quest,field,observations):
    if field not in ("text","keys","cuts") or type(observations)!=list or not observations:return []
    if not all(type(x)==(int if field=="cuts" else str) for x in observations):return []
    def ordered(full):
        it=iter(full)
        return all(any(x==v for x in it) for v in observations)
    return [row["scene"] for row in index if row["quest"]==quest and ordered(row[field])]

def battle(events,enabled=False):
    if enabled is not True or type(events)!=list or len(events)!=4:return False
    start=events[0]
    if not isinstance(start,dict):return False
    same=("session","character","attempt","instance")
    if any(type(start.get(k))!=str or not start[k].strip() for k in same):return False
    expected=[
      dict(event="offer",stage=5,scene=16,zone=1026,actor=1041179,accepted=True),
      dict(event="enter",stage=5,cfc=798,zone=1013,content=5047),
      dict(event="result",stage=5,family="DIRECTOR_RESULT_ID_INSTANCE_CONTENT",arg1=5047,won=True),
      dict(event="return",stage=6,zone=351,slot=17)]
    for row,step in zip(events,expected):
        if type(row)!=dict or set(row)!=set(same)|set(step)|{"quest"}:return False
        if type(row["quest"])!=int or row["quest"]!=70000:return False
        if any(row[k]!=start[k] for k in same):return False
        if any(type(row[k])!=type(v) or row[k]!=v for k,v in step.items()):return False
    return True
