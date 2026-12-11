using System.Diagnostics;
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.Geometry;
using Reimagined.Runs;
using Reimagined.Server;

/// <summary>
/// In-process checks of the server-authoritative town territory (Ul'dah 130/131): a character walks from the SafeTown
/// spawn to every ExitRange of 130 by issuing the same town-move input the HTTP command sets (direction per tick, the
/// route chosen by a test-side A* over the derived walk graph), the 130-131 transfer and return, and persistence of
/// the town position across a RunService restart. Ticks are driven manually (60 Hz semantics, no wall clock).
/// </summary>
internal static class TownChecks
{
    public static async Task<List<object>> RunAsync(string project, string scratchDirectory)
    {
        var results = new List<object>();
        var json = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, PropertyNameCaseInsensitive = true };
        json.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        var jobs = Path.Combine(project, "data/jobs");
        var catalog = JobData.LoadManifest(jobs);
        T Read<T>(string relative) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(project, relative)), json)!;
        var routes = new[] { "config/dungeons/totorak-study.json", "config/dungeons/windcut-quarry.json", "config/dungeons/eight-party-drill.json" }
            .Select(Read<EncounterSet>).ToArray();
        var encounters = new EncounterSettings(routes, Read<EncounterSet[]>("config/job-trials.json"), Read<EncounterSet[]>("config/story/battle-routes.json"),
            Read<EncounterSet[]>("config/travel/field-hunts.json"), catalog.NativeItems.Where(item => item.Slot != null).Select(item => item.AsEquipment()));
        var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"), Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(project, "state/conversion-cache/field-hunts"), encounters.FieldRoutes, FieldFlight.Load(Path.Combine(project, "config/travel/flight.json")));
        var territories = TerritoryCatalog.Load(project);
        var savePath = Path.Combine(scratchDirectory, "town-careers.json");
        Directory.CreateDirectory(scratchDirectory);
        var runs = new RunService(catalog, savePath, CombatCapabilities.Supports);
        const string owner = "town-owner";
        var characterId = runs.CreateCharacter(new Operation("create-town", owner, "town-thm"), "THM", "城鎮測試").Career.CharacterId;
        Career Career() => runs.GetCharacter(owner, characterId).Career;
        var presence = new TownPresence(territories, runs, travel) { ClientLoadingHold = false };
        long tick = 1;

        void Record(string name, Action body)
        {
            try { body(); results.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
            catch (Exception error) { results.Add(new { name, passed = false, error = error.Message }); Console.WriteLine("FAIL " + name + " " + error.Message); }
        }
        void Require(bool condition, string message) { if (!condition) throw new Exception(message); }

        var w1t1 = territories.Maps[130];
        var w1t2 = territories.Maps[131];
        var spawn = presence.SpawnPoint(w1t1)!.Value;
        var initial = presence.View(Career(), tick)!;
        var watch = Stopwatch.StartNew();
        var graph130 = w1t1.Collision.BuildWalkGraph([spawn + new Vector3(0, 0.5f, 0)]);
        var graphMs = watch.Elapsed.TotalMilliseconds;
        var walks = new List<object>();
        // Places where the per-tick mover dead-stopped on a path the walk graph accepts (graph edges are validated with
        // 0.2 m substeps, so a few-centimetre steep sliver can sit between samples). Reported, not hidden.
        var snags = new List<string>();

        // Walk along the A* route by sending a direction every tick (what the client does with town-move).
        (TerritoryView? View, string Outcome) WalkTo(TerritoryMap map, PcbDerivedWalkGraph graph, TerritoryExit exit, int maxTicks = 12000)
        {
            var view = presence.View(Career(), tick)!;
            Require(view.TerritoryId == map.TerritoryId, $"Walk started in {view.TerritoryId}, expected {map.TerritoryId}.");
            var feet = new Vector3((float)view.Self.X, (float)view.Self.Y, (float)view.Self.Z);
            var start = graph.FindNode(feet + new Vector3(0, 0.1f, 0));
            Require(start >= 0, $"Start {feet} is not on the walk graph.");
            var goal = -1; var best = float.PositiveInfinity;
            for (var n = 0; n < graph.NodeCount; n++)
            {
                var p = graph.NodePosition(n);
                if (!exit.Contains(p + new Vector3(0, 0.9f, 0))) continue;
                var d = Vector2.DistanceSquared(new(p.X, p.Z), new(exit.Centre.X, exit.Centre.Z));
                if (d < best) { best = d; goal = n; }
            }
            Require(goal >= 0, $"Exit {exit.InstanceId} has no reachable standable cell inside its trigger volume.");
            var nodes = new List<int>();
            Require(graph.TryFindPath(start, goal, new PcbDerivedWalkGraph.PathScratch(), nodes, 400_000), $"No route to exit {exit.InstanceId}.");
            var waypoints = nodes.Select(graph.NodePosition).ToList();
            var index = 0; var lastProgress = tick; var bestRemaining = double.PositiveInfinity;
            var sidestep = 0; var sidestepSide = false; var blockedTicks = 0;
            for (var i = 0; i < maxTicks; i++)
            {
                while (index < waypoints.Count - 1 && Vector2.Distance(new(feet.X, feet.Z), new(waypoints[index].X, waypoints[index].Z)) < 0.12f) index++;
                var target = waypoints[index];
                var dx = target.X - feet.X; var dz = target.Z - feet.Z; var length = MathF.Sqrt(dx * dx + dz * dz);
                if (sidestep > 0)
                {
                    // Like a player nudging off a snag: a short step to the side of the blocked heading, alternating sides.
                    (dx, dz) = sidestepSide ? (-dz, dx) : (dz, -dx);
                    sidestep--;
                }
                if (length > 1e-4f) Require(presence.Move(Career(), dx / length, dz / length, tick), "town-move refused while in town.");
                var previous = feet;
                tick++;
                presence.Tick(tick);
                var next = presence.View(Career(), tick);
                if (next is null) return (null, "left-town");
                if (next.TerritoryId != map.TerritoryId) return (next, "transferred");
                if (next.OccupiedExit is { } occupied && occupied.InstanceId != exit.InstanceId)
                    throw new Exception($"Walk to {exit.InstanceId} entered exit {occupied.InstanceId} first.");
                if (next.OccupiedExit?.Status is not null) return (next, "refused");
                if (next.OccupiedExit is not null && next.OccupiedExit.Action == "unavailable") return (next, "refused");
                feet = new Vector3((float)next.Self.X, (float)next.Self.Y, (float)next.Self.Z);
                view = next;
                if (sidestep == 0 && Vector2.Distance(new(feet.X, feet.Z), new(previous.X, previous.Z)) < 0.005f && ++blockedTicks >= 6)
                {
                    snags.Add($"{map.BgName} ({previous.X:F2},{previous.Y:F2},{previous.Z:F2}) toward exit {exit.InstanceId}");
                    sidestep = 8; sidestepSide = !sidestepSide; blockedTicks = 0;
                }
                else if (sidestep == 0 && Vector2.Distance(new(feet.X, feet.Z), new(previous.X, previous.Z)) >= 0.005f) blockedTicks = 0;
                var remaining = waypoints.Count - index + Vector2.Distance(new(feet.X, feet.Z), new(target.X, target.Z));
                if (remaining < bestRemaining - 0.05) { bestRemaining = remaining; lastProgress = tick; }
                if (tick - lastProgress > 180) throw new Exception($"Stuck walking to {exit.InstanceId} at {feet} (waypoint {index}/{waypoints.Count}: {string.Join(" ", waypoints.Skip(Math.Max(0, index - 2)).Take(5))}).");
            }
            throw new Exception($"Did not reach exit {exit.InstanceId} in {maxTicks} ticks (at {feet}).");
        }
        void ResetToSpawn()
        {
            presence.Leave(characterId);
            if (travel.Present(characterId)) travel.Leave(characterId);
            runs.SaveTownLocation(owner, characterId, new TownLocation(130, spawn.X, spawn.Y, spawn.Z, TownPresence.SpawnFacing));
        }

        Record("town_spawn_is_the_safetown_spawn_mapped_through_the_district_frame", () =>
        {
            var district = territories.UldahDistrict!;
            Require(initial.TerritoryId == 130 && initial.BgName == "w1t1" && initial.Frame == "ffxiv-world-metres-y-up", "Wrong territory view header.");
            Require(Math.Abs(initial.Self.X - (district.Centre.X + TownPresence.SpawnLocal.X)) < 1e-3 &&
                Math.Abs(initial.Self.Z - (district.Centre.Z + TownPresence.SpawnLocal.Z)) < 1e-3, $"Spawn {initial.Self.X},{initial.Self.Z} is not district centre + (0,5).");
            Require(w1t1.Collision.Mover.CanStandAt(new Vector3((float)initial.Self.X, (float)initial.Self.Y, (float)initial.Self.Z)), "Spawn is not standable.");
            Require(initial.Exits.Count == 7 && initial.Speed == CombatWorld.OnFootSpeed && initial.OccupiedExit is null, "Exit list, speed or occupancy wrong at spawn.");
        });

        foreach (var exit in w1t1.Exits.OrderBy(e => e.InstanceId))
        {
            Record($"town_walk_from_spawn_to_130_exit_{exit.InstanceId}_via_town_move", () =>
            {
                ResetToSpawn();
                var before = tick;
                var described = presence.View(Career(), tick)!.Exits.Single(e => e.InstanceId == exit.InstanceId);
                var (view, outcome) = WalkTo(w1t1, graph130, exit);
                var career = Career();
                switch (described.Action)
                {
                    case "transfer":
                        Require(outcome == "transferred" && view!.TerritoryId == exit.DestinationTerritoryId, $"Expected a transfer, got {outcome}.");
                        var pop = territories.Maps[exit.DestinationTerritoryId].Pops[exit.DestinationPopId!.Value];
                        Require(Math.Abs(view!.Self.X - pop.Position.X) < 0.05 && Math.Abs(view!.Self.Z - pop.Position.Z) < 0.05,
                            $"Arrived at {view.Self.X},{view.Self.Z}, not PopRange {exit.DestinationPopId} {pop.Position}.");
                        Require(career.TownLocation?.TerritoryId == exit.DestinationTerritoryId, "Transfer was not persisted.");
                        break;
                    case "field":
                        Require(outcome == "left-town" && travel.Present(characterId), $"Expected field entry, got {outcome}.");
                        var back = w1t1.Pops[exit.ReturnPopId!.Value].Position;
                        Require(career.TownLocation is { TerritoryId: 130 } saved && Math.Abs(saved.X - back.X) < 0.05 && Math.Abs(saved.Z - back.Z) < 0.05,
                            $"Field entry did not keep the return PopRange {exit.ReturnPopId} as the town position.");
                        // Return leg: leaving the field puts the character back on the return PopRange, standing, without re-entering.
                        travel.Leave(characterId);
                        var returned = presence.View(Career(), tick)!;
                        for (var i = 0; i < 30; i++) { tick++; presence.Tick(tick); returned = presence.View(Career(), tick)!; }
                        Require(returned.TerritoryId == 130 && !travel.Present(characterId) && Math.Abs(returned.Self.X - back.X) < 0.05 &&
                            Math.Abs(returned.Self.Z - back.Z) < 0.05 && w1t1.Collision.Mover.CanStandAt(new Vector3((float)returned.Self.X,
                            (float)returned.Self.Y, (float)returned.Self.Z)), $"Field return arrived at {returned.Self.X},{returned.Self.Z} in {returned.TerritoryId}.");
                        break;
                    default:
                        Require(outcome == "refused" && view!.OccupiedExit!.Status == "destination-not-built" && view.TerritoryId == 130,
                            $"Unavailable exit reported {outcome}/{view?.OccupiedExit?.Status}.");
                        break;
                }
                walks.Add(new { exit = exit.InstanceId, action = described.Action, destination = exit.DestinationTerritoryId, ticks = tick - before,
                    seconds = Math.Round((tick - before) / 60.0, 1) });
            });
        }

        Record("town_130_to_131_transfer_and_return_through_paired_pop_ranges", () =>
        {
            ResetToSpawn();
            var outbound = w1t1.Exits.Single(e => e.InstanceId == 2377071);
            var (arrived, outcome) = WalkTo(w1t1, graph130, outbound);
            Require(outcome == "transferred" && arrived!.TerritoryId == 131 && arrived.BgName == "w1t2", $"Outbound transfer failed: {outcome}.");
            var back = w1t2.Exits.FirstOrDefault(e => e.DestinationTerritoryId == 130 && e.DestinationPopId == outbound.ReturnPopId)
                ?? throw new Exception($"No 131 exit leads to 130 PopRange {outbound.ReturnPopId}.");
            var graph131 = w1t2.Collision.BuildWalkGraph([new Vector3((float)arrived!.Self.X, (float)arrived!.Self.Y + 0.5f, (float)arrived!.Self.Z)]);
            var (home, homeOutcome) = WalkTo(w1t2, graph131, back);
            var pop = w1t1.Pops[outbound.ReturnPopId!.Value].Position;
            Require(homeOutcome == "transferred" && home!.TerritoryId == 130 && Math.Abs(home.Self.X - pop.X) < 0.05 && Math.Abs(home.Self.Z - pop.Z) < 0.05,
                $"Return transfer failed: {homeOutcome} at {home?.Self.X},{home?.Self.Z}.");
            walks.Add(new { exit = back.InstanceId, action = "transfer", destination = 130, returnPop = outbound.ReturnPopId });
        });

        object? stationEvidence = null;
        Record("town_stations_are_original_npc_placements_reachable_within_their_radius_and_the_aethernet_moves_between_crystals", () =>
        {
            ResetToSpawn();
            var view = presence.View(Career(), tick)!;
            var expected = new Dictionary<string, int> { ["quest"] = 1001353, ["guild"] = 1001310, ["gear"] = 1004417, ["route"] = 1001978, ["aetheryte"] = 9 };
            Require(view.Stations.Select(s => s.Id).OrderBy(x => x).SequenceEqual(expected.Keys.OrderBy(x => x)),
                "Stations: " + string.Join(",", view.Stations.Select(s => s.Id)));
            var rows = new List<object>();
            foreach (var s in view.Stations)
            {
                Require(s.NpcId == expected[s.Id], $"{s.Id} is {s.NpcId}, expected {expected[s.Id]}.");
                if (s.Id != "aetheryte")
                {
                    var npc = territories.Npcs.Find(130, s.NpcId, s.InstanceId) ?? throw new Exception($"{s.Id}: no placement {s.InstanceId}.");
                    Require(Math.Abs(npc.Position.X - s.Position.X) < 1e-2 && Math.Abs(npc.Position.Z - s.Position.Z) < 1e-2 && npc.Name == s.Name,
                        $"{s.Id}: station is not at the original placement.");
                }
                // Interaction from the reachable side: the nearest walk-graph cell reachable from the spawn lies within the radius.
                var at = new Vector3((float)s.Position.X, (float)s.Position.Y, (float)s.Position.Z);
                var nearest = double.MaxValue; Vector3 cell = default;
                for (var n = 0; n < graph130.NodeCount; n++)
                {
                    var p = graph130.NodePosition(n);
                    var d = Math.Sqrt((p.X - at.X) * (p.X - at.X) + (p.Z - at.Z) * (p.Z - at.Z));
                    if (d < nearest && Math.Abs(p.Y - at.Y) <= StoryBook.VerticalTolerance) { nearest = d; cell = p; }
                }
                Require(nearest <= s.Range, $"{s.Id} ({s.Name}): nearest reachable cell {nearest:F2} m is outside the {s.Range} m radius.");
                rows.Add(new { s.Id, s.NpcId, s.InstanceId, s.Name, s.Title, position = s.Position, s.Yaw, s.Range, nearestReachableCell = Math.Round(nearest, 2),
                    cell = new[] { Math.Round(cell.X, 2), Math.Round(cell.Y, 2), Math.Round(cell.Z, 2) }, s.Functions });
            }
            Require(view.Npcs is { Count: > 0 } && view.Npcs.All(n => n.Id > 0 && n.InstanceId > 0 && n.Distance <= TerritoryNpcs.NearbyRadius && n.Functions is not null),
                $"Nearby NPCs at the spawn: {view.Npcs?.Count ?? 0}.");
            Require(view.Npcs!.All(n => n.LayerClass is not ("festival" or "test" or "opening-only")), "A festival/test/opening-only placement is shown.");
            // Aethernet: from the plaza crystal to the adventurers' guild shard (33) and back.
            var points = territories.Npcs.Aethernet[130];
            var crystal = points.Single(p => p.AetheryteId == 9);
            var refused = false;
            try { presence.Aethernet(Career(), 33, tick); } catch (RuleException e) when (e.Code == "aethernet-not-in-range") { refused = true; }
            Require(refused, "Aethernet worked away from any crystal.");
            presence.Leave(characterId);
            var crystalPop = w1t1.Pops[crystal.PopRangeId].Position;
            runs.SaveTownLocation(owner, characterId, new TownLocation(130, crystalPop.X, crystalPop.Y, crystalPop.Z, 0));
            var atCrystal = presence.View(Career(), tick)!;
            Require(atCrystal.Aethernet!.Single(a => a.AetheryteId == 9).InRange, "The crystal's PopRange is not within its aethernet range.");
            var moved = presence.Aethernet(Career(), 33, tick);
            var shard = points.Single(p => p.AetheryteId == 33);
            Require(moved.Aethernet!.Single(a => a.AetheryteId == 33).InRange, $"Aethernet arrival {moved.Self.X},{moved.Self.Z} is not at shard 33.");
            var questStation = moved.Stations.Single(s => s.Id == "quest");
            var toQuest = Math.Sqrt(Math.Pow(questStation.Position.X - moved.Self.X, 2) + Math.Pow(questStation.Position.Z - moved.Self.Z, 2));
            var back = presence.Aethernet(Career(), 9, tick);
            Require(back.Aethernet!.Single(a => a.AetheryteId == 9).InRange, "Aethernet return did not reach the crystal.");
            stationEvidence = new { stations = rows, nearbyAtSpawn = view.Npcs!.Count, aethernet = points.Select(p => new { p.AetheryteId, p.Name, p.PopRangeId, popPresent = w1t1.Pops.ContainsKey(p.PopRangeId) }),
                shard33ToMomodiMetres = Math.Round(toQuest, 1), spawnToMomodiMetres = Math.Round(Math.Sqrt(Math.Pow(questStation.Position.X - spawn.X, 2) + Math.Pow(questStation.Position.Z - spawn.Z, 2)), 1) };
            ResetToSpawn();
        });
        if (stationEvidence is not null) results.Add(new { name = "town_station_measurements", passed = true, evidence = stationEvidence });

        Record("town_position_persists_across_a_run_service_restart", () =>
        {
            ResetToSpawn();
            presence.View(Career(), tick);
            for (var i = 0; i < 90; i++) { presence.Move(Career(), 0.6, -0.8, tick); tick++; presence.Tick(tick); }
            for (var i = 0; i < 30; i++) { tick++; presence.Tick(tick); presence.View(Career(), tick); }
            var walked = presence.View(Career(), tick)!.Self;
            Require(Math.Abs(walked.Z - spawn.Z) > 3, "The test walk did not move.");
            Require(!walked.Moving, "Still moving after the input expired.");
            var saved = Career().TownLocation;
            Require(saved is { TerritoryId: 130 } && Math.Abs(saved.X - walked.X) < 0.01 && Math.Abs(saved.Z - walked.Z) < 0.01,
                $"Stopping did not persist the position ({saved}).");
            runs.Dispose();
            runs = new RunService(catalog, savePath, CombatCapabilities.Supports);
            presence = new TownPresence(territories, runs, travel) { ClientLoadingHold = false };
            var restored = presence.View(Career(), tick)!;
            Require(restored.TerritoryId == 130 && Math.Abs(restored.Self.X - walked.X) < 0.01 && Math.Abs(restored.Self.Z - walked.Z) < 0.01 &&
                Math.Abs(restored.Self.Facing - walked.Facing) < 1e-3, $"Restart restored {restored.Self.X},{restored.Self.Z} instead of {walked.X},{walked.Z}.");
        });

        runs.Dispose();
        results.Add(new { name = "town_walk_measurements", passed = true, graph130Nodes = graph130.NodeCount, graph130BuildMs = Math.Round(graphMs), walks, snags = snags.Distinct().ToArray() });
        await Task.CompletedTask;
        return results;
    }
}
