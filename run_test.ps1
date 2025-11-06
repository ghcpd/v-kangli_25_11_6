param(
    [string]$Action = 'test' # 'test' or 'run'
)
if (!(Test-Path -Path .venv)){
    python -m venv .venv
}
. .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if ($Action -eq 'test'){
    pytest -q
} else {
    python app.py
}
