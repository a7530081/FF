using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed record CompanyReply(long Ctx, string Op, bool Accepted, string? Reason, object? Data)
{
    public string Type => "company-result";
}
internal sealed record CompanyProfile(CompanyBalance Account, CompanyIdentity? Identity, CompanyGrade? Grade);
internal sealed record CompanyQuote(CompanyStock Item, string? Block, long? Revision, string? Ticket);
internal sealed record CompanyQuestCheck(CompanyQuestGate Gate, string? Block);

internal sealed partial class CompanyActivity(ActivityContext context, CompanyActivityCatalog? data) : ILocalActivity
{
    public string MessageType => "company-op";
    // A revision can be shared by two different characters. Bind a single outstanding
    // exchange to the current actor as well as the exact quoted stock row.
    private sealed record Quote(string Ticket, string Owner, string Character, CompanyStock Item, long Revision,
        DateTimeOffset Issued);
    private Quote? pending;

    public static CompanyActivity? Attach(ActivityContext context)
    {
        if (!CompanyActivityRules.Enabled) return null;
        try { return new(context, context.Runs.LoadCompanyCatalog(context.Project)); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or RuleException or InvalidDataException)
        {
            context.Log("Company data unavailable. No enlistment or exchange was authorized.");
            return new(context, null);
        }
    }

    private static bool Number(JsonNode? value, out long result)
    {
        result = -1;
        if (value is not JsonValue node) return false;
        if (node.TryGetValue<long>(out result)) return result >= 0;
        if (!node.TryGetValue<int>(out int n)) return false;
        result = n;
        return n >= 0;
    }

    public object Handle(JsonObject message)
    {
        long ctx = 0;
        string op = "";
        CompanyReply Reject(string why) => new(ctx, op, false, why, null);
        CompanyReply Respond(object value) => new(ctx, op, true, null, value);
        bool Key(string key, out int result)
        {
            result = 0;
            if (!Number(message[key], out long n) || n > int.MaxValue) return false;
            result = (int)n;
            return true;
        }
        bool Shape(params string[] required) => message.Count == required.Length + (message.ContainsKey("ctx") ? 3 : 2)
            && required.All(message.ContainsKey);

        try
        {
            if (!CompanyActivityRules.Enabled) return Reject("company-disabled");
            if (data == null) return Reject("company-data-unavailable");
            if (message is null || message["type"] is not JsonValue type || !type.TryGetValue<string>(out var route)
                || route != MessageType || message["op"] is not JsonValue action ||
                !action.TryGetValue<string>(out var command) || command is not { Length: > 0 and <= 24 })
                return Reject("company-invalid-input");
            op = command;
            if (message.ContainsKey("ctx") && !Number(message["ctx"], out ctx))
            {
                ctx = 0;
                return Reject("company-invalid-context");
            }
            bool shape = op switch
            {
                "status" => Shape(),
                "list" => Shape("category"),
                "quote" => Shape("category", "subrow"),
                "exchange" => Shape("category", "subrow", "instance", "revision", "ticket"),
                "quest-check" => Shape("quest"),
                _ => false
            };
            if (!shape) return Reject("company-invalid-operation-or-fields");

            var actor = context.Op("company-" + op);
            var balance = context.Runs.CompanyStatus(actor);
            if (op == "status")
                return Respond(new CompanyProfile(balance, data.Company(balance.Company),
                    balance.Rank is int grade ? data.Grade(balance.Company, grade) : null));
            if (op == "quest-check")
            {
                if (!Key("quest", out int id) || data.Gate(id) is not { } gate)
                    return Reject("company-no-quest-gate");
                // This checks only the GC part. It neither accepts nor grants the quest.
                string? blocked = balance.Company == 0 ? "company-enlistment-unverified"
                    : gate.Company != balance.Company ? "company-wrong-company"
                    : gate.MinimumRank.HasValue && !balance.Rank.HasValue ? "company-account-unverified"
                    : balance.Rank < gate.MinimumRank ? "company-rank-too-low" : null;
                return Respond(new CompanyQuestCheck(gate, blocked));
            }
            if (!Key("category", out int category)) return Reject("company-invalid-category");
            if (op == "list")
            {
                if (balance.Company == 0) return Reject("company-enlistment-unverified");
                var items = data.List(balance.Company, category);
                return items.Length == 0 ? Reject("company-category-unavailable") : Respond(items);
            }
            if (!Key("subrow", out int subrow) || data.Find(category, subrow) is not { } row)
                return Reject("company-invalid-stock");
            var block = RunService.CompanyStockBlock(balance, row);
            if (op == "quote")
            {
                pending = block == null && balance.Revision is long stamp
                    ? new(Guid.NewGuid().ToString("N"), actor.OwnerId, actor.CharacterId, row, stamp, context.UtcNow()) : null;
                return Respond(new CompanyQuote(row, block, balance.Revision, pending?.Ticket));
            }
            if (block is not null) return Reject(block);
            if (!Number(message["revision"], out long revision)) return Reject("company-invalid-revision");
            if (!Key("instance", out int instance) || data.Desk(row.Company) is not { } desk || desk.Instance != instance)
                return Reject("company-wrong-merchant");
            var key = pending;
            if (key == null || message["ticket"] is not JsonValue token || !token.TryGetValue<string>(out var ticket) ||
                ticket != key.Ticket || key.Owner != actor.OwnerId || key.Character != actor.CharacterId ||
                key.Item != row || key.Revision != revision || revision != balance.Revision)
                return Reject("company-invalid-quote");
            pending = null;
            var age = context.UtcNow() - key.Issued;
            if (age < TimeSpan.Zero || age > TimeSpan.FromSeconds(30)) return Reject("company-quote-expired");
            var site = context.Location();
            if (site.InCombat || site.InDuty || site.Mounted || site.DeathReturning || site.ZonePending ||
                site.Territory != desk.Territory || !(Vector3.DistanceSquared(site.Feet, desk.Position) <= 36f))
                return Reject("company-merchant-out-of-reach");
            var current = context.Current();
            if (current.CharacterId != actor.CharacterId || current.OwnerId != actor.OwnerId)
                return Reject("company-actor-changed");
            return Respond(context.Runs.ExchangeCompanyItem(actor, data, category, subrow, instance, revision));
        }
        catch (RuleException error) { return Reject(error.Code); }
        catch (Exception e) when (e is JsonException or ArgumentException or InvalidOperationException or FormatException or OverflowException)
        {
            return Reject("company-invalid-input");
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            return Reject("company-storage-unavailable");
        }
    }
}
