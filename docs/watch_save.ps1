# One local trace per launch. No changes to game files or saves.
param(
    [string]$SaveDir = (Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Mount&Blade Warband Savegames\Custom Commander Enhanced'),
    [string]$SnapshotLog
)
$ErrorActionPreference = 'Stop'
$folder = Join-Path $env:LOCALAPPDATA 'CC-SaveTrace'
[void][IO.Directory]::CreateDirectory($folder)
$trace = Join-Path $folder ("{0:yyyyMMdd-HHmmss}-{1}.txt" -f (Get-Date), $PID)
Write-Host "Trace: $trace"

function Write-TraceLine([string]$line) {
    Add-Content -LiteralPath $trace -Encoding UTF8 -Value ("{0:HH:mm:ss.fff} {1}" -f (Get-Date),$line)
}

function Get-SaveState {
    if (!(Test-Path -LiteralPath $SaveDir)) { return 'Save directory missing' }
    $rows = Get-ChildItem -LiteralPath $SaveDir -File -Filter *.sav | Sort-Object Name | ForEach-Object {
        '{0}={1}@{2:HH:mm:ss.fff}' -f $_.Name,$_.Length,$_.LastWriteTime
    }
    return ($rows -join ' ')
}

function Read-SaveStages([string]$path) {
    # Include an incomplete last line. Do not copy the game log or player names.
    $pattern = 'Saving game state|Saving Game|Creating new savegame|Saving header|Closing new save|Starting checksum|Performing checksum|Savegame checksum control (?:succeeded|failed)|Backing up old|Removing old backup|Renaming old savegame|Renaming new savegame|Savegame succ[e]+ded|SCRIPT ERROR|ERROR:|RGL ERROR'
    $matchesFound = Select-String -LiteralPath $path -Pattern $pattern -AllMatches
    $started = 0
    $completed = 0
    foreach ($hit in $matchesFound) {
        foreach ($token in $hit.Matches) {
            if ($token.Value -eq 'Saving Game') { $started++ }
            if ($token.Value -match '^Savegame succ[e]+ded$') { $completed++ }
        }
        Write-TraceLine ("log line {0} {1}" -f $hit.LineNumber,($hit.Matches.Value -join ' / '))
    }
    $length = (Get-Item -LiteralPath $path).Length
    Write-TraceLine "log bytes=$length"
    $summary = "Session saves: started=$started completed=$completed"
    Write-TraceLine $summary
    Write-Host $summary
}

if ($SnapshotLog) {
    Write-TraceLine (Get-SaveState)
    Read-SaveStages $SnapshotLog
    return
}

Write-Host 'Waiting for mb_warband.exe. Keep this window open until the game exits.'
do {
    $game = Get-Process -Name mb_warband -ErrorAction SilentlyContinue | Select-Object -First 1
    if (!$game) { Start-Sleep -Milliseconds 500 }
} until ($game)
$log = Join-Path (Split-Path -Parent $game.Path) 'rgl_log.txt'
# Keep the handle across exit to retain the exit code.
[void]$game.Handle
Write-TraceLine "pid=$($game.Id) start=$($game.StartTime)"
$previous = $null
$next = Get-Date
while (!$game.HasExited) {
    $state = Get-SaveState
    if ($state -ne $previous -or (Get-Date) -ge $next) {
        $game.Refresh()
        if ($game.HasExited) { break }
        Write-TraceLine "private=$($game.PrivateMemorySize64) virtual=$($game.VirtualMemorySize64) $state"
        $previous = $state
        $next = (Get-Date).AddSeconds(10)
    }
    Start-Sleep -Milliseconds 500
}
Write-TraceLine "exit=$($game.ExitCode) $(Get-SaveState)"
Read-SaveStages $log
Write-Host "Done: $trace"
