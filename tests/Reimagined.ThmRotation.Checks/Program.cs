using Reimagined.Runs;

// rotation-THM lane checks. Usage: <project-root> [--with-0002] | <project-root> probe JOB LEVEL all|none|q1,q2 SECONDS [still|move|wander] [ENEMIES]
//                                  | <project-root> variants LEVELS overlay.json|base ... (env THM_JOB, THM_QUESTS=none, THM_SECONDS)
var project = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
if (args.Length > 1 && args[1] == "variants") return Variants.Run(project, args);
if (args.Length > 1 && args[1] == "probe") return Probe.Run(Overlays.Load(project), args);
return Checks.RunAll(null!, project, args.Contains("--with-0002"));
