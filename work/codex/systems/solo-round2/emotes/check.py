from native import ROOT,rows,require_blocked
from emotes import Emotes
import json
catalog=rows("Emote",["Name","UnlockLink","HasCancelEmote","ActionTimeline[0]"])
q=next(q for q in json.loads((ROOT/"data/original-client/quests/definitions-e25d.json").read_bytes())["quests"] if q["questId"]==66002)
step=next(s for s in q["steps"] if s["seq"]==1)
assert step["type"]=="use-emote" and step["emoteIds"]==[12]
target=step["targetEnpc"][0]["enpcBaseId"]
assert target==1002640 and catalog[12]["Name"]=="質疑"
s=Emotes(True)
require_blocked(lambda:Emotes().perform(12,catalog[12],set(),None))
require_blocked(lambda:s.perform(180,catalog[180],set(),None))
assert s.perform(180,catalog[180],{263},None)[0]==6237
play=lambda who:s.perform(12,catalog[12],set(),who,step,66002,1)
assert play(None)==(702,False) and play(99)==(702,False) and play(target)==(702,True) and play(target)==(702,False)
assert not s.cancel(catalog)
cancelable=next(k for k,v in catalog.items() if k and v["HasCancelEmote"] and not v["UnlockLink"])
s.perform(cancelable,catalog[cancelable],set(),None)
assert s.cancel(catalog) and not s.cancel(catalog)
print("PASS native ownership/timeline, actual 66002 target, duplicate and cancelability")
