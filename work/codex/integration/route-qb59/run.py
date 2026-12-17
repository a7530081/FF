"""Run only the offline quest host regression in an isolated build of the current project."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import subprocess
import sys
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "work/e27/suite/route-qb59"
DOTNET = ROOT / "work/engine_route/dotnet/dotnet.exe"
FEED = ROOT / "work/engine_route/nuget"


def run():
    if OUT.resolve() != OUT:
        raise ValueError("Refusing linked output")
    output = OUT / ("guarded-" + uuid.uuid4().hex)
    output.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("OF_")}
    env.update(DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="0", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="0",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_PROCESSOR_COUNT="2", DOTNET_DbgEnableMiniDump="0", DOTNET_MULTILEVEL_LOOKUP="0",
               DOTNET_ROOT=str(DOTNET.parent), DOTNET_CLI_HOME=str(output), TEMP=str(output),
               TMP=str(output), NUGET_PACKAGES=str(output / "cache"), OF_QB_PROMPT="1",
               OF_QUEST_BATTLE="instance", OF_QUEST_EVENT_ENEMIES="1", OF_QUEST_VARS="1",
               OF_SCENES_NEW="1", OF_QUEST_LOCK_INTERIM="0")
    run_build = [DOTNET, "build", HERE / "Qb59Probe.csproj", "--source", FEED, "-c", "Release",
                 "--artifacts-path", output, "--disable-build-servers", "-m:1", "-v:q",
                 "-p:NuGetAudit=false", "-p:UseSharedCompilation=false", "-p:ServerV2=true"]
    subprocess.run(run_build, check=True, env=env, cwd=ROOT, stdin=subprocess.DEVNULL, timeout=240)
    dll = output / "bin/Qb59Probe/release/Qb59Probe.dll"
    subprocess.run([DOTNET, dll, "guarded"],
                   check=True, env=env, cwd=ROOT, stdin=subprocess.DEVNULL, timeout=90)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("guarded",), default="guarded")
    try:
        parser.parse_args()
        run()
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        print(type(err).__name__, file=sys.stderr)
        sys.exit(1)
