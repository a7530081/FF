using System.Globalization;
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// Projects existing store unlocks into a per-character song and emote collection. A pose is
/// temporary. This module never consumes an item, awards a quest or writes a sightseeing entry.
/// </summary>
internal sealed partial class CollectionActivity : ILocalActivity
{
    internal const string Collections = "OF_COLLECTIONS";
    internal const string Emotes = "OF_E27_EMOTES";
    private const string Root = "data/original-client";
    public string MessageType => "collection-op";

    private sealed record Gesture(int Link, int Timeline, bool Cancellable);
    private sealed record Sight(int Territory, Vector3 Position, float Radius, int Emote, int First, int Last, int Level);
    private sealed record Response(long Ctx, string Op, bool Accepted, string? Reason, object? Data = null)
    {
        public string Type => "collection-result";
    }

    private readonly ActivityContext context;
    private readonly Dictionary<int, Gesture> gestures = [];
    private readonly Dictionary<int, Sight> sights = [];
    private readonly Dictionary<int, int> songs = [];
    private readonly bool collectionsOn;
    private readonly bool emotesOn;
    private (string Owner, string Character, int Territory)? session;
    private string ticket = "";
    private int? activePose;

    private CollectionActivity(ActivityContext context, bool collections, bool emotes)
    {
        this.context = context;
        collectionsOn = collections;
        emotesOn = emotes;
    }

    private static bool Enabled(string key) => Environment.GetEnvironmentVariable(key) == "1";

    internal static CollectionActivity? Attach(ActivityContext context)
    {
        var service = new CollectionActivity(context, Enabled(Collections), Enabled(Emotes));
        if (!service.collectionsOn && !service.emotesOn) return null;
        try
        {
            service.ReadTables();
            return service;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException
            or JsonException or InvalidOperationException or KeyNotFoundException or FormatException or OverflowException)
        {
            context.Log("Collections unavailable: invalid or missing local table (" + e.GetType().Name + ")");
            return null;
        }
    }

    private static bool Clock(int hhmm) => hhmm is >= 0 and <= 2359 && hhmm % 100 < 60;

    private void ReadTables()
    {
        var path = Path.Combine(context.Project, Root);
        // Sight checks also need to validate the action. Reading the table alone never enables poses.
        using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(path, "e27-sys-emotes/emotes.json")));
        var table = source.RootElement;
        foreach (var property in table.GetProperty("emotes").EnumerateObject())
        {
            var id = int.Parse(property.Name, NumberStyles.None, CultureInfo.InvariantCulture);
            var row = property.Value;
            var value = new Gesture(row.GetProperty("unlockLink").GetInt32(), row.GetProperty("timeline0").GetInt32(),
                row.GetProperty("hasCancel").GetBoolean());
            if (id < 1 || value.Link < 0 || value.Timeline < 0 || !gestures.TryAdd(id, value))
                throw new InvalidDataException("Bad emote table");
        }
        if (gestures.Count == 0 || gestures.Count != table.GetProperty("count").GetInt32())
            throw new InvalidDataException("Incomplete emote table");
        if (!collectionsOn) return;

        using var entries = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(path, "e27-sys-collections/sightseeing.json")));
        if (entries.RootElement.GetProperty("schema").GetString() != "e27-sightseeing-v1")
            throw new InvalidDataException("Unknown sightseeing schema");
        foreach (var entry in entries.RootElement.GetProperty("rows").EnumerateArray())
        {
            int Id(string key) => entry.GetProperty(key).GetInt32();
            var position = entry.GetProperty("pos").EnumerateArray().Select(x => x.GetSingle()).ToArray();
            if (position.Length != 3 || !position.All(float.IsFinite)) throw new InvalidDataException("Bad sight position");
            var sight = new Sight(Id("territory"), new(position[0], position[1], position[2]),
                entry.GetProperty("radius").GetSingle(), Id("emote"), Id("min_time"), Id("max_time"), Id("min_level"));
            if (Id("row") < 1 || Id("level_row") < 1 || sight.Territory < 1 || sight.Level < 0 ||
                !float.IsFinite(sight.Radius) || sight.Radius <= 0 || !gestures.ContainsKey(sight.Emote) ||
                !Clock(sight.First) || !Clock(sight.Last) || !sights.TryAdd(Id("row"), sight))
                throw new InvalidDataException("Bad sight definition");
        }
        if (sights.Count == 0) throw new InvalidDataException("Missing sight definitions");

        // Keep the StoreHost item-use path authoritative. A name prefix is not an unlock key.
        if (context.Runs.StoreCatalogue is { } catalog)
            foreach (var (item, unlock) in catalog.UnlockItems)
                if (unlock is { Kind: "orchestrion", Sheet: "Orchestrion", Row: > 0 } &&
                    unlock.Args is [var row, 1, var sourceItem] && row == unlock.Row && sourceItem == item)
                    songs.TryAdd(row, item);
    }

    private static long Number(JsonNode? node) => node is JsonValue value
        ? value.TryGetValue<long>(out var whole) ? whole : value.TryGetValue<int>(out var small) ? small : -1
        : -1;
    private static string? Text(JsonNode? node) =>
        node is JsonValue value && value.TryGetValue<string>(out var text) ? text : null;

    private static bool ValidField(string key, string op) => key switch
    {
        "type" or "ctx" or "op" => true,
        "row" => op is "song-check" or "sight-check" or "perform" or "cancel",
        "emote" => op == "sight-check",
        "ticket" => op is "perform" or "cancel",
        _ => false
    };

    private void Reset()
    {
        session = null;
        activePose = null;
        ticket = "";
    }

    public object Handle(JsonObject message)
    {
        var ctx = Number(message["ctx"]);
        var op = Text(message["op"]) ?? "";
        Response Reject(string why) => new(Math.Max(0, ctx), op.Length <= 24 ? op : "", false, why);
        Response Ok(object data) => new(ctx, op, true, null, data);
        if (ctx < 0 || Text(message["type"]) != MessageType || message.Any(p => !ValidField(p.Key, op)))
            return Reject("bad-message");
        if (op is not ("sync" or "song-check" or "sight-check" or "perform" or "cancel"))
            return Reject("unknown-operation");
        var id = Number(message["row"]);
        if (op != "sync" && (id < 1 || id > int.MaxValue)) return Reject("bad-row");
        var row = (int)id;
        var collections = collectionsOn && Enabled(Collections);
        var emotes = emotesOn && Enabled(Emotes);
        if (!emotes) Reset();
        if (!collections && !emotes) return Reject("collections-disabled");
        if (op is "song-check" or "sight-check" && !collections) return Reject("collections-disabled");
        if (op is "perform" or "cancel" && !emotes) return Reject("emotes-disabled");

        try
        {
            var current = context.Current();
            var identity = context.Op("collection-view");
            if (string.IsNullOrEmpty(identity.OwnerId) || string.IsNullOrEmpty(identity.CharacterId) ||
                identity.CharacterId != current.CharacterId || identity.OwnerId != current.OwnerId)
            {
                Reset();
                return Reject("collection-character-changed");
            }
            var owned = context.Runs.ReadCollection(identity);
            var location = context.Location();
            var key = (current.OwnerId, current.CharacterId, location.Territory);
            if (session != key) Reset();
            if (location.ZonePending || location.DeathReturning || location.Territory <= 0)
            {
                Reset();
                return Reject("collection-transition");
            }
            bool CanUse(int id, Gesture gesture) => gesture.Link == 0 || owned.UnlockLinks.Contains(gesture.Link) ||
                owned.RewardEmotes.GetValueOrDefault(id) == gesture.Link;
            bool songData = collections && songs.Count != 0 && Enabled("OF_STORE");
            bool allowAction = !location.InCombat && !location.InDuty && !location.Mounted;
            if (!allowAction || activePose is int pose && !CanUse(pose, gestures[pose])) Reset();

            if (op == "sync")
            {
                if (emotes && allowAction && !session.HasValue)
                {
                    session = key;
                    ticket = Guid.NewGuid().ToString("N");
                }
                return Ok(new
                {
                    songsLoaded = songData,
                    songRows = songData ? owned.SongRows.Where(songs.ContainsKey).ToArray() : Array.Empty<int>(),
                    emoteRows = emotes ? gestures.Where(g => g.Value.Timeline > 0 && CanUse(g.Key, g.Value)).Select(g => g.Key).Order().ToArray() : [],
                    sightRows = collections ? sights.Where(x => x.Value.Territory == location.Territory).Select(x => x.Key).Order().ToArray() : [],
                    activePose, ticket
                });
            }
            if (op == "song-check")
            {
                if (!songData) return Reject("song-catalog-disabled");
                if (!songs.TryGetValue(row, out var item)) return Reject("song-unknown");
                if (!owned.SongRows.Contains(row)) return Reject("song-locked");
                return Ok(new { row, item, playback = false });
            }
            if (!allowAction) return Reject("collection-busy");
            if (op == "sight-check")
            {
                if (!sights.TryGetValue(row, out var sight)) return Reject("sight-unknown");
                if (location.Territory != sight.Territory) return Reject("sight-territory");
                if (Number(message["emote"]) != sight.Emote) return Reject("sight-emote");
                if (!CanUse(sight.Emote, gestures[sight.Emote])) return Reject("emote-locked");
                if (owned.Level < sight.Level) return Reject("sight-level");
                var distance = Vector3.Distance(location.Feet, sight.Position);
                if (!float.IsFinite(distance) || distance > sight.Radius) return Reject("sight-position");
                var utcNow = context.UtcNow();
                int minutes = WeatherActivity.EtMinuteOfDay(utcNow.ToUnixTimeSeconds());
                if (minutes < 0) return Reject("sight-clock");
                int now = minutes / 60 * 100 + minutes % 60;
                if (!(sight.First <= sight.Last ? now >= sight.First && now <= sight.Last : now >= sight.First || now <= sight.Last))
                    return Reject("sight-time");
                // The source lacks weather requirements. No entry or reward from a preflight.
                var observation = WeatherActivity.At(context, location, utcNow);
                return new Response(ctx, op, false, "sight-weather-unverified",
                    new { row, et = now, observedWeather = observation?.WeatherId, logged = false });
            }
            if (!gestures.TryGetValue(row, out var gesture)) return Reject("emote-unknown");
            if (!CanUse(row, gesture)) return Reject("emote-locked");
            if (gesture.Timeline == 0) return Reject("emote-timeline-unverified");
            if (!session.HasValue || ticket.Length == 0 || Text(message["ticket"]) != ticket)
                return Reject("emote-resync");
            if (op == "cancel")
            {
                if (activePose != row || !gesture.Cancellable) return Reject("pose-not-active");
                activePose = null;
            }
            else activePose = gesture.Cancellable ? row : null;
            ticket = Guid.NewGuid().ToString("N");
            return Ok(new { row, timeline = op == "perform" ? gesture.Timeline : (int?)null, activePose, ticket });
        }
        catch (RuleException ex)
        {
            Reset();
            return Reject(ex.Code);
        }
    }
}
