#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
const int egg=65917,cage=65939;
string group="data/original-client/quests/spawn-groups-e25d.json";
var book=QuestCatalog.Load("data/original-client/quests/field-only.json");
var jobs=JobData.LoadManifest("data/jobs");
int serial=0,checks=0,denied=0,orders=0,reloaded=0,trades=0;
Operation Op()=>new($"field-test-{++serial}","offline","10");
void Check(bool ok,string label){if(!ok)throw new InvalidDataException(label);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null,"unauthorized progress");denied++;}
R.FieldStation? now=null;
R.FieldTrigger? trigger=null;
var actors=new Dictionary<int,string>();
string file="disabled";
R Open(bool enabled=true)
{
    var svc=new R(jobs,Path.GetFullPath($"stations-{file}.json"));
    svc.AttachQuests(book);
    svc.AttachStationField(enabled?group:"absent.json",(o,a,q)=>now?.Quest==q?now:null,
        s=>s==now?trigger:null,(s,l)=>s==now?actors.GetValueOrDefault(l):null,enabled);
    return svc;
}
void Start(R svc,int id)
{
    svc.CreateCharacter(Op(),"GLA");
    svc.BeforeContactChain(Op(),id==65938?65933:id-1,10);
    Check(svc.QuestAccept(Op(),id,book.Find(id)!.IssuerNpc).Entry?.Seq==1,"accept "+id);
}
void Rows(R svc,params long[] expected)
{
    var desired=svc.QuestFieldSpawns(Op());
    Check(desired.Select(r=>r.LayoutInstanceId).Order().SequenceEqual(expected.Order()),"placements "+string.Join(",",expected));
    Check(desired.Select(r=>r.Key).Distinct().Count()==desired.Count,"distinct placement keys");
    foreach(var r in desired)
        if(r.QuestId!=65938)
            Check(r.QuestId==egg ? r.BNpcNameId==590 && r.BNpcBaseId==12 && r.Name=="北方兀鷲" && r.TerritoryId==148 :
                r.QuestId==cage && r.BNpcNameId==963 && r.BNpcBaseId==17 && r.Name=="炬光炸彈" && r.TerritoryId==138,"identity");
}
R.FieldStation Session(int q,int step,long attempt=1)=>new("offline","10",q,attempt,step,q==egg?148:138);
R.FieldTrigger Trigger(R.FieldStation s)=>s.Quest==egg?new(s,2001006,3838947,0,true,true,false,true)
    :new(s,2001261,3929797,3,true,true,false,true);
R.FieldDeath Death(R.FieldStation s,int row,long generation)
{
    string actor=$"qq{s.Quest}.{s.Stage}.{row}.{generation}";
    actors[row]=actor;
    return new(s,row,s.Quest==egg?12:17,s.Quest==egg?590:963,actor,true,true,true,
        s.Quest==egg?null:2000344,s.Quest==egg?null:1);
}
void BadDeaths(R svc,R.FieldDeath d)
{
    foreach(var bad in new[]{d with {Owned=false},d with {Defeated=null},d with {Credited=false},
        d with {Level=3929792},d with {Name=0},d with {Base=999},d with {Actor=d.Actor+"1"},
        d with {Session=d.Session with {Attempt=2}},d with {Session=d.Session with {Character="11"}},
        d with {Session=d.Session with {Territory=128}},d with {Session=d.Session with {Stage=255}}})
        No(svc.StationFieldKill(Op(),bad));
}
var a=Session(egg,1);
now=a;trigger=Trigger(a);
using(var svc=Open(false))
{
    Start(svc,egg);
    Rows(svc);
    No(svc.StationFieldKill(Op(),Death(a,3838969,10)));
    var single=svc.QuestKill(Op(),590).Single();
    Check(single.Seq==1 && single.Counters["UI8AL"]==1,"ordinary counted once in disabled control");
    bool reject=false;
    try{svc.AttachStationField("wrong.json",(_,_,_)=>null,_=>null,(_,_)=>null,true);}
    catch(InvalidDataException){reject=true;}
    Check(reject,"invalid placement file");
}
file="event";
using(var svc=Open())
{
    Start(svc,65938);
    Rows(svc,3927183);
    Check(svc.QuestKill(Op(),962).Count==0,"ordinary kill cannot clear K1");
    Check(svc.QuestEventEnemyKill(Op(),65938,3927183,962).Entry?.Seq==255,"K1 preserved");
    Rows(svc);
}
foreach(int first in new[]{3838969,3838970})
{
    file="egg-"+first;
    int second=first==3838969?3838970:3838969;
    var request=Op();
    var d=Death(a,first,31);
    now=a;trigger=null;
    using(var svc=Open())
    {
        Start(svc,egg);
        Rows(svc);
        No(svc.StationFieldKill(Op(),d));
        foreach(var bad in new[]{Trigger(a) with {Activated=null},Trigger(a) with {Interacted=false},
                Trigger(a) with {Level=3838969},Trigger(a) with {PriorFlag=true},Trigger(a) with {Slot=1},
                Trigger(a) with {Session=a with {Attempt=2}}})
        {trigger=bad;Rows(svc);}
        trigger=Trigger(a);
        Rows(svc,first,second);
        Check(svc.QuestKill(Op(),590).Count==0,"name-only credit");
        No(svc.QuestEventEnemyKill(Op(),egg,first,590));
        BadDeaths(svc,d);
        var ack=svc.StationFieldKill(request,d);
        Check(ack.Entry?.Seq==1 && ack.Entry.Counters["UI8AL"]==1 && ack.Entry.Vars[0]==1,"first counted");
        Rows(svc,second);
    }
    using(var svc=Open())
    {
        Rows(svc,second);reloaded++;
        Check(svc.StationFieldKill(request,d).Entry?.Counters["UI8AL"]==1,"exact retry");
        No(svc.StationFieldKill(Op(),d));
        No(svc.StationFieldKill(Op(),Death(a,first,32)));
        now=a with {Territory=128};Rows(svc);
        now=a;Rows(svc,second);
        Check(svc.StationFieldKill(Op(),Death(a,second,33)).Entry?.Seq==255,"second counted");
        Rows(svc);orders++;
    }
}
file="abandon";
using(var svc=Open())
{
    Start(svc,egg);
    var old=Death(a,3838969,101);
    Check(svc.StationFieldKill(Op(),old).Entry?.Seq==1,"partial");
    Check(svc.QuestAbandon(Op(),egg).Accepted,"abandon");
    Rows(svc);
    No(svc.StationFieldKill(Op(),old));
    now=a with {Attempt=3};
    Check(svc.QuestAccept(Op(),egg,1000741).Entry?.Seq==1,"reaccept");
    Rows(svc);
    trigger=Trigger(now);Rows(svc,3838969,3838970);
    No(svc.StationFieldKill(Op(),old));
    var fresh=Death(now,3838969,102);
    No(svc.StationFieldKill(Op(),old with {Session=now}));
    Check(svc.StationFieldKill(Op(),fresh).Entry?.Counters["UI8AL"]==1,"fresh");
}
file="lighthouse";
var s2=Session(cage,2);
var s3=Session(cage,3);
var s4=Session(cage,4);
var placed=new R.FieldCage(s2,2001260,3929792,2000343,1,true,true,true,false);
var hand=new R.FieldTrade(s4,1003246,3921240,5,11,2000344,1,1,false,true,1,false,true);
var place=Op();var pay=Op();
using(var svc=Open())
{
    Start(svc,cage);
    now=s2;trigger=null;
    No(svc.StationPlaceCage(Op(),placed));
    Check(svc.QuestTalk(Op(),cage,1003246).Entry?.Seq==2,"cage instruction");
    Rows(svc);
    Check(book.Find(cage)!.Step(2)!.TargetEobjs.SequenceEqual([2001260]),"one target");
    No(svc.QuestInteract(Op(),cage,2001260,3929792));
    foreach(var bad in new[]{placed with {Item=2000344},placed with {Object=2001261},
         placed with {Level=3929797},placed with {Cancelled=true},placed with {Used=null},
         placed with {Placed=false},placed with {BH=0},placed with {Dispatched=false}})
        No(svc.StationPlaceCage(Op(),bad));
    Check(svc.StationPlaceCage(place,placed).Entry?.Seq==3,"object placed");
    Check(svc.StationPlaceCage(place,placed).Accepted,"place retry");
    No(svc.StationPlaceCage(Op(),placed));
    now=s3;Rows(svc);
    trigger=Trigger(s3) with {Level=3929792};Rows(svc);
    trigger=Trigger(s3);Rows(svc,3929855);
    var bomb=Death(s3,3929855,60);
    BadDeaths(svc,bomb);
    No(svc.StationFieldKill(Op(),bomb with {ReceivedItem=null}));
    No(svc.StationFieldKill(Op(),bomb with {Count=2}));
    Check(svc.QuestKill(Op(),963).Count==0,"ambient");
    var ack=svc.StationFieldKill(Op(),bomb);
    Check(ack.Entry?.Seq==4 && ack.Entry.Counters["UI8BL"]==1,"confirmed event item");
    Rows(svc);
}
using(var svc=Open())
{
    now=s4;
    Rows(svc);reloaded++;
    No(svc.QuestHandOver(Op(),cage,1003246));
    No(svc.QuestTalk(Op(),cage,1003246));
    foreach(var bad in new[]{hand with {Item=2000343},hand with {BL=0},hand with {Count=2},hand with {Npc=1003245},
         hand with {Slot=0},hand with {Level=3929792},hand with {Scene=12},hand with {Result=null},hand with {Result=0},
         hand with {Cancelled=true},hand with {PriorFlag=true},hand with {EventInventory=false},hand with {Confirmed=false}})
        No(svc.StationTradeItem(Op(),bad));
    var ack=svc.StationTradeItem(pay,hand);
    Check(ack.Entry?.Seq==5 && !ack.Entry.Counters.ContainsKey("UI8BL"),"trade");trades++;
}
using(var svc=Open())
{
    Check(svc.StationTradeItem(pay,hand).Accepted,"trade retry");
    No(svc.StationTradeItem(Op(),hand));
    Check(svc.QuestTalk(Op(),cage,1003245).Entry?.Seq==255,"report");
    Rows(svc);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,orders,reloaded,trades}));
