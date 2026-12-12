"""Static proposal. The caller supplies a verified catalog and an explicit set-row ID, never a phase guess."""


def trace_group(group, source_map):
    route=[]
    seen=set()
    while True:
        if source_map in seen:
            return "cycle",route
        seen.add(source_map)
        choices=[link for link in group if link["source"]==source_map]
        if len(choices)!=1:
            return "ambiguous" if choices else "missing",route
        link=choices[0]
        route.append(link)
        if not link["target"]:
            if len(route)==1:return "terminal-only",route
            if link["kind"]!="territory":return "terminal-"+link["kind"],route
            if not (link["mapMatches"] or link["territoryMatches"]):return "terminal-map",route
            return "linked",route
        if link["levelMap"]!=source_map:return "level-map",route
        if link["type"] not in (8,45) or not link["base"]:return "range",route
        source_map=link["target"]


def lookup(catalog,quest,set_row,source_map,territory,*,enabled=False):
    """Read-only evidence, not an event handler. Requires the observed map AND territory."""
    if enabled is not True or any(type(n) is not int or n<=0 for n in (quest,set_row,source_map,territory)):
        return None
    spec=catalog["sets"].get(str(set_row))
    if not spec or spec[0]!=quest:return None
    status,path=trace_group(catalog["groups"][str(spec[1])],source_map)
    if status!="linked" or path[0]["territory"]!=territory:return None
    first=path[0]
    dest=path[-1]["value"]
    leg=str(set_row)+"/"+str(first["sub"])
    return {"quest":quest,"set":set_row,"sourceLevel":first["value"],
            "sourceBase":first["base"],"name":first["name"],"sourceType":first["type"],
            "maps":tuple(m["source"] for m in path),"terminalValue":dest,
            "zones":tuple(m["territory"] for m in path[:-1])+(dest,),
            "otherZone":territory!=dest,
            "matchingWarpRows":tuple(first.get("warps",{}).get(str(dest),())) if len(path)==2 else (),
            "questBinding":catalog["bindings"].get(leg),
            "phase":"OPEN","teleport":"OPEN"}


def guard_66543(quest,sequence,actor,*,enabled=False):
    """Only the two registered callbacks, not a scene selector or consent decision."""
    if enabled is not True or any(type(x) is not int for x in (quest,sequence,actor)):
        return None
    if quest!=66543 or sequence!=255 or actor<=0:return None
    return {"accept":actor in (1003061,1000423),"announce":actor==1003061}
