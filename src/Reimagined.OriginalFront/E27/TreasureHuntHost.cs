using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront;

/// <summary>
/// E27 c5-sys-treasure-hunt, host side (switch OF_TREASURE_HUNT=1, default off; work/e27/lanes/c5-sys-treasure-hunt/HOOKS.md).
/// 尋寶 with 陳舊的地圖G1 only (TreasureHuntRank row 1). ENGINEERING MODEL ONLY: never run in the client. Data:
/// data/original-client/e27-sys-treasure-hunt/treasure-g1.json (built from the read-only TC sheets, see that file's sources).
///
/// Message contract with the Python front (work/original-client-run/e27_treasure_hunt_front.py):
///   front -> host {"type":"th-op","op":"dig","ctx":n,"territory":t,"x":..,"y":..,"z":..,"inDuty":b}
///                 -> {"type":"th-result","ctx":n,"op":"dig","accepted":..,"reason":..,"log":row|null,"logParams":[..]}
///                    reasons: not-unlocked (quest 66747 浪漫的寶藏獵人 not complete; no log row is known), no-map (3760),
///                    already-found (3761 [0]), not-here (3751 [0]), found (3759 [0]; accepted; chest = "open": the chest spawn,
///                    its enemies, time limit and contents are not documented locally, so nothing more happens and the map stays held).
///   rules caller -> host {"op":"decipher","ctx":n,"item":6688,"inDuty":b}: no wire caller (the 解讀 packet is OPEN).
///                    reasons: not-unlocked, in-duty (3788), already-held (3767 [keyItem]), no-map (3758), inventory-unbound,
///                    deciphered (3750 [mapItem, keyItem]; accepted; one spot of TreasureSpot row 1 is assigned).
///   rules caller -> host {"op":"abandon","ctx":n}: HowToPage 1421 (discard the 寶物地圖); no log row known.
///   anything -> {"op":"state"}: current map/spot/phase. Unknown op -> unknown-op. Refusals are results, never exceptions.
///
/// Dig rule: same territory and 3D distance to the assigned Level point &lt;= dig radius (GeneralAction 20 description "半徑30米",
/// MEASURED text; 3D vs horizontal distance INFERRED, owner decision). HowToPage 1431: a correct position always finds the chest.
/// State is memory-only (persisted=false). Item possession/consumption is delegated to the caller; unbound -> decipher refused.
/// </summary>
public sealed class TreasureHuntHost
{
    public const string Switch = "OF_TREASURE_HUNT";
    public const string MessageType = "th-op";
    public const string ResultType = "th-result";
    public const string DataFile = "data/original-client/e27-sys-treasure-hunt/treasure-g1.json";

    public sealed record Spot(int Sub, long Level, int Territory, double X, double Y, double Z);

    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly Func<int, bool> questComplete;
    private readonly Func<int, int>? heldCount;
    private readonly Func<int, bool>? consumeOne;
    private readonly Func<int, int> pick;

    public int MapItem { get; }
    public int KeyItem { get; }
    public int UnlockQuest { get; }
    public double Radius { get; }
    public IReadOnlyList<Spot> Spots { get; }
    public Spot? Current { get; private set; }
    public string Phase { get; private set; } = "none";   // none | map | found

    /// <param name="data">treasure-g1.json</param>
    /// <param name="questComplete">quest id -> completed (rules save); required.</param>
    /// <param name="heldCount">item id -> count in the bags; null = inventory unbound (decipher refused).</param>
    /// <param name="consumeOne">removes one item; false = refused (nothing changes). Null = unbound.</param>
    /// <param name="pick">n -> index in [0, n) for the spot draw; null = Random.Shared (uniform; INFERRED, owner decision).</param>
    public TreasureHuntHost(JsonObject data, Func<int, bool> questComplete, Func<int, int>? heldCount = null, Func<int, bool>? consumeOne = null,
        Func<int, int>? pick = null)
    {
        this.questComplete = questComplete;
        this.heldCount = heldCount;
        this.consumeOne = consumeOne;
        this.pick = pick ?? (n => Random.Shared.Next(n));
        var rank = data["rank"]!.AsObject();
        MapItem = (int)rank["mapItem"]!;
        KeyItem = (int)rank["keyItem"]!;
        UnlockQuest = (int)data["unlock"]!["quest"]!;
        Radius = (double)data["actions"]!["dig"]!["radiusMetres"]!;
        Spots = data["spots"]!.AsArray().Select(s => new Spot((int)s!["sub"]!, (long)s["level"]!, (int)s["territory"]!,
            (double)s["x"]!, (double)s["y"]!, (double)s["z"]!)).ToList();
        if (Spots.Count == 0 || Radius <= 0) throw new InvalidOperationException("treasure data has no spots or no radius");
    }

    public static TreasureHuntHost Load(string projectRoot, Func<int, bool> questComplete, Func<int, int>? heldCount = null,
        Func<int, bool>? consumeOne = null, Func<int, int>? pick = null) =>
        new(JsonNode.Parse(File.ReadAllText(Path.Combine(projectRoot, DataFile)))!.AsObject(), questComplete, heldCount, consumeOne, pick);

    public static JsonObject Disabled(JsonObject m) => Result(m, false, "treasure-hunt-disabled", null);

    private static JsonObject Result(JsonObject m, bool accepted, string? reason, int? log, params long[] logParams)
    {
        var p = new JsonArray();
        foreach (var v in logParams) p.Add(v);
        return new JsonObject
        {
            ["type"] = ResultType, ["ctx"] = (long?)m["ctx"] ?? 0, ["op"] = (string?)m["op"] ?? "", ["accepted"] = accepted, ["reason"] = reason,
            ["log"] = log, ["logParams"] = p
        };
    }

    private JsonObject WithState(JsonObject r)
    {
        r["phase"] = Phase;
        r["spot"] = Current is { } s ? new JsonObject { ["sub"] = s.Sub, ["level"] = s.Level, ["territory"] = s.Territory } : null;
        r["persisted"] = false;
        return r;
    }

    public JsonObject Handle(JsonObject m)
    {
        try
        {
            if (!SwitchOn) return Disabled(m);
            return (string?)m["op"] switch
            {
                "dig" => WithState(Dig(m)),
                "decipher" => WithState(Decipher(m)),
                "abandon" => WithState(Abandon(m)),
                "state" => WithState(Result(m, true, null, null)),
                _ => Result(m, false, "unknown-op", null)
            };
        }
        catch (Exception e) when (e is InvalidOperationException or FormatException or OverflowException or NullReferenceException)
        {
            return Result(m, false, "bad-message", null);
        }
    }

    /// <summary>A number from the message, whether it was parsed from JSON or built in-process (long / int / double values).</summary>
    private static double Num(JsonNode? n) =>
        n is null ? throw new FormatException("missing number") : double.Parse(n.ToJsonString(), System.Globalization.CultureInfo.InvariantCulture);

    private JsonObject Dig(JsonObject m)
    {
        if (!questComplete(UnlockQuest)) return Result(m, false, "not-unlocked", null);
        if (Current is null) return Result(m, false, "no-map", 3760);
        if (Phase == "found") return Result(m, false, "already-found", 3761, 0);
        var t = (int)Num(m["territory"]);
        double dx = Num(m["x"]) - Current.X, dy = Num(m["y"]) - Current.Y, dz = Num(m["z"]) - Current.Z;
        var d = Math.Sqrt(dx * dx + dy * dy + dz * dz);
        if (t != Current.Territory || d > Radius)
        {
            var miss = Result(m, false, "not-here", 3751, 0);
            if (t == Current.Territory) miss["distance"] = Math.Round(d, 2);
            return miss;
        }
        Phase = "found";
        var r = Result(m, true, "found", 3759, 0);
        r["distance"] = Math.Round(d, 2);
        r["chest"] = "open";   // chest spawn / enemies / time limit / contents: OPEN (STATUS.md)
        return r;
    }

    private JsonObject Decipher(JsonObject m)
    {
        if (!questComplete(UnlockQuest)) return Result(m, false, "not-unlocked", null);
        if ((bool?)m["inDuty"] == true) return Result(m, false, "in-duty", 3788);
        if (Current is not null) return Result(m, false, "already-held", 3767, KeyItem);
        var item = m["item"] is null ? MapItem : (int)Num(m["item"]);
        if (heldCount is null || consumeOne is null) return Result(m, false, "inventory-unbound", null);
        if (item != MapItem || heldCount(item) < 1) return Result(m, false, "no-map", 3758);
        if (!consumeOne(item)) return Result(m, false, "no-map", 3758);
        var i = pick(Spots.Count);
        if (i < 0 || i >= Spots.Count) throw new InvalidOperationException("spot draw out of range");
        Current = Spots[i];
        Phase = "map";
        var r = Result(m, true, "deciphered", 3750, MapItem, KeyItem);
        r["keyItem"] = KeyItem;
        return r;
    }

    private JsonObject Abandon(JsonObject m)
    {
        if (Current is null) return Result(m, false, "no-map", null);
        Current = null; Phase = "none";
        return Result(m, true, "abandoned", null);
    }
}

/// <summary>
/// E27 c5-sys-treasure-hunt self-test block (engineering check only): replays work/original-client-run/e27_treasure_hunt_replay.json
/// (the fixture the front test drives with ActionRequest 473 payloads) through one host with fixed delegates and compares every reply.
/// Sets and restores its own switch.
/// </summary>
public static class TreasureHuntChecks
{
    public const string Fixture = "work/original-client-run/e27_treasure_hunt_replay.json";

    public static void Run(string projectRoot, Action<bool, string> check)
    {
        var before = Environment.GetEnvironmentVariable(TreasureHuntHost.Switch);
        try
        {
            Environment.SetEnvironmentVariable(TreasureHuntHost.Switch, null);
            check(!TreasureHuntHost.SwitchOn, "E27-treasure switch: OF_TREASURE_HUNT unset is off");
            Environment.SetEnvironmentVariable(TreasureHuntHost.Switch, "1");
            check(TreasureHuntHost.SwitchOn, "E27-treasure switch: OF_TREASURE_HUNT=1 is on");

            var doc = JsonNode.Parse(File.ReadAllText(Path.Combine(projectRoot, Fixture)))!.AsObject();
            var setup = doc["hostSetup"]!.AsObject();
            var completed = setup["completedQuests"]!.AsArray().Select(x => (int)x!).ToHashSet();
            var bag = new Dictionary<int, int>();
            foreach (var kv in setup["bag"]!.AsObject()) bag[int.Parse(kv.Key)] = (int)kv.Value!;
            var draws = new Queue<int>(setup["spotDraws"]!.AsArray().Select(x => (int)x!));
            var host = TreasureHuntHost.Load(projectRoot, q => completed.Contains(q), i => bag.GetValueOrDefault(i),
                i => { if (bag.GetValueOrDefault(i) < 1) return false; bag[i]--; return true; }, _ => draws.Dequeue());
            check(host.Spots.Count == 45 && host.Radius == 30 && host.MapItem == 6688 && host.KeyItem == 2001087 && host.UnlockQuest == 66747,
                $"E27-treasure data: {host.Spots.Count} spots, radius {host.Radius}, map {host.MapItem} -> key {host.KeyItem}, unlock quest {host.UnlockQuest}");
            int replayed = 0, same = 0;
            foreach (var c in doc["cases"]!.AsArray())
            {
                if (c!["toHost"] is not JsonObject to) continue;
                if (c["setQuests"] is JsonArray sq) { completed.Clear(); foreach (var x in sq) completed.Add((int)x!); }
                replayed++;
                var got = host.Handle((JsonObject)to.DeepClone());
                var ok = JsonNode.DeepEquals(got, c["fromHost"]);
                if (ok) same++;
                check(ok, $"E27-treasure replay {(string?)c["name"]}: {got.ToJsonString()} == {c["fromHost"]?.ToJsonString()}");
            }
            check(replayed > 0 && same == replayed && bag.GetValueOrDefault(6688) == (int)setup["bagAfter"]!["6688"]!,
                $"E27-treasure replay: {same}/{replayed} host replies equal the fixture; 陳舊的地圖G1 left {bag.GetValueOrDefault(6688)}");
            var unbound = TreasureHuntHost.Load(projectRoot, _ => true);
            var u = unbound.Handle(new JsonObject { ["op"] = "decipher", ["ctx"] = 1L, ["item"] = 6688L });
            check((string?)u["reason"] == "inventory-unbound" && unbound.Current is null, "E27-treasure unbound inventory refuses decipher: " + u.ToJsonString());
            Environment.SetEnvironmentVariable(TreasureHuntHost.Switch, null);
            var d = unbound.Handle(new JsonObject { ["type"] = "th-op", ["op"] = "dig", ["ctx"] = 9L });
            check((string?)d["reason"] == "treasure-hunt-disabled" && (bool?)d["accepted"] == false && (long?)d["ctx"] == 9,
                "E27-treasure disabled answer: " + d.ToJsonString());
        }
        catch (Exception ex) { check(false, "E27-treasure self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally { Environment.SetEnvironmentVariable(TreasureHuntHost.Switch, before); }
    }
}
