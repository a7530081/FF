using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using T=Reimagined.Runs.BattleTransition;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
const int id=68841;
var q=book.Find(id)!;
int checks=0,orders=0,denied=0,op=0,stage=0,paid=0;
void Check(bool ok){if(!ok)throw new Exception("check "+checks);checks++;}
var key=new R.RouteKey("test","10",id,11);
Operation Op()=>new($"op{++op}",key.Owner,key.Actor);
R.Feed Visit(int i,int j,string token)=>new(key,token,813,1028951+i,new[]{7921460,7921461,7921463,7921465}[i],13+3*i,
    2002532,4-j,3-j,j,new[]{"UI8CH","UI8AL","UI8BH","UI8BL"}[i],i+1,false,1,true,false,true);
IEnumerable<int[]> Permute(int[] left){
    if(left.Length==0){yield return [];yield break;}
    foreach(int i in left)foreach(var tail in Permute(left.Where(x=>x!=i).ToArray()))yield return [i,..tail];
}
foreach(var order in Permute([0,1,2,3])){
    var progress=new QuestProgress{Seq=2,AcceptJob=1};
    for(int j=0;j<4;j++){
        var e=Visit(order[j],j,$"token{j}");
        var before=JsonSerializer.Serialize(progress);
        Check(R.FeedCredit(q,progress,e)==-1);
        foreach(var bad in new[]{e with {EventItem=0},e with {Area=0},e with {Level=7935371},
            e with {Before=0},e with {After=e.Before},e with {Result=0},e with {Committed=null},e with {Cancelled=true},
            e with {Counter="UI8AH"},e with {Bit=0},e with {Finished=false},e with {Already=true},e with {Scene=-1}}){
            Check(R.FeedCredit(q,progress,bad,true)==-1 && JsonSerializer.Serialize(progress)==before);denied++;
        }
        Check(R.FeedCredit(q,progress,e,true)==(j==3?3:2));
        if(j<3)Check(progress.Counters["UI8CL"]==3-j && progress.Counters["UI8AH"]==j+1);
        Check(R.FeedCredit(q,progress,e,true)==-1);
    }
    Check(progress.Credited==null && progress.Counters.Count==0);orders++;
}
var path=Path.GetFullPath("synthetic.json");
R Open(){
    var r=new R(JobData.LoadManifest("data/jobs"),path);
    r.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
    r.AttachQuests(book);return r;
}
using(var r=Open()){
    r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),68840,72);
    Check(r.QuestAccept(Op(),id,1028947).Entry?.Seq==1);
    Check(r.QuestInteract(Op(),id,2009814).Entry?.Seq==2);
    Check(!r.QuestTalk(Op(),id,1028951).Accepted);
}
for(int j=0;j<4;j++){
    using var r=Open();
    var o=Op();var v=Visit(j,j,o.Id);
    var other=Op();
    Check(r.ObserveFeed(other,v with {Token=other.Id},_=>v,true)==-1);
    if(j>0){
        var dup=Op();var d=Visit(j-1,j,dup.Id);
        Check(r.ObserveFeed(dup,d,_=>d,true)==-1);
    }
    Check(r.ObserveFeed(o,v,_=>throw new Exception())==-1);
    Check(r.ObserveFeed(o,v,_=>v,true)==(j==3?3:2));
    Check(r.ObserveFeed(o,v,_=>v,true)==(j==3?3:2));
}
using(var r=Open()){
    Check(r.QuestTalk(Op(),id,1028947).Entry?.Seq==4);
    var b=T.Find(id)!;
    var w=new T.Event(key,b.Stage,b.Target,b.Scene,b.Family,b.Content,b.Cfc,b.Area,123,"ask","won",true,true,true,false,true,true,null,null);
    Check(r.TestWin(Op(),w with {Won=false})==-1);
    stage=r.TestWin(Op(),w);Check(stage==5);
}
using(var r=Open()){
    Check(!r.QuestInteract(Op(),id,5020000).Accepted);
    Check(!r.QuestTalk(Op(),id,1028955).Accepted);
    var outcome=r.QuestComplete(Op(),id,1028956,-1);
    if(outcome.Cleared)paid++;
    Check(!outcome.Accepted && outcome.Reward==null);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,orders,denied,stage,paid}));
