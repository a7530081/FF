using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.OriginalFront;
#if LOCAL_MAPS
using Reimagined.Server;
#endif

try { return Run(args.Single()); }
catch (Exception ex)
{
    Console.Error.WriteLine(ex);
    return 1;
}

static int Run(string root)
{
    // All writes are synthetic and per run. The service never sees a path to the player's store.
    var dir = new DirectoryInfo(Environment.CurrentDirectory);
    const string prefix = "compiled-routes-";
    if (dir.Parent?.FullName != Path.Combine(root,"work","codex","cache") ||
        !dir.Name.StartsWith(prefix,StringComparison.Ordinal) ||
        !Guid.TryParseExact(dir.Name[prefix.Length..],"N",out _) || dir.Attributes.HasFlag(FileAttributes.ReparsePoint))
        throw new InvalidOperationException("Use check.ps1.");
    var scratch = Path.Combine(dir.FullName,"synthetic");
    if (Directory.Exists(scratch)) throw new InvalidOperationException("Expected new test directory.");
    Directory.CreateDirectory(scratch);
    var data = Path.Combine(root,"data","original-client");
    var original = QuestCatalog.Load(Path.Combine(data,"quests","playable.json"));
    var skills = JobData.LoadManifest(Path.Combine(root,"data","jobs"));
    var items = ItemCatalog.Load(Path.Combine(data,"items","items.json"));
    var starter = StarterData.Load(root);
    int checks=0,serial=0;
    void Check(bool ok,string why)
    {
        if (!ok) throw new InvalidDataException(why);
        ++checks;
    }
    static int I(JsonElement j,string property)=>j.GetProperty(property).GetInt32();
    static int[] ListOf(JsonElement j,string property)=>j.GetProperty(property).EnumerateArray().Select(n=>n.GetInt32()).ToArray();
    string manifestText=File.ReadAllText(Path.Combine(data,"quests","expansion-routes.json")).Replace("\r\n","\n",StringComparison.Ordinal);
    string manifestSha256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
        System.Text.Encoding.UTF8.GetBytes(manifestText))).ToLowerInvariant();
    using var source=JsonDocument.Parse(manifestText);
    var rows=source.RootElement.GetProperty("quests").EnumerateArray().ToDictionary(x=>I(x,"questId"));
    Check(I(source.RootElement,"schema")==1 && rows.Count>0,"Expected a nonempty route manifest.");
    var all=rows.Keys.Order().ToArray();
    var previous=rows.ToDictionary(p=>p.Key,p=>ListOf(p.Value,"previous").Single());
    var zones=rows.ToDictionary(p=>p.Key,p=>p.Value.GetProperty("steps").EnumerateArray()
        .Select(s=>I(s,"territory")).Distinct().Order().ToArray());
    var regionIds=zones.Values.SelectMany(z=>z).Distinct().Order().ToArray();
    var starts=all.Where(i=>!rows.ContainsKey(previous[i])).ToArray();
    var chains=new Dictionary<int,int[]>();
    foreach(int id in all)
    {
        var chain=new List<int>();
        for (int q=id;rows.ContainsKey(q);q=previous[q])
        {
            Check(!chain.Contains(q),$"Cyclic predecessor at {q}");
            chain.Add(q);
        }
        chain.Reverse();
        chains[id]=chain.ToArray();
    }
    string[] flags=["OF_SCENES_NEW","OF_E27_EXPANSION_NPCS","OF_EXPANSION_TERRAIN","OF_EXPANSION_ROUTES"];
    void Set(string key,string? value)=>Environment.SetEnvironmentVariable(key,value);
    ExpansionQuestBridge Attach(Func<int,bool> served)=>ExpansionQuestBridge.Attach(original,root,served,_=>{},items);
    Check(all.All(q=>original.Find(q)==null),"Baseline collision.");
    Check(ReferenceEquals(Attach(_=>true).Catalog,original),"Routes enabled by default.");
    var projections=rows.Where(p=>p.Value.GetProperty("requiresSceneProof").GetBoolean())
                  .Select(p=>p.Key).Order().ToArray();
    var exits=new Dictionary<int,int>();
    foreach (var (id,row) in rows)
    {
        // Re-evaluate actual playback order against the independent source. Never
        // pair another NPC's FadeIn with the click that has already ended.
        using var script=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"data","story","scenes",id+".json")));
        var raw=script.RootElement.GetProperty("scenes").EnumerateArray().ToDictionary(s=>I(s,"scene"));
        var expected=new List<(int Seq,int Scene,int Index)>();
        foreach (var step in row.GetProperty("steps").EnumerateArray())
        {
            (int Seq,int Scene,int Index)? last=null;
            foreach (int number in ListOf(step,"scenes"))
                foreach (var call in raw[number].GetProperty("steps").EnumerateArray())
                    switch (call.GetProperty("method").GetString())
                    {
                        case "FadeIn": last=null; break;
                        case "FadeOut": last=(I(step,"seq"),number,I(call,"i")); break;
                    }
            if (last is {} site) expected.Add(site);
        }
        var actual=row.GetProperty("terminalFadeSites").EnumerateArray().Select(x=>(I(x,"seq"),I(x,"scene"),I(x,"i")));
        Check(expected.SequenceEqual(actual),$"Terminal fade mismatch {id}");
        if (expected.Count!=0) exits.Add(id,expected.Count);
    }
    var clips=projections.Union(exits.Keys).Order().ToArray();
    Check(projections.Length==4 && exits.Count==17 && exits.Values.Sum()==24 &&
        projections.Intersect(exits.Keys).Order().SequenceEqual([67988,70287]) && clips.SequenceEqual(all),
        "Review route visibility before changing the trial gate.");
    var gates=flags.Append("OF_EXPANSION_SCENE_PROOF").ToArray();
    var gateSets=new List<object>();
    int primaryMask=(1<<flags.Length)-1;
    for(int bits=0;bits<(1<<gates.Length);++bits)
    {
        for(int b=0;b<gates.Length;++b) Set(gates[b],(bits&(1<<b))==0 ? "0":"1");
        var limited=Attach(_=>true);
        var expected=all.Where(q=>(bits&primaryMask)==primaryMask &&
                                  ((bits&~primaryMask)!=0 || !clips.Contains(q))).ToArray();
        var selected=all.Where(q=>limited.Catalog.Find(q)!=null).ToArray();
        Check(expected.SequenceEqual(selected) &&
              limited.Catalog.Quests.Count==original.Quests.Count+expected.Length &&
              (expected.Length!=0 || ReferenceEquals(limited.Catalog,original)),$"Gate combination {bits}");
        foreach(int id in selected)
        {
            var quest=limited.Catalog.Find(id)!;
            var steps=rows[id].GetProperty("steps").EnumerateArray()
                .Select(s=>(I(s,"seq"),s.GetProperty("op").GetString() is "complete" ? "report" : s.GetProperty("op").GetString(),I(s,"npc")));
            Check(quest.IsTrial && quest.Steps.Select(s=>(s.Seq,(string?)s.Type,s.TargetNpcs.Single())).SequenceEqual(steps) &&
                  quest.Capabilities.All(c=>limited.Catalog.ServedFor(quest,c)),$"Subset {bits} quest {id}");
        }
        gateSets.Add(new { enabled=gates.Where((_,b)=>(bits&(1<<b))!=0).ToArray(),selected });
    }
    File.WriteAllText(Path.Combine(dir.FullName,"gates.json"),JsonSerializer.Serialize(new { manifestSha256,gateSets })+"\n");
    foreach(var invalid in new string?[]{null,"0","true","01"})
    {
        Set("OF_EXPANSION_SCENE_PROOF",invalid);
        var limited=Attach(_=>true);
        foreach(var q in all)
            Check((limited.Catalog.Find(q)!=null)==!clips.Contains(q),$"Clip gate {q} value={invalid}");
    }
    Set("OF_EXPANSION_SCENE_PROOF","1");
    Set("OF_EXPANSION_QUEST_TRIAL","67136,67136");
    Check(ReferenceEquals(Attach(_=>true).Catalog,original),"Invalid manual selection opened the batch.");
    Set("OF_EXPANSION_QUEST_TRIAL","67136");
    var mixed=Attach(_=>true);
    Check(mixed.Catalog.Find(67136)?.IsTrial==true && all.All(q=>mixed.Catalog.Find(q)?.IsTrial==true) &&
          mixed.Catalog.Quests.Count==original.Quests.Count+all.Length+1,"Failed to mix reviewed and compiled conversations.");
    Set("OF_EXPANSION_QUEST_TRIAL",null);
    Check(ReferenceEquals(Attach(_=>false).Catalog,original),"No territory served.");
    var blockedZone=regionIds.OrderByDescending(z=>all.Count(q=>zones[q].Contains(z))).First();
    var subset=Attach(z=>z!=blockedZone);
    foreach(int q in all)
        Check((subset.Catalog.Find(q)!=null)==!zones[q].Contains(blockedZone),$"Zone isolation {q}/{blockedZone}");

    void Batch(string mode,Func<int,bool> served,Func<ExpansionQuestSite,Vector3?> stand)
    {
        int beginning=checks,rejected=0,settled=0,operations=0,reloaded=0,clipped=0,bareRejected=0,retaken=0;
        Check(items.CategoryAllows(142,"PGL") && !items.CategoryAllows(142,"CRP"),"Unexpected role category");
        var exp=Attach(served);
        var catalog=exp.Catalog;
        var projection=ExpansionQuestTrials.Load(original,root,null,true,served,items,Console.WriteLine);
        var kept=all.Where(q=>zones[q].All(served)).ToArray();
        var unavailable=all.Except(kept).ToArray();
        Check(projection.Routes.Keys.Order().SequenceEqual(kept) && catalog.Quests.Count==original.Quests.Count+kept.Length,
            mode+" unexpected route selection: "+string.Join(',',kept.Except(projection.Routes.Keys)));
        if (mode=="rules") CatalogCost.Report(original,catalog,all,manifestSha256,dir.FullName);
        var placements=new Dictionary<(int,int),Vector3>();
        var perRoute=new List<object>();
        var standing=new List<object>();
        var failures=new List<string>();
        var completed=new SortedSet<int>();
        var linked=new SortedSet<int>();
        foreach(int id in kept)
        {
            var trial=projection.Routes[id];
            var route=rows[id];
            var q=catalog.Find(id)!;
            Check(trial.Compiled && trial.RequiresSceneProof==clips.Contains(id) &&
                  q.IsTrial && q.Previous.SequenceEqual([previous[id]]) && q.PreviousJoin=="all" &&
                exp.Contains(id) && exp.Contains(previous[id]) && q.Level==I(route,"level") &&
                q.Capabilities.All(c=>catalog.ServedFor(q,c)),"unavailable definition "+id);
            using var sheet=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data","story","msq","quests",id+".json")));
            var r=sheet.RootElement.GetProperty("rewards");
            (int,int,bool)[] Rewards(string key)=>r.GetProperty(key).EnumerateArray().Select(i=>
                (I(i,"itemId"),I(i,"count"),i.TryGetProperty("hq",out var h) && h.GetBoolean())).ToArray();
            Check(q.Rewards.Gil==I(r,"gil") && q.Rewards.ExpFactor==I(r,"expFactor") &&
                  q.Rewards.Items.Select(i=>(i.ItemId,i.Count,i.Hq)).SequenceEqual(Rewards("items")) &&
                  q.Rewards.OptionalItems.Select(i=>(i.ItemId,i.Count,i.Hq)).SequenceEqual(Rewards("optionalItems")),
                "reward sheet "+id);
            Check(trial.Sites.Count==route.GetProperty("steps").GetArrayLength(),"step count "+id);
            foreach(var site in trial.Sites)
            {
                var step=route.GetProperty("steps").EnumerateArray().Single(s=>I(s,"seq")==site.Seq);
                var p=step.GetProperty("position");
                Check(site.Npc==I(step,"npc") && site.Instance==I(step,"instance") && site.Territory==I(step,"territory") &&
                      site.Op==step.GetProperty("op").GetString() && site.Scenes.SequenceEqual(ListOf(step,"scenes")) &&
                      site.RequiredClips.SequenceEqual(ListOf(step,"cutscenes")) &&
                      Vector3.DistanceSquared(site.Position,new(p[0].GetSingle(),p[1].GetSingle(),p[2].GetSingle()))<0.000004f,
                    $"host site {id}/{site.Seq}");
                if (stand(site) is {} feet && Vector3.DistanceSquared(feet,site.Position)<=36)
                {
                    placements.Add((id,site.Seq),feet);
                    if (mode=="terrain") standing.Add(new { id,site.Seq,site.Territory,site.Instance,
                        position=new[]{feet.X,feet.Y,feet.Z},distance=Vector3.Distance(feet,site.Position) });
                }
                else failures.Add($"{id}/{site.Seq} no standing position near {site.Instance} in {site.Territory}");
            }
        }

        void Replay(int target,int choice)
        {
            var chain=chains[target];
            int first=chain[0],prior=previous[first];
            Check(starts.Contains(first) && !rows.ContainsKey(prior),"Synthetic predecessor within compiled chain.");
            string label=$"{mode}-{target}-{choice}";
            string path=Path.Combine(scratch,label+".json");
            const string owner="local", job="PGL";
            string actor="subject";
            int zone=0;
            Vector3? feet=null;
            Operation Op(string name)=>new(name+"-"+ ++serial,owner,actor);
            RunService Open()
            {
                var result=new RunService(skills,path,saveMode:SaveMode.Deferred){ QuestLockInterim=false };
                result.AttachItems(items,starter);
                result.AttachQuests(catalog);
                return result;
            }
            var runs=Open();
            try
            {
                QuestSnapshot Read()=>runs.GetQuestSnapshot(Op("snapshot"));
                Career State()=>runs.GetCharacter(owner,actor).Career;
                string Fingerprint()=>JsonSerializer.Serialize(State());
                QuestHost Connect()=>new(runs,Op,_=>{})
                {
                    CurrentTerritory=()=>zone,FieldPosition=()=>feet,
                    ExpansionGate=(id,action,msg)=>!exp.Contains(id) || exp.Allow(id,action,msg,zone,feet,Read)
                };
                var host=Connect();
                JsonObject Send(JsonObject msg,bool bare=false)
                {
                    var front=bare ? new QuestHost(runs,Op,_=>{}) { CurrentTerritory=()=>zone,FieldPosition=()=>feet } : host;
                    return JsonSerializer.SerializeToNode(front.Handle(msg.DeepClone().AsObject()))!.AsObject();
                }
                void Deny(JsonObject msg,string why,bool bare=false)
                {
                    var before=Fingerprint();
                    var answer=Send(msg,bare);
                    if (bare) ++bareRejected;
                    Check((bool?)answer["accepted"]==false && answer["reward"]==null && Fingerprint()==before,label+" "+why);
                    ++rejected;
                }
                void Reload()
                {
                    runs.Flush();
                    string before=Fingerprint();
                    runs.Dispose();
                    runs=Open();
                    host=Connect();
                    Check(before==Fingerprint(),label+" persisted state changed");
                    ++reloaded;
                }
                void Level(int targetLevel)
                {
                    int current=Read().Level;
                    if (current<targetLevel) runs.GrantCareerExperience(Op("level"),job,
                        Enumerable.Range(current,targetLevel-current).Sum(RunService.CareerExperienceToNext));
                    Check(Read().Level>=targetLevel,label+" level not reached");
                }
                runs.CreateCharacter(Op("create"),job);
                _=runs.GetInventorySnapshot(Op("inventory"));
                Check(Read().Completed.Count==0,label+" fresh journal");
                foreach(int protectedId in chain.Prepend(prior))
                foreach(bool bare in new[]{false,true})
                {
                    var before=Fingerprint();
                    var answer=Send(new JsonObject{["type"]="quest-grant",["quests"]=new JsonArray(12345,protectedId)},bare);
                    Check((string?)answer["type"]=="quest-state" && before==Fingerprint(),
                        $"{label} atomic grant rejection {protectedId}, bare host={bare}");
                    if (bare) ++bareRejected;
                    ++rejected;
                }
                foreach(var id in chain)
                {
                    var route=projection.Routes[id];
                    var q=catalog.Find(id)!;
                    var sites=route.Sites;
                    int picked=q.Rewards.OptionalItems.Count==0 ? -1 : id==target ? choice : 0;
                    void At(ExpansionQuestSite s) { zone=s.Territory; feet=placements[(id,s.Seq)]; }
                    JsonObject Request(ExpansionQuestSite s)
                    {
                        var row=rows[id].GetProperty("steps").EnumerateArray().Single(t=>I(t,"seq")==s.Seq);
                        var msg=new JsonObject {
                            ["type"]="quest-op",["ctx"]=(long)++serial,["questId"]=id,["op"]=s.Op,
                            ["seq"]=s.Seq,["npc"]=s.Npc,["instance"]=s.Instance,
                            ["scene"]=s.Scenes[^1],["scenes"]=JsonSerializer.SerializeToNode(s.Scenes),["result"]=1
                        };
                        if (s.Op=="complete") msg["choice"]=picked;
                        var cut=ListOf(row,"cutscenes");
                        if (cut.Length!=0) msg["cutsceneDone"]=JsonSerializer.SerializeToNode(cut);
                        return msg;
                    }
                    At(sites[0]);
                    if (id==first)
                    {
                        // Only the prerequisite outside the pack is synthetic. A second
                        // character should not inherit that prerequisite through its owner.
                        runs.QuestGrant(Op("fixture"),[prior]);
                        actor="missing-prior";
                        runs.CreateCharacter(Op("peer"),job);
                        Level(q.Level);
                        Deny(Request(sites[0]),"missing prerequisite at required level");
                        Check(!runs.QuestAccept(Op("no-prior"),id,q.IssuerNpc).Accepted,
                            label+" missing prerequisite in rules");
                        actor="subject";
                        Level(q.Level-1);
                        Deny(Request(sites[0]),"below minimum level");
                    }
                    else
                    {
                        Check(State().RewardedQuestIds.Contains(previous[id]) && Read().Completed.Contains(previous[id]),
                            label+" missing natural predecessor");
                        linked.Add(id);
                    }
                    Level(q.Level);
                    if (id==target && choice<=0)
                    {
                        // Interrupt once before the real replay. Ensure abandoning an open route does
                        // not strand the journal, pay a reward, or satisfy the next conversation.
                        var opening=Send(Request(sites[0]));
                        Check((bool?)opening["accepted"]==true && opening["reward"]==null &&
                              Read().Active.Single(a=>a.Quest==id).Seq==sites[1].Seq,label+" initial acceptance");
                        var cancel=new JsonObject { ["type"]="quest-op",["op"]="abandon",["questId"]=id };
                        var left=Send(cancel);
                        Check((bool?)left["accepted"]==true && (bool?)left["cleared"]==true &&
                              (bool?)left["completeFlag"]==false && left["reward"]==null &&
                              !Read().Completed.Contains(id) && !Read().Active.Any(a=>a.Quest==id) &&
                              !State().RewardedQuestIds.Contains(id),label+" abandoned route retained");
                        Deny(cancel,"second abandonment");
                        At(sites[1]);
                        Deny(Request(sites[1]),"expired step after abandonment");
                    }
                    for(int i=0;i<sites.Count;++i)
                    {
                        var s=sites[i];
                        At(s);
                        var msg=Request(s);
                        if (choice<=0)
                        {
                            Deny(msg,$"{id}/{s.Seq} host with no gate",bare:true);
                            // Same scene, same position and journal, but a noncombat class in the server snapshot.
                            Check(!exp.Allow(id,s.Op,msg,zone,feet,()=>Read() with {Job="CRP",JobId=8}),
                                $"{label} {id}/{s.Seq} wrong class");
                            foreach(string flag in gates)
                            {
                                Set(flag,"0");
                                try
                                {
                                    if (flag=="OF_EXPANSION_SCENE_PROOF" && !route.RequiresSceneProof)
                                        Check(exp.Allow(id,s.Op,msg,zone,feet,Read),label+" unnecessary proof gate");
                                    else Deny(msg,flag+" closed after catalog registration");
                                }
                                finally { Set(flag,"1"); }
                            }
                            if (s.Scenes.Length>1)
                            {
                                var truncated=msg.DeepClone().AsObject();
                                truncated["scenes"]=new JsonArray(s.Scenes[^1]);
                                Deny(truncated,"only final scene returned");
                                var reversed=msg.DeepClone().AsObject();
                                reversed["scenes"]=JsonSerializer.SerializeToNode(s.Scenes.Reverse());
                                Deny(reversed,"scenes returned in reverse order");
                            }
                            void Bad(string field,JsonNode value)
                            {
                                var bad=msg.DeepClone().AsObject();
                                bad[field]=value;
                                Deny(bad,$"{id}/{s.Seq} {field}");
                            }
                            Bad("instance",0);
                            Bad("eobj",s.Instance);
                            Bad("items",new JsonArray());
                            Bad("npc",0);
                            Bad("seq",-1);
                            Bad("scene",int.MaxValue);
                            Bad("scenes",new JsonArray(s.Scenes[0],s.Scenes[0]));
                            Bad("cancelled",true);
                            Bad("result",0);
                            if (s.Op=="complete") Bad("choice",int.MaxValue);
                            if (msg.ContainsKey("cutsceneDone"))
                            {
                                var missing=msg.DeepClone().AsObject();
                                missing.Remove("cutsceneDone");
                                Deny(missing,"missing cutscene return");
                                Bad("cutsceneDone",new JsonArray(s.RequiredClips[0],s.RequiredClips[0]));
                                if (s.RequiredClips.Length>1)
                                {
                                    Bad("cutsceneDone",JsonSerializer.SerializeToNode(s.RequiredClips.Reverse())!);
                                    Bad("cutsceneDone",new JsonArray(s.RequiredClips[^1]));
                                }
                            }
                            Bad("cutsceneDone",new JsonArray());
                            Bad("cutsceneDone",new JsonArray(int.MaxValue));
                            zone=-1;
                            Deny(msg,"wrong territory");
                            zone=s.Territory;
                            feet=s.Position+Vector3.UnitX*6.1f;
                            Deny(msg,"outside interaction range");
                            feet=null;
                            Deny(msg,"no trusted position");
                            if (i+1<sites.Count)
                            {
                                At(sites[i+1]);
                                Deny(Request(sites[i+1]),"future step");
                            }
                            At(s);
                            if (i==1) Reload();
                        }
                        var old=State();
                        int level=Read().Level;
                        var answer=Send(msg);
                        Check((bool?)answer["accepted"]==true,$"{label} {id}/{s.Seq} refused {answer["reason"]}");
                        ++operations;
                        if (id==target && i==0 && choice<=0) ++retaken;
                        if (msg.ContainsKey("cutsceneDone")) ++clipped;
                        Deny(msg,"same callback repeated");
                        if(i+1<sites.Count)
                        {
                            Check((int?)answer["entry"]?["seq"]==sites[i+1].Seq && answer["reward"]==null &&
                                  Read().Active.Single(a=>a.Quest==id).Seq==sites[i+1].Seq && !State().RewardedQuestIds.Contains(id),
                                $"{label} {id} step order");
                            continue;
                        }
                        var fresh=State();
                        var payout=answer["reward"]!;
                        var expected=q.Rewards.Items.Concat(q.Rewards.OptionalItems.Skip(Math.Max(picked,0)).Take(1)).ToArray();
                        long xp=catalog.QuestExp!.Career(q.Rewards.ExpFactor,q.Level,level,RunService.CareerExperienceToNext(level));
                        long Lifetime(Career c)
                        {
                            var t=c.Progress[skills.ProgressionTrack(job)];
                            return t.Experience+Enumerable.Range(1,t.Level-1).Sum(RunService.CareerExperienceToNext);
                        }
                        Check((bool?)answer["completeFlag"]==true && Read().Completed.Contains(id) &&
                              fresh.RewardedQuestIds.Contains(id) && Read().Active.All(a=>a.Quest!=id) &&
                              (long?)payout["exp"]==xp && Lifetime(fresh)-Lifetime(old)==xp &&
                              (long?)payout["gil"]==q.Rewards.Gil && fresh.Gil-old.Gil==q.Rewards.Gil,
                            $"{label} {id} progression or currency");
                        Check(payout["items"]!.AsArray().Select(it=>((int)it!["item"]!,(int)it["qty"]!))
                              .SequenceEqual(expected.Select(it=>(it.ItemId,it.Count))),$"{label} {id} displayed rewards");
                        foreach(int item in q.Rewards.Items.Concat(q.Rewards.OptionalItems).Select(x=>x.ItemId).Distinct())
                        foreach(bool hq in new[]{false,true})
                        {
                            int Count(Career c)=>c.ClientInventory!.All()
                                .Where(e=>e.Stack.ItemId==item && e.Stack.Hq==hq).Sum(e=>e.Stack.Quantity);
                            Check(Count(fresh)-Count(old)==expected.Where(p=>p.ItemId==item && p.Hq==hq).Sum(p=>p.Count),
                                $"{label} inventory {item} HQ={hq}");
                        }
                        ++settled;
                        if (choice<=0)
                        {
                            Reload();
                            Deny(Request(s),"repeat claim after reload");
                        }
                        At(sites[0]);
                        Deny(Request(sites[0]),"already completed");
                    }
                }
            }
            finally { runs.Dispose(); }
        }
        foreach(int id in kept)
        {
            if (chains[id].Any(q=>!kept.Contains(q) || projection.Routes[q].Sites.Any(s=>!placements.ContainsKey((q,s.Seq)))))
            {
                failures.Add($"{id} chain unavailable");
                continue;
            }
            try
            {
                int op0=operations,st0=settled,rej0=rejected,br0=bareRejected,rl0=reloaded,cp0=clipped;
                int options=catalog.Find(id)!.Rewards.OptionalItems.Count;
                for(int i=0;i<Math.Max(options,1);++i) Replay(id,options==0 ? -1 : i);
                completed.Add(id);
                perRoute.Add(new { id, chain=chains[id],externalPrerequisite=previous[chains[id][0]],
                    zones=zones[id],options,replays=Math.Max(1,options),operations=operations-op0,
                    settled=settled-st0,rejected=rejected-rej0,bareRejected=bareRejected-br0,
                    reloaded=reloaded-rl0,clipped=clipped-cp0 });
            }
            catch(Exception e) when(e is InvalidDataException or InvalidOperationException or RuleException)
            { failures.Add($"{id} {e.Message}"); }
        }
        int Attempts(int id)=>Math.Max(1,catalog.Find(id)!.Rewards.OptionalItems.Count);
        int CountSteps(int id,bool proofOnly)=>rows[id].GetProperty("steps").EnumerateArray()
            .Count(s=>!proofOnly || ListOf(s,"cutscenes").Length>0);
        if (unavailable.Length==0 && failures.Count==0)
            Check(placements.Count==all.Sum(q=>CountSteps(q,false)) && linked.SetEquals(all.Except(starts)) &&
                  retaken==all.Length && settled==all.Sum(q=>Attempts(q)*chains[q].Length) &&
                  operations==all.Sum(q=>Attempts(q)*chains[q].Sum(t=>CountSteps(t,false))) &&
                  clipped==all.Sum(q=>Attempts(q)*chains[q].Sum(t=>CountSteps(t,true))),
                mode+" incomplete step or choice coverage");
        var ok=unavailable.Length==0 && failures.Count==0 && completed.SetEquals(all);
        int optionsCovered=completed.Sum(id=>catalog.Find(id)!.Rewards.OptionalItems.Count);
        int sceneCallbacks=completed.Sum(id=>CountSteps(id,true));
        var report=new { mode,ok,manifestSha256,gateSets=gateSets.Count,optionsCovered,sceneCallbacks,manifest=all,requiresProofFlag=clips,projections,terminalFades=exits,kept,unavailable,completed,linked,sites=placements.Count,
            territories=regionIds.Where(served), missingTerritories=regionIds.Where(z=>!served(z)),
            syntheticPrerequisites=starts.Select(q=>previous[q]).Distinct().Order(),
            operations,settled,rejected,bareRejected,reloaded,clipped,retaken,checks=checks-beginning,failures,actualClientTested=false,travelTested=false };
        var json=JsonSerializer.Serialize(report);
        File.WriteAllText(Path.Combine(dir.FullName,mode+".json"),json+"\n");
        File.WriteAllText(Path.Combine(dir.FullName,mode+"-details.json"),
            JsonSerializer.Serialize(new { mode,manifestSha256,perRoute,standing })+"\n");
        Console.WriteLine(json);
        Check(ok,mode+" incomplete replay");
    }
    Batch("rules",_=>true,s=>s.Position);
#if LOCAL_MAPS
    var maps=TerritoryCatalog.Load(root,eager:false);
    Vector3? FindFloor(ExpansionQuestSite site)
    {
        var map=maps.Map(site.Territory)!;
        // Test a position where a player could stand near the actor. This is not proof
        // of an accessible path, camera, NPC animation or a working zone transition.
        for(int radius=0;radius<=4;radius++)
        for(int i=0;i<(radius==0 ? 1 : 16);i++)
        {
            var t=i*MathF.Tau/16;
            var at=site.Position+radius*new Vector3(MathF.Cos(t),0,MathF.Sin(t));
            if (FieldTerritory.Stand(map.Collision,at,2,2) is {} floor && Vector3.DistanceSquared(site.Position,floor)<=36)
                return floor;
        }
        return null;
    }
    Batch("terrain",zone=>maps.Map(zone)!=null,FindFloor);
#endif
    Console.WriteLine($"PASS compiled route checks {checks}");
    return 0;
}
