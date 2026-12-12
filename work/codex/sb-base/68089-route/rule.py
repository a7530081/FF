"""Read-only host observations, never mutate a character, complete a duty or move an actor."""
from pathlib import Path
import json

SPEC=json.loads(Path(__file__).with_name("stages.json").read_bytes())
DUTIES={r["sequence"]:r for r in SPEC["duties"]}
AREAS={r["sequence"]:r["territory"] for r in SPEC["areas"]}


def supported(quest,seq,enabled):
    return enabled is True and type(quest) is int and quest==68089 and type(seq) is int and 1<=seq<=5


def director(quest,seq,family,content,flag1,*,enabled=False):
    """Projection of the positive and negative IsAcceptDirectorResult branches."""
    if not supported(quest,seq,enabled) or type(family) is not str or type(content) is not int:
        return None
    if seq not in DUTIES or family!="DIRECTOR_RESULT_ID_INSTANCE_CONTENT" or content!=DUTIES[seq]["content"]:
        return False
    return not flag1 if type(flag1) is bool else None


def event(quest,seq,source,*,kind=None,zone=None,ui8al=None,flag1=None,enabled=False):
    """Return (IsAcceptEvent, IsAnnounce) for stages 1-5. Player territory events only."""
    if not supported(quest,seq,enabled) or type(source) is not int or source<=0:return None
    if seq in DUTIES and source==5010000:return True,True
    if seq in AREAS and source==5020000:
        if type(kind) is not int or kind!=1 or type(zone) is not int or zone<=0:return None
        if zone!=AREAS[seq]:return False,True
        return (not flag1,True) if type(flag1) is bool else None
    if seq==1 and source in SPEC["companions1"]:return True,False
    if seq in (2,3) and source==1023616:
        if seq==2:return True,False
        return (ui8al==0,False) if type(ui8al) is int and 0<=ui8al<=255 else None
    if seq==5:
        if source==1020356:
            if type(ui8al) is not int or not 0<=ui8al<=255:return None
            if ui8al>=1:return False,False
            return (not flag1,not flag1) if type(flag1) is bool else None
        if source in SPEC["companions5"]:return True,False
    return False,False


def gate(quest,seq,actor,attempt,record,*,enabled=False):
    """Conservative candidate gate for a single stage. Trusted host values, no automatic progression.
    The host owns expiry, replay protection, next-stage writes and session lifecycle.
    """
    if not supported(quest,seq,enabled):return None
    if type(record) is not dict or any(type(v) is not int or v<=0 for v in (actor,attempt)):return None
    common=dict(quest=quest,sequence=seq,actor=actor,attempt=attempt)
    if any(type(record.get(k)) is not int or record[k]!=v for k,v in common.items()):return False
    flag=record.get("flag1")
    if seq in DUTIES:
        d=DUTIES[seq]
        if set(record)!=set(common)|{"flag1","registered","entered","result","cleared","family","content"}:
            return False
        if record["cleared"] is not True:return False
        if director(quest,seq,record["family"],record["content"],flag,enabled=True) is not True:return False
        # Independently observed tickets from registration, actual load and result.
        expected=common|{"cfc":d["cfc"],"territory":d["territory"]}
        ticket=record["registered"]
        if type(ticket) is not dict or type(ticket.get("instance")) is not int or ticket["instance"]<=0:return False
        expected["instance"]=ticket["instance"]
        for phase in ("registered","entered","result"):
            held=record[phase]
            if type(held) is not dict or any(type(v) is not int for v in held.values()) or held!=expected:
                return False
        return True
    if seq in AREAS:
        if set(record)!=set(common)|{"kind","source","zone","flag1","observedAreaEvent"}:return False
        return (record["observedAreaEvent"] is True and record["source"]==5020000 and
                event(quest,seq,record["source"],kind=record["kind"],zone=record["zone"],
                      flag1=flag,enabled=True)==(True,True))
    if set(record)!=set(common)|{"source","zone","layout","flag1","ui8al","scene","talkCompleted"}:return False
    if any(type(record[k]) is not int for k in ("source","zone","layout","scene")):return False
    return (record["talkCompleted"] is True and
            (record["source"],record["zone"],record["layout"],record["scene"])==(1020356,621,6870785,16)
            and event(quest,seq,record["source"],ui8al=record["ui8al"],flag1=flag,enabled=True)==(True,True))
