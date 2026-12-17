using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class BlueBookActivity : ILocalActivity
{
    public const string Switch = BlueMageBook.Switch;
    public string MessageType => "blue-book-op";
    private readonly ActivityContext context;
    private readonly Index? index;

    private sealed record Reply(long Ctx, string Op, bool Accepted, string? Reason, object? Data = null)
    {
        public string Type => "blue-book-result";
    }

    public static BlueBookActivity? Attach(ActivityContext context) => BlueMageBook.On ? new(context) : null;

    private static bool Invalid(Exception e) => e is InvalidDataException or IOException or UnauthorizedAccessException or
        JsonException or FormatException or InvalidOperationException or ArgumentException or KeyNotFoundException or
        OverflowException or RuleException;

    private BlueBookActivity(ActivityContext activity)
    {
        context = activity;
        try { index = Load(context.Project, context.Runs.Catalog); }
        catch (Exception e) when (Invalid(e))
        {
            context.Log("Blue book unavailable (" + e.GetType().Name + ")");
        }
    }

    private static long Number(JsonNode? node)
    {
        if (node is not JsonValue v) return -1;
        if (v.TryGetValue<long>(out var n)) return n;
        if (v.TryGetValue<int>(out var i)) return i;
        return -1;
    }

    private static string Text(JsonNode? node) =>
        node is JsonValue v && v.TryGetValue<string>(out var text) && text is { Length: <= 32 } ? text : "";

    private static bool AllowedField(string key, string op) => key is "type" or "ctx" or "op" ||
        op switch
        {
            "list" => key is "offset" or "limit",
            "inspect" => key is "number" or "action",
            "quest" => key == "quest",
            "loadout-check" => key == "actions",
            _ => false
        };

    public object Handle(JsonObject message)
    {
        long ctx = 0;
        string op = "";
        Reply No(string reason) => new(Math.Max(0, ctx), op, false, reason);
        Reply Ok(object data) => new(ctx, op, true, null, data);
        try
        {
            if (message is null) return No("blue-book-invalid");
            ctx = message.ContainsKey("ctx") ? Number(message["ctx"]) : 0;
            var key = Text(message["op"]);
            if (key is "status" or "list" or "inspect" or "quest" or "loadout-check") op = key;
            if (!BlueMageBook.On) return No("blue-book-disabled");
            if (ctx < 0 || Text(message["type"]) != MessageType || message.Any(x => !AllowedField(x.Key, op)))
                return No("blue-book-invalid");
            if (op.Length == 0) return No("blue-book-operation-disabled");
            if (index is not { } data) return No("blue-book-data-unavailable");
            var request = context.Op("blue-book");
            var owner = context.Current();
            if (string.IsNullOrWhiteSpace(request.OwnerId) || string.IsNullOrWhiteSpace(request.CharacterId) ||
                owner.OwnerId != request.OwnerId || owner.CharacterId != request.CharacterId)
                return No("blue-book-character-changed");
            var area = context.Location();
            if (area.ZonePending || area.Territory <= 0 || area.DeathReturning) return No("blue-book-not-ready");

            // Current() supplies the authoritative, detached career view for this request.
            // Legacy eligibility, completed quests and a held crystal do not teach spells.
            bool Done(int id) => owner.ClientQuests?.Completed.Contains(id) == true;
            bool Paid(int id) => Done(id) && owner.RewardedQuestIds.Contains(id);
            object Progress(int id) => new
            {
                quest = id, active = owner.ClientQuests?.Active.ContainsKey(id) == true,
                completed = Done(id), completedAndPaid = Paid(id),
                legacyCompleted = owner.JobQuests.GetValueOrDefault(id)?.Status == "completed"
            };
            if (op == "status")
            {
                bool combat = owner.UnlockedJobs.Contains(owner.SelectedJobId) &&
                    context.Runs.Catalog.Jobs.Any(j => j.Id == owner.SelectedJobId && j.Id != "BLU" &&
                        j.PartyRole is "tank" or "healer" or "damage");
                int level = combat ? context.Runs.PermanentLevel(owner, owner.SelectedJobId) : 0;
                var source = data.Source;
                return Ok(new
                {
                    spells = data.Sorted.Length, approvedPairs = data.PairCount, relatedQuests = data.ByQuest.Count,
                    activeLimit = BlueMageBook.ActiveLimit, source.ClassJobId, source.RequiredLevel, source.StartingLevel,
                    source.SoulCrystalItemId, issuerTerritory = source.Issuer.TerritoryId,
                    combatClass = combat, levelMet = level >= source.RequiredLevel, mainScenario = Progress(Story),
                    prerequisitesRecorded = level >= source.RequiredLevel && Paid(Story),
                    promotion = Progress(Promotion), legacyQualified = owner.QualifiedJobs.Contains("BLU"),
                    crystalEquipped = owner.ClientInventory?.Get(InvContainers.Equipped, 13)?.ItemId == Soul,
                    limitedJobRegistered = context.Runs.Catalog.Jobs.Any(j => j.Id == "BLU"),
                    originalRouteReachable = context.Runs.QuestPlayable(Promotion),
                    learnedStateAvailable = false, canPromote = false, canLearn = false, canCast = false
                });
            }

            if (op == "list")
            {
                var offset = message.ContainsKey("offset") ? Number(message["offset"]) : 0;
                var limit = message.ContainsKey("limit") ? Number(message["limit"]) : 16;
                if (offset < 0 || offset >= data.Sorted.Length || limit is < 1 or > 24) return No("blue-book-page");
                var rows = data.Sorted.Skip((int)offset).Take((int)limit).ToArray();
                long? next = offset + rows.Length < data.Sorted.Length ? offset + rows.Length : null;
                return Ok(new { total = data.Sorted.Length, offset, next, spells = rows });
            }

            if (op == "inspect")
            {
                if (message.ContainsKey("number") == message.ContainsKey("action")) return No("blue-book-selector");
                Entry? entry;
                if (message.ContainsKey("number"))
                {
                    var number = Number(message["number"]);
                    entry = number > 0 && number <= data.Sorted.Length ? data.Sorted[(int)number - 1] : null;
                }
                else
                {
                    var action = Number(message["action"]);
                    entry = action is > 0 and <= int.MaxValue ? data.ByAction.GetValueOrDefault((int)action) : null;
                }
                return entry == null ? No("blue-book-unknown-spell") : Ok(new
                {
                    spell = entry, previous = entry.Previous == 0 ? null : Progress(entry.Previous),
                    requiredFor = entry.ForQuest == 0 ? null : Progress(entry.ForQuest),
                    hasVerifiedEnemy = false, canLearn = false, canCast = false
                });
            }

            if (op == "quest")
            {
                var id = Number(message["quest"]);
                if (id is <= 0 or > int.MaxValue || !data.ByQuest.TryGetValue((int)id, out var spell))
                    return No("blue-book-unrelated-quest");
                return Ok(new { spell, previous = Progress(spell.Previous), requiredFor = Progress(spell.ForQuest),
                    canLearn = false, canCast = false });
            }

            if (message["actions"] is not JsonArray items || items.Count is 0 or > BlueMageBook.ActiveLimit)
                return No("blue-book-slot-count");
            var seen = new HashSet<int>();
            foreach (var item in items)
            {
                var id = Number(item);
                if (id is <= 0 or > int.MaxValue || !data.ByAction.ContainsKey((int)id))
                    return No("blue-book-unknown-spell");
                if (!seen.Add((int)id)) return No("blue-book-duplicate-spell");
            }
            // There are no verified learning receipts. Valid IDs do not constitute ownership.
            return No("blue-book-no-learned-evidence");
        }
        catch (Exception e) when (Invalid(e)) { return No("blue-book-unavailable"); }
    }
}
