// Exercise the actual Bridge. No listener, client, installed game or caller-selected save path.
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Finale
{
    static readonly string Root = Directory.GetCurrentDirectory();
    static readonly string Output = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../.."));
    static readonly string State = Path.Combine(Output, "of-selftest-" + Guid.NewGuid().ToString("N"));
    static readonly List<object> Proof = [];
    static readonly TextWriter Status = Console.Out;
    static long index;
    static int count;
    static Bridge host = null!;
    static RunService runs = null!;
    static DutyHost duty = null!;
    static FieldWorlds fields = null!;
    static QuestCatalog quests = null!;
    static string actor = "";
    static string gear = "";
    static bool fromArchon;
    static int Zone => Get<int>(host, "territory");
    static int Step(int q) => Read().ClientQuests!.Active.GetValueOrDefault(q)?.Seq ?? -1;
    static Career Read() => runs.GetCharacter(Bridge.Owner, actor).Career;
    static T Get<T>(object source, string key) => (T)(source.GetType().GetField(key,
        BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(source) ?? throw new InvalidDataException(key));
    static void Must(bool ok, string why) { count++; if (!ok) throw new InvalidDataException(why); }
    static Operation Op() => new($"terminal-{++index}", Bridge.Owner, actor);
    static void Ready() { host.Handle(new JsonObject { ["type"]="ready" }); host.Drain().ToArray(); }
    static JsonObject[] Act(JsonObject action)
    {
        host.Handle(action);
        return host.Drain().Select(x => JsonNode.Parse(x)!.AsObject()).ToArray();
    }
    static bool Ok(JsonObject r) => (bool?)r["accepted"] == true;
    static string Assets(string path) => Path.Combine(Root, "data/original-client", path);
    static void Configure()
    {
        foreach (var name in Environment.GetEnvironmentVariables().Keys.OfType<string>()
                     .Where(s => s.StartsWith("OF_", StringComparison.OrdinalIgnoreCase)).ToArray())
            Environment.SetEnvironmentVariable(name, null);
        if (profile!="manual") { ConfigureProfile(); return; }
        foreach (var flag in new[] { "DUTY", "DUTY_COMBAT", "DUTY_DIFFICULTY", "PARALLEL_WALK_GRAPH",
                 "SCENES_NEW", "QUEST_VARS", "QUEST_EMOTE", "QUEST_EOBJ", "QUEST_EOBJ_SPAWN",
                 "QUEST_ALLOW_HANDOVER", "QUEST_REPORT_TRADE", "ROOM_WARP", "QB5061", "QB_PROMPT",
                 "DUTY_CASTRUM_TRIAL", "DUTY_PRAETORIUM_TRIAL", "DUTY_ULTIMA_TRIAL",
                 "DUTY_HP_REFERENCE", "DUTY_HP_ESTIMATES", "DUTY_HP_HISTORICAL", "DUTY_CAST_TRIAL", "DUTY_COMPANION_DODGE" })
            Environment.SetEnvironmentVariable("OF_" + flag, "1");
        Environment.SetEnvironmentVariable("OF_QUEST_BATTLE", "instance");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL", "69408,69409,70058");
    }
    static int Main(string[] args)
    {
        try
        {
            if (args is [.., "--profile", var city])
            {
                Must(city is "manual" or "uldah-finale" or "limsa-finale" or "gridania-finale"
                    or "uldah-dawn" or "limsa-dawn" or "gridania-dawn","unexpected profile");
                profile=city;
                args=args[..^2];
            }
            if (args is ["--stage",var stage, ..])
            {
                VerifyLoadedPackage(stage);
                args=args[2..];
            }
            if (args is ["--from-archon", ..])
            {
                Must(profile!="manual", "70057 requires a named finale profile");
                fromArchon=true;
                args=args[1..];
            }
            Must(args is [] or ["--guards"] or ["--before-battle"], "unexpected arguments");
#if THROUGH_DAWN
            Must(throughDawn && fromArchon && args.Length==0, "full dawn route expected");
#else
            Must(!throughDawn,"compile with -ThroughDawn");
#endif
            var folder = new DirectoryInfo(Output);
            const string prefix = "finale-live-host-";
            Must(folder.Name.StartsWith(prefix, StringComparison.Ordinal) &&
                 Guid.TryParseExact(folder.Name[prefix.Length..], "N", out _) &&
                 folder.Parent?.FullName == Path.GetFullPath(Path.Combine(Root, "work/e27/suite/results")),
                 "run check.ps1 in this folder");
            for (var p=folder; p!=null && p.FullName.Length>=Root.Length; p=p.Parent)
                Must(!p.Attributes.HasFlag(FileAttributes.ReparsePoint), "unexpected linked folder");
            Must(!Directory.Exists(State), "existing state");
            Directory.CreateDirectory(State);
            using var log = new StreamWriter(File.Open(Path.Combine(Output, Path.GetFileName(State) + ".log"), FileMode.CreateNew, FileAccess.Write, FileShare.Read)) {AutoFlush=true};
            Console.SetOut(log);
            try
            {
                Configure();
                var args0 = new Reimagined.OriginalFront.Args(Root, State, 0, fromArchon ? 212 : 140, true, 0, true,
                    fromArchon ? "ArchonCheck" : "FinaleChain", false, TestCareerLevel:50, ClientTimed:false, NativeMove:false)
                    {ExplicitTerritory=true};
                using var lifetime = new HostLifetime();
                host=lifetime.Start(args0);
                object? archon = null;
                if (fromArchon)
                {
                    Status.WriteLine("Starting 70057 with a fresh fixture on the same Bridge.");
                    archon=global::Archon.RunArchon(host, State);
                }
                else
                {
                    Act(new JsonObject { ["type"]="hello" });
                    Ready();
                }
                runs=Get<RunService>(host,"runs");
                actor=host.CharacterId;
                duty=Get<DutyHost>(host,"dutyHost");
                fields=Get<FieldWorlds>(host,"fields");
                quests=Get<QuestCatalog>(host,"quests");
                Must(Zone==140 && !host.InDuty && actor.Length>0, "fresh west start");
                if (profile!="manual") Must(quests.Find(70057)!=null, "no 70057 on routed host");
                foreach (var id in new[] {66573,69408,69409,70058,66711})
                    Must(quests.Find(id)!=null, $"missing loaded definition {id}");
                Drive(false);
                var fresh=Read();
                Must((fresh.ClientQuests?.Active.Count??0)==0 && duty.Cleared.Count==0, "unexpected initial duty or quest");
                if (fromArchon)
                {
                    var opening=JsonSerializer.SerializeToElement(archon);
                    Must(opening.GetProperty("quest").GetInt32()==70057 &&
                         opening.GetProperty("characterId").GetString()==actor &&
                         fresh.ClientQuests!.Completed.Order().SequenceEqual([66058,66236,70057]) &&
                         fresh.RewardedQuestIds.SequenceEqual([70057]), "paid 70057 handoff");
                    gear=Equipped();
                    Checkpoint("archon-complete",70057,-1);
                }
                else
                {
                    Must((fresh.ClientQuests?.Completed.Count??0)==0 && fresh.RewardedQuestIds.Count==0, "non-empty fixture");
                    Stand(1006578);
                    Must(!Ok(Quest("accept",66573,0,1006578,0)) && Step(66573)<0,"66573 accepted before prerequisite");
                    // The short route starts at 66573. No reward or battle signal is injected.
                    runs.QuestGrant(Op(), [70057]);
                    Must(Read().ClientQuests!.Completed.SequenceEqual([70057]) && Read().RewardedQuestIds.Count==0,
                        "synthetic 70057 marker must have no payment");
                }
                Accept(66573,1006578,255);
                string west=Snapshot(Read());
                var wrong=Quest("complete",66573,255,1006638,2,-1,147);
                Denied(wrong,west,"66573 cross-zone");
                Status.WriteLine($"PASS 66573 at {Zone} cannot turn in to 147. Reason {wrong["reason"]}.");
                if (args is ["--guards"]) return 0;
                if (!fromArchon) Outfit();
                Checkpoint("road",66573,255);
                Cross(2376981,141);
                Cross(2372337,147);
                var roadside=Snapshot(Read());
                Denied(Quest("complete",66573,255,1006638,2),roadside,"66573 too far from contact");
                Report(66573,1006638,2);
                Accept(69408,1006638,1);
                Emote(1006648,30,false);
                Talk(69408,1,1006647,2,2);
                foreach (var npc in new[] {1006648,1006649,1006650})
                {
                    Emote(npc,30,false); // Still at the last unrelated contact.
                    Stand(npc);
                    Emote(npc,59,false);
                    Emote(npc,30,true);
                    Emote(npc,30,false);
                    Must(Step(69408)==(npc==1006650 ? 255 : 2), "morale progress");
                    Checkpoint($"morale-{npc}",69408,Step(69408));
                }
                Report(69408,1006646,25);
                Accept(69409,1006646,1);
                Must(!Ok(Duty(15,"register")), "premature CFC 15");
                Talk(69409,1,1006657,2,2);
                Checkpoint("fort",69409,2);
                if (args is ["--before-battle"])
                {
                    Status.WriteLine($"PASS {count} checks before CFC 15, {(fromArchon?3:2)} turn-ins. No CFC entered.");
                    return 0;
                }
                FinishRoute();
                object? dawn=null;
#if THROUGH_DAWN
                var prior=Read().RewardedQuestIds.Order().ToArray();
                dawn=global::DawnProbe.Continue(host,State,h=>ReconnectAtDelivery(h,lifetime));
                var last=JsonSerializer.SerializeToElement(dawn);
                var expected=prior.Concat([69410,69411,69412,69413,66725]).Order();
                Must(reconnected && last.GetProperty("characterId").GetString()==actor && last.GetProperty("finalQuest").GetInt32()==66725 &&
                     last.GetProperty("linked").GetBoolean() && last.GetProperty("completionSeed").GetArrayLength()==0 &&
                     last.GetProperty("profile").GetString()==profile && Read().RewardedQuestIds.Order().SequenceEqual(expected) &&
                     Read().ClientQuests!.Completed.Order().SequenceEqual(expected.Concat([66058,66236]).Order()),
                     "Dawn handoff ledger");
                Checkpoint("linked-dawn",66725,-1);
#endif
                var report = new { mode = "in-process-Bridge", release, profile, applied, modules=Modules(), job = "THM",
                    seed = new { level=50, ilvl=115, completed=fromArchon ? new[] {66058,66236} : new[] {70057} },
                    archon, dawn, counts=count, syntheticNpcPositioning=true, syntheticScenes=true, liveClient=false, journey=Proof };
                var suffix = fromArchon ? "-archon" : "";
                using var result=File.Open(Path.Combine(Output, $"result-{profile}{suffix}.json"), FileMode.CreateNew);
                JsonSerializer.Serialize(result,report,new JsonSerializerOptions { WriteIndented=true });
                result.WriteByte((byte)'\n');
                Status.WriteLine($"PASS {count} finale checks on one new THM, {(fromArchon?70057:66573)} to {(throughDawn?66725:66711)}.");
                return 0;
            }
            finally { Console.SetOut(Status); }
        }
        catch (Exception e) { Console.Error.WriteLine(e); return 1; }
    }
    static (int Layout, Vector3 Point) Place(int npc, int zone)
    {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(Assets($"npcs/{zone}.json")));
        var site=doc.RootElement.GetProperty("npcs").EnumerateArray().Single(p=>p.GetProperty("enpcBaseId").GetInt32()==npc);
        var point=site.GetProperty("position");
        return (site.GetProperty("instanceId").GetInt32(), new(point[0].GetSingle(),point[1].GetSingle(),point[2].GetSingle()));
    }
    static void Stand(int npc)
    {
        var pos=Place(npc, Zone).Point;
        Act(new JsonObject {["type"]="pos",["x"]=(double)pos.X,["y"]=(double)pos.Y,["z"]=(double)pos.Z,["rot"]=0.0});
    }
    static JsonObject Quest(string op,int q,int seq,int npc=0,int scene=0,int choice=-1, int? site=null, int? placement=null)
    {
        var ctx=++index;
        var action=new JsonObject {["type"]="quest-op",["ctx"]=ctx,["op"]=op,["questId"]=q,["seq"]=seq,
            ["npc"]=npc,["scene"]=scene,["instance"]=placement??(npc==0 ? 0 : Place(npc,site??Zone).Layout),["choice"]=choice,["result"]=1};
        var response=Act(action).Single(r=>(long?)r["ctx"]==ctx && (string?)r["type"]=="quest-result");
        Console.WriteLine($"chain {Zone} {q} {seq} {op} {npc} {scene} {Ok(response)} {response["reason"]}");
        return response;
    }
    static void Denied(JsonObject r,string before,string label)
    {
        Must(!Ok(r) && (string?)r["reason"]=="invalid-finale-site" && Snapshot(Read())==before,
             $"unexpected response to {label}: {r["reason"]}");
    }
    static void Accept(int q,int npc,int next)
    {
        Stand(npc);
        var before=Snapshot(Read());
        Denied(Quest("accept",q,0,npc,placement:1),before,"wrong issuer placement "+q);
        var r=Quest("accept",q,0,npc);
        Must(Ok(r) && Step(q)==next, $"accept {q}: {r["reason"]}");
    }
    static void Talk(int q,int seq,int npc,int scene,int next)
    {
        Stand(npc);
        var before=Snapshot(Read());
        Denied(Quest("talk",q,seq,npc,scene+1000),before,"wrong dialogue scene "+q);
        var r=Quest("talk",q,seq,npc,scene);
        Must(Ok(r) && Step(q)==next,$"talk {q} {npc}: {r["reason"]}");
    }
    static void Emote(int npc,int emote,bool success)
    {
        var updates=Act(new JsonObject {["type"]="emote",["emote"]=emote,["target"]=npc.ToString()})
            .Count(r=>(string?)r["type"]=="quest-update");
        Must(updates==(success ? 1 : 0),$"emote {emote} at {npc}, expected {success}, got {updates}");
    }
    static JsonObject Duty(int cfc,string op)
    {
        long ctx=++index;
        var result=Act(new JsonObject {["type"]="duty-op",["ctx"]=ctx,["op"]=op,["cfc"]=cfc})
            .Single(r=>(long?)r["ctx"]==ctx);
        Console.WriteLine($"chain {Zone} duty {cfc} {op} {Ok(result)} {result["reason"]}");
        return result;
    }
    static void Cross(long exit,int to)
    {
        int from=Zone;
        Act(new JsonObject {["type"]="zonejump",["exitId"]=exit});
        for (int t=0;t<60 && Zone==from;t++) {host.Tick();host.Drain().ToArray();}
        Must(Zone==to && host.CharacterId==actor && Step(66573)==255,$"zone exit {exit}: {from} -> {Zone}, expected {to}");
        Ready();
        Proof.Add(new {exit, from, to});
    }
}
