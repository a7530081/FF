"""Offline, unregistered proposal. Inputs are trusted host observations, never client claims."""
from typing import NamedTuple


class Attempt(NamedTuple):
    owner: str
    character: str
    acceptance: str
    quest: int


class Receipt(NamedTuple):
    attempt: Attempt
    key: str
    kind: str
    seq: int
    scene: int
    npc: int
    level: int
    territory: int
    items: tuple = ()  # sorted (EventItem ID, quantity)
    reference: str = ""
    accepted: bool = True


class Candidate(NamedTuple):
    spent: frozenset
    shown: tuple  # (display counter, item id, quantity); no character or quest mutation


# Match the independent native extraction in evidence.py. Each source is
# (scene, NPC, Level, territory, EventItem, collection field, finish field).
TERMS={
    67189:(1,((4,1000691,1170781,133,2001798,"UI8BL","UI8BH"),
              (9,1000692,1170796,133,2001799,"UI8CH","UI8BL")),
           (1012398,5859940,132),11,12,13),
    68816:(2,((7,1027232,7788925,819,2002527,"UI8CH","UI8BH"),
              (9,1027226,7788917,819,2002528,"UI8CL","UI8BL"),
              (10,1027224,7789110,819,2002529,"UI8DH","UI8CH")),
           (1028925,7919037,819),14,15,15)
}


def valid(actor):
    return (isinstance(actor,Attempt) and type(actor.quest) is int and actor.quest in TERMS and
            all(type(k) is str and k.strip() for k in actor[:3]))


def consistent(actor,rows):
    if not valid(actor) or not isinstance(rows,tuple):return False
    for event in rows:
        if (not isinstance(event,Receipt) or not valid(event.attempt) or event.attempt!=actor or
            event.accepted is not True or type(event.key) is not str or not event.key.strip() or
            type(event.reference) is not str or type(event.kind) is not str or
            not all(type(v) is int for v in event[3:8]) or type(event.items) is not tuple or
            not all(type(pair) is tuple and len(pair)==2 and all(type(v) is int for v in pair)
                    for pair in event.items)):
            return False
    return len({actor.acceptance,*[r.key for r in rows]})==1+len(rows)


def acquired(actor,receipts):
    if not consistent(actor,receipts):return False
    seq,terms,*_=TERMS[actor.quest]
    if len(receipts)!=2*len(terms):return False
    for scene,npc,level,territory,item,_,_ in terms:
        occurrence=(seq,scene,npc,level,territory)
        talks=[e for e in receipts if e.kind=="talk-ended" and e[3:8]==occurrence and not e.items and not e.reference]
        if len(talks)!=1:return False
        issue=[e for e in receipts if e.kind=="issued" and e[3:8]==occurrence and
               e.items==((item,1),) and e.reference==talks[0].key]
        if len(issue)!=1:return False
    return True


def preview(actor,seq,receipts,*,enabled=False):
    # Require independent issuance before displaying the full set. Never copy UI8 values across stages.
    if enabled is not True or type(seq) is not int or not acquired(actor,receipts):return None
    start,terms,*_=TERMS[actor.quest]
    if seq not in (start,255):return None
    return tuple((late if seq==255 else early,item,1) for _,_,_,_,item,early,late in terms)


def propose(actor,seq,receipts,transaction,spent,*,enabled=False):
    # Only a complete, currently valid transaction enters this predicate. The host must revoke
    # abandoned attempts and cancelled trades. No debit, award or stage progression is performed here.
    if (enabled is not True or type(seq) is not int or seq!=255 or not acquired(actor,receipts) or
        type(spent) is not frozenset or type(transaction) is not tuple or len(transaction)!=4):
        return None
    rows=receipts+transaction
    if not consistent(actor,rows):return None
    keys=frozenset((actor.acceptance,*(e.key for e in rows)))
    if spent & keys:return None
    _,terms,endpoint,trade,reward,complete=TERMS[actor.quest]
    selection,reply,finished,debit=transaction
    payment=tuple(sorted((t[4],1) for t in terms))
    expected=(("event-trade-result-1",trade,payment,actor.acceptance),
              ("reward-confirmed",reward,(),selection.key),
              ("completion-observed",complete,(),reply.key),
              ("debit-confirmed",trade,payment,selection.key))
    for event,(kind,scene,items,reference) in zip(transaction,expected,strict=True):
        if event[2:10]!=(kind,255,scene,*endpoint,items,reference):return None
    return Candidate(spent|keys,preview(actor,seq,receipts,enabled=True))
