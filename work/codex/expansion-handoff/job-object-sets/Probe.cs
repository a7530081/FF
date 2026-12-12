using Reimagined.Runs;
using System.Text.Json;
using E=Reimagined.Runs.RunService.ObjectSet;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int stages=0,checks=0,n=0,credited=0,rejected=0;
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
Operation Op()=>new($"single-{++n}","test","10");
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));

IEnumerable<int[]> Permute(int[] input){
    if(input.Length==0){yield return [];yield break;}
    foreach(var i in input)foreach(var tail in Permute(input.Where(x=>x!=i).ToArray()))yield return [i,..tail];
}
foreach(var entry in cases.RootElement.EnumerateArray()){
    int q=entry.GetProperty("identity")[0].GetInt32(),stage=entry.GetProperty("identity")[1].GetInt32();
    int next=entry.GetProperty("next").GetInt32();
    var groups=entry.GetProperty("groups").EnumerateArray().ToArray();
    int[] items=entry.GetProperty("items").EnumerateArray().Select(x=>x[0].GetInt32()).ToArray();
    stages++;
    foreach(var order in Permute(Enumerable.Range(0,groups.Length).ToArray()))
    foreach(var assignment in Permute(items)){
        var path=Path.GetFullPath($"set-{++credited}.json");
        RunService Open(){
            var s=new RunService(jobs,path);s.AttachQuests(book);return s;
        }
        var op=Op();
        int mask=0;
        var visits=order.Select((j,i)=>{
            var g=groups[j];
            int V(string k)=>g.GetProperty(k).GetInt32();
            long encounter=100+j;
            var kills=g.GetProperty("enemies").EnumerateArray().Select((x,r)=>
                new RunService.JobEnemyReceipt(encounter,x[0].GetInt32(),x[1].GetInt32(),r+1,r+1,r,r+1,true,true,true)).ToArray();
            var before=mask;mask|=1<<(V("bit")-1);
            int item=items.Length switch {0=>0,1=>items[0],_=>assignment[i]};
            int prior=items.Length==1?i:0;
            return new RunService.PointVisit(V("obj"),V("slot"),V("zone"),V("place"),V("bit"),V("area"),
                before,mask,true,true,false,kills.Length>0?encounter:0,kills,item,prior,item>0?prior+1:0);
        }).ToArray();
        var e=new E("test","10",5,op.Id,q,stage,true,true,visits);
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
            Check(s.ObserveObjectSet(op,e,(_,_,_)=>e)==-1,"disabled");
            void Bad(E x){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.ObserveObjectSet(o,bad,(_,_,_)=>bad,true)==-1,"bad "+q);rejected++;
            }
            Bad(e with{Confirmed=false});Bad(e with{Dispatched=false});Bad(e with{Attempt=0});
            Bad(e with{Visits=visits.Skip(1).ToArray()});
            for(int i=0;i<visits.Length;i++){
                var v=visits[i];
                void Wrong(RunService.PointVisit w){
                    var arr=visits.ToArray();arr[i]=w;Bad(e with{Visits=arr});
                }
                Check(!s.QuestInteract(Op(),q,v.Obj).Accepted,"generic");
                Wrong(visits[(i+1)%visits.Length]);Wrong(v with{Active=false});Wrong(v with{Cancelled=true});
                Wrong(v with{Place=0});Wrong(v with{Area=v.Area+1});Wrong(v with{Slot=99});Wrong(v with{Before=55});
                Wrong(v with{After=v.Before});Wrong(v with{Item=1});Wrong(v with{Balance=v.Balance+1});
                if(v.Kills.Length>0){
                    Wrong(v with{Kills=[]});
                    foreach(var bad in new[]{v.Kills[0] with{Encounter=1},v.Kills[0] with{Death=0},v.Kills[0] with{Attributed=false},
                        v.Kills[0] with{Placement=0}}){
                        var arr=v.Kills.ToArray();arr[0]=bad;Wrong(v with{Kills=arr});
                    }
                }
            }
            var stale=Op();var test=e with{Token=stale.Id};
            Check(s.ObserveObjectSet(stale,test,(_,_,_)=>test with{Attempt=8},true)==-1,"host");
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"unchanged");
            var host=JsonSerializer.Deserialize<E>(JsonSerializer.Serialize(e))!;
            Check(s.ObserveObjectSet(op,e,(_,_,_)=>host,true)==next,"credit "+q);
        }
        using(var s=Open()){
            Check(s.ObserveObjectSet(op,e,(_,_,_)=>e,true)==next,"retry");
            var o=Op();var dup=e with{Token=o.Id};
            Check(s.ObserveObjectSet(o,dup,(_,_,_)=>dup,true)==-1,"duplicate");
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==next,"durable");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,stages,credited,rejected}));
