namespace Reimagined.OriginalFront;

/// <summary>One explicit process-scoped selection shared with the local front.
/// No profile changes the launcher, machine defaults, or which character is loaded.</summary>
internal static class LocalServiceProfile
{
    internal const string Selector = "OF_LOCAL_SERVICES";
    private static readonly string[] Systems =
    [
        "OF_SERVICE_INDEX", "OF_DUTY", "OF_DUTY_DIFFICULTY", "OF_DUTY_ITEM_SYNC", "OF_EXPANSION_DUTIES",
        "OF_SCENES_NEW", "OF_QUEST_VARS", "OF_QUEST_ALLOW_HANDOVER", "OF_QUEST_REPORT_TRADE", "OF_QUEST_ITEM_RECEIPTS", "OF_CLASS_CHANGE",
        "OF_SOUL_CRYSTALS", "OF_DOH", "OF_DOH_INTRO", "OF_DOH_FIELD",
        "OF_CRAFT", "OF_GATHER", "OF_REPAIR", "OF_HOUSING",
        "OF_ESTATE", "OF_SAUCER", "OF_SAUCER_GAMES", "OF_SAUCER_CARDS",
        "OF_ADAPT_MAIL", "OF_ADAPT_MAIL_STORE", "OF_STORE", "OF_E27_MARKET",
        "OF_TRIBE", "OF_TREASURE_HUNT", "OF_E27_CHOCOBO_COMPANION", "OF_E27_HUNTS",
        "OF_E27_LEVES", "OF_E27_GC", "OF_COLLECTIONS", "OF_E27_EMOTES",
        "OF_E27_ACHIEVEMENTS", "OF_E27_RETAINERS", "OF_E27_GLAMOUR", "OF_E27_WEATHER_TIME",
        "OF_E27_FISHING", "OF_E27_FATES", "OF_E27_BLUE_MAGE", "OF_APPEARANCE", "OF_CHAPTERS", "OF_FLIGHT_PROGRESS",
        "OF_DUTY_HP_REFERENCE", "OF_DUTY_HP_ESTIMATES", "OF_DUTY_HP_HISTORICAL",
        "OF_DUTY_CAST_TRIAL", "OF_DUTY_COMPANION_DODGE", "OF_COPPERBELL_ARENA", "OF_MOB_SKILLS", "OF_FIELD_ACTION_RANGE",
    ];

    public static string[] Selected { get; private set; } = [];

    internal static bool Apply()
    {
        var mode = Environment.GetEnvironmentVariable(Selector);
        if (mode is null or "" or "0") return true;
        if (mode != "systems")
        {
            Console.Error.WriteLine("Unknown OF_LOCAL_SERVICES");
            return false;
        }
        // Reject contradictory settings as a unit. Never override an explicit off switch.
        foreach (var key in Systems)
        {
            if (Environment.GetEnvironmentVariable(key) is null or "" or "1") continue;
            Console.Error.WriteLine($"Conflicting local option {key}");
            return false;
        }
        foreach (var key in Systems) Environment.SetEnvironmentVariable(key, "1", EnvironmentVariableTarget.Process);
        Selected = Systems;
        return true;
    }
}
