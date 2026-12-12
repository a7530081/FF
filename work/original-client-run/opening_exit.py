"""E26-cutflags part B, front side: the opening exit waits for the accept interaction's EventFinish (switch OF_OPENING_EXIT=1 together
with OF_OPENING=1, default off). ENGINEERING CHECK ONLY: nothing here was accepted by the client.

Protocol with the rules host (src/Reimagined.OriginalFront/OpeningExit.cs), three small steps, each safe when the other side has no switch:
  1. tag_rules: every quest-op accept this front sends gets "deferExit": true. A host without the switch ignores the key (checked byte
     for byte by the OriginalFront self-test) and moves the character at accept time as before.
  2. the host answers the accept with its normal quest-result and then, ONLY when it held the move back, one message
     {"type": "opening-exit", "state": "pending", "questId", "city", "popRange"}.
  3. on_host / after_step: when that message has arrived AND the quest's event is closed (its EventFinish is already on the wire), the
     front sends the command "opening exit ready" once; the host then sends the normal `zone` message. A front that never saw the
     host's message never sends the command, so a host without the switch never gets an unknown command.

The pending marker lives on the EventFlow object, so a zone change (bridge _events_reset drops the flow) forgets it. If the event never
closes (a scene that never returns) the command is not sent; the host repairs the location at the next login.

What this module does NOT do: it does not add scene 50 to any interaction. The accept scene of the seven 冒險者入門 quests is played by
intro_tour.py (OF_QUEST_INTRO=1), which sends the accept only after that scene returned; without that switch the quests are not offered.

No import-time side effects; the switches are read on every call; no data file is read.
"""
import os

SWITCH = 'OF_OPENING_EXIT'
OPENING = 'OF_OPENING'
DEFER_KEY = 'deferExit'
MESSAGE = 'opening-exit'
READY = 'opening exit ready'
ATTR = 'opening_exit_pending'


def on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1' and env.get(OPENING) == '1'


def tag(rule):
    """The rules message to send: a copy with the defer key for a quest-op accept, else the same object."""
    if on() and rule.get('type') == 'quest-op' and rule.get('op') == 'accept':
        return dict(rule, **{DEFER_KEY: True})
    return rule


def tag_rules(step):
    """Hook of bridge _events_apply, before the rules messages of `step` are sent."""
    if on() and step.rules:
        step.rules = [tag(r) for r in step.rules]


def _closed(flow, quest_id):
    return flow is None or quest_id not in getattr(flow, 'open', {})


def _send(bridge, quest_id, why):
    bridge.link.send(type='command', name=READY)
    bridge.L('OPENING exit: quest %s event is closed (%s): "%s" sent to the rules host' % (quest_id, why, READY))


def on_host(bridge, m):
    """The host's {"type": "opening-exit"} message (it comes right after the accept's quest-result)."""
    if not on():
        bridge.L('OPENING exit: host message %s ignored (%s / %s not set on the front)' % (m, SWITCH, OPENING))
        return
    if m.get('state') != 'pending':
        bridge.L('OPENING exit: unknown host state %r ignored' % (m.get('state'),))
        return
    q = m.get('questId')
    flow = getattr(bridge, 'evflow', None)
    bridge.L('OPENING exit: the host holds the move of quest %s to city %s (PopRange %s) until the accept event is finished'
             % (q, m.get('city'), m.get('popRange')))
    if _closed(flow, q):
        _send(bridge, q, 'EventFinish was in the step of the quest-result')
    else:
        setattr(flow, ATTR, q)


def after_step(bridge):
    """Hook at the end of bridge _events_apply (the step's packets are on the wire)."""
    if not on():
        return
    flow = getattr(bridge, 'evflow', None)
    q = getattr(flow, ATTR, None) if flow is not None else None
    if q is None or not _closed(flow, q):
        return
    setattr(flow, ATTR, None)
    _send(bridge, q, 'EventFinish sent in a later step')
