import sys, sqlite3
con = sqlite3.connect('file:' + sys.argv[1] + '?mode=ro', uri=True)
print(con.execute("select kind, count(*) from entities group by kind order by 2 desc").fetchall()[:40])
print(con.execute("select role, count(*) from relations group by role order by 2 desc").fetchall()[:60])
for i in sys.argv[2:]:
    print('##', i)
    for r in con.execute("select e.key,e.kind,e.label,f.path,e.line from entities e join files f on f.id=e.file_id where e.entity_id=? limit 12", (i,)): print('  E', r)
    for pat in ('BNpcBase:' + i, 'LayoutInstance:' + i, 'Level:' + i):
        for r in con.execute("select r.src,r.dst,r.role,f.path,r.line from relations r join files f on f.id=r.file_id where r.src=? or r.dst=? limit 12", (pat, pat)): print('  R', r)
