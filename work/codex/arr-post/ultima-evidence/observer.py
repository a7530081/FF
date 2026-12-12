"""Offline, caller-supplied observations only. No quest writes or suggested warp target."""
from solo_session import SoloSessions
from ultima import accepts_actor5
from ultima_return import EventView, stage_seven


def stage_six(quest, sequence, base, *, ui8al=None, flag1=None, enabled=False):
    if enabled is not True or any(type(v) is not int for v in (quest,sequence,base)):
        return None
    if quest!=70058 or sequence!=6 or base<=0:
        return None
    if base==1039201:
        if type(ui8al) is not int or not 0<=ui8al<=255 or (ui8al==0 and type(flag1) is not bool):
            return None
        ok=accepts_actor5(quest=quest,sequence=sequence,actor=base,ui8al=ui8al,bit1=flag1,enabled=True)
        return EventView(ok,ok)
    return EventView(base in (1006669,1006670,2002544,2012580),base==2012580)


def manual_exit(zone, layout, base, event, to_zone, pop, *, enabled=False):
    fields=(zone,layout,base,event,to_zone,pop)
    if enabled is not True or any(type(x) is not int for x in fields):
        return None
    return fields in ((1053,9164251,2011729,131468,147,9164270),
                      (1053,9164253,2011739,131469,147,9164270))


def observe(events, *, ttl, enabled=False):
    """Check a contiguous trusted attempt through the first post-duty load.
    The recorded outcome and sequence are independent observations, not predictions.
    """
    if enabled is not True or type(ttl) is not int or ttl<=0 or type(events) is not list:
        return None
    phases=(
        ("source","sequence zone actor level classLevel ui8al flag1"),
        ("scene","scene content"),
        ("answer","yes"),
        ("arrival","cfc zone instance"),
        ("result","sequence cfc zone instance family content outcome"),
        ("firstOutside","fromZone fromInstance zone sequence flag1"),
    )
    if len(events)!=len(phases):
        return None
    tick=0
    prior=-1
    session=SoloSessions(enabled=True,clock=lambda:tick)
    for i,((name,extra),e) in enumerate(zip(phases,events)):
        keys={"character","attempt","quest","tick","phase","ordinal"}|set(extra.split())
        if type(e) is not dict or e.keys()!=keys or e["phase"]!=name:
            return None
        for k,v in e.items():
            if k in ("yes","flag1"):
                if type(v) is not bool:return None
            elif k in ("phase","family","outcome"):
                if type(v) is not str or not v.strip():return None
            elif type(v) is not int or v<0:return None
        tick=e["tick"]
        if e["ordinal"]!=i or tick<prior or e["quest"]!=70058:return None
        prior=tick
        ident=(e["character"],e["attempt"])
        if i==0:
            key=ident
            deadline=tick+ttl
            view=stage_six(70058,e["sequence"],e["actor"],ui8al=e["ui8al"],flag1=e["flag1"],enabled=True)
            if view!=EventView(True,True):return None
            valid=session.source(*key,70058,e["sequence"],e["zone"],e["actor"],e["level"],e["classLevel"],ttl=ttl)
        elif ident!=key or tick>=deadline:
            return None
        elif i==1:
            valid=session.scene(*key,70058,e["scene"],e["content"])
        elif i==2:
            valid=e["yes"] and session.answer(*key,True)
        elif i==3:
            instance=e["instance"]
            valid=session.arrival(*key,e["cfc"],e["zone"],instance)
        elif i==4:
            outcome=e["outcome"]
            valid=session.result(*key,70058,e["sequence"],e["cfc"],e["zone"],e["instance"],e["family"],e["content"])
        else:
            if (e["fromZone"],e["fromInstance"])!=(1052,instance) or e["zone"] in (0,1052):
                return None
            if e["sequence"]>255:return None
            view=stage_seven(70058,e["sequence"],5020000,kind=1,territory=e["zone"],flag1=e["flag1"],enabled=True)
            return dict(recordedOutcome=outcome,observedZone=e["zone"],observedSequence=e["sequence"],
                        ifStageSevenAreaEvent=view,progression="OPEN")
        if not valid:return None
    return None
