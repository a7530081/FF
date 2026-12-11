"""Data-free check of QuestBattleRun.on_result (python -I -B test_quest_battle_result.py). Not a client test.

The rules host reads the boolean field 'won' of a battle-result quest-op (src/Reimagined.OriginalFront/QuestHost.cs, "battle-result").
A win must therefore carry won=True; otherwise the host counts it as a loss.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_flow as sf   # noqa: E402

OK = FAIL = 0


def check(c, msg):
    global OK, FAIL
    if c:
        OK += 1
    else:
        FAIL += 1
        print('FAIL', msg)


def active_run():
    run = sf.QuestBattleRun({'questBattleId': 53}, 65938, return_to={'territory': 130})
    run.phase = 'ACTIVE'   # enter() needs the full battle document; the result path does not
    return run


win = active_run().on_result('win')
check(len(win.rules) == 1, 'win sends exactly one rules message')
msg = win.rules[0] if win.rules else {}
check(msg.get('type') == 'quest-op' and msg.get('op') == 'battle-result', 'win sends a battle-result quest-op')
check(msg.get('won') is True, "win carries won=True (the field the rules host reads)")
check(msg.get('questId') == 65938 and msg.get('questBattleId') == 53, 'win names the quest and the battle')
check(win.travel and win.travel[0]['op'] == 'leave-quest-battle', 'win leaves the battle')

for other in ('lose', 'timeout', 'abandon'):
    st = active_run().on_result(other)
    check(not st.rules, '%s sends no rules message (the quest stays at its sequence)' % other)
    check(st.travel and st.travel[0]['op'] == 'leave-quest-battle', '%s leaves the battle' % other)

idle = sf.QuestBattleRun({'questBattleId': 53}, 65938)
st = idle.on_result('win')
check(not st.rules and not st.travel and idle.phase == 'IDLE', 'a result before the battle is active is ignored')

print('%d/%d' % (OK, OK + FAIL))
sys.exit(1 if FAIL else 0)
