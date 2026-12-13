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
var paths=new SortedSet<int>();
using(var off=new R(jobs,Path.GetFullPath("default.json"))){
    off.AttachItems(items,starter);off.AttachQuests(book);
    off.CreateCharacter(Op(),"GLA");off.BeforeContactChain(Op(),68840,72);
    Check(off.QuestAccept(Op(),68841,1028947).Entry?.Seq==1,"off");
}
IEnumerable<int[]> Permute(int[] left){
    if(left.Length==0){yield return [];yield break;}
    foreach(int i in left)foreach(var tail in Permute(left.Where(x=>x!=i).ToArray()))yield return [i,..tail];
}
int run=0;
foreach(var order in Permute([0,1,2,3])){
    run++;
    var k=new R.RouteKey("offline","10",68841,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"scout-{run}.json"));
        r.AttachItems(items,starter);r.AttachQuests(book);r.AttachScoutRoute(true);return r;
    }
    int[] ids=[26740,26741,26742,26743];
    int[] Held(R r)=>ids.Select(id=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
    long balance;
    int[] prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),68840,72);
        Check(!r.QuestAccept(Op(),68841,1028947).Accepted,"accept bypass");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    var win=new BattleTransition.Event(k,4,1028955,31,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",185,662,861,run+100,
        "confirm",Op().Id,true,true,true,false,true,true,null,null);
    var back=new R.ScoutReturn(win.Instance,win.Result,813,7935372,1028955,7921433,true,true,43,true,true,816,true);
    R.ScoutVisit Feed(int i,int j){
        var key=k;var token=Op().Id;
        R.Feed f=new(key,token,813,1028951+i,new[]{7921460,7921461,7921463,7921465}[i],13+3*i,
            2002532,4-j,3-j,j,new[]{"UI8CH","UI8AL","UI8BH","UI8BL"}[i],i+1,false,1,true,false,true);
        return new(k,token,2,f.Npc,f.Level,813,true,false,true,Trade:f);
    }
    R.ScoutVisit[] steps=[
        new(k,Op().Id,0,1028947,7921385,813,true,false,true),
        new(k,Op().Id,1,2009814,7935371,813,true,false,true),
        ..order.Select((idx,j)=>Feed(idx,j)),
        new(k,Op().Id,3,1028947,7921385,813,true,false,true),
        new(k,win.Result,4,1028955,7921433,813,true,false,true,Win:win,Scene:31),
        new(k,Op().Id,5,1028955,7921433,813,true,false,true,Back:back),
        new(k,Op().Id,255,1028956,7921472,816,true,false,true,Scene:44,PaidScene:true)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        var trail=steps[..i];
        Operation Token(R.ScoutVisit z)=>new(z.Id,k.Owner,k.Actor);
        void Reject(R.ScoutVisit z,bool stale=false,R.ScoutVisit[]? prev=null){
            string t=Op().Id;
            z=z with {Id=t,Win=z.Win is {} w?w with {Result=t}:null,
                Trade=z.Trade is {} a?a with {Token=t}:null};
            var res=r.ScoutRoute(Token(z),[..(prev??trail),z],_=>stale?null:z,true);
            Check(!res.Accepted && res.Reward==null,"denial "+z);denied++;
        }
        if(i==0){
            r.AttachScoutRoute();
            Check(!r.ScoutRoute(Token(e),[e],_=>throw new Exception(),true).Accepted,"disabled");
            r.AttachScoutRoute(true);
        }
        Check(!r.ScoutRoute(Token(e),[..trail,e],_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Area=513});Reject(e with {Dispatched=null});
        if(e.Trade is {} f){
            Reject(e with {Trade=f with {After=f.Before}});
            Reject(e with {Trade=f with {Committed=null}});
            Reject(e with {Trade=f with {Counter="UI8AH"}});
            if(i>2)Reject(Feed(order[0],i-2));
        }
        if(i==7)Reject(e with {Win=win with {Won=false}});
        if(i==8){
            foreach(var bad in new[]{back with {Instance=0},back with {Won=""},back with {Range=7921433},
                back with {Arrived=null},back with {Talked=false},back with {Scene=42},back with {Answer=false},
                back with {Moved=null},back with {Destination=813},back with {Observed255=false}})
                Reject(e with {Back=bad});
            Reject(e,prev:[..trail[..7],trail[7] with {Scene=43}]);
        }
        if(i==9){
            Reject(e with {PaidScene=null});Reject(e with {Scene=43});
            Reject(e,prev:[..trail[..8],trail[8] with {Back=null}]);
            Check(!r.QuestComplete(Op(),68841,1028956,-1).Accepted,"bypass");
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r).SequenceEqual(prior),"early");
        if(i>0)for(int j=0;j<10;j++)Reject(e,true);
        var result=r.ScoutRoute(Token(e),[..trail,e],_=>e,true);
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==9){Check(result.Cleared && result.Reward?.Gil==0,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.ScoutRoute(Token(e),[..trail,e],_=>throw new Exception(),true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+0,"balance");
        var got=Held(r);
        for(int j=0;j<ids.Length;j++)Check(got[j]==prior[j]+1,"item");
        paths.Add(run);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,paths=paths.Count}));
