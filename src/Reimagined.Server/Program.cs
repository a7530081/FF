using System.Net;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading.RateLimiting;
using Microsoft.AspNetCore.RateLimiting;
using Reimagined.Runs;

namespace Reimagined.Server;

public static class Program
{
    internal static readonly JsonSerializerOptions JsonOptions = CreateJsonOptions();

    public static async Task Main(string[] args)
    {
        var project = Option(args, "--project-root") ?? FindProject();
        var directory = Option(args, "--data-directory") ?? Option(args, "--state") ?? Path.Combine(project, "state/server-v31");
        var listen = Option(args, "--listen") ?? "http://127.0.0.1:17431";
        if (!Uri.TryCreate(listen, UriKind.Absolute, out var endpoint) || endpoint.Scheme != "http")
            throw new ArgumentException("Use an explicit http listen URL.");
        var local = endpoint.Host == "localhost" || IPAddress.TryParse(endpoint.Host, out var ip) && IPAddress.IsLoopback(ip);
        if (!local && !args.Contains("--allow-lan")) throw new ArgumentException("LAN binding requires --allow-lan.");
        var jobsDirectory = Path.Combine(project, "data/jobs");
        // Data-driven job layer: catalogs listed in data/jobs/catalog-manifest.json plus curated kits, level tables and strategies.
        var catalog = JobData.LoadManifest(jobsDirectory);
        if (Environment.GetEnvironmentVariable("OF_E28_BLM_KIT") == "1" && !E28BlmKit.Apply(catalog, jobsDirectory)) throw new InvalidDataException("Missing BLM kit");   // E28 kit-BLM hook
        if (Environment.GetEnvironmentVariable("OF_E28_WHM_KIT") == "1" && !E28WhmKit.Apply(catalog, jobsDirectory)) throw new InvalidDataException("Missing WHM kit");   // E28 kit-WHM hook
        var sessions = new SessionStore(Path.Combine(directory, "sessions.json"));
        var appearance = JsonSerializer.Deserialize<CharacterAppearanceOptions>(File.ReadAllText(Path.Combine(project,"config/characters/appearance.json")),JsonOptions);
        if (appearance?.Identities==null || !appearance.Supports(new CharacterAppearance()))
            throw new InvalidDataException("The playable appearance catalogue must include its default face and hair.");
        // The authority owns its save for its lifetime: state in memory, persisted by a dedicated writer.
        using var runs = new RunService(catalog, Path.Combine(directory, "careers.json"), Reimagined.Combat.CombatCapabilities.Supports,
            appearanceOptions:appearance, saveMode: SaveMode.Deferred);
        var configuredRoute = Option(args, "--encounters");
        var paths = configuredRoute is null
            ? new[] { Path.Combine(project, "config/dungeons/totorak-study.json"), Path.Combine(project, "config/dungeons/windcut-quarry.json"),
                Path.Combine(project,"config/dungeons/eight-party-drill.json") }
            : new[] { configuredRoute };
        var encounters = new EncounterSettings(paths.Select(path => JsonSerializer.Deserialize<EncounterSet>(File.ReadAllText(path), JsonOptions)
            ?? throw new InvalidDataException($"Invalid encounter set: {path}")).ToArray(),
            JsonSerializer.Deserialize<EncounterSet[]>(File.ReadAllText(Path.Combine(project,"config/job-trials.json")),JsonOptions),
            JsonSerializer.Deserialize<EncounterSet[]>(File.ReadAllText(Path.Combine(project,"config/story/battle-routes.json")),JsonOptions),
            JsonSerializer.Deserialize<EncounterSet[]>(File.ReadAllText(Path.Combine(project,"config/travel/field-hunts.json")),JsonOptions),
            catalog.NativeItems.Where(item=>item.Slot!=null).Select(item=>item.AsEquipment()));
        var travel = new FieldTravel(
            JsonSerializer.Deserialize<HuntingGround[]>(File.ReadAllText(Path.Combine(project,"config/travel/fields.json")),JsonOptions)!,
            JsonSerializer.Deserialize<RideBook>(File.ReadAllText(Path.Combine(project,"config/travel/mounts.json")),JsonOptions)!,
            Path.Combine(project,"state/conversion-cache/field-hunts"),encounters.FieldRoutes,
            FieldFlight.Load(Path.Combine(project,"config/travel/flight.json")));
        // Original collision and scene markers (Ul'dah 130/131, Toto-Rak f1r1): loaded once, shared read-only. The
        // derived walk graph for bound combat scenes is built in the background; movement works before it is ready.
        var territories = TerritoryCatalog.Load(project);
        territories.StartCombatGraphs(encounters.Routes.Concat(encounters.JobTrials).Concat(encounters.StoryRoutes).Concat(encounters.FieldRoutes));
        using var storyFile = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,"config/story/campaign.json")));
        var campaign = new Campaign(storyFile.RootElement);
        var builder = WebApplication.CreateBuilder(new WebApplicationOptions { Args = [], ContentRootPath = project });
        builder.WebHost.UseUrls(listen);
        builder.WebHost.ConfigureKestrel(options => options.Limits.MaxRequestBodySize = 32 * 1024);
        builder.Services.ConfigureHttpJsonOptions(options =>
        {
            options.SerializerOptions.PropertyNamingPolicy = JsonNamingPolicy.CamelCase;
            options.SerializerOptions.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        });
        builder.Services.AddSingleton(catalog);
        builder.Services.AddSingleton(runs);
        builder.Services.AddSingleton(encounters);
        builder.Services.AddSingleton(campaign);
        builder.Services.AddSingleton(travel);
        builder.Services.AddSingleton(territories);
        builder.Services.AddSingleton<AuthorityHost>();
        builder.Services.AddHostedService(provider => provider.GetRequiredService<AuthorityHost>());
        builder.Services.AddRateLimiter(options =>
        {
            options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
            options.AddFixedWindowLimiter("session", limiter =>
            {
                limiter.PermitLimit = 30;
                limiter.Window = TimeSpan.FromMinutes(1);
                limiter.QueueLimit = 0;
                limiter.AutoReplenishment = true;
            });
        });
        var app = builder.Build();
        app.Use(async (context, next) =>
        {
            try
            {
                if (context.Request.Path.StartsWithSegments("/api") && context.Request.Path != "/api/session")
                {
                    var authorization = context.Request.Headers.Authorization.ToString();
                    var owner = authorization.StartsWith("Bearer ", StringComparison.Ordinal)
                        ? sessions.Authenticate(authorization[7..]) : null;
                    if (owner is null) throw new UnauthorizedAccessException("A valid bearer token is required.");
                    context.Items["owner"] = owner;
                }
                context.Response.Headers.CacheControl = "no-store";
                await next(context);
            }
            catch (Exception error) when (!context.Response.HasStarted && error is RuleException or UnauthorizedAccessException or JsonException or BadHttpRequestException or KeyNotFoundException or ArgumentException)
            {
                context.Response.StatusCode = error is UnauthorizedAccessException ? 401 : error is RuleException { Code: "character-owner-mismatch" } ? 403 : 400;
                await context.Response.WriteAsJsonAsync(new { accepted = false,
                    reason = error is RuleException rule ? rule.Code : "invalid-request", detail = error.Message });
            }
        });
        app.UseRateLimiter();
        app.UseWebSockets(new WebSocketOptions { KeepAliveInterval = TimeSpan.FromSeconds(20) });
        app.MapGet("/health", () => Results.Json(new { status = "ok", designVersion = "3.1", tickRate = AuthorityHost.TickRate }));
        app.MapPost("/api/session", async (HttpContext context) =>
        {
            var request = await context.Request.ReadFromJsonAsync<SessionRequest>(JsonOptions) ?? new SessionRequest();
            return Results.Json(sessions.Open(request.ResumeToken));
        }).RequireRateLimiting("session");
        app.MapGet("/api/catalog", () => Results.Json(catalog, JsonOptions));
        app.MapGet("/api/adventure", () => Results.Json(new
        {
            routeId = encounters.Default.Dungeon.Id,
            minimumLevel = encounters.Default.Dungeon.MinimumPermanentLevel,
            content = encounters.Default.Adventure,
            stages = encounters.Default.Describe().Stages,
            mainScenario = campaign.Document,
            routes = encounters.Routes.Select(route => route.Describe(territories.CombatSceneFor(route))),
            storyRoutes = encounters.StoryRoutes.Select(route => route.Describe(territories.CombatSceneFor(route))),
            jobTrials = encounters.JobTrials.Select(route => route.Describe(territories.CombatSceneFor(route))),
            fieldRoutes = encounters.FieldRoutes.Select(route => route.Describe(territories.CombatSceneFor(route))),
            fields = travel.Zones.Values, rides = travel.Book,
            equipment = encounters.Equipment.Values,
            quests = encounters.Quests.Values
        }, JsonOptions));
        app.MapGet("/api/characters", (HttpContext context, AuthorityHost host) => Results.Json(new { characters = host.Characters(Owner(context)) }));
        app.MapPost("/api/characters", async (HttpContext context, AuthorityHost host) =>
        {
            var request = await context.Request.ReadFromJsonAsync<CreateCharacterRequest>(JsonOptions)
                ?? throw new RuleException("missing-character-request", "A character request is required.");
            return Results.Json(await host.CreateAsync(Owner(context), request), JsonOptions);
        });
        app.MapGet("/api/state", async (HttpContext context, AuthorityHost host) =>
            Results.Json(await host.StateAsync(Owner(context), context.Request.Query["characterId"].ToString()), JsonOptions));
        app.MapGet("/api/build-previews", (HttpContext context) =>
        {
            var id = context.Request.Query["routeId"].ToString();
            var route = id.Length==0 ? encounters.Default : encounters.Routes.FirstOrDefault(r=>r.Dungeon.Id==id)
                ?? throw new RuleException("unknown-route","Unknown dungeon.");
            return Results.Json(runs.PreviewStartingBuilds(Owner(context),
                context.Request.Query["characterId"].ToString(),route.Dungeon),JsonOptions);
        });
        app.MapPost("/api/command", async (HttpContext context, AuthorityHost host) =>
        {
            var command = await context.Request.ReadFromJsonAsync<ClientCommand>(JsonOptions)
                ?? throw new RuleException("missing-command", "A command is required.");
            return Results.Json(await host.CommandAsync(Owner(context), command), JsonOptions);
        });
        app.Map("/api/stream", StreamState);
        await app.RunAsync();
        // Hosted services (the tick loop) have stopped; `using` disposes runs next, which flushes the save writer.
    }

    private static async Task StreamState(HttpContext context)
    {
        if (!context.WebSockets.IsWebSocketRequest) { context.Response.StatusCode = 400; return; }
        var host = context.RequestServices.GetRequiredService<AuthorityHost>();
        var characterId = context.Request.Query["characterId"].ToString();
        var owner = Owner(context);
        var lease = await host.AcquireStreamAsync(owner, characterId);
        using var socket = await context.WebSockets.AcceptWebSocketAsync();
        using var cancellation = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
        try
        {
            var send = SendStates();
            var receive = ReceiveClose();
            await Task.WhenAny(send, receive);
            cancellation.Cancel();
            await Task.WhenAll(send, receive);
        }
        catch (Exception error) when (error is OperationCanceledException or WebSocketException or IOException) { }
        finally { await host.ReleaseStreamAsync(characterId, lease); }

        async Task SendStates()
        {
            using var timer = new PeriodicTimer(TimeSpan.FromMilliseconds(50));
            while (socket.State == WebSocketState.Open && await timer.WaitForNextTickAsync(cancellation.Token))
            {
                var body = JsonSerializer.SerializeToUtf8Bytes(new { type = "state", state = await host.StateAsync(owner, characterId) }, JsonOptions);
                await socket.SendAsync(body, WebSocketMessageType.Text, true, cancellation.Token);
            }
        }
        async Task ReceiveClose()
        {
            var buffer = new byte[1024];
            while (socket.State == WebSocketState.Open)
            {
                var result = await socket.ReceiveAsync(buffer, cancellation.Token);
                if (result.MessageType == WebSocketMessageType.Close)
                {
                    await socket.CloseOutputAsync(WebSocketCloseStatus.NormalClosure, "Disconnected.", cancellation.Token);
                    return;
                }
                if (result.Count > 0 && Encoding.UTF8.GetString(buffer, 0, result.Count) != "ping")
                {
                    await socket.CloseOutputAsync(WebSocketCloseStatus.PolicyViolation, "Use the authenticated HTTP command endpoint.", cancellation.Token);
                    return;
                }
            }
        }
    }

    private static string Owner(HttpContext context) => (string)context.Items["owner"]!;
    private static string? Option(string[] args, string option)
    {
        var index = Array.IndexOf(args, option);
        return index >= 0 && index + 1 < args.Length ? args[index + 1] : null;
    }
    private static string FindProject()
    {
        var directory = new DirectoryInfo(Directory.GetCurrentDirectory());
        while (directory is not null)
        {
            if (File.Exists(Path.Combine(directory.FullName, "docs/MASTER-SPEC-V3.1.md"))) return directory.FullName;
            var nested = Path.Combine(directory.FullName, "outputs/FFXIVReimagined");
            if (File.Exists(Path.Combine(nested, "docs/MASTER-SPEC-V3.1.md"))) return nested;
            directory = directory.Parent;
        }
        throw new DirectoryNotFoundException("FFXIV Reimagined project was not found.");
    }
    private static JsonSerializerOptions CreateJsonOptions()
    {
        var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, PropertyNameCaseInsensitive = true };
        options.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        return options;
    }
}
