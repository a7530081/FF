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
/// In-process checks of the seamless open field (Western Thanalan 140, w1f1): entry by walking into Ul'dah exit 2377075,
/// per-tick territory-move walking on real collision, activation radius, aggro and passive monsters, an in-place fight
/// to a kill with auto-casting and AI companions, the reward paid exactly once, respawn, leash, mount and flight, the
/// exit back to 130, persistence across a RunService restart, snapshot size and tick cost. Ticks are driven manually
/// (60 Hz semantics, no wall clock). Engineering checks only: no rendered client.
/// </summary>
internal static class FieldChecks
{
    public static async Task<List<object>> RunAsync(string project, string scratchDirectory)
    {
        var results = new List<object>();
        var measurements = new JsonObject();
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
        var loadWatch = Stopwatch.StartNew();
        var territories = TerritoryCatalog.Load(project);
        var catalogMs = loadWatch.Elapsed.TotalMilliseconds;
        Directory.CreateDirectory(scratchDirectory);
        var savePath = Path.Combine(scratchDirectory, "field-careers.json");
        // Deferred save mode, as the host runs (Program.cs): tick costs include the real reward/persistence path.
        var runs = new RunService(catalog, savePath, CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
        loadWatch.Restart();
        var fields = new FieldWorlds(territories, runs, catalog, travel, encounters.Equipment, encounters.FieldRoutes) { ClientLoadingHold = false };
        var fieldMs = loadWatch.Elapsed.TotalMilliseconds;
        var presence = new TownPresence(territories, runs, travel, fields) { ClientLoadingHold = false };
        const string owner = "field-owner";
        var characterId = runs.CreateCharacter(new Operation("create-field", owner, "field-thm"), "THM", "野外測試").Career.CharacterId;
        foreach (var (op, item) in new[] { ("starter-eq", "starter.thm.staff") })
        {
            runs.GrantEquipment(new Operation(op, owner, characterId), item);
            runs.Equip(new Operation(op + "-equip", owner, characterId), encounters.Equipment[item]);
        }
        Career Career() => runs.GetCharacter(owner, characterId).Career;
        CharacterView Profile() => runs.GetCharacter(owner, characterId);
        long tick = 1;
        var field = fields.Territories[140];
        var w1t1 = territories.Maps[130];
        var w1f1 = field.Map;
        var townExit = w1t1.Exits.Single(e => e.InstanceId == 2377075);
        var arrivalPop = townExit.DestinationPopId!.Value;

        void Record(string name, Action body)
        {
            try { body(); results.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
            catch (Exception error) { results.Add(new { name, passed = false, error = error.ToString() }); Console.WriteLine("FAIL " + name + " " + error.Message); }
        }
        void Require(bool condition, string message) { if (!condition) throw new Exception(message); }
        FieldWorldView View() => fields.View(Career(), tick) ?? throw new Exception("Not in the field world.");
        void Step(int count = 1) { for (var i = 0; i < count; i++) { tick++; presence.Tick(tick); fields.Tick(tick); } }
        Operation Op(string id) => new(id + "-" + tick, owner, characterId);
        object? Command(string kind, object args)
        {
            if (!fields.Command(Career(), Op(kind), kind, JsonSerializer.SerializeToElement(args), tick, out var result))
                throw new Exception($"{kind} was not handled by the field world.");
            return result;
        }
        // Host restart: persist the field position, flush and close the save, optionally edit the file, reopen and resume.
        void Restart(Action<JsonObject>? edit = null, bool shutdown = true)
        {
            if (shutdown) fields.PersistAll(tick); // AuthorityHost.StopAsync; without it only the saves made while playing count
            runs.Dispose();
            if (edit is not null) EditSave(edit);
            runs = new RunService(catalog, savePath, CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
            fields = new FieldWorlds(territories, runs, catalog, travel, encounters.Equipment, encounters.FieldRoutes) { ClientLoadingHold = false };
            presence = new TownPresence(territories, runs, travel, fields) { ClientLoadingHold = false };
            var resumed = Profile();
            if (fields.ShouldBePresent(resumed)) fields.Resume(resumed, tick);
        }
        void EditSave(Action<JsonObject> edit)
        {
            // Only while the save is closed. Envelope {version, sha256, payload}: payload is the SaveState JSON text, sha256 its upper-case hash.
            var envelope = JsonNode.Parse(File.ReadAllText(savePath))!.AsObject();
            var root = JsonNode.Parse(envelope["payload"]!.GetValue<string>())!.AsObject();
            edit(root["careers"]![characterId]!.AsObject());
            var payload = root.ToJsonString();
            envelope["payload"] = payload;
            envelope["sha256"] = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(payload)));
            File.WriteAllText(savePath, envelope.ToJsonString());
        }
        Vector3 Feet() { var s = View().Self; return new Vector3((float)s.X, (float)s.Y, (float)s.Z); }
        static float Planar(Vector3 a, Vector3 b) => MathF.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z));

        // Walk with per-tick territory-move input along an A* route over a locally flooded graph (what a client does).
        (bool Arrived, int Ticks, int Snags) WalkTo(Vector3 goal, int maxTicks, float tolerance = 0.6f)
        {
            var start = Feet();
            var graph = PcbDerivedWalkGraph.Flood(w1f1.Collision.Mover, [start + new Vector3(0, 0.5f, 0), goal + new Vector3(0, 0.5f, 0)], out var nodes,
                maxRadius: Planar(start, goal) * 0.6f + 20);
            var path = new List<int>();
            if (nodes[0] < 0 || nodes[1] < 0 || !graph.TryFindPath(nodes[0], nodes[1], new PcbDerivedWalkGraph.PathScratch(), path, 400_000))
                throw new Exception($"No route from {start} to {goal}.");
            var points = path.Select(graph.NodePosition).ToList();
            var index = 0; var snags = 0; var still = 0;
            for (var i = 0; i < maxTicks; i++)
            {
                if (!fields.Present(characterId)) return (true, i, snags); // walked through an exit
                var feet = Feet();
                if (Planar(feet, goal) < tolerance) return (true, i, snags);
                while (index < points.Count - 1 && Planar(feet, points[index]) < 0.15f) index++;
                var target = points[index];
                var d = new Vector2(target.X - feet.X, target.Z - feet.Z);
                if (d.Length() > 1e-4f) { d = Vector2.Normalize(d); Command("territory-move", new { x = d.X, z = d.Y }); }
                Step();
                if (!fields.Present(characterId)) return (true, i, snags);
                if (Planar(Feet(), feet) < 0.005f) { if (++still == 6) snags++; } else still = 0;
            }
            return (false, maxTicks, snags);
        }

        Record("field_data_loads_ambient_placements_pops_and_music", () =>
        {
            Require(field.Spawns.Count >= 380, $"Only {field.Spawns.Count} ambient placements loaded.");
            Require(field.Spawns.All(s => s.Name.Length > 0 && s.BNpcNameId > 0), "A placement lacks its BNpcName.");
            Require(field.Spawns.Where(s => s.BNpcNameId is 49 or 262).All(s => s.StatSource.StartsWith("reviewed", StringComparison.Ordinal)),
                "Ladybug/chipmunk placements do not reuse the reviewed field-hunt definitions.");
            Require(field.GroundedPops.ContainsKey(arrivalPop), $"Arrival PopRange {arrivalPop} has no floor.");
            Require(field.MusicRanges.Count > 0 && field.BaseSituation > 0, "No music ranges.");
            measurements["load"] = new JsonObject
            {
                ["territoryCatalogMs"] = Math.Round(catalogMs), ["packLoadMs"] = Math.Round(territories.FieldLoadTime.TotalMilliseconds),
                ["fieldDataMs"] = Math.Round(fieldMs), ["w1f1Triangles"] = w1f1.Collision.World.TriangleCount,
                ["placements"] = field.Spawns.Count, ["reviewedStatPlacements"] = field.Spawns.Count(s => s.StatSource != FieldMonsterRules.Rule),
                ["groundedPops"] = field.GroundedPops.Count, ["pops"] = w1f1.Pops.Count, ["musicRanges"] = field.MusicRanges.Count,
                ["issues"] = new JsonArray(fields.Issues.Select(i => (JsonNode)JsonValue.Create(i)!).ToArray()),
            };
        });

        Record("field_entry_by_walking_into_uldah_exit_2377075_arrives_at_the_paired_140_poprange", () =>
        {
            // Stand 6 m outside the exit (inside town) and walk into it with town-move.
            var centre = townExit.Centre;
            var graph = PcbDerivedWalkGraph.Flood(w1t1.Collision.Mover, [centre + new Vector3(0, 1f, 0)], out _, maxRadius: 14);
            var inside = -1; var outside = -1; var best = float.MaxValue;
            for (var n = 0; n < graph.NodeCount; n++)
            {
                var p = graph.NodePosition(n);
                if (townExit.Contains(p + new Vector3(0, 0.9f, 0))) { if (inside < 0) inside = n; continue; }
                var d = MathF.Abs(Planar(p, centre) - 9);
                if (d < best && graph.FindNode(p) == n) { best = d; outside = n; }
            }
            Require(inside >= 0 && outside >= 0, "No standable cells in/around the exit.");
            var from = graph.NodePosition(outside);
            runs.SaveTownLocation(owner, characterId, new TownLocation(130, from.X, from.Y, from.Z, 0));
            presence.Leave(characterId);
            var town = presence.View(Career(), tick)!;
            Require(town.Exits.Single(e => e.InstanceId == 2377075).Action == "territory", "Exit 2377075 is not a field-world exit.");
            var path = new List<int>();
            Require(graph.TryFindPath(outside, inside, new PcbDerivedWalkGraph.PathScratch(), path), "No route into the exit.");
            var points = path.Select(graph.NodePosition).ToList();
            var index = 0;
            for (var i = 0; i < 1200 && !fields.Present(characterId); i++)
            {
                var view = presence.View(Career(), tick);
                if (view is null) break;
                var feet = new Vector3((float)view.Self.X, (float)view.Self.Y, (float)view.Self.Z);
                while (index < points.Count - 1 && Planar(feet, points[index]) < 0.15f) index++;
                var d = Vector2.Normalize(new Vector2(points[index].X - feet.X, points[index].Z - feet.Z) + new Vector2(1e-6f, 0));
                presence.Move(Career(), d.X, d.Y, tick);
                Step();
            }
            Require(fields.Present(characterId), "Walking into the exit did not enter the field world.");
            var arrived = View();
            var pop = field.GroundedPops[arrivalPop];
            Require(arrived.TerritoryId == 140 && Planar(Feet(), pop) < 0.05f, $"Arrived at {Feet()}, not PopRange {arrivalPop} {pop}.");
            Require(Profile().Run is { Mode: RunMode.Field, Phase: RunPhase.Active }, "No active field run.");
            Require(Career().TownLocation is { TerritoryId: 140 }, "The field position was not persisted.");
            Require(arrived.Companions.Count == 3, $"Expected 3 AI companions, got {arrived.Companions.Count}.");
            Require(presence.View(Career(), tick) is null, "Town presence still exists while in the field.");
        });

        Record("field_objective_roam_filters_live_placements", () =>
        {
            string? Pick(IReadOnlySet<int>? wanted = null, string? skip = null) =>
                fields.NearestIdleMonster(characterId, 0, 10000, 10000, id => id == skip, wanted)?.Id;
            var target = new HashSet<int> { 262 };
            var empty = new HashSet<int>();
            var id = Pick(target) ?? throw new InvalidOperationException("No 262 placement in 140.");
            Require(field.Spawns.Any(x => x.Id == id && x.BNpcNameId == 262), "Picked an unrelated placement.");
            Require(fields.IsRoamTarget(characterId, id, target) && !fields.IsRoamTarget(characterId, id, empty),
                "The walk should end when the objective is complete.");
            Require(Pick(target, id) != id && Pick(empty) is null && Pick(new HashSet<int> { -1 }) is null,
                "Skipped, empty or missing objectives must not fall back to nearest.");
            Require(Pick() is not null, "Legacy search should still see monsters.");
        });

        Record("field_long_walk_on_real_collision_with_per_tick_territory_move", () =>
        {
            var start = Feet();
            var ladybug = field.Spawns.Where(s => s.BNpcNameId == 49).OrderBy(s => Planar(s.Home, start)).First();
            var goal = ladybug.Home + Vector3.Normalize(new Vector3(start.X - ladybug.Home.X, 0, start.Z - ladybug.Home.Z)) * 8;
            goal = FieldTerritory.Stand(w1f1.Collision, goal + new Vector3(0, 1, 0)) ?? goal;
            var watch = Stopwatch.StartNew();
            var (arrived, ticks, snags) = WalkTo(goal, 60 * 60);
            Require(arrived, $"Did not arrive (at {Feet()}, goal {goal}).");
            var companions = View().Companions;
            Require(companions.All(c => Planar(new Vector3((float)c.X, (float)c.Y, (float)c.Z), Feet()) < 8), "Companions did not keep up.");
            measurements["longWalk"] = new JsonObject { ["metres"] = Math.Round(Planar(start, goal), 1), ["ticks"] = ticks, ["snags"] = snags,
                ["wallMs"] = Math.Round(watch.Elapsed.TotalMilliseconds) };
        });

        // One in-place fight to the kill, observed through the session's combat events.
        (int HumanDamage, int CompanionDamage, float Drift, double Seconds, JsonObject Actions) Fight(string targetId)
        {
            var world = fields.WorldOf(characterId);
            var companionIds = fields.CompanionIds(characterId);
            long seen = world.LastEventSequence; var events = new List<CombatEvent>();
            int human = 0, companion = 0; var drift = 0f; var feetBefore = Feet(); var start = tick;
            var actions = new JsonObject();
            Command("territory-target", new { targetId });
            Require(View().InCombat, "Targeting with auto-battle on did not engage.");
            for (var i = 0; i < 60 * 90 && View().InCombat; i++)
            {
                Step();
                world.EventsSince(seen, events);
                foreach (var e in events)
                {
                    seen = e.Sequence;
                    if (e.TargetId != targetId || e.Kind is not ("damage" or "cast-started" or "cast-completed")) continue;
                    var who = e.ActorId == characterId ? "player" : companionIds.Contains(e.ActorId) ? "companion" : "other";
                    var key = who + ":" + e.Kind;
                    actions[key] = (actions[key]?.GetValue<int>() ?? 0) + (e.Kind == "damage" ? e.Amount : 1);
                    if (e.Kind == "damage" && who == "player") human += e.Amount;
                    if (e.Kind == "damage" && who == "companion") companion += e.Amount;
                }
                drift = Math.Max(drift, Planar(Feet(), feetBefore));
            }
            Require(!View().InCombat, "The fight did not end in 90 s.");
            return (human, companion, drift, (tick - start) / 60.0, actions);
        }

        Record("field_passive_monster_does_not_aggro_and_targeting_it_fights_in_place_to_a_kill_with_auto_cast_and_companions", () =>
        {
            var target = View().Monsters.Where(m => m.BNpcNameId == 49 && m.State is "idle" or "roaming").OrderBy(m => Planar(new((float)m.X, (float)m.Y, (float)m.Z), Feet())).First();
            // Stand right next to it for 3 s: passive, no fight.
            fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, new Vector3((float)target.X + 2, (float)target.Y + 1, (float)target.Z))!.Value);
            Step(180);
            Require(!View().InCombat, "A passive monster started a fight.");
            // Solo first (companions dismissed, a remembered setting): the human's own auto-casting must kill it.
            Command("territory-companions", new { enabled = false });
            Require(View().Companions.Count == 0 && !Career().FieldCompanions, "Companions were not dismissed.");
            var before = Profile();
            var beforeCareer = before.Career.Progress[catalog.ProgressionTrack("THM")];
            int notifications=0;
            var previousListener=fields.KillListener;
            fields.KillListener=(owner,id,key,record)=>
            {
                if(record.MonsterId==target.Id) notifications++;
                previousListener?.Invoke(owner,id,key,record);
            };
            var solo = Fight(target.Id);
            Require(notifications==1,"A real defeat must publish one kill.");
            var after = View();
            var kill = after.RecentKills.LastOrDefault();
            Require(kill is not null && kill.MonsterId == target.Id && kill.BNpcNameId == 49 && kill.TerritoryId == 140 && kill.Name == target.Name,
                "No kill event with BNpcName, TC name and territory.");
            Require(fields.MonsterState_(characterId, target.Id) == "Dead", "Killed monster is not dead.");
            Require(solo.HumanDamage > 0, "The auto-casting player dealt no damage.");
            Require(solo.Drift < 0.5f, $"The player was moved {solo.Drift:F2} m (no teleport, no arena hand-off).");
            var run = Profile().Run!;
            var progress = Profile().Career.Progress[catalog.ProgressionTrack("THM")];
            var careerGain = (progress.Level - beforeCareer.Level) * 100 + progress.Experience - beforeCareer.Experience;
            Require(careerGain == FieldMonsterRules.CareerExperience, $"Career XP gained {careerGain}, expected {FieldMonsterRules.CareerExperience} once.");
            Require(run.Level * 1000 + run.Experience != before.Run!.Level * 1000 + before.Run.Experience, "Run XP did not change.");
            // Ticking on does not pay again.
            Step(120);
            var again = Profile().Career.Progress[catalog.ProgressionTrack("THM")];
            Require(again.Level == progress.Level && again.Experience == progress.Experience, "The kill was paid twice.");
            // Respawn: 15 s pop interval for this group.
            Step(60 * 16);
            Require(fields.MonsterState_(characterId, target.Id) == "Idle" && View().Monsters.Any(m => m.Id == target.Id && m.Generation == 1),
                "The monster did not respawn after its pop interval.");
            // Exercise the same removal path as the first Madison departure, on a synthetic
            // field session so the same placement can respawn for the next generation.
            var recent=View().RecentKills.Count;
            var published=fields.KillEvents.Count;
            var beforeRetreat=Profile().Run!;
            fields.RetreatForCheck(characterId,target.Id,tick);
            fields.KillListener=previousListener;
            Require(fields.RetreatedIds.Contains(target.Id) && fields.MonsterState_(characterId,target.Id)=="Dead",
                "Retreat did not retire the placement.");
            Require(notifications==1 && fields.KillEvents.Count==published && View().RecentKills.Count==recent,
                "Retreat published a kill.");
            var afterRetreat=Profile();
            var still=afterRetreat.Career.Progress[catalog.ProgressionTrack("THM")];
            Require(still.Level==again.Level && still.Experience==again.Experience &&
                afterRetreat.Run!.Level==beforeRetreat.Level && afterRetreat.Run.Experience==beforeRetreat.Experience,
                "Retreat paid experience.");
            // Companions back (remembered): they come with the same auto-casting and assist in the next fight.
            Command("territory-companions", new { enabled = true });
            Step(2);
            Require(View().Companions.Count == 3 && Career().FieldCompanions, "Companions did not return.");
            var next = View().Monsters.Where(m => m.Aggro == "passive" && m.State is "idle" or "roaming" && m.Id != target.Id)
                .OrderBy(m => Planar(new((float)m.X, (float)m.Y, (float)m.Z), Feet())).First();
            fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, new Vector3((float)next.X + 2, (float)next.Y + 1, (float)next.Z))!.Value);
            Step(30);
            var party = Fight(next.Id);
            // field-companion-hold-v1: companions join after the player's first hit; a first hit that kills leaves them nothing.
            Require(party.CompanionDamage > 0 || party.HumanDamage > 0 && party.Actions["companion:cast-started"] is null,
                "No AI companion damaged the monster although the player's first hit did not end the fight.");
            Require(party.Drift < 0.5f, $"The player was moved {party.Drift:F2} m in the party fight.");
            measurements["fight"] = new JsonObject {
                ["solo"] = new JsonObject { ["monster"] = target.Id, ["bnpcName"] = 49, ["seconds"] = Math.Round(solo.Seconds, 1), ["actionsOnTarget"] = solo.Actions },
                ["party"] = new JsonObject { ["monster"] = next.Id, ["bnpcName"] = next.BNpcNameId, ["level"] = next.Level, ["seconds"] = Math.Round(party.Seconds, 1), ["actionsOnTarget"] = party.Actions },
                ["careerXpPerKill"] = careerGain, ["runLevel"] = run.Level, ["pendingChoices"] = run.PendingChoices };
            Step(60 * 4);
        });

        Record("field_auto_engage_first_tick_repeatability", () =>
        {
            // Repeated engagements with companions on: on the first tick after targeting the auto-casting player should
            // be casting at the target. When it is not, the reason a manual cast would get is recorded (diagnostic).
            var rows = new JsonArray(); var notCasting = 0; var runsDone = 0;
            var world = fields.WorldOf(characterId);
            for (var attempt = 0; attempt < 40 && runsDone < 20; attempt++)
            {
                var candidate = View().Monsters.Where(m => m.Aggro == "passive" && m.State is "idle" or "roaming")
                    .OrderBy(m => Planar(new((float)m.X, (float)m.Y, (float)m.Z), Feet())).FirstOrDefault();
                if (candidate is null) { Step(60 * 5); continue; }
                var stand = FieldTerritory.Stand(w1f1.Collision, new Vector3((float)candidate.X + 3, (float)candidate.Y + 1, (float)candidate.Z));
                if (stand is null) { Step(60); continue; }
                fields.Teleport(characterId, stand.Value);
                Step(20);
                if (View().Monsters.FirstOrDefault(m => m.Id == candidate.Id) is not { State: "idle" or "roaming" } fresh) continue;
                long seen = world.LastEventSequence; var events = new List<CombatEvent>();
                Command("territory-target", new { targetId = fresh.Id });
                Step();
                var me = fields.Combat(characterId)!.Actors.Single(a => a.Id == characterId);
                string? reason = null;
                if (me.Cast?.TargetId != fresh.Id)
                {
                    notCasting++;
                    var enemy = fields.Combat(characterId)!.Enemies.FirstOrDefault(e => e.Id == fresh.Id);
                    reason = enemy is null ? "enemy-gone" : $"hp={enemy.Health} next={me.NextCastAt} tick={fields.Combat(characterId)!.Tick} cast={me.Cast?.AbilityId}->{me.Cast?.TargetId} target={me.TargetId}";
                }
                var ticks = 1; string? killer = null;
                for (; ticks < 60 * 60 && View().InCombat; ticks++)
                {
                    Step();
                    world.EventsSince(seen, events);
                    foreach (var e in events) { seen = e.Sequence; if (e.Kind == "damage" && e.TargetId == fresh.Id) killer = e.ActorId == characterId ? "player" : "companion"; }
                }
                rows.Add(new JsonObject { ["monster"] = fresh.Id, ["bnpcName"] = fresh.BNpcNameId, ["fightTicks"] = ticks, ["lastHit"] = killer, ["firstTickNotCasting"] = reason });
                runsDone++;
                Step(60 * 4);
            }
            measurements["engageRepeatability"] = new JsonObject { ["engagements"] = runsDone, ["firstTickNotCasting"] = notCasting, ["rows"] = rows };
            Require(runsDone >= 10, $"Only {runsDone} engagements ran.");
        });

        Record("field_vision_monster_aggroes_leashes_and_returns_and_hearing_monster_aggroes", () =>
        {
            var vision = field.Spawns.First(s => s.Aggro == "vision" && s.Level <= 13 && s.SightRange > 0);
            var front = vision.Home + new Vector3((float)Math.Sin(vision.Facing), 0, (float)Math.Cos(vision.Facing)) * (float)(vision.SightRange * 0.5);
            fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, front + new Vector3(0, 2, 0)) ?? throw new Exception("No floor in front of the vision monster."));
            Step(30);
            Require(fields.MonsterState_(characterId, vision.Id) == "Engaged", $"Vision monster {vision.Id} ({vision.Name} Lv{vision.Level}) did not aggro in front.");
            // Run away beyond the leash: it returns home at full health.
            var away = Vector3.Normalize(new Vector3(front.X - vision.Home.X, 0, front.Z - vision.Home.Z));
            var far = FieldTerritory.Stand(w1f1.Collision, vision.Home + away * (float)(vision.LeashRange + 25) + new Vector3(0, 10, 0), 30, 60);
            Require(far is not null, "No floor beyond the leash.");
            fields.Teleport(characterId, far!.Value);
            for (var i = 0; i < 60 * 40 && fields.MonsterState_(characterId, vision.Id) == "Engaged"; i++) Step();
            Require(fields.MonsterState_(characterId, vision.Id) is "Returning" or "Idle", "The monster did not leash.");
            fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, vision.Home + away * 30 + new Vector3(0, 5, 0), 20, 40)!.Value);
            for (var i = 0; i < 60 * 30 && fields.MonsterState_(characterId, vision.Id) != "Idle"; i++) Step();
            Require(fields.MonsterState_(characterId, vision.Id) == "Idle" && Planar(fields.MonsterPosition(characterId, vision.Id)!.Value, vision.Home) < 1,
                "The leashed monster did not return home.");
            Step(60 * 3);
            for (var i = 0; i < 60 * 60 && View().InCombat; i++) Step();
            // An idle one: an earlier fight may have killed the first hearing placement (respawn pending).
            var hearing = field.Spawns.First(s => s.Aggro == "hearing" && s.Level <= 10 && s.HearingRange > 0 && fields.MonsterState_(characterId, s.Id) == "Idle");
            var near = FieldTerritory.Stand(w1f1.Collision, hearing.Home + new Vector3(-(float)(hearing.HearingRange * 0.4), 2, 0)) ?? throw new Exception("No floor near the hearing monster.");
            fields.Teleport(characterId, near);
            Step(30);
            Require(fields.MonsterState_(characterId, hearing.Id) == "Engaged", $"Hearing monster {hearing.Id} (Lv{hearing.Level}, {hearing.HearingRange} m) did not aggro behind/at range: state {fields.MonsterState_(characterId, hearing.Id)}, player Lv{Profile().Career.Progress[catalog.ProgressionTrack("THM")].Level}, in combat {View().InCombat}.");
            measurements["aggro"] = new JsonObject { ["vision"] = $"{vision.Id} {vision.Name} Lv{vision.Level} sight {vision.SightRange} m", ["hearing"] = $"{hearing.Id} Lv{hearing.Level} {hearing.HearingRange} m",
                ["leash"] = vision.LeashRange };
            // Finish this fight so later checks start out of combat.
            for (var i = 0; i < 60 * 120 && View().InCombat; i++) Step();
            Require(!View().InCombat, "The hearing fight did not end.");
            Step(60 * 6);
        });

        Record("field_companion_hold_rule_before_after_and_party_fight_without_a_player_cast", () =>
        {
            // Project balance "field-companion-hold-v1": the same fights with the rule off (before) and on (after).
            var world = fields.WorldOf(characterId);
            var companionIds = fields.CompanionIds(characterId);
            JsonObject Observe(string label, bool rule, bool autoBattle, bool aggro)
            {
                fields.CompanionHold = rule;
                Command("territory-auto", new { enabled = autoBattle });
                var spawn = field.Spawns.Where(s => (aggro ? (s.Aggro == "vision" && s.SightRange > 0 || s.Aggro == "hearing" && s.HearingRange > 0) && s.Level <= 10 : s.Aggro == "passive" && s.Level <= 2) &&
                        fields.MonsterState_(characterId, s.Id) == "Idle")
                    .OrderBy(s => Planar(s.Home, Feet())).FirstOrDefault() ?? throw new Exception("No idle candidate for " + label);
                var at = aggro && spawn.Aggro == "hearing" ? spawn.Home + new Vector3((float)(spawn.HearingRange * 0.4), 0, 0)
                    : aggro ? spawn.Home + new Vector3((float)Math.Sin(spawn.Facing), 0, (float)Math.Cos(spawn.Facing)) * (float)(spawn.SightRange * 0.5)
                    : spawn.Home + new Vector3(3, 0, 0);
                // Events are read from before the teleport: with the rule off, an aggro fight can start and end within the settle ticks.
                long seen = world.LastEventSequence; var events = new List<CombatEvent>();
                fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, at + new Vector3(0, 2, 0)) ?? throw new Exception("No floor for " + label));
                Step(2);
                var targeted = aggro ? null : Command("territory-target", new { targetId = spawn.Id });
                // Targeting engages at once (auto-battle on): the fight starts at this tick (a pre-rule party can end it within one tick).
                var start = tick; long? playerFirst = null, companionFirst = null, engagedAt = aggro ? null : View().InCombat ? tick : null;
                int human = 0, companion = 0, playerCasts = 0; string? lastHit = null, openedBy = null;
                for (var i = 0; i < 60 * 120 && (engagedAt is null ? i < 60 * 5 : View().InCombat); i++)
                {
                    Step();
                    if (engagedAt is null && View().InCombat) engagedAt = tick;
                    openedBy ??= fields.CompanionsOpenedBy(characterId);
                    world.EventsSince(seen, events);
                    foreach (var e in events)
                    {
                        seen = e.Sequence;
                        if (e.ActorId == characterId && e.Kind == "cast-started") playerCasts++;
                        if (e.Kind != "damage" || e.TargetId != spawn.Id) continue;
                        engagedAt ??= tick; // a fight can start and end between two InCombat samples
                        if (e.ActorId == characterId) { human += e.Amount; playerFirst ??= tick; lastHit = "player"; }
                        else if (companionIds.Contains(e.ActorId)) { companion += e.Amount; companionFirst ??= tick; lastHit = "companion"; }
                    }
                }
                Require(engagedAt is not null, $"{label}: {spawn.Id} never engaged (target reply {JsonSerializer.Serialize(targeted)}, autoBattle {Career().AutoBattle}, " +
                    $"state {fields.MonsterState_(characterId, spawn.Id)}, distance {Planar(fields.MonsterPosition(characterId, spawn.Id) ?? spawn.Home, Feet()):F1} m).");
                Require(!View().InCombat, $"{label}: the fight did not end in 120 s.");
                double? S(long? t) => t is { } v ? Math.Round((v - engagedAt!.Value) / 60.0, 2) : null;
                var row = new JsonObject
                {
                    ["rule"] = rule ? FieldWorlds.CompanionHoldRule : "off", ["autoBattle"] = autoBattle, ["start"] = aggro ? spawn.Aggro + "-aggro" : "player-target",
                    ["monster"] = spawn.Id, ["name"] = spawn.Name, ["bnpcName"] = spawn.BNpcNameId, ["level"] = spawn.Level,
                    ["fightSeconds"] = S(tick), ["playerFirstHitSeconds"] = S(playerFirst), ["companionFirstHitSeconds"] = S(companionFirst),
                    ["playerDamage"] = human, ["companionDamage"] = companion, ["playerCastsStarted"] = playerCasts, ["lastHit"] = lastHit,
                    ["companionsOpenedBy"] = openedBy, ["state"] = fields.MonsterState_(characterId, spawn.Id),
                };
                Step(60 * 6);
                return row;
            }
            try
            {
                var beforeTarget = Observe("before/target", false, true, false);
                var afterTarget = Observe("after/target", true, true, false);
                var beforeIdle = Observe("before/no-cast", false, false, true);
                var afterIdle = Observe("after/no-cast", true, false, true);
                measurements["companionHold"] = new JsonObject
                {
                    ["rule"] = FieldWorlds.CompanionHoldRule, ["holdSeconds"] = FieldWorlds.CompanionHoldSeconds, ["openBelowHealth"] = FieldWorlds.CompanionHoldHealthFraction,
                    ["beforeTarget"] = beforeTarget, ["afterTarget"] = afterTarget, ["beforeNoPlayerCast"] = beforeIdle, ["afterNoPlayerCast"] = afterIdle,
                };
                Require(afterTarget["playerDamage"]!.GetValue<int>() > 0, "With the rule on, the targeting player dealt no damage.");
                var pf = afterTarget["playerFirstHitSeconds"]?.GetValue<double>(); var cf = afterTarget["companionFirstHitSeconds"]?.GetValue<double>();
                Require(cf is null || pf is not null && pf <= cf, $"With the rule on, a companion hit first ({cf} s vs player {pf} s).");
                // Party fight without any player cast: it exists (vision aggro), and with the rule it still ends.
                Require(beforeIdle["playerCastsStarted"]!.GetValue<int>() == 0 && afterIdle["playerCastsStarted"]!.GetValue<int>() == 0, "The player cast with auto-battle off.");
                Require(afterIdle["companionsOpenedBy"]?.GetValue<string>() is "player-hurt" or "companion-hurt" or "hold-timeout",
                    $"Companions joined the no-cast fight for '{afterIdle["companionsOpenedBy"]}'.");
                Require(afterIdle["companionDamage"]!.GetValue<int>() > 0 && afterIdle["lastHit"]?.GetValue<string>() == "companion",
                    "With the rule on and no player cast, the companions did not finish the fight.");
            }
            finally
            {
                fields.CompanionHold = true;
                Step(); // a new tick: the op id is kind-tick, and a failure can come right after an auto toggle
                Command("territory-auto", new { enabled = true });
            }
        });

        Record("field_activation_radius_limits_simulated_monsters", () =>
        {
            var empty = field.Spawns.Select(s => s.Home).ToArray();
            // A point 150 m from every placement (search the arrival area outward).
            Vector3? quiet = null;
            foreach (var pop in field.GroundedPops.Values)
                if (empty.All(h => Planar(h, pop) > FieldWorlds.ActivationRadius + 10)) { quiet = pop; break; }
            Require(quiet is not null, "No PopRange away from monsters.");
            fields.Teleport(characterId, quiet!.Value);
            Step(2);
            Require(View().Counts.Active == 0 && View().Monsters.Count == 0, $"{View().Counts.Active} monsters active far from every placement.");
            var dense = field.Spawns.OrderByDescending(s => field.Spawns.Count(o => Planar(o.Home, s.Home) <= FieldWorlds.ActivationRadius)).First();
            fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, dense.Home + new Vector3(0, 2, 0))!.Value);
            Step(2);
            var counts = View().Counts;
            Require(counts.Active > 0 && counts.Active < counts.Placements, $"Activation counts {counts}.");
            measurements["activation"] = new JsonObject { ["densestPlacement"] = dense.Id, ["activeThere"] = counts.Active, ["placements"] = counts.Placements };
        });

        Record("field_regional_graph_reseeds_for_a_requester_outside_a_pocket_flood", () =>
        {
            // regional-graph-seeds-v2: the first request of a 141 tile comes from QB18's old adapted start, a closed pocket; the
            // golem's home in the same tile must still get a graph that contains it (a second seed), and the pocket keeps its own.
            var w1f2 = territories.AllMaps.First(m => m.TerritoryId == 141).Collision;
            var regions = new RegionalWalkGraphs(w1f2);
            var pocket = FieldTerritory.Stand(w1f2, new Vector3(-242.393f, -28.995f, 116.577f))!.Value;
            var home = FieldTerritory.Stand(w1f2, new Vector3(-232.358f, -28.995f, 123.158f), 1.5f, 6f)!.Value;
            Require(RegionalWalkGraphs.Tile(pocket) == RegionalWalkGraphs.Tile(home), "The fixture points are not in one tile.");
            regions.Prewarm(pocket); regions.WaitIdle(TimeSpan.FromSeconds(120));
            var first = regions.For(pocket);
            var beforeHome = regions.For(home); // outside the pocket flood: starts the second seed
            regions.WaitIdle(TimeSpan.FromSeconds(120));
            var second = regions.For(home);
            bool In(Reimagined.Geometry.PcbDerivedWalkGraph? g, Vector3 p) => g is not null && PcbCombatGeometry.NearestNode(g, p, RegionalWalkGraphs.ContainRadius) >= 0;
            measurements["regionalReseed"] = new JsonObject { ["pocketNodes"] = first?.NodeCount, ["homeNodes"] = second?.NodeCount, ["extraSeeds"] = regions.ExtraSeeds,
                ["builtTiles"] = regions.Built, ["pocketGraphHasHome"] = In(first, home), ["beforeHomeContainsHome"] = In(beforeHome, home) };
            Require(In(first, pocket) && !In(first, home) && !In(beforeHome, home) && In(second, home) && regions.ExtraSeeds == 1 && In(regions.For(pocket), pocket),
                "The tile did not re-seed for the golem home: " + measurements["regionalReseed"]!.ToJsonString());
        });

        Record("field_snapshot_size_and_tick_cost", () =>
        {
            // The densest spot: every monster within 70 m is in the snapshot.
            var dense = field.Spawns.OrderByDescending(s => field.Spawns.Count(o => Planar(o.Home, s.Home) <= FieldWorlds.InterestRadius)).First();
            fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, dense.Home + new Vector3(3, 2, 0))!.Value);
            Command("territory-auto", new { enabled = true });
            Step(10);
            var view = View();
            var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
            options.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
            var worldBytes = JsonSerializer.SerializeToUtf8Bytes(view, options).Length;
            var state = new ServerState(Profile(), "field", null, fields.Combat(characterId), fields.Members(characterId), null, tick, World: view);
            var stateBytes = JsonSerializer.SerializeToUtf8Bytes(state, options).Length;
            // Regional walk graphs first (background worker): the 3x3 tiles around the densest spot, so the fight below
            // measures AI routing on real graphs instead of the straight-move fallback.
            var buildWatch = Stopwatch.StartNew();
            for (var dz = -1; dz <= 1; dz++) for (var dx = -1; dx <= 1; dx++)
                field.Regions.Prewarm(FieldTerritory.Stand(w1f1.Collision, dense.Home + new Vector3(dx * RegionalWalkGraphs.TileSize, 8, dz * RegionalWalkGraphs.TileSize), 10, 40) ?? dense.Home);
            field.Regions.WaitIdle(TimeSpan.FromSeconds(180));
            measurements["regionalGraphs"] = new JsonObject { ["built"] = field.Regions.Built, ["ready"] = field.Regions.Ready,
                ["discardedIsolatedSeeds"] = field.Regions.Discarded, ["meanBuildMs"] = field.Regions.Built == 0 ? 0 : Math.Round(field.Regions.TotalBuildMs / field.Regions.Built),
                ["maxBuildMs"] = Math.Round(field.Regions.MaxBuildMs), ["maxNodes"] = field.Regions.MaxNodes, ["wallMsFor3x3"] = Math.Round(buildWatch.Elapsed.TotalMilliseconds) };
            // Tick cost: this session (1 human + 3 companions) idling at the densest spot, then fighting there with monsters
            // pulled from 8-25 m away (they chase on the regional graphs; companions route on them too).
            var world = fields.WorldOf(characterId);
            var samples = new List<double>();
            for (var i = 0; i < 600; i++) { var t = Stopwatch.GetTimestamp(); tick++; fields.Tick(tick); samples.Add(Stopwatch.GetElapsedTime(t).TotalMilliseconds); }
            var idle = samples.ToArray();
            samples.Clear();
            var searchesBefore = world.PathSearches;
            foreach (var m in View().Monsters.Where(m => m.State is "idle" or "roaming")
                         .Select(m => (m, d: Planar(new((float)m.X, (float)m.Y, (float)m.Z), Feet()))).Where(x => x.d is > 8 and < 25)
                         .OrderByDescending(x => x.d).Take(6).Select(x => x.m))
                Command("territory-target", new { targetId = m.Id });
            var engaged = View().Counts.Engaged;
            for (var i = 0; i < 900; i++) { var t = Stopwatch.GetTimestamp(); tick++; fields.Tick(tick); samples.Add(Stopwatch.GetElapsedTime(t).TotalMilliseconds); }
            var fighting = samples.ToArray();
            var searches = world.PathSearches - searchesBefore;
            var fightingView = View();
            var fightingBytes = JsonSerializer.SerializeToUtf8Bytes(new ServerState(Profile(), "field", null, fields.Combat(characterId),
                fields.Members(characterId), null, tick, World: fightingView), options).Length;
            JsonObject Stats(double[] v) { var s = v.Order().ToArray(); return new JsonObject { ["meanMs"] = Math.Round(v.Average(), 4),
                ["p99Ms"] = Math.Round(s[(int)(s.Length * 0.99)], 4), ["maxMs"] = Math.Round(s[^1], 4) }; }
            measurements["snapshot"] = new JsonObject { ["visibleMonsters"] = view.Monsters.Count, ["activeMonsters"] = view.Counts.Active,
                ["worldViewBytes"] = worldBytes, ["serverStateBytes"] = stateBytes, ["serverStateBytesFighting"] = fightingBytes,
                ["engagedWhileFighting"] = engaged };
            measurements["tick"] = new JsonObject { ["idle"] = Stats(idle), ["fighting"] = Stats(fighting), ["engaged"] = engaged,
                ["pathSearchesWhileFighting"] = searches, ["regionalGraphsReady"] = field.Regions.Ready };
            Require(view.Monsters.Count >= 10, $"Only {view.Monsters.Count} monsters visible at the densest spot.");
            Require(worldBytes < 64 * 1024, $"World view is {worldBytes} bytes.");
            Require(fighting.Average() < 2 && idle.Average() < 2, $"Mean tick {idle.Average():F3}/{fighting.Average():F3} ms exceeds 2 ms.");
            for (var i = 0; i < 60 * 180 && View().InCombat; i++) Step();
            Step(60 * 6);
        });

        Record("field_mount_ground_speed_and_bounded_flight", () =>
        {
            Restart(career =>
            {
                var done = career["mainScenario"]!["completedQuestIds"]!.AsArray();
                foreach (var quest in new[] { 66049, 70058 }) if (!done.Any(n => n!.GetValue<int>() == quest)) done.Add(quest);
            });
            var start = field.GroundedPops[arrivalPop];
            fields.Teleport(characterId, start);
            Step(5);
            Require(!View().InCombat, "In combat before mounting.");
            Command("territory-mount", new { mountId = 15 });
            Step(travel.Book.CallCast100ms * 6 + 2);
            Require(View().Self.Movement == "mount" && View().Self.MountId == 15, $"Not mounted ({View().Self.Movement}).");
            var a = Feet();
            for (var i = 0; i < 60; i++) { Command("territory-move", new { x = -1, z = 0 }); Step(); }
            var mounted = Planar(Feet(), a);
            Require(mounted > 4.0 && mounted <= 6.05, $"Mounted 1 s covered {mounted:F2} m (tier 0 is 6.0 m/s).");
            Require(View().Companions.All(c => c.Riding), "Companions are not riding along.");
            Command("jump", new { automaticTakeoff = true });
            for (var i = 0; i < 120; i++) { Command("territory-move", new { x = 0, z = 0, y = 1 }); Step(); }
            var flying = View().Self;
            Require(flying.Movement == "flight" && flying.Altitude > 5 && flying.Altitude <= FieldWorlds.MaxAltitude + 1e-6, $"Flight altitude {flying.Altitude}.");
            var groundUnder = w1f1.Collision.World.TryGetGround((float)flying.X, (float)flying.Z, (float)(flying.Y + flying.Altitude), -1000, 0.5f, out var g, out _) ? g : float.NaN;
            Require(flying.Y + flying.Altitude >= groundUnder, "Flying below the ground.");
            var b = Feet();
            for (var i = 0; i < 60; i++) { Command("territory-move", new { x = 0, z = 1 }); Step(); }
            Require(Planar(Feet(), b) <= 9.05 && Planar(Feet(), b) > 3, $"Flight 1 s covered {Planar(Feet(), b):F2} m.");
            for (var i = 0; i < 240 && View().Self.Altitude > 0; i++) { Command("territory-move", new { x = 0, z = 0, y = -1 }); Step(); }
            Require(View().Self.Altitude == 0, "Did not land.");
            Command("territory-dismount", new { });
            Step();
            Require(View().Self.Movement == "foot", "Still mounted.");
            measurements["mount"] = new JsonObject { ["groundMetresPerSecond"] = Math.Round(mounted, 2), ["flightAltitude"] = flying.Altitude };
        });

        Record("field_exit_2369965_returns_to_130_poprange_and_town_presence", () =>
        {
            var exit = w1f1.Exits.Single(e => e.DestinationTerritoryId == 130);
            var graph = PcbDerivedWalkGraph.Flood(w1f1.Collision.Mover, [exit.Centre + new Vector3(0, 1, 0)], out _, maxRadius: 16);
            var inside = Enumerable.Range(0, graph.NodeCount).FirstOrDefault(n => exit.Contains(graph.NodePosition(n) + new Vector3(0, 0.9f, 0)), -1);
            var outside = Enumerable.Range(0, graph.NodeCount).Where(n => !exit.Contains(graph.NodePosition(n) + new Vector3(0, 0.9f, 0)))
                .OrderBy(n => MathF.Abs(Planar(graph.NodePosition(n), exit.Centre) - 10)).First();
            Require(inside >= 0, "No standable cell inside the 140 exit.");
            fields.Teleport(characterId, graph.NodePosition(outside));
            Step(2);
            var (arrived, _, _) = WalkTo(graph.NodePosition(inside), 60 * 30, 0.3f);
            for (var i = 0; i < 10 && fields.Present(characterId); i++) Step();
            Require(!fields.Present(characterId), "Walking into exit 2369965 did not leave the field.");
            var career = Career();
            var pop = w1t1.Pops[exit.DestinationPopId!.Value].Position;
            Require(career.TownLocation is { TerritoryId: 130 } at && Math.Abs(at.X - pop.X) < 0.5 && Math.Abs(at.Z - pop.Z) < 0.5,
                $"Town location {career.TownLocation} is not PopRange {exit.DestinationPopId}.");
            Require(Profile().Run is null, "The field run is still active after leaving.");
            var town = presence.View(career, tick);
            Require(town is { TerritoryId: 130 }, "No town presence after the exit.");
            _ = arrived;
        });

        Record("field_position_and_run_persist_across_a_run_service_restart", () =>
        {
            presence.Leave(characterId);
            fields.EnterAtArrival(Career(), 140, tick, null);
            Require(fields.Present(characterId), "Did not re-enter.");
            var runId = Profile().Run!.Id;
            for (var i = 0; i < 90; i++) { Command("territory-move", new { x = -0.7, z = 0.7 }); Step(); }
            Step(30);
            var walked = Feet();
            Require(Career().TownLocation is { TerritoryId: 140 } saved && Math.Abs(saved.X - walked.X) < 0.05, "Stopping did not persist the field position.");
            Restart(shutdown: false);
            Require(fields.Present(characterId), "After restart the character was not resumed in the field.");
            Require(Planar(Feet(), walked) < 0.05f && Profile().Run!.Id == runId, $"Restart resumed at {Feet()} run {Profile().Run?.Id}, expected {walked} {runId}.");
            Require(View().Companions.Count == 3, "Companions did not return after restart.");
        });

        Record("field_ten_level_gap_suppresses_aggro", () =>
        {
            var vision = field.Spawns.Where(s => s.Aggro == "vision" && s.SightRange > 0).OrderBy(s => s.Level).First();
            Command("territory-leave", new { });
            Require(!fields.Present(characterId), "Did not leave the field.");
            for (var i = 0; i < 60 && runs.PermanentLevel(Career(), "THM") < vision.Level + 10; i++)
                runs.GrantCareerExperience(new Operation("gap-xp-" + i, owner, characterId), "THM", 5000);
            var level = runs.PermanentLevel(Career(), "THM");
            Require(level >= vision.Level + 10, $"Could not raise the player to Lv{vision.Level + 10} (Lv{level}).");
            presence.Leave(characterId);
            fields.EnterAtArrival(Career(), 140, tick, null);
            var front = vision.Home + new Vector3((float)Math.Sin(vision.Facing), 0, (float)Math.Cos(vision.Facing)) * (float)(vision.SightRange * 0.4);
            fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, front + new Vector3(0, 2, 0)) ?? throw new Exception("No floor in front."));
            Step(120);
            Require(fields.MonsterState_(characterId, vision.Id) == "Idle", $"Lv{vision.Level} {vision.Id} aggroed a Lv{level} player.");
            measurements["levelGap"] = new JsonObject { ["monster"] = vision.Id, ["monsterLevel"] = vision.Level, ["playerLevel"] = level, ["sight"] = vision.SightRange };
        });

        Record("field_engaged_monster_that_survives_attacks_the_party", () =>
        {
            // Client run 2026-12-05: an engaged Lv1 monster (星點栗鼠) never attacked in a 30 s party fight. Here the player
            // engages without casting (auto-battle off, companions off), so the monster survives; it must deal damage.
            Command("territory-auto", new { enabled = false });
            Command("territory-companions", new { enabled = false });
            var world = fields.WorldOf(characterId);
            var report = new JsonArray();
            try
            {
            // The nearest idle passive placement of BNpcName 262 (the client's case) and of one other passive BNpcName.
            var picks = new[] { 262 }.Concat(field.Spawns.Where(s => s.Aggro == "passive" && s.BNpcNameId != 262).Select(s => s.BNpcNameId).Distinct().Take(1)).ToArray();
            foreach (var nameId in picks)
            {
                var spawn = field.Spawns.Where(s => s.BNpcNameId == nameId && s.Aggro == "passive" && fields.MonsterState_(characterId, s.Id) == "Idle")
                    .OrderBy(s => Planar(s.Home, Feet())).FirstOrDefault();
                if (spawn is null) { report.Add(new JsonObject { ["bnpcName"] = nameId, ["note"] = "no idle placement" }); continue; }
                fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, spawn.Home + new Vector3(2, 1, 0)) ?? throw new Exception("No floor near " + spawn.Id));
                Step(5);
                var monster = View().Monsters.Single(m => m.Id == spawn.Id);
                long seen = world.LastEventSequence; var events = new List<CombatEvent>();
                Command("territory-engage", new { targetId = monster.Id });
                Require(View().InCombat, $"territory-engage did not engage {monster.Id}.");
                long? firstHit = null; var kinds = new SortedSet<string>(StringComparer.Ordinal); var dealt = 0;
                for (var i = 0; i < 60 * 15 && firstHit is null; i++)
                {
                    Step();
                    world.EventsSince(seen, events);
                    foreach (var e in events)
                    {
                        seen = e.Sequence;
                        if (e.ActorId == monster.Id || e.TargetId == monster.Id) kinds.Add(e.Kind);
                        if (e.ActorId == monster.Id && e.Kind == "enemy-hit" && e.TargetId == characterId && e.Amount > 0) { firstHit ??= i; dealt += e.Amount; }
                    }
                }
                report.Add(new JsonObject { ["monster"] = monster.Id, ["bnpcName"] = nameId, ["level"] = monster.Level,
                    ["firstHitSeconds"] = firstHit is { } f ? Math.Round(f / 60.0, 2) : null, ["damage"] = dealt,
                    ["eventKinds"] = string.Join(",", kinds) });
                Require(firstHit is not null, $"{monster.Id} (BNpcName {nameId}) engaged for 15 s and never damaged the player; events: {string.Join(",", kinds)}.");
                Command("territory-auto", new { enabled = true });
                Step();
                for (var i = 0; i < 60 * 30 && View().InCombat; i++) Step();
                Command("territory-auto", new { enabled = false });
                Step(60 * 4);
            }
            }
            finally
            {
                measurements["monsterAttacks"] = report;
                Step();
                Command("territory-auto", new { enabled = true });
                Command("territory-companions", new { enabled = true });
                Step(2);
            }
        });

        Record("field_client_loading_hold_drops_carried_moves_and_refuses_fights_until_ready", () =>
        {
            fields.ClientLoadingHold = true;
            try
            {
                Command("territory-leave", new { });
                presence.Leave(characterId);
                fields.EnterAtArrival(Career(), 140, tick, null);
                var arrival = Feet();
                Require(View().Self.Loading, "No loading hold after entry.");
                Command("territory-move", new { x = -1, z = 0 }); // a move carried over from the town
                Step(30);
                Require(Planar(Feet(), arrival) < 0.01f, $"A carried move walked {Planar(Feet(), arrival):F2} m during loading.");
                var refused = false;
                try { Command("territory-engage", new { }); } catch (RuleException e) when (e.Code == "field-loading") { refused = true; }
                Require(refused, "Fighting was allowed during loading.");
                Command("territory-ready", new { });
                Require(!View().Self.Loading, "territory-ready did not end the hold.");
                Command("territory-move", new { x = -1, z = 0 });
                Step(30);
                Require(Planar(Feet(), arrival) > 0.5f, "Movement did not work after territory-ready.");
                // Timeout without a ready command.
                Command("territory-leave", new { });
                presence.Leave(characterId);
                fields.EnterAtArrival(Career(), 140, tick, null);
                Step(FieldWorlds.LoadingHoldTicks + 1);
                Require(!View().Self.Loading, "The loading hold did not time out.");
                measurements["loadingHold"] = new JsonObject { ["ticks"] = FieldWorlds.LoadingHoldTicks, ["carriedMoveMetres"] = 0 };
            }
            finally { fields.ClientLoadingHold = false; }
        });

        Record("field_job_quest_practice_counts_from_the_players_own_field_hits", () =>
        {
            // Same wiring as AuthorityHost (fields.PracticeListener -> RunService.RecordPracticeHit).
            fields.PracticeListener = (o, c, r, cast) => runs.RecordPracticeHit(o, c, r, cast, "field");
            const int questId = 65883; // THM class quest with an adapted 3-hit practice (job-quests.json)
            for (var guard = 0; guard < 6 && !Career().JobQuests.ContainsKey(questId); guard++)
            {
                var offer = runs.JobQuestState(Career()).Offers.FirstOrDefault(o => o.JobId == "THM")
                    ?? throw new Exception("No THM class quest offered on the way to " + questId);
                runs.InteractJobQuest(Op("jq-" + offer.QuestId), offer.Issuer.Id);
                if (Career().JobQuests[offer.QuestId].Status == "ready")
                    runs.InteractJobQuest(Op("jq-turn-in-" + offer.QuestId), catalog.JobQuests.Single(q => q.QuestId == offer.QuestId).Receiver.Id, offer.QuestId);
            }
            Require(Career().JobQuests.GetValueOrDefault(questId)?.Status == "active", "The practice quest was not accepted in the field.");
            var fights = 0;
            for (; fights < 8 && Career().JobQuests[questId].Status == "active"; fights++)
            {
                var monster = View().Monsters.Where(m => m.Aggro == "passive" && m.State is "idle" or "roaming")
                    .OrderBy(m => Planar(new((float)m.X, (float)m.Y, (float)m.Z), Feet())).First();
                fields.Teleport(characterId, FieldTerritory.Stand(w1f1.Collision, new Vector3((float)monster.X + 2, (float)monster.Y + 1, (float)monster.Z))!.Value);
                Step(10);
                Fight(monster.Id);
            }
            var progress = Career().JobQuests[questId];
            Require(progress.Status == "ready" && progress.Actions >= catalog.JobQuests.Single(q => q.QuestId == questId).RequiredActions, $"Practice after {fights} field fights: {progress.Status} {progress.Actions}.");
            measurements["fieldPractice"] = new JsonObject { ["questId"] = questId, ["fights"] = fights, ["actions"] = progress.Actions };
        });

        Record("field_141_central_thanalan_exits_both_ways_140_141_130", () =>
        {
            // 141 (w1f2) is served with collision, music and its original exits; it has no monster spawn data yet.
            Require(fields.Territories.TryGetValue(141, out var central), "141 is not served.");
            var w1f2 = central!.Map;
            int Here() => fields.Present(characterId) ? fields.TerritoryOf(characterId) ?? -1 : presence.View(Career(), tick)?.TerritoryId ?? -1;
            Vector3 HereFeet()
            {
                if (fields.Present(characterId)) return Feet();
                var self = presence.View(Career(), tick)!.Self; return new Vector3((float)self.X, (float)self.Y, (float)self.Z);
            }
            var hops = new JsonArray();
            // Stand ~9 m outside the exit, then walk into its volume with per-tick move input (town-move or territory-move).
            void Through(TerritoryMap map, TerritoryExit exit)
            {
                var from = Here();
                var graph = PcbDerivedWalkGraph.Flood(map.Collision.Mover, [exit.Centre + new Vector3(0, 1, 0)], out _, maxRadius: 18);
                var inside = Enumerable.Range(0, graph.NodeCount).FirstOrDefault(n => exit.Contains(graph.NodePosition(n) + new Vector3(0, 0.9f, 0)), -1);
                Require(inside >= 0, $"No standable cell inside exit {exit.InstanceId} of {map.TerritoryId}.");
                var outside = Enumerable.Range(0, graph.NodeCount).Where(n => !exit.Contains(graph.NodePosition(n) + new Vector3(0, 0.9f, 0)))
                    .OrderBy(n => MathF.Abs(Planar(graph.NodePosition(n), exit.Centre) - 9)).First();
                var start = graph.NodePosition(outside);
                if (fields.Present(characterId)) fields.Teleport(characterId, start);
                else { runs.SaveTownLocation(owner, characterId, new TownLocation(map.TerritoryId, start.X, start.Y, start.Z, 0)); presence.Leave(characterId); presence.View(Career(), tick); }
                Step(2);
                var path = new List<int>();
                Require(graph.TryFindPath(graph.FindNode(HereFeet()) is var n0 && n0 >= 0 ? n0 : outside, inside, new PcbDerivedWalkGraph.PathScratch(), path), $"No route into exit {exit.InstanceId}.");
                var points = path.Select(graph.NodePosition).ToList();
                var index = 0;
                for (var i = 0; i < 60 * 40 && Here() == from; i++)
                {
                    var feet = HereFeet();
                    while (index < points.Count - 1 && Planar(feet, points[index]) < 0.15f) index++;
                    var d = Vector2.Normalize(new Vector2(points[index].X - feet.X, points[index].Z - feet.Z) + new Vector2(1e-6f, 0));
                    if (fields.Present(characterId)) Command("territory-move", new { x = d.X, z = d.Y });
                    else presence.Move(Career(), d.X, d.Y, tick);
                    Step();
                }
                Step(3);
                var to = Here();
                hops.Add(new JsonObject { ["from"] = from, ["exit"] = exit.InstanceId, ["to"] = to, ["expected"] = exit.DestinationTerritoryId });
                Require(to == exit.DestinationTerritoryId, $"Exit {exit.InstanceId} of {from} led to {to}, expected {exit.DestinationTerritoryId}.");
            }
            Require(fields.Present(characterId) && fields.TerritoryOf(characterId) == 140, "Not in 140 at the start.");
            Through(w1f1, w1f1.Exits.First(e => e.DestinationTerritoryId == 141));
            // 141 spawns exist since 2026-12-05 (w1f2 spawns.json, Sapphire 620aed1 placements, TC names): monsters are listed by distance.
            Require(View().Companions.Count == 3, "141 visit: companions missing.");
            Require(fields.Territories[141].Spawns.Count > 0 && View().Monsters.All(m => fields.Territories[141].Spawns.Any(s => s.Id == m.Id)),
                $"141 visit: {fields.Territories[141].Spawns.Count} placements loaded, {View().Monsters.Count} listed; a listed monster is not a 141 placement.");
            var toTown = w1f2.Exits.FirstOrDefault(e => e.DestinationTerritoryId == 130) ?? throw new Exception("141 has no exit to 130.");
            Through(w1f2, toTown);
            Through(w1t1, w1t1.Exits.First(e => e.DestinationTerritoryId == 141));
            Through(w1f2, w1f2.Exits.First(e => e.DestinationTerritoryId == 140));
            measurements["territory141"] = new JsonObject
            {
                ["placements"] = central.Spawns.Count, ["musicRanges"] = central.MusicRanges.Count, ["groundedPops"] = central.GroundedPops.Count,
                ["exits"] = new JsonArray(w1f2.Exits.Select(e => (JsonNode)$"{e.InstanceId}->{e.DestinationTerritoryId}").ToArray()),
                ["hops"] = hops, ["missing"] = "monster spawn data (state/conversion-cache/territories/w1f2 has no spawns)",
            };
        });

        runs.Dispose();
        results.Add(new { name = "field_measurements", passed = true, measurements = JsonNode.Parse(measurements.ToJsonString()) });
        await Task.CompletedTask;
        return results;
    }
}
