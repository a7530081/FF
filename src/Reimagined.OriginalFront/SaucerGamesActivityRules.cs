using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class SaucerGamesActivity
{
    private const string Layout = "data/original-client/npcs/144.json";
    private const string Challenges = "work/codex/systems/gold-saucer/round25-challenge/verified.json";

    private sealed record Station(int Territory, int Placement, int BaseId, Vector3 Point, int? Table, int? Machine)
    {
        // Local tolerance, not a claim about the client interaction radius.
        internal bool Near(RoomWarpState here) => Near(here.Territory, here.Feet);
        internal bool Near(int territory, Vector3 feet) => territory == Territory &&
            Vector3.DistanceSquared(feet, Point) <= 4f * 4f;
        internal object Describe() => new { placement = Placement, baseId = BaseId, table = Table, machine = Machine };
    }

    private static Dictionary<int, Station> ReadStations(string project)
    {
        var result = new Dictionary<int, Station>();
        static Vector3 Position(JsonElement row, Vector3 expected)
        {
            if (row.GetArrayLength() != 3) throw new InvalidDataException("station-position");
            var point = new Vector3(row[0].GetSingle(), row[1].GetSingle(), row[2].GetSingle());
            if (!(Vector3.DistanceSquared(expected, point) < .001f * .001f))
                throw new InvalidDataException("station-position");
            return point;
        }

        using var tables = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, Layout)));
        var root = tables.RootElement;
        if (root.GetProperty("territory").GetInt32() != 144 || root.GetProperty("schema").GetString() != "original-client-npcs/1")
            throw new InvalidDataException("table-territory");
        var placed = root.GetProperty("eobjs").EnumerateArray().ToLookup(e => e.GetProperty("instanceId").GetInt32());
        void Table(int placement, int expected, int index, Vector3 point)
        {
            var row = placed[placement].Single();
            if (row.GetProperty("eobjBaseId").GetInt32() != expected ||
                row.GetProperty("evidence").GetProperty("position").GetString() != "client-layout")
                throw new InvalidDataException("table-source");
            result.Add(placement, new(144, placement, expected, Position(row.GetProperty("position"), point), index, null));
        }

        // CustomTalk 721443 and the three solo_table bindings.
        Table(7742737, 2009669, 0, new(54.2457f, 21.3473f, 80.3082f));
        Table(7780979, 2009707, 1, new(59.9221f, 21.3473f, 78.0498f));
        Table(7780980, 2009708, 2, new(61.3564f, 21.3473f, 84.7333f));

        using var challenge = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, Challenges)));
        var machines = challenge.RootElement.GetProperty("machines");
        var points = challenge.RootElement.GetProperty("points");
        if (points.GetArrayLength() != 4) throw new InvalidDataException("machine-count");
        void Machine(int machine, int expected, int placement, Vector3 point)
        {
            var binding = machines.GetProperty(machine.ToString(System.Globalization.CultureInfo.InvariantCulture));
            var row = points.EnumerateArray().Single(p => p.GetProperty("placement").GetInt32() == placement);
            if (binding.GetProperty("object").GetInt32() != expected ||
                binding.GetProperty("placements").GetArrayLength() != 2 ||
                !binding.GetProperty("placements").EnumerateArray().Any(p => p.GetInt32() == placement) ||
                row.GetProperty("object").GetInt32() != expected || row.GetProperty("zone").GetInt32() != 388 ||
                row.GetProperty("kind").GetInt32() != 45 || row.GetProperty("layer").GetInt32() != 109831 ||
                row.GetProperty("include").GetInt32() != 97642)
                throw new InvalidDataException("machine-source");
            result.Add(placement, new(388, placement, expected, Position(row.GetProperty("xyz"), point), null, machine));
        }

        Machine(2359301, 2006037, 6099249, new(41.88718f, .19990f, 13.87455f));
        Machine(2359301, 2006037, 6154928, new(32.80517f, .19990f, 9.41359f));
        Machine(2359302, 2005423, 6099247, new(24.30111f, .19999f, 23.89750f));
        Machine(2359302, 2005423, 6154927, new(32.76335f, .19999f, 29.38274f));
        return result;
    }

    private Station? FindStation(JsonObject msg, RoomWarpState here)
    {
        long placement = Number(msg["placement"]);
        return placement is > 0 and <= int.MaxValue && stations.TryGetValue((int)placement, out var station)
            && station.Near(here) ? station : null;
    }

    // Inspection is a query, never an admission or award. No trusted party currently supplies the
    // machine's hit observations, the weekly judging table, the race entrants or the live GATE clock.
    private Reply Inspect(long ctx, string op, Career actor, RoomWarpState here, bool fashionUnlocked, JsonObject msg)
    {
        Reply No(string reason) => new(ctx, op, false, reason);
        Reply Preview(string missing, object rules) => new(ctx, op, true, null, new { playable = false, missing, rules });
        switch (op)
        {
            case "challenge.inspect":
            {
                var station = FindStation(msg, here);
                if (station?.Machine is not int machine) return No("wrong-machine");
                var tier = Number(msg["difficulty"]);
                if (tier is < 0 or > 2) return No("bad-difficulty");
                var i = (int)tier;
                string[] tiers = ["泰坦", "毛爾波爾", "仙人掌怪"];
                string[] speeds = ["非常快", "快", "慢"];
                return Preview("verified-fee-and-hit-events", new
                {
                    placement = station.Placement, machine, difficulty = tiers[i],
                    attempts = machine == 2359301 ? 4 + i : (int?)null,
                    speed = machine == 2359302 ? speeds[i] : null,
                    requiredGauge = 0
                });
            }
            case "fashion.inspect":
            {
                if (!fashionUnlocked) return No("fashion-locked");
                if (actor.ClientInventory == null) return No("inventory-unavailable");
                // Main hand, five armour slots and five accessories. Exclude secondary, waist and job stone.
                int[] slots = [0, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12];
                var worn = slots.Where(s => actor.ClientInventory.Get(InvContainers.Equipped, s)
                    is { ItemId: > 0, Quantity: > 0 }).ToArray();
                return Preview("weekly-theme-and-judging", new { slots, worn, weeklyLimit = 4, highScore = 80, maxScore = 100 });
            }
            case "minions.inspect":
            {
                if (actor.ClientStore?.Minions is not { } owned) return No("collection-unavailable");
                int count = owned.Count(n => n > 0);
                return Preview(count < 3 ? "three-owned-species" : "arena-observations", new
                {
                    species = count, minimum = 3, rosterReady = count >= 3, tutorial = 552, stage = 1, territory = 506
                });
            }
            case "race.inspect":
            {
                // The tutorial is distinct from ordinary registered races. A mount is not a race bird.
                if (!msg.ContainsKey("rank"))
                    return Preview("race-tutorial-observations", new { tutorial = 481, objectives = Enumerable.Range(114, 8).ToArray() });
                var rank = Number(msg["rank"]);
                if (rank is < 2 or > 14) return No("unsupported-rank");
                return Preview("registered-bird-rating-track-and-fee", new { rank, entrants = 8, breedingRetirementLevel = 40 });
            }
            case "gate.inspect":
            {
                // Guidance rows, not minutes. The two historical activities do not join these pools.
                var pool = Number(msg["pool"]);
                string[] events = pool switch
                {
                    36 => ["搶救小雛鳥大作戰", "空軍裝甲駕駛員", "登高跳跳樂大挑戰（尼姆浮游遺跡風格）"],
                    37 => ["必中一閃快刀斬魔", "暴風倖存者", "登高跳跳樂大挑戰（貝拉哈迪亞遺跡風格）"],
                    38 => ["空軍裝甲駕駛員", "必中一閃快刀斬魔", "登高跳跳樂大挑戰（風精靈領風格）"],
                    _ => []
                };
                if (events.Length == 0) return No("unknown-pool");
                return Preview("actual-schedule-and-enrolment", new { pool, events });
            }
            default: return No("unknown-operation");
        }
    }
}
