#nullable enable
using System.Reflection;
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
var root="data/original-client/quests/complete.json";
var catalog=QuestCatalog.Load(Path.GetFullPath(root));
using var book=JsonDocument.Parse(File.ReadAllBytes(root));
var keys=book.RootElement.GetProperty("quests").EnumerateArray().Select(q=>q.GetProperty("questId").GetInt32()).ToArray();
if(keys.Distinct().Count()!=keys.Length || keys.Any(id=>catalog.Find(id)==null))
    throw new InvalidDataException("catalog mismatch");
var methods=typeof(R).GetMethods(BindingFlags.Public|BindingFlags.Instance|BindingFlags.DeclaredOnly);
var switches=methods.SelectMany(m=>m.GetParameters().Where(p=>p.Name=="enabled" && p.ParameterType==typeof(bool)).Select(p=>(m,p))).ToArray();
var bad=switches.Where(x=>x.p.HasDefaultValue && x.p.DefaultValue is not false).Select(x=>x.m.Name).ToArray();
if(bad.Length>0)throw new InvalidDataException("unexpected enabled defaults "+string.Join(",",bad));
foreach(var type in new[]{"RouteKey","SceneActor","SceneVisit","WalkOffer","LunarPairPath","FortProofRoutePath"})
    if(typeof(R).GetNestedType(type,BindingFlags.Public|BindingFlags.NonPublic)==null)throw new InvalidDataException("missing "+type);
var replays=new Dictionary<string,JsonElement>();
replays["67124"]=JsonSerializer.Deserialize<JsonElement>(Suite67124.Test.Replay());
replays["67131"]=JsonSerializer.Deserialize<JsonElement>(Suite67131.Test.Replay());
replays["67137"]=JsonSerializer.Deserialize<JsonElement>(Suite67137.Test.Replay());
replays["67180"]=JsonSerializer.Deserialize<JsonElement>(Suite67180.Test.Replay());
replays["67193"]=JsonSerializer.Deserialize<JsonElement>(Suite67193.Test.Replay());
replays["67203"]=JsonSerializer.Deserialize<JsonElement>(Suite67203.Test.Replay());
Console.WriteLine(JsonSerializer.Serialize(new{replays,quests=keys.Length,gates=switches.Length,explicitOnly=switches.Count(x=>!x.p.HasDefaultValue),unsafeDefaults=bad.Length,methods=methods.Length}));

namespace Suite67124 {
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

public static class Test {public static string Replay(){
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;

void Check(bool test,string name){if(!test)throw new Exception(name);checks++;}
int serial=0,retries=0;
void Test(bool missing,bool expired){
    var k=new R.RouteKey("offline","10",67124,++serial);
    var file=Path.GetFullPath($"trail-{serial}.json");
    Operation Op()=>new($"t{++n}",k.Owner,k.Actor);
    var ev=new BattleTransition.Event(k,1,2005408,3,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",111,416,479,500,
        "confirm","victory",true,true,true,false,true,true,null,null);
    var a=new SnowfieldReturn.Visit(k,2,5020000,6,397,5856598,0,500,"victory","back",true,true,true,true,false);
    BattleTransition.Event? current=ev;
    SnowfieldReturn.Ledger? ledger=new(ev,a,false,true,true);
    R.Chain67124? chain=null;
    R.RouteLedger? route=null;
    R Open(){
        var r=new R(jobs,file);
        r.AttachItems(items,starter);r.AttachQuests(book);
        r.AttachRouteLedger((o,c,q)=>route);r.Attach67124(x=>x==k?chain:null);
        r.AttachEvents67124(x=>current,x=>ledger);
        return r;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),missing?67122:67123,50);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(!r.QuestAccept(Op(),67125,1012348).Accepted,"early successor");
    }
    var start=new R.Trace67124(k,0,"accept",1012344,5856592,397,null,true,true,true,true,false,true,0,1,0,false,true,null,null,null,null,null);
    var fight=new R.Trace67124(k,1,"victory",2005408,5856593,397,1,true,true,true,true,false,true,3,3,0,false,true,null,null,null,ev,null);
    var back=new R.Trace67124(k,2,"back",5020000,5856598,397,6,true,true,true,true,false,true,8,9,null,null,null,792,null,null,null,a);
    var end=new R.Trace67124(k,255,"reward",1012348,5856624,397,7,true,true,true,true,false,true,10,10,null,null,true,null,true,true,null,null);
    foreach(var e in new[]{start,fight,back,end}){
        var s=e.Stage;
        R.Chain67124 Bind(R.Trace67124 x)=>new(s==0?x:start,s==1?x:s>1?fight:null,s==2?x:s>2?back:null,s==255?x:null);
        route=new(k,s,null,null,null);
        chain=Bind(e);
        var op=new Operation(e.Id,k.Owner,k.Actor);
        void No(QuestOutcome result){
            Check(!result.Accepted && !result.Cleared && result.Reward==null && result.Entry==null,"credited "+s);denied++;
        }
        using(var r=Open()){
            byte[] Before()=>File.ReadAllBytes(file);
            var before=Before();
            No(r.Visit67124(op,k,s));No(r.Visit67124(op,k with {Attempt=0},s,true));
            No(r.Visit67124(op,k with {Actor="11"},s,true));
            chain=null;No(r.Visit67124(op,k,s,true));
            void Reject(R.Trace67124 bad){chain=Bind(bad);No(r.Visit67124(op,k,s,true));chain=Bind(e);}
            foreach(var x in new[]{e with {Cancelled=true},e with {Key=k with {Attempt=9}},e with {Area=1},e with {Object=0},
                e with {Category142=null},e with {Active=null},e with {Arrived=false},e with {Success=null},e with {SceneConfirmed=false},
                e with {FirstScene=-1},e with {Level=0},e with {Slot=22},e with {LastScene=-1},e with {Flag=true}})Reject(x);
            if(s==0)Reject(e with {Confirmed=false});
            if(s==1){
                Reject(e with {Object=2005407,Level=5856594,Slot=2});
                current=ev with {Instance=501};No(r.Visit67124(op,k,s,true));current=ev;
            }
            if(s==2){
                Reject(e with {Film=791});
                ledger=new(ev,a,true,true,true);No(r.Visit67124(op,k,s,true));
                ledger=new(ev,a,false,true,true);
            }
            if(s==255){
                Reject(e with {Object=start.Object,Level=start.Level});
                Reject(e with {Completed=null});Reject(e with {Reward=false});
            }
            chain=Bind(e);
            Check(Before().SequenceEqual(before),"off or rejected wrote");
            if(!missing && s!=0){
                var alt=Op();
                var changed=e with {Id=alt.Id};
                if(s==1){current=ev with {Result=alt.Id};changed=changed with {Battle=current};}
                if(s==2){
                    changed=changed with {Return=a with {EventId=alt.Id}};
                    ledger=new(ev,changed.Return!,false,true,true);
                }
                chain=Bind(changed) with {Start=start with {Id="absent"}};
                No(r.Visit67124(alt,k,s,true));
                current=ev;ledger=new(ev,a,false,true,true);chain=Bind(e);
            }
            if(s==255){
                var alt=Op();
                chain=Bind(e with {Id=alt.Id}) with {Fight=fight with {Battle=ev with {Instance=999}}};
                No(r.Visit67124(alt,k,s,true));chain=Bind(e);
            }
            if(s==255 && expired){
                for(int j=0;j<10;j++)r.GetInventorySnapshot(Op());
                var stale=r.Visit67124(op,k,s,true);No(stale);
                Check(stale.Reason=="missing-receipt" && r.GetInventorySnapshot(Op()).Gil==balance,"expired trail");
                return;
            }
            var ok=r.Visit67124(op,k,s,true);
            if(missing){No(ok);return;}
            Check(ok.Accepted && (s==255?ok.Cleared && ok.Reward?.Gil==1399 && ok.Reward.Exp>0:
                ok.Entry?.Seq==(s==0?1:s==1?2:255)),$"failed {s} {ok.Reason}");
            if(s==255)paid++;
        }
        using(var r=Open()){
            Check(r.Visit67124(op,k,s,true).Accepted,"retry");
            No(r.Visit67124(Op(),k,s,true));
            if(s==255){
                var again=Op();chain=Bind(e with {Id=again.Id});No(r.Visit67124(again,k,s,true));
            }
            Check(r.GetInventorySnapshot(Op()).Gil==balance+(s==255?1399:0),"balance");
            if(s==255)Check(r.QuestAccept(Op(),67125,1012348).Accepted,"next");
        }
    }
}
foreach(var (missing,expired) in new[]{(true,false),(false,true),(false,false)}){
    for(int i=0;;i++){
        var save=(checks,denied,paid);
        try{Test(missing,expired);break;}
        catch(IOException ex) when(i<2 && OperatingSystem.IsWindows() && (ex.HResult&65535)==1175 &&
              ex.StackTrace?.Contains("WriteEnvelope")==true){(checks,denied,paid)=save;retries++;}
    }
}
return JsonSerializer.Serialize(new{checks,denied,paid,retries,next=67125,expiredRejected=true});
}}}

namespace Suite67131 {
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using C=Reimagined.Runs.CloudBridge67131;
using L=Reimagined.Runs.CloudLookout67131;
using B=Reimagined.Runs.BattleTransition;
using S=Reimagined.Runs.SnowfieldReturn;

public static class Test {public static string Replay(){
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0,denied=0,paid=0,retries=0,sequence=0,attempt=0,expired=0,replayed=0;
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why+" #"+checks);checks++;}
void No(QuestOutcome outcome){
    Check(!outcome.Accepted && !outcome.Cleared && outcome.Entry==null && outcome.Reward==null,"unexpected credit");denied++;
}
var allowed=JsonSerializer.Deserialize<int[]>(File.ReadAllText("category142.json"))!;
for(int id=-1;id<=45;id++)Check(R.Category67131(id)==allowed.Contains(id),"category "+id);

void Test(string mode){
    var key=new R.RouteKey("offline","10",67131,++attempt);
    string file=Path.GetFullPath($"cloud-67131-{attempt}.json");
    Operation Op()=>new($"cloud-{++sequence}",key.Owner,key.Actor);
    var take=Op();var through=Op();var pay=Op();
    var start=new R.Offer67131(key,take.Id,new(1012364,5857542,401,null),142,true,true,0,1,true,true,false);
    var a=new L.Receipt(new(key.Owner,key.Actor,key.Attempt,67131,1,"point-a"),new(0,401,2005418,5857954,5936139),
        mode=="reverse"?50:41,121,true,true,true,true,true,false);
    var b=new L.Receipt(new(key.Owner,key.Actor,key.Attempt,67131,2,"point-b"),new(1,401,2005419,5857955,5936140),
        mode=="reverse"?41:50,122,true,true,true,true,true,false);
    var pa=new L.Binding(a.Route,a.Target,a.Action,"dispatch-a",true);
    var pb=new L.Binding(b.Route,b.Target,b.Action,"dispatch-b",true);
    var win=new B.Event(key,3,1012366,6,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",104,395,455,983,
        "prompt","won",true,true,true,false,true,true,null,null);
    var arrival=new S.Visit(key,4,5020000,6,401,10189383,null,983,"won",through.Id,true,true,true,true,false);
    var leg=new R.Leg67131(new(a,false,null),new(b,false,a),new(a,b,2,5857993,401,0,false,true,false,win),
        new(win,arrival,false,true,true));
    var end=new R.Claim67131(key,pay.Id,through.Id,new(1012367,5858018,401,7),10,794,11,2006048,11,-1,
        true,true,true,true,true,false,true);
    var h=new C.Host((k,s)=>k!=key?null:s==1?pa:s==2?pb:null,
        (k,s)=>k!=key?null:s==1?leg.First:s==2?leg.Second:null,
        k=>k==key?leg.Encounter:null,k=>k==key?leg.Arrival:null);
    C.Host? proof=h;
    R.Chain67131? chain=new(start,null,null);
    R.RouteLedger? route=new(key,0,null,null,null);
    R Open(){
        var r=new R(jobs,file);
        r.AttachItems(items,starter);r.AttachQuests(book);
        r.AttachRouteLedger((o,c,q)=>o==key.Owner && c==key.Actor && q==67131?route:null);
        r.Attach67131((k,s)=>k==key && route?.Stage==s?chain:null,k=>k==key?proof:null);
        return r;
    }
    long before;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),mode=="prior"?67129:67130,mode=="level"?49:50);
        before=r.GetInventorySnapshot(Op()).Gil;
        No(r.Visit67131(take,key,0));
        No(r.Visit67131(take with {CharacterId="20"},key,0,true));
        No(r.Visit67131(take with {OwnerId="other"},key,0,true));
        No(r.Visit67131(take,key with {Attempt=88},0,true));
        foreach(var bad in new[]{start with {Eligible=null},start with {Eligible=false},start with {Category=1},
            start with {Dispatched=null},start with {Accepted=false},start with {Finished=false},start with {Cancelled=true},
            start with {Actor=start.Actor with {Level=5857993}},start with {Offer=1},start with {Accept=0}}){
            chain=new(bad,null,null);No(r.Visit67131(take,key,0,true));
        }
        chain=new(start,null,null);
        var accepted=r.Visit67131(take,key,0,true);
        if(mode=="prior" || mode=="level"){
            No(accepted);Check(accepted.Reason==(mode=="prior"?"prerequisite":"level"),"prerequisite/level");
            return;
        }
        Check(accepted.Accepted && accepted.Entry?.Seq==1 && accepted.Reward==null,"offer "+accepted.Reason);
    }
    using(var r=Open()){
        Check(r.Visit67131(take,key,0,true).Entry?.Seq==1,"retry offer");replayed++;
        route=new(key,1,null,null,null);
        chain=new(start,leg,null);
        No(r.Visit67131(through,key,1));
        No(r.Visit67131(through with {CharacterId="20"},key,1,true));
        No(r.Visit67131(through,key,255,true));
        proof=null;No(r.Visit67131(through,key,1,true));
        foreach(var bad in new[]{h with {Binding=(_,_)=>null},h with {Binding=(_,s)=>s==1?pa:pb with {Action=a.Action}},
            h with {Binding=(_,s)=>s==2?pb:pa with {Verified=false}},
            h with {Sight=(_,_)=>leg.First},h with {Battle=_=>null},h with {Arrival=_=>null}}){
            proof=bad;No(r.Visit67131(through,key,1,true));
        }
        foreach(var bad in new[]{leg with {First=leg.First with {Current=a with {Action=b.Action}}},
            leg with {Second=leg.Second with {Consumed=true}},leg with {Second=leg.Second with {Previous=null}},
            leg with {Encounter=leg.Encounter with {AL=1}},leg with {Encounter=leg.Encounter with {Current=win with {Won=false}}},
            leg with {Arrival=leg.Arrival with {AfterVictory=null}},leg with {Arrival=leg.Arrival with {Current=arrival with {Instance=984}}}}){
            chain=new(start,bad,null);
            proof=h with {Sight=(_,s)=>s==1?bad.First:bad.Second,Battle=_=>bad.Encounter,Arrival=_=>bad.Arrival};
            No(r.Visit67131(through,key,1,true));
        }
        proof=h;chain=new(start,leg,null);
        if(mode=="expire-offer"){
            for(int i=0;i<10;i++)r.GetQuestSnapshot(Op());
            var refused=r.Visit67131(through,key,1,true);
            No(refused);Check(refused.Reason=="offer-receipt","lost acceptance");
            Check(r.GetQuestSnapshot(Op()).Active.Single().Seq==1,"partial progress");expired++;return;
        }
        var fake=Op();
        var alt=leg with {Arrival=leg.Arrival with {Current=arrival with {EventId=fake.Id}}};
        proof=h with {Arrival=_=>alt.Arrival};
        chain=new(start with {Id="forged-offer"},alt,null);
        No(r.Visit67131(fake,key,1,true));
        proof=h;chain=new(start,leg,null);
        Check(r.GetQuestSnapshot(Op()).Active.Single().Seq==1,"denial advanced");
        var moved=r.Visit67131(through,key,1,true);
        Check(moved.Entry?.Seq==255 && moved.Reward==null,"arrival "+moved.Reason);
    }
    using(var r=Open()){
        Check(r.Visit67131(through,key,1,true).Entry?.Seq==255,"retry leg");replayed++;
        route=new(key,255,null,null,null);
        chain=new(start,leg,end);
        No(r.Visit67131(pay,key,255));
        No(r.Visit67131(pay with {CharacterId="20"},key,255,true));
        No(r.Visit67131(pay,key with {Actor="20"},255,true));
        foreach(var bad in new[]{end with {Authorized=false},end with {Dispatched=null},end with {RewardAccepted=false},
            end with {Completed=null},end with {Finished=false},end with {Cancelled=true},end with {CreditPending=null},
            end with {Actor=end.Actor with {Slot=6}},end with {Choice=0},end with {FilmScene=9},end with {Film=795},
            end with {RewardScene=10},end with {Object=2005418},end with {CompletionScene=12},end with {ReturnId="stale"}}){
            chain=new(start,leg,bad);No(r.Visit67131(pay,key,255,true));
        }
        chain=new(start,leg,end);
        if(mode=="expire-leg"){
            for(int i=0;i<10;i++)r.GetQuestSnapshot(Op());
            var refused=r.Visit67131(pay,key,255,true);
            No(refused);Check(refused.Reason=="arrival-receipt" && r.GetInventorySnapshot(Op()).Gil==before,"lost arrival");
            expired++;return;
        }
        var fake=Op();
        chain=new(start,leg,end with {Id=fake.Id});
        proof=h with {Binding=(_,s)=>s==1?pa:pb with {BindingId="different-evidence"}};
        var mismatch=r.Visit67131(fake,key,255,true);
        No(mismatch);Check(mismatch.Reason=="arrival-receipt","forged prior");
        proof=h;chain=new(start,leg,end);
        Check(r.GetInventorySnapshot(Op()).Gil==before,"early pay");
        var done=r.Visit67131(pay,key,255,true);
        Check(done.Accepted && done.Cleared && done.Reward is {Gil:1220,Exp:>0,Items.Count:0},"pay "+done.Reason);paid++;
    }
    using(var r=Open()){
        Check(r.Visit67131(pay,key,255,true).Cleared,"retry payment");replayed++;
        proof=h with {Binding=(_,s)=>s==1?pa:pb with {BindingId="different-evidence"}};
        try{r.Visit67131(pay,key,255,true);throw new InvalidDataException("same id, different facts");}
        catch(RuleException ex) when(ex.Code=="operation-conflict"){checks++;denied++;}
        proof=h;
        var duplicate=Op();
        chain=new(start,leg,end with {Id=duplicate.Id});
        No(r.Visit67131(duplicate,key,255,true));
        var snap=r.GetQuestSnapshot(Op());
        Check(snap.Active.Count==0 && snap.Completed.Contains(67131) && r.GetInventorySnapshot(Op()).Gil==before+1220,"duplicate");
    }
}
foreach(string mode in new[]{"prior","level","expire-offer","expire-leg","forward","reverse"}){
    var prior=(checks,denied,paid,expired,replayed);
    for(int pass=0;;pass++){
        try{Test(mode);break;}
        catch(IOException ex) when(pass<2 && OperatingSystem.IsWindows() && (ex.HResult&65535)==1175 &&
            ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,expired,replayed)=prior;retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
return JsonSerializer.Serialize(new{checks,denied,paid,expired,replayed,retries});
}}}

namespace Suite67137 {
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using T=Reimagined.Runs.BattleTransition;
using S=Reimagined.Runs.SnowfieldReturn;
using D=Reimagined.Runs.RaubahnDialogue;

public static class Test {public static string Replay(){
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var key=new R.RouteKey("offline","10",67137,9);
var plan=T.Find(67137)!;
int checks=0,denied=0,paid=0,full=0,conflicts=0,serial=0;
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

var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int[] awards=[10982,11006,11030,11054,11078];
var path=new D.Snapshot(win,route.Take(3).ToArray(),route[3],true,true,false,true);
Operation Op()=>new($"case-{++serial}","offline","10");
R Open(int pick,bool packed=false)
{
    var service=new R(jobs,Path.GetFullPath($"synthetic-67137-{pick}-{packed}.json"));
    service.AttachItems(items,starter);
    service.AttachQuests(book);
    return service;
}
void Ready(R svc)
{
    svc.CreateCharacter(Op(),"GLA");
    Check(!svc.QuestAccept(Op(),67137,1013028).Accepted);
    svc.Ready67137(Op());
    Check(!svc.QuestAccept(Op(),67137,1013038).Accepted);
    Check(svc.QuestAccept(Op(),67137,1013028).Entry?.Seq==1);
    Check(!svc.QuestComplete(Op(),67137,1013038,0).Accepted);
}
void Same(R svc,InventorySnapshot start)
{
    var now=svc.GetInventorySnapshot(Op());
    Check(now.Gil==start.Gil && now.Slots.SequenceEqual(start.Slots));
    Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==1);
}
for(int pick=0;pick<5;pick++)
{
    var claim=new R.RaubahnClaim(key,555,"sands","claim",1013038,5853022,212,31,34,pick,awards[pick],
        true,true,true,true,true,false);
    var host=new R.RaubahnLedger(path,claim,true,true,true,true,true);
    using(var svc=Open(pick,true))
    {
        Ready(svc);
        svc.NoSpace(Op(),claim.Item);
        var packed=svc.GetInventorySnapshot(Op());
        var ack=svc.RaubahnSettlement(Op(),key,"claim",pick,_=>host,true);
        Check(!ack.Accepted && ack.Reason=="reward-bag-full");
        Same(svc,packed);
        full++;
    }
    InventorySnapshot start;
    var ticket=Op();
    using(var svc=Open(pick))
    {
        Ready(svc);
        start=svc.GetInventorySnapshot(Op());
        void Reject(R.RaubahnLedger? bad,int? choice=null)
        {
            var no=svc.RaubahnSettlement(Op(),key,bad?.Claim.EventId??"claim",choice??pick,_=>bad,true);
            Check(!no.Accepted && no.Reward==null && !no.Cleared);
            denied++;
        }
        Reject(null);
        Reject(host,-1);Reject(host,5);Reject(host,(pick+1)%5);
        foreach(var bad in new[]{claim with {Hq=false},claim with {Hq=null},claim with {Item=1},
            claim with {Scene=33},claim with {Slot=13},claim with {Npc=1013028},claim with {LevelRow=5855012},
            claim with {Territory=145},claim with {InRange=null},claim with {Dispatched=false},
            claim with {Cancelled=true},claim with {RewardAccepted=false},claim with {Completed=null},
            claim with {Instance=556},claim with {EventId="report"},claim with {EventId="sands"},
            claim with {Previous="orders"},claim with {Key=key with {Attempt=8}}})Reject(host with {Claim=bad});
        foreach(var bad in new[]{host with {Unspent=false},host with {Ordered=null},host with {OfferVerified=false},
            host with {CurrentAttempt=null},host with {ClassEligible=false},
            host with {Path=path with {Victory=win with {Won=false}}},
            host with {Path=path with {Consumed=true}},
            host with {Path=path with {History=[]}},
            host with {Path=path with {History=[route[0],route[2],route[1]]}},
            host with {Path=path with {Current=route[3] with {Instance=557}}}})Reject(bad);
        Same(svc,start);
        var file=Path.GetFullPath($"synthetic-67137-{pick}-False.json");
        var bytes=File.ReadAllBytes(file);
        Check(svc.RaubahnSettlement(ticket,key,"claim",pick,_=>throw new Exception("off read")).Reason=="off");
        Check(bytes.SequenceEqual(File.ReadAllBytes(file)));
        var ok=svc.RaubahnSettlement(ticket,key,"claim",pick,_=>host,true);
        Check(ok.Accepted && ok.Cleared && ok.Reward?.Gil==1753 && ok.Reward.Exp>0 &&
              ok.Reward.Items.SequenceEqual([new QuestRewardItemDef(claim.Item,1)]) &&
              ok.Reward.Changed.Any(s=>s.ItemId==claim.Item && s.Hq));
        paid++;
    }
    using(var svc=Open(pick))
    {
        Check(svc.RaubahnSettlement(ticket,key,"claim",pick,_=>null,true).Accepted);
        try
        {
            svc.RaubahnSettlement(ticket,key,"claim",(pick+1)%5,_=>host,true);
            throw new InvalidDataException("choice changed");
        }
        catch(RuleException ex) when(ex.Code=="operation-conflict"){conflicts++;}
        Check(!svc.RaubahnSettlement(Op(),key,"claim",pick,_=>host,true).Accepted);
        Check(!svc.QuestComplete(Op(),67137,1013038,pick).Accepted);
        var now=svc.GetInventorySnapshot(Op());
        Check(now.Gil==start.Gil+1753);
        foreach(int item in awards)
        {
            var slots=now.Slots.Where(x=>x.ItemId==item);
            Check(slots.All(x=>x.Hq) && slots.Sum(x=>x.Quantity)==(item==claim.Item?1:0));
        }
        var final=svc.GetQuestSnapshot(Op());
        Check(final.Completed.Contains(67137) && final.Active.Count==0);
    }
}
return JsonSerializer.Serialize(new{checks,denied,paid,conflicts,full});
}}}

namespace Suite67180 {
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

public static class Test {public static string Replay(){
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;

void Check(bool test,string name){if(!test)throw new Exception(name);checks++;}
int serial=0,retries=0;
void Test(bool missing,bool expired){
    var k=new R.RouteKey("offline","10",67180,++serial);
    var file=Path.GetFullPath($"watch-{serial}.json");
    Operation Op()=>new($"t{++n}",k.Owner,k.Actor);
    var first=new BattleTransition.Look(5010000,2,401,5859631,22,true,true,0,false);
    var second=first with {Slot=7,Range=5859634};
    var ev=new BattleTransition.Event(k,2,0,10,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",107,401,461,500,
        "confirm","victory",true,true,true,false,true,true,null,second);
    var back=new R.Return67180(k,500,"victory","home",401,true,true,false);
    BattleTransition.Event? current=ev;
    R.Return67180? arrival=back;
    R.Chain67180? chain=null;
    R.RouteLedger? route=null;
    R Open(){
        var r=new R(jobs,file);
        r.AttachItems(items,starter);r.AttachQuests(book);
        r.AttachRouteLedger((o,c,q)=>route);r.Attach67180(x=>x==k?chain:null,x=>current,x=>arrival);
        return r;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),missing?67178:67179,57);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(!r.QuestAccept(Op(),67181,1013089).Accepted,"early successor");
    }
    var start=new R.Trace67180(k,0,"accept",1013085,5858428,401,null,true,true,true,true,false,true,
        0,1,0,false,true,null,null,null,null,null,null);
    var search=new R.Trace67180(k,1,"first",5010000,5859631,401,2,true,true,true,true,false,true,
        4,4,0,false,null,null,null,first,"look-one",null,null);
    var fight=new R.Trace67180(k,2,"victory",5010000,5859634,401,7,true,true,true,true,false,true,
        10,10,0,false,true,null,null,second,"look-two",ev,null);
    var end=new R.Trace67180(k,255,"reward",1013089,5858838,401,12,true,true,true,true,false,true,
        17,17,null,null,true,true,true,null,null,null,back);
    foreach(var e in new[]{start,search,fight,end}){
        var s=e.Stage;
        R.Chain67180 Bind(R.Trace67180 x)=>new(s==0?x:start,s==1?x:s>1?search:null,s==2?x:s>2?fight:null,s==255?x:null);
        route=new(k,s,null,null,null);
        chain=Bind(e);
        var op=new Operation(e.Id,k.Owner,k.Actor);
        void No(QuestOutcome result){
            Check(!result.Accepted && !result.Cleared && result.Reward==null && result.Entry==null,"credited "+s);denied++;
        }
        using(var r=Open()){
            byte[] Before()=>File.ReadAllBytes(file);
            var before=Before();
            No(r.Visit67180(op,k,s));No(r.Visit67180(op,k with {Attempt=0},s,true));
            No(r.Visit67180(op,k with {Actor="11"},s,true));
            chain=null;No(r.Visit67180(op,k,s,true));
            void Reject(R.Trace67180 bad){chain=Bind(bad);No(r.Visit67180(op,k,s,true));chain=Bind(e);}
            foreach(var x in new[]{e with {Cancelled=true},e with {Key=k with {Attempt=9}},e with {Area=1},e with {Object=0},
                e with {Category142=null},e with {Active=null},e with {Arrived=false},e with {Success=null},e with {SceneConfirmed=false},
                e with {FirstScene=-1},e with {Level=0},e with {Slot=22},e with {LastScene=-1},e with {Flag=true}})Reject(x);
            if(s==0)Reject(e with {Confirmed=false});
            if(s is 1 or 2){
                var look=e.Look!;
                Reject(e with {Look=null});Reject(e with {ActionId=""});Reject(e with {ActionId=start.Id});
                int generic=s==1?1:6,marker=s==1?5859635:5859638;
                Reject(e with {Slot=generic,Look=look with {Slot=generic}});
                Reject(e with {Level=marker,Look=look with {Range=marker}});
                foreach(var bad in new[]{look with {Listener=5020000},look with {Slot=0},look with {Area=461},
                    look with {Range=marker},look with {Emote=1},look with {Active=null},look with {Inside=false},
                    look with {AL=null},look with {AL=1},look with {Flag=true}})Reject(e with {Look=bad});
            }
            if(s==2){
                Reject(e with {Confirmed=false});Reject(e with {ActionId="look-one"});
                Reject(e with {Battle=ev with {Trigger=first}});
                current=ev with {Instance=501};No(r.Visit67180(op,k,s,true));current=ev;
            }
            if(s==255){
                Reject(e with {Completed=null});Reject(e with {Reward=false});Reject(e with {Return=null});
                foreach(var bad in new[]{back with {Consumed=true},back with {Arrived=false},back with {AfterVictory=null},
                    back with {Instance=501},back with {WinId="old"},back with {ArrivalId="look-one"},
                    back with {Area=461},back with {Key=k with {Attempt=20}}}){
                    arrival=bad;Reject(e with {Return=bad});
                }
                arrival=null;No(r.Visit67180(op,k,s,true));arrival=back;
                current=null;No(r.Visit67180(op,k,s,true));current=ev;
            }
            chain=Bind(e);
            Check(Before().SequenceEqual(before),"off or rejected wrote");
            if(!missing && s!=0){
                var alt=Op();var changed=e with {Id=alt.Id};
                if(s==2){current=ev with {Result=alt.Id};changed=changed with {Battle=current};}
                chain=Bind(changed) with {Start=start with {Id="absent"}};
                No(r.Visit67180(alt,k,s,true));current=ev;chain=Bind(e);
            }
            if(s==2){
                foreach(var invalid in new[]{ev with {Cancelled=true},ev with {Won=false},ev with {Completed=null},
                    ev with {Content=106},ev with {Instance=0},ev with {Area=401},ev with {Cfc=400},
                    ev with {Confirmed=null},ev with {Scene=4}}){
                    var alt=Op();current=invalid with {Result=alt.Id};
                    chain=Bind(e with {Id=alt.Id,Battle=current});No(r.Visit67180(alt,k,s,true));
                }
                current=ev;chain=Bind(e);
            }
            if(s==255){
                var alt=Op();current=ev with {Instance=999};arrival=back with {Instance=999};
                chain=Bind(e with {Id=alt.Id,Return=arrival}) with {Fight=fight with {Battle=current}};
                No(r.Visit67180(alt,k,s,true));current=ev;arrival=back;chain=Bind(e);
            }
            if(s==255 && expired){
                for(int j=0;j<10;j++)r.GetInventorySnapshot(Op());
                var stale=r.Visit67180(op,k,s,true);No(stale);
                Check(stale.Reason=="missing-receipt" && r.GetInventorySnapshot(Op()).Gil==balance,"expired trail");
                return;
            }
            var ok=r.Visit67180(op,k,s,true);
            if(missing){No(ok);return;}
            Check(ok.Accepted && (s==255?ok.Cleared && ok.Reward?.Gil==595 && ok.Reward.Exp>0:
                ok.Entry?.Seq==(s==0?1:s==1?2:255)),$"failed {s} {ok.Reason}");
            if(s==255)paid++;
        }
        using(var r=Open()){
            Check(r.Visit67180(op,k,s,true).Accepted,"retry");
            No(r.Visit67180(Op(),k,s,true));
            if(s==255){
                var again=Op();chain=Bind(e with {Id=again.Id});No(r.Visit67180(again,k,s,true));
            }
            Check(r.GetInventorySnapshot(Op()).Gil==balance+(s==255?595:0),"balance");
            if(s==255)Check(r.QuestAccept(Op(),67181,1013089).Accepted,"next");
        }
    }
}
foreach(var (missing,expired) in new[]{(true,false),(false,true),(false,false)}){
    for(int i=0;;i++){
        var save=(checks,denied,paid);
        try{Test(missing,expired);break;}
        catch(IOException ex) when(i<2 && OperatingSystem.IsWindows() && (ex.HResult&65535)==1175 &&
              ex.StackTrace?.Contains("WriteEnvelope")==true){(checks,denied,paid)=save;retries++;}
    }
}
return JsonSerializer.Serialize(new{checks,denied,paid,retries,next=67181,expiredRejected=true});
}}}

namespace Suite67193 {
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using T=Reimagined.Runs.BattleTransition;


public static class Test {public static string Replay(){
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var key=new R.RouteKey("offline","10",67193,9);
var plan=T.Find(67193)!;
int checks=0,denied=0,paid=0,full=0,conflicts=0,serial=0;
void Check(bool ok){if(!ok)throw new InvalidDataException($"check {checks}");checks++;}
var win=new T.Event(key,1,1012416,4,plan.Family,112,422,485,555,"ask","won",true,true,true,false,true,true,null,null);
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int[] awards=[10614,10632,10644,10650,5667];
var path=new R.UplandHistory(win,5860084,2,399,0,false,true,true,"report",555,399,true,
    1012418,5860088,5,7,0,false,true,true,false,false);
Operation Op()=>new($"case-{++serial}","offline","10");
R Open(int pick,bool packed=false)
{
    var service=new R(jobs,Path.GetFullPath($"synthetic-67193-{pick}-{packed}.json"));
    service.AttachItems(items,starter);
    service.AttachQuests(book);
    return service;
}
void Ready(R svc)
{
    svc.CreateCharacter(Op(),"GLA");
    Check(!svc.QuestAccept(Op(),67193,1012097).Accepted);
    svc.BeforeContactChain(Op(),67192,58);
    Check(!svc.QuestAccept(Op(),67193,1012418).Accepted);
    Check(svc.QuestAccept(Op(),67193,1012097).Entry?.Seq==1);
    Check(!svc.QuestComplete(Op(),67193,1012097,0).Accepted);
}
void Same(R svc,InventorySnapshot start)
{
    var now=svc.GetInventorySnapshot(Op());
    Check(now.Gil==start.Gil && now.Slots.SequenceEqual(start.Slots));
    Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==1);
}
for(int pick=0;pick<5;pick++)
{
    var claim=new R.UplandClaim(key,555,"report","claim",1012097,5864082,478,7,9,pick,awards[pick],
        pick<4,true,true,true,true,false);
    var host=new R.UplandLedger(path,claim,true,true,true,true,true);
    using(var svc=Open(pick,true))
    {
        Ready(svc);
        svc.NoSpace(Op(),claim.Item);
        var packed=svc.GetInventorySnapshot(Op());
        var ack=svc.UplandSettlement(Op(),key,"claim",pick,_=>host,true);
        Check(!ack.Accepted && ack.Reason=="reward-bag-full");
        Same(svc,packed);
        full++;
    }
    InventorySnapshot start;
    var ticket=Op();
    using(var svc=Open(pick))
    {
        Ready(svc);
        start=svc.GetInventorySnapshot(Op());
        void Reject(R.UplandLedger? bad,int? choice=null)
        {
            var no=svc.UplandSettlement(Op(),key,bad?.Claim.EventId??"claim",choice??pick,_=>bad,true);
            Check(!no.Accepted && no.Reward==null && !no.Cleared);
            denied++;
        }
        Reject(null);
        Reject(host,-1);Reject(host,5);Reject(host,(pick+1)%5);
        foreach(var bad in new[]{claim with {Hq=pick>=4},claim with {Hq=null},claim with {Item=1},
            claim with {Scene=33},claim with {Slot=13},claim with {Npc=1012418},claim with {LevelRow=5855012},
            claim with {Territory=145},claim with {InRange=null},claim with {Dispatched=false},
            claim with {Cancelled=true},claim with {RewardAccepted=false},claim with {Completed=null},
            claim with {Instance=556},claim with {EventId="report"},claim with {EventId="ask"},
            claim with {Previous="orders"},claim with {Key=key with {Attempt=8}}})Reject(host with {Claim=bad});
        foreach(var bad in new[]{host with {Unspent=false},host with {Ordered=null},host with {OfferVerified=false},
            host with {CurrentAttempt=null},host with {ClassEligible=false},
            host with {Path=path with {Victory=win with {Won=false}}},
            host with {Path=path with {Consumed=true}},
            host with {Path=path with {BattleNpcLevel=5864081}},
            host with {Path=path with {EntrySlot=3}},
            host with {Path=path with {EntrySlot=3,BattleNpcLevel=5860158,Victory=win with {Target=2005422}}},
            host with {Path=path with {AfterBit=true}},
            host with {Path=path with {AfterAL=1}},
            host with {Path=path with {Cancelled=true}},
            host with {Path=path with {ReportLevel=5860084}},
            host with {Path=path with {Scene=6}},
            host with {Path=path with {Arrived=false}},
            host with {Path=path with {Instance=557}}})Reject(bad);
        Same(svc,start);
        var file=Path.GetFullPath($"synthetic-67193-{pick}-False.json");
        var bytes=File.ReadAllBytes(file);
        Check(svc.UplandSettlement(ticket,key,"claim",pick,_=>throw new Exception("off read")).Reason=="off");
        Check(bytes.SequenceEqual(File.ReadAllBytes(file)));
        var ok=svc.UplandSettlement(ticket,key,"claim",pick,_=>host,true);
        Check(ok.Accepted && ok.Cleared && ok.Reward?.Gil==760 && ok.Reward.Exp>0 &&
              ok.Reward.Items.SequenceEqual([new QuestRewardItemDef(claim.Item,1)]) &&
              ok.Reward.Changed.Any(s=>s.ItemId==claim.Item && s.Hq==(pick<4)));
        paid++;
    }
    using(var svc=Open(pick))
    {
        Check(svc.UplandSettlement(ticket,key,"claim",pick,_=>null,true).Accepted);
        try
        {
            svc.UplandSettlement(ticket,key,"claim",(pick+1)%5,_=>host,true);
            throw new InvalidDataException("choice changed");
        }
        catch(RuleException ex) when(ex.Code=="operation-conflict"){conflicts++;}
        Check(!svc.UplandSettlement(Op(),key,"claim",pick,_=>host,true).Accepted);
        Check(!svc.QuestComplete(Op(),67193,1012097,pick).Accepted);
        var now=svc.GetInventorySnapshot(Op());
        Check(now.Gil==start.Gil+760);
        foreach(int item in awards)
        {
            var slots=now.Slots.Where(x=>x.ItemId==item);
            Check(slots.All(x=>x.Hq==(pick<4)) && slots.Sum(x=>x.Quantity)==(item==claim.Item?1:0));
        }
        var final=svc.GetQuestSnapshot(Op());
        Check(final.Completed.Contains(67193) && final.Active.Count==0);
    }
}
return JsonSerializer.Serialize(new{checks,denied,paid,conflicts,full});
}}}

namespace Suite67203 {
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

using V=Reimagined.Runs.Vanguard67203;
public static class Test {public static string Replay(){
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;

void Check(bool test,string name){if(!test)throw new Exception(name);checks++;}
int serial=0,retries=0;
void No(QuestOutcome o){Check(!o.Accepted && o.Entry==null && !o.Cleared && o.Reward==null,"credited");denied++;}
void Test(bool missing,bool expired)
{
    var k=new R.RouteKey("offline","10",67203,++serial);
    var sky=new R.RouteKey(k.Owner,k.Actor,67204,serial+100);
    var file=Path.GetFullPath($"payment-{serial}.json");
    Operation Op()=>new($"op{++n}",k.Owner,k.Actor);
    var giver=new R.SkyContact(sky,0,8,1012834,5868094,402,null,true,true,true,true,false,null,null,null);
    var receiver=new R.SkyContact(sky,255,45,2005465,5854603,402,0,true,true,true,true,false,null,null,null);
    var take=new R.SkyOpening(giver,0,1,true,[1012464]);
    var claim=new R.SkyEnding(receiver,3,[897,898,899],2,3,true,true,true,-1);
    var ev=new BattleTransition.Event(k,3,1012827,15,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",110,399,459,
        800,"confirm","won",true,true,true,false,true,true,null,null);
    var back=new R.Return67203(k,800,"won","arrived",402,true,true,true,false,true,true);
    BattleTransition.Event? current=ev;
    R.Return67203? home=back;
    R.Chain67203? chain=null;
    R.RouteLedger? route=null;
    R.SkyContact? contact=null;
    R Open(){
        var r=new R(jobs,file);
        r.AttachItems(items,starter);r.AttachQuests(book);
        r.AttachRouteLedger((o,c,q)=>route);r.AttachSkyHost((a,b)=>contact);
        r.Attach67203(x=>x==k?chain:null,x=>current,x=>home);
        return r;
    }
    long baseline;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),missing?67201:67202,59);
        baseline=r.GetInventorySnapshot(Op()).Gil;
        route=new(sky,0,null,null,null);contact=giver;No(r.TakeSky(Op(),sky,take,true));
    }
    var evidence=new List<V.Host>();
    int mask=0,al=0;
    bool guide=false;
    void Add(V.Event e){
        bool npc=e.Type==V.Kind.GuideTalk, kill=e.Type==V.Kind.Defeat;
        bool done=e.Type is V.Kind.FirstTalk or V.Kind.Close;
        evidence.Add(new(e,evidence.LastOrDefault()?.Current.Id,mask,guide,true,true,true,true,false,false,
            kill?true:null,kill?true:null,done,done?0:null,npc?false:null,npc?false:null,npc?6:null));
        if(kill){mask|=1<<(e.Slot-4);al++;}
        if(npc)guide=true;
    }
    Add(new(k,1,"meet",V.Kind.FirstTalk,402,5867829,0,1012829,5867829,101,0,1,false));
    int[] bases=[4391,4392,4393,4393,4394,4395,4396];
    int[] levels=[5867945,5867947,5867948,5867949,5867950,5867951,5867952];
    foreach(int i in new[]{3,5,0,7,1,2,4,6}){
        if(i==7)Add(new(k,2,"guide",V.Kind.GuideTalk,402,5934974,3,1012827,5867837,102,al,al,false));
        else Add(new(k,2,"kill"+i,V.Kind.Defeat,402,5934974,i+4,bases[i],levels[i],200+i,al,al+1,null));
    }
    Add(new(k,2,"close",V.Kind.Close,402,5934974,-1,0,0,0,7,7,null));
    var proof=evidence.ToArray();
    var start=new R.Trace67203(k,0,"offer",1014850,5918536,402,null,0,null,null,true,true,true,true,true,true,false);
    var field=new R.Trace67203(k,1,"field",1012829,5867829,402,0,3,0,false,true,true,true,true,true,true,false);
    var fight=new R.Trace67203(k,3,"won",1012827,5867837,402,12,15,0,false,true,true,true,true,true,true,false);
    var end=new R.Trace67203(k,255,"pay",1012834,5868094,402,14,17,null,null,true,true,true,true,true,true,false);
    foreach(var e in new[]{start,field,fight,end}){
        int stage=e.Stage;
        route=new(k,stage,null,null,null);
        var op=new Operation(e.Id,k.Owner,k.Actor);
        var good=new R.Chain67203(start,stage>=1?field:null,stage>=1?894:null,stage>=1?proof:null,
            stage>=3?fight:null,stage>=3?ev:null,stage==255?end:null,stage==255?back:null);
        chain=good;
        using(var r=Open()){
            var before=File.ReadAllBytes(file);
            void Reject(R.Chain67203? bad){chain=bad;No(r.Visit67203(op,k,stage,true));chain=good;}
            No(r.Visit67203(op,k,stage));No(r.Visit67203(op,k with {Attempt=0},stage,true));
            No(r.Visit67203(op,k with {Actor="unbound"},stage,true));Reject(null);
            foreach(var bad in new[]{e with {Area=459},e with {Npc=0},e with {Level=0},e with {Key=k with {Attempt=900}},
                e with {Stage=2},e with {Cancelled=true},e with {AL=5},e with {Flag=true},e with {Category142=false},
                e with {Active=null},e with {Accepted=false},e with {Arrived=null},e with {Finished=null},
                e with {Dispatched=false},e with {Scene=16},e with {Slot=3}})
                Reject(stage switch {0=>good with {Start=bad},1=>good with {Field=bad},3=>good with {Fight=bad},_=>good with {End=bad}});
            if(stage>=1){
                Reject(good with {Proof=null});Reject(good with {Proof=proof[..9]});Reject(good with {Film=895});
                foreach(int i in Enumerable.Range(0,10)){
                    var bad=proof.ToArray();bad[i]=bad[i] with {Consumed=true};Reject(good with {Proof=bad});
                }
                foreach(var bad in new[]{proof[6] with {Current=proof[6].Current with {Level=5867949}},
                    proof[6] with {Current=proof[6].Current with {Entity=203}},proof[6] with {Previous="old"},
                    proof[6] with {PriorMask=127},proof[6] with {Owned=false},proof[6] with {Died=false}}){
                    var wrong=proof.ToArray();wrong[6]=bad;Reject(good with {Proof=wrong});
                }
            }
            if(stage>=3){
                current=null;Reject(good);
                foreach(var bad in new[]{ev with {Confirmed=false},ev with {Cancelled=true},ev with {Won=false},
                    ev with {Completed=null},ev with {Instance=0},ev with {Area=402},ev with {Target=2005764},
                    ev with {Cfc=400},ev with {Content=107},ev with {Scene=16},ev with {Confirmation="guide"}}){
                    current=bad;Reject(good with {Win=bad});
                }
                current=ev;
            }
            if(stage==255){
                home=null;Reject(good);
                foreach(var bad in new[]{back with {Area=459},back with {Instance=801},back with {AfterVictory=false},
                    back with {RecordedWin=null},back with {Arrival="won"},back with {Reward=false},
                    back with {Completed=null},back with {Arrived=false},back with {Consumed=true}}){
                    home=bad;Reject(good with {Back=bad});
                }
                home=back;
            }
            Check(before.SequenceEqual(File.ReadAllBytes(file)),"early rejection changed file");
            if(stage==255){
                route=new(sky,0,null,null,null);contact=giver;No(r.TakeSky(Op(),sky,take,true));
                route=new(k,255,null,null,null);
                var other=Op();current=ev with {Instance=801};home=back with {Instance=801};
                chain=good with {End=end with {Id=other.Id},Win=current,Back=home};
                var mismatch=r.Visit67203(other,k,255,true);No(mismatch);
                Check(mismatch.Reason=="missing-receipt","unbound result");
                current=ev;home=back;chain=good;
                if(expired){
                    for(int j=0;j<10;j++)r.GetInventorySnapshot(Op());
                    var stale=r.Visit67203(op,k,255,true);No(stale);
                    Check(stale.Reason=="missing-receipt" && r.GetInventorySnapshot(Op()).Gil==baseline,"expired");
                    return;
                }
            }
            var ok=r.Visit67203(op,k,stage,true);
            if(missing){No(ok);return;}
            Check(ok.Accepted && (stage==255?ok.Cleared && ok.Reward?.Gil==994 && ok.Reward.Exp>0:
                  ok.Entry?.Seq==(stage==0?1:stage==1?3:255)), $"stage {stage} {ok.Reason}");
            if(stage==255)paid++;
        }
        using(var r=Open()){
            Check(r.Visit67203(op,k,stage,true).Accepted,"retry after reopen");
            No(r.Visit67203(Op(),k,stage,true));
            Check(r.GetInventorySnapshot(Op()).Gil==baseline+(stage==255?994:0),"balance");
        }
    }
    route=new(sky,0,null,null,null);contact=giver;
    var begin=Op();var finish=Op();
    using(var r=Open()){
        No(r.TakeSky(Op(),sky,take));No(r.TakeSky(Op(),sky,take with {Created=[]},true));
        Check(r.TakeSky(begin,sky,take,true).Entry?.Seq==255,"67204 prerequisite");
        Check(r.TakeSky(begin,sky,take,true).Accepted,"take retry");
        No(r.TakeSky(Op(),sky,take,true));
    }
    route=new(sky,255,null,null,null);contact=receiver;
    using(var r=Open()){
        No(r.FinishSky(Op(),sky,claim));No(r.FinishSky(Op(),sky,claim with {Movies=[897,899,898]},true));
        No(r.FinishSky(Op(),sky,claim with {Completed=null},true));No(r.FinishSky(Op(),sky,claim with {RewardAccepted=false},true));
        Check(r.GetInventorySnapshot(Op()).Gil==baseline+994,"no advance payment");
        var done=r.FinishSky(finish,sky,claim,true);
        Check(done.Cleared && done.Reward?.Gil==705 && done.Reward.Exp>0,"67204 payout");
        paid++;
    }
    using(var r=Open()){
        Check(r.FinishSky(finish,sky,claim,true).Accepted,"67204 retry");
        No(r.FinishSky(Op(),sky,claim,true));
        Check(r.GetInventorySnapshot(Op()).Gil==baseline+1699,"duplicate payment");
    }
}
foreach(var (missing,expired) in new[]{(true,false),(false,true),(false,false)}){
    for(int i=0;;i++){
        var save=(checks,denied,paid);
        try{Test(missing,expired);break;}
        catch(IOException ex) when(i<2 && OperatingSystem.IsWindows() && (ex.HResult&65535)==1175 &&
              ex.StackTrace?.Contains("WriteEnvelope")==true){(checks,denied,paid)=save;retries++;}
    }
}
return JsonSerializer.Serialize(new{checks,denied,paid,retries,next=67204,gil=1699,expiredRejected=true});
}}}
