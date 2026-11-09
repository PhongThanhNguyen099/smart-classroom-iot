$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = Join-Path (Get-Location) 'gateway'
$env:SIMULATION_MODE = 'true'
$env:MQTT_ENABLED = 'false'
& ./.venv/Scripts/python.exe -m smart_classroom.main
