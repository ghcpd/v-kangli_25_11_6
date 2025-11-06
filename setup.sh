#!/usr/bin/env bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
echo 'Environment setup complete. Use . .venv/bin/activate to activate.'
