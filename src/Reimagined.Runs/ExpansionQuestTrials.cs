using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>One server-checked operation per completing dialogue. Ambient conversations never count.</summary>
public sealed record ExpansionQuestSite(int Seq, string Op, int Npc, int Instance, int Territory, Vector3 Position, int[] Scenes)
{
    public int[] RequiredClips { get; init; } = []; // IDs of scenes whose completion must be observed.
}

public sealed record ExpansionQuestRoute(QuestDef Definition, IReadOnlyList<ExpansionQuestSite> Sites)
{
    public bool Compiled { get; init; }
    public bool RequiresSceneProof { get; init; }
}

/// <summary>
/// Offline-reviewed expansion trials. Input can select IDs only. No merge folder, patch, save,
/// externally specified filename, implicit prerequisite, new alias or automatic grant.
/// </summary>
public sealed partial class ExpansionQuestTrials
{
    public QuestCatalog Catalog { get; private set; }
    private readonly Dictionary<int, ExpansionQuestRoute> routes = [];
    public IReadOnlyDictionary<int, ExpansionQuestRoute> Routes => routes;
    private ExpansionQuestTrials(QuestCatalog catalog) => Catalog = catalog;

    // LF-normalized UTF-8. Each row seals XDEF, scene dispatch and the MSQ reward/requirement sheet together.
    private const string Manifest = "d2da314ddb916f71af3de92893fcab611a31f4122f23da0bd7030967dbf1d653";
    private const string Experience = "0c2c615a1dca4071953f3da572a5c97d18d49285fe183d4d2fc7f92b05883398";
    private static readonly IReadOnlyDictionary<int,string> Reviewed = new Dictionary<int,string>
    {
        [67121] = "bc0fd77e6d9e3bd595525266f7595068040a06ceebdd64a8b49f6481cf031f81",
        [67128] = "c7dffe789962d310f7f8c5bdd23d9d2aaca46082997a0e5117fc78d65e191d51",
        [67122] = "d019f9335735cd2b19426ed2cb181bb01bf398ae8985d5e00727a38572c54353",
        [67129] = "2f024e2e9ecaed490cfaece7b59f6b639e966847dedc6cc6f9131616c15e83b0",
        [67125] = "dba5b09854cf43752675b0d78d58706ad2e9f4dc746c1b81829896bf6f98e3ce",
        [67127] = "b4cb13cdcb0c8bac7ea03b910363c7e2543ac2f6beee31f0276c7093a7636332",
        [67132] = "17ee1839f0a6a9b593285619af1941728d21fee42cdf64e34d3ab2667c835eee",
        [67136] = "915e00182566f809311a2883957693fc7246f0e1ed9a769dd7f1c285b86ff050",
        [67149] = "91d27a43241d5f4a9dce9143967154a30a408c97c7bb6e341e1c11d948ae3500",
        [67178] = "8dd1f4f556cd055088fc3b90b97c4fd10b29e320261b8c0dc14ab195131f05a8",
        [67778] = "d238c5c6b18545fe4ad58e6f045b2c18ff113e16805bad16fbbf6983230edcfd",
        [67891] = "cf8f67bb703f6a11297286b3ee40b07d2b35b35c19e7a8c5c80d478a5047202e",
        [69546] = "581174fc9b85456aaacab241979f95a8f78e2b637432f0b070729616a6f5d21d",
        [69549] = "060cb246201104c31fe3c5e5569599510b7f099a608ce705b53f7b3d94837573",
        [69550] = "3f420c514a8976fb49a5b9e777ab6fff9d4ebfb5b473affce566c50eb237d8f7",
        [70062] = "59e621ebe1a345a0cd18afc6513a9175479f0937660d4bd609436732906e6c0e"
    };

    private static HashSet<int>? ParseSelection(string? selection)
    {
        if (string.IsNullOrWhiteSpace(selection)) return null;
        var requested = new HashSet<int>();
        foreach (var token in selection.Split(',',StringSplitOptions.TrimEntries))
            if (token.Length != 5 || !token.All(char.IsAsciiDigit) || !int.TryParse(token, out var id) ||
                !Reviewed.ContainsKey(id) || !requested.Add(id))
                return null;
        return requested;
    }

    /// <summary>Selection check only. Terrain, NPC placements and scene switches remain independently required.</summary>
    public static bool RequestsTerrain398(string? selection) => ParseSelection(selection)?.Contains(67149)==true;

    public static bool RequestsSupply(string? selection) => ParseSelection(selection)?.Contains(67121)==true &&
        ExpansionField.Configured(67121);

    public static ExpansionQuestTrials Load(QuestCatalog original, string project, string? selection,
        bool newScenes, Func<int,bool> served, ItemCatalog items, Action<string> say, bool supplyReady=false)
    {
        using var sources = new LoadSources();
        var result = LoadReviewed(original, project, selection, newScenes, served, items, say, supplyReady, sources);
        if (newScenes && CompiledEnabled && (string.IsNullOrWhiteSpace(selection) || ParseSelection(selection) != null))
            result.AttachCompiled(project, served, items, say, sources);
        if (result.routes.Count != 0)
        {
            result.Catalog = original.WithIsolatedTrials(result.routes.Values.Select(r=>r.Definition).ToArray(), sources.Experience);
            say($"EXPANSION INDEX {result.routes.Count} routes, {sources.Requests} sites, {sources.TableCount} NPC tables");
        }
        return result;
    }

    private static ExpansionQuestTrials LoadReviewed(QuestCatalog original, string project, string? selection,
        bool newScenes, Func<int,bool> served, ItemCatalog items, Action<string> say, bool supplyReady, LoadSources sources)
    {
        var result = new ExpansionQuestTrials(original);
        var requested = ParseSelection(selection);
        if (requested==null)
        {
            if (!string.IsNullOrWhiteSpace(selection))
                say("EXPANSION QUEST disabled: invalid or duplicate selection");
            return result;
        }
        if (!newScenes)
        {
            say("EXPANSION QUEST disabled: OF_SCENES_NEW=1 required");
            return result;
        }

        if (requested.Contains(67121) && !supplyReady)
        {
            requested.Remove(67121);
            say("EXPANSION QUEST 67121 disabled: confirmed field placements required");
            if (requested.Count==0) return result;
        }

        // 398 is an independent terrain trial. Skip all file reads for a closed single-route
        // request and leave any unrelated, explicitly selected routes available.
        if (requested.Contains(67149) &&
            (Environment.GetEnvironmentVariable("OF_E27_HW_398")!="1" ||
             Environment.GetEnvironmentVariable("OF_E27_EXPANSION_NPCS")!="1" || !served(398)))
        {
            requested.Remove(67149);
            say("EXPANSION QUEST 67149 disabled: OF_E27_HW_398=1, OF_E27_EXPANSION_NPCS=1 and territory 398 required");
            if (requested.Count==0) return result;
        }

        try
        {
            var plans = Read(Path.Combine(project,"work","codex","integration","expansion-quest","plans.json"));
            Verify(Manifest, plans);
            using var manifest = JsonDocument.Parse(plans);
            var data = Path.Combine(project,"data");
            var client = Path.Combine(data,"original-client");
            sources.Experience = ReadExperience(client, original.QuestExp);
            foreach (var plan in manifest.RootElement.GetProperty("quests").EnumerateArray())
            {
                var id = plan.GetProperty("questId").GetInt32();
                if (!requested.Contains(id)) continue;
                try
                {
                    Require(original.Find(id) == null, "catalog collision");
                    var route = LoadRoute(plan, id, client, data, served, items, sources);
                    result.routes.Add(id, route);
                    say($"EXPANSION QUEST {id}: validated trial, requires {route.Definition.Previous.Single()}");
                }
                catch (Exception e) when (DataError(e))
                {
                    say($"EXPANSION QUEST {id} disabled: {Reason(e)}");
                }
            }
        }
        catch (Exception e) when (DataError(e))
        {
            say($"EXPANSION QUEST disabled: {Reason(e)}");
            return new(original);
        }
        return result;
    }

    private static ExpansionQuestRoute LoadRoute(JsonElement plan,int id,string client,string data,
        Func<int,bool> served, ItemCatalog items, LoadSources sources, bool compiled = false)
    {
        var lane = plan.GetProperty("lane").GetString()!;
        var folder = Path.Combine(client,"quests",lane);
        var file = $"{id}.json";
        var xdef = Read(Path.Combine(folder,file));
        var scenes = Read(Path.Combine(folder,"scenes",file));
        var source = Read(Path.Combine(data,"story","msq","quests",file));
        if (compiled)
        {
            Verify(plan.GetProperty("sourceSha256").GetString()!, xdef, scenes, source);
            Verify(plan.GetProperty("storySceneSha256").GetString()!, Read(Path.Combine(data,"story","scenes",file)));
        }
        else Verify(Reviewed[id], xdef, scenes, source);
        if (id is 67121 or 67128)
        {
            Require(ExpansionField.Configured(id), "field switches unavailable");
            Verify(id==67121 ? "8e75699bd41ae55cf77d66f87eb9b6ca117b1517a2ccdc0c1827946e279309d6"
                             : "dfc7c11255849ef2ab153bc725d8f8aa9d369a36f9510ec7f2a2ab1b2b746704",
                Read(Path.Combine(data,"story","scenes",file)));
        }
        if (id is 67122 or 67129)
        {
            Require(ExpansionInteractions.Configured(id), "interaction switches unavailable");
            Verify(id==67122 ? "fcd04cf0a4a4328baca1167c548c69dd45415a9825762462f6c78d04df1eec57"
                             : "cdaab3b6e646570db89c5a35bf114e45e436cbf698b3e6eec5f9c5637f454d05",
                Read(Path.Combine(data,"story","scenes",file)));
        }
        if (id is 69546 or 69550)
            Require(SceneProofEnabled, "OF_EXPANSION_SCENE_PROOF=1 required");
        if (id==67149)
            Verify("8d15dc221bcc86e75aa3ae1aaed13e13e6aeeb9a97fb4e1249114ccef06ca1f0",
                Read(Path.Combine(data,"story","scenes",file)));
        // The one intermediate cutscene is a single client scene with two clips, not two quest operations.
        if (id==67778)
            Verify("6e32d9e16b14e27c9fb35a40772f32aa2b60a82ace157ede0147f7b57f9f286d",
                Read(Path.Combine(data,"story","scenes",file)));
        using var xd = JsonDocument.Parse(xdef);
        using var book = JsonDocument.Parse(source);
        var x = xd.RootElement;
        var row = book.RootElement;
        var req = row.GetProperty("requirements");
        var previous = Ints(plan,"previous");
        if (id==67128)
        {
            var placement = Read(Path.Combine(data,"..","work","codex","integration","expansion-sites","sites.json"));
            Verify("78332c563006fe6e5bdb9252c4fb6a9cffc113c3a490b76df9dc052254eb42e9",placement);
            using var supplement = JsonDocument.Parse(placement);
            Require(ExpansionField.CheckPatrol(supplement.RootElement,x.GetProperty("definition")),
                "unreviewed patrol placements");
        }
        var capabilities = x.GetProperty("capabilities").EnumerateArray().Select(v=>v.GetString()!).ToArray();
        var level = plan.GetProperty("level").GetInt32();
        Require(x.GetProperty("questId").GetInt32() == id && row.GetProperty("id").GetInt32() == id &&
            req.GetProperty("classJobLevel").GetInt32() == level &&
            req.GetProperty("classJobCategory").GetProperty("id").GetInt32() == 142 &&
            previous.Length == 1 && req.GetProperty("previousQuests").EnumerateArray().Single().GetProperty("id").GetInt32() == previous[0] &&
            req.GetProperty("previousQuestJoinMeaning").GetString() == "all" &&
            (id switch
            {
                67121 => capabilities is ["event-enemies","hand-over"],
                67128 => capabilities is ["eobj-interact","event-enemies"],
                67122 => capabilities is ["hand-over"],
                67129 => capabilities is ["emote"],
                _ => capabilities.All(c=>c=="cutscene")
            }) &&
            (id == 67178 ? x.GetProperty("missing").GetArrayLength() == 0 : id == 67128 || x.GetProperty("definition").GetProperty("complete").GetBoolean()),
            "incomplete definition");
        var steps = new List<QuestStepDef>();
        var sites = new List<ExpansionQuestSite>();
        foreach (var step in plan.GetProperty("steps").EnumerateArray())
        {
            var op = step.GetProperty("op").GetString()!;
            if (id==67121 && op=="field-kill")
            {
                Require(sites.Count==2 && step.GetProperty("seq").GetInt32()==2 &&
                    step.GetProperty("territory").GetInt32()==397 && step.GetProperty("base").GetInt32()==4803 &&
                    step.GetProperty("nameId").GetInt32()==3471 && step.GetProperty("quantity").GetInt32()==3 &&
                    step.GetProperty("item").GetInt32()==2001572 && Ints(step,"scenes").Length==0, "unreviewed supply targets");
                continue; // No client interaction can invoke a field kill.
            }
            bool obj = id==67128 && op=="interact-eobj";
            var site = new ExpansionQuestSite(step.GetProperty("seq").GetInt32(),op,
                step.GetProperty(obj ? "eobj" : "npc").GetInt32(),step.GetProperty("instance").GetInt32(),
                step.GetProperty("territory").GetInt32(),Position(step),Ints(step,"scenes"));
            Require(served(site.Territory), $"unserved territory {site.Territory}");
            // Mirror the front's gated NPC tables (event_flow.py, EXPANSION_PLACEMENTS).
            if (site.Territory is 397 or 398 or 401 or 419 or 433)
                Require(Environment.GetEnvironmentVariable("OF_E27_EXPANSION_NPCS")=="1",
                    $"territory {site.Territory} requires OF_E27_EXPANSION_NPCS=1");
            if (obj)
            {
                var table = sources.Placement(client,401);
                Require(ExpansionField.IsSite(site,table.Root), "unreviewed patrol site");
            }
            else ValidateNpc(client, id, level, site, sources);
            if (compiled)
            {
                var proof = Ints(step,"cutscenes");
                Require(site.Scenes is { Length: > 0 } && site.Scenes.Distinct().Count() == site.Scenes.Length &&
                    site.Scenes.Where(proof.Contains).SequenceEqual(proof), "invalid scene projection");
                site = site with { RequiredClips = proof };
            }
            sites.Add(site);
        }
        if (id is 69546 or 69550)
            ApplySceneProof(sites,id,lane,data,file);
        if (id==67121)
            Require(sites is [{Seq:0,Op:"accept",Scenes:[0,1]}, {Seq:1,Op:"talk",Npc:1011241,Scenes:[2]},
                {Seq:255,Op:"complete",Npc:1011241,Scenes:[5,6]}] && sites.All(s=>s.Territory==397) &&
                plan.GetProperty("steps").GetArrayLength()==4, "unreviewed supply sites");
        else if (id==67128)
            Require(sites is [{Seq:0,Op:"accept",Scenes:[0,1]}, {Seq:1,Op:"talk",Npc:1012060,Scenes:[2]},
                {Seq:2,Op:"interact-eobj"},{Seq:2,Op:"interact-eobj"},{Seq:2,Op:"interact-eobj"},
                {Seq:255,Op:"complete",Npc:1012060,Scenes:[19]}] && sites.All(s=>s.Territory==401), "unreviewed patrol sites");
        else if (id==67122)
            Require(sites is [{Seq:0,Op:"accept",Scenes:[0,1]}, {Seq:1,Op:"hand-over",Npc:1011903,Instance:5789834,Scenes:[2,3]},
                    {Seq:255,Op:"complete",Scenes:[5]}] && sites.All(s=>s.Territory==397), "unreviewed trade sites");
        else if (id==67129)
            Require(sites is [{Seq:0,Op:"accept",Scenes:[0,1]},_,_,_,{Seq:255,Op:"complete",Scenes:[13]}] &&
                sites.All(s=>s.Territory==401) && sites.Skip(1).Take(3).All(ExpansionInteractions.Matches),
                "unreviewed emote sites");
        else
            Require(sites.Count>=2 && sites[0] is {Seq:0,Op:"accept"} && sites[^1] is {Seq:255,Op:"complete"} &&
                sites.Skip(1).SkipLast(1).Select((s,i)=>s.Seq==i+1 && s.Op=="talk").All(v=>v),
                "unsupported conversation sequence");

        // Three distinct placements can satisfy a single objective, never three parallel steps.
        foreach (var group in sites.GroupBy(s=>s.Seq))
        {
            var site = group.First();
            if (id==67121 && site.Seq==255)
                steps.Add(new(2,"kill",[],[new(3471,"深瞳",3,"UI8BH")]));
            if (id==67128 && site.Seq==2)
                steps.Add(new(2,"interact-eobj",[],[])
                {
                    TargetEobjs=group.Select(s=>s.Npc).ToArray(),
                    TargetEobjPlacements=group.Select(s=>(s.Npc,s.Instance)).ToHashSet(), Qty=3, TodoCounter="UI8AH"
                });
            else if (id==67129 && site.Seq==1)
                steps.Add(new(1,"use-emote",group.Select(s=>s.Npc).ToArray(),[])
                    { Qty=3, EmoteIds=[30], TodoCounter="UI8AH" });
            else
                steps.Add(new(site.Seq,site.Op switch { "complete"=>"report","hand-over"=>"deliver-item",_=>site.Op },
                    [site.Npc],[]));
        }

        var rewards = row.GetProperty("rewards");
        QuestRewardItemDef[] Prizes(string name) => rewards.GetProperty(name).EnumerateArray().Select(r =>
        {
            var prize = new QuestRewardItemDef(r.GetProperty("itemId").GetInt32(),r.GetProperty("count").GetInt32())
                { Hq = r.TryGetProperty("hq",out var hq) && hq.GetBoolean() };
            Require(prize.Count>0 && items.Find(prize.ItemId) is {} item && (!prize.Hq || item.CanHq),
                $"unavailable reward {prize.ItemId}");
            return prize;
        }).ToArray();
        var reward = new QuestRewardDef(rewards.GetProperty("gil").GetInt64(),rewards.GetProperty("expFactor").GetInt32(),
            Prizes("items"),Prizes("optionalItems"));
        Require(reward.OptionalItems.Select(i=>i.ItemId).SequenceEqual(Ints(plan,"optionalItems")), "reward options mismatch");
        var def = new QuestDef(id, x.GetProperty("name").GetString()!, level, req.GetProperty("classJobCategory").GetProperty("name").GetString()!,
            0,previous,"all",sites[0].Npc,sites[^1].Npc,steps,reward)
        {
            IsTrial = true, CompiledRoute = compiled, Capabilities = capabilities, Vars = ExpansionField.Variables(id) ?? ExpansionInteractions.Variables(id),
            IssuerTerritory = sites[0].Territory, ReceiverTerritory = sites[^1].Territory
        };
        if (id is 67121 or 67128) Require(ExpansionField.Ready(def), "unverified field rules");
        if (id is 67122 or 67129) Require(ExpansionInteractions.Ready(def), "unverified interaction rules");
        return new(def,sites)
        {
            Compiled = compiled,
            RequiresSceneProof = compiled && NeedsSceneReview(plan)
        };
    }

    public static bool SceneProofEnabled => Environment.GetEnvironmentVariable("OF_EXPANSION_SCENE_PROOF")=="1";

    // Two reviewed 5.x dialogues had unassigned clips. Keep the original encounter and
    // item sources; replace only the dispatch order for the same identified actor.
    private static void ApplySceneProof(List<ExpansionQuestSite> sites, int id, string lane, string data, string file)
    {
        var content = Read(Path.Combine(data,"..","work","codex","integration","scene-review-5x","clips.json"));
        Verify("c644cc1c8cb3503f550fe174daab74201701d0d27b6abb55d5834f3a2814a404",content);
        using var table = JsonDocument.Parse(content);
        var overlay = table.RootElement.GetProperty("quests").EnumerateArray().Single(t=>t.GetProperty("questId").GetInt32()==id);
        var changes = overlay.GetProperty("steps");
        Require(overlay.GetProperty("lane").GetString()==lane && overlay.GetProperty("sourceSha256").GetString()==Reviewed[id] &&
            changes.GetArrayLength()==2 && sites is [{Seq:0,Op:"accept"},{Seq:1,Op:"talk"},{Seq:255,Op:"complete"}],
            "scene source mismatch");
        Verify(overlay.GetProperty("storySceneSha256").GetString()!,Read(Path.Combine(data,"story","scenes",file)));
        for (int i=0; i<2; ++i)
        {
            var step = changes[i];
            var site = sites[i+1];
            var scenes = Ints(step,"scenes");
            var clips = Ints(step,"clipIds");
            var cut = Ints(step,"cutscenes");
            Require(step.GetProperty("op").GetString()==site.Op && step.GetProperty("seq").GetInt32()==site.Seq &&
                step.GetProperty("territory").GetInt32()==site.Territory && step.GetProperty("npc").GetInt32()==site.Npc &&
                step.GetProperty("instance").GetInt32()==site.Instance && Position(step)==site.Position &&
                ((id,site.Seq) switch
                {
                    (69546,1) => site.Scenes is [3] && scenes is [3,4] && cut is [4] && clips is [2430],
                    (69546,255) => site.Scenes is [9] && scenes is [8,9] && cut is [9] && clips is [2431],
                    (69550,1) => site.Scenes is [4] && scenes is [4,5] && cut is [5] && clips is [2436],
                    (69550,255) => site.Scenes is [11] && scenes is [11] && cut.Length==0 && clips.Length==0,
                    _ => false
                }), "unsupported 5.x scene order");
            sites[i+1]=site with { Scenes=scenes };
        }
    }

    // A short-lived index shared by both route sources during this one load.
    // Keep duplicates in each group: a placement has to resolve to exactly one row.
    private sealed class LoadSources : IDisposable
    {
        private readonly Dictionary<int,(JsonDocument Source, ILookup<int,JsonElement> Npcs)> tables = [];
        public QuestExpTable? Experience { get; set; }
        public int TableCount => tables.Count;
        public int Requests { get; private set; }

        public (JsonElement Root, ILookup<int,JsonElement> Npcs) Placement(string client,int territory)
        {
            Requests++;
            if (!tables.TryGetValue(territory, out var table))
            {
                var source = JsonDocument.Parse(Read(Path.Combine(client,"npcs",$"{territory}.json")));
                try
                {
                    var root = source.RootElement;
                    Require(root.GetProperty("territory").GetInt32()==territory, "NPC territory mismatch");
                    var byId = root.GetProperty("npcs").EnumerateArray()
                        .ToLookup(n=>n.GetProperty("instanceId").GetInt32());
                    table = (source,byId);
                    tables.Add(territory,table);
                }
                catch
                {
                    source.Dispose();
                    throw;
                }
            }
            return (table.Source.RootElement,table.Npcs);
        }

        public void Dispose()
        {
            foreach (var table in tables.Values) table.Source.Dispose();
            tables.Clear();
        }
    }

    private static void ValidateNpc(string client, int id, int level, ExpansionQuestSite site, LoadSources sources)
    {
        var (root, byId) = sources.Placement(client,site.Territory);
        var npc = byId[site.Instance].Single();
        var layer = npc.GetProperty("spawn");
        var row = npc.GetProperty("levelRow");
        var policy = layer.GetProperty("policy").GetString();
        var handler = npc.GetProperty("handlers").EnumerateArray().Single(h=>
            h.TryGetProperty("questId",out var quest) && quest.ValueKind==JsonValueKind.Number && quest.GetInt32()==id);
        var role = handler.GetProperty("role").GetString();
        Require(handler.GetProperty("kind").GetString()=="Quest" && handler.GetProperty("handlerId").GetInt32()==id &&
            handler.GetProperty("level").GetInt32()==level && (site.Op switch
            {
                "accept" => role is "issuer" or "issuer+target",
                "talk" => role is "involved" or "target",
                "hand-over" when id==67122 => role=="involved",
                "emote" when id==67129 => role is "involved" or "target",
                "complete" => role is "target" or "issuer+target",
                _ => false
            }), $"NPC handler {site.Instance} mismatch");
        Require(root.GetProperty("territory").GetInt32()==site.Territory &&
            npc.GetProperty("enpcBaseId").GetInt32()==site.Npc &&
            row.GetProperty("row").GetInt32()==site.Instance && row.GetProperty("territory").GetInt32()==site.Territory &&
            (policy=="standing" || policy=="quest-gated" && Ints(layer,"questIds").Contains(id)) &&
            Vector3.Distance(Position(npc),site.Position) < 0.02f, $"NPC placement {site.Instance} mismatch");
    }

    private static QuestExpTable ReadExperience(string client,QuestExpTable? prior)
    {
        var raw = Read(Path.Combine(client,"e27-level-cap","quest-exp-1-100.json"));
        Verify(Experience,raw);
        using var file = JsonDocument.Parse(raw);
        int[] Extend(string key,int[]? original)
        {
            var values = Ints(file.RootElement,key);
            Require(original is { Length: 60 or 100 } && values.Length==100 &&
                values.Take(original.Length).SequenceEqual(original), "quest EXP baseline mismatch");
            return values;
        }
        return new(Extend("expToNext",prior?.ExpToNext),Extend("scaledQuestXp",prior?.ScaledQuestXp),
            Extend("questExpModifier",prior?.QuestExpModifier));
    }

    private static Vector3 Position(JsonElement o)
    {
        var p = o.GetProperty("position");
        Require(p.GetArrayLength()==3, "invalid NPC coordinates");
        return new(p[0].GetSingle(),p[1].GetSingle(),p[2].GetSingle());
    }

    private static int[] Ints(JsonElement o, string key) => o.GetProperty(key).EnumerateArray().Select(v=>v.GetInt32()).ToArray();
    private static string Read(string path)
    {
        var info = new FileInfo(path);
        Require(info.Exists && info.Length is > 0 and <= 2_000_000 && !info.Attributes.HasFlag(FileAttributes.ReparsePoint),
            "source missing, oversized or linked");
        return File.ReadAllText(path,Encoding.UTF8).Replace("\r\n","\n",StringComparison.Ordinal);
    }
    private static void Verify(string expected,params string[] content)
    {
        string actual = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(string.Join('\0',content))));
        Require(actual.Equals(expected,StringComparison.OrdinalIgnoreCase), "unreviewed source change");
    }
    private static void Require(bool ok,string message)
    {
        if (!ok) throw new InvalidDataException(message);
    }
    private static bool DataError(Exception e) => e is IOException or UnauthorizedAccessException or InvalidDataException
        or JsonException or InvalidOperationException or KeyNotFoundException or FormatException or OverflowException;
    private static string Reason(Exception e) => e is InvalidDataException ? e.Message : e.GetType().Name;
}
