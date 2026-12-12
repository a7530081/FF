p='build_c5_sb_optional.py'
s=open(p,encoding='utf8').read()
s=s.replace('"genre": GENRES[qsheet[q]["JournalGenre"]], "previous": pv, "previousJoin": join[q], "scenarioOrderKey": okey[q],',
 '"genre": jgsheet[qsheet[q]["JournalGenre"]]["Column3"], "genreId": qsheet[q]["JournalGenre"], "previous": pv, "previousJoin": join[q], "codexGroup": codex_new[q]["group"],')
s=s.replace('groups=["msq:stormblood"]','groups=["optional:stormblood"]')
a=s.index('# 68004 proposal')
b=s.index('head = {')
s=s[:a]+'proposal = None\n\n'+s[b:]
a=s.index('    scope={"expansion"')
b=s.index('    served={')
s=s[:a]+'''    scope={"expansion": "紅蓮解放者 (Stormblood) named non-main quests", "rule": "work/codex/sb-base/optional-quests/inventory.json new[] with group=other (CLUE list); each id re-read from the Quest sheet (Expansion 2, named). group=job rows are left to the job lanes.",
           "total": N, "ids": slice_ids, "codexJobGroupLeftOut": JOB_IDS,
           "externalPrevious": sorted({p for k in slice_ids for p in prev[k] if p not in codex_new})},
'''+s[b:]
s=s.replace('    proposals=[proposal],\n','    proposals=[],\n')
s=s.replace('"merge=["nothing','"merge=["nothing')
s=s.replace('print("slice", SIZE, "of", N,','print("set", N,')
open(p,'w',encoding='utf8',newline='\n').write(s)
