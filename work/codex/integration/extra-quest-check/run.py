"""Full offline cross-check using the existing local SDK and isolated scratch output."""
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "work/e27/suite/extra-quest-check"
SDK = ROOT / "work/engine_route"
DOTNET = SDK / "dotnet/dotnet.exe"
ARTIFACTS = OUT / "artifacts"

def main():
    env = dict(os.environ)
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(OUT/"dotnet-home"), NUGET_PACKAGES=str(OUT/"nuget"), DOTNET_PROCESSOR_COUNT="2",
               DOTNET_EnableDiagnostics="0", DOTNET_DbgEnableMiniDump="0", COMPlus_DbgEnableMiniDump="0")
    def run(*args):
        subprocess.run([str(a) for a in args], cwd=ROOT, env=env, check=True)
    def python(name, *args):
        run(sys.executable, "-B", "-X", "utf8", HERE/name, *args)
    python("probe.py")
    python("front.py")
    run(DOTNET, "build", HERE/"ExtraQuest.Checks.csproj", "-c", "Release", "--artifacts-path", ARTIFACTS,
        "--source", SDK/"nuget", "-p:NuGetAudit=false", "--disable-build-servers", "-p:UseSharedCompilation=false",
        "-m:1", "-v:q")
    run(DOTNET, ARTIFACTS/"bin/ExtraQuest.Checks/release/ExtraQuest.Checks.dll")
    python("front.py", "--receipts")

if __name__=="__main__":
    main()
