import sys, json
ke = json.load(open('work/e25d/out/kill-evidence.json', encoding='utf-8'))
n=0
for r in ke['rows']:
    if r['decision'] in ('candidate','none'):
        n+=1
        if n<=6 or r['questId'] in (65855,66587,65792): print(json.dumps({k:v for k,v in r.items() if k not in ('pairs',)}, ensure_ascii=False)[:1500]); print()
