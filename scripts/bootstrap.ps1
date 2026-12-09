<#
Initialise a fresh Windows clone of Stockline.

This script intentionally does not create a real `.env` secret.  Copy the
template and add your own Groq key before using chat or voice transcription.
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $projectRoot

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    throw "Python 3.11 or newer is required. Install Python, then run this script again."
}
$pythonVersion = & $pythonCommand.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ([version]$pythonVersion -lt [version]"3.11") {
    throw "Python 3.11 or newer is required; found Python $pythonVersion."
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & $pythonCommand.Source -m venv .venv
}
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js 20 or newer is required. Install Node.js, then run this script again."
}
Push-Location frontend
try {
    npm ci
} finally {
    Pop-Location
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Add your own GROQ_API_KEY before using live chat or voice." -ForegroundColor Yellow
}

$espeakPaths = @(
    "${env:ProgramFiles}\eSpeak NG\espeak-ng.exe",
    "${env:ProgramFiles(x86)}\eSpeak NG\espeak-ng.exe"
)
if (-not ($espeakPaths | Where-Object { Test-Path $_ })) {
    Write-Host "eSpeak NG is required for local Kokoro voice. Install it once with:" -ForegroundColor Yellow
    Write-Host "winget install --id eSpeak-NG.eSpeak-NG --exact" -ForegroundColor Cyan
}

Write-Host "Bootstrap complete. Start the backend and frontend using the README commands." -ForegroundColor Green
