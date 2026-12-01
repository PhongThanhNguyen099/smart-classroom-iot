param(
    [ValidateSet('all', 'bridge', 'classroom_node')][string]$Node = 'all',
    [string]$PioExe = ''
)
$ErrorActionPreference = 'Stop'
$taskProjectRoot = Split-Path $PSScriptRoot -Parent
if (-not $PioExe) {
    $taskPioCommand = Get-Command pio -ErrorAction SilentlyContinue
    if ($taskPioCommand) { $PioExe = $taskPioCommand.Source }
}
if (-not $PioExe) {
    foreach ($taskPioCandidate in @(
        (Join-Path $taskProjectRoot '.venv-firmware/Scripts/platformio.exe'),
        (Join-Path $env:USERPROFILE '.platformio/penv/Scripts/platformio.exe')
    )) {
        if (Test-Path -LiteralPath $taskPioCandidate) { $PioExe = $taskPioCandidate; break }
    }
}
if (-not $PioExe) {
    throw 'Install PlatformIO Core 6.1.18 or the VS Code extension. See docs/PLATFORMIO_BUILD.md.'
}
$taskTargets = if ($Node -eq 'all') { @('bridge', 'classroom_node') } else { @($Node) }
foreach ($taskTarget in $taskTargets) {
    & $PioExe run --project-dir (Join-Path $taskProjectRoot "firmware/$taskTarget") --environment $taskTarget
    if ($LASTEXITCODE -ne 0) { throw "PlatformIO build failed: $taskTarget (exit $LASTEXITCODE)" }
}
