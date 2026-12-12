using System.Text.Json;
using Reimagined.Runs;
Directory.SetCurrentDirectory(args.Single());
var catalog=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var cases=JsonSerializer.Deserialize<int[][]>(File.ReadAllBytes("cases.json"))!;
void Check(bool ok){if(!ok)throw new Exception("job location regression");}
int rejected=0;
foreach(var r in cases)
{
    int q=r[0],s=r[1],obj=r[2],zone=r[3],p=r[4],emo=r[5],limit=r[6],bit=r[7];
    var actor=new Career{CharacterId="source",ClientQuests=new ClientQuestLog()};
    var progress=new QuestProgress {Slot=0,Seq=s};
    actor.ClientQuests.Active[q]=progress;
    bool? NativeBit(string who,int id,int seq,int b)=>who=="source" && id==q && seq==s && b==bit ? false:null;
    bool Probe(int source,int seq,int area,int instance,int target,int placement,int action,bool on,string who="source") =>
        JobLocationGate.Allows(catalog,actor,who,source,seq,area,instance,target,placement,action,NativeBit,on);
    Check(Probe(q,s,zone,177,obj,p,emo,true));
    var controls=new List<bool>{
        Probe(q,s,zone,177,obj,p,emo,false),Probe(q,s,zone,177,obj,p,emo,true,"other"),
        Probe(-1,s,zone,177,obj,p,emo,true),Probe(q,s+1,zone,177,obj,p,emo,true),
        Probe(q,s,-1,177,obj,p,emo,true),Probe(q,s,zone,0,obj,p,emo,true),Probe(q,s,zone,177,-1,p,emo,true),
        Probe(q,s,zone,177,obj,-1,emo,true),Probe(q,s,zone,177,obj,p,-1,true),
        JobLocationGate.Allows(catalog,actor,"source",q,s,zone,177,obj,p,emo,(_,_,_,_)=>true,true),
        JobLocationGate.Allows(catalog,actor,"source",q,s,zone,177,obj,p,emo,(_,_,_,_)=>null,true)
    };
    progress.Counters["UI8AL"]=limit;
    controls.Add(Probe(q,s,zone,177,obj,p,emo,true));
    progress.Counters["UI8AL"]=limit-1;
    Check(Probe(q,s,zone,177,obj,p,emo,true));
    actor.ClientQuests.Completed.Add(q);controls.Add(Probe(q,s,zone,177,obj,p,emo,true));
    actor.ClientQuests.Completed.Clear();actor.ClientQuests.Active.Remove(q);controls.Add(Probe(q,s,zone,177,obj,p,emo,true));
    Check(controls.All(b=>!b) && progress.Seq==s && actor.ClientQuests.Completed.Count==0);rejected+=controls.Count;
}
Console.WriteLine(JsonSerializer.Serialize(new{loaded=catalog.Quests.Count,targets=cases.Length,stages=cases.Select(r=>(r[0],r[1])).Distinct().Count(),rejected,stageMutations=0}));
