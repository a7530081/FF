# local TC sheet cross-check (read-only): QuestBattle params, Level rows, BNpcName
import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/quest-data')
import common as C
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
qb=C.rd('QuestBattle'); name=C.rd('BNpcName',schema=False,want={'Column0'})
lvl=C.rd('Level')
out.write('Level rows %d keys %s\n'%(len(lvl),list(next(iter(lvl.values())).keys())))
for qbid in [int(x) for x in sys.argv[1].split(',')]:
    row=qb.get(qbid,{})
    ps=[(row[f"QuestBattleParams[{i}].ScriptInstruction"],row[f"QuestBattleParams[{i}].ScriptValue"]) for i in range(220) if row.get(f"QuestBattleParams[{i}].ScriptInstruction")]
    out.write('QB %d Quest=%s TimeLimit=%s LevelSync=%s Scene=%s nparams=%d\n'%(qbid,row.get('Quest'),row.get('TimeLimit'),row.get('LevelSync'),row.get('QuestBattleScene'),len(ps)))
    for n,v in ps:
        l=lvl.get(v)
        out.write('   %s=%s %s\n'%(n,v,('LEVEL type=%s obj=%s terr=%s'%(l.get('Type'),l.get('Object'),l.get('Territory')) if l else '')))
for nid in [int(x) for x in sys.argv[2].split(',')]:
    out.write('BNpcName %d = %s\n'%(nid,(name.get(nid) or {}).get('Column0')))
out.flush()
