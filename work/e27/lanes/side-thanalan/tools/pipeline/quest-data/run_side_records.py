import sys, json
sys.path.insert(0, 'C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/st/qd')
sys.stdout.reconfigure(encoding='utf-8')
import build_quest_steps as B
ids = json.load(open('C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/st/ids.json'))
ctx = B.load_ctx()
rec = {}
for i in ids:
    try:
        rec[str(i)] = B.build_record(ctx, i, [{"group": "side", "name": "thanalan"}], None)
    except Exception as e:
        print("ERR", i, repr(e)); 
json.dump(rec, open('C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/st/records-side.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(rec))
