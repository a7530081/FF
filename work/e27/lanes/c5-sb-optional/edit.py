import re
p='build_c5_sb_optional.py'
s=open(p,encoding='utf8').read()
a=s.index('# ------------------------------------------------------------------ order')
b=s.index('# ------------------------------------------------------------------ served sets')
new='''# ------------------------------------------------------------------ set (Codex list as CLUE, every row re-read from the sheets)
qsheet = C.rd("Quest", want={"Name", "ClassJobLevel[0]", "JournalGenre", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "Expansion"})
jgsheet = C.rd("JournalGenre", schema=False, want={"Column3"})
story = {}
for f in glob.glob(str(ROOT / "data/story/quests/quests/*.json")):
    d = jl(f)
    story[d["id"]] = d
codex_inv = jl(ROOT / "work/codex/sb-base/optional-quests/inventory.json")
codex_new = {int(k): v for k, v in codex_inv["new"].items()}
msq = {k: v for k, v in qsheet.items() if v["Expansion"] == 2 and v["Name"]}
assert all(k in msq for k in codex_new), "a Codex id is not a named Expansion-2 Quest row"
JOB_IDS = sorted(k for k, v in codex_new.items() if v["group"] == "job")
slice_ids = sorted(k for k, v in codex_new.items() if v["group"] == "other")
prev = {k: [p for p in (qsheet[k]["PreviousQuest[0]"], qsheet[k]["PreviousQuest[1]"], qsheet[k]["PreviousQuest[2]"]) if p] for k in msq}
join = {k: story[k]["requirements"]["previousQuestJoinMeaning"] if k in story else None for k in msq}
okey = {}
N = len(slice_ids)

'''
s=s[:a]+new+s[b:]
s=s.replace('LANE = "x-sb-1"','LANE = "c5-sb-optional"')
open(p,'w',encoding='utf8',newline='\n').write(s)
