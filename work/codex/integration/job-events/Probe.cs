using Reimagined.OriginalFront;

try
{
    var output = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Parent!.Parent!;
    if (output.Name != ".artifacts" || output.Parent?.Name != "job-events")
        throw new InvalidOperationException("Run via verify.py");
    var root = Path.GetFullPath(Path.Combine(output.Parent.FullName, "../../../.."));
    var count = 0;
    JobEventBridge.SelfTest(root,output.FullName,(ok,message)=>{
        if (!ok) throw new InvalidDataException(message);
        count++;
    });
    Console.WriteLine($"PASS {count} isolated job event checks");
    return 0;
}
catch(Exception e)
{
    Console.Error.WriteLine("FAIL "+e);
    return 1;
}
