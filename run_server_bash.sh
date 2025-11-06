#!/usr/bin/env bash
PORT=${1:-5001}
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
export FLASK_ENV=development
export PORT=$PORT
python app.py
