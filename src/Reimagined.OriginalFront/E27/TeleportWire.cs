using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 wire-teleport lane (work/e27/lanes/wire-teleport/STATUS.md). Default OFF: nothing happens unless OF_E27_TELEPORT=1 when the host starts
/// (Attach returns null otherwise, and Program.cs keeps a null field). Inert until the three hooks in work/e27/lanes/wire-teleport/HOOKS.md are added.
///
/// What it does when on: a host-side guard in front of TravelHost.Handle for the aethernet op. The rules (RunService.Aethernet,
/// RunService.Travel.cs:212) check group, attunement and arrival, but not that the SOURCE aetheryte row is in the territory the host believes
/// the character is in (work/e26/plan/systems-wiring.md section 4; work/e27/lanes/sys-teleport). This guard refuses such a jump with
/// reason "wrong-source-territory", code 4, before the rules run, so the position is never touched. The front already turns a refused aethernet
/// into ACS 203 {4} (client LogMessage 1661, MEASURED 0xa1cb50) plus a Conditions release (bridge_front.py r_travel_result).
/// This is an ALTERNATIVE to the default-off RunService overload (work/e27/lanes/sys-teleport/ref-default-off-teleport.patch): integrate one, not both.
///
/// Values: source territory = TravelAether.Territory (aetherytes.json `territory`, client-sheet Aetheryte +0x2c, MEASURED column offset in
/// docs/original-client-travel-packets.md section 4). Host territory 0 (unknown) is passed through unchanged (no guess). Nothing here was run
/// in the client.
/// </summary>
public sealed class TeleportWire
{
    public const string Switch = "OF_E27_TELEPORT";
    public const string WrongSource = "wrong-source-territory";
    public const int WrongSourceCode = 4;     // ACS 203 "other" -> LogMessage 1661 (MEASURED 0xa1cb50); the specific line for this case is OPEN

    /// <summary>ACS 203 result codes the client handles itself (MEASURED 0xa1cb50): 0 OK, 2 gil (1669), 4 (1661), 5 not attuned (1663), 6 in progress (1665).
    /// Any other value also prints 1661.</summary>
    public static readonly IReadOnlySet<int> ClientReplyCodes = new HashSet<int> { 0, 2, 4, 5, 6 };

    private readonly TravelCatalog catalog;
    public int Refused { get; private set; }

    public TeleportWire(TravelCatalog catalog) => this.catalog = catalog;

    public static bool On => Environment.GetEnvironmentVariable(Switch) == "1";

    /// <summary>Null unless OF_E27_TELEPORT=1. <paramref name="log"/> gets one start-up line.</summary>
    public static TeleportWire? Attach(TravelCatalog catalog, Action<string>? log = null)
    {
        if (!On) return null;
        log?.Invoke($"E27 TELEPORT wire attached ({Switch}=1): aethernet source-territory guard over {catalog.Aetherytes.Count} aetheryte rows; code only, never run live");
        return new TeleportWire(catalog);
    }

    /// <summary>ACS 203 code for a teleport-query answer: accepted -> 0; refused -> its code when the client handles it, else 4. Never 0 for a refusal
    /// (a refused 0 would make the client start its own Teleport cast, MEASURED 0xa1cc68).</summary>
    public static int ReplyCode(bool accepted, int code) => accepted ? 0 : code != 0 && ClientReplyCodes.Contains(code) ? code : 4;

    /// <summary>Source-territory check only. Null = no objection (the rules decide everything else).</summary>
    public string? SourceRefusal(int fromId, int hostTerritory)
    {
        if (hostTerritory == 0) return null;                                    // unknown: never guess
        if (!catalog.Aetherytes.TryGetValue(fromId, out var from)) return null;  // the rules answer unknown-aetheryte
        return from.Territory != 0 && from.Territory != hostTerritory ? WrongSource : null;
    }

    /// <summary>Call before TravelHost.Handle. Returns a travel-result to emit instead (the request never reaches the rules), or null to continue.</summary>
    public object? Before(JsonObject m, int hostTerritory)
    {
        if ((string?)m["type"] != "travel-op" || (string?)m["op"] != "aethernet") return null;
        var from = (int?)m["from"] ?? 0;
        if (SourceRefusal(from, hostTerritory) is not { } reason) return null;
        Refused++;
        var o = TravelOutcome.No("aethernet", reason, WrongSourceCode) with
        {
            Notes = [$"E27 wire-teleport: source aetheryte {from} is in territory {catalog.Aetherytes[from].Territory}, host territory {hostTerritory}"]
        };
        return TravelHost.Result((long?)m["ctx"] ?? 0, o);
    }

    /// <summary>Offline self-check over the loaded catalog (work/e27/lanes/wire-teleport/harness). Empty list = pass.</summary>
    public static List<string> SelfCheck(TravelCatalog cat)
    {
        var fail = new List<string>();
        var w = new TeleportWire(cat);
        void Expect(bool ok, string what) { if (!ok) fail.Add(what); }
        // e14-b2 (docs/original-client-travel-packets.md section 8): 34 -> 9 inside Ul'dah 130 was accepted by the rules; the guard must not object.
        Expect(w.SourceRefusal(34, 130) is null, "34 in 130 must pass");
        Expect(w.SourceRefusal(9, 130) is null, "9 in 130 must pass");
        Expect(w.SourceRefusal(34, 140) == WrongSource, "34 while in 140 must be refused");
        Expect(w.SourceRefusal(35, 130) == WrongSource, "35 (territory 131) while in 130 must be refused");
        Expect(w.SourceRefusal(34, 0) is null, "unknown host territory must pass");
        Expect(w.SourceRefusal(999999, 130) is null, "unknown row is left to the rules");
        // parsed from text like the host's socket lines (a JsonObject built from C# ints would not convert to long? the same way)
        static JsonObject P(string s) => JsonNode.Parse(s)!.AsObject();
        var m = P("{\"type\":\"travel-op\",\"ctx\":7,\"op\":\"aethernet\",\"from\":34,\"to\":9}");
        Expect(w.Before(m, 130) is null, "Before 34->9 in 130 must continue");
        var r = w.Before(m, 141);
        Expect(r is not null && System.Text.Json.JsonSerializer.Serialize(r).Contains("\"reason\":\"wrong-source-territory\""), "Before 34->9 in 141 must refuse");
        Expect(w.Before(P("{\"type\":\"travel-op\",\"ctx\":8,\"op\":\"teleport-query\",\"aetheryte\":9}"), 141) is null, "teleport-query is not touched");
        Expect(w.Refused == 1, "one refusal counted");
        Expect(ReplyCode(true, 5) == 0 && ReplyCode(false, 5) == 5 && ReplyCode(false, 0) == 4 && ReplyCode(false, 3) == 4 && ReplyCode(false, 2) == 2, "ReplyCode table");
        foreach (var a in cat.Aetherytes.Values.Where(a => a.Group != 0))
            Expect(w.SourceRefusal(a.Id, a.Territory) is null, $"row {a.Id} in its own territory {a.Territory} must pass");
        return fail;
    }
}
