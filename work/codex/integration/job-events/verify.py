import os
import subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = HERE / ".artifacts"


def probe():
    dotnet = ROOT / "work/engine_route/dotnet/dotnet.exe"
    feed = ROOT / "work/engine_route/nuget"
    scratch = OUT / "tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("OF_")}
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(OUT / "cli"),
               DOTNET_NOLOGO="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", NUGET_PACKAGES=str(OUT / "packages"),
               NUGET_HTTP_CACHE_PATH=str(OUT / "http"), TEMP=str(scratch), TMP=str(scratch))
    for command in (["build", HERE / "JobEvents.csproj", "--artifacts-path", OUT,
                     "--configuration", "Release", "--source", feed, "--disable-build-servers",
                     "-p:NuGetAudit=false", "-p:UseSharedCompilation=false", "-m:1", "--verbosity", "quiet"],
                    [OUT / "bin/JobEvents/release/JobEvents.dll"]):
        subprocess.run([dotnet, *command], cwd=HERE, env=env, stdin=subprocess.DEVNULL, check=True, timeout=300)

if __name__ == "__main__":
    probe()
