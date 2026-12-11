using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>result.interaction of npc-interact (docs/server-v31.md "NPC interaction and quest scenes").</summary>
public sealed record NpcInteractionView(string Token, NpcInteractionNpc Npc, string Kind, int? QuestId, int? TodoIndex, string? Script,
    IReadOnlyList<int> Scenes, string? Play, string? Basis, IReadOnlyList<StorySceneExpect> Expects, string? Station);
public sealed record NpcInteractionNpc(int Id, long InstanceId, string? Name);
/// <summary>result of scene-result.</summary>
public sealed record SceneResultView(string Token, IReadOnlyList<StoryAppliedView> Applied, bool Replayed, object? Battle = null);
/// <summary>result of story-goto: where the next step is and how to get there. Never completes anything.</summary>
public sealed record StoryGotoView(int QuestId, string QuestName, int TodoIndex, string Type, string Text, string TargetKind, int TargetId, string TargetName,
    int TerritoryId, string? PlaceName, TerritoryPointView Position, long? InstanceId, bool SameTerritory, double? Distance, StoryGotoRoute Route);
/// <summary>Kind: here (walk), aethernet (town hop: AetheryteId), teleport (attuned aetheryte: AetheryteId, Fee), exit (walk to ExitInstanceId
/// on the first hop of the served exit graph; Hops = territory ids), warp (WarpRow at SourceInstanceId), go (territory-go: no original route
/// is served), none (the target territory is not served).</summary>
public sealed record StoryGotoRoute(string Kind, int? AetheryteId = null, long? Fee = null, long? ExitInstanceId = null, IReadOnlyList<int>? Hops = null,
    int? WarpRow = null, long? SourceInstanceId = null, string? Note = null, IReadOnlyList<StoryRouteStep>? Steps = null);
/// <summary>One hop of a route (route-regions-v1): an exit (walk into its volume) or a warp (talk to the source, confirm). Text names it for the guide.</summary>
public sealed record StoryRouteStep(string Kind, int FromTerritory, int ToTerritory, long? ExitInstanceId = null, int? WarpRow = null, long? SourceInstanceId = null,
    string? SourceName = null, string? WarpName = null, string? Question = null, string? Text = null);

public sealed partial class StoryQuestHost
{
    /// <summary>Project rule "npc-pop-v1" (docs/server-v31.md): visibility of quest-layer placements from the character's quest state.</summary>
    public const string PopRule = "npc-pop-v1";
    private Dictionary<long, int[]>? placementQuests;

    private bool InteractionCommand(Operation operation, string kind, JsonElement args, out object? result)
    {
        result = null;
        if (BattleCommand(operation, kind, args, out result)) return true;
        switch (kind)
        {
            case "npc-interact": result = Interact(operation, (long)args.Number("instanceId")); return true;
            case "scene-result": result = SceneResult(operation, args); return true;
            case "cancel-interaction":
                runs.StoryCancelInteraction(operation, args.OptionalString("token") ?? throw new RuleException("missing-argument", "token"));
                return true;
            case "story-goto": result = Goto(operation, args.OptionalId("questId"), args.TryGetProperty("walkOnly", out var wo) && wo.ValueKind == JsonValueKind.True); return true;
            default: return false;
        }
    }

    private object Interact(Operation operation, long instanceId)
    {
        var profile = runs.GetCharacter(operation.OwnerId, operation.CharacterId);
        var career = profile.Career;
        // Replay of the same request: the stored receipt's pending interaction is the answer.
        if (!TryPosition(career.CharacterId, out var territory, out var feet) && !(career.Story.Pending is { } open0 && open0.Token == TokenFor(operation)))
            throw new RuleException("story-no-position", "請先進入城鎮或野外。");
        if (career.Story.Pending is { } open && open.Token == TokenFor(operation)) return new { interaction = ViewOf(open), transitions = TransitionsFor(career, open.Territory, open.InstanceId, new Vector3((float)open.X, (float)open.Y, (float)open.Z)) };
        if (town.Loading(career.CharacterId, tick) || fields.Loading(career.CharacterId, tick)) throw new RuleException("territory-loading", "區域載入中。");
        if (fields.InCombat(career.CharacterId)) throw new RuleException("in-combat", "戰鬥中無法對話。");
        var station = territory == 130 ? TownPresence.UldahStations.FirstOrDefault(s => s.InstanceId == instanceId) : null;
        int npcId; string? name; Vector3 at;
        if (territories.Npcs.Placements.GetValueOrDefault(territory)?.FirstOrDefault(p => p.InstanceId == instanceId) is { } npc)
        { npcId = npc.BaseId; name = npc.Name; at = npc.Position; }
        else if (territories.Npcs.Aethernet.GetValueOrDefault(territory)?.FirstOrDefault(a => a.MarkerInstanceId == instanceId) is { } crystal)
        { npcId = crystal.AetheryteId; name = crystal.Name; at = crystal.Position; station ??= new TownStation("aetheryte", crystal.AetheryteId, instanceId, crystal.Range, "aethernet point"); }
        else throw new RuleException("npc-unknown", "這裡沒有這位人物。");
        var range = station?.Range ?? StoryBook.ReachRange;
        if (TerritoryNpcs.Planar(at, feet) > range || Math.Abs(at.Y - feet.Y) > StoryBook.VerticalTolerance)
            throw new RuleException("npc-not-in-range", "請再靠近一點。");
        var level = runs.PermanentLevel(career, profile.Run?.JobId ?? career.SelectedJobId);
        var plan = Book.PlanInteraction(career, level, npcId, territory, at.X, at.Y, at.Z);
        string kind; int? questId = null, todo = null; StorySceneRef? scene = null; string? stationId = null;
        if (plan is not null) { kind = plan.Kind; questId = plan.QuestId; todo = plan.TodoIndex; scene = plan.Scene; }
        else if (runs.JobQuestState(career).Offers.FirstOrDefault(o => o.Issuer.Id == npcId || o.Receiver.Id == npcId) is { } job)
        { kind = "job-quest"; questId = job.QuestId; }
        else if (station is not null) { kind = "station"; stationId = station.Id; }
        else kind = "talk";
        var scenes = scene?.Scenes ?? [];
        var pending = new StoryPendingInteraction(TokenFor(operation), npcId, instanceId, name, kind, questId, todo,
            questId is { } q && kind.StartsWith("quest-", StringComparison.Ordinal) ? $"data/story/scenes/{q}.json" : null, scenes, scene?.Play, scene?.Basis,
            questId is { } qq && scenes.Count > 0 ? Book.Expects(qq, scenes) : [], stationId, territory, at.X, at.Y, at.Z);
        runs.StoryOpenInteraction(operation, pending);
        return new { interaction = ViewOf(pending), transitions = TransitionsFor(career, territory, instanceId, feet) };
    }

    /// <summary>
    /// Territory transitions this NPC offers (docs/server-v31.md "Territory transitions from NPCs and objects"): the travel-index warps whose source
    /// placement is this instance, with the Warp row's question, the guard's success/fail line (DefaultTalk), the lock reason and the arrival facing.
    /// The client plays the line, asks the question and confirms with `warp {sourceId: instanceId, warpRow}`.
    /// </summary>
    private IReadOnlyList<TravelWarpView> TransitionsFor(Career career, int territory, long instanceId, Vector3 feet) =>
        TerritoryTravel.Options(territories, runs, career, territory, feet).Warps.Where(w => w.InstanceId == instanceId).ToArray();

    private static NpcInteractionView ViewOf(StoryPendingInteraction p) => new(p.Token, new(p.NpcId, p.InstanceId, p.NpcName), p.Kind, p.QuestId, p.TodoIndex,
        p.Script, p.Scenes, p.Play, p.Basis, p.Expects, p.Station);

    private static string TokenFor(Operation operation) => Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
        System.Text.Encoding.UTF8.GetBytes(operation.OwnerId + "\0" + operation.CharacterId + "\0" + operation.Id)))[..20].ToLowerInvariant();

    private object SceneResult(Operation operation, JsonElement args)
    {
        var token = args.OptionalString("token") ?? throw new RuleException("missing-argument", "token");
        if (runs.StoryResolved(operation.OwnerId, operation.CharacterId, token) is { } done) return new SceneResultView(token, done, true);
        var career = runs.GetCharacter(operation.OwnerId, operation.CharacterId).Career;
        var pending = career.Story.Pending is { } p && p.Token == token ? p : throw new RuleException("interaction-unknown-token", "沒有進行中的這段對話。");
        var skipped = args.TryGetProperty("skipped", out var s) && s.ValueKind == JsonValueKind.True;
        // Answers by method: the expected call (scene, callId) names the method; a skipped scene leaves them out (default = yes).
        var answers = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        if (args.TryGetProperty("results", out var results) && results.ValueKind == JsonValueKind.Array)
            foreach (var r in results.EnumerateArray())
            {
                if (!r.TryGetProperty("value", out var value)) continue;
                var scene = r.TryGetProperty("scene", out var sc) && sc.TryGetInt32(out var sv) ? sv : -1;
                var call = r.TryGetProperty("callId", out var c) && c.TryGetInt32(out var cv) ? cv : -1;
                var method = pending.Expects.FirstOrDefault(e => e.Scene == scene && e.CallId == call)?.Method
                    ?? (r.TryGetProperty("method", out var m) ? m.GetString() : null);
                if (method is not null) answers.TryAdd(method, value.Clone());
            }
        IReadOnlyList<StoryAppliedView>? external = null;
        if (pending.Kind == "job-quest" && pending.QuestId is { } jobQuest)
        {
            // Job quests keep their own one-interaction rule (job-quest-interact); the scene only confirms it.
            try { runs.InteractJobQuest(new Operation(Sub(operation.Id, "job"), operation.OwnerId, operation.CharacterId), pending.NpcId, jobQuest); external = [new("job-quest", jobQuest, null)]; }
            catch (RuleException error) { external = [new("job-quest-" + error.Code, jobQuest, null)]; }
        }
        runs.StorySceneResult(operation, Book, token, answers, skipped, external);
        var applied = runs.StoryResolved(operation.OwnerId, operation.CharacterId, token) ?? [];
        // qb-adapt-v1: a yes to YesNoQuestBattle moves the player into the duty now (a replayed token never starts it again).
        object? battle = null;
        if (applied.FirstOrDefault(a => a.Kind == "quest-battle-start") is { QuestId: { } bq, TodoIndex: { } bt })
            try { battle = StartBattle(operation.OwnerId, operation.CharacterId, bq, bt); }
            catch (RuleException error) { battle = new { error = error.Code, message = error.Message }; }
        return new SceneResultView(token, applied, false, battle);
    }

    private static string Sub(string requestId, string suffix) => (requestId.Length > 120 ? requestId[..120] : requestId) + ":" + suffix;

    // ------------------------------------------------------------------------------------------------ journal "go to"
    private StoryGotoView Goto(Operation operation, int? questId, bool walkOnly = false)
    {
        var profile = runs.GetCharacter(operation.OwnerId, operation.CharacterId);
        var view = View(profile);
        var objective = (questId is { } q
                ? view.Active.Where(a => a.Id == q).SelectMany(a => a.Objectives).FirstOrDefault(o => o.TerritoryId != 0)
                  ?? view.Available.Where(a => a.Id == q).Select(a => a.Issuer).FirstOrDefault()
                : view.Guide)
            ?? throw new RuleException("story-goto-nothing", view.Blocked is { } b ? $"主線停在「{b.Name}」：{b.Reason}" : "目前沒有可前往的任務目標。");
        if (objective.TerritoryId == 0) throw new RuleException("story-goto-not-served", "目標所在區域尚未開放。");
        var here = TryPosition(profile.Career.CharacterId, out var territory, out var feet);
        var target = new Vector3((float)objective.X, (float)objective.Y, (float)objective.Z);
        var map = territories.Map(objective.TerritoryId);
        var placements = territories.Npcs.Placements.GetValueOrDefault(objective.TerritoryId);
        long? instance = placements?.Where(p => p.BaseId == objective.TargetId).OrderBy(p => TerritoryNpcs.Planar(p.Position, target)).Select(p => (long?)p.InstanceId).FirstOrDefault();
        var same = here && territory == objective.TerritoryId;
        var route = Route(profile.Career, here ? territory : null, feet, objective.TerritoryId, target, walkOnly, ReachFor(objective));
        return new StoryGotoView(objective.QuestId, objective.QuestName, objective.TodoIndex, objective.Type, objective.Text, objective.TargetKind, objective.TargetId,
            objective.TargetName, objective.TerritoryId, map?.PlaceName, new(objective.X, objective.Y, objective.Z), instance, same,
            same ? Math.Round(TerritoryNpcs.Planar(feet, target), 1) : null, route);
    }

    /// <summary>Radius the guide walker needs to stand in to count as arrived (same rule as the chain walker's GoTo).</summary>
    private static float ReachFor(StoryObjectiveView objective) => objective.Type switch
    {
        "attune" => (float)StoryBook.AetheryteRange,
        "travel" => (float)Math.Max(StoryBook.ReachRange, objective.Radius),
        "defeat" when objective.Radius > 0 => (float)Math.Min(objective.Radius, 60),
        _ => (float)StoryBook.ReachRange,
    };

    /// <summary>One edge of the route graph: an exit volume or a warp source, and where it lands.</summary>
    private sealed record RouteEdge(string Kind, int From, int To, long ExitInstanceId, TravelWarp? Warp, TravelPlacement? Source, TerritoryExit? Exit, Vector3? Arrival, int Cost, string Key);

    private RouteReach? routeReach;
    /// <summary>Region reachability used by routes (flood counters are read by checks).</summary>
    public RouteReach Routing => routeReach ??= new RouteReach(territories);

    /// <summary>Edges leaving a territory: served exits (cost 1) and unlocked, affordable warps with a placed source (cost 20; same-territory lifts included).</summary>
    private List<RouteEdge> EdgesFrom(Career career, int t, int level)
    {
        var list = new List<RouteEdge>();
        if (territories.Map(t) is not { } map) return list;
        var book = territories.Travel;
        foreach (var exit in map.Exits)
            if (territories.Map(exit.DestinationTerritoryId) is { } dest)
                list.Add(new("exit", t, dest.TerritoryId, exit.InstanceId, null, null, exit,
                    exit.DestinationPopId is { } popId && dest.Pops.TryGetValue(popId, out var pop) ? pop.Position : null, 1, "e" + exit.InstanceId));
        foreach (var w in book.Warps.Where(w => w.TerritoryId == t && w.Placements.Count > 0 && territories.Map(w.DestTerritoryId) is not null))
        {
            var grant = book.GrantFor(career, "warp", w.WarpRow, w.DestTerritoryId);
            if (TravelBook.Locked(w, career, level, grant) is not null || (w.Gil != 0 && grant is null)) continue;
            var dest = territories.Map(w.DestTerritoryId)!;
            Vector3? arrival = w.DestPopRangeId is { } popId && dest.Pops.TryGetValue(popId, out var pop) ? pop.Position : w.DestPosition;
            foreach (var placement in w.Placements)
                list.Add(new("warp", t, w.DestTerritoryId, 0, w, placement, null, arrival, 20, $"w{w.WarpRow}:{placement.InstanceId}"));
        }
        return list;
    }

    /// <summary>
    /// Route search over (territory, walkable region) nodes, rule route-regions-v1: from the character's region the usable edges are the exits and warp
    /// sources that have a cell in that region (<see cref="RouteReach"/>); each lands at its arrival point, which lies in some region of the destination,
    /// and the goal is a node in the target's territory whose region has a cell within reach of the target. A territory is therefore several nodes: the
    /// airship-landing level of 130 is a region of its own, entered by a lift warp, and a plain exit route never reaches it. Edge costs as before (exit 1,
    /// warp 20, same-territory lifts included); A* with the territory-level cost as bound, every (territory, region) node finalized once.
    /// Fields and unserved maps have no regions (answered unknown = reachable).
    /// </summary>
    private List<RouteEdge>? SearchRoute(Career career, int start, Vector3 feet, int to, Vector3 target, float reach, out string? why)
    {
        why = null;
        var level = runs.PermanentLevel(career, career.SelectedJobId);
        var edgeCache = new Dictionary<int, List<RouteEdge>>();
        List<RouteEdge> Edges(int t) { if (!edgeCache.TryGetValue(t, out var e)) edgeCache[t] = e = EdgesFrom(career, t, level); return e; }
        var all = territories.AllMaps.Select(m => m.TerritoryId).Distinct().SelectMany(Edges).ToArray();
        // Where the body lands, as the travel code grounds it (TerritoryTravel.Arrive); a flooded map needs the grounded point to find its region.
        Vector3? Landing(RouteEdge e)
        {
            if (e.Arrival is not { } raw || !Routing.Applies(e.To)) return e.Arrival;
            return FieldTerritory.Stand(territories.Map(e.To)!.Collision, raw);
        }
        // Goal edges: the edges into the target's territory that land in a region with a cell within reach of the target. The territory-level cost to a goal
        // edge's source is the A* bound, so exit chains through other towns are not explored (and flooded) ahead of a lift that lands on the target's level.
        var goalEdges = new HashSet<RouteEdge>(ReferenceEqualityComparer.Instance);
        foreach (var e in all.Where(e => e.To == to))
            if (Landing(e) is { } at0 ? RouteReach.ToPoint(Routing.RegionOf(to, at0), target, reach) != RouteReach.Reach.No : e.Warp is null)
                goalEdges.Add(e);
        var bound = new Dictionary<int, int>();
        var back = new PriorityQueue<int, int>();
        foreach (var e in goalEdges) if (e.Cost < bound.GetValueOrDefault(e.From, int.MaxValue)) { bound[e.From] = e.Cost; back.Enqueue(e.From, e.Cost); }
        while (back.TryDequeue(out var t, out var c))
        {
            if (c > bound[t]) continue;
            foreach (var e in all.Where(e => e.To == t))
                if (c + e.Cost < bound.GetValueOrDefault(e.From, int.MaxValue)) { bound[e.From] = c + e.Cost; back.Enqueue(e.From, c + e.Cost); }
        }
        if (!bound.ContainsKey(start) && !(start == to)) { why = "no served exit or warp chain leads from here to a part of the target's territory the target can be walked to from"; return null; }
        int Remaining(RouteEdge e) => goalEdges.Contains(e) ? 0 : bound.GetValueOrDefault(e.To, int.MaxValue / 4);
        var arrivals = new Dictionary<(int, int), (int Cost, (int, int)? Parent, RouteEdge? Via, int Territory, RouteReach.Region? Region)>();
        var open = new PriorityQueue<((int, int) Parent, RouteEdge Edge), int>();
        bool Expand((int, int) key)
        {
            var (cost, _, _, t, region) = arrivals[key];
            if (t == to && RouteReach.ToPoint(region, target, reach) != RouteReach.Reach.No) return true;
            foreach (var e in Edges(t))
                if (goalEdges.Contains(e) || bound.ContainsKey(e.To)) open.Enqueue((key, e), cost + e.Cost + Remaining(e));
            return false;
        }
        var startRegion = Routing.RegionOf(start, feet);
        var startKey = (start, startRegion?.Id ?? 0);
        arrivals[startKey] = (0, null, null, start, startRegion);
        if (Expand(startKey)) return [];
        while (open.TryDequeue(out var candidate, out _))
        {
            var (parent, e) = candidate;
            var (cost, _, _, _, region) = arrivals[parent];
            if ((e.Exit is not null ? RouteReach.ToExit(region, e.Exit) : RouteReach.ToPoint(region, e.Source!.Position, (float)StoryBook.ReachRange - 0.5f)) == RouteReach.Reach.No) continue;
            // A warp whose arrival has no floor is refused by travel too.
            var landing = Landing(e);
            if (landing is null && e.Warp is not null && Routing.Applies(e.To)) continue;
            var landed = landing is { } at ? Routing.RegionOf(e.To, at) : null;
            var key = (e.To, landed?.Id ?? 0);
            if (arrivals.ContainsKey(key)) continue;
            arrivals[key] = (cost + e.Cost, parent, e, e.To, landed);
            if (Expand(key)) return Path(key);
        }
        why = to == start ? "the target is not on foot from here and no lift or warp reaches it" : "no route from here reaches the target on foot";
        return null;

        List<RouteEdge> Path((int, int) key)
        {
            var path = new List<RouteEdge>();
            for ((int, int)? k = key; k is { } at && arrivals[at].Via is { } via; k = arrivals[at].Parent) path.Insert(0, via);
            return path;
        }
    }

    private StoryRouteStep StepOf(RouteEdge e)
    {
        var from = territories.Map(e.From)?.PlaceName; var to = territories.Map(e.To)?.PlaceName;
        if (e.Exit is not null)
            return new("exit", e.From, e.To, ExitInstanceId: e.Exit.InstanceId, Text: $"走到出口前往「{to ?? e.To.ToString()}」 (walk into exit {e.Exit.InstanceId} to {e.To})");
        var w = e.Warp!;
        var what = w.Name ?? w.Question ?? "warp " + w.WarpRow;
        return new("warp", e.From, e.To, WarpRow: w.WarpRow, SourceInstanceId: e.Source!.InstanceId, SourceName: w.SourceName, WarpName: w.Name, Question: w.Question,
            Text: $"找「{w.SourceName}」，選擇「{what}」（{from ?? e.From.ToString()} → {to ?? e.To.ToString()}） (talk to {w.SourceName}, warp {w.WarpRow})");
    }

    private StoryGotoRoute RouteOf(IReadOnlyList<RouteEdge> path, int from)
    {
        var steps = path.Select(StepOf).ToArray();
        var hops = path.Select(e => e.To).ToArray();
        var first = path[0];
        var next = steps[0].Text + (path.Count > 1 ? $"；之後 {path.Count - 1} 步" : "；然後走向目標");
        return first.Warp is { } fw
            ? new("warp", WarpRow: fw.WarpRow, SourceInstanceId: first.Source!.InstanceId, Hops: hops, Steps: steps,
                Note: (fw.QuestScript is not null ? "quest-script entry: talk to the NPC, confirm the question. " : "") + "Next hop: " + next)
            : new("exit", ExitInstanceId: first.ExitInstanceId, Hops: hops, Steps: steps, Note: "Next hop: " + next);
    }

    /// <summary>walkOnly (story-goto {walkOnly: true}): skip the teleport option and answer with the exit/warp route only (clients that prefer to walk; the chain walker).</summary>
    private StoryGotoRoute Route(Career career, int? from, Vector3 feet, int to, Vector3 target, bool walkOnly = false, float reach = (float)StoryBook.ReachRange)
    {
        if (territories.Map(to) is null) return new("none", Note: "target territory not served");
        if (from == to)
        {
            // A target on the same level connected on foot (or in an unflooded field): walk. Otherwise a lift/warp inside the territory or a detour via another one.
            if (Routing.Walkable(to, feet, target, reach) != RouteReach.Reach.No)
            {
                // A town aethernet point much nearer to the target than the player is: offer the hop.
                var hop = (territories.Npcs.Aethernet.GetValueOrDefault(to) ?? []).OrderBy(a => TerritoryNpcs.Planar(a.Position, target)).FirstOrDefault();
                return hop is not null && TerritoryNpcs.Planar(hop.Position, target) + 30 < TerritoryNpcs.Planar(feet, target)
                    ? new("aethernet", hop.AetheryteId, Note: "town aethernet: stand at a crystal or shard and send town-aethernet") : new("here");
            }
            return SearchRoute(career, to, feet, to, target, reach, out var why1) is { Count: > 0 } samePath ? RouteOf(samePath, to)
                : new("unreachable", Note: "the target is in a part of this territory that cannot be walked to from here: " + why1);
        }
        var book = territories.Travel;
        if (!walkOnly && book.Aetherytes.Values.Where(a => a.TerritoryId == to && TravelBook.Attuned(career, a.AetheryteId))
                .OrderBy(a => a.Pops.Where(p => p.Position is not null).Select(p => TerritoryNpcs.Planar(p.Position!.Value, target)).DefaultIfEmpty(1e9).Min())
                .FirstOrDefault() is { } aetheryte)
        {
            var grant = book.GrantFor(career, "teleport", 0, to);
            return new("teleport", aetheryte.AetheryteId, grant is not null ? 0 : book.TeleportFee(from, to));
        }
        if (from is { } start && SearchRoute(career, start, feet, to, target, reach, out _) is { Count: > 0 } path) return RouteOf(path, start);
        return new("go", Note: "no served exit, warp or attuned aetheryte leads there; territory-go moves you (not an original mechanism)");
    }

    // ------------------------------------------------------------------------------------------------ pop conditions
    /// <summary>Main scenario quests that use a Level placement (issuer, target, step targets), by Level row id.</summary>
    private Dictionary<long, int[]> PlacementQuests() => placementQuests ??= Book.Quests.Values
        .SelectMany(q => q.Steps.SelectMany(s => s.Targets).Append(q.Issuer).Append(q.Target)
            .Where(t => t.Where is { LevelId: > 0 }).Select(t => (t.Where!.LevelId, q.Id)))
        .GroupBy(x => x.LevelId).ToDictionary(g => g.Key, g => g.Select(x => x.Id).Distinct().ToArray());

    /// <summary>
    /// npc-pop-v1: generic-layer placements are shown. A quest-layer placement that a main scenario quest uses (by Level row) is
    /// shown while one of those quests is active or can be accepted, and hidden otherwise; quest-layer placements no MSQ quest
    /// references stay shown (their condition is not interpreted). Ul'dah stations are always shown.
    /// </summary>
    public IReadOnlyList<TerritoryNpcView>? Pop(Career career, IReadOnlyList<TerritoryNpcView>? npcs)
    {
        if (npcs is null || npcs.Count == 0) return npcs;
        var index = PlacementQuests();
        HashSet<int>? open = null;
        return npcs.Select(n =>
        {
            if (n.LayerClass is not ("quest" or "opening-only")) return n with { Visible = true, Pop = "shown: " + (n.LayerClass is { Length: > 0 } c ? c : "generic") + " layer" };
            if (TownPresence.UldahStations.Any(s => s.InstanceId == n.InstanceId)) return n with { Visible = true, Pop = "shown: station" };
            if (!index.TryGetValue(n.LevelRow ?? n.InstanceId, out var quests) && !index.TryGetValue(n.InstanceId, out quests))
                return n.LayerClass == "opening-only" ? n with { Visible = false, Pop = "hidden: opening-only layer without an MSQ reference" }
                    : n with { Visible = true, Pop = "shown: quest layer, condition not interpreted (no MSQ reference)" };
            open ??= career.Story.Active.Keys.Concat(Book.Candidates(career).Select(q => q.Id)).ToHashSet();
            var live = quests.FirstOrDefault(open.Contains);
            return live != 0 ? n with { Visible = true, Pop = $"shown: MSQ {live} active or available" }
                : n with { Visible = false, Pop = $"hidden: MSQ placement of {string.Join("/", quests.Take(4))}, none active or available" };
        }).ToArray();
    }

    private long tick;
    /// <summary>Authority tick (for loading checks in commands).</summary>
    public void SetTick(long value) => tick = value;
}
