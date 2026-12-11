# Read-only: silent-drop finder between the Python front and the .NET rules host, plus source stamps. Writes link_diff.json.
import re, json, os, hashlib, glob, time, collections
R = r'D:/Download/remake/'
F = R + 'work/original-client-run/'
front_files = [F + n for n in ('bridge_front.py', 'zone_c.py', 'e3_exp.py', 'event_flow.py', 'travel_flow.py', 'inventory_flow.py', 'flight_front.py', 'duty_flow.py', 'scene_flow.py')]
rules_files = sorted(glob.glob(R + 'src/Reimagined.OriginalFront/*.cs'))
def rd(p): return open(p, encoding='utf-8', errors='replace').read()
front_send = collections.defaultdict(set)
for p in front_files:
    s = rd(p)
    for m in re.finditer(r"""(?:link\.send|\.send_rules|rules\.append|step\.rules\.append|dict)\(\s*(?:\*\*\w+,\s*)?type\s*=\s*['"]([\w\-]+)['"]""", s):
        front_send[m.group(1)].add(os.path.basename(p))
    for m in re.finditer(r"""\{\s*['"]type['"]\s*:\s*['"]([\w\-]+)['"]""", s):
        front_send[m.group(1)].add(os.path.basename(p) + ' (dict literal)')
rules_cases = set()
rules_emit = collections.defaultdict(set)
for p in rules_files:
    s = rd(p)
    for m in re.finditer(r'case\s+((?:"[\w\-]+"\s*(?:or\s*)?)+)', s):
        rules_cases |= set(re.findall(r'"([\w\-]+)"', m.group(1)))
    for m in re.finditer(r'type\s*=\s*"([\w\-]+)"', s):
        rules_emit[m.group(1)].add(os.path.basename(p))
    for m in re.finditer(r'\["type"\]\s*=\s*"([\w\-]+)"', s):
        rules_emit[m.group(1)].add(os.path.basename(p) + ' (JsonObject)')
bf = rd(F + 'bridge_front.py')
r_handlers = set(x.replace('_', '-') for x in re.findall(r'def r_(\w+)\(', bf))
inline_rules = {'entered', 'zone', 'log', 'mode'}
res = dict(
    stamped=time.strftime('%Y-%m-%d %H:%M:%S'),
    sources={os.path.relpath(p, R).replace('\\', '/'): dict(mtime=time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(p))),
                                                         sha256=hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16])
             for p in front_files + rules_files + [R + 'Play-Original.ps1', F + 'lobby_b.py', F + 'chara_lobby.py', F + 'gauge_packets.py']},
    front_to_rules_not_in_rules_switch=sorted(t for t in front_send if t not in rules_cases),
    front_to_rules=sorted(front_send), rules_cases=sorted(rules_cases),
    rules_emit_without_front_handler=sorted(t for t in rules_emit if t not in r_handlers and t not in inline_rules),
    rules_emit={k: sorted(v) for k, v in rules_emit.items()}, front_r_handlers=sorted(r_handlers),
)
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'link_diff.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('front->rules not in a rules case:', res['front_to_rules_not_in_rules_switch'])
print('rules emit without r_ handler:', res['rules_emit_without_front_handler'])
print('front sends', res['front_to_rules']); print('rules cases', res['rules_cases'])
