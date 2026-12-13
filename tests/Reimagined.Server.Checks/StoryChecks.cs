using System.Diagnostics;
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.Geometry;
using Reimagined.Runs;
using Reimagined.Server;

/// <summary>
/// In-process checks of the main scenario step runtime (StoryBook + StoryQuestHost) on the real served territories:
/// a fresh Ul'dah THM walks (per-tick town-move / territory-move input on original collision, through original exits)
/// from the town spawn through every quest the chain allows in order; route coverage with each blocked quest's reason;
/// a seeded kill step counted from normal field kills; and the state of a copy of the real save. Engineering evidence only.
/// </summary>
/// <summary>A check that was deliberately not run (reported as skipped, not as passed).</summary>
internal sealed class SkippedCheck(string reason) : Exception(reason);

internal static class StoryChecks
{
    public static async Task<List<object>> RunAsync(string project, string scratchDirectory)
    {
        await Task.Yield();
        var results = new List<object>();
        var measurements = new JsonObject();
        var json = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, PropertyNameCaseInsensitive = true };
        json.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        T Read<T>(string relative) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(project, relative)), json)!;
        var routes = new[] { "config/dungeons/totorak-study.json", "config/dungeons/windcut-quarry.json", "config/dungeons/eight-party-drill.json" }
            .Select(Read<EncounterSet>).ToArray();
        var encounters = new EncounterSettings(routes, Read<EncounterSet[]>("config/job-trials.json"), Read<EncounterSet[]>("config/story/battle-routes.json"),
            Read<EncounterSet[]>("config/travel/field-hunts.json"), catalog.NativeItems.Where(item => item.Slot != null).Select(item => item.AsEquipment()));
        var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"), Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(project, "state/conversion-cache/field-hunts"), encounters.FieldRoutes, FieldFlight.Load(Path.Combine(project, "config/travel/flight.json")));
        var territories = TerritoryCatalog.Load(project);
        Directory.CreateDirectory(scratchDirectory);
        var runs = new RunService(catalog, Path.Combine(scratchDirectory, "story-careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
        var fields = new FieldWorlds(territories, runs, catalog, travel, encounters.Equipment, encounters.FieldRoutes) { ClientLoadingHold = false };
        var presence = new TownPresence(territories, runs, travel, fields) { ClientLoadingHold = false };
        var story = new StoryQuestHost(project, territories, fields, presence, runs);
        var book = story.Book;
        measurements["load"] = new JsonObject { ["quests"] = book.Quests.Count, ["ms"] = Math.Round(story.LoadTime.TotalMilliseconds) };
        long tick = 1;

        // Development knob: FFXIV_SERVER_CHECKS_STORY_ONLY_NAME="66087" runs only the story checks whose name contains the text (the others are not run and
        // not recorded; the evidence of such a run is partial and must not replace a full run).
        var onlyName = Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_STORY_ONLY_NAME");
        // A check that did not run (knob) is recorded as skipped, never as passed: the result carries `skipped` and no `passed` member, so neither the failure
        // count nor the pass count of Program.cs includes it. `partial` marks the run as filtered/knobbed so its evidence does not replace the full-walk file.
        var partial = new List<string>();
        if (!string.IsNullOrEmpty(onlyName)) partial.Add("STORY_ONLY_NAME=" + onlyName);
        foreach (var knob in new[] { "SKIP_WALK", "WALK_SEED", "WALK_PROBE", "QB_FIGHT", "QB44_MEASURE" })
            if (!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_" + knob))) partial.Add(knob);
        void Record(string name, Action body)
        {
            if (!string.IsNullOrEmpty(onlyName) && !name.Contains(onlyName, StringComparison.Ordinal)) return;
            try { body(); results.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
            catch (SkippedCheck skip) { results.Add(new { name, skipped = true, reason = skip.Message }); Console.WriteLine("SKIP " + name + " " + skip.Message); }
            catch (Exception error) { results.Add(new { name, passed = false, error = error.ToString() }); Console.WriteLine("FAIL " + name + " " + error.Message); }
        }
        void Require(bool condition, string message) { if (!condition) throw new Exception(message); }
        static string? Refusal(Action action) { try { action(); return null; } catch (RuleException error) { return error.Code; } }
        static float Planar(Vector3 a, Vector3 b) => MathF.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z));

        // ------------------------------------------- separate LGB-layer kill bindings (data/story/msq/enemy-bindings.json)
        Record("story_reads_separate_enemy_bindings_file_when_present", () =>
        {
            var probe = Path.Combine(scratchDirectory, "enemy-bindings-probe.json");
            File.WriteAllText(probe, """{"schemaVersion":1,"quests":{"65000":{"enemies":{"ENEMY0":{"layoutInstanceId":7,"bNpcBaseId":10,"bNpcNameId":20,"tcName":"probe","status":"name-bound-reference"},"ENEMY1":{"bNpcBaseId":11,"bnpcNameId":null,"status":"unresolved","candidates":[{"bnpcNameId":21,"name":"candidate"}]}}}}}""");
            var read = StoryBook.LoadEnemyBindings(probe);
            Require(read.Count == 1 && read[65000].Length == 2 && read[65000][0] is { LayoutInstanceId: 7, BNpcBaseId: 10, BNpcNameId: 20, Name: "probe", Status: "name-bound-reference" } &&
                read[65000][1] is { BNpcNameId: 0, Status: "unresolved", Use: null }, "binding file not read per schema 1 (ambiguous or unnamed candidates must not bind)");
            Require(StoryBook.LoadEnemyBindings(Path.Combine(scratchDirectory, "absent.json")).Count == 0, "absent file produced bindings");
            var real = Path.Combine(project, "data/story/msq/enemy-bindings.json");
            var all = StoryBook.LoadEnemyBindings(real).Values.SelectMany(x => x).ToArray();
            measurements["enemyBindingsFile"] = new JsonObject { ["present"] = File.Exists(real), ["quests"] = all.Select(b => b.QuestId).Distinct().Count(),
                ["entries"] = all.Length, ["strict"] = all.Count(b => b.Status == "name-bound-reference"),
                ["drift"] = all.Count(b => b.Status == "name-bound-reference-position-drift"), ["unresolved"] = all.Count(b => b.Status == "unresolved"),
                ["usedStrict"] = all.Count(b => b.Use == "strict"), ["usedDrift"] = all.Count(b => b.Use == "drift"), ["usedPresumed"] = all.Count(b => b.Use == "presumed") };
            if (File.Exists(real))
            {
                using var raw = JsonDocument.Parse(File.ReadAllBytes(real));
                var fileQuests = raw.RootElement.GetProperty("quests").EnumerateObject().Count();
                Require(all.Select(b => b.QuestId).Distinct().Count() == fileQuests, $"Loader read {all.Select(b => b.QuestId).Distinct().Count()} of {fileQuests} quests in enemy-bindings.json.");
            }
        });

        // ---------------------------------------------------------------- coverage (pure data, THM Ul'dah character)
        Record("story_route_coverage_in_chain_order_with_blocked_reasons", () =>
        {
            var route = book.Routes["uldah"];
            var probe = new Career { CharacterId = "probe", OriginTownId = "uldah", StartingJobId = "THM", SelectedJobId = "THM" };
            var rows = new JsonArray(); var runnableInOrder = 0; var chainOpen = true; var runnableAny = 0;
            var reasons = new SortedDictionary<string, int>(StringComparer.Ordinal);
            var detail = new JsonArray(); var runnableIds = new JsonArray();
            foreach (var id in route)
            {
                var quest = book.Quests[id];
                if (!book.VariantAllowed(probe, quest)) continue;
                var category = quest.Blocked is null ? "runnable"
                    : quest.Blocked.Contains("is not built", StringComparison.Ordinal) || quest.Blocked.Contains("not built on the server", StringComparison.Ordinal) ? "territory-not-built"
                    : quest.Blocked.Contains("instanced battle", StringComparison.Ordinal) ? "instanced-battle-no-route"
                    : quest.Blocked.Contains("instance ", StringComparison.Ordinal) ? "instance-not-built"
                    : quest.Blocked.Contains("spawn-on-arrival", StringComparison.Ordinal) ? "quest-layer-spawn-not-implemented"
                    : quest.Blocked.Contains("unbound", StringComparison.Ordinal) || quest.Blocked.Contains("no BNpcName", StringComparison.Ordinal) ? "kill-target-unbound"
                    : quest.Blocked.Contains("not placed in the served field", StringComparison.Ordinal) ? "monster-not-placed"
                    : quest.Blocked.StartsWith("data error", StringComparison.Ordinal) ? "data-error" : "other";
                reasons[category] = reasons.GetValueOrDefault(category) + 1;
                if (category is not ("territory-not-built" or "runnable"))
                    detail.Add(new JsonObject { ["id"] = id, ["name"] = quest.Name, ["category"] = category, ["reason"] = quest.Blocked });
                else if (category == "runnable") runnableIds.Add((JsonNode)$"{id} {quest.Name} Lv{quest.Level}");
                if (quest.Blocked is null) runnableAny++;
                if (chainOpen && quest.Blocked is null) runnableInOrder++; else chainOpen = false;
                if (rows.Count < 40) rows.Add(new JsonObject { ["order"] = quest.Order, ["id"] = id, ["name"] = quest.Name, ["level"] = quest.Level,
                    ["runnable"] = quest.Blocked is null, ["reason"] = quest.Blocked });
            }
            measurements["coverage"] = new JsonObject { ["route"] = "uldah (THM variant)", ["runnableInChainOrder"] = runnableInOrder,
                ["runnableIfPrerequisitesWereMet"] = runnableAny, ["byCategory"] = JsonSerializer.SerializeToNode(reasons), ["blockedOnBuiltTerritories"] = detail, ["runnable"] = runnableIds, ["first40"] = rows };
            Require(runnableInOrder >= 4, $"Only {runnableInOrder} quests run in chain order.");
            Require(book.Quests[66086].Blocked is null && book.Quests[66086].Steps.Any(s => s.Type == "battle"), "66086 is not runnable through its adapted duty: " + book.Quests[66086].Blocked);
            // Duties the step machine does not represent: a QuestBattle param but no battle ToDo (e.g. 65872 QuestBattle 39); counted as skipped, not played.
            measurements["coverage"]!["questBattleNotRepresented"] = new JsonArray(route.Select(id => book.Quests[id]).Where(q => q.Blocked is null &&
                !book.Battles.ContainsKey(q.Id) && File.ReadAllText(q.File).Contains("\"questBattleId\"", StringComparison.Ordinal))
                .Select(q => (JsonNode)$"{q.Id} {q.Name}").ToArray());
        });

        // ---------------------------------------------------------------- end-to-end walk
        const string owner = "story-owner";
        var characterId = runs.CreateCharacter(new Operation("create-story", owner, "story-thm"), "THM", "主線測試").Career.CharacterId;
        foreach (var (op, item) in new[] { ("starter-eq", "starter.thm.staff") })
        {
            runs.GrantEquipment(new Operation(op, owner, characterId), item);
            runs.Equip(new Operation(op + "-equip", owner, characterId), encounters.Equipment[item]);
        }
        CharacterView Profile() => runs.GetCharacter(owner, characterId);
        void Step(int count = 1) { for (var i = 0; i < count; i++) { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); } }
        (int Territory, Vector3 Feet) Where()
        {
            if (fields.Present(characterId)) { fields.TryPosition(characterId, out var t, out var f); return (t, f); }
            var view = presence.View(Profile().Career, tick) ?? throw new Exception("Neither in town nor in the field.");
            return (view.TerritoryId, new Vector3((float)view.Self.X, (float)view.Self.Y, (float)view.Self.Z));
        }
        void Move(float dx, float dz)
        {
            if (fields.Present(characterId))
                fields.Command(Profile().Career, new Operation("move-" + tick, owner, characterId), "territory-move",
                    JsonSerializer.SerializeToElement(new { x = dx, z = dz }), tick, out _);
            else presence.Move(Profile().Career, dx, dz, tick);
        }
        TerritoryMap MapOf(int territory) => territories.Maps.GetValueOrDefault(territory) ?? territories.FieldMaps[territory];
        var walkLog = new JsonArray(); var totalTicks = 0L; var snags = 0;
        // Walk to a point (within `reach`) or into an exit volume, over a flood graph of the original collision.
        string Walk(Vector3 goal, float reach, TerritoryExit? exit, string label, int replans = 0, int legs = 0)
        {
            var (territory, start) = Where();
            var map = MapOf(territory);
            // Flood from the start only: every node is reachable, so an NPC behind a counter (莫莫蒂) is approached from the
            // nearest walkable cell within reach instead of from its own enclosed cell.
            var graph = PcbDerivedWalkGraph.Flood(map.Collision.Mover, [start + new Vector3(0, 0.5f, 0)], out var nodes,
                maxRadius: Planar(start, exit?.Centre ?? goal) * 1.2f + 60);
            var goalNode = -1; var best = float.PositiveInfinity;
            for (var n = 0; n < graph.NodeCount; n++)
            {
                var p = graph.NodePosition(n);
                var ok = exit is not null ? exit.Contains(p + new Vector3(0, 0.9f, 0))
                    : Planar(p, goal) < reach - 0.3f && MathF.Abs(p.Y - goal.Y) < StoryBook.VerticalTolerance - 1;
                if (!ok) continue;
                var d = Planar(p, exit?.Centre ?? goal);
                if (d < best) { best = d; goalNode = n; }
            }
            // Long leg: the flood hit its node cap before reaching the goal (w1f2, 700 m). Walk to the flooded node nearest the goal (planar) and plan again from there;
            // each leg must come at least 30 m closer or the walk fails as before. A harness rule: the server's mover has no such cap.
            var intermediate = false;
            if (goalNode < 0 && graph.Truncated && nodes[0] >= 0 && legs < 12)
            {
                var nearest = -1; var nearestD = float.PositiveInfinity;
                for (var n = 0; n < graph.NodeCount; n++) { var d2 = Planar(graph.NodePosition(n), exit?.Centre ?? goal); if (d2 < nearestD) { nearestD = d2; nearest = n; } }
                if (nearest >= 0 && nearestD < Planar(start, exit?.Centre ?? goal) - 30) { goalNode = nearest; intermediate = true; }
            }
            if (nodes[0] < 0 || goalNode < 0) throw new Exception($"{label}: no reachable approach in {map.BgName} from {start} to {goal} (flood {graph.NodeCount} nodes).");
            var path = new List<int>();
            if (!graph.TryFindPath(nodes[0], goalNode, new PcbDerivedWalkGraph.PathScratch(), path, 2_000_000))
                throw new Exception($"{label}: no walkable route in {map.BgName} from {start} to {goal} (flood {graph.NodeCount} nodes).");
            var points = path.Select(graph.NodePosition).ToList();
            if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_WALK_PROBE") is { Length: > 0 })
                Console.WriteLine($"WALK {label} replans {replans} flood {graph.NodeCount} truncated {graph.Truncated} path {points.Count} nodes first {string.Join(" ", points.Take(4))} last {points[^1]}");
            var index = 0; var still = 0; var sidestep = 0; var side = false; var began = tick; var lastAdvance = tick; var lastIndex = 0;
            for (var i = 0; i < 60 * 600; i++)
            {
                // Path-following watchdog: a waypoint not reached in 5 s is skipped; no progress for 20 s re-plans from here.
                if (index != lastIndex) { lastIndex = index; lastAdvance = tick; }
                else if (tick - lastAdvance > 60 * 5 && index < points.Count - 1 && tick - lastAdvance < 60 * 20) { index++; lastIndex = index; }
                else if (tick - lastAdvance >= 60 * 20)
                {
                    if (replans >= 4)
                    {
                        var fv = fields.Present(characterId) ? fields.View(Profile().Career, tick) : null;
                        throw new Exception($"{label}: stuck at {Where().Feet} after {replans} re-plans; next waypoint {points[index]}; " +
                            (fv is null ? "town" : $"field self {JsonSerializer.Serialize(fv.Self)} inCombat {fv.InCombat} status {fv.Status} occupiedExit {fv.OccupiedExit?.InstanceId}"));
                    }
                    walkLog.Add(new JsonObject { ["walk"] = label, ["ticks"] = tick - began, ["outcome"] = "re-plan at " + Where().Feet });
                    totalTicks += tick - began; snags++;
                    return Walk(goal, reach, exit, label, replans + 1);
                }
                var (now, feet) = Where();
                if (intermediate && now == territory && Planar(feet, points[^1]) < 0.4f)
                { walkLog.Add(new JsonObject { ["walk"] = label, ["ticks"] = tick - began, ["outcome"] = "leg " + legs + " end at " + feet }); totalTicks += tick - began; return Walk(goal, reach, exit, label, replans, legs + 1); }
                if (now != territory) { walkLog.Add(new JsonObject { ["walk"] = label, ["ticks"] = tick - began, ["outcome"] = "territory " + now }); totalTicks += tick - began; return "transferred"; }
                if (exit is null && Planar(feet, goal) < reach - 0.2f && MathF.Abs(feet.Y - goal.Y) < StoryBook.VerticalTolerance)
                { walkLog.Add(new JsonObject { ["walk"] = label, ["ticks"] = tick - began, ["outcome"] = "arrived" }); totalTicks += tick - began; return "arrived"; }
                while (index < points.Count - 1 && Planar(feet, points[index]) < 0.15f) index++;
                var target = points[index];
                var d = new Vector2(target.X - feet.X, target.Z - feet.Z);
                if (sidestep > 0) { d = side ? new Vector2(-d.Y, d.X) : new Vector2(d.Y, -d.X); sidestep--; }
                if (d.Length() > 1e-4f) { d = Vector2.Normalize(d); Move(d.X, d.Y); }
                Step();
                var (after, moved) = Where();
                if (after == territory && Planar(moved, feet) < 0.005f && ++still >= 6) { snags++; sidestep = 8; side = !side; still = 0; }
                else if (Planar(moved, feet) >= 0.005f) still = 0;
            }
            throw new Exception($"{label}: did not arrive in 600 s (at {Where().Feet}).");
        }
        // Territory transitions: ask the server (story-goto, the journal's "go to") for the next hop from here, as the client does, and take it. An exit hop is
        // walked into its volume; a warp hop is walked to its source placement (ENpc or EObj), the NPC is talked to (npc-interact lists the transition and the
        // guard's line), the interaction is closed and the confirmed question is sent as the `warp` command through the authority's travel path.
        var transitions = new JsonArray();
        void GoTo(StoryObjectiveView objective)
        {
            var goal = new Vector3((float)objective.X, (float)objective.Y, (float)objective.Z);
            // route-regions-v1: the server decides every hop, including lifts inside one territory (130 to the airship landing), so the loop runs until the
            // server answers "here" (or "aethernet": the same level), not until the territory id matches.
            for (var hop = 0; hop < 12; hop++)
            {
                story.Command(new Operation($"goto-{tick}-{hop}", owner, characterId), "story-goto", JsonSerializer.SerializeToElement(new { walkOnly = true }), out var gotoResult);
                var gotoView = (StoryGotoView)gotoResult!;
                var route = gotoView.Route;
                if (gotoView.QuestId != objective.QuestId || gotoView.TodoIndex != objective.TodoIndex) { if (Where().Territory == objective.TerritoryId) break; }
                if (route.Kind is "here" or "aethernet" && Where().Territory == objective.TerritoryId) break;
                var here = Where().Territory;
                if (route.Kind == "exit")
                {
                    var exit = MapOf(here).Exits.Single(e => e.InstanceId == route.ExitInstanceId);
                    var outcome = Walk(exit.Centre, 0, exit, $"exit {exit.InstanceId} to {exit.DestinationTerritoryId}");
                    Require(outcome == "transferred", $"Exit {exit.InstanceId} did not transfer.");
                    Step(3);
                }
                else if (route.Kind == "warp")
                {
                    var warp = territories.Travel.Warps.First(w => w.WarpRow == route.WarpRow && w.TerritoryId == here && w.Placements.Any(p => p.InstanceId == route.SourceInstanceId));
                    var at = warp.Placements.First(p => p.InstanceId == route.SourceInstanceId).Position;
                    Walk(at, (float)StoryBook.ReachRange - 0.5f, null, $"warp {warp.WarpRow} at {warp.SourceName}");
                    var entry = new JsonObject { ["warpRow"] = warp.WarpRow, ["from"] = here, ["to"] = warp.DestTerritoryId, ["source"] = $"{warp.SourceKind} {warp.SourceId} {warp.SourceName}",
                        ["subtype"] = warp.Subtype, ["question"] = warp.Question };
                    // The offer as the snapshot carries it (state.territory.travel.warps): arrival-mode client, so no npc-interact (it would switch the character to scene-result mode;
                    // the dedicated check story_quest_script_entry_... covers npc-interact's `transitions`).
                    var offered = TerritoryTravel.Options(territories, runs, Profile().Career, here, Where().Feet).Warps.FirstOrDefault(w => w.WarpRow == warp.WarpRow && w.InstanceId == route.SourceInstanceId);
                    Require(offered is { InRange: true, Locked: false }, $"The snapshot does not offer warp {warp.WarpRow} in range and unlocked: {JsonSerializer.Serialize(offered, json)}");
                    entry["intro"] = offered!.Intro; entry["arrivalFacing"] = offered.ArrivalFacing;
                    var moved = presence.Travel.Warp(new Operation($"warp-{warp.WarpRow}-{tick}", owner, characterId), route.SourceInstanceId!.Value, warp.WarpRow, tick, false);
                    transitions.Add(entry);
                    Step(3);
                    Require(Where().Territory == warp.DestTerritoryId, $"Warp {warp.WarpRow} did not arrive in {warp.DestTerritoryId} (now {Where().Territory}).");
                    entry["arrival"] = JsonSerializer.SerializeToNode(Where().Feet.ToString());
                }
                else throw new Exception($"No served route from {here} to {objective.TerritoryId}: {route.Kind} {route.Note}");
                if (hop == 11) throw new Exception($"More than 12 route hops from {here} to {objective.TerritoryId}.");
            }
            var reach = (float)(objective.Type == "attune" ? StoryBook.AetheryteRange : StoryBook.ReachRange);
            // A kill step's position is the centre of its area marker (Level type 51, radius 304 m for 65865), not a standing point: its height is the marker's
            // (65865: 40.85 m, 10 m under the only floor there). Kills count anywhere in the served territory, so the walker only has to be inside the area;
            // the hunt loop then walks to the nearest live target. A point walk to the marker's centre would demand ground at the marker's height.
            if (objective.Type == "defeat" && objective.Radius > 0)
            {
                if (Planar(Where().Feet, goal) <= objective.Radius) return;
                reach = (float)Math.Min(objective.Radius, 60);
            }
            Walk(goal, reach, null, $"{objective.QuestId} {objective.Type} {objective.TargetName}");
        }

        // 66159 walk stall (2026-12-05): in 140 at (251.112, 53.358, 108.612) no standable face lies under the exact centre; the mover holds the body by its
        // support ring, but the combat geometry's re-ground guard only knew the exact-centre rule and froze the actor (the walker stood 80 s and gave up).
        Record("story_combat_geometry_moves_a_body_held_only_by_the_support_ring", () =>
        {
            var map = territories.FieldMaps[140];
            var geometry = new PcbCombatGeometry(map.Collision, Vector3.Zero);
            var feet = new Vector3(251.112f, 53.358f, 108.612f);
            var centreGround = map.Collision.World.TryGetGround(feet.X, feet.Z, feet.Y + 0.05f, feet.Y - 0.05f, map.Collision.Mover.Settings.MinStandNormalY, out _, out _);
            var moved = 0;
            for (var a = 0; a < 8; a++)
                if (geometry.Move(new CombatPoint(feet.X, feet.Z, feet.Y), MathF.Cos(a * MathF.PI / 4) * 0.075, MathF.Sin(a * MathF.PI / 4) * 0.075).Moved) moved++;
            measurements["supportRingRegrounding"] = new JsonObject { ["territory"] = 140, ["point"] = feet.ToString(), ["centreGroundWithin5cm"] = centreGround, ["directionsMoved"] = moved };
            Require(!centreGround, "The fixture point now has ground under its centre; pick another support-ring point.");
            Require(moved >= 6, $"A body held by the support ring moved in only {moved} of 8 directions (frozen by the re-ground guard).");
        });

        // Opt-in narrow reproduction (FFXIV_SERVER_CHECKS_WALK_PROBE="<territory>:<x>:<y>:<z>[:<from territory>]"): enter the territory at its arrival pop and walk to the point with the chain walker,
        // printing the flood size and the approach on failure. Combine with FFXIV_SERVER_CHECKS_SKIP_WALK=1.
        if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_WALK_PROBE") is { Length: > 0 } probeSpec)
            Record("story_walk_probe", () =>
            {
                var p = probeSpec.Split(':');
                var territory = int.Parse(p[0]); var goal = new Vector3(float.Parse(p[1]), float.Parse(p[2]), float.Parse(p[3]));
                // Optional fifth field: a town/field territory whose exit to `territory` supplies the arrival pop (as the chain walk arrives).
                if (p.Length > 4 && int.Parse(p[4]) is var from && MapOf(from).Exits.FirstOrDefault(e => e.DestinationTerritoryId == territory && e.DestinationPopId is not null) is { } via)
                    fields.EnterFromTown(Profile().Career, territory, via.DestinationPopId!.Value, tick, null);
                else fields.EnterAtArrival(Profile().Career, territory, tick, null);
                if (p.Length > 5) { var q = p[5].Split(','); fields.Teleport(characterId, new Vector3(float.Parse(q[0]), float.Parse(q[1]), float.Parse(q[2]))); }
                Step(5);
                var (_, start) = Where();
                Console.WriteLine($"PROBE start {start} goal {goal} distance {Planar(start, goal):F1}");
                if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_WALK_PROBE_DIAG") == "1")
                {
                    var mv = MapOf(territory).Collision.Mover;
                    for (var a = 0; a < 8; a++)
                    {
                        var dir = new Vector3(MathF.Cos(a * MathF.PI / 4), 0, MathF.Sin(a * MathF.PI / 4)) * 0.075f;
                        var r = mv.Move(start, dir);
                        Console.WriteLine($"PROBE mover dir {a} -> {r.Position - start} grounded {r.Grounded} blocked {r.Blocked}");
                    }
                    var cg = new PcbCombatGeometry(MapOf(territory).Collision, Vector3.Zero);
                    var onGround = MapOf(territory).Collision.World.TryGetGround(start.X, start.Z, start.Y + 0.05f, start.Y - 0.05f, mv.Settings.MinStandNormalY, out var gy, out _);
                    Console.WriteLine($"PROBE start onGround {onGround} y {gy} CanStandAt {mv.CanStandAt(start)} TryGround {cg.TryGround(new CombatPoint(start.X, start.Z, start.Y), out var gp)} -> {gp}");
                    for (var a = 0; a < 8; a++)
                    {
                        var m = cg.Move(new CombatPoint(start.X, start.Z, start.Y), MathF.Cos(a * MathF.PI / 4) * 0.075, MathF.Sin(a * MathF.PI / 4) * 0.075);
                        Console.WriteLine($"PROBE geom dir {a} moved {m.Moved} blocked {m.Blocked} dropped {m.Dropped} pos {m.Position}");
                    }
                    for (var a = 0; a < 8; a++)
                    {
                        var dir = new Vector2(MathF.Cos(a * MathF.PI / 4), MathF.Sin(a * MathF.PI / 4));
                        var origin = Where().Feet;
                        for (var t = 0; t < 20; t++) { Move(dir.X, dir.Y); Step(); }
                        Console.WriteLine($"PROBE session dir {a} 20 ticks moved {Where().Feet - origin}");
                    }
                    return;
                }
                if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_WALK_PROBE_FLOOD") == "1")
                {
                    // Reachability measurements (no walking): floods from the start and from the goal at several radii; bounding box, height range, nearest node to the other end.
                    var mv = MapOf(territory).Collision.Mover;
                    var world = MapOf(territory).Collision.World;
                    string Levels(float x, float z) { var list = new List<string>(); var top = 200f; while (world.TryGetGround(x, z, top, -50, mv.Settings.MinStandNormalY, out var gy, out _) && list.Count < 8) { list.Add(gy.ToString("F2")); top = gy - 0.05f; } return string.Join(" / ", list); }
                    Console.WriteLine($"PROBE standable levels at goal xz: {Levels(goal.X, goal.Z)}");
                    var bnpc = int.TryParse(Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_WALK_PROBE_BNPC"), out var bn298) ? bn298 : 0;
                    if (bnpc != 0)
                        foreach (var sp in fields.Territories[territory].Spawns.Where(sp => sp.BNpcNameId == bnpc).OrderBy(sp => Planar(sp.Home, start)).Take(12))
                            Console.WriteLine($"PROBE spawn {sp.Id} home {sp.Home} dist {Planar(sp.Home, start):F0} levels {Levels(sp.Home.X, sp.Home.Z)}");
                    foreach (var radius in new[] { 80f, 150f, 300f })
                    {
                        var g = PcbDerivedWalkGraph.Flood(mv, [start + new Vector3(0, 0.5f, 0)], out var sn, maxRadius: radius);
                        var xs = Enumerable.Range(0, g.NodeCount).Select(g.NodePosition).ToArray();
                        var nearest = xs.Select(q => (q, d: Planar(q, goal))).OrderBy(x => x.d).First();
                        var nearestSameLevel = xs.Where(q => MathF.Abs(q.Y - goal.Y) < 8).Select(q => (q, d: Planar(q, goal))).DefaultIfEmpty().OrderBy(x => x.d).First();
                        Console.WriteLine($"PROBE start-flood r={radius} nodes {g.NodeCount} truncated {g.Truncated} x {xs.Min(q => q.X):F0}..{xs.Max(q => q.X):F0} z {xs.Min(q => q.Z):F0}..{xs.Max(q => q.Z):F0} y {xs.Min(q => q.Y):F1}..{xs.Max(q => q.Y):F1}; nearest to goal {nearest.q} {nearest.d:F1} m; nearest within 8 m height {nearestSameLevel.q} {nearestSameLevel.d:F1} m");
                    }
                    var back = PcbDerivedWalkGraph.Flood(mv, [goal + new Vector3(0, 0.5f, 0)], out var bn, maxRadius: 150f);
                    var backNear = Enumerable.Range(0, back.NodeCount).Select(back.NodePosition).Select(q => (q, d: Planar(q, start))).OrderBy(x => x.d).First();
                    Console.WriteLine($"PROBE goal-flood r=150 nodes {back.NodeCount} start node {bn[0]}; nearest node to the start {backNear.q} {backNear.d:F1} m (height difference {MathF.Abs(backNear.q.Y - start.Y):F1})");
                    return;
                }
                try { Walk(goal, (float)StoryBook.ReachRange, null, "probe"); Console.WriteLine("PROBE arrived at " + Where().Feet); }
                catch (Exception error)
                {
                    Console.WriteLine("PROBE failed: " + error.Message);
                    var map = MapOf(territory);
                    var g = PcbDerivedWalkGraph.Flood(map.Collision.Mover, [start + new Vector3(0, 0.5f, 0)], out var sn, maxRadius: Planar(start, goal) * 1.2f + 60);
                    var near = Enumerable.Range(0, g.NodeCount).Select(n => (n, d: Planar(g.NodePosition(n), goal))).OrderBy(x => x.d).First();
                    Console.WriteLine($"PROBE flood {g.NodeCount} nodes truncated {g.Truncated}; node nearest goal {g.NodePosition(near.n)} at {near.d:F1} m planar");
                    throw;
                }
            });

        Record("story_fresh_uldah_thm_walks_the_chain_from_the_town_spawn_until_the_first_blocked_quest", () =>
        {
            if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_SKIP_WALK") == "1") { measurements["walk"] = "skipped (FFXIV_SERVER_CHECKS_SKIP_WALK=1)"; throw new SkippedCheck("FFXIV_SERVER_CHECKS_SKIP_WALK=1"); }
            presence.View(Profile().Career, tick);
            // Opt-in shortcut for working on a later quest (FFXIV_SERVER_CHECKS_WALK_SEED="66130,66106,..."): those completions are written through the save model (labelled "seeded" in
            // the evidence) and the character is raised to the level the chain would have reached; everything after that is walked for real.
            if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_WALK_SEED") is { Length: > 0 } seedList)
            {
                foreach (var seedId in seedList.Split(',').Select(int.Parse)) SeedCompleted(characterId, seedId);
                runs.GrantCareerExperience(new Operation("walk-seed-level", owner, characterId), "THM", 20000);
                measurements["walkSeeded"] = seedList;
            }
            var timeline = new JsonArray();
            var watch = Stopwatch.StartNew();
            // Wall-clock cap of the walk (default 90 min); FFXIV_SERVER_CHECKS_WALK_MINUTES raises it for a longer chain (the walk now reaches 140, a 540 m leg).
            var capMinutes = double.TryParse(Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_WALK_MINUTES"), out var cap) && cap > 0 ? cap : 90;
            string? stall = null; var battles = new JsonArray(); var kills = new JsonArray();
            for (var iteration = 0; iteration < 160; iteration++)
            {
                if (watch.Elapsed.TotalMinutes > capMinutes) { stall = $"check wall-clock cap ({capMinutes:0} min) reached; not a game blocker"; break; }
                var view = story.View(Profile());
                var guide = view.Guide;
                if (guide is null) break;
                var before = Profile().Career;
                var beforeKey = string.Join(",", before.MainScenario.CompletedQuestIds) + "|" + JsonSerializer.Serialize(before.Story.Active);
                try { GoTo(guide); }
                catch (Exception error) { stall = $"{guide.QuestId} {guide.Type} {guide.TargetName} in {guide.TerritoryId}: walk failed: {error.Message}"; break; }
                if (guide.Type == "accept")
                {
                    var (territory, feet) = Where();
                    story.Command(new Operation("accept-" + guide.QuestId, owner, characterId), "story-accept",
                        JsonSerializer.SerializeToElement(new { questId = guide.QuestId }), out _);
                }
                if (guide.Type == "battle")
                {
                    // Arrival-mode client: the no-chore launch command at the launch NPC; a lost attempt is retried (no penalty).
                    for (var attempt = 0; attempt < 4 && story.View(Profile()).Active.Any(a => a.Objectives.Any(o => o.Type == "battle" && o.QuestId == guide.QuestId)); attempt++)
                    {
                        try { story.Command(new Operation($"battle-{guide.QuestId}-{attempt}-{tick}", owner, characterId), "quest-battle-start", JsonSerializer.SerializeToElement(new { questId = guide.QuestId }), out _); }
                        catch (RuleException error) { battles.Add(new JsonObject { ["quest"] = guide.QuestId, ["refused"] = error.Code + " " + error.Message }); break; }
                        var began = tick;
                        // The walk's ticks outrun the wall clock: give the duty's background walk-graph builds the time real play would.
                        var routes = fields.WaitQuestBattleRoutes(characterId, TimeSpan.FromSeconds(90));
                        for (var i = 0; i < 60 * 600 && fields.InQuestBattle(characterId); i++) Step();
                        Step(30);
                        battles.Add(new JsonObject { ["quest"] = guide.QuestId, ["attempt"] = attempt, ["seconds"] = Math.Round((tick - began) / 60.0, 1),
                            ["routeWaitMs"] = Math.Round(routes.Ms), ["routesMissing"] = routes.Missing.Count,
                            ["outcome"] = story.BattleLog.LastOrDefault(l => l.Contains(" " + characterId + " " + guide.QuestId, StringComparison.Ordinal)) });
                        if (story.View(Profile()).Active.Any(a => a.Objectives.Any(o => o.Type == "battle" && o.QuestId == guide.QuestId)))
                            try { GoTo(guide); } catch (Exception) { break; }
                    }
                }
                if (guide.Type == "defeat")
                {
                    // Kill steps: walk to the nearest live target of the step's BNpcName (quest-layer spawn or ambient) and target it.
                    for (var k = 0; k < guide.Count * 4 + 4; k++)
                    {
                        var open = story.View(Profile()).Active.SelectMany(a => a.Objectives).FirstOrDefault(o => o.QuestId == guide.QuestId && o.TodoIndex == guide.TodoIndex);
                        if (open is null || !fields.Present(characterId)) break;
                        var (t, feet) = Where();
                        var quest = fields.QuestMonsters(characterId).Where(m => m.State == "Idle" && m.BNpcNameId == guide.BNpcNameId).Select(m => (m.Id, fields.MonsterPosition(characterId, m.Id)!.Value));
                        var ambient = fields.Territories[t].Spawns.Where(s => s.BNpcNameId == guide.BNpcNameId && fields.MonsterState_(characterId, s.Id) == "Idle")
                            .Select(s => (s.Id, fields.MonsterPosition(characterId, s.Id) ?? s.Home));
                        var targets = quest.Concat(ambient).OrderBy(x => Planar(x.Item2, feet)).ToArray();
                        if (targets.Length == 0) { Step(60 * 10); continue; }
                        var (mid, at) = targets[0];
                        try { Walk(at, 12, null, $"{guide.QuestId} hunt {mid}"); } catch (Exception) { Step(60); continue; }
                        try
                        {
                            fields.Command(Profile().Career, new Operation($"hunt-{mid}-{tick}", owner, characterId), "territory-target",
                                JsonSerializer.SerializeToElement(new { targetId = mid }), tick, out _);
                        }
                        catch (Exception) { }
                        for (var i = 0; i < 60 * 90 && fields.InCombat(characterId); i++) Step();
                        Step(60 * 3);
                        kills.Add(new JsonObject { ["quest"] = guide.QuestId, ["monster"] = mid, ["state"] = fields.MonsterState_(characterId, mid) });
                    }
                }
                Step(12);
                var after = Profile().Career;
                var afterKey = string.Join(",", after.MainScenario.CompletedQuestIds) + "|" + JsonSerializer.Serialize(after.Story.Active);
                timeline.Add(new JsonObject { ["quest"] = guide.QuestId, ["type"] = guide.Type, ["target"] = guide.TargetName,
                    ["territory"] = guide.TerritoryId, ["todo"] = guide.TodoKey, ["completed"] = after.MainScenario.CompletedQuestIds.Count });
                if (afterKey == beforeKey) { stall = $"{guide.QuestId} {guide.Type} {guide.TargetName} in {guide.TerritoryId}: reaching the objective changed nothing"; break; }
            }
            var career = Profile().Career;
            var final = story.View(Profile());
            var route = book.Routes["uldah"].Where(q => book.VariantAllowed(career, book.Quests[q])).ToArray();
            var inOrder = route.TakeWhile(career.MainScenario.CompletedQuestIds.Contains).Count();
            measurements["walk"] = new JsonObject { ["completedInChainOrder"] = inOrder, ["nextAfterCompleted"] = route.Skip(inOrder).Select(q => $"{q} {book.Quests[q].Name}").FirstOrDefault(),
                ["stall"] = stall, ["battles"] = battles, ["kills"] = kills, ["timeline"] = timeline, ["walks"] = walkLog, ["walkTicks"] = totalTicks,
                ["walkMinutes"] = Math.Round(totalTicks / 3600.0, 1), ["snags"] = snags, ["wallMs"] = Math.Round(watch.Elapsed.TotalMilliseconds),
                ["completed"] = new JsonArray(career.MainScenario.CompletedQuestIds.Select(id => (JsonNode)id).ToArray()),
                ["blocked"] = final.Blocked is null ? null : new JsonObject { ["id"] = final.Blocked.Id, ["name"] = final.Blocked.Name, ["reason"] = final.Blocked.Reason },
                ["gil"] = career.Gil, ["level"] = career.Progress[catalog.ProgressionTrack("THM")].Level,
                ["inventory"] = JsonSerializer.SerializeToNode(career.Inventory),
                ["turnIns"] = JsonSerializer.SerializeToNode(career.Story.TurnIns, json), ["recent"] = career.Story.Recent.Count, ["transitions"] = transitions };
            foreach (var id in new[] { 66130, 66106, 66131, 66207 })
                Require(career.MainScenario.CompletedQuestIds.Contains(id), $"Quest {id} was not completed.");
            Require(!career.MainScenario.CompletedQuestIds.Contains(66104) && !career.MainScenario.CompletedQuestIds.Contains(66105),
                "A start-class variant of another class was played.");
            Require(career.MainScenario.CompletedQuestIds.Contains(66086), "66086 (adapted quest battle 37) was not completed on the walk: " + stall);
            Require(career.Gil >= 103 + 107 + 127 && career.RewardedQuestIds.IsSupersetOf([66130, 66106, 66131, 66207]), $"Gil {career.Gil} or reward receipts wrong.");
            Require(career.Inventory.GetValueOrDefault("item.4551") >= 5, "66207's 治療劑 x5 was not granted.");
            Require(career.Progress[catalog.ProgressionTrack("THM")].Level >= 4, "Turn-in experience did not reach the next quest's level 4.");
            Require(career.UnlockFlags.Contains("aetheryte.9") && career.UnlockFlags.Contains("msq.66207"), "Attunement or completion flags missing.");
            // Recent is bounded (16): the walk now goes past the first quests, so every turn-in still listed must carry its quest's cutscene references.
            Require(career.Story.Recent.Any(e => e.Kind == "turn-in") && career.Story.Recent.Where(e => e.Kind == "turn-in")
                .All(e => e.Cutscenes.Count == book.Quests[e.QuestId].Cutscenes.Count), "A turn-in event lacks its cutscene references.");
            // Scene numbers (data/story/msq/scene-map.json): every accept and turn-in event in state names its client scene(s).
            var scenes = final.Recent.Where(e => e.Kind is "accept" or "turn-in").ToArray();
            Require(scenes.Length > 0 && scenes.Where(e => book.SceneMaps.TryGetValue(e.QuestId, out var m) && (e.Kind == "accept" ? m.Accept : m.TurnIn) is not null)
                .All(e => e.Scene is { Scenes.Count: > 0 }), "A mapped accept/turn-in event has no scene number in state.");
            Require(final.Recent.Where(e => e.QuestId == 66131 && e.Kind == "turn-in").All(e => e.Scene!.Scenes.SequenceEqual([1])), "66131 turn-in is not scene 1.");
            Require(career.Story.Recent.All(e => e.Scene is null), "Scene references leaked into the saved events.");
            measurements["sceneEvents"] = JsonSerializer.SerializeToNode(final.Recent.Select(e => new { e.Kind, e.QuestId, e.TodoIndex, scene = e.Scene }), json);
        });

        Record("story_dialogue_and_state_contract_expose_local_text_keys", () =>
        {
            var dialogue = JsonSerializer.SerializeToNode(book.Dialogue(66106), json)!; // camelCase, as the host serializes
            Require(dialogue["dialogue"]!.AsArray().Count > 0 && dialogue["todo"]!.AsArray()[0]!["key"]!.GetValue<string>() == "TODO_00",
                "Dialogue rows or ToDo keys missing.");
            var view = book.View(new Career { OriginTownId = "uldah", StartingJobId = "THM", SelectedJobId = "THM" }, 1, 130, 0, 0, 0);
            Require(view.Available.Single().Id == 66130 && view.Guide?.Type == "accept" && view.Guide.TerritoryId == 130 && view.Guide.TargetName == "維蒙德",
                "A new character is not guided to 維蒙德 in 130.");
            // Client scene numbers: 66130 accept = QuestOffer scene 0 then QuestAccepted scene 2, turn-in = QuestReward scene 5.
            var offered = view.Available.Single();
            Require(offered.Scenes is { Accept.Scenes: [0, 2], TurnIn.Scenes: [5], Complete: true, Script: "data/story/scenes/66130.json" } &&
                view.Guide!.Scene?.Scenes is [0, 2], "66130 scene numbers missing from state.");
            // An active step objective carries its inferred step scene (66104/66106 aetheryte step = scene 2, inferred-order).
            var probe = new Career { OriginTownId = "uldah", StartingJobId = "GLA", SelectedJobId = "GLA" };
            probe.MainScenario.CompletedQuestIds.Add(66130);
            probe.Story.Active[66104] = new StoryQuestState();
            var active = book.View(probe, 1, 130, 0, 0, 0).Active.Single(a => a.Id == 66104);
            Require(active.Objectives.Any(o => o.TargetKind == "Aetheryte" && o.Scene is { Scenes: [2], Basis: "inferred-order" }) &&
                active.Scenes is { TurnIn.Scenes: [8], Basis: "inferred-order" }, "66104 step/turn-in scenes missing: " + JsonSerializer.Serialize(active.Objectives.Select(o => o.Scene)));
            var map = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/story/msq/scene-map.json")))!["summary"]!;
            measurements["sceneMap"] = map.DeepClone();
        });

        // ---------------------------------------------------------------- seeded kill step (65865, Western Thanalan)
        Record("story_seeded_kill_step_counts_normal_field_kills_of_the_bound_bnpcname", () =>
        {
            var quest = book.Quests[65865];
            Require(quest.Blocked is null, "65865 is blocked: " + quest.Blocked);
            var step = quest.Steps.Single(s => s.Type == "defeat");
            Require(step.BNpcNameId == 298 && step.Count == 4, $"Kill step bound to {step.BNpcNameId} x{step.Count}.");
            // Seeded (labelled): a second character whose save already holds 65865 accepted; nothing else is faked.
            var seeded = runs.CreateCharacter(new Operation("create-seeded", owner, "story-seeded"), "THM", "討伐測試").Career.CharacterId;
            runs.GrantEquipment(new Operation("seed-eq", owner, seeded), "starter.thm.staff");
            runs.Equip(new Operation("seed-equip", owner, seeded), encounters.Equipment["starter.thm.staff"]);
            runs.GrantCareerExperience(new Operation("seed-level", owner, seeded), "THM", 4500);
            var seededCareer = runs.GetCharacter(owner, seeded).Career;
            fields.EnterAtArrival(seededCareer, 140, tick, null);
            // The kill listener path is the real one; the accept is seeded through the public runtime at the issuer.
            var issuer = quest.Issuer.Where!;
            fields.Teleport(seeded, FieldTerritory.Stand(territories.FieldMaps[140].Collision, new Vector3((float)issuer.X, (float)issuer.Y + 1, (float)issuer.Z))!.Value);
            foreach (var done in new[] { 66130, 66106, 66131, 66207, 66086, 65839, 69388, 65843, 65856, 66159, 65864, 66039 })
                SeedCompleted(seeded, done);
            story.Command(new Operation("seed-accept", owner, seeded), "story-accept", JsonSerializer.SerializeToElement(new { questId = 65865 }), out _);
            Require(runs.GetCharacter(owner, seeded).Career.Story.Active.ContainsKey(65865), "65865 not accepted at its issuer.");
            var world = fields.WorldOf(seeded);
            var killed = 0;
            for (var attempt = 0; attempt < 12 && killed < 4; attempt++)
            {
                var view = fields.View(runs.GetCharacter(owner, seeded).Career, tick)!;
                var feet = new Vector3((float)view.Self.X, (float)view.Self.Y, (float)view.Self.Z);
                var target = fields.Territories[140].Spawns.Where(s => s.BNpcNameId == 298 && fields.MonsterState_(seeded, s.Id) == "Idle")
                    .OrderBy(s => Planar(s.Home, feet)).FirstOrDefault();
                if (target is null) { for (var i = 0; i < 60 * 10; i++) Tick(); continue; }
                var stand = FieldTerritory.Stand(territories.FieldMaps[140].Collision, target.Home + new Vector3(3, 1, 0));
                if (stand is null) continue;
                fields.Teleport(seeded, stand.Value);
                for (var i = 0; i < 30; i++) Tick();
                try
                {
                    fields.Command(runs.GetCharacter(owner, seeded).Career, new Operation("target-" + tick, owner, seeded), "territory-target",
                        JsonSerializer.SerializeToElement(new { targetId = target.Id }), tick, out _);
                }
                catch (ArgumentException error)
                {
                    var t = target.Template; var at = fields.MonsterPosition(seeded, target.Id) ?? target.Home;
                    throw new Exception($"{error.Message} {target.Id}: hp {t.MaxHealth} xp {t.ExperienceReward} variant {t.NativeMaterialVariant} scale {t.ModelScale} " +
                        $"pursuit {t.PursuitSpeed} reach {t.MeleeReach} at {at} standable {territories.FieldMaps[140].Collision.Mover.CanStandAt(at)} " +
                        $"home standable {territories.FieldMaps[140].Collision.Mover.CanStandAt(target.Home)} in world {world.EnemyIds.Contains(target.Id)}", error);
                }
                for (var i = 0; i < 60 * 90 && fields.InCombat(seeded); i++) Tick();
                if (fields.MonsterState_(seeded, target.Id) == "Dead") killed++;
                for (var i = 0; i < 60 * 3; i++) Tick();
            }
            var progress = runs.GetCharacter(owner, seeded).Career.Story;
            var counted = progress.Active.TryGetValue(65865, out var st) ? st.Kills.GetValueOrDefault(step.TodoIndex) : -1;
            measurements["seededKill"] = new JsonObject { ["quest"] = 65865, ["bnpcName"] = 298, ["killed"] = killed, ["counted"] = counted,
                ["listenerKills"] = story.KillsCounted, ["listenerErrors"] = story.KillErrors, ["seeded"] = "prerequisite completions written directly; accept, kills and counting via the runtime" };
            Require(killed >= 4 && counted == 4, $"Killed {killed} 光蚊群, counted {counted}.");
            var objective = story.View(runs.GetCharacter(owner, seeded)).Active.Single(a => a.Id == 65865).Objectives.Single();
            Require(objective.Type == "talk" && objective.TargetName == "弗弗魯帕", "After the kills the report to 弗弗魯帕 is not the objective.");
            Require(book.Quests[65865].Steps.Single(s => s.Type == "defeat").Basis.Contains("presumed binding", StringComparison.Ordinal) && objective.Source is { Length: > 0 },
                "The 65865 kill binding is not labelled presumed, or objectives carry no source label in state.");
            fields.Leave(seeded, "check-end", tick);

            void Tick() { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); }
        });

        // ---------------------------------------------------------------- npc-interact + scene-result (interaction mode)
        Record("story_npc_interact_and_scene_result_advance_the_chain_with_decline_replay_goto_and_pop", () =>
        {
            var talker = runs.CreateCharacter(new Operation("create-talker", owner, "story-talker"), "THM", "對話測試").Career.CharacterId;
            runs.GrantEquipment(new Operation("talker-eq", owner, talker), "starter.thm.staff");
            runs.Equip(new Operation("talker-equip", owner, talker), encounters.Equipment["starter.thm.staff"]);
            var saved = characterId; characterId = talker;
            try
            {
                presence.View(Profile().Career, tick);
                var n = 0;
                object Send(string kind, object args) { story.Command(new Operation($"{kind}-{++n}", owner, talker), kind, JsonSerializer.SerializeToElement(args), out var r); return r!; }
                JsonNode Node(object o) => JsonSerializer.SerializeToNode(o, json)!;
                long InstanceOf(StoryObjectiveView o) => territories.Npcs.Placements[o.TerritoryId].Where(p => p.BaseId == o.TargetId)
                    .OrderBy(p => Planar(p.Position, new Vector3((float)o.X, (float)o.Y, (float)o.Z))).First().InstanceId;
                var log = new JsonArray();
                // go-to: the journal convenience names the guide's target and never completes anything.
                var go = Node(Send("story-goto", new { }));
                var guide0 = story.View(Profile()).Guide!;
                Require(go["questId"]!.GetValue<int>() == guide0.QuestId && go["territoryId"]!.GetValue<int>() == 130 && go["instanceId"] is not null &&
                    go["route"]!["kind"]!.GetValue<string>() is "here" or "aethernet", "story-goto did not name the guide target: " + go.ToJsonString());
                Require(Profile().Career.Story.Active.Count == 0, "story-goto changed quest state.");
                // Pop conditions are attached to the nearby placements.
                var npcs = story.Pop(Profile().Career, presence.View(Profile().Career, tick)!.Npcs)!;
                Require(npcs.Count > 0 && npcs.All(x => x.Pop is { Length: > 0 }), "Nearby NPCs carry no pop state.");
                GoTo(guide0);
                // Decline first: QuestOffer false leaves the quest available.
                var open = Node(Send("npc-interact", new { instanceId = InstanceOf(guide0) }))["interaction"]!;
                Require(open["kind"]!.GetValue<string>() == "quest-accept" && open["questId"]!.GetValue<int>() == 66130 &&
                    open["expects"]!.AsArray().Any(e => e!["method"]!.GetValue<string>() == "QuestOffer"), "66130 offer interaction wrong: " + open.ToJsonString());
                var offer = open["expects"]!.AsArray().First(e => e!["method"]!.GetValue<string>() == "QuestOffer")!;
                var declined = Node(Send("scene-result", new { token = open["token"]!.GetValue<string>(), skipped = false,
                    results = new[] { new { scene = offer["scene"]!.GetValue<int>(), callId = offer["callId"]!.GetValue<int>(), value = false } } }));
                Require(declined["applied"]![0]!["kind"]!.GetValue<string>() == "declined" && !Profile().Career.Story.Active.ContainsKey(66130), "Declining accepted the quest.");
                var replay = Node(Send("scene-result", new { token = open["token"]!.GetValue<string>(), skipped = true }));
                Require(replay["replayed"]!.GetValue<bool>() && replay["applied"]![0]!["kind"]!.GetValue<string>() == "declined", "A repeated token did not replay.");
                // Then play the chain by talking: every NPC part waits for the interaction (arrival no longer completes it).
                var waited = 0;
                for (var iteration = 0; iteration < 40; iteration++)
                {
                    var view = story.View(Profile());
                    var guide = view.Guide;
                    if (guide is null) break;
                    GoTo(guide);
                    Step(12);
                    var npc = guide.TargetKind == "ENpcResident";
                    // The duty itself is covered by the quest-battle check; this one ends at its launch.
                    if (guide.Type == "battle") { log.Add(new JsonObject { ["quest"] = guide.QuestId, ["type"] = "battle", ["by"] = "stopped: quest-battle check covers the duty" }); break; }
                    if (npc && guide.Type != "accept")
                    {
                        var still = story.View(Profile()).Active.SelectMany(a => a.Objectives).Any(o => o.QuestId == guide.QuestId && o.TodoIndex == guide.TodoIndex && o.TargetId == guide.TargetId);
                        Require(still, $"{guide.QuestId} ToDo {guide.TodoIndex} completed on arrival in interaction mode.");
                        waited++;
                    }
                    if (!npc) { log.Add(new JsonObject { ["quest"] = guide.QuestId, ["type"] = guide.Type, ["by"] = "arrival" }); continue; }
                    var interaction = Node(Send("npc-interact", new { instanceId = InstanceOf(guide) }))["interaction"]!;
                    var answers = interaction["expects"]!.AsArray().Select(e => new { scene = e!["scene"]!.GetValue<int>(), callId = e["callId"]!.GetValue<int>(),
                        value = (object)(e["method"]!.GetValue<string>() is "QuestOffer" or "QuestReward" or "YesNo") }).ToArray();
                    var result = Node(Send("scene-result", new { token = interaction["token"]!.GetValue<string>(), skipped = false, results = answers }));
                    log.Add(new JsonObject { ["quest"] = guide.QuestId, ["type"] = guide.Type, ["kind"] = interaction["kind"]!.DeepClone(),
                        ["scenes"] = interaction["scenes"]!.DeepClone(), ["applied"] = result["applied"]!.DeepClone() });
                    Require(result["applied"]!.AsArray().Any(a => a!["kind"]!.GetValue<string>() is "accept" or "step" or "turn-in"),
                        $"Talking for {guide.QuestId} {guide.Type} applied nothing: " + result.ToJsonString());
                    Require(Profile().Career.Story.Pending is null, "The interaction stayed open after scene-result.");
                }
                var career = Profile().Career;
                measurements["interaction"] = new JsonObject { ["log"] = log, ["npcPartsHeldOnArrival"] = waited,
                    ["completed"] = new JsonArray(career.MainScenario.CompletedQuestIds.Select(id => (JsonNode)id).ToArray()),
                    ["popSample"] = Node(npcs.Take(6).Select(x => new { x.Id, x.Name, x.LayerClass, x.Visible, x.Pop })) };
                foreach (var id in new[] { 66130, 66106, 66131, 66207 })
                    Require(career.MainScenario.CompletedQuestIds.Contains(id), $"Quest {id} was not completed by talking.");
                Require(career.Story.Interactive && waited > 0, "Interaction mode was not set or never held a part.");
            }
            finally { characterId = saved; }
        });

        // ---------------------------------------------------------------- quest-layer spawns (quest-spawn-v1)
        Record("story_quest_layer_enemies_spawn_on_their_step_and_their_kills_count", () =>
        {
            var rows = new JsonArray();
            foreach (var id in new[] { 65843, 66039, 69389, 66882, 66888 })
            {
                var q = book.Quests[id];
                var spawnStep = q.Steps.FirstOrDefault(s => s.Spawns is { Count: > 0 });
                rows.Add(new JsonObject { ["quest"] = id, ["blocked"] = q.Blocked, ["count"] = spawnStep?.Count,
                    ["spawns"] = JsonSerializer.SerializeToNode(spawnStep?.Spawns?.Select(s => new { s.LayoutInstanceId, s.BNpcNameId, s.Name, s.Level, s.TerritoryId, s.Label }), json) });
            }
            measurements["questSpawns"] = rows;
            var quest = book.Quests[65843];
            Require(quest.Blocked is null, "65843 still blocked: " + quest.Blocked);
            var step = quest.Steps.Single(s => s.Spawns is { Count: > 0 });
            Require(step.Spawns!.All(s => s.BNpcNameId == 575 && s.TerritoryId == 141) && step.Count == 3, "65843 spawns are not 3 x 575 in 141.");
            // Seeded (labelled): prerequisites written directly; accept, spawn, kills and counting through the runtime.
            var seeded = runs.CreateCharacter(new Operation("create-spawner", owner, "story-spawner"), "THM", "圖層測試").Career.CharacterId;
            runs.GrantEquipment(new Operation("spawner-eq", owner, seeded), "starter.thm.staff");
            runs.Equip(new Operation("spawner-equip", owner, seeded), encounters.Equipment["starter.thm.staff"]);
            runs.GrantCareerExperience(new Operation("spawner-level", owner, seeded), "THM", 4500);
            foreach (var done in new[] { 66130, 66106, 66131, 66207, 66086, 65839, 69388 }) SeedCompleted(seeded, done);
            fields.EnterAtArrival(runs.GetCharacter(owner, seeded).Career, 141, tick, null);
            var issuer = quest.Issuer.Where!;
            fields.Teleport(seeded, FieldTerritory.Stand(territories.FieldMaps[141].Collision, new Vector3((float)issuer.X, (float)issuer.Y + 1, (float)issuer.Z))!.Value);
            HashSet<string>? placedIds = null;
            var died = new HashSet<string>(StringComparer.Ordinal);
            story.Command(new Operation("spawner-accept", owner, seeded), "story-accept", JsonSerializer.SerializeToElement(new { questId = 65843 }), out _);
            for (var i = 0; i < 70; i++) Tick();
            var placed = fields.QuestMonsters(seeded);
            Require(placed.Count == 3 && placed.All(m => m.BNpcNameId == 575), $"Quest monsters placed: {placed.Count} ({fields.QuestSpawnIssues.LastOrDefault()}).");
            // E27: deaths are sampled inside Tick, between the field tick (where the kill happens) and the story tick. The story
            // host's 1 Hz quest-spawn update (StoryQuestHost.Tick, tick % 60) removes the quest monsters once the step is done,
            // so sampling MonsterState_ after the fight missed the last kill whenever it landed on a 60th tick ("Killed 2, counted 3").
            placedIds = placed.Select(p => p.Id).ToHashSet(StringComparer.Ordinal);
            foreach (var (monsterId, _, _) in placed)
            {
                if (died.Contains(monsterId)) continue;   // already killed while it fought next to an earlier one
                var at = fields.MonsterPosition(seeded, monsterId)!.Value;
                fields.Teleport(seeded, FieldTerritory.Stand(territories.FieldMaps[141].Collision, at + new Vector3(3, 1, 0)) ?? at);
                for (var i = 0; i < 30; i++) Tick();
                if (fields.MonsterState_(seeded, monsterId) == "Idle")
                    fields.Command(runs.GetCharacter(owner, seeded).Career, new Operation("qtarget-" + tick, owner, seeded), "territory-target",
                        JsonSerializer.SerializeToElement(new { targetId = monsterId }), tick, out _);
                for (var i = 0; i < 60 * 90 && fields.InCombat(seeded); i++) Tick();
            }
            var killed = died.Count;
            for (var i = 0; i < 70; i++) Tick();
            var after = runs.GetCharacter(owner, seeded).Career.Story;
            var counted = after.Active.TryGetValue(65843, out var st) ? st.Kills.GetValueOrDefault(step.TodoIndex) : -1;
            measurements["questSpawnRun"] = new JsonObject { ["quest"] = 65843, ["killed"] = killed, ["counted"] = counted,
                ["remainingQuestMonsters"] = fields.QuestMonsters(seeded).Count, ["seeded"] = "prerequisite completions written directly" };
            Require(killed == 3 && counted == 3, $"Killed {killed} quest 銀礦爬蟲, counted {counted}.");
            Require(fields.QuestMonsters(seeded).Count == 0, "Quest monsters stayed after their step completed.");
            var objective = story.View(runs.GetCharacter(owner, seeded)).Active.Single(a => a.Id == 65843).Objectives.Single();
            Require(objective.TargetName == "瓦林", "After the kills the report to 瓦林 is not the objective.");
            fields.Leave(seeded, "check-end", tick);
            void Tick()
            {
                tick++; presence.Tick(tick); fields.Tick(tick);
                if (placedIds is not null)
                    foreach (var (questMonsterId, _, state) in fields.QuestMonsters(seeded))
                        if (state == "Dead" && placedIds.Contains(questMonsterId)) died.Add(questMonsterId);
                story.Tick(tick);
            }
        });

        // ---------------------------------------------------------------- adapted quest battles (qb-adapt-v1)
        Record("story_quest_battle_66086_adapted_duty_ko_returns_then_retry_wins_and_the_chain_continues", () =>
        {
            Require(book.Battles.Count >= 4 && book.Battles.ContainsKey(66086) && book.Battles.ContainsKey(65856) && book.Battles.ContainsKey(66196) && book.Battles.ContainsKey(66087),
                "quest-battle-adaptations.json not loaded (66086, 65856, 66196, 66087).");
            var quest = book.Quests[66086];
            Require(quest.Blocked is null && quest.Steps.Single(s => s.TodoIndex == 1) is { Type: "battle", Targets: [{ Id: 1003996 }] } battleStep &&
                battleStep.Adaptation!.Contains("改編", StringComparison.Ordinal), "66086 ToDo 1 is not an adapted battle step launched by 1003996: " + quest.Blocked);
            var b37 = book.Battles[66086];
            Require(b37.Waves.Count == 2 && b37.Waves[0].Members.Count == 2 && b37.Waves[1].Members.Count == 5 && b37.WinParams.SequenceEqual(["INIT_POP_BOSS"]) &&
                b37.Enemies.Single(e => e.Boss) is { BNpcNameId: 945, DisplayName: "布蘭伽", NameStatus: "presumed" } &&
                b37.Enemies.Where(e => !e.Boss).All(e => e.NameStatus == "unconfirmed-candidate") && b37.Ally is { DisplayName: "桑克瑞德" } &&
                b37.Talk.All(t => t.Trigger != "wave:3"), "QB37 adaptation shape wrong.");
            const string owner = "story-battle-owner"; // own owner: its companion roster is separate
            var id = runs.CreateCharacter(new Operation("create-battler", owner, "story-battler"), "THM", "戰鬥測試").Career.CharacterId;
            runs.GrantEquipment(new Operation("battler-eq", owner, id), "starter.thm.staff");
            runs.Equip(new Operation("battler-equip", owner, id), encounters.Equipment["starter.thm.staff"]);
            runs.GrantCareerExperience(new Operation("battler-level", owner, id), "THM", 1200);
            foreach (var done in new[] { 66130, 66106, 66131, 66207 }) runs.SeedStoryCompletion(new Operation("seed-" + done, owner, id), done);
            CharacterView P() => runs.GetCharacter(owner, id);
            var n = 0;
            object Send(string kind, object args) { story.Command(new Operation($"b-{kind}-{++n}", owner, id), kind, JsonSerializer.SerializeToElement(args), out var r); return r!; }
            JsonNode Node(object o) => JsonSerializer.SerializeToNode(o, json)!;
            fields.EnterAtArrival(P().Career, 141, tick, null);
            void Near(StoryPoint where) => fields.Teleport(id, FieldTerritory.Stand(territories.FieldMaps[141].Collision,
                new Vector3((float)where.X + 1.5f, (float)where.Y + 1, (float)where.Z))!.Value);
            Near(quest.Issuer.Where!);
            for (var i = 0; i < 10; i++) Tick();
            Send("story-accept", new { questId = 66086 });
            Require(P().Career.Story.Active.ContainsKey(66086), "66086 not accepted.");
            var girl = quest.Steps.Single(s => s.TodoIndex == 0).Targets.Single().Where!;
            long girlInstance = territories.Npcs.Placements[141].Where(p => p.BaseId == 1003996)
                .OrderBy(p => Planar(p.Position, new Vector3((float)girl.X, (float)girl.Y, (float)girl.Z))).First().InstanceId;
            Near(girl);
            for (var i = 0; i < 10; i++) Tick();
            var talks = new JsonArray();
            JsonNode Talk()
            {
                var interaction = Node(Send("npc-interact", new { instanceId = girlInstance }))["interaction"]!;
                var answers = interaction["expects"]!.AsArray().Select(e => new { scene = e!["scene"]!.GetValue<int>(), callId = e["callId"]!.GetValue<int>(), value = (object)true }).ToArray();
                var result = Node(Send("scene-result", new { token = interaction["token"]!.GetValue<string>(), skipped = false, results = answers }));
                talks.Add(new JsonObject { ["kind"] = interaction["kind"]!.DeepClone(), ["scenes"] = interaction["scenes"]!.DeepClone(),
                    ["expects"] = interaction["expects"]!.DeepClone(), ["applied"] = result["applied"]!.DeepClone(), ["battle"] = result["battle"]?.DeepClone() });
                return result;
            }
            var first = Talk();
            if (!fields.InQuestBattle(id)) first = Talk(); // the talk ToDo and the launch may be two conversations (scene map)
            Require(fields.InQuestBattle(id) && fields.TerritoryOf(id) == 270, "Saying yes did not start the duty in TerritoryType 270: " + talks.ToJsonString());
            Require(P().Career.TownLocation is { TerritoryId: 141 }, "The saved location is not the launch point in 141.");
            fields.WaitQuestBattleRoutes(id, TimeSpan.FromSeconds(90)); // ticks outrun the wall clock: let the walk-graph builds finish
            for (var i = 0; i < 20; i++) Tick();
            var view = fields.View(P().Career, tick)!;
            var qb = view.QuestBattle!;
            Require(qb.Wave == 1 && qb.Adapted && qb.Label.Contains("改編", StringComparison.Ordinal) && view.Companions.Count == 1 && view.Companions[0].Name == "桑克瑞德" &&
                view.Monsters.Count(m => m.State == "engaged") == 2 && qb.Talk.Any(t => t.Key == "THANCRED_BATTLETALK_SQ_01_01") && qb.TimeLimit is null,
                "Duty start wrong: " + JsonSerializer.Serialize(new { qb.Wave, companions = view.Companions.Select(c => c.Name), monsters = view.Monsters.Select(m => m.State), qb.Talk }));
            var allyJob = view.Companions[0].JobId;
            // KO: the attempt ends and the player is back at the launch point with the step still open (no penalty).
            fields.WorldOf(id).DownActorForCheck(id);
            for (var i = 0; i < 60 * (FieldWorlds.QuestBattleReturnSeconds + 1); i++) Tick();
            Require(!fields.InQuestBattle(id) && fields.TerritoryOf(id) == 141 && story.BattleLog.Any(l => l.Contains(" lost " + id, StringComparison.Ordinal)) &&
                !P().Career.Story.Active[66086].Done.Contains("t1") && P().Career.ActiveRunId is { } fieldRun && !fieldRun.Contains("quest-battle", StringComparison.Ordinal),
                "KO did not return to 141 with the step open: " + string.Join(" | ", story.BattleLog));
            // Restart mid-duty: the quest-battle run without a session is ended and the character resumes at the launch point.
            Talk();
            Require(fields.InQuestBattle(id), "Retry talk did not start the duty again.");
            fields.Suspend(id, tick);
            var dropped = fields.DropStaleQuestBattle(P());
            Require(dropped.Run is null && dropped.Career.TownLocation is { TerritoryId: 141 }, "A stale quest-battle run was not ended at the launch point.");
            fields.Resume(dropped, tick);
            Near(girl);
            for (var i = 0; i < 10; i++) Tick();
            // Retry and fight it out (auto-battle, the ally under companion rules); a lost attempt is retried.
            var attempts = new JsonArray(); var won = false;
            for (var attempt = 0; attempt < 4 && !won; attempt++)
            {
                Talk();
                Require(fields.InQuestBattle(id), "Retry did not start the duty.");
                fields.WaitQuestBattleRoutes(id, TimeSpan.FromSeconds(90));
                var began = tick; var maxWave = 0; FieldQuestBattleView? last = null;
                for (var i = 0; i < 60 * 600 && fields.InQuestBattle(id); i++)
                {
                    Tick();
                    if (i % 30 == 0 && fields.View(P().Career, tick)?.QuestBattle is { } v) { last = v; maxWave = Math.Max(maxWave, v.Wave); }
                }
                var outcome = story.BattleLog.LastOrDefault(l => l.Contains(" " + id + " 66086", StringComparison.Ordinal) && !l.Contains(" start ", StringComparison.Ordinal));
                won = outcome?.Contains(" won ", StringComparison.Ordinal) == true;
                attempts.Add(new JsonObject { ["ticks"] = tick - began, ["seconds"] = Math.Round((tick - began) / 60.0, 1), ["maxWave"] = maxWave, ["outcome"] = outcome,
                    ["talk"] = JsonSerializer.SerializeToNode(last?.Talk.Select(t => t.Key), json),
                    ["enemies"] = JsonSerializer.SerializeToNode(last?.Enemies.Select(e => $"{e.Param} {e.Name} {e.State}"), json) });
                if (!won) { Near(girl); for (var i = 0; i < 10; i++) Tick(); }
            }
            var career = P().Career;
            var objective = story.View(P()).Active.Single(a => a.Id == 66086).Objectives.Single();
            measurements["questBattle66086"] = new JsonObject { ["talks"] = talks, ["attempts"] = attempts, ["allyJob"] = allyJob,
                ["log"] = JsonSerializer.SerializeToNode(story.BattleLog.TakeLast(12)), ["issues"] = JsonSerializer.SerializeToNode(fields.QuestBattleIssues),
                ["engageFailures"] = JsonSerializer.SerializeToNode(fields.EngageFailures.TakeLast(4)), ["after"] = objective.TargetName,
                ["seeded"] = "prerequisite completions written directly; accept, talk, duty, KO, restart and win through the runtime; KO forced with DownActorForCheck" };
            Require(won, "The duty was not won in 4 attempts: " + attempts.ToJsonString());
            Require(career.Story.Active[66086].Done.Contains("t1") && objective.TargetName == "帕帕夏恩" && fields.TerritoryOf(id) == 141 &&
                career.TownLocation is { TerritoryId: 141 }, "After the win the report to 帕帕夏恩 in 141 is not the objective.");
            fields.Leave(id, "check-end", tick);
            void Tick() { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); }
        });

        Record("story_quest_battle_66087_is_an_adapted_area_launched_duty_with_four_waves_and_phased_allies", () =>
        {
            var quest = book.Quests[66087];
            var b = book.Battles[66087];
            var step = quest.Steps.Single(s => s.TodoIndex == 2);
            Require(quest.Blocked is null && step is { Type: "battle", Targets: [{ Kind: "area" }] } && step.Targets[0].Where!.TerritoryId == 141 &&
                step.Adaptation!.Contains("改編", StringComparison.Ordinal), "66087 ToDo 2 is not an adapted battle step launched at its area marker: " + quest.Blocked);
            Require(b.LaunchKind == "area" && b.TerritoryTypeId == 271 && b.Waves.Select(w => w.Members.Count).SequenceEqual([6, 6, 2, 2]) &&
                b.WinParams.SequenceEqual(["INIT_POP_2ND_01", "INIT_POP_2ND_02"]) && b.Enemies.Count == 16 &&
                b.Enemies.Single(e => e.Boss) is { BNpcNameId: 717, DisplayName: "加里巴爾德", NameStatus: "presumed", Wave: 3 } &&
                b.Enemies.Count(e => e.NameStatus == "unnamed-row-750" && e.BNpcNameId == 750 && e.DisplayName == "？？？？") == 15 &&
                b.Allies.Count == 5 && b.Allies.Count(a => a.Wave == 1) == 4 && b.Allies.Single(a => a.Wave == 4) is { DisplayName: "桑克瑞德", NameStatus: "presumed-identity" },
                "QB38 adaptation shape wrong: " + string.Join(",", b.Waves.Select(w => w.Members.Count)) + " allies " + b.Allies.Count);
            // Launch at the area marker (seeded: ToDo 0 and 1 done, as the walk cannot reach 210 yet): refused away from it, started within reach,
            // the duty runs on 141's pack under 271 with the four first-phase allies, a KO returns to the area, a win completes ToDo 2.
            const string owner = "story-qb38-owner";
            var id = runs.CreateCharacter(new Operation("create-qb38", owner, "story-qb38"), "THM", "至寶").Career.CharacterId;
            runs.GrantEquipment(new Operation("qb38-eq", owner, id), "starter.thm.staff");
            runs.Equip(new Operation("qb38-equip", owner, id), encounters.Equipment["starter.thm.staff"]);
            runs.GrantCareerExperience(new Operation("qb38-level", owner, id), "THM", 50L * 14 * 13);
            foreach (var done in new[] { 66130, 66106, 66131, 66207, 66086, 65839, 69388, 65843, 65856, 66159, 65864, 66039, 65865, 65866, 69389, 65868, 65869, 65870, 65872, 66164 })
                runs.SeedStoryCompletion(new Operation("seed-qb38-" + done, owner, id), done);
            runs.SeedStoryActive(new Operation("seed-qb38-active", owner, id), 66087, ["t0", "t0:1004002", "t1", "t1:2001427"]);
            CharacterView P() => runs.GetCharacter(owner, id);
            var n = 0;
            void Tick() { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); }
            void Send(string kind, object args) { story.Command(new Operation($"qb38-{kind}-{++n}", owner, id), kind, JsonSerializer.SerializeToElement(args), out _); }
            var area = step.Targets[0].Where!;
            fields.EnterAtArrival(P().Career, 141, tick, null);
            // Away from the marker (several spots, since ambient monsters near one of them may refuse first with in-combat): the launch is refused as not-here.
            var codes = new List<string>(); var refused = false;
            foreach (var (dx, dz) in new[] { (-40f, 0f), (0f, 40f), (0f, -40f), (40f, 0f), (-25f, 25f) })
            {
                var spot = FieldTerritory.Stand(territories.FieldMaps[141].Collision, new Vector3((float)area.X + dx, (float)area.Y + 1, (float)area.Z + dz));
                if (spot is null) { codes.Add("no-floor"); continue; }
                fields.Teleport(id, spot.Value);
                for (var i = 0; i < 10; i++) Tick();
                try { Send("quest-battle-start", new { questId = 66087 }); codes.Add("started"); }
                catch (RuleException error) { codes.Add(error.Code); if (error.Code == "quest-battle-not-here") { refused = true; break; } }
                if (fields.InQuestBattle(id)) break;
            }
            Require(refused && !fields.InQuestBattle(id), "The launch was not refused as quest-battle-not-here away from its area marker: " + string.Join(",", codes));
            fields.Teleport(id, FieldTerritory.Stand(territories.FieldMaps[141].Collision, new Vector3((float)area.X + 1.5f, (float)area.Y + 1, (float)area.Z))!.Value);
            for (var i = 0; i < 10; i++) Tick();
            Send("quest-battle-start", new { questId = 66087 });
            Require(fields.InQuestBattle(id) && fields.TerritoryOf(id) == 271 && P().Career.TownLocation is { TerritoryId: 141 }, "The duty did not start in 271 with the launch point saved in 141.");
            fields.WaitQuestBattleRoutes(id, TimeSpan.FromSeconds(90));
            for (var i = 0; i < 20; i++) Tick();
            var view = fields.View(P().Career, tick)!;
            Require(view.QuestBattle is { Wave: 1, Adapted: true } qv && qv.Label.Contains("改編", StringComparison.Ordinal) && view.Companions.Count == 4 &&
                view.Monsters.Count(m => m.State == "engaged") == 6, "QB38 start wrong: companions " + view.Companions.Count);
            var played = new JsonArray();
            for (var attempt = 0; attempt < 4 && !P().Career.Story.Active[66087].Done.Contains("t2"); attempt++)
            {
                if (!fields.InQuestBattle(id))
                {
                    fields.Teleport(id, FieldTerritory.Stand(territories.FieldMaps[141].Collision, new Vector3((float)area.X + 1.5f, (float)area.Y + 1, (float)area.Z))!.Value);
                    for (var i = 0; i < 10; i++) Tick();
                    Send("quest-battle-start", new { questId = 66087 });
                    fields.WaitQuestBattleRoutes(id, TimeSpan.FromSeconds(90));
                }
                var began = tick;
                for (var i = 0; i < 60 * 600 && fields.InQuestBattle(id); i++) Tick();
                for (var i = 0; i < 5; i++) Tick();
                played.Add(new JsonObject { ["attempt"] = attempt, ["seconds"] = Math.Round((tick - began) / 60.0, 1), ["outcome"] = story.BattleLog.LastOrDefault(l => l.Contains(" " + id + " 66087", StringComparison.Ordinal) && !l.Contains(" start ", StringComparison.Ordinal)) });
            }
            measurements["questBattle66087"] = new JsonObject { ["seeded"] = "ToDo 0 and 1 written as done; launch, duty and win through the runtime", ["attempts"] = played,
                ["log"] = JsonSerializer.SerializeToNode(story.BattleLog.TakeLast(6)) };
            var objective = story.View(P()).Active.Single(a => a.Id == 66087).Objectives.Single();
            Require(P().Career.Story.Active[66087].Done.Contains("t2") && objective.TargetName == "帕帕夏恩" && P().Career.TownLocation is { TerritoryId: 141 },
                "After the win the report to 帕帕夏恩 is not the objective: " + played.ToJsonString());
            fields.Leave(id, "check-end", tick);
        });

        Record("story_adapted_quest_battles_start_on_their_baked_packs_with_their_own_placements_and_fight_to_a_result", () =>
        {
            var rows = new JsonArray();
            // Every adapted battle except 66086 (its own check above): once as a Lv1 THM (the earlier check) and once at the quest's level
            // with the starter staff (winnability measurement; the party NPCs of the duty fight beside the player).
            foreach (var (questId, leveled) in book.Battles.Keys.Where(q => q != 66086).OrderBy(q => book.Battles[q].QuestBattleId).SelectMany(q => new[] { (q, false), (q, true) }))
            {
                var def = book.Battles[questId];
                var tag = questId + (leveled ? "-lv" : "");
                var owner = "story-qb-owner-" + tag;
                var id = runs.CreateCharacter(new Operation("create-qb-" + tag, owner, "story-qb-" + tag), "THM", "副本" + (questId % 100)).Career.CharacterId;
                if (leveled) runs.GrantCareerExperience(new Operation("qb-xp-" + tag, owner, id), "THM", 50L * def.Level * (def.Level - 1));
                runs.GrantEquipment(new Operation("qb-eq-" + tag, owner, id), "starter.thm.staff");
                runs.Equip(new Operation("qb-equip-" + tag, owner, id), encounters.Equipment["starter.thm.staff"]);
                var host = territories.AllMaps.First(m => m.BgName == def.HostBg);
                var launchPoint = book.Quests[questId].Steps.Single(s => s.TodoIndex == def.ResultTodoIndex).Targets.Single().Where!;
                Require(book.Quests[questId].Steps.Single(s => s.TodoIndex == def.ResultTodoIndex).Blocked is null,
                    $"{questId} battle step is blocked although its battle is adapted: {book.Quests[questId].Steps.Single(s => s.TodoIndex == def.ResultTodoIndex).Blocked}");
                var launch = new TownLocation(launchPoint.TerritoryId, launchPoint.X, launchPoint.Y, launchPoint.Z, 0);
                var issuesBefore = fields.QuestBattleIssues.Count; var failuresBefore = fields.EngageFailures.Count;
                fields.StartQuestBattle(runs.GetCharacter(owner, id).Career, def, def.ResultTodoIndex, host, launch, tick);
                // Ticks here outrun the wall clock: give the background walk-graph builds the time real play would (see WaitQuestBattleRoutes).
                var routes = fields.WaitQuestBattleRoutes(id, TimeSpan.FromSeconds(90));
                for (var i = 0; i < 30; i++) Tick();
                var view = fields.View(runs.GetCharacter(owner, id).Career, tick)!;
                rows.Add(new JsonObject { ["quest"] = questId, ["leveled"] = leveled, ["playerLevel"] = runs.PermanentLevel(runs.GetCharacter(owner, id).Career, "THM"), ["qb"] = def.QuestBattleId, ["host"] = host.TerritoryId, ["territory"] = view.TerritoryId,
                    ["engaged"] = view.Monsters.Count(m => m.State == "engaged"), ["companions"] = view.Companions.Count,
                    ["enemies"] = JsonSerializer.SerializeToNode(view.QuestBattle!.Enemies.Select(e => $"{e.Param} {e.BNpcNameId} {e.Name} [{e.NameStatus}] {e.State}"), json),
                    ["start"] = def.StartBasis, ["notUsed"] = def.NotUsed.Count, ["routeWaitMs"] = Math.Round(routes.Ms), ["routesMissing"] = routes.Missing.Count });
                Require(routes.Missing.Count == 0, $"QB{def.QuestBattleId}: walk graphs do not contain " + string.Join("; ", routes.Missing) + " after " + Math.Round(routes.Ms) + " ms");
                Require(view.TerritoryId == def.TerritoryTypeId && view.Monsters.Count(m => m.State == "engaged") == def.Waves[0].Members.Count &&
                    view.Companions.Count == (def.Allies.Count > 0 ? def.Allies.Count(a => a.Wave <= 1) : 3) && view.QuestBattle!.PartyRule.StartsWith(FieldWorlds.QuestBattleCompanionRule, StringComparison.Ordinal) && view.QuestBattle.CompanionsRecruited == (def.Allies.Count == 0) && (view.QuestBattle.CompanionsLeave is not null) == (def.Allies.Count == 0) && fields.QuestBattleIssues.Count == issuesBefore && fields.EngageFailures.Count == failuresBefore,
                    $"QB{def.QuestBattleId} did not start with its {def.Waves[0].Members.Count} placements engaged on {def.HostBg}: " + rows.ToJsonString() +
                    string.Join(" | ", fields.QuestBattleIssues.Skip(issuesBefore)) + string.Join(" | ", fields.EngageFailures.Skip(failuresBefore)));
                // The duty runs on its own (auto-battle, no ally) to a result: won or lost, never a stalemate (2026-12-05: QB18 had stalled
                // because its golem could not route around the rock lip before the walk graph existed). Probes: FFXIV_SERVER_CHECKS_QB_FIGHT=1.
                var probing = Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_QB_FIGHT") == "1";
                {
                    var began = tick; var states = new JsonArray(); var probes = new JsonArray(); var wall = System.Diagnostics.Stopwatch.StartNew();
                    var waveStart = new SortedDictionary<int, double>(); var minHealth = 1.0;
                    var eventKinds = new SortedDictionary<string, int>(StringComparer.Ordinal); var events = new List<Reimagined.Combat.CombatEvent>(); long seenEvent = 0;
                    for (var i = 0; i < 60 * (int.TryParse(Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_QB_FIGHT_SECONDS"), out var cap) ? cap : 300) && fields.InQuestBattle(id); i++)
                    {
                        Tick();
                        // Balance measurement (always on): seconds at which each wave first showed, the player's lowest health fraction.
                        if (i % 15 == 0 && fields.InQuestBattle(id) && fields.View(runs.GetCharacter(owner, id).Career, tick) is { } snapshot)
                        {
                            if (snapshot.QuestBattle is { } qv) waveStart.TryAdd(qv.Wave, Math.Round((tick - began) / 60.0, 1));
                            if (snapshot.Self.MaxHealth > 0) minHealth = Math.Min(minHealth, snapshot.Self.Health / (double)snapshot.Self.MaxHealth);
                        }
                        if (!fields.InQuestBattle(id) || !probing) continue;
                        // Probe (diagnostic only): the combat world's view of the player and the enemies, sight at chest height, events by kind.
                        var cw = fields.WorldOf(id);
                        events.Clear(); cw.EventsSince(seenEvent, events);
                        foreach (var e in events) { seenEvent = Math.Max(seenEvent, e.Sequence); var k = e.Kind + (e.Detail.Length > 0 ? ":" + e.Detail : ""); eventKinds[k] = eventKinds.GetValueOrDefault(k) + 1; }
                        if (i == 0 && Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_QB_SEED_PROBE") == "1")
                        {
                            // Floods (radius 30 m) from the grounded start, start+0.5 and each home: node counts and containment both ways.
                            var mover = host.Collision.Mover;
                            var startRaw = new System.Numerics.Vector3((float)def.StartX, (float)def.StartY, (float)def.StartZ);
                            var startG = FieldTerritory.Stand(host.Collision, startRaw) ?? startRaw;
                            var homes = def.Enemies.Where(e => e.Wave == def.Waves[0].Wave).Select(e => FieldTerritory.Stand(host.Collision, new System.Numerics.Vector3((float)e.X, (float)e.Y, (float)e.Z), 1.5f, 6f) ?? new System.Numerics.Vector3((float)e.X, (float)e.Y, (float)e.Z)).ToArray();
                            string Flood(string label, System.Numerics.Vector3 seed)
                            {
                                var sw = System.Diagnostics.Stopwatch.StartNew();
                                var g = Reimagined.Geometry.PcbDerivedWalkGraph.Flood(mover, [seed], out var sn, maxRadius: 30f);
                                return $"{label} seed {seed.X:F2},{seed.Y:F2},{seed.Z:F2} node {sn[0]} nodes {g.NodeCount} ms {sw.ElapsedMilliseconds} start {g.FindNode(startG)} homes [{string.Join(",", homes.Select(h => g.FindNode(h)))}]";
                            }
                            probes.Add(Flood("startGround", startG));
                            probes.Add(Flood("start+0.5", startG + new System.Numerics.Vector3(0, .5f, 0)));
                            foreach (var h in homes) probes.Add(Flood("home+0.5", h + new System.Numerics.Vector3(0, .5f, 0)));
                            // Candidates on the line from the first group's centre toward the start (adaptation rule candidates).
                            var c = new System.Numerics.Vector3(homes.Average(h => h.X), homes.Average(h => h.Y), homes.Average(h => h.Z));
                            var dir = System.Numerics.Vector3.Normalize(new System.Numerics.Vector3(startG.X - c.X, 0, startG.Z - c.Z));
                            foreach (var dist in new[] { 4f, 6f, 8f, 10f })
                                if (FieldTerritory.Stand(host.Collision, c + dir * dist + new System.Numerics.Vector3(0, 3, 0), 3f, 8f) is { } cand)
                                    probes.Add(Flood($"candidate {dist} m", cand + new System.Numerics.Vector3(0, .5f, 0)) + $" losChest {host.Collision.World.HasLineOfSight(cand + new System.Numerics.Vector3(0, 1.4f, 0), homes[0] + new System.Numerics.Vector3(0, 1.4f, 0))}");
                        }
                        if (i == 60 * 6 && Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_QB_ROUTE_PROBE") == "1")
                        {
                            // Why no cast, is there a walk route, and what blocks the sight (diagnostic only).
                            var snap0 = cw.Snapshot(); var me0 = snap0.Actors.First(a => a.Id == id);
                            foreach (var en in snap0.Enemies)
                            {
                                var refusal = cw.RequestAbility(id, "thm.blizzard", en.Id);
                                var geo = new Reimagined.Combat.PcbCombatGeometry(host.Collision, System.Numerics.Vector3.Zero) { Regions = new Reimagined.Combat.RegionalWalkGraphs(host.Collision) };
                                var e0 = def.Enemies.First(x => en.Id.EndsWith(x.Param, StringComparison.Ordinal));
                                var homeP = new Reimagined.Combat.CombatPoint(e0.X, e0.Z, e0.Y); var startP = new Reimagined.Combat.CombatPoint(def.StartX, def.StartZ, def.StartY);
                                var wp = new List<Reimagined.Combat.CombatPoint>();
                                var before = $"{geo.TryFindPath(homeP, startP, wp)}/{geo.TryFindPath(startP, homeP, wp)}";
                                geo.Regions!.WaitIdle(TimeSpan.FromSeconds(60));
                                var a1 = geo.TryFindPath(homeP, startP, wp); var n1 = wp.Count; var a2 = geo.TryFindPath(startP, homeP, wp);
                                geo.Regions.WaitIdle(TimeSpan.FromSeconds(60));
                                var a3 = geo.TryFindPath(homeP, startP, wp); var a4 = geo.TryFindPath(startP, homeP, wp);
                                var chestA = new System.Numerics.Vector3((float)me0.Position.X, (float)me0.Position.Y + 1.4f, (float)me0.Position.Z);
                                var chestB = new System.Numerics.Vector3((float)en.Position.X, (float)en.Position.Y + 1.4f, (float)en.Position.Z);
                                var hit = host.Collision.World.Raycast(chestA, chestB, out var frac, out var tri, host.Collision.World.Policy.SightRequireAnyMask);
                                var hp = System.Numerics.Vector3.Lerp(chestA, chestB, frac);
                                probes.Add($"route {en.Id}: cast {refusal.Accepted}/{refusal.Reason}; geoLos {geo.HasLineOfSight(me0.Position, en.Position)}; path before-build {before}, after home->start {a1} ({n1} wp) start->home {a2}, again {a3}/{a4}; " +
                                    $"regions built {geo.Regions.Built} ready {geo.Regions.Ready} discarded {geo.Regions.Discarded} maxNodes {geo.Regions.MaxNodes}; standStart {geo.CanStand(startP)} standHome {geo.CanStand(homeP)}; " +
                                    $"sightHit {hit} at {hp.X:F2},{hp.Y:F2},{hp.Z:F2} frac {frac:F2} tri {tri} startBasis {def.StartBasis}");
                            }
                        }
                        if (i % 60 == 0 && i <= 60 * 20)
                        {
                            var snap = cw.Snapshot(); var me = snap.Actors.First(a => a.Id == id);
                            var feet = new System.Numerics.Vector3((float)me.Position.X, (float)me.Position.Y, (float)me.Position.Z);
                            probes.Add($"t{i / 60} me@{me.Position.X:F1},{me.Position.Y:F1},{me.Position.Z:F1} hp {me.Health} mp {me.Mana} auto {me.AutoCast} target {me.TargetId} cast {me.Cast?.AbilityId} next {me.NextCastAt - snap.Tick} abil [{string.Join(",", me.Abilities.Keys)}] | " +
                                string.Join(" ; ", snap.Enemies.Select(en =>
                                {
                                    var at = new System.Numerics.Vector3((float)en.Position.X, (float)en.Position.Y, (float)en.Position.Z);
                                    var col = host.Collision.World;
                                    return $"{en.Id}@{en.Position.X:F2},{en.Position.Y:F2},{en.Position.Z:F2} hp {en.Health} d {en.Position.Distance(me.Position):F2} los14 {col.HasLineOfSight(feet + new System.Numerics.Vector3(0, 1.4f, 0), at + new System.Numerics.Vector3(0, 1.4f, 0))} " +
                                        $"los05 {col.HasLineOfSight(feet + new System.Numerics.Vector3(0, .5f, 0), at + new System.Numerics.Vector3(0, .5f, 0))} los25 {col.HasLineOfSight(feet + new System.Numerics.Vector3(0, 2.5f, 0), at + new System.Numerics.Vector3(0, 2.5f, 0))} enmityTarget {en.EnmityTargetId} attackTarget {en.AttackTargetId} tele {en.Telegraph?.AttackId} nav [{cw.EnemyNavDebug(en.Id)}] searches {cw.PathSearches} unsticks {cw.Unsticks} regions [{fields.RegionsDebug(id)}] route [{fields.RouteDebug(id, at, feet)}] wallMs {wall.ElapsedMilliseconds}";
                                })));
                        }
                        if (i % 600 == 0 && fields.View(runs.GetCharacter(owner, id).Career, tick) is { QuestBattle: { } v } w)
                            states.Add(string.Join(",", v.Enemies.Select(e => e.Param + ":" + e.State)) + " " + v.Outcome + " self " + w.Self.Health + "/" + w.Self.MaxHealth +
                                " auto " + w.Self.AutoBattle + " inCombat " + w.InCombat + " self@ " + Math.Round(w.Self.X, 1) + "," + Math.Round(w.Self.Y, 1) + "," + Math.Round(w.Self.Z, 1) + " mon " + string.Join(";", w.Monsters.Select(m => "@" + Math.Round(m.X, 1) + "," + Math.Round(m.Y, 1) + "," + Math.Round(m.Z, 1) + " " + m.Health + "/" + m.MaxHealth + " " + m.State + " moving " + m.Moving + " scale " + m.ModelScale + " dist " +
                                Math.Round(Math.Sqrt(Math.Pow(m.X - w.Self.X, 2) + Math.Pow(m.Z - w.Self.Z, 2)), 1) + " L" + m.Level)));
                    }
                    rows[^1]!["fight"] = new JsonObject { ["seconds"] = Math.Round((tick - began) / 60.0, 1), ["stillIn"] = fields.InQuestBattle(id), ["states"] = states,
                        ["probes"] = probes, ["eventKinds"] = JsonSerializer.SerializeToNode(eventKinds, json),
                        ["log"] = JsonSerializer.SerializeToNode(story.BattleLog.Where(l => l.Contains(" " + id + " ", StringComparison.Ordinal))) };
                    var ended = story.BattleLog.LastOrDefault(l => l.Contains(" " + id + " " + questId, StringComparison.Ordinal));
                    rows[^1]!["outcome"] = ended?.Split(' ').ElementAtOrDefault(1);
                    rows[^1]!["waveStartSeconds"] = JsonSerializer.SerializeToNode(waveStart.ToDictionary(k => k.Key.ToString(), k => k.Value));
                    rows[^1]!["playerMinHealthFraction"] = Math.Round(minHealth, 2);
                    rows[^1]!["waveReached"] = fields.View(runs.GetCharacter(owner, id).Career, tick)?.QuestBattle?.Wave;
                    Require(ended is not null && (ended.Contains(" won ", StringComparison.Ordinal) || ended.Contains(" lost ", StringComparison.Ordinal)),
                        $"QB{def.QuestBattleId} did not reach won/lost on its own within the cap: " + rows[^1]!["fight"]!.ToJsonString());
                    // qb-companions-v1 (2026-12-05): with the player's regular companions in the duty, QB44 (66196, lost alone in 15.8 s) is won by fighting,
                    // at Lv1 and at the quest level. Every duty without a script ally is held to a win; none is tuned.
                    Require(def.Allies.Count > 0 || ended!.Contains(" won ", StringComparison.Ordinal),
                        $"QB{def.QuestBattleId} (no script ally; the player's companions fight with the player) was not won: {ended} " + rows[^1]!["fight"]!.ToJsonString());
                }
                for (var i = 0; i < 5; i++) Tick();
                fields.Leave(id, "check-end", tick);
            }
            measurements["questBattlesOther"] = rows;
            void Tick() { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); }
        });

        Record("story_quest_battle_starts_and_first_groups_reach_each_other_on_the_walk_graph", () =>
        {
            // Adapted start points (qb-adapt-v1): a flood from the grounded start reaches every first-wave placement and a flood from
            // each placement reaches the start (QB18's old start was a closed 116-cell pocket beside a rock). Chest sight is evidence only.
            var rows = new JsonArray(); var bad = new List<string>();
            foreach (var def in book.Battles.Values.OrderBy(b => b.QuestBattleId))
            {
                var host = territories.AllMaps.First(m => m.BgName == def.HostBg);
                var col = host.Collision;
                var raw = new System.Numerics.Vector3((float)def.StartX, (float)def.StartY, (float)def.StartZ);
                var start = FieldTerritory.Stand(col, raw) ?? raw;
                var homes = def.Enemies.Where(e => e.Wave == def.Waves[0].Wave)
                    .Select(e => (e.Param, At: FieldTerritory.Stand(col, new System.Numerics.Vector3((float)e.X, (float)e.Y, (float)e.Z), 1.5f, 6f))).ToArray();
                var radius = 15f + homes.Where(h => h.At is not null).Select(h => System.Numerics.Vector3.Distance(h.At!.Value, start)).DefaultIfEmpty(0).Max();
                var lift = new System.Numerics.Vector3(0, .5f, 0); var chest = new System.Numerics.Vector3(0, 1.4f, 0);
                var fromStart = Reimagined.Geometry.PcbDerivedWalkGraph.Flood(col.Mover, [start + lift], out _, maxRadius: radius);
                var row = new JsonObject { ["qb"] = def.QuestBattleId, ["start"] = def.StartBasis, ["startNodes"] = fromStart.NodeCount, ["radius"] = Math.Round(radius, 1) };
                var enemies = new JsonArray();
                foreach (var (param, at) in homes)
                {
                    if (at is not { } home) { bad.Add($"QB{def.QuestBattleId} {param}: no standable floor"); continue; }
                    var fromHome = Reimagined.Geometry.PcbDerivedWalkGraph.Flood(col.Mover, [home + lift], out _, maxRadius: radius);
                    var there = Reimagined.Combat.PcbCombatGeometry.NearestNode(fromStart, home, Reimagined.Combat.RegionalWalkGraphs.ContainRadius) >= 0;
                    var back = Reimagined.Combat.PcbCombatGeometry.NearestNode(fromHome, start, Reimagined.Combat.RegionalWalkGraphs.ContainRadius) >= 0;
                    enemies.Add(new JsonObject { ["param"] = param, ["startReachesHome"] = there, ["homeReachesStart"] = back, ["homeNodes"] = fromHome.NodeCount,
                        ["distance"] = Math.Round(System.Numerics.Vector3.Distance(home, start), 1), ["chestSight"] = col.World.HasLineOfSight(start + chest, home + chest) });
                    if (!there || !back) bad.Add($"QB{def.QuestBattleId} {param}: start reaches home {there}, home reaches start {back}");
                }
                row["enemies"] = enemies;
                rows.Add(row);
            }
            measurements["questBattleStartRoutes"] = rows;
            Require(bad.Count == 0, "Adapted start points without a walk route to their first group: " + string.Join("; ", bad) + " " + rows.ToJsonString());
        });

        Record("story_quest_battle_stalemate_ends_the_duty_and_returns_without_penalty", () =>
        {
            // qb-stalemate-v1: QB18 with the duty's enemy taken out of the combat world (check-only manipulation, labelled) and the
            // player's auto-battle off, so neither side can lose health; the guard must end the duty and return to the launch point.
            const int questId = 65856;
            var def = book.Battles[questId];
            var owner = "story-qb-stalemate";
            var id = runs.CreateCharacter(new Operation("create-qb-stalemate", owner, "story-qb-stalemate"), "THM", "僵持").Career.CharacterId;
            var host = territories.AllMaps.First(m => m.BgName == def.HostBg);
            var launchPoint = book.Quests[questId].Steps.Single(s => s.TodoIndex == def.ResultTodoIndex).Targets.Single().Where!;
            var launch = new TownLocation(launchPoint.TerritoryId, launchPoint.X, launchPoint.Y, launchPoint.Z, 0);
            fields.StartQuestBattle(runs.GetCharacter(owner, id).Career, def, def.ResultTodoIndex, host, launch, tick);
            for (var i = 0; i < 30; i++) Tick();
            var world = fields.WorldOf(id);
            world.SetAutoCast(id, false);
            var key = $"qb{def.QuestBattleId}.{def.Waves[0].Members[0]}";
            Require(world.RemoveEnemy(key, "check-stalemate"), "The QB18 enemy was not in the combat world.");
            var began = tick; long endedAt = -1; FieldQuestBattleView? result = null;
            for (var i = 0; i < 60 * (FieldWorlds.QuestBattleStalemateSeconds + 10) && fields.InQuestBattle(id); i++)
            {
                Tick();
                if (endedAt < 0 && fields.InQuestBattle(id) && fields.View(runs.GetCharacter(owner, id).Career, tick)?.QuestBattle is { Outcome: not null } v) { endedAt = tick; result = v; }
            }
            var seconds = endedAt < 0 ? -1 : (endedAt - began) / 60.0;
            var profile = runs.GetCharacter(owner, id);
            measurements["questBattleStalemate"] = new JsonObject { ["quest"] = questId, ["seconds"] = Math.Round(seconds, 2), ["outcome"] = result?.Outcome, ["reason"] = result?.OutcomeReason,
                ["stalemateSeconds"] = result?.StalemateSeconds, ["territoryAfter"] = fields.TerritoryOf(id), ["activeRun"] = profile.Career.ActiveRunId,
                ["log"] = JsonSerializer.SerializeToNode(story.BattleLog.Where(l => l.Contains(" " + id + " ", StringComparison.Ordinal)).ToArray()),
                ["manipulation"] = "enemy removed from the combat world with RemoveEnemy and player auto-battle off (check-only), so no side can lose health" };
            Require(result is { Outcome: "stalemate" } && result.OutcomeReason?.Contains(FieldWorlds.QuestBattleStalemateRule, StringComparison.Ordinal) == true &&
                seconds >= FieldWorlds.QuestBattleStalemateSeconds - 1 && seconds <= FieldWorlds.QuestBattleStalemateSeconds + 2,
                "No labelled stalemate at about 60 s: " + measurements["questBattleStalemate"]!.ToJsonString());
            Require(!fields.InQuestBattle(id) && fields.TerritoryOf(id) == launch.TerritoryId && story.BattleLog.Any(l => l.Contains(" stalemate " + id + " " + questId, StringComparison.Ordinal)) &&
                profile.Career.ActiveRunId?.Contains("quest-battle", StringComparison.Ordinal) != true && profile.Career.TownLocation is { } at && at.TerritoryId == launch.TerritoryId,
                "After the stalemate the player is not back at the launch point without a quest-battle run: " + measurements["questBattleStalemate"]!.ToJsonString());
            fields.Leave(id, "check-end", tick);
            void Tick() { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); }
        });

        // Opt-in measurement (FFXIV_SERVER_CHECKS_QB44_MEASURE=1; FFXIV_SERVER_CHECKS_QB44_COMPANIONS=<n> adds n regular companions to the duty): QB44 at Lv1 and Lv17 -- who deals
        // how much to whom, per second. Diagnostic only; it changes nothing and fails nothing.
        if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_QB44_MEASURE") == "1")
            Record("story_qb44_measurement", () =>
            {
                var baseDef = book.Battles[66196]; var rows = new JsonArray();
                // Variants: alone at Lv1 and Lv17 (the shipped duty), and with party NPCs added by the measurement only (not shipped): the project's regular companions would be
                // a tank, a healer and a damage member under CompanionPlanner; one damage member is the lower bound.
                foreach (var (level, party) in new[] { (1, ""), (17, ""), (17, "damage"), (17, "tank,healer,damage"), (1, "tank,healer,damage") })
                {
                    var def = party.Length == 0 ? baseDef : baseDef with { Allies = party.Split(',').Select((role, i) => new StoryBattleAlly($"MEASURE_{i}", 0, 900 + i, "測量同伴" + i, "measurement only",
                        baseDef.StartX + (i - 1) * 1.2, baseDef.StartY, baseDef.StartZ - 1.5, 0, role, "plain", "companion rules", 1)).ToArray() };
                    var owner = $"story-qb44m-{level}-{party.Length}";
                    var id = runs.CreateCharacter(new Operation("create-qb44m-" + owner, owner, "story-" + owner), "THM", "測量" + level).Career.CharacterId;
                    if (level > 1) runs.GrantCareerExperience(new Operation("qb44m-xp-" + owner, owner, id), "THM", 50L * level * (level - 1));
                    runs.GrantEquipment(new Operation("qb44m-eq-" + owner, owner, id), "starter.thm.staff");
                    runs.Equip(new Operation("qb44m-equip-" + owner, owner, id), encounters.Equipment["starter.thm.staff"]);
                    var host = territories.AllMaps.First(m => m.BgName == def.HostBg);
                    var launchPoint = book.Quests[66196].Steps.Single(s => s.TodoIndex == def.ResultTodoIndex).Targets.Single().Where!;
                    fields.StartQuestBattle(runs.GetCharacter(owner, id).Career, def, def.ResultTodoIndex, host, new TownLocation(launchPoint.TerritoryId, launchPoint.X, launchPoint.Y, launchPoint.Z, 0), tick);
                    fields.WaitQuestBattleRoutes(id, TimeSpan.FromSeconds(90));
                    var cw = fields.WorldOf(id);
                    var events = new List<Reimagined.Combat.CombatEvent>(); long seen = 0; var began = tick;
                    var dealt = new SortedDictionary<string, long>(StringComparer.Ordinal); var kinds = new SortedDictionary<string, int>(StringComparer.Ordinal);
                    var firstHit = new SortedDictionary<string, double>(StringComparer.Ordinal); var casts = new SortedDictionary<string, int>(StringComparer.Ordinal);
                    var samples = new JsonArray(); var lastDamage = new JsonArray();
                    var snap0 = cw.Snapshot(); var me0 = snap0.Actors.First(a => a.Id == id);
                    var header = new JsonObject { ["playerLevel"] = runs.PermanentLevel(runs.GetCharacter(owner, id).Career, "THM"), ["playerMaxHealth"] = me0.MaxHealth, ["playerMaxMana"] = me0.MaxMana,
                        ["playerAbilities"] = new JsonArray(me0.Abilities.Keys.Select(k => (JsonNode)k).ToArray()), ["companionsInDuty"] = fields.View(runs.GetCharacter(owner, id).Career, tick)!.Companions.Count,
                        ["enemies"] = new JsonArray(snap0.Enemies.Select(e => (JsonNode)$"{e.Id} {e.Name} hp {e.Health}/{e.MaxHealth}").ToArray()) };
                    for (var i = 0; i < 60 * 90 && fields.InQuestBattle(id); i++)
                    {
                        tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick);
                        events.Clear(); cw.EventsSince(seen, events);
                        foreach (var e in events)
                        {
                            seen = Math.Max(seen, e.Sequence);
                            var key = e.Kind + ":" + (e.ActorId == id ? "player" : e.ActorId.Contains("INIT_POP") ? "enemy" : "other") + "->" + (e.TargetId == id ? "player" : e.TargetId is null ? "-" : e.TargetId.Contains("INIT_POP") ? "enemy" : "other");
                            kinds[key] = kinds.GetValueOrDefault(key) + 1;
                            if (e.Amount > 0) { dealt[key] = dealt.GetValueOrDefault(key) + e.Amount; firstHit.TryAdd(key, Math.Round((e.Tick - began) / 60.0, 2)); }
                            if (e.ActorId == id && e.AbilityId is { } ab) casts[e.Kind + " " + ab] = casts.GetValueOrDefault(e.Kind + " " + ab) + 1;
                            if (e.TargetId == id && e.Amount > 0 && lastDamage.Count < 14) lastDamage.Add($"t{(e.Tick - began) / 60.0:F2}s {e.ActorId} {e.AbilityId} {e.Kind} {e.Amount} {e.Detail}");
                        }
                        if (i % 60 == 0 && cw.Snapshot() is { } sn && sn.Actors.FirstOrDefault(a => a.Id == id) is { } me)
                            samples.Add($"t{i / 60}s player {me.Health}/{me.MaxHealth} mp {me.Mana} | " + string.Join(", ", sn.Enemies.Select(en => $"{en.Id[^1]} {en.Health}/{en.MaxHealth} d{en.Position.Distance(me.Position):F1}")));
                    }
                    var outcome = story.BattleLog.LastOrDefault(l => l.Contains(" " + id + " 66196", StringComparison.Ordinal));
                    rows.Add(new JsonObject { ["level"] = level, ["party"] = party, ["header"] = header, ["seconds"] = Math.Round((tick - began) / 60.0, 1), ["outcome"] = outcome,
                        ["damageByKind"] = JsonSerializer.SerializeToNode(dealt, json), ["firstDamageSeconds"] = JsonSerializer.SerializeToNode(firstHit, json),
                        ["eventCounts"] = JsonSerializer.SerializeToNode(kinds, json), ["playerCasts"] = JsonSerializer.SerializeToNode(casts, json), ["samples"] = samples, ["firstDamageToPlayer"] = lastDamage });
                    fields.Leave(id, "check-end", tick);
                }
                measurements["qb44Measurement"] = rows;
                Console.WriteLine("QB44 " + rows.ToJsonString());
            });

        // Territory transitions from NPCs and objects (docs/server-v31.md "Territory transitions from NPCs and objects"): Warp 131098 has no ENpc/EObj holder; the quest
        // script of 66087 expresses it (TERRITORYTYPE0 210 / POPRANGE0 4087066, YesNo text = Warp.Question) and its guard 1004005 (placed in 131) offers it.
        Record("story_quest_script_entry_to_210_is_offered_by_the_guard_and_left_through_the_exit_object", () =>
        {
            var entry = territories.Travel.Warps.Single(w => w.WarpRow == 131098);
            Require(entry is { Subtype: "quest-script-entry", SourceId: 1004005, TerritoryId: 131, DestTerritoryId: 210, DestPopRangeId: 4087066, QuestScript.QuestIds: [66087] } &&
                entry.Placements.Single().InstanceId == 4094111 && entry.RequiredQuests.SequenceEqual([66087]), "Warp 131098 is not the quest-script entry of guard 1004005 for 66087: " + entry);
            var exitWarp = territories.Travel.Warps.Single(w => w.WarpRow == 131085);
            Require(exitWarp is { SourceKind: "EObj", SourceId: 2001695, TerritoryId: 210, DestTerritoryId: 131, DestPopRangeId: 4107979 }, "Warp 131085 (exit object of 210) missing.");
            const string tOwner = "story-transition-owner";
            var id = runs.CreateCharacter(new Operation("create-transition", tOwner, "story-transition"), "THM", "門衛").Career.CharacterId;
            CharacterView P() => runs.GetCharacter(tOwner, id);
            void Tick(int count = 1) { for (var i = 0; i < count; i++) { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); } }
            Operation Op(string name) => new($"transition-{name}-{tick}", tOwner, id);
            presence.Travel.Go(Op("go-130"), 130, tick, false);
            Tick(3);
            // Go(130) lands at the first foreign arrival (the airship landing level, a region of its own: route-regions-v1); the route in this check starts on the town level.
            presence.Place(P().Career, territories.Maps[130], FieldTerritory.Stand(territories.Maps[130].Collision, new Vector3(21.1f, 8f, -81.9f))!.Value, 0, tick);
            Tick(3);
            runs.SeedStoryActive(Op("seed-active"), 66087, []);
            // Route from 130 (journal "go to"): walk the exit to 131 first, then the guard's warp; never territory-go.
            story.Command(Op("goto-130"), "story-goto", JsonSerializer.SerializeToElement(new { }), out var r130);
            var g130 = (StoryGotoView)r130!;
            Require(g130.TerritoryId == 210 && g130.Route is { Kind: "exit", Hops: [131, 210] }, "Route from 130 to the 210 objective is not exit 131 then 210: " + JsonSerializer.Serialize(g130.Route, json));
            var guard = entry.Placements.Single().Position;
            var nearGuard = FieldTerritory.Stand(territories.Maps[131].Collision, guard + new Vector3(1.5f, 1, 0))!.Value;
            var farAway = FieldTerritory.Stand(territories.Maps[131].Collision, guard + new Vector3(25f, 1, 0))!.Value;
            presence.Travel.Go(Op("go-131"), 131, tick, false);
            presence.Place(P().Career, territories.Maps[131], nearGuard, 0, tick);
            Tick(3);
            story.Command(Op("goto-131"), "story-goto", JsonSerializer.SerializeToElement(new { }), out var r131);
            Require(((StoryGotoView)r131!).Route is { Kind: "warp", WarpRow: 131098, SourceInstanceId: 4094111 }, "Route from 131 is not the guard's warp: " + JsonSerializer.Serialize(((StoryGotoView)r131!).Route, json));
            // Quest active: the guard offers the entry with his success line and the question; far away it is refused.
            story.Command(Op("talk"), "npc-interact", JsonSerializer.SerializeToElement(new { instanceId = 4094111 }), out var talk);
            var offer = JsonSerializer.SerializeToNode(talk, json)!;
            var t = offer["transitions"]!.AsArray().Single(x => x!["warpRow"]!.GetValue<int>() == 131098)!;
            Require(!t["locked"]!.GetValue<bool>() && t["question"]!.GetValue<string>() == "要進入銀胄團總長室嗎？" &&
                t["intro"]!.GetValue<string>() == "哦哦，冒險者閣下，您是來見歐文閣下的嗎？有事的話我就帶您進去。" && t["inRange"]!.GetValue<bool>() && t["arrivalFacing"] is not null,
                "Guard transition view wrong: " + t.ToJsonString());
            story.Command(Op("cancel"), "cancel-interaction", JsonSerializer.SerializeToElement(new { token = offer["interaction"]!["token"]!.GetValue<string>() }), out _);
            presence.Place(P().Career, territories.Maps[131], farAway, 0, tick);
            Tick(3);
            Require(Refusal(() => presence.Travel.Warp(Op("far"), 4094111, 131098, tick, false)) == "warp-not-in-range", "The far warp was not refused as out of range.");
            presence.Place(P().Career, territories.Maps[131], nearGuard, 0, tick);
            Tick(3);
            var moved = JsonSerializer.SerializeToNode(presence.Travel.Warp(Op("enter"), 4094111, 131098, tick, false), json)!;
            Tick(3);
            Require(presence.TryPosition(id, out var inTerritory, out var arrived) && inTerritory == 210, "The guard's warp did not place the character in 210.");
            var popPosition = new Vector3(-0.018f, -0.2f, 5.685f);
            var location = P().Career.TownLocation!;
            Require(Planar(arrived, popPosition) < 1.0f && MathF.Abs((float)location.Facing - (-3.1355f)) < 0.01f, $"Arrival {arrived} / facing {location.Facing} is not the quest POPRANGE 4087066 (-0.018, -0.2, 5.685, yaw -3.1355).");
            // Way out: the exit object (EObj 2001695) at its placement, arrival at PopRange 4107979 in 131 beside the guard.
            var door = exitWarp.Placements.Single().Position;
            presence.Place(P().Career, territories.Maps[210], FieldTerritory.Stand(territories.Maps[210].Collision, door + new Vector3(0, 0.5f, -1.5f))!.Value, 0, tick);
            Tick(3);
            presence.Travel.Warp(Op("leave"), 2001695, 131085, tick, false);
            Tick(3);
            Require(presence.TryPosition(id, out var backTerritory, out var back) && backTerritory == 131 && Planar(back, new Vector3(-121.644f, 40f, 97.232f)) < 1.0f && Planar(back, guard) < 5f,
                $"The exit object did not return the character to 131 beside the guard (now {backTerritory} {back}).");
            // Without the quest the same guard refuses with his other line.
            var other = runs.CreateCharacter(new Operation("create-transition2", tOwner, "story-transition2"), "THM", "路人").Career.CharacterId;
            presence.Travel.Go(new Operation("transition-go2", tOwner, other), 131, tick, false);
            presence.Place(runs.GetCharacter(tOwner, other).Career, territories.Maps[131], nearGuard, 0, tick);
            Tick(3);
            story.Command(new Operation("transition-talk2", tOwner, other), "npc-interact", JsonSerializer.SerializeToElement(new { instanceId = 4094111 }), out var talk2);
            var denied = JsonSerializer.SerializeToNode(talk2, json)!["transitions"]!.AsArray().Single(x => x!["warpRow"]!.GetValue<int>() == 131098)!;
            Require(denied["locked"]!.GetValue<bool>() && denied["reason"]!.GetValue<string>().StartsWith("warp-quest-required", StringComparison.Ordinal) &&
                denied["intro"]!.GetValue<string>() == "前面是銀胄團總長室。閒人禁止入內。", "A character without 66087 is not refused with the guard's fail line: " + denied.ToJsonString());
            Require(Refusal(() => presence.Travel.Warp(new Operation("transition-nope", tOwner, other), 4094111, 131098, tick, false)) == "warp-locked", "Warp 131098 was not locked without quest 66087.");
            measurements["questScriptEntry210"] = new JsonObject { ["warpRow"] = 131098, ["guard"] = "1004005 instance 4094111 in 131", ["route130"] = JsonSerializer.SerializeToNode(g130.Route, json),
                ["offer"] = t.DeepClone(), ["arrival"] = arrived.ToString(), ["arrivalFacing"] = location.Facing, ["exitObjectReturn"] = back.ToString(), ["lockedLine"] = denied["intro"]!.DeepClone() };
        });

        // Route regions (route-regions-v1, 2026-12-05): 66064 海都與森都 sends the player to 艾麗艾諾拉 on the airship-landing level of 130 (y about 83). That level is not
        // connected on foot to the town levels; the lift warps 131095/131097 (ENpc 維拉海爾姆 at y 10 and 納納荷彌 at y 81.8, Warp rows 4層：烏爾達哈飛艇坪) join it. The server's
        // route must name the lift as the next hop, chosen because the target is not reachable from the character's region (not because of the territory id).
        Record("story_route_names_the_lift_when_the_target_lies_in_a_part_of_the_territory_reachable_only_by_a_warp_arrival", () =>
        {
            const string rOwner = "story-route-owner";
            var id = runs.CreateCharacter(new Operation("create-route", rOwner, "story-route"), "THM", "路線").Career.CharacterId;
            CharacterView P() => runs.GetCharacter(rOwner, id);
            void Tick(int count = 1) { for (var i = 0; i < count; i++) { tick++; presence.Tick(tick); fields.Tick(tick); story.Tick(tick); } }
            Operation Op(string name) => new($"route-{name}-{tick}", rOwner, id);
            var quest = book.Quests[66064];
            Require(quest.Blocked is null, "66064 is blocked: " + quest.Blocked);
            presence.Travel.Go(Op("go-130"), 130, tick, false);
            Tick(3);
            runs.SeedStoryActive(Op("seed-active"), 66064, ["t0"]);
            var guide = story.View(P()).Guide!;
            Require(guide.QuestId == 66064 && guide.TerritoryId == 130, "The 66064 guide is not in 130: " + guide.QuestId + " " + guide.TerritoryId);
            var target = new Vector3((float)guide.X, (float)guide.Y, (float)guide.Z);
            var startFeet = FieldTerritory.Stand(territories.Maps[130].Collision, new Vector3(21.1f, 8f, -81.9f))!.Value;
            presence.Place(P().Career, territories.Maps[130], startFeet, 0, tick);
            Tick(3);
            var flat = story.Routing.Walkable(130, startFeet, target, (float)StoryBook.ReachRange);
            Require(flat == RouteReach.Reach.No, $"The airship level is walkable from the town spawn ({flat}); this check's premise is gone.");
            var watch = Stopwatch.StartNew();
            story.Command(Op("goto-start"), "story-goto", JsonSerializer.SerializeToElement(new { walkOnly = true }), out var r0);
            var g0 = (StoryGotoView)r0!;
            var firstMs = watch.ElapsedMilliseconds;
            Require(g0.TerritoryId == 130 && !g0.Route.Kind.StartsWith("here", StringComparison.Ordinal) && g0.Route is { Kind: "warp", Steps.Count: > 0 } && g0.Route.Steps![0].SourceName is { Length: > 0 } &&
                g0.Route.Note!.Contains(g0.Route.Steps[0].SourceName!, StringComparison.Ordinal),
                "The route to the airship level does not name a lift hop: " + JsonSerializer.Serialize(g0.Route, json));
            var lift = territories.Travel.Warps.First(w => w.WarpRow == g0.Route.WarpRow && w.TerritoryId == 130 && w.Placements.Any(p => p.InstanceId == g0.Route.SourceInstanceId));
            Require(lift.Subtype == "lift-floor" && territories.Maps[130].Pops.Count > 0, "The first hop is not a lift: " + lift.Subtype);
            // Take the hop(s) the server names until it answers here/aethernet; record each.
            var taken = new JsonArray(); var seen = new HashSet<string>();
            for (var hop = 0; hop < 6; hop++)
            {
                story.Command(Op("goto-" + hop), "story-goto", JsonSerializer.SerializeToElement(new { walkOnly = true }), out var rr);
                var route = ((StoryGotoView)rr!).Route;
                if (route.Kind is "here" or "aethernet") break;
                Require(route.Kind == "warp" && seen.Add(route.WarpRow + ":" + route.SourceInstanceId), "Unexpected or repeated hop: " + JsonSerializer.Serialize(route, json));
                presence.TryPosition(id, out var hereTerritory, out _);
                var w = territories.Travel.Warps.First(x => x.WarpRow == route.WarpRow && x.TerritoryId == hereTerritory && x.Placements.Any(p => p.InstanceId == route.SourceInstanceId));
                var at = w.Placements.First(p => p.InstanceId == route.SourceInstanceId).Position;
                presence.Place(P().Career, territories.Maps[w.TerritoryId], FieldTerritory.Stand(territories.Maps[w.TerritoryId].Collision, at + new Vector3(1.2f, 0.5f, 0))!.Value, 0, tick);
                Tick(3);
                presence.Travel.Warp(Op("warp-" + hop), route.SourceInstanceId!.Value, w.WarpRow, tick, false);
                Tick(3);
                taken.Add(new JsonObject { ["warpRow"] = w.WarpRow, ["source"] = w.SourceName, ["from"] = w.TerritoryId, ["to"] = w.DestTerritoryId, ["text"] = route.Steps![0].Text });
            }
            presence.TryPosition(id, out var finalTerritory, out var finalFeet);
            var landed = story.Routing.Walkable(130, finalFeet, target, (float)StoryBook.ReachRange);
            measurements["routeRegions66064"] = new JsonObject { ["start"] = startFeet.ToString(), ["target"] = target.ToString(), ["onFootFromStart"] = flat.ToString(),
                ["firstRouteMs"] = firstMs, ["firstRoute"] = JsonSerializer.SerializeToNode(g0.Route, json), ["hops"] = taken, ["landedAt"] = finalFeet.ToString(), ["onFootFromLanding"] = landed.ToString(),
                ["regionsBuilt"] = story.Routing.Floods, ["regionBuildMs"] = Math.Round(story.Routing.FloodMs),
                ["regions130"] = new JsonArray(story.Routing.Built(130).Select(r => (JsonNode)r.ToString()).ToArray()), ["regions131"] = new JsonArray(story.Routing.Built(131).Select(r => (JsonNode)r.ToString()).ToArray()) };
            Require(finalTerritory == 130 && taken.Count >= 1 && landed == RouteReach.Reach.Yes, $"After the named hops the target is not walkable ({landed}) from {finalFeet}: " + measurements["routeRegions66064"]!.ToJsonString());
            // Opt-in diagnostics (FFXIV_SERVER_CHECKS_ROUTE_PROBE="x,y,z"): where is a point of 130 relative to the landing region and the town region?
            if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ROUTE_PROBE") is { Length: > 0 } probeSpec)
            {
                var q = probeSpec.Split(',').Select(float.Parse).ToArray(); var probe = new Vector3(q[0], q[1], q[2]);
                var probes = new JsonArray();
                foreach (var region in story.Routing.Built(130))
                {
                    var g = region.Graph;
                    var best = Enumerable.Range(0, g.NodeCount).Select(n => g.NodePosition(n)).OrderBy(p => Planar(p, probe) + MathF.Abs(p.Y - probe.Y) * 2).First();
                    var within = Enumerable.Range(0, g.NodeCount).Select(n => g.NodePosition(n)).Where(p => Planar(p, probe) < 6).Select(p => p.Y).Distinct().Select(y => Math.Round(y, 1)).Take(8).ToArray();
                    probes.Add($"{region}: nearest cell {best} planar {Planar(best, probe):F2} dy {best.Y - probe.Y:F2}; levels within 6 m: [{string.Join(",", within)}]");
                }
                // Straight walk from the nearest cell of each region toward the point: where does the mover stop, and which face (material bits) is in the way at knee and chest height?
                foreach (var region in story.Routing.Built(130).Where(r => r.Graph.NodeCount < 10000))
                {
                    var g = region.Graph; var world = territories.Maps[130].Collision.World; var mover = territories.Maps[130].Collision.Mover;
                    var from = Enumerable.Range(0, g.NodeCount).Select(n => g.NodePosition(n)).OrderBy(p => Planar(p, probe)).First();
                    var feet = from; var dir = Vector3.Normalize(new Vector3(probe.X - from.X, 0, probe.Z - from.Z)); var moved = 0f;
                    for (; moved < 40f; moved += 0.1f) { var r = mover.Move(feet, dir * 0.1f); if (Planar(r.Position, feet) < 0.05f) break; feet = r.Position; if (Planar(feet, probe) < 0.5f) break; }
                    var rays = new List<string>();
                    foreach (var h in new[] { 0.4f, 1.2f })
                    {
                        var hit = world.Raycast(feet + new Vector3(0, h, 0), feet + dir * 2f + new Vector3(0, h, 0), out var frac, out var tri, 0);
                        rays.Add($"h{h}: {(hit ? $"hit at {frac * 2f:F2} m material 0x{world.Pack.Materials[tri]:X} collides {world.Policy.Collides(world.Pack.Materials[tri])}" : "no hit")}");
                    }
                    probes.Add($"{region.Id}: straight walk from {from} toward the point stops at {feet} after {moved:F1} m, {Planar(feet, probe):F1} m short, dy {probe.Y - feet.Y:F2}; {string.Join("; ", rays)}");
                }
                var stand = FieldTerritory.Stand(territories.Maps[130].Collision, probe);
                probes.Add($"Stand({probe}) = {stand}; region {(stand is { } sp ? story.Routing.RegionOf(130, sp)?.ToString() : null)}");
                measurements["routeProbe"] = probes;
                Console.WriteLine("ROUTEPROBE " + probes.ToJsonString());
            }
            // A target on the same level as the character still answers "here" (no spurious lift).
            var near = FieldTerritory.Stand(territories.Maps[130].Collision, target + new Vector3(2f, 0.5f, 0))!.Value;
            // E11 (E10 diagnosis): the 3 ticks below must not reach an arrival tick, or the arrival completes the guide todo and the
            // question is asked about the next todo (intermittent by the shared tick counter); align first, assertion unchanged
            while (tick % StoryQuestHost.ArrivalTickInterval > 2) Tick();
            presence.Place(P().Career, territories.Maps[130], near, 0, tick);
            Tick(3);
            story.Command(Op("goto-near"), "story-goto", JsonSerializer.SerializeToElement(new { walkOnly = true }), out var rn);
            Require(((StoryGotoView)rn!).Route.Kind is "here" or "aethernet", "A target a few metres away is not answered here: " + JsonSerializer.Serialize(((StoryGotoView)rn!).Route, json));
        });

        void SeedCompleted(string id, int questId)
        {
            // Seeding helper (labelled in the evidence): mark a prerequisite complete through the save model.
            runs.SeedStoryCompletion(new Operation("seed-" + questId, owner, id), questId);
        }

        // ---------------------------------------------------------------- synthetic careers
        Record("story_state_builds_for_every_career_of_a_synthetic_save", () =>
        {
            var copy = Path.Combine(scratchDirectory, "story-fixture.json");
            using (var seed = new RunService(catalog, copy, CombatCapabilities.Supports))
                foreach (var job in new[] { "THM", "ARC", "MRD" })
                    seed.CreateCharacter(new Operation("create-" + job, "fixture", "fixture-" + job), job);
            using var copied = new RunService(catalog, copy, CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
            var rows = new JsonArray();
            foreach (var career in copied.ListAllCareers())
            {
                var view = book.View(career, copied.PermanentLevel(career, career.SelectedJobId), null, 0, 0, 0);
                rows.Add(new JsonObject { ["character"] = career.CharacterId[..Math.Min(8, career.CharacterId.Length)], ["route"] = view.Route,
                    ["completedOnRoute"] = view.CompletedOnRoute, ["available"] = view.Available.Count, ["firstAvailable"] = view.Available.FirstOrDefault()?.Id,
                    ["blocked"] = view.Blocked?.Id, ["legacyActive"] = career.MainScenario.ActiveQuestId, ["autoPick"] = career.AutoPickChoices });
            }
            measurements["syntheticSave"] = rows;
            Require(rows.Count == 3, "Missing fixture careers.");
        });

        runs.Dispose();
        results.Add(new { name = "story_measurements", passed = true, measurements });
        // A filtered, skipped, seeded or probing run is partial: it writes its own file and leaves the full-walk evidence untouched.
        var evidence = Path.Combine(project, partial.Count == 0 ? "evidence/server/msq-step-runtime.json"
            : "evidence/server/msq-step-runtime.partial-" + System.Text.RegularExpressions.Regex.Replace(string.Join("+", partial.Select(p => p.Split('=')[0] == "STORY_ONLY_NAME" ? p : p.Split('=')[0])), "[^A-Za-z0-9_+=-]", "_") + ".json");
        if (partial.Count > 0) measurements["partialRun"] = new JsonArray(partial.Select(p => (JsonNode)p).ToArray());
        Directory.CreateDirectory(Path.GetDirectoryName(evidence)!);
        File.WriteAllText(evidence, new JsonObject { ["generatedBy"] = "tests/Reimagined.Server.Checks/StoryChecks.cs",
            ["kind"] = "engineering checks (in-process, real collision); no rendered client, no human play",
            ["results"] = JsonSerializer.SerializeToNode(results.Where(r => r.GetType().GetProperty("measurements") is null).ToArray()),
            ["measurements"] = measurements.DeepClone() }.ToJsonString(new JsonSerializerOptions { WriteIndented = true,
            Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
        return results;
    }
}
