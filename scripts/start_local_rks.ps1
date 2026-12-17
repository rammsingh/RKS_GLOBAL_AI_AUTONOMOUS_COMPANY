<#
.SYNOPSIS
Launch RKS AI Automation OS locally and display options to expose a single HTTPS URL for team members.
#>
param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 3000,
    [switch]$RebuildFrontend
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    throw "Virtual environment not found at $VenvPython"
}

$StandaloneServer = Join-Path $RepoRoot "frontend\.next\standalone\server.js"
if ($RebuildFrontend -or -not (Test-Path $StandaloneServer)) {
    Write-Host "Building Next.js standalone frontend..." -ForegroundColor Cyan
    Push-Location (Join-Path $RepoRoot "frontend")
    npm.cmd run build
    Pop-Location
}

# Sync Next.js static & public assets into standalone directory so CSS/JS serve cleanly
$StaticSrc = Join-Path $RepoRoot "frontend\.next\static"
$StaticDst = Join-Path $RepoRoot "frontend\.next\standalone\.next\static"
if (Test-Path $StaticSrc) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $StaticDst) | Out-Null
    Copy-Item -Path $StaticSrc -Destination $StaticDst -Recurse -Force
}
$PublicSrc = Join-Path $RepoRoot "frontend\public"
$PublicDst = Join-Path $RepoRoot "frontend\.next\standalone\public"
if (Test-Path $PublicSrc) {
    Copy-Item -Path $PublicSrc -Destination $PublicDst -Recurse -Force
}

Write-Host "Starting FastAPI backend on 127.0.0.1:$BackendPort ..." -ForegroundColor Cyan
$env:BACKEND_INTERNAL_URL = "http://127.0.0.1:$BackendPort"
$be = Start-Process -FilePath $VenvPython -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$BackendPort" -PassThru

Write-Host "Starting Next.js Command Center (with /api/v1 proxy rewrite) on 0.0.0.0:$FrontendPort ..." -ForegroundColor Cyan
$feCmd = "set PORT=$FrontendPort&& set HOSTNAME=0.0.0.0&& set BACKEND_INTERNAL_URL=http://127.0.0.1:$BackendPort&& node frontend\.next\standalone\server.js"
$fe = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", $feCmd -PassThru

Write-Host ""
Write-Host "=== RKS AI Automation OS Running ===" -ForegroundColor Green
Write-Host "Local URL (this PC):     http://127.0.0.1:$FrontendPort"
Write-Host "Direct API (this PC):    http://127.0.0.1:$BackendPort/docs"
Write-Host ""
Write-Host "=== Share a Single Virtual URL Outside This PC ===" -ForegroundColor Yellow
Write-Host "1) Zero-install HTTPS tunnel (uses Windows OpenSSH):"
Write-Host "   ssh -R 80:127.0.0.1:$FrontendPort a.pinggy.io"
Write-Host "2) Cloudflare Quick Tunnel (recommended, free after winget install):"
Write-Host "   winget install Cloudflare.cloudflared"
Write-Host "   cloudflared tunnel --url http://127.0.0.1:$FrontendPort"
Write-Host "3) Private team VPN (recommended for internal-only security):"
Write-Host "   tailscale up  (then share http://<tailscale-ip>:$FrontendPort or 'tailscale funnel $FrontendPort')"
Write-Host ""
Write-Host "Backend PID=$($be.Id) | Frontend PID=$($fe.Id)"
