param(
    [ValidatePattern('^COM[1-9][0-9]*$')][string]$SerialPort = 'COM4',
    [string]$DatabasePath = 'data/hardware-demo.sqlite3',
    [switch]$Cloud
)
$ErrorActionPreference = 'Stop'
$taskProjectRoot = Split-Path $PSScriptRoot -Parent
Set-Location -LiteralPath $taskProjectRoot
$taskPython = Join-Path $taskProjectRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $taskPython)) {
    throw 'Gateway Python is missing. Install requirements-dev.txt in .venv first.'
}
if ($Cloud -and -not (Test-Path -LiteralPath (Join-Path $taskProjectRoot '.env'))) {
    throw 'Configure MQTT_HOST and MQTT_GATEWAY_TOKEN in .env before using -Cloud.'
}
$env:PYTHONPATH = Join-Path $taskProjectRoot 'gateway'
$env:SIMULATION_MODE = 'false'
$env:SERIAL_PORT = $SerialPort
$env:SERIAL_BAUDRATE = '115200'
$env:DATABASE_PATH = $DatabasePath
$env:MQTT_ENABLED = if ($Cloud) { 'true' } else { 'false' }
$env:MQTT_ALLOW_SIMULATION = 'false'
Write-Host "Hardware demo: Bridge $SerialPort -> ESP-NOW -> classroom-node-01"
Write-Host "Database: $DatabasePath (existing history/settings are preserved)"
Write-Host 'Dashboard: http://127.0.0.1:5000 | Close the Bridge Serial Monitor first.'
Write-Host "CoreIOT enabled: $($Cloud.IsPresent) | Ctrl+C stops the Gateway."
& $taskPython -B -m smart_classroom.main
exit $LASTEXITCODE
