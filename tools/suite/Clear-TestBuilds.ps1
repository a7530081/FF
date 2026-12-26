# Only disposable artifacts produced by the offline .NET suite. No logs, profiles, or saves.
[CmdletBinding(SupportsShouldProcess)]
param([switch]$Apply)
$ErrorActionPreference='Stop'
$project=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$root=$project
foreach($part in 'work','e27','suite','results'){
    $root=Join-Path $root $part
    $node=Get-Item -LiteralPath $root -Force
    if(!$node.PSIsContainer -or $node.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unsafe result root'}
}
if ((git -C $project ls-files -- work/e27/suite/results) -or $LASTEXITCODE){throw 'Expected an untracked suite output folder'}
$seen=[Collections.Generic.List[IO.DirectoryInfo]]::new()
$names=@{}
foreach ($run in [IO.DirectoryInfo]::new($root).EnumerateDirectories()){
    if($run.Name -cnotmatch '^(?<topic>[a-zA-Z0-9_-]+)-[a-f0-9]{32}$' -or
       $run.Attributes -band [IO.FileAttributes]::ReparsePoint){continue}
    $topic=$Matches.topic
    if(![IO.Directory]::Exists((Join-Path $run.FullName 'bin')) -and
       ![IO.Directory]::Exists((Join-Path $run.FullName 'obj'))){continue}
    $seen.Add($run)
    if(!$names[$topic] -or $run.LastWriteTimeUtc -gt $names[$topic].LastWriteTimeUtc){$names[$topic]=$run}
}
$known='(?i)(?:\.(?:dll|pdb|exe|resources|cache|editorconfig|up2date|deps\.json|runtimeconfig\.json|csproj\.filelistabsolute\.txt|csproj\.nuget\.(?:dgspec\.json|g\.(?:targets|props))|assemblyinfo\.cs|globalusings\.g\.cs|assemblyattributes\.cs|sourcelink\.json)|^project\.assets\.json|^staticwebassets\.(?:build|development|pack)\.json|^msbuild\.[^.]+\..+\.props)$'
$bins=0
$files=0
$bytes=0L
$skipped=0
$free=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($root)).AvailableFreeSpace
if($Apply -and (Get-Process -Name dotnet,msbuild,MsqDelta,MsqHost -ErrorAction SilentlyContinue)){throw 'Wait for active build and test processes'}
foreach($run in $seen){
    if($run.Name -cnotmatch '^(?<topic>[a-zA-Z0-9_-]+)-[a-f0-9]{32}$' -or
       $run.FullName -eq $names[$Matches.topic].FullName -or
       $run.LastWriteTimeUtc -gt [DateTime]::UtcNow.AddMinutes(-15)){continue}
    foreach($label in 'bin','obj'){
        $target=[IO.Path]::GetFullPath((Join-Path $run.FullName $label))
        if(![IO.Directory]::Exists($target)){continue}
        if([IO.Path]::GetRelativePath($root,$target) -cnotmatch '^[a-zA-Z0-9_-]+-[a-f0-9]{32}\\(?:bin|obj)$' -or
           (Resolve-Path -LiteralPath $target).ProviderPath -cne $target){throw 'Unexpected output target'}
        $stack=[Collections.Generic.Stack[IO.DirectoryInfo]]::new()
        $stack.Push([IO.DirectoryInfo]::new($target))
        $dirs=[Collections.Generic.List[IO.DirectoryInfo]]::new()
        $items=[Collections.Generic.List[IO.FileInfo]]::new()
        $safe=$true
        while ($stack.Count -and $safe){
            $dir=$stack.Pop()
            if($dir.Attributes -band [IO.FileAttributes]::ReparsePoint -or
               $dir.Name -match '^(state|saves?|profiles?|logs?|original-client|server-v31)$'){$safe=$false;break}
            $dirs.Add($dir)
            foreach($item in $dir.EnumerateFileSystemInfos()){
                if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){$safe=$false;break}
                if($item -is [IO.DirectoryInfo]){$stack.Push($item);continue}
                if($item.Name -notmatch $known -or $item.LastWriteTimeUtc -gt [DateTime]::UtcNow.AddMinutes(-15)){$safe=$false;break}
                $items.Add($item)
            }
        }
        if(!$safe -or !$items.Count){$skipped++;continue}
        if($label -eq 'bin' -and !($items.Name -like '*.deps.json')){$skipped++;continue}
        foreach($fi in $items){$bytes+=$fi.Length}
        $files+=$items.Count
        $bins++
        if($Apply -and $PSCmdlet.ShouldProcess($target,'Remove verified offline test compilation outputs')){
            foreach($dir in $dirs){
                $dir.Refresh()
                if (!$dir.Exists -or $dir.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected directory change'}
            }
            foreach($fi in $items){
                $fi.Refresh()
                if (!$fi.Exists -or $fi.Attributes -band [IO.FileAttributes]::ReparsePoint -or
                    !$fi.FullName.StartsWith($target+'\',[StringComparison]::Ordinal)){throw 'Unexpected file change'}
                $fi.Delete()
            }
            for($i=$dirs.Count-1;$i -ge 0;$i--){$dirs[$i].Delete($false)}
        }
    }
}
[pscustomobject]@{Apply=[bool]($Apply -and !$WhatIfPreference); Groups=$names.Count; Folders=$bins; Skipped=$skipped
    Files=$files; EligibleBytes=$bytes; FreeChangeBytes=([IO.DriveInfo]::new([IO.Path]::GetPathRoot($root)).AvailableFreeSpace-$free)}
