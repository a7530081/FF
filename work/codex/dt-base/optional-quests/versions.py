"""Separate row-level expansion membership, scenario chapter tags, and prerequisite lower bounds."""
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path


def audit(native, records):
    from routes import EXD, scan
    own = {q:r[0] for q,r in scan("ScenarioTree",[4])}
    native_routes = {q:int(m[1]) for q,image in own.items() if (m:=re.fullmatch(r"T_VER(7\d{2})_.+",image))}
    named = {q for q,(name,exp) in scan("Quest",[0,2]) if name and exp==5}
    route_tags = {q:v for q,v in native_routes.items() if q in named}
    assert len(route_tags)==125 and max(route_tags.values())==730
    assert not (records.keys() & own.keys())
    # Lower bounds follow the local prerequisite graph, never the reverse direction.
    # A newly published or later revised quest can point to an older prerequisite.
    prev = {q:([v[f"PreviousQuest[{i}]"] for i in range(3) if v[f"PreviousQuest[{i}]"]],v["PreviousQuestJoin"])
            for q,v in native.items()}
    lower = dict(route_tags)
    for _ in range(1+len(prev)):
        changed = False
        for q,(parents,join) in prev.items():
            if not parents:
                continue
            bounds = [lower.get(i,0) for i in parents]
            if len(parents)==1:
                bound=bounds[0]
            elif join==1:
                bound=max(bounds)
            elif join==2:
                bound=min(bounds)
            else:
                continue
            if bound>lower.get(q,0):
                lower[q]=bound
                changed=True
        if not changed:
            break
    else:
        raise ValueError("prerequisite bounds did not stabilize")
    for q,entry in records.items():
        parents,join=prev[q]
        entry["versionEvidence"]=dict(expansion=5,questRelease=None,scenarioImage=own.get(q),
            availableBy730=None,currentPrerequisiteChapterAtLeast=lower.get(q),previous=parents,previousJoin=join)
    return dict(firstReleaseKnown=0,availabilityBy730Proven=0,optionalWithoutOwnScenarioTag=len(records),
        prerequisiteBounds=Counter(str(lower.get(q,"OPEN")) for q in records),
        scenarioTags=Counter(str(v) for v in route_tags.values()),
        nativeHashes={f:sha256((EXD/f).read_bytes()).hexdigest() for f in ("Quest.exh","Quest_65536_tc.exd","ScenarioTree.exh")})

