p='build_c5_sb_optional.py'
s=open(p,encoding='utf8').read()
# tags function
s=s.replace('''terr_use = collections.defaultdict''','''RAID_GENRES = {21, 23, 24, 102}   # genre names verbatim from the sheet: 歐米茄時空狹縫, 重返伊瓦利斯, 四聖獸奇譚, 天之御柱 (raid / alliance / trial chains)


def tags_of(qid, r, caps):
    t = []
    rf = r["rewards"]
    g = qsheet[qid]["JournalGenre"]
    if g in RAID_GENRES:
        t.append("raid-alliance-chain")
    if rf.get("instanceContentUnlock") or any(u.get("kind") == "instance" for u in rf.get("unlocks") or []):
        t.append("instance-unlock")
    if rf.get("emote"):
        t.append("emote-unlock")
    if any(u.get("kind") == "system" for u in rf.get("unlocks") or []) or rf.get("otherReward"):
        t.append("system-unlock")
    if g == 75:
        t.append("beast-tribe")
    if any(s["type"] == "deliver-item" or "deliver-item" in (s.get("alsoTypes") or []) for s in r["steps"] if s.get("seq") is not None):
        t.append("delivery")
    if r["requirements"]["classJobCategory"]["name"] == "能工巧匠 大地使者":
        t.append("crafter-gatherer-category")
    if not t:
        t.append("side-quest")
    return t


terr_use = collections.defaultdict''',1)
s=s.replace('''    not_registered.append({"questId": q, "name": r["name"], "station": pos, "blockerKinds": kinds,''','''    inventory[-1]["tags"] = tags_of(q, r, caps)
    not_registered.append({"questId": q, "name": r["name"], "station": pos, "tags": inventory[-1]["tags"], "blockerKinds": kinds,''',1)
open(p,'w',encoding='utf8',newline='\n').write(s)
