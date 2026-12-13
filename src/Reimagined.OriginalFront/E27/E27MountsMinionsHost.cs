using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E27 wire-mounts-minions (lane work/e27/lanes/wire-mounts-minions). Rules-host entry point for the mounts system pack, default OFF:
/// nothing changes unless OF_E27_MOUNTS_MINIONS=1 (read at every call) AND the integrator has added the one-line hook of HOOKS.md around
/// the existing <c>travelHost.Handle(m)</c> call. Depends on Reimagined.Runs only (like TravelHost), so a checks project can compile it.
///
/// What it adds (engineering check only, nothing here was seen in the client):
///  1. travel-op water mode "swim" (client CT 608, REFERENCE name; no row in docs/original-client-travel-packets.md, OPEN) while mounted on
///     the ground: Water atomically releases passengers and independently mounted party members on success.
///     Flying (Water refuses "flying") and dive-from-flight (OF_DIVE) are left untouched.
///  2. travel-op dismount: main Dismount clears CompanionMounts but only reports passengers in `released` (MEASURED RunService.Travel.cs
///     Dismount). An accepted answer gets the own-mount members appended, so the front's existing result_steps sends their AC 930.
/// Both answers also carry `releasedCompanionMounts` (the own-mount ids) and `e27 = "mounts-minions"` so the front log shows the source.
/// Minions are NOT handled here: CT 102/103 -> AC 270 is already wired under OF_STORE (bridge_front.py store trigger + StoreHost).
/// </summary>
public static class E27MountsMinionsHost
{
    public const string Switch = "OF_E27_MOUNTS_MINIONS";
    public const string Tag = "mounts-minions";
    public static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";

    /// <summary>Session mount state read before the op (copied, never mutated).</summary>
    public sealed record MountParty(int Mounted, bool Flying, IReadOnlyList<string> Passengers, IReadOnlyList<string> OwnMounts);

    public static MountParty Probe(RunService runs, string ownerId, string characterId)
    {
        var st = runs.GetCharacter(ownerId, characterId).Career.ClientTravel;
        return st is null ? new MountParty(0, false, [], []) : new MountParty(st.Mounted, st.Flying, st.Passengers.Keys.ToList(), st.CompanionMounts.Keys.ToList());
    }

    /// <summary>The hook. Off, or any message other than travel-op water/dismount: exactly <paramref name="handle"/>(m).</summary>
    public static object? Wrap(RunService runs, Func<string, Operation> op, JsonObject m, Func<JsonObject, object?> handle, Action<string>? say = null)
    {
        if (!Enabled || (string?)m["type"] != "travel-op") return handle(m);
        var what = (string?)m["op"] ?? "";
        if (what is not ("water" or "dismount")) return handle(m);
        MountParty pre;
        try { var who = op("e27-mm-probe"); pre = Probe(runs, who.OwnerId, who.CharacterId); }
        catch (Exception e) { say?.Invoke("e27 mounts: probe failed, unchanged path: " + e.GetType().Name); return handle(m); }

        var answer = handle(m);
        if (answer is null) return null;
        var node = JsonSerializer.SerializeToNode(answer)!.AsObject();
        if ((bool?)node["accepted"] != true) return answer;
        var all = (node["released"] as JsonArray)?.Select(x => (string?)x ?? "").ToList() ?? [];
        if (what == "water" && ((string?)m["mode"] != "swim" || all.Count == 0)) return answer;
        if (what == "dismount")
        {
            if (pre.OwnMounts.Count == 0) return answer;
            foreach (var id in pre.OwnMounts) if (!all.Contains(id)) all.Add(id);
        }
        node["released"] = new JsonArray(all.Select(x => (JsonNode?)JsonValue.Create(x)).ToArray());
        node["releasedCompanionMounts"] = new JsonArray(pre.OwnMounts.Where(all.Contains).Select(x => (JsonNode?)JsonValue.Create(x)).ToArray());
        node["e27"] = Tag;
        say?.Invoke($"e27 mounts: {what} released [{string.Join(",", all)}] (own mounts [{string.Join(",", pre.OwnMounts)}])");
        return node;
    }
}
