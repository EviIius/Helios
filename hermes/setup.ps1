# Hermes agent setup for Windows.
# Usage:
#   ./setup.ps1            # run the official NousResearch installer
#   ./setup.ps1 -Source    # also shallow-clone the source into ../vendor/hermes-agent
param(
    [switch]$Source,
    [switch]$SkipInstall
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot

if (-not $SkipInstall) {
    Write-Host "Installing hermes-agent via the official installer..." -ForegroundColor Cyan
    Write-Host "(bundles uv, Python 3.11, Node.js, ripgrep, ffmpeg, MinGit; no admin needed)" -ForegroundColor DarkGray
    iex (irm https://hermes-agent.nousresearch.com/install.ps1)
}

if ($Source) {
    $vendorDir = Join-Path $repoRoot 'vendor'
    $target = Join-Path $vendorDir 'hermes-agent'
    if (Test-Path $target) {
        Write-Host "Source already present at $target - pulling latest..." -ForegroundColor Cyan
        git -C $target pull --ff-only
    } else {
        New-Item -ItemType Directory -Force $vendorDir | Out-Null
        Write-Host "Shallow-cloning hermes-agent source to $target ..." -ForegroundColor Cyan
        git clone --depth 1 https://github.com/NousResearch/hermes-agent $target
    }
}

Write-Host ""
Write-Host "Done. Next steps:" -ForegroundColor Green
Write-Host "  hermes setup    # configuration wizard (provider, model, tools)"
Write-Host "  hermes          # start the terminal UI"
Write-Host "  See hermes/README.md for how the shared skills/ directory plugs in."
