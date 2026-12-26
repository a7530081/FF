[CmdletBinding()]
param(
    [string]$GameSqPack = 'D:\Download\FINAL FANTASY XIV TC\game\sqpack',
    [string]$Model = 'chara/monster/m0001/obj/body/b0001/model/m0001b0001.mdl',
    [string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
$workspace = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $workspace 'work/engine_route/dotnet10/dotnet.exe'
$godot = Join-Path $workspace 'work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe'
foreach ($tool in @($dotnet, $godot)) {
    if (-not (Test-Path -LiteralPath $tool -PathType Leaf)) { throw "Missing local tool: $tool. See README.md." }
}
if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path $workspace ('work/engine_route/' + [IO.Path]::GetFileNameWithoutExtension($Model) + '-probe')
}
$OutputDirectory = [IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $workspace 'work/engine_route/dotnet10-home'
$env:NUGET_PACKAGES = Join-Path $workspace 'work/engine_route/nuget'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$project = Join-Path $PSScriptRoot 'AssetBridge/AssetBridge.csproj'
& $dotnet build $project -c Release --nologo -v:q -clp:ErrorsOnly
if ($LASTEXITCODE -ne 0) { throw 'AssetBridge build failed.' }
$dll = Join-Path $PSScriptRoot 'AssetBridge/bin/Release/net10.0/AssetBridge.dll'
& $dotnet $dll $GameSqPack $Model $OutputDirectory
if ($LASTEXITCODE -ne 0) { throw 'Native asset conversion failed.' }
$probe = Join-Path $PSScriptRoot 'RenderProbe'
$gltf = Join-Path $OutputDirectory 'model.gltf'
$image = Join-Path $OutputDirectory 'render.png'
$report = Join-Path $OutputDirectory 'render-evidence.json'
& $godot --path $probe --script render_probe.gd --rendering-method gl_compatibility --resolution 1280x720 -- $gltf $image $report
if ($LASTEXITCODE -ne 0) { throw 'Engine render probe failed.' }
Write-Output "Rendered $Model to $image"
