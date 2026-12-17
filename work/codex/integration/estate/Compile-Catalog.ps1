# Regenerate from the two existing, reviewed data additions without applying or evaluating a patch.
[CmdletBinding()]
param([switch]$Write)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$inputDir = Join-Path $project 'work/codex/systems/housing'
function Read-EstateRows([string]$name) {
    $line = Get-Content -LiteralPath (Join-Path $inputDir $name) -Tail 1 -Encoding UTF8
    if (-not $line.StartsWith('+[[')) { throw "Missing data addition $name" }
    return ($line.Substring(1) | ConvertFrom-Json)
}
function Read-EstateJson([string]$name) {
    return Get-Content -LiteralPath (Join-Path $inputDir $name) -Encoding UTF8 -Raw | ConvertFrom-Json
}
$plots = @(Read-EstateRows 'round25-prices/prerequisites.patch')
$permits = @(Read-EstateRows 'round25-transition/construction.patch')
$land = @{}
foreach ($row in (Read-EstateJson 'estate-services/catalog.json').plots) {
    $land.Add("$($row.group):$($row.slot)",$row)
}
$rooms = (Read-EstateJson 'round25-transition/verified.json').districts
$sizes = @('small','medium','large')
$territories = @(339,340,341,641,979)
$requirements = @(0,0,0,68005,67783)
if ($plots.Count -ne 300 -or $land.Count -ne 300 -or $permits.Count -ne 45) { throw 'Unexpected row count' }
$lines = [Collections.Generic.List[string]]::new()
$lines.Add('{"plots":[')
foreach ($row in $plots) {
    $group,$slot,$district,$placard,$size,$quest = $row
    $old = $land["${group}:$slot"]
    if ($null -eq $old -or $old.placard -ne $placard -or $old.size -notin 0,1,2 -or $sizes[$old.size] -ne $size -or
        $territories[$group] -ne $district -or $requirements[$group] -ne [int]$quest) { throw "Plot $placard mismatch" }
    $land.Remove("${group}:$slot")
    $lines.Add("[$group,$slot,$district,$placard,$($old.size),$([int]$quest)],")
}
$lines[$lines.Count-1] = $lines[$lines.Count-1].TrimEnd(',')
$lines.Add('],"permits":[')
foreach ($row in $permits) {
    $item,$preset,$district,$size,$interior = $row
    $kind = [array]::IndexOf($sizes,$size)
    if ($kind -lt 0 -or $rooms."$district"[$kind] -ne $interior) { throw "Permit $item mismatch" }
    $lines.Add("[$item,$preset,$district,$kind,$interior],")
}
$lines[$lines.Count-1] = $lines[$lines.Count-1].TrimEnd(',')
$lines.Add('],"objects":[')
$samples = Read-EstateJson 'sample.json'
$special = (Read-EstateJson 'removal-warnings/verified.json').furniture.PSObject.Properties
if (@($special).Count -ne 189) { throw 'Unexpected removal warning count' }
$blocked = @($special | ForEach-Object { $_.Value.item })
foreach ($table in 'HousingFurniture','HousingYardObject') {
    $yard = [int]($table -eq 'HousingYardObject')
    $rows = @($samples.$table.first)
    if ($rows.Count -ne 2) { throw "Review new examples in $table" }
    foreach ($sample in $rows) {
        if ($sample.item -in $blocked) { throw 'Special behavior needs a separate approval path' }
        $lines.Add("[$($sample.row),$($sample.item),$yard],")
    }
}
$lines[$lines.Count-1] = $lines[$lines.Count-1].TrimEnd(',')
$lines.Add(']}')
$payload = ($lines -join "`n") + "`n"
$target = Join-Path $PSScriptRoot 'catalog.json'
if ($Write) {
    [IO.File]::WriteAllText($target,$payload,[Text.UTF8Encoding]::new($false))
} elseif ([IO.File]::ReadAllText($target).Replace("`r`n","`n") -cne $payload) {
    throw 'Catalog differs from source'
}
$sha = [Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($payload))
Write-Output "300 plots, 45 permits, 4 reversible fixtures. SHA256 $([Convert]::ToHexString($sha))"
