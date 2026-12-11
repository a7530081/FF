import json,sys
sys.stdout.reconfigure(encoding='utf-8')
q=json.load(open('ge/queue.json',encoding='utf-8'))
ov=q[133:]
print(len(ov))
print(json.dumps([n.replace(' ','_') for n in ov[:130]],ensure_ascii=False,separators=(',',':')))
