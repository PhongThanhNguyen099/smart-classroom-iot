#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/gateway"
export SIMULATION_MODE=true
export MQTT_ENABLED=false
exec .venv/bin/python -m smart_classroom.main
