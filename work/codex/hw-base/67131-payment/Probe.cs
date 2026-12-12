#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using C=Reimagined.Runs.CloudBridge67131;
using L=Reimagined.Runs.CloudLookout67131;
using B=Reimagined.Runs.BattleTransition;
using S=Reimagined.Runs.SnowfieldReturn;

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
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,expired,replayed,retries}));
