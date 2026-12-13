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
var paths=new HashSet<(int,int)>();
using(var off=new R(jobs,Path.GetFullPath("default.json"))){
    off.AttachItems(items,starter);off.AttachQuests(book);
    off.CreateCharacter(Op(),"GLA");off.BeforeContactChain(Op(),67698,60);
    Check(off.QuestAccept(Op(),67699,1016008).Entry?.Seq==1,"off");
}
for(int run=0;run<12;run++){
    int pick=run%4,answer=run/4+1;
    var k=new R.RouteKey("offline","10",67699,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"split-{run}.json"));
        r.AttachItems(items,starter);r.AttachQuests(book);r.AttachSplitRoute(true);return r;
    }
    int[] ids=[13118,13774,20610,20611,20612,5825];
    int[] Held(R r)=>ids.Select(id=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
    long balance;
    int[] prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),67698,60);
        Check(!r.QuestAccept(Op(),67699,1016008).Accepted,"accept bypass");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    var win=new BattleTransition.Event(k,1,1016034,6,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",150,441,513,run+100,
        "confirm",Op().Id,true,true,true,false,true,true,null,null);
    var v=new LateReturn.Visit(k,2,5020000,20,419,10200152,0,win.Instance,win.Result,Op().Id,true,true,true,true,false);
    var l=new LateReturn.Ledger(win,v,false,true,true);
    R.SplitVisit[] steps=[
        new(k,Op().Id,0,-1,1016008,6080790,418,1,"1054",true,false,true),
        new(k,win.Result,1,4,1016034,6081113,419,6,"",true,false,true,Win:win),
        new(k,v.EventId,2,20,5020000,10200152,419,22,"1055,1056,1057",true,false,true,Back:l),
        new(k,Op().Id,3,22,1016049,6081134,419,24,"",true,false,true,AL:0,Answer:answer,
            First:new(1016060,6093732,419,27),Second:new(1016061,6093733,419,28)),
        new(k,Op().Id,255,32,1016050,6082717,433,35,"1058",true,false,true,Pick:pick,PaidScene:true)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        var trail=steps[..i];
        Operation Token(R.SplitVisit z)=>new(z.Id,k.Owner,k.Actor);
        void Reject(R.SplitVisit z,bool stale=false,R.SplitVisit[]? prev=null){
            string t=Op().Id;
            z=z with {Id=t,Win=z.Win is {} w?w with {Result=t}:null,
                Back=z.Back is {} a?a with {Current=a.Current with {EventId=t}}:null};
            var res=r.SplitRoute(Token(z),[..(prev??trail),z],_=>stale?null:z,true);
            Check(!res.Accepted && res.Reward==null,"denial "+z);denied++;
        }
        Check(!r.SplitRoute(Token(e),[..trail,e],_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Area=513});Reject(e with {Slot=0});
        Reject(e with {Dispatched=null});Reject(e with {Finished=false});
        if(i>0)Reject(e,prev:[trail[0] with {Id="other"},..trail[1..]]);
        if(i<4)Reject(steps[4]);
        if(i==1){
            Reject(e with {Win=win with {DirectorArgument=150}});
            Reject(e with {Win=win with {Won=false}});
            Reject(e with {Win=win with {Cfc=222}});
            Check(!r.QuestTalk(Op(),67699,1016034).Accepted,"talk bypass");
        }
        if(i==2){
            Reject(e with {Back=l with {AfterVictory=false}});
            Reject(e with {Back=l with {Consumed=true}});
            Reject(e with {Back=l with {Victory=win with {Instance=888},Current=v with {Instance=888}}});
            Reject(e with {Back=l with {Victory=win with {Result="forged"},Current=v with {ResultId="forged"}}});
        }
        if(i==3){
            Reject(e with {Scene=3});Reject(e with {Scene=7});Reject(e with {AL=1});
            Reject(e with {Answer=4});Reject(e with {Answer=null});Reject(e with {Second=null});
            Reject(e with {First=e.Second,Second=e.First});
            Check(!r.QuestTalk(Op(),67699,1016049).Accepted,"direct talk");
        }
        if(i==4){
            Reject(e with {Pick=4});Reject(e with {PaidScene=false});
            Reject(e,prev:[..trail[..3],trail[3] with {Answer=answer%3+1}]);
            Check(!r.QuestComplete(Op(),67699,1016050,pick).Accepted,"bypass");
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r).SequenceEqual(prior),"early");
        if(i>0)for(int j=0;j<10;j++)Reject(e,true);
        var result=r.SplitRoute(Token(e),[..trail,e],_=>e,true);
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==4){Check(result.Cleared && result.Reward?.Gil==10000,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.SplitRoute(Token(e),[..trail,e],_=>throw new Exception(),true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+10000,"balance");
        var got=Held(r);
        for(int j=0;j<ids.Length;j++)Check(got[j]==prior[j]+(j<2?1:j==pick+2?(pick==3?7:1):0),"item");
        paths.Add((answer,pick));
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,paths=paths.Count}));
