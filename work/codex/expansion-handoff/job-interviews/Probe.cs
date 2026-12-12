using Reimagined.Runs;
using System.Text.Json;
using E=Reimagined.Runs.RunService.JobInterview;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
var inventory=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0,n=0,items=0,routes=0,rejected=0;
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
Operation Op()=>new($"job-{++n}","test","10");
int[][] permutations=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
foreach(var id in new[]{67232,67589,67548}){
    var (intro,issuer,stage,zone,slot,npc,receiver)=id switch{
        67232=>(67645,1014577,3,180,5,1014733,1014736),
        67589=>(67646,1014873,1,418,0,1014876,1014875),
        _=>(67659,1012222,2,419,1,1012221,1014925)};
    int[] places=id switch{67232=>[5919694,5919695,5919696],67589=>[5922557],_=>[5841368,5841371,5841372]};
    foreach(var order in id==67589?new int[][]{[0]}:permutations){
        var path=Path.GetFullPath($"job-{++routes}.json");
        RunService Open(){
            var s=new RunService(jobs,path);s.AttachItems(inventory,starter);s.AttachQuests(book);return s;
        }
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");s.BeforeFirst(Op(),65964,50);
            Check(!s.QuestAccept(Op(),id,issuer).Accepted,"missing intro");
            var a=s.QuestAccept(Op(),intro,issuer);
            Check(a.Entry?.Seq==255,$"intro {intro} {a.Reason}");
            Check(s.QuestComplete(Op(),intro,issuer,-1).Accepted,"intro complete");
        }
        using(var s=Open()){
            var a=s.QuestAccept(Op(),id,issuer);
            Check(a.Entry?.Seq==1,$"accept {id} {a.Reason}");
            if(stage>1)Check(s.QuestTalk(Op(),id,issuer).Entry?.Seq==2,"first");
            if(stage>2)Check(s.QuestTalk(Op(),id,1014731).Entry?.Seq==3,"second");
        }
        int mask=0;
        foreach(int j in order){
            using var s=Open();
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"stage");
            var op=Op();
            var actor=npc+j+(id==67548 && j>0?1:0);
            var e=new E("test","10",9,op.Id,id,stage,slot+j,actor,zone,places[j],j+1,mask,mask|(1<<j),true,true,true,true,false);
            Check(!s.QuestTalk(Op(),id,actor).Accepted,"generic");
            Check(!s.QuestComplete(Op(),id,receiver,-1).Accepted,"early");
            Check(s.ObserveJobInterview(op,e,(_,_,_)=>e)==-1,"off");
            foreach(var x in new[]{e with{Attempt=0},e with{Character="11"},e with{Owner="x"},e with{Stage=0},e with{Slot=99},
                e with{Placement=0},e with{Zone=1},e with{Npc=0},e with{Bit=0},e with{Before=8},e with{After=mask},
                e with{Cancelled=true},e with{Active=false},e with{Accepted=false},e with{Dispatched=false},e with{Success=false}}){
                var o=Op();var y=x with{Token=o.Id};
                Check(s.ObserveJobInterview(o,y,(_,_,_)=>y,true)==-1,"bad");rejected++;
            }
            var other=Op();
            Check(s.ObserveJobInterview(other,e with{Token=other.Id},(_,_,_)=>e,true)==-1,"receipt");
            if(mask!=0){
                var stale=Op();var wrong=e with{Attempt=8,Token=stale.Id};
                Check(s.ObserveJobInterview(stale,wrong,(_,_,_)=>wrong,true)==-1,"mixed attempts");
            }
            mask=e.After;
            int expected=mask==(1<<order.Length)-1?(id==67589?255:stage+1):stage;
            Check(s.ObserveJobInterview(op,e,(_,_,_)=>e,true)==expected,"credit "+id);
            Check(s.ObserveJobInterview(op,e,(_,_,_)=>e,true)==expected,"retry");
            var repeat=Op();var duplicate=e with{Token=repeat.Id};
            Check(s.ObserveJobInterview(repeat,duplicate,(_,_,_)=>duplicate,true)==-1,"duplicate");
        }
        using(var s=Open()){
            if(id==67232)Check(s.QuestTalk(Op(),id,1014731).Entry?.Seq==255,"last");
            if(id==67548)foreach(int target in new[]{1012222,1014980,1014931})
                Check(s.QuestTalk(Op(),id,target).Accepted,"follow");
            var paid=s.QuestComplete(Op(),id,receiver,-1);
            Check(paid.Accepted && paid.Reward?.Items.Count==4,$"reward {id} {paid.Reason}");
            Check(paid.Reward!.Items.SequenceEqual(book.Find(id)!.Rewards.Items),"item mismatch");
            items+=paid.Reward.Items.Count;
        }
        using(var s=Open()){
            Check(s.GetQuestSnapshot(Op()).Completed.Contains(id),"saved");
            Check(!s.QuestComplete(Op(),id,receiver,-1).Accepted,"twice");
        }
    }
}
int stages=0,orders=0,visits=0;
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var entry in cases.RootElement.EnumerateArray()){
    int q=entry.GetProperty("quest").GetInt32(),stage=entry.GetProperty("stage").GetInt32();
    var rows=entry.GetProperty("targets").EnumerateArray().ToArray();
    stages++;
    foreach(var order in rows.Length==3?permutations:rows.Length==2?new int[][]{[0,1],[1,0]}:new int[][]{[0]}){
        var path=Path.GetFullPath($"stage-{++orders}.json");
        RunService Open(){
            var s=new RunService(jobs,path);s.AttachQuests(book);return s;
        }
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
        }
        int mask=0,seq=stage;
        var counts=new Dictionary<string,int>();
        foreach(int j in order){
            using var s=Open();
            var current=s.GetQuestSnapshot(Op()).Active.Single();
            Check(current.Seq==stage && counts.All(x=>current.Counters.GetValueOrDefault(x.Key)==x.Value),"persistence");
            var r=rows[j];int V(int i)=>r[i].GetInt32();
            var op=Op();
            var e=new E("test","10",15,op.Id,q,stage,V(0),V(1),V(2),V(3),V(4),mask,mask|(1<<j),true,true,true,true,false);
            foreach(var x in new[]{e with{Bit=0},e with{Placement=0},e with{After=mask},e with{Slot=99},e with{Success=false}}){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.ObserveJobInterview(o,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
            }
            Check(s.ObserveJobInterview(op,e,(_,_,_)=>e)==-1,"disabled");
            var field=r[5].GetString()!;
            counts[field]=counts.GetValueOrDefault(field)+1;
            mask=e.After;
            seq=mask==(1<<rows.Length)-1?book.Find(q)!.NextSeq(stage)??255:stage;
            Check(s.ObserveJobInterview(op,e,(_,_,_)=>e,true)==seq,"visit "+q);
            var again=Op();var stale=e with{Token=again.Id};
            Check(s.ObserveJobInterview(again,stale,(_,_,_)=>stale,true)==-1,"repeated");visits++;
        }
        using(var s=Open())Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==seq && seq!=stage,"final");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,items,rejected,stages,orders,visits}));
