from effect_result_draft import ResultDraft
q=ResultDraft();target=(0x40000001,1)
q.schedule(target,501,80,100,1000,10,.6);q.schedule(target,502,0,100,1000,10,.1)
assert q.ready(10.59)==[]
r=q.ready(10.6);assert [p.sequence for p in r]==[501,502] and [p.hp for p in r]==[80,0]
q.schedule(target,503,0,100,1000,11,.6);q.cancel(target);assert q.ready(12)==[]
q.schedule((0x40000002,2),504,100,100,1000,12,0);assert q.ready(12)[0].sequence==504
for bad in (-1,float('nan'),float('inf')):
 try:q.schedule((1,1),1,1,10,1,1,bad)
 except ValueError:pass
 else:raise AssertionError('invalid delay accepted')
print('PASS draft: ordered same-target results / same sequence / death after impact / incarnation cancellation')
