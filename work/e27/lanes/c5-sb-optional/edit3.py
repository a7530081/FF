p='build_c5_sb_optional.py'
s=open(p,encoding='utf8').read()
s=s.replace('LANE = "c5-sb-optional"\n','''LANE = "c5-sb-optional"

# Reward rows with linkType 6 (QuestClassJobReward / BeastRankBonus subrow link) carry no itemId; the repo generator would raise KeyError.
# Keep such rows as link records (no item name is invented); everything else goes through the repo's own function unchanged.
_orig_rewards = B.sheet_names_for_rewards


def _rewards(ctx, q):
    rw = q["rewards"]
    links = [i for i in rw["items"] if "itemId" not in i]
    if links:
        q = dict(q, rewards=dict(rw, items=[i for i in rw["items"] if "itemId" in i]))
    out = _orig_rewards(ctx, q)
    out["unexpandedLinkRewards"] = [{"linkType": i.get("linkType"), "id": i.get("id"), "count": i.get("count"), "note": i.get("note")} for i in links]
    return out


B.sheet_names_for_rewards = _rewards
''',1)
s=s.replace('items=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["items"]],','items=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["items"]], unexpandedLinkRewards=r["rewards"].get("unexpandedLinkRewards", []),')
open(p,'w',encoding='utf8',newline='\n').write(s)
