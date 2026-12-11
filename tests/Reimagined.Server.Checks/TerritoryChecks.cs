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
/// In-process checks of data-driven territory serving and travel (2026-12-05): every pack in data/territories/served-index.json
/// is served without per-territory code (lazy collision), a pack with no code reference (s1t1 128) is entered and described,
/// an exit walk between two newly served fields (141 -> 145, per-tick territory-move on original collision), teleport
/// (attune flag, fee rule, gil refusal), the Ul'dah airship desk (lift 131095, then warp 131102 to Limsa 128: the 66064
/// pass and the 120 gil fare) and the settle after stopping mid-descent. Seeded values (gil, an active or completed quest)
/// are written into the scratch save before the services open and are labelled "seeded". Engineering evidence only.
/// </summary>
internal static class TerritoryChecks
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
        var watch = Stopwatch.StartNew();
        var territories = TerritoryCatalog.Load(project, eager: false);
        var catalogMs = watch.Elapsed.TotalMilliseconds;
        var loadedAfterLoad = territories.CollisionsLoaded;
        Directory.CreateDirectory(scratchDirectory);
        var savePath = Path.Combine(scratchDirectory, "territory-careers.json");
        const string owner = "territory-owner";

        // Characters are created first, then the closed scratch save is edited (seeded gil / quest state), then reopened.
        var runs = new RunService(catalog, savePath, CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
        string Create(string id, string name) => runs.CreateCharacter(new Operation("create-" + id, owner, id), "THM", name).Career.CharacterId;
        var walker = Create("terr-walk", "區域測試");
        var tele = Create("terr-tele", "傳送測試");
        var broke = Create("terr-broke", "無錢測試");
        var pass = Create("terr-pass", "登艇證測試");
        var fare = Create("terr-fare", "船費測試");
        runs.Dispose();
        {
            var envelope = JsonNode.Parse(File.ReadAllText(savePath))!.AsObject();
            var root = JsonNode.Parse(envelope["payload"]!.GetValue<string>())!.AsObject();
            var careers = root["careers"]!.AsObject();
            careers[tele]!["gil"] = 5000;                                       // seeded
            careers[broke]!["gil"] = 0;                                         // seeded
            careers[pass]!["gil"] = 0;                                          // seeded
            careers[pass]!["story"]!["active"]!["66064"] = new JsonObject();    // seeded: 66064 accepted (Raubahn's airship pass)
            careers[fare]!["gil"] = 50;                                         // seeded (raised to 500 below)
            careers[fare]!["mainScenario"]!["completedQuestIds"]!.AsArray().Add(66043); // seeded: WarpCondition 9 any-of
            var payload = root.ToJsonString();
            envelope["payload"] = payload;
            envelope["sha256"] = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(payload)));
            File.WriteAllText(savePath, envelope.ToJsonString());
        }
        runs = new RunService(catalog, savePath, CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
        var fields = new FieldWorlds(territories, runs, catalog, travel, encounters.Equipment, encounters.FieldRoutes) { ClientLoadingHold = false };
        var presence = new TownPresence(territories, runs, travel, fields) { ClientLoadingHold = false };
        // What the host constructs at startup (Program.cs order): the story host resolves kill bindings and places.
        watch.Restart();
        var story = new StoryQuestHost(project, territories, fields, presence, runs);
        var hostStartup = new JsonObject { ["catalogLoadMs"] = Math.Round(catalogMs), ["storyHostMs"] = Math.Round(watch.Elapsed.TotalMilliseconds),
            ["collisionsLoadedAfterHostStart"] = territories.CollisionsLoaded, ["fieldsLoadedAfterHostStart"] = fields.FieldsLoaded,
            ["workingSetMb"] = Environment.WorkingSet >> 20, ["note"] = "same process as other checks; working set includes them" };
        measurements["hostStartup"] = hostStartup;
        long tick = 1;

        void Record(string name, Action body)
        {
            try { body(); results.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
            catch (Exception error) { results.Add(new { name, passed = false, error = error.ToString() }); Console.WriteLine("FAIL " + name + " " + error.Message); }
        }
        void Require(bool condition, string message) { if (!condition) throw new Exception(message); }
        static float Planar(Vector3 a, Vector3 b) => MathF.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z));
        Career CareerOf(string id) => runs.GetCharacter(owner, id).Career;
        void Step(int count = 1) { for (var i = 0; i < count; i++) { tick++; presence.Tick(tick); fields.Tick(tick); } }
        Operation Op(string id, string character) => new(id + "-" + character + "-" + tick, owner, character);
        string? Refusal(Action body) { try { body(); return null; } catch (RuleException error) { return error.Code; } }
        int Here(string id) => fields.Present(id) ? fields.TerritoryOf(id) ?? -1 : presence.View(CareerOf(id), tick)?.TerritoryId ?? -1;
        Vector3 Feet(string id)
        {
            if (fields.Present(id)) { var s = fields.View(CareerOf(id), tick)!.Self; return new Vector3((float)s.X, (float)s.Y, (float)s.Z); }
            var self = presence.View(CareerOf(id), tick)!.Self; return new Vector3((float)self.X, (float)self.Y, (float)self.Z);
        }
        // Labelled placement (the same one TownChecks/FieldChecks use): a saved town location, then the presence is rebuilt.
        void PlaceInTown(string id, int territory, Vector3 at)
        {
            if (fields.Present(id)) fields.Leave(id, "check-placement", tick);
            presence.Leave(id); // persists the old position first, so the placement is saved after it
            runs.SaveTownLocation(owner, id, new TownLocation(territory, at.X, at.Y, at.Z, 0));
            Require(presence.View(CareerOf(id), tick)?.TerritoryId == territory, $"{id} not placed in {territory}.");
        }
        // Per-tick move input along an A* route over a locally flooded walk graph (what a client does).
        void WalkTo(string id, TerritoryMap map, Vector3 goal, float within, int radius = 40)
        {
            var start = Feet(id);
            var graph = PcbDerivedWalkGraph.Flood(map.Collision.Mover, [start + new Vector3(0, 0.5f, 0), goal + new Vector3(0, 0.5f, 0)], out _, maxRadius: radius);
            var a = graph.FindNode(start); var b = graph.FindNode(goal);
            Require(a >= 0 && b >= 0, $"walk graph of {map.TerritoryId} has no node at the start or goal.");
            var path = new List<int>();
            Require(graph.TryFindPath(a, b, new PcbDerivedWalkGraph.PathScratch(), path), $"no route in {map.TerritoryId} to {goal}.");
            var points = path.Select(graph.NodePosition).Append(goal).ToList();
            var index = 0;
            for (var i = 0; i < 60 * 60 && Planar(Feet(id), goal) > within; i++)
            {
                var feet = Feet(id);
                while (index < points.Count - 1 && Planar(feet, points[index]) < 0.15f) index++;
                var d = Vector2.Normalize(new Vector2(points[index].X - feet.X, points[index].Z - feet.Z) + new Vector2(1e-6f, 0));
                presence.Move(CareerOf(id), d.X, d.Y, tick);
                Step();
            }
            presence.Move(CareerOf(id), 0, 0, tick);
            Step(3);
            Require(Planar(Feet(id), goal) <= within + 0.3f, $"walk ended {Planar(Feet(id), goal):0.00} m from the goal in {map.TerritoryId}.");
        }

        // Stand ~9 m outside an exit, then walk into its volume with per-tick input (town-move or territory-move).
        int WalkThrough(string id, TerritoryMap map, TerritoryExit exit)
        {
            var graph = PcbDerivedWalkGraph.Flood(map.Collision.Mover, [exit.Centre + new Vector3(0, 1, 0)], out _, maxRadius: 18);
            var inside = Enumerable.Range(0, graph.NodeCount).FirstOrDefault(n => exit.Contains(graph.NodePosition(n) + new Vector3(0, 0.9f, 0)), -1);
            Require(inside >= 0, $"no standable cell inside exit {exit.InstanceId} of {map.TerritoryId}");
            var outside = Enumerable.Range(0, graph.NodeCount).Where(n => !exit.Contains(graph.NodePosition(n) + new Vector3(0, 0.9f, 0)))
                .OrderBy(n => MathF.Abs(Planar(graph.NodePosition(n), exit.Centre) - 9)).First();
            if (map.Kind == "field") Require(fields.TerritoryOf(id) == map.TerritoryId, $"not in the field {map.TerritoryId} for its exit walk");
            if (map.Kind == "field") fields.Teleport(id, graph.NodePosition(outside));
            else PlaceInTown(id, map.TerritoryId, graph.NodePosition(outside));
            Step(2);
            var from = Here(id);
            Require(from == map.TerritoryId, $"start of the exit walk is in {from}, not {map.TerritoryId}");
            var path = new List<int>();
            Require(graph.TryFindPath(graph.FindNode(Feet(id)) is var n0 && n0 >= 0 ? n0 : outside, inside, new PcbDerivedWalkGraph.PathScratch(), path), "no route into the exit");
            var points = path.Select(graph.NodePosition).ToList();
            var index = 0; var ticks = 0;
            for (; ticks < 60 * 40 && Here(id) == from; ticks++)
            {
                var feet = Feet(id);
                while (index < points.Count - 1 && Planar(feet, points[index]) < 0.15f) index++;
                var d = Vector2.Normalize(new Vector2(points[index].X - feet.X, points[index].Z - feet.Z) + new Vector2(1e-6f, 0));
                if (fields.Present(id))
                    fields.Command(CareerOf(id), Op("move", id), "territory-move", JsonSerializer.SerializeToElement(new { x = d.X, z = d.Y }), tick, out _);
                else presence.Move(CareerOf(id), d.X, d.Y, tick);
                Step();
            }
            Step(3);
            Require(Here(id) == exit.DestinationTerritoryId, $"exit {exit.InstanceId} of {from} led to {Here(id)}, expected {exit.DestinationTerritoryId}");
            return ticks;
        }

        // ---------------------------------------------------------------- served purely from data
        Record("territory_every_indexed_pack_is_served_from_data_lazily", () =>
        {
            using var index = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, TerritoryCatalog.ServedIndexPath)));
            var served = index.RootElement.GetProperty("territories").EnumerateObject().Select(p => p.Value)
                .Where(p => p.GetProperty("served").ValueKind == JsonValueKind.String)
                .ToDictionary(p => p.GetProperty("territoryId").GetInt32(), p => p.GetProperty("served").GetString()!);
            var maps = territories.AllMaps.ToDictionary(m => m.TerritoryId);
            Require(served.Count >= 32, $"served index lists {served.Count} packs (expected the 32 built town/field/indoor packs).");
            var missing = served.Keys.Where(id => !maps.ContainsKey(id)).ToArray();
            Require(missing.Length == 0, "indexed packs not served: " + string.Join(",", missing));
            var wrongKind = served.Where(kv => maps[kv.Key].Kind != kv.Value).Select(kv => $"{kv.Key}:{maps[kv.Key].Kind}!={kv.Value}").ToArray();
            Require(wrongKind.Length == 0, "kind mismatch: " + string.Join(",", wrongKind));
            Require(maps.Keys.All(served.ContainsKey), "a served map is not in the index.");
            Require(loadedAfterLoad == 0, $"{loadedAfterLoad} collisions loaded by Load (expected lazy).");
            var allExits = territories.AllMaps.SelectMany(m => m.Exits).ToArray();
            var linked = allExits.Where(e => maps.ContainsKey(e.DestinationTerritoryId)).ToArray();
            measurements["served"] = new JsonObject
            {
                ["maps"] = maps.Count, ["towns"] = maps.Values.Count(m => m.Kind == "town"), ["indoor"] = maps.Values.Count(m => m.Kind == "indoor"),
                ["fields"] = maps.Values.Count(m => m.Kind == "field"), ["catalogLoadMs"] = Math.Round(catalogMs),
                ["collisionsLoadedAfterLoad"] = loadedAfterLoad, ["exits"] = allExits.Length, ["exitsLinked"] = linked.Length,
                ["withDefects"] = new JsonArray(maps.Values.Where(m => m.Defects.Count > 0).OrderBy(m => m.TerritoryId)
                    .Select(m => (JsonNode)$"{m.TerritoryId} {m.BgName}: {string.Join("; ", m.Defects)}").ToArray()),
                ["issues"] = new JsonArray(territories.Issues.Select(i => (JsonNode)i).ToArray()),
            };
        });

        // E26-opening: the opening territories 181 / 182 / 183 are never part of Load (the shared catalog above has none of them: every served map
        // is in the index); only RegisterOpening (the OF_OPENING=1 original-client host) adds them, on a catalog of its own.
        Record("territory_opening_maps_exist_only_after_register_opening", () =>
        {
            Require(new[] { 181, 182, 183 }.All(id => territories.Map(id) is null) && territories.OpeningCities.Count == 0, "Load served an opening territory.");
            using var data = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/opening/territories.json")));
            var towns = data.RootElement.GetProperty("towns").EnumerateArray().ToArray();
            Require(towns.Length == 3, $"opening data lists {towns.Length} towns.");
            var own = TerritoryCatalog.Load(project, eager: false);
            Require(own.Map(182) is null, "a fresh catalog serves 182 before RegisterOpening.");
            var measured = new JsonArray();
            foreach (var town in towns)
            {
                int opening = town.GetProperty("openingTerritory").GetInt32(), city = town.GetProperty("cityTerritory").GetInt32();
                var bg = town.GetProperty("bg").GetString()!;
                Require(own.RegisterOpening(opening, city), $"RegisterOpening({opening},{city}) refused: {string.Join("; ", own.Issues.TakeLast(1))}");
                Require(own.RegisterOpening(opening, city), $"RegisterOpening({opening},{city}) is not idempotent.");
                var o = own.Maps[opening]; var c = own.Maps[city];
                Require(o.Kind == "opening" && c.Kind == "town" && o.TerritoryId == opening, $"{opening}: kind {o.Kind}, city kind {c.Kind}");
                Require(o.BgName == bg && o.BgName == c.BgName && o.BgPath == c.BgPath && o.CityId == c.CityId, $"{opening}: bg {o.BgName} vs city {c.BgName}");
                Require(o.Exits.Count == 0 && c.Exits.Count > 0, $"{opening}: {o.Exits.Count} exits (city {c.Exits.Count}); an opening map must have none.");
                Require(o.Pops.Count == c.Pops.Count && o.Pops.Count > 0, $"{opening}: pops {o.Pops.Count} vs {c.Pops.Count}");
                Require(own.OpeningCities[opening] == city, $"{opening}: OpeningCities");
                Require(own.AllMaps.First(m => m.BgName == bg).TerritoryId == city, $"{bg}: the first map of the bg is no longer the city.");
                Require(own.Maps.Values.Where(m => m.Kind == "town" && m.CityId == c.CityId).All(m => m.TerritoryId != opening), $"{opening} is listed as a town.");
                Require(ReferenceEquals(o.Collision, c.Collision), $"{opening}: collision pack is not shared with {city}.");
                // start point of a new character (label INFERRED): standable on the pack's collision, close to the data point
                var p = town.GetProperty("start").GetProperty("position").EnumerateArray().Select(v => v.GetSingle()).ToArray();
                var at = new Vector3(p[0], p[1], p[2]);
                var stand = FieldTerritory.Stand(o.Collision, at + new Vector3(0, 1, 0));
                Require(stand is { } st && Planar(st, at) < 2f && Math.Abs(st.Y - at.Y) < 2f, $"{opening}: start point {at} is not standable (nearest floor {stand}).");
                var npc = town.GetProperty("start").GetProperty("offerNpc").GetProperty("position").EnumerateArray().Select(v => v.GetSingle()).ToArray();
                Require(Planar(at, new Vector3(npc[0], npc[1], npc[2])) < 15f, $"{opening}: start point is not near the first-quest NPC.");
                measured.Add(new JsonObject { ["opening"] = opening, ["city"] = city, ["bg"] = bg, ["start"] = at.ToString(), ["floor"] = stand!.Value.ToString(),
                    ["planarToFloor"] = Math.Round(Planar(stand.Value, at), 3), ["planarToOfferNpc"] = Math.Round(Planar(at, new Vector3(npc[0], npc[1], npc[2])), 2) });
            }
            Require(!own.RegisterOpening(130, 132), "an id that is already a served map was registered as opening.");
            Require(!own.RegisterOpening(999, 140), "a field was accepted as the city of an opening territory.");
            Require(!own.RegisterOpening(182, 132), "182 was re-registered under another city.");
            Require(own.Maps.Count == territories.Maps.Count + 3 && own.FieldMaps.Count == territories.FieldMaps.Count, "RegisterOpening changed other maps.");
            measurements["opening"] = measured;
        });

        Record("territory_pack_without_code_reference_is_entered_and_described", () =>
        {
            // Limsa Lominsa Upper Decks 128 (s1t1): no code names it; it is served because the index lists it.
            var result = presence.Travel.Go(Op("go-128", walker), 128, tick, false);
            Step(2);
            var view = presence.View(CareerOf(walker), tick) ?? throw new Exception("no town view in 128");
            Require(view.TerritoryId == 128 && view.Kind == "town" && view.Bg.EndsWith("s1t1"), $"view {view.TerritoryId} {view.Kind} {view.Bg}");
            Require(!string.IsNullOrEmpty(view.PlaceName), "no place name");
            Require(view.Stations.Count == 0, "stations shown outside Ul'dah");
            Require(CareerOf(walker).TownLocation?.TerritoryId == 128, "destination not persisted");
            var floor = FieldTerritory.Stand(territories.Map(128)!.Collision, Feet(walker) + new Vector3(0, 1, 0));
            Require(floor is { } f && MathF.Abs(f.Y - Feet(walker).Y) < 0.05f, "arrival not on the floor");
            // An indoor area through the same path (w1e4 210, entry warp source not in the data: command travel).
            presence.Travel.Go(Op("go-210", walker), 210, tick, false);
            Step(2);
            var indoor = presence.View(CareerOf(walker), tick)!;
            Require(indoor.TerritoryId == 210 && indoor.Kind == "indoor", $"indoor view {indoor.TerritoryId} {indoor.Kind}");
            measurements["dataOnlyPack"] = new JsonObject { ["territory"] = 128, ["place"] = view.PlaceName, ["exits"] = view.Exits.Count,
                ["npcs"] = view.Npcs?.Count ?? 0, ["indoor210Exits"] = indoor.Exits.Count, ["indoor210Defects"] = indoor.Defects?.Count ?? 0,
                ["collisionsLoaded"] = territories.CollisionsLoaded };
        });

        // ---------------------------------------------------------------- exit walk between two newly served fields
        Record("territory_exit_walk_141_to_145_on_original_collision", () =>
        {
            presence.Leave(walker);
            fields.EnterAtArrival(CareerOf(walker), 141, tick, null);
            Step(2);
            Require(fields.TerritoryOf(walker) == 141, "not in 141");
            var w1f2 = territories.Map(141)!;
            var exit = w1f2.Exits.FirstOrDefault(e => e.DestinationTerritoryId == 145) ?? throw new Exception("141 has no exit to 145");
            var ticks = WalkThrough(walker, w1f2, exit);
            var view = fields.View(CareerOf(walker), tick)!;
            var arrival = Feet(walker);
            var floor = FieldTerritory.Stand(territories.Map(145)!.Collision, arrival + new Vector3(0, 1, 0));
            Require(floor is { } f && MathF.Abs(f.Y - arrival.Y) < 0.1f, "145 arrival not on the floor");
            Require(view.Monsters.All(m => fields.Territories[145].Spawns.Any(s => s.Id == m.Id)), "a listed monster is not a 145 placement");
            measurements["exitWalk"] = new JsonObject { ["from"] = 141, ["exit"] = exit.InstanceId, ["to"] = 145, ["ticks"] = ticks,
                ["place"] = view.PlaceName, ["spawnStatus"] = view.SpawnStatus, ["placements145"] = fields.Territories[145].Spawns.Count,
                ["fieldsLoaded"] = fields.FieldsLoaded, ["collisionsLoaded"] = territories.CollisionsLoaded };
        });

        Record("territory_exit_walk_from_a_data_served_town_into_its_field_132_to_148", () =>
        {
            var gridania = territories.Map(132)!;
            var exit = gridania.Exits.FirstOrDefault(e => e.DestinationTerritoryId == 148) ?? throw new Exception("132 has no exit to 148");
            var ticks = WalkThrough(walker, gridania, exit);
            Require(fields.TerritoryOf(walker) == 148 && CareerOf(walker).ActiveRunId is not null, "not in the 148 field run");
            var view = fields.View(CareerOf(walker), tick)!;
            var back = territories.Map(148)!.Exits.FirstOrDefault(e => e.DestinationTerritoryId == 132) ?? throw new Exception("148 has no exit to 132");
            var backTicks = WalkThrough(walker, territories.Map(148)!, back);
            Require(presence.View(CareerOf(walker), tick)?.TerritoryId == 132 && CareerOf(walker).ActiveRunId is null, "return to 132 did not end the field run");
            measurements["townFieldWalk"] = new JsonObject { ["exit"] = exit.InstanceId, ["ticks"] = ticks, ["place"] = view.PlaceName,
                ["placements148"] = fields.Territories[148].Spawns.Count, ["backExit"] = back.InstanceId, ["backTicks"] = backTicks };
        });

        // ---------------------------------------------------------------- teleport
        Record("territory_teleport_needs_attunement_and_pays_the_fee_rule", () =>
        {
            presence.View(CareerOf(tele), tick); // Ul'dah home spawn (130)
            presence.View(CareerOf(broke), tick);
            Step(2);
            Require(Here(tele) == 130, "teleport character not in 130");
            Require(Refusal(() => presence.Travel.Teleport(Op("tp-unattuned", tele), 8, tick, false)) == "teleport-not-attuned", "unattuned teleport accepted");
            Require(Refusal(() => presence.Travel.Teleport(Op("tp-unknown", tele), 999999, tick, false)) == "teleport-unknown-aetheryte", "unknown aetheryte accepted");
            runs.GrantUnlockFlag(Op("attune", tele), "aetheryte.8");
            runs.GrantUnlockFlag(Op("attune", broke), "aetheryte.8");
            var fee = territories.Travel.TeleportFee(130, territories.Travel.Aetherytes[8].TerritoryId);
            var options = presence.View(CareerOf(tele), tick)!.Travel!;
            Require(options.Aetherytes.Any(a => a.AetheryteId == 8 && a.Fee == fee && a.Served), "attuned aetheryte 8 not offered with its fee");
            Require(Refusal(() => presence.Travel.Teleport(Op("tp-broke", broke), 8, tick, false)) == "travel-insufficient-gil", "teleport without gil accepted");
            Require(CareerOf(broke).Gil == 0 && Here(broke) == 130, "a refused teleport changed state");
            var operation = Op("tp", tele);
            presence.Travel.Teleport(operation, 8, tick, false);
            Step(2);
            var career = CareerOf(tele);
            var target = territories.Travel.Aetherytes[8].TerritoryId;
            Require(Here(tele) == target && career.TownLocation?.TerritoryId == target, $"teleport ended in {Here(tele)}");
            Require(career.Gil == 5000 - fee, $"gil {career.Gil}, expected {5000 - fee}");
            // Receipt: the same request again (a client retry from the new position) replays without charging or moving.
            var replay = JsonSerializer.SerializeToNode(presence.Travel.Teleport(operation, 8, tick, false))!;
            Require(replay["travel"]!["replayed"]!.GetValue<bool>() && CareerOf(tele).Gil == 5000 - fee && Here(tele) == target,
                $"retry: {replay.ToJsonString()} gil {CareerOf(tele).Gil}");
            Require(Refusal(() => presence.Travel.Teleport(operation, 9, tick, false)) == "operation-conflict", "another request under a used id accepted");
            measurements["teleport"] = new JsonObject { ["aetheryte"] = 8, ["from"] = 130, ["to"] = target, ["fee"] = fee, ["rule"] = TravelBook.FeeRule };
        });

        Record("territory_teleport_town_to_field_within_the_field_and_back_to_town", () =>
        {
            // Eastern Thanalan 145 aetheryte 18 (Camp Drybone), then the same aetheryte again (same-field relocation),
            // then back to Limsa Lower Decks aetheryte 8 (field visit ends).
            runs.GrantUnlockFlag(Op("attune-18", tele), "aetheryte.18");
            var gilBefore = CareerOf(tele).Gil;
            var toField = territories.Travel.TeleportFee(Here(tele), 145);
            presence.Travel.Teleport(Op("tp-field", tele), 18, tick, false);
            Step(2);
            Require(fields.TerritoryOf(tele) == 145 && CareerOf(tele).ActiveRunId is not null && !presence.Present(tele), "teleport into 145 did not start the field visit");
            Require(CareerOf(tele).Gil == gilBefore - toField, "field teleport fee");
            var first = Feet(tele);
            fields.Teleport(tele, FieldTerritory.Stand(territories.Map(145)!.Collision, first + new Vector3(25, 3, 0), 10, 40) ?? first);
            Step(2);
            presence.Travel.Teleport(Op("tp-same", tele), 18, tick, false);
            Step(2);
            Require(fields.TerritoryOf(tele) == 145 && Planar(Feet(tele), first) < 0.5f, "same-field teleport did not relocate to the aetheryte");
            var run = CareerOf(tele).ActiveRunId;
            presence.Travel.Teleport(Op("tp-back", tele), 8, tick, false);
            Step(2);
            Require(!fields.Present(tele) && CareerOf(tele).ActiveRunId is null && Here(tele) == 129, $"back to town: in {Here(tele)}, run {CareerOf(tele).ActiveRunId}");
            measurements["teleportField"] = new JsonObject { ["toField"] = toField, ["sameField"] = territories.Travel.TeleportFee(145, 145),
                ["back"] = territories.Travel.TeleportFee(145, 129), ["fieldRun"] = run, ["gilAfter"] = CareerOf(tele).Gil };
        });

        // ---------------------------------------------------------------- airship desk (lift, then warp to Limsa 128)
        Vector3 Near(TerritoryMap map, Vector3 npc)
        {
            foreach (var offset in new[] { new Vector3(1.5f, 0, 0), new Vector3(-1.5f, 0, 0), new Vector3(0, 0, 1.5f), new Vector3(0, 0, -1.5f), new Vector3(2.5f, 0, 0), new Vector3(0, 0, 2.5f) })
                if (FieldTerritory.Stand(map.Collision, npc + offset + new Vector3(0, 1, 0)) is { } f && MathF.Abs(f.Y - npc.Y) < 1.5f && map.Collision.Mover.CanStandAt(f)) return f;
            throw new Exception($"no floor beside {npc} in {map.TerritoryId}");
        }
        void ToDesk(string id)
        {
            var uldah = territories.Map(130)!;
            var lift = territories.Travel.Warps.Single(w => w.WarpRow == 131095 && w.SourceId == 1001834).Placements[0].Position;
            PlaceInTown(id, 130, Near(uldah, lift));
            presence.Travel.Warp(Op("lift", id), 1001834, 131095, tick, false);
            Step(2);
            Require(Here(id) == 130 && Feet(id).Y > 75, $"lift did not reach the deck (Y {Feet(id).Y:0.0})");
            var desk = territories.Travel.Warps.Single(w => w.WarpRow == 131102 && w.SourceId == 1004433).Placements[0].Position;
            // The desk NPC stands behind its counter: walk to the reachable deck cell nearest the desk (warp reach 4 m).
            var deck = PcbDerivedWalkGraph.Flood(uldah.Collision.Mover, [Feet(id) + new Vector3(0, 0.5f, 0)], out _, maxRadius: 45);
            var spot = Enumerable.Range(0, deck.NodeCount).Select(deck.NodePosition).Where(p => MathF.Abs(p.Y - desk.Y) <= 5)
                .OrderBy(p => Planar(p, desk)).First();
            Require(Planar(spot, desk) <= 3.5f, $"nearest deck cell is {Planar(spot, desk):0.00} m from the desk");
            WalkTo(id, uldah, spot, 0.5f, 45);
        }
        Record("territory_airship_warp_to_limsa_with_the_66064_pass", () =>
        {
            ToDesk(pass);
            var offered = presence.View(CareerOf(pass), tick)!.Travel!.Warps.FirstOrDefault(w => w.WarpRow == 131102)
                ?? throw new Exception("desk warp 131102 not offered at the desk");
            Require(offered.InRange && offered.Free && offered.Fee == 0 && !offered.Locked, $"offer {JsonSerializer.Serialize(offered)}");
            var result = JsonSerializer.SerializeToNode(presence.Travel.Warp(Op("airship", pass), 1004433, 131102, tick, false))!;
            Step(2);
            Require(Here(pass) == 128 && CareerOf(pass).Gil == 0 && result["travel"]!["free"]!.GetValue<bool>(), $"pass warp: {result.ToJsonString()}");
            var at = Feet(pass);
            Require(Planar(at, new Vector3(-12.692f, at.Y, -7.603f)) < 3, $"arrival {at} far from the Level-row pop");
            // The quest's second flight (Limsa desk 黎・諾芙蘿 1002695, 131106 -> Gridania 132) is also covered while 66064 is active.
            var limsa = territories.Map(128)!;
            var limsaDesk = territories.Travel.Warps.Single(w => w.WarpRow == 131106 && w.SourceId == 1002695).Placements[0].Position;
            var deck = PcbDerivedWalkGraph.Flood(limsa.Collision.Mover, [Feet(pass) + new Vector3(0, 0.5f, 0)], out _, maxRadius: 45);
            var spot = Enumerable.Range(0, deck.NodeCount).Select(deck.NodePosition).Where(p => MathF.Abs(p.Y - limsaDesk.Y) <= 5)
                .OrderBy(p => Planar(p, limsaDesk)).First();
            Require(Planar(spot, limsaDesk) <= 3.5f, $"nearest Limsa deck cell is {Planar(spot, limsaDesk):0.00} m from the desk");
            WalkTo(pass, limsa, spot, 0.5f, 45);
            var onward = presence.View(CareerOf(pass), tick)!.Travel!.Warps.FirstOrDefault(w => w.WarpRow == 131106)
                ?? throw new Exception("131106 not offered at the Limsa desk");
            Require(onward.Free && !onward.Locked && onward.InRange, $"onward offer {JsonSerializer.Serialize(onward)}");
            presence.Travel.Warp(Op("airship-2", pass), 1002695, 131106, tick, false);
            Step(2);
            Require(Here(pass) == 132 && CareerOf(pass).Gil == 0, $"onward flight ended in {Here(pass)}");
            measurements["airshipPass"] = JsonNode.Parse(result.ToJsonString());
        });
        Record("territory_airship_warp_to_limsa_charges_120_gil", () =>
        {
            ToDesk(fare);
            Require(Refusal(() => presence.Travel.Warp(Op("airship-50", fare), 1004433, 131102, tick, false)) == "travel-insufficient-gil", "warp with 50 gil accepted");
            Require(Here(fare) == 130 && CareerOf(fare).Gil == 50, "a refused warp changed state");
            Require(Refusal(() => presence.Travel.Warp(Op("airship-locked", walker), 1004433, 131102, tick, false)) is "warp-not-in-range" or "warp-unknown",
                "a warp away from its source was accepted");
            // Seeded: raise the gil through the save model to pay the fare (no gil-granting command exists for this).
            presence.Persist(fare);
            runs.Dispose();
            var envelope = JsonNode.Parse(File.ReadAllText(savePath))!.AsObject();
            var root = JsonNode.Parse(envelope["payload"]!.GetValue<string>())!.AsObject();
            root["careers"]![fare]!["gil"] = 500;
            var payload = root.ToJsonString();
            envelope["payload"] = payload;
            envelope["sha256"] = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(payload)));
            File.WriteAllText(savePath, envelope.ToJsonString());
            runs = new RunService(catalog, savePath, CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
            fields = new FieldWorlds(territories, runs, catalog, travel, encounters.Equipment, encounters.FieldRoutes) { ClientLoadingHold = false };
            presence = new TownPresence(territories, runs, travel, fields) { ClientLoadingHold = false };
            foreach (var id in new[] { walker, tele, broke, pass, fare })
                if (fields.ShouldBePresent(runs.GetCharacter(owner, id))) fields.Resume(runs.GetCharacter(owner, id), tick); // host start (Program.cs)
            Require(Here(fare) == 130 && Planar(Feet(fare), territories.Travel.Warps.Single(w => w.WarpRow == 131102 && w.SourceId == 1004433).Placements[0].Position) < 4,
                "desk position not restored after the save reopened");
            var result = JsonSerializer.SerializeToNode(presence.Travel.Warp(Op("airship", fare), 1004433, 131102, tick, false))!;
            Step(2);
            Require(Here(fare) == 128 && CareerOf(fare).Gil == 380 && result["travel"]!["fee"]!.GetValue<long>() == 120, $"fare warp: {result.ToJsonString()}");
            measurements["airshipFare"] = JsonNode.Parse(result.ToJsonString());
        });

        // ---------------------------------------------------------------- settle after stopping mid-descent
        Record("territory_settle_after_stopping_mid_descent_saves_the_landing", () =>
        {
            var uldah = territories.Map(130)!;
            // (-48.2, 4.0, -144) is the landing under the 1 m face on the north-east edge of the 5.0 platform (t62168/t62170).
            // Start on the platform top 1.5 m from the landing, then walk off towards it in several headings.
            var landing = new Vector3(-48.2f, 4f, -144f);
            var mover130 = uldah.Collision.Mover;
            var edge = Enumerable.Range(-12, 25).SelectMany(i => Enumerable.Range(-12, 25).Select(j => new Vector3(landing.X + i * 0.25f, 0, landing.Z + j * 0.25f)))
                .Select(p => mover130.World.TryGetGround(p.X, p.Z, 5.4f, 4.6f, mover130.Settings.MinStandNormalY, out var y, out _) ? p with { Y = y } : (Vector3?)null)
                .Where(p => p is { } q && mover130.CanStandAt(q) && Planar(q, landing) >= 1.2f)
                .OrderBy(p => MathF.Abs(Planar(p!.Value, landing) - 1.5f)).FirstOrDefault() ?? throw new Exception("no 5.0 platform cell near the landing");
            var tried = new JsonArray();
            measurements["settle"] = tried;
            var toward = MathF.Atan2(landing.X - edge.X, landing.Z - edge.Z);
            foreach (var angle in new[] { 0f, 0.3f, -0.3f, 0.6f, -0.6f }.Select(o => toward + o))
            {
                PlaceInTown(walker, 130, edge);
                Step(2);
                var start = Feet(walker);
                var d = new Vector2(MathF.Sin(angle), MathF.Cos(angle));
                // Mid-descent: a step-down of at least 60 mm in one tick (the face descent runs at DescentSlope x step; the 27-degree
                // stair beside it drops about 39-50 mm per tick), stopped before the lower floor is reached.
                var stopped = false; Vector3 stopAt = default; var floorBelow = 0f; var maxDrop = 0f; var minY = start.Y;
                var previous = start; var ys = new JsonArray();
                for (var i = 0; i < 90 && !stopped; i++)
                {
                    presence.Move(CareerOf(walker), d.X, d.Y, tick);
                    Step();
                    var feet = Feet(walker);
                    var drop = previous.Y - feet.Y; previous = feet; ys.Add(Math.Round(feet.Y, 3));
                    maxDrop = MathF.Max(maxDrop, drop); minY = MathF.Min(minY, feet.Y);
                    // Mid-air: the floor straight below the feet is more than 0.1 m down while the body is descending.
                    if (drop > 0.01f && uldah.Collision.Mover.World.TryGetGround(feet.X, feet.Z, feet.Y + 0.05f, feet.Y - 3f,
                            uldah.Collision.Mover.Settings.MinStandNormalY, out var groundY, out _) && feet.Y - groundY > 0.1f)
                    { stopped = true; stopAt = feet; floorBelow = groundY; }
                }
                if (!stopped)
                {
                    tried.Add(new JsonObject { ["angle"] = Math.Round(angle, 3), ["stopped"] = false, ["maxDrop"] = Math.Round(maxDrop, 3), ["minY"] = Math.Round(minY, 3) });
                    continue;
                }
                presence.Move(CareerOf(walker), 0, 0, tick);
                Step(2);
                var midAir = Feet(walker);
                var savedAtStop = CareerOf(walker).TownLocation!;
                Step(88);
                var final = Feet(walker);
                var saved = CareerOf(walker).TownLocation!;
                Vector3? floor = uldah.Collision.Mover.World.TryGetGround(final.X, final.Z, final.Y + 0.3f, final.Y - 3f,
                    uldah.Collision.Mover.Settings.MinStandNormalY, out var finalGround, out _) ? final with { Y = finalGround } : null;
                tried.Add(new JsonObject { ["angle"] = Math.Round(angle, 3), ["startY"] = Math.Round(start.Y, 3), ["stopY"] = Math.Round(stopAt.Y, 3), ["floorBelowAtStop"] = Math.Round(floorBelow, 3),
                    ["midAirY"] = Math.Round(midAir.Y, 3), ["savedTwoTicksAfterStopY"] = Math.Round(savedAtStop.Y, 3), ["finalY"] = Math.Round(final.Y, 3), ["floorY"] = floor is { } fl ? Math.Round(fl.Y, 3) : null,
                    ["savedY"] = Math.Round(saved.Y, 3), ["planarAfterStop"] = Math.Round(Planar(final, stopAt), 3),
                    ["stopX"] = Math.Round(stopAt.X, 3), ["stopZ"] = Math.Round(stopAt.Z, 3), ["walkedY"] = ys });
                Require(final.Y < stopAt.Y - 0.1f, $"stopped at Y {stopAt.Y:0.000}; still at {final.Y:0.000} after 90 ticks (no settle)");
                Require(floor is { } f && MathF.Abs(final.Y - f.Y) < 0.05f, $"settled to {final.Y:0.000} but the floor there is {floor?.Y:0.000}");
                Require(Math.Abs(saved.Y - final.Y) < 0.01 && Math.Abs(saved.X - final.X) < 0.01 && Math.Abs(saved.Z - final.Z) < 0.01,
                    $"saved {saved.Y:0.000} after settling to {final.Y:0.000}");
                Require(midAir.Y - floorBelow > 0.05f, $"2 ticks after the stop the body is already down ({midAir.Y:0.000})");
                Require(Math.Abs(savedAtStop.Y - midAir.Y) > 0.01 && Math.Abs(savedAtStop.Y - stopAt.Y) > 0.01, "a mid-air position was saved");
                return;
            }
            throw new Exception("no direction from the platform edge produced a mid-descent stop");
        });

        presence.PersistAll();
        fields.PersistAll(tick);
        runs.Dispose();
        results.Add(new { name = "territory_measurements", passed = true, measurements = JsonNode.Parse(measurements.ToJsonString()) });
        return results;
    }
}
