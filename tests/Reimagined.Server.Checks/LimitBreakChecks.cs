using System.Text.Json;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.Geometry;
using Reimagined.Runs;
using Reimagined.Server;

/// <summary>
/// In-process server checks of the party limit break (docs/server-v31.md "Limit break"): the career/run setting behind
/// <c>auto-limit-break</c>, and the field route behind <c>limit-break</c> (refusal out of combat, the gauge in the field
/// snapshot, a manual Starstorm in a real Western Thanalan fight). Ticks are driven manually. Engineering checks only.
/// </summary>
internal static class LimitBreakChecks
{
    public static async Task<List<object>> RunAsync(string project, string scratchDirectory)
    {
        await Task.Yield();
        var results = new List<object>();
        try { Run(project, scratchDirectory, results); }
        catch (Exception error) { results.Add(new { name = "limit_break_in_process_setup", passed = false, error = error.ToString() }); }
        return results;
    }

    private static void Run(string project, string scratchDirectory, List<object> results)
    {
        var json = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, PropertyNameCaseInsensitive = true };
        json.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        void Record(string name, Action body)
        {
            try { body(); results.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
            catch (Exception error) { results.Add(new { name, passed = false, error = error.ToString() }); Console.WriteLine("FAIL " + name + " " + error.Message); }
        }
        void Require(bool condition, string message) { if (!condition) throw new Exception(message); }
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        Directory.CreateDirectory(scratchDirectory);
        T Read<T>(string relative) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(project, relative)), json)!;
        const string owner = "limit-owner";

        Record("auto_limit_break_setting_defaults_on_is_remembered_and_copied_to_the_active_run", () =>
        {
            var runs = new RunService(catalog, Path.Combine(scratchDirectory, "setting.json"), CombatCapabilities.Supports);
            var id = runs.CreateCharacter(new Operation("create", owner, "lb-setting"), "THM", "極限測試").Career.CharacterId;
            Require(runs.GetCharacter(owner, id).Career.AutoLimitBreakEnabled, "A new career does not default to auto limit break on.");
            var run = runs.EnterRun(new Operation("enter", owner, id), new DungeonDefinition("lb-test", 1, ["boss"]), "thm.foundation", 1).Run!;
            Require(run.AutoLimitBreak is null, "A default career wrote an explicit run setting.");
            var off = runs.SetAutoLimitBreak(new Operation("lb-off", owner, id), false);
            Require(!off.Career.AutoLimitBreakEnabled && off.Run!.AutoLimitBreak == false, "Turning it off did not reach the career and the active run.");
            var replay = runs.SetAutoLimitBreak(new Operation("lb-off", owner, id), false);
            Require(replay.Revision == off.Revision, "Replaying the same request id wrote again.");
            var reopened = new RunService(catalog, Path.Combine(scratchDirectory, "setting.json"), CombatCapabilities.Supports);
            Require(!reopened.GetCharacter(owner, id).Career.AutoLimitBreakEnabled, "The off setting did not survive a reload.");
        });

        // Field: Western Thanalan 140 with companions (same setup as FieldChecks, own save).
        var routes = new[] { "config/dungeons/totorak-study.json", "config/dungeons/windcut-quarry.json", "config/dungeons/eight-party-drill.json" }
            .Select(Read<EncounterSet>).ToArray();
        var encounters = new EncounterSettings(routes, Read<EncounterSet[]>("config/job-trials.json"), Read<EncounterSet[]>("config/story/battle-routes.json"),
            Read<EncounterSet[]>("config/travel/field-hunts.json"), catalog.NativeItems.Where(item => item.Slot != null).Select(item => item.AsEquipment()));
        var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"), Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(project, "state/conversion-cache/field-hunts"), encounters.FieldRoutes, FieldFlight.Load(Path.Combine(project, "config/travel/flight.json")));
        var territories = TerritoryCatalog.Load(project);
        var fieldRuns = new RunService(catalog, Path.Combine(scratchDirectory, "field.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
        var fields = new FieldWorlds(territories, fieldRuns, catalog, travel, encounters.Equipment, encounters.FieldRoutes) { ClientLoadingHold = false };
        var characterId = fieldRuns.CreateCharacter(new Operation("create-field", owner, "lb-field"), "THM", "極限野外").Career.CharacterId;
        fieldRuns.GrantEquipment(new Operation("eq", owner, characterId), "starter.thm.staff");
        fieldRuns.Equip(new Operation("eq-equip", owner, characterId), encounters.Equipment["starter.thm.staff"]);
        Career Career() => fieldRuns.GetCharacter(owner, characterId).Career;
        long tick = 1;
        void Step(int count = 1) { for (var i = 0; i < count; i++) { tick++; fields.Tick(tick); } }

        Record("field_limit_break_refuses_out_of_combat_and_the_field_snapshot_carries_the_gauge", () =>
        {
            fields.EnterAtArrival(Career(), 140, tick, null);
            Step(5);
            var refused = fields.LimitBreak(characterId, "caster.starstorm", null, tick);
            Require(!refused.Accepted && refused.Reason == "limit-break-not-in-combat", "Out of combat: " + refused.Reason);
            var gauge = fields.Combat(characterId)!.LimitBreak ?? throw new Exception("No limitBreak in the field combat snapshot.");
            var members = fields.Combat(characterId)!.Actors.Count;
            Require(gauge.Bars == CombatWorld.LimitBarsFor(members) && !gauge.InCombat && gauge.Value == 0,
                $"Field gauge bars {gauge.Bars} for {members} members, inCombat {gauge.InCombat}, value {gauge.Value}.");
            Require(gauge.Abilities.Any(a => a.ActorId == characterId && a.AbilityId == "caster.skyshard" && !a.Ready),
                "The THM's Skyshard is missing from the snapshot or shown ready out of combat.");
            var bytes = JsonSerializer.Serialize(new ServerState(fieldRuns.GetCharacter(owner, characterId), "field", null, fields.Combat(characterId),
                fields.Members(characterId), null, tick), json);
            Require(bytes.Contains("\"limitBreak\":{") && bytes.Contains("\"barsFilled\":"), "state.combat.limitBreak is not in the serialized state.");
            fields.SetAutoLimitBreak(characterId, false);
            Require(!fields.Combat(characterId)!.LimitBreak!.AutoActorIds.Contains(characterId), "The live field actor kept auto limit break.");
            fields.SetAutoLimitBreak(characterId, true);
        });

        Record("field_manual_starstorm_lands_in_a_real_fight_and_spends_the_shared_gauge", () =>
        {
            var view = fields.View(Career(), tick) ?? throw new Exception("Not in the field.");
            var target = view.Monsters.Where(m => m.State is "idle" or "roaming")
                .OrderBy(m => Math.Pow(m.X - view.Self.X, 2) + Math.Pow(m.Z - view.Self.Z, 2)).FirstOrDefault()
                ?? throw new Exception("No monster to fight.");
            var near = new System.Numerics.Vector3((float)target.X + 8, (float)target.Y + 2, (float)target.Z);
            fields.Teleport(characterId, FieldTerritory.Stand(fields.Territories[140].Map.Collision, near, 4, 40) ?? near);
            Step(3);
            Require(fields.Command(Career(), new Operation("engage-" + tick, owner, characterId), "territory-engage",
                JsonSerializer.SerializeToElement(new { targetId = target.Id }), tick, out _), "territory-engage not handled.");
            Step(2);
            var world = fields.WorldOf(characterId);
            var bars = world.Snapshot().LimitBreak!.Bars;
            world.SetLimitGauge(bars * CombatWorld.LimitUnitsPerBar);
            var tier = Math.Min(2, bars);
            var ability = tier == 2 ? "caster.starstorm" : "caster.skyshard";
            var reply = fields.LimitBreak(characterId, ability, target.Id, tick);
            Require(reply.Accepted, $"{ability} refused in a fight with a full {bars}-bar gauge: {reply.Reason}");
            var after = fields.Combat(characterId)!;
            Require(after.LimitBreak!.Value == (bars - tier) * CombatWorld.LimitUnitsPerBar && after.LimitBreak.LastUsedBy == characterId,
                $"Gauge after use {after.LimitBreak.Value}.");
            Require(after.Events.Any(e => e.Kind == "limit-break-used" && e.ActorId == characterId && e.AbilityId == ability), "No limit-break-used event.");
            Step(240);
            Require(fields.Combat(characterId)!.Events.Any(e => e.Kind == "cast-completed" && e.AbilityId == ability),
                "The limit break did not complete in the field world.");
            for (var i = 0; i < 60 * 120 && fields.View(Career(), tick)!.InCombat; i++) Step();
        });
        fields.PersistAll(tick);
    }
}
