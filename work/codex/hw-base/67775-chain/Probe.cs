#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"shared-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
int blocked=0;
var plus=ItemCatalog.Load(Path.GetFullPath("supplemented.json"));
for(int run=0;run<10;run++){
    int pick=run%5;
    var k=new R.RouteKey("offline","10",67775,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"chain-{run}.json"));
        r.AttachItems(run<5?items:plus,starter);r.AttachQuests(book);r.AttachReturnChain(true);return r;
    }
    int id=new[]{14392,14395,14397,14398,5825}[pick];
    int Held(R r)=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity);
    long balance;
    int prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),67774,60);
        Check(r.QuestAccept(Op(),67775,1015978).Accepted,"accept");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    var win=new BattleTransition.Event(k,2,1016587,13,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5001,167,533,run+100,
        "confirm",Op().Id,true,true,true,false,true,true,5001,null);
    var v=new LateReturn.Visit(k,3,5020000,22,155,10200248,0,win.Instance,win.Result,Op().Id,true,true,true,true,false);
    var l=new LateReturn.Ledger(win,v,false,true,true);
    R.ChainStep[] steps=[
        new(k,Op().Id,1,1,1016587,6185317,155,true,false),
        new(k,win.Result,2,11,1016587,6185317,155,true,false,Victory:win,Scene:13),
        new(k,v.EventId,3,22,5020000,10200248,155,true,false,Arrival:l,Scene:14,Movies:"1150"),
        new(k,Op().Id,4,23,1016072,6197373,155,true,false,Scene:25,Movies:"1151,1169"),
        new(k,Op().Id,255,32,1016588,6185318,155,true,false,Scene:35,Choice:pick)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        Operation Token(R.ChainStep z)=>new(z.Token,k.Owner,k.Actor);
        void Reject(R.ChainStep z,bool stale=false){
            string t=Op().Id;
            z=z with {Token=t,Victory=z.Victory is {} w?w with {Result=t}:null,
                Arrival=z.Arrival is {} a?a with {Current=a.Current with {EventId=t}}:null};
            Check(!r.ReturnChain(Token(z),z,_=>stale?null:z,true).Accepted,"denial "+z);denied++;
        }
        Check(!r.ReturnChain(Token(e),e,_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Area=533});Reject(e with {Slot=0});
        if(i>0)Reject(e with {Key=k with {Attempt=999}});
        if(i<4)Reject(steps[4]);
        if(i==1){
            Reject(e with {Victory=win with {DirectorArgument=null}});
            Reject(e with {Victory=win with {Won=false}});
            Reject(e with {Victory=win with {Cfc=222}});
            Reject(steps[2]);
        }
        if(i==2){
            Reject(e with {Arrival=l with {AfterVictory=false}});
            Reject(e with {Arrival=l with {Consumed=true}});
            Reject(e with {Arrival=l with {Victory=win with {Instance=888},Current=v with {Instance=888}}});
            Reject(e with {Arrival=l with {Victory=win with {Result="forged"},Current=v with {ResultId="forged"}}});
        }
        if(i==3){Reject(e with {Scene=24});Reject(e with {Movies="1151"});}
        if(i==4){Reject(e with {Choice=5});Check(!r.QuestComplete(Op(),67775,1016588,pick).Accepted,"bypass");}
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r)==prior,"early");
        var result=r.ReturnChain(Token(e),e,_=>e,true);
        if(i==4 && run<4){
            Check(!result.Accepted && result.Reason=="quality-unknown","missing row "+result.Reason);
            blocked++;continue;
        }
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==4){Check(result.Cleared && result.Reward?.Gil==2793,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.ReturnChain(Token(e),e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+(run<4?0:2793),"balance");
        Check(Held(r)==prior+(run<4?0:pick==4?4:1),"item");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,blocked}));
