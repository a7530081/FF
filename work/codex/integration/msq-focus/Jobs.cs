using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

// Isolated eligibility fixtures. No persistent role, grant command, substituted weapon or completion.
internal static partial class Probe
{
    sealed record JobRoute(int QuestId, Stage[] Steps);
    sealed record JobData(JobRoute[] Quests);

    sealed partial class Session
    {
        void SeedJobEntrance()
        {
            // Only the blank actor just created by Fresh(), in this probe's private directory.
            Require(isolated.StartsWith(Output+Path.DirectorySeparatorChar,StringComparison.Ordinal)
                && Id.StartsWith("probe-hw-",StringComparison.Ordinal), "not a qualification fixture");
            var store=Field<object>(runs,"store");
            Func<object,bool> seed = state =>
            {
                var careers=(IDictionary<string,Career>)state.GetType().GetProperty("Careers")!.GetValue(state)!;
                var c=careers[Id];
                Require(c.SelectedJobId=="THM" && c.Progress.Count==1 && c.Progress["THM"].Level==50 &&
                        c.RewardedQuestIds.Count==0 && (c.ClientQuests?.Active.Count??0)==0 &&
                        (c.ClientQuests?.Completed.Count??0)==0 && (c.OptionalEntryReceipts?.Count??0)==0,
                        "nonempty qualification fixture");
                c.ClientQuests??=new();
                c.ClientQuests.Completed.UnionWith([65964,67116]);
                c.RewardedQuestIds.UnionWith([65964,67116]);
                return true;
            };
            Require((bool)store.GetType().GetMethod("UpdateUntracked")!.Invoke(store,[Id,seed])!,
                    "could not seed prior story");
        }

        public object QualifyJob(string job,int lead,int follow,JobRoute[] all)
        {
            var name="probe-hw-"+job;
            Require(visited.Add(name) && quests.Find(lead)!=null && quests.Find(follow)!=null,"missing class pair");
            var select=Act(new JsonObject{["type"]="select",["careerId"]=name,["name"]="Career Probe",
                ["startTerritory"]=130,["job"]="THM"});
            Require(select.All(x=>(string?)x["type"]!="select-failed") && Id==name && Zone==130 &&
                    !fields.Present(Id) && !host.InDuty && Read().Progress["THM"].Level==1,"select failed");
            Require(Act(new JsonObject{["type"]="inv-sync"}).Any(x=>(string?)x["type"]=="inv") &&
                    Read().ClientInventory?.Get(1000,0)!=null, "starter inventory not synchronized");
            Ready();
            runs.GrantCareerExperience(Operation(),"THM",Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
            Act(new JsonObject{["type"]="command",["name"]="auto off"});
            Require(!host.Auto,"automatic engagement");
            SeedJobEntrance();
            var frames=new List<object>();
            int repeats=0;
            JsonObject Send(JsonObject m,bool expect)
            {
                var reply=Act(m).SingleOrDefault(r=>(string?)r["type"]=="quest-result" &&
                    (long?)r["ctx"]==(long?)m["ctx"]) ?? throw new InvalidDataException("missing reply");
                Require((bool?)reply["accepted"]==expect,
                    $"{job} {m["questId"]}/{m["seq"]} {m["op"]} accepted={reply["accepted"]} reason={reply["reason"]}");
                if(expect)frames.Add(new{request=m,reply});
                return reply;
            }
            long context=0;
            foreach(int id in new[]{lead,follow})
            {
                var route=all.Single(q=>q.QuestId==id);
                foreach(var step in route.Steps)
                foreach(var site in step.Sites)
                {
                    var stop=Place(site);
                    Require(stop==null,$"{job} {id}/{step.Seq} location {site.Territory}/{site.Instance} {stop}");
                    var begin=new JsonObject{["type"]="quest-op",["ctx"]=++context,["op"]="hw-begin",
                        ["questId"]=id,["seq"]=step.Seq,["npc"]=site.Actor,["instance"]=site.Instance};
                    var ticket=Send(begin,true);
                    var next=begin.DeepClone().AsObject();
                    next["ctx"]=++context; next["op"]=step.Op; next["nonce"]=(string)ticket["nonce"]!;
                    next["scene"]=site.Scenes[^1]; next["scenes"]=JsonSerializer.SerializeToNode(site.Scenes);
                    next["result"]=1;
                    if(step.Op!="talk") next["args"]=JsonSerializer.SerializeToNode(step.Op=="accept"?new[]{1}:new[]{1,0});
                    if(site.Clips.Length>0) next["cutsceneDone"]=JsonSerializer.SerializeToNode(site.Clips);
                    if(step.Seq==255) next["choice"]=-1;
                    Send(next,true);
                    if(step.Op=="complete")
                    {
                        var before=Read();
                        var duplicate=next.DeepClone().AsObject(); duplicate["ctx"]=++context;
                        Send(duplicate,false);
                        Require(before.Gil==Read().Gil && Read().RewardedQuestIds.Contains(id),"unsafe duplicate claim");
                        repeats++;
                    }
                }
            }
            var c=Read();
            Require(c.SelectedJobId=="THM" && c.Progress[job].Level==30 && c.QualifiedJobs.Contains(job)
                    && c.OptionalEntryReceipts!.ContainsKey(job) && repeats==2,"incomplete job");
            var stamp=c.OptionalEntryReceipts![job];
            var item=c.ClientInventory!.All().Single(s=>s.Stack.ItemId==stamp.Weapon);
            var action=new JsonObject{["type"]="inv-op",["ctx"]=++context,["op"]="exchange",
                ["srcC"]=item.Container,["srcS"]=item.Slot,["srcItem"]=stamp.Weapon,["srcQ"]=1,
                ["dstC"]=1000,["dstS"]=0,["dstQ"]=1,["dstItem"]=c.ClientInventory.Get(1000,0)!.ItemId};
            var result=Act(action).Single(x=>(string?)x["type"]=="inv-result");
            var current=Read();
            Require((bool?)result["accepted"]==true && current.SelectedJobId==job &&
                current.ClientInventory!.Get(1000,13)!.ItemId==stamp.Stone &&
                current.ClientInventory.Get(1000,0)!.ItemId==stamp.Weapon,$"{job} weapon {result["reason"]}");
            using var log=new FileStream(Path.Combine(Output,job+"-frames.json"),FileMode.CreateNew,FileAccess.Write,FileShare.None);
            JsonSerializer.Serialize(log,new{frames,job=7,level=50,gil=0},Wire);
            return new{job,lead,follow,sites=frames.Count/2,repeats,level=current.Progress[job].Level,
                weapon=stamp.Weapon,stone=stamp.Stone,selected=current.SelectedJobId};
        }
    }

    public static int CheckJobs(string stage)
    {
        CheckRoot();
        using var file=new StreamWriter(Path.Combine(Output,"hw-job.log"));
        Console.SetOut(file);
        try
        {
            CheckModules(stage);
            Configure();
            foreach(var key in new[]{"HW_JOBS","HW_ENTRY","HW_QUALIFICATION","SOUL_CRYSTALS","HW_QUESTS","QUEST_VARS"})
                Environment.SetEnvironmentVariable("OF_"+key,"1");
            Environment.SetEnvironmentVariable("OF_OPTIONAL_JOBS","MCH,DRK,AST");
            Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
            string path=Path.Combine(Root,"data/original-client/quests/hw-job-sites.json");
            var all=JsonSerializer.Deserialize<JobData>(File.ReadAllBytes(path),Wire)!.Quests;
            Require(all.Length==6 && all.Sum(r=>r.Steps.Length)==19 && all.Sum(r=>r.Steps.Sum(s=>s.Sites.Length))==23,
                    "qualification inputs");
            using var session=new Session();
            var result=new List<object>();
            foreach(var entry in new[]{("MCH",67645,67232),("DRK",67646,67589),("AST",67659,67548)})
            {
                var item=session.QualifyJob(entry.Item1,entry.Item2,entry.Item3,all);
                Progress.WriteLine(JsonSerializer.Serialize(item,Wire));
                result.Add(item);
            }
            CheckModules(stage);
            using var summary=new FileStream(Path.Combine(Output,"jobs.json"),FileMode.CreateNew,FileAccess.Write,FileShare.None);
            JsonSerializer.Serialize(summary,new{stage,release,modules,profileHash,live=false,loads=1,
                assistedPlacement=true,syntheticScenes=true,prior=new[]{65964,67116},result},Wire);
            return 0;
        }
        catch(Exception e)
        {
            file.WriteLine(e);
            Console.Error.WriteLine("Job probe: "+e.GetBaseException().Message);
            return 1;
        }
        finally { Console.SetOut(Progress); }
    }
}
