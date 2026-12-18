#!/usr/bin/env bash
# Creates the virtual environment and installs the project in editable mode.
set -e
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
echo "Done. Activate with: source .venv/bin/activate"
