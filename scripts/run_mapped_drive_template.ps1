# PowerShell 7 on Windows. Run as a script, do not dot-source.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Root,
    [Parameter(Mandatory)][string]$Venv,
    [Parameter(Mandatory)][string]$Entry,
    [string[]]$ScriptArgs = @()
)
$ErrorActionPreference = 'Stop'
if (-not $IsWindows) { throw 'Requires Windows and PowerShell 7' }
$owned = [Collections.Generic.List[string]]::new()
$previous = @{}
$changes = @{
    PYTHONPATH = $null
    PYTHONHOME = $null
    PYTHONOPTIMIZE = $null
    PYTHONNOUSERSITE = '1'
    PYTHONDONTWRITEBYTECODE = '1'
    PYTHONUTF8 = '1'
}
$substTool = Join-Path ([Environment]::SystemDirectory) 'subst'
function Mount-TemporaryPhysicsRoot([string]$Directory) {
    $item = Get-Item -LiteralPath $Directory
    if (-not $item.PSIsContainer -or $item.FullName -notmatch '^[A-Za-z]:[\\/]') {
        throw 'Use an existing local directory'
    }
    foreach ($number in 90..71) {
        $letter = [string][char]$number
        if (Get-PSDrive -Name $letter -ErrorAction SilentlyContinue) { continue }
        $volume = $letter + ':'
        & $substTool $volume $item.FullName | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $owned.Add($volume)
            return ($volume + '\')
        }
    }
    throw 'Cannot create a temporary drive mapping'
}
if ($Entry -match '[^\x20-\x7E]|:|^(\\|/)|(^|[\\/])\.\.([\\/]|$)' -or $Entry -notmatch '\.py$') {
    throw 'Entry must be an ASCII relative Python script under Root'
}
$code = 1
try {
    $work = Mount-TemporaryPhysicsRoot $Root
    $runtime = Mount-TemporaryPhysicsRoot $Venv
    foreach ($key in $changes.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $changes[$key])
    }
    Push-Location -LiteralPath $work
    try {
        $entryFile = Join-Path $work $Entry
        if (-not (Test-Path -LiteralPath $entryFile -PathType Leaf)) { throw 'Missing entry' }
        & (Join-Path $runtime 'Scripts\python') -B -s -u $entryFile @ScriptArgs
        $code = $LASTEXITCODE
    } finally { Pop-Location }
} finally {
    foreach ($key in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($key, $previous[$key])
    }
    foreach ($volume in $owned) {
        & $substTool $volume /D | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Could not unmap $volume"
            if ($code -eq 0) { $code = 1 }
        }
    }
}
exit $code
