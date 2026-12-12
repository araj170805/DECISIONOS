param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$RootEnv = Join-Path $RootDir ".env"
$RootExample = Join-Path $RootDir ".env.example"
$FrontendEnv = Join-Path $RootDir "frontend\.env.local"
$FrontendExample = Join-Path $RootDir "frontend\.env.example"

function New-RandomHexSecret {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return ([System.BitConverter]::ToString($bytes) -replace "-", "").ToLowerInvariant()
}

if (-not (Test-Path $RootExample)) {
    throw "Missing template: $RootExample"
}

if ((Test-Path $RootEnv) -and (-not $Force)) {
    Write-Host "[DecisionOS] Root .env already exists (pass -Force to regenerate)."
} else {
    $content = Get-Content -Raw -Path $RootExample
    $secret = New-RandomHexSecret
    $content = $content -replace "replace-with-a-strong-64-char-random-secret-key", $secret
    [System.IO.File]::WriteAllText($RootEnv, $content, (New-Object System.Text.UTF8Encoding $false))
    Write-Host "[DecisionOS] Created .env with a freshly generated SECRET_KEY (SQLite local dev default)."
}

if ((Test-Path $FrontendEnv) -and (-not $Force)) {
    Write-Host "[DecisionOS] frontend/.env.local already exists (pass -Force to regenerate)."
} else {
    Copy-Item -Path $FrontendExample -Destination $FrontendEnv -Force
    Write-Host "[DecisionOS] Created frontend/.env.local from frontend/.env.example."
}

Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. Open .env and add GOOGLE_API_KEY (or OPENAI_API_KEY) for natural-language AI Analyst queries."
Write-Host "  2. For PostgreSQL + pgvector via Docker, set DATABASE_URL=postgresql+psycopg://decisionos:decisionos@localhost:5432/decisionos"
