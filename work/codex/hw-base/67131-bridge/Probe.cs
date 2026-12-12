#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using C=Reimagined.Runs.CloudBridge67131;
using L=Reimagined.Runs.CloudLookout67131;
using B=Reimagined.Runs.BattleTransition;
using S=Reimagined.Runs.SnowfieldReturn;
using K=Reimagined.Runs.RunService.RouteKey;
var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
int checks=0,denied=0,looks=0,wins=0,arrivals=0;
void Check(bool ok){if(!ok)throw new InvalidDataException("67131 case "+checks);checks++;}
foreach(int a in new[]{41,50})
foreach(int b in new[]{41,50}){
    var k=new K("test","10",67131,11);
    var log=new ClientQuestLog();
    var p=new QuestProgress{Seq=1,Slot=2,AcceptJob=1};
    log.Active.Add(67131,p);
    var one=new L.Receipt(new("test","10",11,67131,1,"first"),new(0,401,2005418,5857954,5936139),
        a,21,true,true,true,true,true,false);
    var two=new L.Receipt(new("test","10",11,67131,2,"second"),new(1,401,2005419,5857955,5936140),
        b,22,true,true,true,true,true,false);
    var win=new B.Event(k,3,1012366,6,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",104,395,455,123,
        "confirm","win",true,true,true,false,true,true,null,null);
    var back=new S.Visit(k,4,5020000,6,401,10189383,null,123,"win","arrive",true,true,true,true,false);
    var meeting=new C.Encounter(one,two,2,5857993,401,0,false,true,false,win);
    var ledger=new S.Ledger(win,back,false,true,true);
    L.Binding? binding=null;
    C.Observation? sight=null;
    C.Encounter? battle=meeting;
    S.Ledger? arrival=ledger;
    var h=new C.Host((key,s)=>key==k && s==p.Seq?binding:null,(key,s)=>key==k && s==p.Seq?sight:null,
        key=>key==k?battle:null,key=>key==k?arrival:null);
    string Snapshot()=>JsonSerializer.Serialize(log);
    var before=Snapshot();
    void Reject(Func<QuestEntry?> call){
        Check(call()==null && Snapshot()==before);denied++;
    }
    Check(C.Start(k,rules,log,h)==null && C.Start(k,rules,log,null,true)==null &&
        C.Start(k with {Quest=67124},rules,log,h,true)==null && Snapshot()==before);
    var route=C.Start(k,rules,log,h,true)!;
    Reject(()=>route.Look(two,true));
    Reject(()=>route.Win(win,true));
    Reject(()=>route.Return(back,true));
    foreach(var e in new[]{one,two}){
        var stage=e.Route.Stage;
        var expected=new L.Binding(e.Route,e.Target,e.Action,"proof-"+stage,true);
        var observation=new C.Observation(e,false,stage==1?null:one);
        binding=null;sight=observation;
        Reject(()=>route.Look(e,true));
        foreach(var bad in new[]{expected with {Verified=null},expected with {Action=91-e.Action},
            expected with {BindingId=""},expected with {Route=e.Route with {Attempt=1}},
            expected with {Target=stage==1?two.Target:one.Target}}){
            binding=bad;
            Reject(()=>route.Look(e,true));
        }
        binding=expected;
        foreach(var bad in new[]{observation with {Consumed=true},observation with {Current=e with {Serial=19}},
            observation with {Previous=stage==1?one:null}}){
            sight=bad;
            Reject(()=>route.Look(e,true));
        }
        foreach(var bad in new[]{e with {InReach=false},e with {Inside=null},e with {Dispatched=false},
            e with {Succeeded=null},e with {Cancelled=true},e with {Action=22},e with {Route=e.Route with {Owner="x"}},
            e with {Route=e.Route with {Actor="x"}},e with {Route=e.Route with {Attempt=7}},
            e with {Target=e.Target with {Level=e.Target.TodoArea}}}){
            sight=observation with {Current=bad};
            binding=expected with {Route=bad.Route,Target=bad.Target,Action=bad.Action};
            Reject(()=>route.Look(bad,true));
        }
        if(stage==2){
            sight=observation;
            binding=expected with {BindingId="proof-1"};
            Reject(()=>route.Look(e,true));
            foreach(var bad in new[]{e with {Serial=one.Serial},e with {Route=e.Route with {Operation=one.Route.Operation}}}){
                sight=observation with {Current=bad};
                binding=expected with {Route=bad.Route};
                Reject(()=>route.Look(bad,true));
            }
        }
        binding=expected;sight=observation;
        Reject(()=>route.Look(e));
        Check(route.Look(e,true)?.Seq==stage+1 && p.Seq==stage+1);looks++;
        before=Snapshot();
        Reject(()=>route.Look(e,true));
        Reject(()=>route.Return(back,true));
    }
    Check(C.Start(k,rules,log,h,true)==null);
    foreach(var bad in new[]{meeting with {Slot=1},meeting with {Level=0},meeting with {Area=455},
        meeting with {AL=null},meeting with {AL=1},meeting with {Bit1=true},meeting with {Bit1=null},
        meeting with {Allowed=false},meeting with {Consumed=null},meeting with {First=two},
        meeting with {Second=two with {Serial=44}},meeting with {Current=win with {Instance=4}}}){
        battle=bad;
        Reject(()=>route.Win(win,true));
    }
    foreach(var bad in new[]{win with {Confirmed=false},win with {Won=false},win with {Completed=false},
        win with {Cancelled=true},win with {Target=1012364},win with {Content=106},win with {Cfc=400},
        win with {Scene=5},win with {Area=401},win with {Result="first"},win with {Confirmation="second"},
        win with {DirectorArgument=104},win with {Key=k with {Attempt=2}}}){
        battle=meeting with {Current=bad};
        Reject(()=>route.Win(bad,true));
    }
    battle=meeting;
    Reject(()=>route.Win(win));
    Check(route.Win(win,true)?.Seq==4 && p.Seq==4);wins++;
    before=Snapshot();
    Reject(()=>route.Win(win,true));
    foreach(var bad in new[]{back with {Area=455},back with {Slot=5},back with {Marker=5936140},
        back with {SeqZero=0},back with {Listener=5010000},back with {Instance=124},back with {ResultId="old"},
        back with {Arrived=false},back with {Cancelled=true},back with {EventId="first"}}){
        arrival=ledger with {Current=bad};
        Reject(()=>route.Return(bad,true));
    }
    foreach(var bad in new[]{ledger with {Consumed=true},ledger with {AfterVictory=null},
        ledger with {RecordedWin=false},ledger with {Victory=win with {Confirmation="other"}}}){
        arrival=bad;
        Reject(()=>route.Return(back,true));
    }
    var other=back with {ResultId="other",Instance=999};
    arrival=ledger with {Current=other,Victory=win with {Result="other",Instance=999}};
    Reject(()=>route.Return(other,true));
    arrival=ledger;
    Reject(()=>route.Return(back));
    Check(route.Return(back,true)?.Seq==255 && p.Seq==255 && !log.Completed.Contains(67131));arrivals++;
    before=Snapshot();
    Reject(()=>route.Return(back,true));
    Reject(()=>route.Win(win,true));
    Reject(()=>route.Look(one,true));
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,looks,wins,arrivals}));
