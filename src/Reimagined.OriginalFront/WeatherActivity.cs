using System.Globalization;
using System.Runtime.CompilerServices;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront;

internal sealed record WeatherReading(int Territory, int WeatherRate, int WeatherId, string Name,
    int Hour, int Minute, long Period, long NextPeriod, bool FixedInDuty);

// Exact integer counterpart of weather_front.py and e27_weather_time_duty.py.
// This is a read-only snapshot, never a client-provided proof of weather or position.
internal sealed partial class WeatherActivity : ILocalActivity
{
    internal const string Switch = "OF_E27_WEATHER_TIME";
    private const string Table = "data/original-client/weather/weather-rates.json";
    private const long HourSeconds = 175;
    private const long PeriodSeconds = HourSeconds * 8;
    private const long DaySeconds = HourSeconds * 24;
    private static readonly ConditionalWeakTable<ActivityContext, WeatherActivity> Observers = new();
    private readonly ActivityContext context;
    private readonly Dictionary<int, Zone>? zones;
    private sealed record Zone(int Rate, Entry[] Entries);
    private sealed record Entry(int Id, int Cumulative, string Name);
    private sealed record Reply(long Ctx, string Op, bool Accepted, string? Reason, WeatherReading? Data = null)
    {
        public string Type => "weather-result";
    }

    public string MessageType => "weather-op";
    private static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";
    public static WeatherActivity? Attach(ActivityContext context) =>
        Enabled ? Observers.GetValue(context, ctx => new WeatherActivity(ctx)) : null;

    private WeatherActivity(ActivityContext context)
    {
        this.context = context;
        try
        {
            using var data = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(context.Project, Table)));
            zones = Parse(data.RootElement);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or JsonException
            or InvalidOperationException or KeyNotFoundException or FormatException or OverflowException)
        {
            context.Log("Weather table unavailable (" + ex.GetType().Name + ")");
        }
    }

    private static Dictionary<int, Zone> Parse(JsonElement root)
    {
        if (root.GetProperty("schema").GetString() != "original-client weather v1")
            throw new InvalidDataException("Weather schema");
        var result = new Dictionary<int, Zone>();
        foreach (var pair in root.GetProperty("territories").EnumerateObject())
        {
            if (!int.TryParse(pair.Name, NumberStyles.None, CultureInfo.InvariantCulture, out var id) || id < 1 ||
                pair.Name != id.ToString(CultureInfo.InvariantCulture)) throw new InvalidDataException("Weather territory");
            var row = pair.Value;
            int rate = row.GetProperty("weatherRate").GetByte();
            var raw = row.GetProperty("entries");
            if (raw.GetArrayLength() is < 1 or > 8) throw new InvalidDataException("Weather entry count");
            var entries = new List<Entry>(raw.GetArrayLength());
            int previous = 0;
            foreach (var item in raw.EnumerateArray())
            {
                if (item.GetArrayLength() != 3) throw new InvalidDataException("Weather row shape");
                int weather = item[0].GetByte(), cumulative = item[1].GetByte();
                string? name = item[2].GetString();
                if (weather == 0 || cumulative <= previous || cumulative > 100 || string.IsNullOrWhiteSpace(name)
                    || name.Any(char.IsControl)) throw new InvalidDataException("Invalid weather distribution");
                entries.Add(new(weather, cumulative, name));
                previous = cumulative;
            }
            if (!result.TryAdd(id, new(rate, entries.ToArray()))) throw new InvalidDataException("Duplicate weather territory");
        }
        if (result.Count == 0) throw new InvalidDataException("No weather territories");
        return result;
    }

    internal static int EtMinuteOfDay(long unixSeconds) =>
        unixSeconds < 0 ? -1 : (int)(unixSeconds % DaySeconds * 60 / HourSeconds);
    internal static int EtHour(long unixSeconds) => unixSeconds < 0 ? -1 : EtMinuteOfDay(unixSeconds) / 60;

    private static uint Value(long unixSeconds)
    {
        // The original function masks each step to 32 bits and uses a logical right shift.
        var increment = EtHour(unixSeconds) switch { < 8 => 8, < 16 => 16, _ => 0 };
        uint input = unchecked((uint)(unixSeconds / DaySeconds * 100 + increment));
        uint step = (input << 11) ^ input;
        return (step >> 8) ^ step;
    }

    private static WeatherReading Compute(Zone row, int id, bool duty, long unixSeconds)
    {
        // The sum in territory 979 is 90. Do not normalize to 100 or deduplicate weather IDs.
        long roll = Value(unixSeconds) % row.Entries[^1].Cumulative;
        var weather = row.Entries.First(e => roll < e.Cumulative);
        long period = unixSeconds - unixSeconds % PeriodSeconds;
        int minute = EtMinuteOfDay(unixSeconds);
        return new(id, row.Rate, weather.Id, weather.Name, minute / 60, minute % 60, period, period + PeriodSeconds, duty);
    }

    // Consumers pass the host's own location and clock snapshot from the same operation.
    internal static WeatherReading? At(ActivityContext context, RoomWarpState location, DateTimeOffset utcNow) =>
        Attach(context)?.Read(location, utcNow.ToUnixTimeSeconds(), out _);

    private WeatherReading? Read(RoomWarpState location, long unixSeconds, out string? reason)
    {
        reason = null;
        if (!Enabled) reason = "weather-disabled";
        else if (location.ZonePending) reason = "weather-zone-pending";
        else if (unixSeconds < 0) reason = "weather-clock";
        else if (zones == null) reason = "weather-data-unavailable";
        else if (!zones.TryGetValue(location.Territory, out var row)) reason = "weather-territory-unavailable";
        else if (location.InDuty && Environment.GetEnvironmentVariable("OF_E27_WEATHER_DUTY") != "1")
            reason = "weather-duty-disabled";
        else if (location.InDuty && row.Entries.Length != 1) reason = "weather-duty-variable";
        else if (!location.InDuty && Environment.GetEnvironmentVariable("OF_WEATHER") == "0")
            reason = "weather-field-disabled";
        else return Compute(row, location.Territory, location.InDuty, unixSeconds);
        // A caller's fixed display fallback cannot prove a weather-dependent condition.
        return null;
    }

    private bool Validate(JsonObject message, out long ctx)
    {
        ctx = 0;
        if (message is null) return false;
        if (message.ContainsKey("ctx"))
        {
            if (message["ctx"] is not JsonValue id) return false;
            if (id.TryGetValue<int>(out var small)) ctx = small;
            else if (!id.TryGetValue<long>(out ctx)) return false;
        }
        if (ctx < 0 || message.Any(p => p.Key is not ("type" or "ctx" or "op")) ||
            message["type"] is not JsonValue route || !route.TryGetValue<string>(out var type) || type != MessageType ||
            message["op"] is not JsonValue action || !action.TryGetValue<string>(out var op) || op != "status")
            return false;
        return true;
    }

    public object Handle(JsonObject message)
    {
        long ctx;
        try
        {
            if (!Validate(message, out ctx)) return new Reply(Math.Max(0, ctx), "", false, "bad-message");
        }
        catch (Exception ex) when (ex is ArgumentException or InvalidOperationException or JsonException)
        {
            // JsonNode may defer detection of duplicate keys until a property is read.
            return new Reply(0, "", false, "bad-message");
        }
        var result = Read(context.Location(), context.UtcNow().ToUnixTimeSeconds(), out var reason);
        return new Reply(ctx, "status", result != null, reason, result);
    }
}
