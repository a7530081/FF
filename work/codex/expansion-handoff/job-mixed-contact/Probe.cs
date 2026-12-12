using Reimagined.Runs;
using System.Text.Json;
using E=Reimagined.Runs.RunService.JobMixedContact;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int stages=0,checks=0,n=0,credited=0,rejected=0;
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
Operation Op()=>new($"single-{++n}","test","10");
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var entry in cases.RootElement.EnumerateArray()){
    int V(int i)=>entry.GetProperty("identity")[i].GetInt32();
    int q=V(0),stage=V(1),next=entry.GetProperty("next").GetInt32();
    stages++;
    var enemies=entry.GetProperty("enemies").EnumerateArray().ToArray();
    int[][] orders=enemies.Length switch {0=>[[]],9=>[Enumerable.Range(0,9).ToArray(),Enumerable.Range(0,9).Reverse().ToArray()],1=>[[0]],2=>[[0,1],[1,0]],_=>[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]]};
    foreach(var order in orders){
        var path=Path.GetFullPath($"{q}-{stage}-{credited}.json");
        RunService Open(){
            var s=new RunService(jobs,path);s.AttachQuests(book);return s;
        }
        var op=Op();
        var kills=order.Select((j,i)=>new RunService.JobEnemyReceipt(42,enemies[j][0].GetInt32(),
            enemies[j][1].GetInt32(),100+j,100+j,i,i+1,true,true,true)).ToArray();
        var e=new E("test","10",11,op.Id,42,q,stage,V(2),V(3),V(4),V(5),V(6),V(7),true,false,true,true,false,true,kills);
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
            Check(!s.QuestTalk(Op(),q,e.Npc).Accepted,"generic");
            Check(s.ObserveJobMixedContact(op,e,(_,_,_)=>e)==-1,"off");
            void Bad(E x){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.ObserveJobMixedContact(o,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
            }
            foreach(var x in new[]{e with{Attempt=0},e with{Character="11"},e with{Stage=255},e with{Slot=99},
                e with{Npc=0},e with{Zone=0},e with{Placement=0},e with{FlagBefore=true},e with{Active=false},
                e with{InteractionSucceeded=false},e with{Dispatched=false},e with{Confirmed=false},
                e with{Cancelled=true},e with{Marker=0},e with{Range=1}})Bad(x);
            foreach(var obj in entry.GetProperty("side").EnumerateArray()){
                Check(!s.QuestInteract(Op(),q,obj.GetInt32()).Accepted,"side");
                Bad(e with{Npc=obj.GetInt32()});
            }
            if(kills.Length>0)Bad(e with{Kills=kills.Skip(1).ToArray()});
            else Bad(e with{Kills=[new RunService.JobEnemyReceipt(42,1,1,1,1,0,1,true,true,true)]});
            if(e.Marker!=e.Placement)Bad(e with{Placement=e.Marker});
            for(int i=0;i<kills.Length;i++){
                var k=kills[i];
                foreach(var wrong in new[]{k with{Encounter=41},k with{Spawn=0},k with{Death=1010},k with{Base=0},
                    k with{Placement=1},k with{Before=1+i},k with{After=i},k with{Appeared=false},
                    k with{Defeated=false},k with{Attributed=false}}){
                    var a=kills.ToArray();a[i]=wrong;Bad(e with{Kills=a});
                }
            }
            if(kills.Length>1){
                var a=kills.ToArray();a[1]=a[1] with{Spawn=a[0].Spawn,Death=a[0].Death};Bad(e with{Kills=a});
                a=kills.ToArray();a[1]=a[1] with{Placement=a[0].Placement,Base=a[0].Base};Bad(e with{Kills=a});
            }
            var o=Op();var test=e with{Token=o.Id};
            Check(s.ObserveJobMixedContact(o,test,(_,_,_)=>test with{Attempt=12},true)==-1,"host");
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"mutated");
            Check(s.ObserveJobMixedContact(op,e,(_,_,_)=>e with{Kills=kills.ToArray()},true)==next,"credit");credited++;
        }
        using(var s=Open()){
            Check(s.ObserveJobMixedContact(op,e,(_,_,_)=>e,true)==next,"retry");
            var o=Op();var dup=e with{Token=o.Id};
            Check(s.ObserveJobMixedContact(o,dup,(_,_,_)=>dup,true)==-1,"repeat");
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==next,"saved");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,stages,credited,rejected}));
