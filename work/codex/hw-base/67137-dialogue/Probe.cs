#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using T=Reimagined.Runs.BattleTransition;
using S=Reimagined.Runs.SnowfieldReturn;
using D=Reimagined.Runs.RaubahnDialogue;

var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var key=new R.RouteKey("offline","10",67137,9);
var log=new ClientQuestLog();
log.Active.Add(67137,new QuestProgress{Seq=1,Slot=0,AcceptJob=1});
var plan=T.Find(67137)!;
int checks=0,denied=0,talks=0,returns=0;
void Check(bool ok){if(!ok)throw new InvalidDataException($"check {checks}");checks++;}
var win=new T.Event(key,1,1013028,8,plan.Family,106,400,460,555,"ask","won",true,true,true,false,true,true,null,null);
var keys=JsonSerializer.Deserialize<Dictionary<string,string[]>>(File.ReadAllText("lines.json"))!;
var cast=new D.Cast(5889540,5855011,1013070,5852818,1013024,1011896,1008181,1010832,1012450,true);
D.Receipt Arrive(int stage,string id,string previous,int scene,int[] films)
{
    var p=S.Find(67137,stage)!;
    var e=new S.Visit(key,stage,5020000,p.Slot,p.Area,p.Marker,0,555,"won",id,true,true,true,true,false);
    return new(key,stage,555,"won",id,previous,scene,films,true,true,true,new S.Ledger(win,e,false,true,true),null);
}
D.Receipt[] route=[
    Arrive(2,"east","won",15,[801,802]),
    new(key,3,555,"won","report","east",16,[],true,true,null,null,
        new D.Talk(1013071,5855012,145,13,0,false,true,true,true,false,keys["16"],cast)),
    new(key,4,555,"won","orders","report",19,[],true,true,null,null,
        new D.Talk(1013031,5855113,145,16,0,false,true,true,true,false,keys["19"],null)),
    Arrive(5,"sands","orders",26,[803])
];
var before=JsonSerializer.Serialize(log);
var lost=win with {Won=false};
Check(T.Apply(rules,log,key,lost,_=>lost,true)==null && JsonSerializer.Serialize(log)==before);
Check(T.Apply(rules,log,key,win,_=>win,true)?.Seq==2);
foreach(var e in route)
{
    int stage=e.Stage;
    var s=new D.Snapshot(win,route.Take(stage-2).ToArray(),e,true,true,false,true);
    var old=JsonSerializer.Serialize(log);
    void Reject(D.Snapshot? x,string? id=null)
    {
        Check(D.Apply(rules,log,key,stage,id??e.EventId,_=>x,true)==null && JsonSerializer.Serialize(log)==old);
        denied++;
    }
    void Wrong(D.Receipt v)=>Reject(s with {Current=v},v.EventId);
    Check(D.Apply(rules,log,key,stage,e.EventId,_=>s)==null && JsonSerializer.Serialize(log)==old);
    Reject(null);Reject(s,"unrelated");
    foreach(var bad in new[]{s with {Consumed=true},s with {Ordered=null},s with {CommittedHistory=false},
        s with {RecordedVictory=null},s with {Victory=lost},s with {Victory=win with {Instance=777}},
        s with {Victory=win with {Result="earlier"}},s with {History=[..s.History,e]}})Reject(bad);
    foreach(var bad in new[]{e with {Key=key with {Actor="other"}},e with {Key=key with {Attempt=8}},
        e with {Instance=777},e with {Stage=0},e with {PreviousId="older"},e with {Result="old"},
        e with {Scene=33},e with {EventId="ask"},e with {EventId="won"},e with {EventId=" "},
        e with {Dispatched=null},e with {SceneReturned=false}})Wrong(bad);
    if(stage>2)
    {
        Reject(s with {History=[]});
        Reject(s with {History=[s.History[0] with {Instance=556},..s.History.Skip(1)]});
        Wrong(e with {EventId="east"});
    }
    if(e.Dialogue is {} t)
    {
        foreach(var bad in new[]{t with {AL=1},t with {AL=null},t with {Bit1=true},t with {Bit1=null},
            t with {InRange=null},t with {Finished=false},t with {Cancelled=true},t with {Accepted=null},
            t with {TextKeys=[]},t with {TextKeys=t.TextKeys.Reverse().ToArray()},t with {Slot=0},
            t with {Npc=1013028},t with {LevelRow=5852835},t with {Area=212},
            t with {Actors=cast with {Verified=false}}})Wrong(e with {Dialogue=bad});
        Wrong(e with {Dialogue=null});Wrong(e with {Arrival=route[0].Arrival});
        Wrong(e with {Movies=[800]});Wrong(e with {MovieProof=true});
        if(stage==3)Wrong(e with {Dialogue=t with {Actors=null}});
    }
    else
    {
        var l=e.Arrival!;
        var a=l.Current;
        foreach(var bad in new[]{a with {Marker=0},a with {Slot=0},a with {Listener=5010000},
            a with {SeqZero=null},a with {Area=460},a with {EventId="old"},a with {Instance=556},
            a with {Active=false},a with {Accepted=null},a with {Finished=null},a with {Arrived=false},
            a with {Cancelled=true}})Wrong(e with {Arrival=l with {Current=bad}});
        Wrong(e with {Arrival=l with {Consumed=true}});Wrong(e with {Arrival=null});
        Wrong(e with {MovieProof=null});Wrong(e with {Movies=[800]});
        Wrong(e with {Dialogue=route[1].Dialogue});
        if(stage==5)
        {
            Reject(s with {History=[route[0],route[2],route[1]]});
            Reject(s with {History=[route[0],route[1] with {Scene=19},route[2]]});
            Reject(s with {History=[route[0],route[1],route[2] with {Dialogue=route[2].Dialogue! with {Bit1=true}}]});
            Wrong(e with {Arrival=route[0].Arrival});
        }
    }
    Check(D.Apply(rules,log,key,stage,e.EventId,_=>s,true)?.Seq==(stage==5?255:stage+1));
    if(e.Arrival!=null) returns++; else talks++;
    old=JsonSerializer.Serialize(log);
    Reject(s);
}
Check(log.Active[67137].Seq==255 && !log.Completed.Contains(67137));
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,talks,returns,stage=log.Active[67137].Seq}));
