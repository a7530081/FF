using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"split-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
IEnumerable<int[]> Perm(int[] a){
    if(a.Length==0)yield return [];
    foreach(int j in a)foreach(var tail in Perm(a.Where(i=>i!=j).ToArray()))yield return [j,..tail];
}
foreach(var (q,only) in new[]{(67552,0),(67560,0),(70310,0),(67557,2),(67557,7),(69604,3)}){
    bool follow=q==70310;
    var stages=cases.RootElement.EnumerateArray().Where(r=>r.GetProperty("identity")[0].GetInt32()==q && (only==0 || r.GetProperty("identity")[1].GetInt32()==only))
        .OrderBy(r=>r.GetProperty("identity")[1].GetInt32()).ToArray();
    foreach(var order in Perm(Enumerable.Range(0,q==67552?3:follow?2:1).ToArray())){
        string path=Path.GetFullPath($"split-{++routes}.json");
        S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stages[0].GetProperty("identity")[1].GetInt32());
        }
        foreach(var row in stages){
            int stage=row.GetProperty("identity")[1].GetInt32(),next=row.GetProperty("next").GetInt32();
            var targets=row.GetProperty("targets").EnumerateArray().ToArray();
            int mask=0;
            var counts=new Dictionary<string,int>();
            foreach(int j in targets.Length==1?new[]{0}:order){
                int V(int i)=>targets[j][i].GetInt32();
                using var s=Open();
                var p=s.GetQuestSnapshot(Op()).Active.Single();
                Check(p.Seq==stage && counts.All(x=>p.Counters.GetValueOrDefault(x.Key)==x.Value),"restore");
                var op=Op();
                var e=new S.SplitContact("test","10",13,op.Id,q,stage,V(0),V(1),V(2),V(3),V(4),mask,
                    mask|(1<<j),true,true,true,true,false,follow?1045584:0,follow?777:0,true,follow);
                void Bad(S.SplitContact x){
                    var o=Op();var bad=x with{Token=o.Id};
                    Check(s.ObserveSplitContact(o,bad,(_,_,_)=>bad,true)==-1,"bad");rejected++;
                }
                foreach(var x in new[]{e with{Zone=0},e with{Place=0},e with{Npc=0},e with{Slot=99},e with{Bit=0},
                    e with{Attempt=0},e with{Actor="11"},e with{Cancelled=true},e with{Dispatched=false},
                    e with{Accepted=false},e with{Active=false},e with{Success=false},e with{After=0},e with{Before=99}})Bad(x);
                foreach(var extra in row.GetProperty("excluded").EnumerateArray())Bad(e with{Npc=extra.GetInt32()});
                if(only!=0){
                    int marker=row.GetProperty("marker").GetInt32();
                    if(marker!=V(3))Bad(e with{Place=marker});
                    Bad(e with{Before=1});Bad(e with{After=3});
                    Bad(e with{Effect=3595});
                }
                if(follow){
                    Bad(e with{Qualified=false});Bad(e with{Following=false});Bad(e with{Escort=0});Bad(e with{Effect=0});
                    if(stage>2){Bad(e with{Effect=778});Bad(e with{Attempt=14});}
                }
                if(mask!=0)Bad(e with{Attempt=15});
                Check(s.ObserveSplitContact(op,e,(_,_,_)=>e)==-1,"off");
                var oo=Op();var other=e with{Token=oo.Id};
                Check(s.ObserveSplitContact(oo,other,(_,_,_)=>other with{Success=false},true)==-1,"host");
                mask=e.After;
                var field=targets[j][5].GetString()!;
                counts[field]=counts.GetValueOrDefault(field)+1;
                int expected=mask==(1<<targets.Length)-1?next:stage;
                Check(s.ObserveSplitContact(op,e,(_,_,_)=>e,true)==expected,"credit "+q);
                Check(s.ObserveSplitContact(op,e,(_,_,_)=>e,true)==expected,"retry");
                Bad(e);credits++;
            }
            using var after=Open();
            Check(after.GetQuestSnapshot(Op()).Active.Single().Seq==next,"durable");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
