"""Read one local front log on stdin. Emit only fixed labels and line numbers."""
import json
import re
import sys

REQUEST = re.compile(r'QB PROMPT CT 9003 slot (\d+) kind 10 qb 37 p4 \d+ -> session 0x10226 scene 2\b')
REPLY = re.compile(r'QB PROMPT reply \S+ \S+ \(slot (\d+) kind 10 qb 37 flag ')
ENTER = re.compile(r'QB enter QB37 territory 270 cfc 335\b')
READY = re.compile(r'QB FinishZoning in QB37 territory 270\b')


ABORT = re.compile(r'return status 0x[0-9a-f]+ for handler 0x10226 scene 2: client aborted\b')
UPDATE = re.compile(r'QUESTVARS slot \d+ quest (66207|66086) seq (0|1|255) vars ([0-9a-f]{12}) named ')
SCENE = re.compile(r'\bquest (66207|66086) seq (0|1|255): SceneRun over interaction actor ')


def _attempts(lines, timeline=None):
    attempt = None
    slot = None
    for n, line in enumerate(lines, 1):
        if timeline is not None:
            update = UPDATE.search(line)
            scene = SCENE.search(line)
            if update or scene:
                match = update or scene
                timeline.append(dict(line=n, quest=int(match[1]), seq=int(match[2]),
                                     event='update' if update else 'interaction'))
        if ABORT.search(line):
            if attempt and 'entry' not in attempt:
                attempt['client_abort'] = n
                attempt = None
            continue
        if 'QB ' not in line:
            continue
        if 'QB PROMPT CT 9003 slot ' in line and ' again for session ' not in line:
            attempt = None
            req = REQUEST.search(line)
            if req:
                slot = req[1]
                attempt = {'request': n}
                yield attempt
            elif re.search(r'QB PROMPT CT 9003 slot \d+ kind 10 qb 37\b', line):
                yield {'unmatched_request': n}
        elif 'QB enter ' in line:
            if not ENTER.search(line):
                if attempt and ('QB enter failed' in line or 'QB enter not zoned' in line):
                    attempt['entry_error'] = n
                attempt = None
                continue
            if not attempt or 'entry' in attempt or 'reply' not in attempt:
                attempt = {}
                yield attempt
            attempt['entry'] = n
        elif attempt:
            if 'entry' not in attempt:
                reply = REPLY.search(line)
                if reply and reply[1] == slot:
                    attempt.setdefault('reply', n)
                elif 'QB PROMPT check -> refused' in line or 'QB PROMPT Yes refused' in line:
                    attempt['refusal'] = n
                    attempt = None
                elif 'QB PROMPT no return ' in line or 'QB PROMPT unlock step 1 EventFinish handler 0x10226 ' in line:
                    attempt['timeout_or_unlock'] = n
                    attempt = None
            elif READY.search(line):
                attempt.setdefault('zone_ready', n)
            elif 'QB FinishZoning in QB' in line:
                attempt = None
            elif 'QB state ' in line:
                # State lines carry no quest id. Do not infer a win from them alone.
                if 'zone_ready' in attempt and re.search(r'QB state won outcome \S+ quest seq 255 \(director 0x80060025\)', line):
                    attempt['possible_win_seq255'] = n
                    attempt = None
                elif '(director 0x80060025)' in line and re.search(r'QB state (lost|abandoned)\b', line):
                    attempt['possible_loss_or_exit'] = n
                    attempt = None


def observe(lines):
    return list(_attempts(lines))


def session(lines):
    timeline = []
    attempts = list(_attempts(lines, timeline))
    return dict(quest=66086, live='OPEN', observations=attempts, timeline=timeline)


if __name__ == '__main__':
    print(json.dumps(session(sys.stdin)))
