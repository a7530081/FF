# E19: item use table (TC Item -> ItemAction) for HP/MP potions (ItemAction Type 847/848) and food (844). Read-only over the local TC sheets.
import sys, json, collections
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
ia = read_sheet(EXD, 'ItemAction', SCH).rows
items = read_sheet(EXD, 'Item', SCH).rows
types = collections.Counter()
out = {}
for iid, r in items.items():
    a = r.get('ItemAction') or 0
    if not a or a not in ia: continue
    row = ia[a]; t = row['Column0']; types[t] += 1
    if t not in (847, 848, 844): continue
    nq = [row['Column%d' % k] for k in (1, 2, 3)]; hq = [row['Column%d' % k] for k in (10, 11, 12)]
    out[str(iid)] = dict(name=r.get('Name'), itemAction=a, type=t, nq=nq, hq=hq, recastSeconds=r.get('Cooldowns') or 0, canBeHq=bool(r.get('CanBeHq')))
json.dump(dict(_source='TC Item (ItemAction, Cooldowns, Name) + ItemAction (Column0 Type; Column1..3 NQ data; Column10..12 HQ data); work/e19/gen_item_actions.py',
               _types={'847': 'HP potion: data0 = % of max HP, data1 = cap', '848': 'MP potion (same layout, INFERRED)', '844': 'food: data0 = Status (48 進食), data1 = ItemFood row, data2 = seconds'},
               items=out), open('D:/Download/remake/data/original-client/items/item-actions.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), types.most_common(8))
print({k: v for k, v in out.items() if k in ('4551', '4552', '4650', '4555')})
