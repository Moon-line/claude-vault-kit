# claude-vault-kit bootstrap for Windows (PowerShell 5.1+).
# Makes sure winget, Git and Python 3.12+ exist, then hands over to preflight.py, which reads manifests/tools.json.
# Usage: powershell -ExecutionPolicy Bypass -File bootstrap.ps1 [-Check] [-Out results.json]
param(
    [switch]$Check,
    [string]$Out = ""
)
$ErrorActionPreference = "Continue"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

function Test-Cmd([string]$name) { return [bool](Get-Command $name -ErrorAction SilentlyContinue) }

function Get-Python {
    # The py launcher is the reliable entry point; plain "python" may be the Microsoft Store alias.
    if (Test-Cmd "py") {
        $v = & py -3 -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and [version]$v -ge [version]"3.12") { return "py" }
    }
    return $null
}

function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

if (-not (Test-Cmd "winget")) {
    Write-Output "HUMAN STEP: winget is missing. Install 'App Installer' from the Microsoft Store, then rerun."
    exit 2
}

if (-not (Test-Cmd "git")) {
    if ($Check) { Write-Output "git: missing" } else {
        winget install --id Git.Git -e --silent --accept-source-agreements --accept-package-agreements | Out-Null
        Update-Path
    }
}

$py = Get-Python
if (-not $py) {
    if ($Check) { Write-Output "python 3.12+: missing"; exit 1 }
    winget install --id Python.Python.3.13 -e --silent --accept-source-agreements --accept-package-agreements | Out-Null
    Update-Path
    $py = Get-Python
    if (-not $py) { Write-Output "python install failed: open a new terminal and rerun"; exit 1 }
}

$pfArgs = @("-3", "$here\preflight.py")
if ($Check) { $pfArgs += "--check" }
if ($Out) { $pfArgs += @("--out", $Out) }
& py @pfArgs
exit $LASTEXITCODE
