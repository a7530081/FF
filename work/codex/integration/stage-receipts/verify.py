"""Build and replay the isolated 70057 trial using only existing local tools."""
import os
import subprocess
import sys
from pathlib import Path


def main():
    folder = Path(__file__).resolve().parent
    project = folder.parents[3]
    tools = project / "work/engine_route"
    dotnet = tools / "dotnet/dotnet.exe"
    output = folder / ".scratch"
    output.mkdir(exist_ok=True)
    env = dict(os.environ, DOTNET_ROOT=str(dotnet.parent), DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(output),
               DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", MSBUILDDISABLENODEREUSE="1",
               DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER="1", NUGET_PACKAGES=str(output / "packages"),
               TEMP=str(output), TMP=str(output))
    # Run only this isolated fixture. Unrelated game flags must not change its inputs.
    env = {k: v for k, v in env.items() if not k.upper().startswith("OF_")}

    def execute(*args):
        result = subprocess.run([dotnet, *args], cwd=project, env=env, check=False,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        sys.stdout.buffer.write(result.stdout)
        sys.stdout.flush()
        return result.returncode

    rc = execute("build", folder / "BattleStageReceipt.Checks.csproj", "-c", "Release",
                 "--artifacts-path", output / "build", "--source", tools / "nuget",
                 "-p:UseSharedCompilation=false", "-p:NuGetAudit=false", "-m:1", "--disable-build-servers")
    if rc:
        return rc
    return execute(output / "build/bin/BattleStageReceipt.Checks/release/BattleStageReceipt.Checks.dll")


if __name__ == "__main__":
    sys.exit(main())
