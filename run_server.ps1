param(
    [int]$Port = 5001
)

Set-Location -Path "$PSScriptRoot"
if (-Not (Test-Path -Path ".\.venv")) {
    D:/package/venv310/Scripts/python.exe -m venv .venv
}
. .\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:FLASK_ENV='development'
$env:PORT=$Port
Write-Host "Starting Task Loop on port $Port..."
.\.venv\Scripts\python.exe app.py
