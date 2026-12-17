#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
sudo apt-get update
sudo apt-get install -y calculix-ccx libglu1-mesa libgl1 libegl1 python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.beam
python -m src.pipeline all coarse
python -m pytest -q
