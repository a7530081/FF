"""Unregistered interaction proposals. Pass only authoritative host objects, never client claims."""
import json
from pathlib import Path

ROWS = {int(k):r for k,r in json.loads(Path(__file__).with_name("checkpoints.json").read_bytes()).items()}


def placement(table,target,actor):
    if type(target) is not int or table.territory!=actor["territoryId"] or target!=((1<<32)|actor["levelRow"]):
        return False
    entry = table.resolve_target(target)
    return bool(entry and entry[0]=="npc" and entry[1].get("instanceId")==actor["levelRow"]
                and entry[1]["enpcBaseId"]==actor["enpcBaseId"])


def active(mirror,k):
    e = mirror.active.get(k)
    return bool(k not in mirror.completed and e and e["seq"]==255 and e.get("acceptJob")==mirror.job_id
                and type(mirror.job_id) is int and mirror.job_id in ROWS[k]["jobs"])


class Transit:
    """One synthetic 66543 transfer, tied to a single authoritative mirror and acceptance.
    Scene 3 can suggest a location. Only a distinct host-confirmed arrival can unlock a report.
    No movement, quest operations, default Yes, or side effects on a log are implemented here.
    """
    def __init__(self,mirror,character,acceptance):
        self.owner = (character,acceptance)
        self.mirror = mirror
        self.entry = mirror.active.get(66543)
        self.state = "ready"
        self.pending = None
        self.used = set()

    def bound(self,mirror,owner):
        return (mirror is self.mirror and owner==self.owner and all(type(x) is str and x for x in owner)
                and active(mirror,66543) and mirror.active.get(66543) is self.entry)

    def start(self,mirror,owner,table,target,event,*,enabled=False):
        if (enabled is not True or not self.bound(mirror,owner) or self.state!="ready"
                or type(event) is not str or not event or event in self.used
                or not placement(table,target,ROWS[66543]["bystander"])):
            return None
        self.pending = event
        self.used.add(event)
        self.state = "prompt"
        return 3

    def answer(self,mirror,owner,event,scene,status,yes,*,enabled=False):
        # yes is a host-decoded boolean. The original return carrier is unknown.
        if (enabled is not True or not self.bound(mirror,owner) or self.state!="prompt"
                or event!=self.pending or type(scene) is not int or scene!=3):
            return None
        if type(status) is not int or status!=0 or yes is not True:
            self.pending = None
            self.state = "ready"
            return None
        self.state = "awaiting-arrival"
        return (204,68,3884000)

    def arrival(self,mirror,owner,event,location,confirmed,*,enabled=False):
        if (enabled is not True or not self.bound(mirror,owner) or event!=self.pending
                or self.state!="awaiting-arrival" or confirmed is not True
                or location!=(204,68,3884000) or any(type(x) is not int for x in location)):
            return False
        self.state = "arrived"
        self.pending = None
        return True


def eligible(quest,table,mirror,target,*,transit=None,owner=None,enabled=False):
    if enabled is not True or type(quest) is not int or quest not in ROWS or quest in mirror.completed:
        return False
    row = ROWS[quest]
    if (type(mirror.job_id) is not int or mirror.job_id not in row["jobs"] or mirror.level<row["level"]
            or not set(row["previous"]).issubset(mirror.completed)):
        return False
    if quest not in mirror.active:
        return placement(table,target,row["issuer"])
    if not active(mirror,quest) or not placement(table,target,row["receiver"]):
        return False
    return quest!=66543 or (isinstance(transit,Transit) and transit.bound(mirror,owner) and transit.state=="arrived")


def permitted(quest,table,mirror,target,request,*,transit=None,owner=None,enabled=False):
    if not eligible(quest,table,mirror,target,transit=transit,owner=owner,enabled=enabled):
        return False
    if request.get("type")!="quest-op" or type(request.get("questId")) is not int or request["questId"]!=quest:
        return False
    report = quest in mirror.active
    if report and (type(request.get("choice")) is not int or request["choice"]!=0):
        return False
    return (request.get("op")==("complete" if report else "accept")
            and request.get("npc")==ROWS[quest]["receiver" if report else "issuer"]["enpcBaseId"])


def display(quest,mirror,index,seq_zero,*,enabled=False):
    # Local preview only. Never replace an unknown constant with SEQ_OFFER.
    if (enabled is not True or type(quest) is not int or quest not in ROWS or not active(mirror,quest)
            or type(index) is not int or index!=0 or type(seq_zero) is not int or not 0<=seq_zero<=255):
        return None
    values = mirror.active[quest].get("vars")
    if not values or type(values[0]) is not int or not 0<=values[0]<=255:
        return None
    n = (values[0]>>4 if ROWS[quest]["getter"]=="GetQuestUI8AH" else values[0]&15)
    return dict(args=[0 if seq_zero==255 else n,0],checked=False)
