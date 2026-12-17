using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class WeatherActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        string[] flags = [Switch, "OF_WEATHER", "OF_E27_WEATHER_DUTY"];
        var prior = flags.ToDictionary(k => k, Environment.GetEnvironmentVariable);
        try
        {
            RunChecks(project, dir, check);
        }
        catch (Exception ex)
        {
            check(false, "Weather self-test stopped: " + ex.GetType().Name);
        }
        finally
        {
            foreach (var (key, value) in prior) Environment.SetEnvironmentVariable(key, value);
        }
    }

    private static void RunChecks(string project, string dir, Action<bool, string> check)
    {
        // No account or save access. A request should only ever read the clock and position delegates once.
        int clockCalls = 0, locationCalls = 0;
        long unix = 1399;
        var location = new RoomWarpState(128, default, false, false, false, false, false, new HashSet<int>());
        DateTimeOffset Clock() { ++clockCalls; return DateTimeOffset.FromUnixTimeSeconds(unix); }
        RoomWarpState Location() { ++locationCalls; return location; }
        var ctx = new ActivityContext(project, null!, _ => throw new InvalidOperationException(),
            () => throw new InvalidOperationException(), Location, Clock, _ => { });
        void Set(string key, string? value = null) => Environment.SetEnvironmentVariable(key, value);
        Set(Switch);
        Set("OF_WEATHER");
        Set("OF_E27_WEATHER_DUTY");
        check(Attach(ctx) == null && At(ctx, location, DateTimeOffset.UnixEpoch) == null, "Weather defaults off");
        Set(Switch, "true");
        check(Attach(ctx) == null, "Weather requires explicit opt-in");
        Set(Switch, "1");
        var service = Attach(ctx)!;
        check(service.zones?.Count == 1234 && service.zones.Values.Sum(z => z.Entries.Length) == 2553,
            "Weather territory and cumulative entry counts");
        check(ReferenceEquals(service, Attach(ctx)) && !ReferenceEquals(service, Attach(ctx with { })),
            "Weather table is shared by consumers within one bridge, never across bridges");
        var router = new ActivityRouter();
        router.Register(service);
        Reply Ask(JsonObject? query = null)
        {
            object? result = null;
            var m = query ?? new JsonObject { ["type"] = "weather-op", ["op"] = "status", ["ctx"] = 37 };
            if (!router.TryHandle("weather-op", m, answer => result = answer)) throw new InvalidOperationException();
            return (Reply)result!;
        }
        var first = Ask();
        check(first is { Ctx: 37, Type: "weather-result", Accepted: true, Reason: null,
            Data: { Territory: 128, Hour: 7, Minute: 59, Period: 0, NextPeriod: 1400, WeatherId: 2, WeatherRate: 14, FixedInDuty: false } }
            && locationCalls == 1 && clockCalls == 1, "Weather read uses one clock sample and host location");
        check(Ask() == first, "Weather repeats do not mutate the host");
        check(At(ctx, location, DateTimeOffset.FromUnixTimeSeconds(unix)) == first.Data, "Weather consumer and query agree");
        unix = 1400;
        check(Ask().Data is { Hour: 8, Minute: 0, Period: 1400, WeatherId: 3 }, "Weather 8 ET boundary");
        location = location with { Territory = 132 };
        check(Ask().Data is { Territory: 132, WeatherId: 7 }, "Weather changes territory without reattaching");
        location = location with { Territory = 979 };
        check(Ask().Data is { WeatherRate: 142, WeatherId: 1 }, "Weather territory 979 uses cumulative total 90");
        unix = 2800;
        check(Ask().Data is { Hour: 16, Minute: 0, WeatherId: 15 }, "Weather 16 ET boundary");
        foreach (var (t, expected) in new[] { (3149, 1759), (3150, 1800), (4199, 2359), (4200, 0), (5074, 459), (5075, 500) })
        {
            unix = t;
            var w = Ask().Data!;
            check(w.Hour * 100 + w.Minute == expected, "Weather and sightseeing ET time " + t);
        }
        check(Enumerable.Range(0, 4200).All(t => EtMinuteOfDay(t) == t * 1440 / 4200 &&
            EtHour(t) == t / 175 && EtMinuteOfDay(t + 4200) == EtMinuteOfDay(t)) &&
            EtMinuteOfDay(-1) == -1 && EtHour(-1) == -1, "Weather and collection times for every second in one day");
        check(Value(1711111111) == 1866043819 && Value(1999999999) == 3065959187u &&
            Value(2147483648) == 1659508740 && Value(4294967295) == 3319190197u &&
            Value(DateTimeOffset.MaxValue.ToUnixTimeSeconds()) == 2526699038u, "Weather unsigned shifts and future dates");
        check(DaySeconds == E27Market.DaySeconds && PeriodSeconds == E27Market.TickSeconds,
            "Weather and market share day and period durations");
        unix = -1;
        check(Ask().Reason == "weather-clock", "Weather pre-epoch clock refused");
        unix = 4200;
        location = location with { Territory = int.MaxValue };
        check(Ask().Reason == "weather-territory-unavailable", "Weather never credits the front's fallback value");
        location = location with { Territory = 128, ZonePending = true };
        check(Ask().Reason == "weather-zone-pending", "Weather refuses incomplete zone changes");
        location = location with { ZonePending = false };
        Set("OF_WEATHER", "0");
        check(Ask().Reason == "weather-field-disabled" && At(ctx, location, DateTimeOffset.UnixEpoch) == null,
            "Weather field switch matches the front");
        location = location with { InDuty = true, Territory = 1042 };
        check(Ask().Reason == "weather-duty-disabled", "Weather independent duty opt-in");
        Set("OF_E27_WEATHER_DUTY", "1");
        check(Ask().Data is { WeatherId: 15, FixedInDuty: true }, "Weather single-entry duty rate 27");
        location = location with { Territory = 377 };
        check(Ask().Data is { WeatherId: 35, FixedInDuty: true }, "Weather single-entry duty rate 46");
        location = location with { Territory = 132 };
        check(Ask().Reason == "weather-duty-variable", "Weather multi-entry duty not inferred");
        var reads = (clockCalls, locationCalls);
        foreach (var input in new JsonObject[]
        {
            new(), new() { ["type"] = "weather-op", ["op"] = "change" }, new() { ["type"] = 5, ["op"] = "status" },
            new() { ["type"] = "weather-op", ["op"] = null }, new() { ["type"] = "weather-op", ["op"] = new JsonArray() },
            new() { ["type"] = "weather-op", ["op"] = "status", ["ctx"] = "1" },
            new() { ["type"] = "weather-op", ["op"] = "status", ["ctx"] = -1 },
            new() { ["type"] = "weather-op", ["op"] = "status", ["ctx"] = new JsonObject() },
            new() { ["type"] = "weather-op", ["op"] = "status", ["unix"] = 1400 },
            new() { ["type"] = "weather-op", ["op"] = "status", ["territory"] = 128 },
            new() { ["type"] = "weather-op", ["op"] = "status", ["weather"] = 7 },
            new() { ["type"] = "weather-op", ["op"] = "status", ["character"] = "other" }
        })
            check(Ask(input) is { Accepted: false, Reason: "bad-message", Data: null }, "Weather rejects malformed or client-supplied conditions");
        check(Ask(JsonNode.Parse("""{"type":"weather-op","ctx":4,"op":"status","op":"status"}""")!.AsObject())
            is { Accepted: false, Reason: "bad-message", Data: null }, "Weather duplicate JSON properties refused");
        check(reads == (clockCalls, locationCalls), "Weather malformed queries never inspect the character or clock");
        var absent = Attach(ctx with { Project = Path.Combine(dir, "missing-weather-" + Guid.NewGuid().ToString("N")) });
        check(absent != null && absent.Read(location, unix, out var why) == null && why == "weather-data-unavailable", "Weather missing data does not grant conditions");
        foreach (string entries in new[] { "[]", "[[0,100,\"w\"]]", "[[1,0,\"w\"]]", "[[1,50,\"a\"],[2,50,\"b\"]]",
            "[[1,101,\"w\"]]", "[[1,100,\"\"]]", "[[1,100]]" })
        {
            var invalid = false;
            try
            {
                using var doc = JsonDocument.Parse("{\"schema\":\"original-client weather v1\",\"territories\":{\"1\":{\"weatherRate\":1,\"entries\":" + entries + "}}}");
                Parse(doc.RootElement);
            }
            catch (InvalidDataException) { invalid = true; }
            check(invalid, "Weather invalid cumulative table refused");
        }
        var request = JsonNode.Parse("""{"type":"weather-op","ctx":9000000000,"op":"status"}""")!.AsObject();
        location = location with { InDuty = false, Territory = 128 };
        Set("OF_WEATHER", "1");
        check(Ask(request) is { Accepted: true, Ctx: 9000000000, Data.Period: 4200 }, "Weather parsed JSON preserves 64-bit context");
        unix = 5600;
        check(Ask(request) is { Accepted: true, Ctx: 9000000000, Data.Period: 5600 },
            "Weather repeat after a period change uses a fresh host snapshot");
        Set(Switch);
        check(Ask().Reason == "weather-disabled", "Weather retained service honors disabled state");
    }
}
