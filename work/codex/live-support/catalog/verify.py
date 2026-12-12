from pathlib import Path
import sys,re,json,difflib,ast
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"targets"))
from replay import BASE,test,save,dump,blob
PATH="src/Reimagined.Runs/ClientQuests.cs"

def create():
    source=blob(PATH).decode("utf8")
    a="    public static QuestCatalog Load(string playableJsonPath)"
    b='            var req = q.GetProperty("requirements");'
    assert source.count(a)==source.count(b)==1
    code=source.replace(a,(HERE/"Filter.cs.in").read_text(encoding="utf8").rstrip()).replace(b,
        """            if(rejected!=null && StationIssue(q) is { } issue)
            {
                rejected(q.GetProperty("questId").GetInt32(),issue);
                continue;
            }
"""+b)
    changes=difflib.unified_diff(source.splitlines(True),code.splitlines(True),"a/"+PATH,"b/"+PATH,n=2)
    file=HERE/"filter.patch"
    save(file,"diff --git a/"+PATH+" b/"+PATH+"\n"+"".join(changes).replace("\n \n","\n\n"))
    return file

def main():
    front=blob("work/original-client-run/event_flow.py").decode("utf8")
    host=blob("src/Reimagined.OriginalFront/QuestHost.cs").decode("utf8")
    trial=json.loads(blob("data/original-client/quests/station-trial.json"))
    active=ast.literal_eval(re.search(r"(?m)^SUPPORTED_CAPABILITIES = (\{[^\n]+\})",front)[1])
    assert sorted(active)==sorted(trial["servedCapabilities"])==["cutscene","guild-join","hand-over","scene-zone-move"]
    assert '"abandon" when EventEnemiesOn' in host
    closed=set(trial["capabilitySwitch"])
    assert closed=={"quest-battle","eobj-interact","emote","event-enemies"} and not active & closed
    def setup(tree):
        data=json.loads(blob("data/original-client/quests/definitions-e25d.json"))
        defs={r["questId"]:r for r in data["quests"]}
        save(tree/"live.json",blob("data/original-client/quests/playable.json").decode("utf8"))
        def subset(file,ids):save(tree/file,dump(dict(quests=[defs[i] for i in ids])))
        ids=[66079,65843,65938,66039,66004]
        subset("mixed.json",ids)
        subset("inverted.json",ids[::-1])
        subset("duplicate.json",[66004,66004])
        subset("broken.json",[65843])
        subset("null-name.json",[66039])
        save(tree/"missing.json",'{"quests":[{"questId":66004}]}')
        save(tree/"bad.json",'{"quests":[')
    result=test(HERE,[create()],setup)
    assert result["skipped"]==2
    out=dict(base=BASE,enabled=False,live=False,result=result,closed=sorted(closed),
             abandonGuard="EventEnemiesOn",registered=False)
    save(HERE/"verified.json",dump(out))
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
