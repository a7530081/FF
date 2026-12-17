#if MIST_GATE_CHECKS_ONLY
using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    internal RoomWarpState GateState => RoomWarpNow();
    internal long GateGil => Career().Gil;
    internal bool NonWardArrival() => ArriveTravel(339, -64.066, 2.066, 93.61, -3.1416, "mist-gate-direct-test");
    internal bool GateLowLevel => Career().Progress.Values.All(job => job.Level < 50);
    internal void GateFixture()
    {
        if (!a.SelfTest || a.Port != 0 || a.CharacterName != "MistTest" || territory != 129 ||
            !a.StateDir.EndsWith("synthetic-on", StringComparison.Ordinal))
            throw new InvalidOperationException("test-only character required");
        // Test-only completion on a brand new isolated character. No production command or quest progress changes.
        var store = typeof(RunService).GetField("store", BindingFlags.Instance | BindingFlags.NonPublic)!.GetValue(runs)!;
        Func<object, bool> fixture = state =>
        {
            var list = (SortedDictionary<string, Career>)state.GetType().GetProperty("Careers")!.GetValue(state)!;
            var c = list[CharacterId];
            if (list.Count != 1 || c.OwnerId != Owner) throw new InvalidDataException("unexpected fixture identity");
            c.Gil = 0;
            c.ClientQuests ??= new ClientQuestLog();
            return c.ClientQuests.Completed.Add(66750);
        };
        if (!(bool)store.GetType().GetMethod("UpdateUntracked")!.Invoke(store, [CharacterId, fixture])!)
            throw new InvalidDataException("synthetic log update failed");
    }
}

internal static class GateBridgeReplay
{
    // Private static-data view, never copy a real save or fall back to a default character.
    static string View(string root, string session)
    {
        if (!StringComparer.OrdinalIgnoreCase.Equals(Path.GetDirectoryName(session), Path.Combine(root, "work", "e27", "suite", "results")) ||
            !System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(session), "^mist-gate-[a-f0-9]{32}$"))
            throw new InvalidDataException("unexpected output root");
        string view = Path.Combine(session, "view");
        if (Directory.Exists(view)) throw new InvalidDataException("fixture must be new");
        void Copy(string rel)
        {
            string path = Path.Combine(view, rel);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.Copy(Path.Combine(root, rel), path, false);
        }
        foreach (string bg in new[] { "s1t2", "s1f2", "s1h1" })
            foreach (string file in new[] { "scene/markers.json", "collision/collision.rcol" })
                Copy($"state/conversion-cache/territories/{bg}/{file}");
        foreach (string name in new[] { "served-index", "geometry-gate", "travel-index", "npcs/s1t2" })
            Copy($"data/territories/{name}.json");
        foreach (string name in new[] { "catalog-manifest", "blackmage-v31", "conjurer-starter", "marauder-starter",
            "archer-starter", "gladiator-starter", "job-promotions", "job-quests", "quest-rewards", "pugilist-starter",
            "lancer-starter", "rogue-starter", "arcanist-starter", "arcanist-rotation" })
            Copy($"data/jobs/{name}.json");
        foreach (string job in "acn arc blm brd cnj drg gla lnc mnk mrd nin pgl pld rog sch smn thm war whm".Split(' '))
        {
            Copy($"data/jobs/generated/{job}/actions.json");
            Copy($"data/jobs/curated/{job}.json");
            Copy($"data/jobs/curated/{job}.kit.json");
            Copy($"data/jobs/strategies/{job}.json");
            if (File.Exists(Path.Combine(root, $"data/jobs/spec-rotations/{job}.json")))
                Copy($"data/jobs/spec-rotations/{job}.json");
        }
        foreach (string name in new[] { "items/items", "items/starter-and-progression", "charamake-tc", "level-health" })
            Copy($"data/original-client/{name}.json");
        foreach (string name in new[] { "dungeons/totorak-study", "dungeons/windcut-quarry", "dungeons/eight-party-drill",
            "job-trials", "story/battle-routes", "travel/field-hunts", "travel/fields", "travel/mounts", "travel/flight" })
            Copy($"config/{name}.json");
        return view;
    }

    internal static void Run(string root, string session, string raw, Action<bool, string> check)
    {
        string view = View(root, session);
        foreach (string key in new[] { "OF_NO_QUESTS", "OF_NO_LOOT", "OF_NO_TRAVEL" })
            Environment.SetEnvironmentVariable(key, "1");
        foreach (bool enabled in new[] { false, true })
        {
            Environment.SetEnvironmentVariable("OF_HOUSING", enabled ? "1" : null);
            string folder = Path.Combine(session, enabled ? "synthetic-on" : "synthetic-off");
            check(!Directory.Exists(folder), "fresh state directory required");
            using var b = new Bridge(new Args(view, folder, 0, 129, false, 0, true, "MistTest", false,
                SpawnDataset: false, ClientTimed: true, NativeMove: true));
            b.Load();
            JsonObject[] Send(object msg, int ticks = 0)
            {
                b.Handle(JsonSerializer.SerializeToNode(msg)!.AsObject());
                for (int i = 0; i < ticks; i++) b.Tick();
                return b.Drain().Select(line => JsonNode.Parse(line)!.AsObject()).ToArray();
            }
            static int Zones(JsonObject[] output) => output.Count(m => (string?)m["type"] == "zone");
            void Deny(JsonObject request, string reason)
            {
                var before = b.GateState;
                var result = Send(request);
                check(Zones(result) == 0 && b.GateState.Territory == before.Territory && b.GateState.Feet == before.Feet, "unexpected move " + reason);
                check(result.Any(x => (string?)x["type"] == "log" && ((string?)x["text"])?.EndsWith(reason, StringComparison.Ordinal) == true),
                    "expected refusal " + reason);
            }
            JsonObject Ferry() => JsonNode.Parse(raw)!.AsObject();
            check(Send(new { type = "hello" }).Any(m => (string?)m["type"] == "entered" && (int?)m["territory"] == 129), "entered source port");
            Send(new { type = "ready" }, 5);
            check(!b.GateState.ZonePending && !b.GateState.CompletedQuests.Contains(66750), "no implicit ferry access");
            void At(double x) => Send(new { type = "pos", x, y = 1d, z = 211.688d, rot = 0d }, 5);
            At(-191.974);
            check(Vector3.Distance(b.GateState.Feet, new(-191.974f, 1, 211.688f)) < .3f, "standing at measured ferry");
            check(!b.NonWardArrival() && b.GateState.Territory == 129 && !b.GateState.ZonePending, "direct travel must not grant a ferry arrival");
            if (!enabled)
            {
                check(Zones(Send(Ferry())) == 0 && b.GateState.Territory == 129, "default-off ferry");
                continue;
            }
            Deny(Ferry(), "quest-required-66750");
            b.GateFixture();
            check(b.GateState.CompletedQuests.Contains(66750) && b.GateLowLevel, "synthetic visit below purchase level");
            check(b.GateGil == 0, "visitor requires no gil");
            Deny(new JsonObject { ["type"] = "housing-warp", ["warpRow"] = 131160 }, "invalid-housing-target");
            var wrong = Ferry();
            wrong["target"] = 4297437458L;
            Deny(wrong, "invalid-housing-target");
            At(-181.974);
            Deny(Ferry(), "too-far");
            At(-191.974);
            var arrival = Send(Ferry());
            check(Zones(arrival) == 1 && b.GateState.Territory == 339 && b.GateState.ZonePending, "one real ferry zone handoff");
            check(Vector3.Distance(b.GateState.Feet, new(-64.066f,2.066f,93.61f)) < 1f, "arrived at registered ferry");
            Deny(Ferry(), "zone-change-pending");
            check(Zones(Send(new { type = "ready" }, 20)) == 0 && !b.GateState.ZonePending && b.GateState.Territory == 339,
                "arrival stable after ready");
            Deny(Ferry(), "wrong-territory");
            check(b.GateGil == 0 && b.GateState.CompletedQuests.Contains(66750), "free landing leaves gil and prerequisite untouched");
            Console.WriteLine($"Bridge.Handle 129 -> 339: low-level visitor, synthetic 66750, landing {b.GateState.Feet}");
        }
    }
}
#endif
