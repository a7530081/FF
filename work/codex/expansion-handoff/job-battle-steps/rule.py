"""Host-side read-only battle decisions. The caller owns the scene, session and progress."""
from copy import deepcopy

def protect(definitions, bindings, *, enabled=False):
    if enabled is not True:
        return definitions
    projected = deepcopy(definitions)
    guarded = set()
    for quest in projected["quests"]:
        q = quest["questId"]
        if q not in bindings:
            continue
        binding = bindings[q]
        step, = [s for s in quest["steps"] if s["seq"] == binding["sequence"]]
        actors = [x["enpcBaseId"] for x in step["targetEnpc"]]
        if step["type"] not in (binding["originalType"], "job-battle-entry") or actors != binding["targets"]:
            raise ValueError("review changed job battle stage")
        step["type"] = "job-battle-entry"
        guarded.add(q)
    if guarded != bindings.keys():
        raise ValueError("incomplete source definitions")
    return projected

def entry(bindings, quest, sequence, scene, answer, *, enabled=False):
    """Call only after the host has selected the native event scene for this character."""
    b = bindings.get(quest)
    if enabled is not True or b is None or (sequence,scene)!=(b["sequence"],b["scene"]) or answer is not True:
        return None
    return (quest, sequence, b["family"], b["content"])

def recognize(bindings, quest, sequence, active_instance, event_instance, family, first_arg, *, enabled=False):
    """The host binds both instance keys to this character. Returns no progression decision."""
    b = bindings.get(quest)
    if enabled is not True or b is None or (sequence,family)!=(b["sequence"],b["family"]):
        return False
    if not isinstance(active_instance,tuple) or len(active_instance)!=5 or active_instance != event_instance:
        return False
    if active_instance[:4] != (quest,sequence,family,b["content"]) or not isinstance(active_instance[4],str) or not active_instance[4]:
        return False
    return family=="DIRECTOR_RESULT_ID_QUEST_BATTLE_1" or (type(first_arg) is int and first_arg==b["content"])
