using Reimagined.Runs;

var catalog = DutyCatalog.Load(args[0]);
var duty = catalog.Duties.Values.Single();
if (duty.Cfc != 867 || duty.Name != "拉哈布雷亞討伐戰" || duty.Territory != 1052 ||
    duty.TotalPlayers != 1 || duty.LevelRequired != 50 || duty.LevelSync != 50 || duty.TimeLimitMin != 60 ||
    duty.UnlockQuest != 0 || duty.Entrance != null || duty.Exit != null || duty.Bosses.Count != 0 ||
    duty.Coffers.Count != 0 || duty.ClearGil != 0)
    throw new InvalidDataException("Unexpected load result");
if (DutyParty.Plan(1, "damage") != null)
    throw new InvalidOperationException("Reassess solo admission");
Console.WriteLine("PASS CFC 867 catalog only; 1 player; solo registration unsupported; no boss or entrance bound");