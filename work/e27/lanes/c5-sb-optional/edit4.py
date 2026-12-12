p='build_c5_sb_optional.py'
s=open(p,encoding='utf8').read()
s=s.replace('''        "capabilities": sorted(caps), "unservedCapabilities": unserved_caps,''','''        "rewardFeatures": {k: r["rewards"].get(k) for k in ("instanceContentUnlock", "systemRewards", "otherReward", "unlocks", "emote", "action", "generalActions", "gcTypeReward") if r["rewards"].get(k)},
        "rewardGil": r["rewards"]["gil"], "rewardExpFactor": r["rewards"]["expFactor"], "unexpandedLinkRewards": r["rewards"].get("unexpandedLinkRewards", []),
        "requirementCategory": r["requirements"]["classJobCategory"], "startClass": (r["requirements"].get("startClassVariant") or {}).get("classJobId"),
        "capabilities": sorted(caps), "unservedCapabilities": unserved_caps,''',1)
open(p,'w',encoding='utf8',newline='\n').write(s)
