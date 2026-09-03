[CmdletBinding()]
param(
    [string]$Message = "release: production deployment"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot

function Assert-LastExitCode {
    param([string]$Step)

    if ($LASTEXITCODE -ne 0) {
        throw "$Step failed (exit code $LASTEXITCODE). No push was attempted."
    }
}

$branch = (& git branch --show-current).Trim()
Assert-LastExitCode "Reading the current branch"
if ($branch -ne "main") {
    throw "Release must run from main; current branch is '$branch'."
}

$origin = (& git remote get-url origin).Trim()
Assert-LastExitCode "Reading origin"
if ([string]::IsNullOrWhiteSpace($origin)) {
    throw "origin is not configured."
}

& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    throw "Existing staged changes detected. Review them before running the release script."
}

$preReleaseSha = (& git rev-parse HEAD).Trim()
Assert-LastExitCode "Recording the pre-release SHA"

$tests = @(
    "tests/test_polish_regressions.py",
    "tests/test_consent_security.py",
    "tests/test_google_oauth_callback.py",
    "tests/test_gunicorn_contract.py",
    "tests/test_database_backend.py",
    "tests/test_database_bootstrap_isolation.py",
    "tests/test_postgresql_schema.py",
    "tests/test_mobile_keyboard_state.py",
    "tests/test_ios_send_button_composer.py",
    "tests/test_mobile_viewport_transition_model.py"
)

Write-Host "Running release preflight..."
& py -3 -m pytest -q @tests
Assert-LastExitCode "Release preflight tests"

& git diff --check
Assert-LastExitCode "Working-tree whitespace check"

# Limit staging to versioned application, test, and release-support paths.
# .gitignore excludes local databases, instance data, traces, caches, and secrets.
$releasePaths = @(
    ".env.example", ".gitignore", "Procfile", "requirements.txt", "app.py", "database.py",
    "gunicorn.conf.py", "services", "static", "templates", "tests", "tools", "docs"
)
& git add -A -- @releasePaths
Assert-LastExitCode "Staging release files"

& git diff --cached --check
Assert-LastExitCode "Staged whitespace check"

$stagedFiles = & git diff --cached --name-status
Assert-LastExitCode "Listing staged files"
if (-not $stagedFiles) {
    throw "No release files were staged."
}

Write-Host "`nPre-release SHA: $preReleaseSha"
Write-Host "Origin: $origin"
Write-Host "`nFiles to commit:"
$stagedFiles | ForEach-Object { Write-Host "  $_" }

$commitConfirmation = Read-Host "Type COMMIT to create the local release commit"
if ($commitConfirmation -cne "COMMIT") {
    Write-Host "Release cancelled before commit. Staged files remain for review; nothing was pushed."
    exit 0
}

& git commit -m $Message
Assert-LastExitCode "Creating the release commit"

$releaseSha = (& git rev-parse HEAD).Trim()
Assert-LastExitCode "Recording the release SHA"
Write-Host "`nRelease SHA: $releaseSha"

$pushConfirmation = Read-Host "Type PUSH to push main to origin (Railway deploys from GitHub)"
if ($pushConfirmation -cne "PUSH") {
    Write-Host "Local release commit created but not pushed. No remote action was performed."
    exit 0
}

& git push origin main
Assert-LastExitCode "Pushing main to origin"

Write-Host "`nPushed main to origin. Railway's GitHub integration can now deploy release $releaseSha."
