using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>Look up local quest, unlock and NPC evidence. No service confirmation or editable values.</summary>
internal sealed partial class AppearanceActivity : ILocalActivity
{
    internal const string Switch = "OF_APPEARANCE";
    private static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";
    private readonly ActivityContext context;
    private readonly Book? book;
    public string MessageType => "appearance-op";

    private sealed record Reply(long Ctx, string Op, bool Accepted, string? Reason, object? Data = null)
    {
        public string Type => "appearance-result";
    }

    public static AppearanceActivity? Attach(ActivityContext context) => Enabled ? new(context) : null;

    private AppearanceActivity(ActivityContext context)
    {
        this.context = context;
        try { book = Book.Load(context.Project, context.Runs.StoreCatalogue); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or JsonException
            or InvalidOperationException or KeyNotFoundException or ArgumentException or OverflowException or FormatException)
        {
            context.Log("Appearance references unavailable");
        }
    }

    private static long Number(JsonNode? field)
    {
        if (field is not JsonValue n) return -1;
        if (n.TryGetValue<long>(out var value)) return value;
        return n.TryGetValue<int>(out var small) ? small : -1;
    }

    private static int Id(JsonNode? field) => Number(field) is > 0 and <= int.MaxValue and var n ? (int)n : 0;

    public object Handle(JsonObject message)
    {
        if (message is null) return new Reply(0, "", false, "appearance-invalid-request");
        long ctx = message.ContainsKey("ctx") ? Number(message["ctx"]) : 0;
        string op = message["op"] is JsonValue code && code.TryGetValue<string>(out var word) &&
            word is "status" or "hairstyle" or "npc" ? word : "";
        Reply Reject(string reason) => new(Math.Max(ctx, 0), op, false, reason);
        Reply Show(object data) => new(ctx, op, true, null, data);
        if (!Enabled) return Reject("appearance-disabled");
        if (message["type"] is not JsonValue tag || !tag.TryGetValue<string>(out var type) || type != MessageType || ctx < 0)
            return Reject("appearance-invalid-request");
        if (op == "") return Reject("appearance-unknown-operation");
        if (message.Any(p => p.Key is not ("type" or "op" or "ctx") &&
            !(op == "hairstyle" && p.Key == "item") && !(op == "npc" && p.Key is "instance" or "handler")))
            return Reject("appearance-invalid-request");
        if (book is null) return Reject("appearance-data-unavailable");
        try
        {
            var request = context.Op("appearance-query");
            var current = context.Current();
            if (request.CharacterId != current.CharacterId || request.OwnerId != current.OwnerId)
                return Reject("appearance-character-changed");
            var location = context.Location();
            if (location.ZonePending || location.DeathReturning || location.Territory <= 0)
                return Reject("appearance-location-pending");
            var facts = context.Runs.ReadAppearance(request);
            if (op == "hairstyle")
            {
                int item = Id(message["item"]);
                if (!book.Styles.TryGetValue(item, out var row)) return Reject("appearance-unknown-style");
                return Show(new { item, link = row, unlocked = facts.UnlockLinks.Contains(row), canApply = false });
            }
            if (op == "npc")
            {
                int instance = Id(message["instance"]), handler = Id(message["handler"]);
                if (!book.Routes.TryGetValue((location.Territory, instance, handler), out var route))
                    return Reject("appearance-unknown-route");
                if (!route.Standing) return Reject("appearance-quest-gated");
                if (!route.Matched) return Reject("appearance-placement-unconfirmed");
                return Show(new { location.Territory, instance, handler, kind = "CustomTalk",
                    route.ChocoboRename, canRenamePlayer = false, sceneVerified = false });
            }
            return Show(Status(facts, book));
        }
        catch (Exception e) when (e is RuleException or InvalidOperationException or OverflowException or KeyNotFoundException)
        {
            return Reject("appearance-state-unavailable");
        }
    }

    private static object Status(AppearanceFacts facts, Book book)
    {
        object Quest(AppearanceQuestState q, int level, int area, int issuer, bool classMet) => new
        {
            q.Quest, q.Registered, q.Active, q.Completed, q.Rewarded, q.PrerequisiteMet, levelRequired = level, levelMet = facts.Level >= level,
            classMet = facts.KnownClass ? classMet : (bool?)null, issuerTerritory = area, issuer,
            facts.JournalSpace, unresolvedSteps = true
        };
        return new
        {
            introduction = Quest(facts.Introduction, 15, 128, 1003601, facts.KnownClass),
            followUp = Quest(facts.FollowUp, 50, 129, 1009153, facts.CombatClass),
            facts.Tickets, knownStyles = book.Styles.Count, unlockedStyles = book.Styles.Values.Count(facts.UnlockLinks.Contains),
            fee = (int?)null, canApply = false, canRenamePlayer = false
        };
    }

    private sealed record Route(bool Standing, bool Matched, bool ChocoboRename);

    private sealed class Book
    {
        public Dictionary<int, int> Styles { get; } = [];
        public Dictionary<(int Territory, int Instance, int Handler), Route> Routes { get; } = [];

        public static Book Load(string project, StoreCatalog? attached)
        {
            var root = Path.Combine(project, "data/original-client");
            // Only expose preconditions while the source still describes this route and its unresolved steps.
            CheckQuest(root, 66746, 15, 1, "any", [66209, 66210], 128, 1003601);
            CheckQuest(root, 67109, 50, 34, "all", [66746], 129, 1009153);
            var result = new Book();
            result.ReadStyles(root, attached ?? StoreCatalog.Load(Path.Combine(root, "store/catalogue.json")));
            for (var territory = 128; territory <= 133; territory++)
                result.ReadRoutes(root, territory);
            return result;
        }

        private static void CheckQuest(string root, int quest, int level, int category, string join, int[] previous,
            int territory, int npc)
        {
            using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, $"quests/e27-side-lanoscea/{quest}.json")));
            var q = source.RootElement;
            var requirements = q.GetProperty("requirements");
            var issuer = q.GetProperty("issuer");
            if (q.GetProperty("questId").GetInt32() != quest || q.GetProperty("level").GetInt32() != level ||
                requirements.GetProperty("categoryId").GetInt32() != category ||
                requirements.GetProperty("startClassJobId").ValueKind != JsonValueKind.Null ||
                requirements.GetProperty("previousJoin").GetString() != join ||
                !requirements.GetProperty("previous").EnumerateArray().Select(n => n.GetInt32()).SequenceEqual(previous) ||
                issuer.GetProperty("territoryId").GetInt32() != territory || issuer.GetProperty("enpcBaseId").GetInt32() != npc ||
                !q.GetProperty("rewards").GetProperty("items").EnumerateArray().Any(item =>
                    item.GetProperty("itemId").GetInt32() == 7005 && item.GetProperty("count").GetInt32() == 1) ||
                q.GetProperty("gates").GetArrayLength() == 0)
                throw new InvalidDataException();
        }

        private static bool Hair(StoreUnlockDef? u) => u is
            { Kind: "unlock-link", Sheet: "UnlockLink", Row: > 0, Acs: 41, LogMessage: 4659, EmoteRow: 0, Args: [var row, 1] } && row == u.Row;

        private void ReadStyles(string root, StoreCatalog catalog)
        {
            // An unlock link can also be an emote. Check the stylist message and the actual store definition.
            using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, "store/unlock-items.json")));
            foreach (var property in source.RootElement.GetProperty("items").EnumerateObject())
            {
                var u = StoreCatalog.ParseUnlock(property.Value);
                if (!Hair(u)) continue;
                int item = property.Value.GetProperty("item").GetInt32();
                var actual = catalog.UnlockOf(item);
                if (item <= 0 || property.Name != item.ToString(System.Globalization.CultureInfo.InvariantCulture) ||
                    !Hair(actual) || actual!.Row != u!.Row || Styles.ContainsValue(u.Row) ||
                    catalog.Find(item) is { Category: not "hairstyle" })
                    throw new InvalidDataException();
                Styles.Add(item, u.Row);
            }
            if (Styles.Count == 0 || catalog.Items.Values.Any(p => p.Category == "hairstyle" && !Styles.ContainsKey(p.ItemId)))
                throw new InvalidDataException();
        }

        private void ReadRoutes(string root, int territory)
        {
            using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, $"npcs/{territory}.json")));
            var area = source.RootElement;
            if (area.GetProperty("schema").GetString() != "original-client-npcs/1" ||
                area.GetProperty("territory").GetInt32() != territory)
                throw new InvalidDataException();
            foreach (var npc in area.GetProperty("npcs").EnumerateArray())
            foreach (var link in npc.GetProperty("handlers").EnumerateArray())
            {
                if (link.GetProperty("kind").GetString() != "CustomTalk" || link.GetProperty("evidence").GetString() != "client-sheet")
                    continue;
                int instance = npc.GetProperty("instanceId").GetInt32(), handler = link.GetProperty("handlerId").GetInt32();
                if (instance <= 0 || handler <= 0) throw new InvalidDataException();
                bool matched = npc.TryGetProperty("levelRow", out var row) && row.ValueKind == JsonValueKind.Object &&
                    row.GetProperty("match").GetString() == "instanceId" && row.GetProperty("row").GetInt32() == instance &&
                    row.GetProperty("territory").GetInt32() == territory;
                bool standing = npc.GetProperty("spawn").GetProperty("policy").GetString() == "standing";
                bool chocobo = handler == 721030 && link.GetProperty("label").GetString() == "CmnDefChocoboRename_00134";
                Routes.Add((territory, instance, handler), new Route(standing, matched, chocobo));
            }
        }
    }
}
