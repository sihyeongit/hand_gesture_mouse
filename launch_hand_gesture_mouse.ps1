$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Main = Join-Path $ProjectRoot "main.py"

if (-not (Test-Path -LiteralPath $Python)) {
  Write-Host "Virtual environment Python not found: $Python" -ForegroundColor Red
  Read-Host "Press Enter to close"
  exit 1
}

if (-not (Test-Path -LiteralPath $Main)) {
  Write-Host "main.py not found: $Main" -ForegroundColor Red
  Read-Host "Press Enter to close"
  exit 1
}

$Existing = Get-CimInstance Win32_Process -Filter "name = 'python.exe'" |
  Where-Object {
    $_.CommandLine -like "*$ProjectRoot*" -and
    $_.CommandLine -like "*main.py run*"
  }

foreach ($Process in $Existing) {
  Stop-Process -Id $Process.ProcessId -Force -ErrorAction SilentlyContinue
}

Set-Location $ProjectRoot
& $Python -u $Main run

if ($LASTEXITCODE -ne 0) {
  Write-Host ""
  Write-Host "Hand Gesture Mouse exited with code $LASTEXITCODE." -ForegroundColor Yellow
  Read-Host "Press Enter to close"
}

