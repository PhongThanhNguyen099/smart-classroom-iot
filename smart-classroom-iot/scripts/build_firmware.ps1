param([string]$Fqbn = 'esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Get-Command arduino-cli -ErrorAction SilentlyContinue)) {
    throw 'Install Arduino CLI, ESP32 core 3.0.7 and ArduinoJson 7.2.1 first. See docs/HARDWARE_SETUP.md.'
}
py scripts/prepare_firmware.py
if ($LASTEXITCODE -ne 0) { throw 'Firmware staging failed' }
foreach ($target in @('bridge','sensor_node','actuator_node')) {
    arduino-cli compile --fqbn $Fqbn "build/arduino/$target"
    if ($LASTEXITCODE -ne 0) { throw "Compile failed: $target" }
}
