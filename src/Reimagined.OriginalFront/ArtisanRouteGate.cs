using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>Check the confirmed introduction step against the loaded NPC placement and the
/// character's actual quest state. The grant and inventory transaction stay in RunService.</summary>
public sealed partial class ArtisanRouteGate
{
    private const string PlanHash = "BC3DE1438CD762E02460B9AB84D77CD2D0972BAC6F84A5DA4E1BA031410D73AB";
    private sealed record Site(string Op, int Npc, int Instance, int Territory, Vector3 Position, int Scene);
    private readonly Dictionary<(int Quest, int Seq), Site> sites = [];
    private readonly HashSet<int> protectedIds = [];
    public QuestCatalog Catalog { get; private set; }

    private ArtisanRouteGate(QuestCatalog original) => Catalog = original;
    private static bool Enabled => Environment.GetEnvironmentVariable("OF_DOH") == "1" &&
        Environment.GetEnvironmentVariable("OF_DOH_INTRO") == "1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW") == "1";
    public bool Contains(int id) => protectedIds.Contains(id);

    public static ArtisanRouteGate Attach(QuestCatalog original, ArtisanCatalog? data, string project,
        TerritoryCatalog territories, Action<string> say)
    {
        var gate = new ArtisanRouteGate(original);
        if (data is null || !Enabled) return gate;
        foreach (var job in data.Classes)
        {
            gate.protectedIds.Add(job.GuildQuest);
            gate.protectedIds.Add(job.IntroQuest);
        }
        try
        {
            var text = File.ReadAllText(Path.Combine(project, "work/codex/integration/artisan-front/plans.json"))
                .ReplaceLineEndings("\n");
            if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))) != PlanHash)
                throw new InvalidDataException("Unreviewed artisan plan.");
            using var plan = JsonDocument.Parse(text);
            if (plan.RootElement.GetProperty("schema").GetInt32() != 1) throw new InvalidDataException();
            foreach (var row in plan.RootElement.GetProperty("quests").EnumerateArray())
            {
                var q = row.GetProperty("questId").GetInt32();
                var job = data.Find(row.GetProperty("class").GetString()!) ?? throw new InvalidDataException();
                var guild = q == job.GuildQuest;
                if (q != job.IntroQuest && !guild) throw new InvalidDataException();
                foreach (var step in row.GetProperty("steps").EnumerateArray())
                {
                    int I(string key) => step.GetProperty(key).GetInt32();
                    var seq = I("seq");
                    var scene = step.GetProperty("scenes").EnumerateArray().Single().GetInt32();
                    var npc = I("npc"); var instance = I("instance"); var territory = I("territory");
                    var pos = step.GetProperty("position").EnumerateArray().Select(p => p.GetSingle()).ToArray();
                    string operation = guild || seq == 255 ? "complete" : "accept";
                    if (seq is not (0 or 255) || guild && seq != 0 || step.GetProperty("op").GetString() != operation ||
                        npc != (seq == 0 ? job.Issuer : job.Receiver) || instance <= 0 || !territories.Maps.ContainsKey(territory) ||
                        territories.Npcs.Find(territory, npc, instance) is not { } actor ||
                        pos.Length != 3 || Vector3.DistanceSquared(new Vector3(pos[0], pos[1], pos[2]), actor.Position) > 0.0001f ||
                        !gate.sites.TryAdd((q, seq), new Site(operation, npc, instance, territory, actor.Position, scene)))
                        throw new InvalidDataException($"Unverified artisan placement {q}/{seq}.");
                }
            }
            if (gate.sites.Count != data.Classes.Count * 3) throw new InvalidDataException();
            gate.Catalog = data.WithIntroductions(original);
            gate.AttachHandIns(data, project, territories, say);
        }
        catch (Exception e) when (e is IOException or InvalidDataException or JsonException or InvalidOperationException
            or ArgumentException or UnauthorizedAccessException or KeyNotFoundException)
        {
            gate.sites.Clear();
            say("Artisan introductions unavailable: " + e.GetType().Name);
        }
        return gate;
    }

    public bool Allow(int id, string op, JsonObject message, int territory, Vector3? feet, Func<QuestSnapshot> read)
    {
        if (!Contains(id)) return true;
        if (!Enabled || feet is not { } current || op is not ("accept" or "complete") ||
            message["seq"] is not JsonValue seqValue || !seqValue.TryGetValue<int>(out var seq) ||
            !sites.TryGetValue((id, seq), out var site) || site.Op != op || territory != site.Territory ||
            !(Vector3.DistanceSquared(site.Position, current) <= 36f) ||
            message["type"] is not JsonValue type || !type.TryGetValue<string>(out var kind) || kind != "quest-op" ||
            message["op"] is not JsonValue command || !command.TryGetValue<string>(out var name) || name != op) return false;
        static bool Integer(JsonNode? v, int expected) => v is JsonValue n && n.TryGetValue<int>(out var value) && value == expected;
        if (message["ctx"] is not JsonValue context ||
            !context.TryGetValue<int>(out _) && !context.TryGetValue<long>(out _) ||
            !Integer(message["questId"], id) || !Integer(message["npc"], site.Npc) ||
            !Integer(message["instance"], site.Instance) || !Integer(message["scene"], site.Scene) ||
            message["scenes"] is not JsonArray { Count: 1 } scenes || !Integer(scenes[0], site.Scene) ||
            !Integer(message["result"], 1) || message["cancelled"] is not null ||
            message.Any(p => p.Key is not ("type" or "ctx" or "op" or "questId" or "npc" or "instance" or
                "seq" or "scene" or "scenes" or "result" or "choice"))) return false;
        if (op == "accept" ? message.ContainsKey("choice") : !Integer(message["choice"], seq == 0 ? 0 : -1)) return false;
        var snapshot = read();
        if (snapshot.Completed.Contains(id) || Catalog.Find(id) is not { } q ||
            snapshot.Level < q.Level || !q.Previous.All(snapshot.Completed.Contains)) return false;
        var active = snapshot.Active.Where(e => e.Quest == id).ToArray();
        return seq == 0 ? active.Length == 0 : active is [{ Seq: 255 }];
    }
}
