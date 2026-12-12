#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using T=Reimagined.Runs.BattleTransition;
using R=Reimagined.Runs.RunService;

var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var plans=JsonSerializer.Deserialize<T.Plan[]>(File.ReadAllText("battles.json"))!;
int checks=0,denied=0,advanced=0,special=0,instances=0;
void Check(bool ok,string message){if(!ok)throw new InvalidDataException(message);checks++;}
foreach(var p in plans){
    Check(T.Find(p.Quest)==p,"compiled mismatch");
    bool ic=p.Family=="DIRECTOR_RESULT_ID_INSTANCE_CONTENT";
    if(ic)instances++;
    var log=new ClientQuestLog();
    log.Active.Add(p.Quest,new QuestProgress{Seq=p.Stage,Slot=0,AcceptJob=1});
    var source=rules.Catalog.Find(p.Quest)!;
    var protectedQuest=T.Protect(source,true);
    Check(ReferenceEquals(T.Protect(source),source),"not default off");
    var snapshot=JsonSerializer.Serialize(log);
    Check(!rules.Talk(log,protectedQuest,p.Target).Ok && !rules.Interact(log,protectedQuest,p.Target).Ok &&
        JsonSerializer.Serialize(log)==snapshot,"source interaction bypass "+p.Quest);
    var key=new R.RouteKey("offline","10",p.Quest,1);
    var look=p.Quest==67180?new T.Look(5010000,7,401,5859634,22,true,true,0,false):null;
    var good=new T.Event(key,p.Stage,p.Target,p.Scene,p.Family,p.Content,p.Cfc,p.Area,900+p.Quest,
        "confirm","win",true,true,true,false,true,true,ic?p.Content:null,look);
    var original=JsonSerializer.Serialize(log);
    void Reject(T.Event? e,T.Event? authority,bool enabled=true){
        Check(T.Apply(rules,log,key,e,_=>authority,enabled)==null && JsonSerializer.Serialize(log)==original,
              "bad result advanced "+p.Quest);denied++;
    }
    Reject(good,good,false);Reject(null,good);Reject(good,null);
    Reject(good,good with {Instance=good.Instance+1});
    Reject(good,good with {Key=key with {Attempt=2}});
    Reject(good,good with {Result="old"});
    foreach(var e in new[]{good with {Key=key with {Quest=-1}},good with {Stage=p.Next},
        good with {Target=-1},good with {Scene=-1},good with {Instance=0},good with {Confirmation="win"},
        good with {Family=ic?"DIRECTOR_RESULT_ID_QUEST_BATTLE_1":"DIRECTOR_RESULT_ID_INSTANCE_CONTENT"},
        good with {Content=p.Content+1},good with {Cfc=p.Cfc+1},good with {Area=p.Area+1},
        good with {Confirmed=false},good with {Dispatched=null},good with {Completed=false},
        good with {Active=false},good with {Cancelled=true},good with {Won=null},good with {Won=false},
        good with {DirectorArgument=ic?null:p.Content},good with {DirectorArgument=0}})Reject(e,e);
    if(look!=null){
        special++;
        foreach(var x in new T.Look?[]{null,look with {Slot=6},look with {Emote=0},look with {Inside=false},
            look with {Range=5859638},look with {Flag=true},look with {AL=1},look with {Active=null}}){
            var invalid=good with {Trigger=x};Reject(invalid,invalid);
        }
    }
    var result=T.Apply(rules,log,key,good,_=>good,true);
    Check(result?.Seq==p.Next && log.Active[p.Quest].Seq==p.Next && !log.Completed.Contains(p.Quest),
        $"transition {p.Quest}/{p.Stage} to {p.Next}");
    advanced++;
    original=JsonSerializer.Serialize(log);
    Reject(good,good);
}
Check(instances==29 && plans.Length==45,"family coverage");
Console.WriteLine(JsonSerializer.Serialize(new{checks,advanced,denied,special,instances}));
