param(
    [ValidateSet('start', 'stop', 'status')]
    [string]$Action = 'status'
)

$RepoRoot = Split-Path $PSScriptRoot -Parent
$StateDir = Join-Path $RepoRoot 'companion\state'
$PidFile = Join-Path $StateDir 'agent.pid'
$TokenFile = Join-Path $StateDir 'token.txt'
$Python = if ($env:NOVA_PYTHON) { $env:NOVA_PYTHON } else { 'C:\Users\pedro\D.O.N.N.A\.venv\Scripts\python.exe' }
$TvCli = if ($env:NOVA_TV_CLI) { $env:NOVA_TV_CLI } else { 'C:\Users\pedro\D.O.N.N.A\mcp\tradingview\src\cli\index.js' }

function Get-CompanionProcess {
    if (-not (Test-Path -LiteralPath $PidFile)) { return $null }
    $processId = 0
    if (-not [int]::TryParse((Get-Content -Raw -LiteralPath $PidFile).Trim(), [ref]$processId)) { return $null }
    return Get-Process -Id $processId -ErrorAction SilentlyContinue
}

function Test-TradingView {
    & node $TvCli status *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Host '[WARN] TradingView is not reachable on its CDP debug port.' -ForegroundColor Yellow
        Write-Host 'Launch TradingView Desktop yourself with: --remote-debugging-port=9222'
        return $false
    }
    Write-Host '[OK] TradingView CDP is reachable.' -ForegroundColor Green
    return $true
}

switch ($Action) {
    'status' {
        $process = Get-CompanionProcess
        if ($process) { Write-Host "[OK] NOVA companion is running (PID $($process.Id))." -ForegroundColor Green }
        else { Write-Host '[OFFLINE] NOVA companion is not running.' -ForegroundColor Yellow }
        Test-TradingView | Out-Null
    }
    'start' {
        if (Get-CompanionProcess) { Write-Host '[OK] NOVA companion is already running.' -ForegroundColor Green; exit 0 }
        if (-not (Test-Path -LiteralPath $Python)) { throw "Python not found: $Python" }
        if (-not $env:NOVA_COMPANION_TOKEN) {
            if (-not (Test-Path -LiteralPath $TokenFile)) {
                throw 'Set NOVA_COMPANION_TOKEN or put it in companion/state/token.txt.'
            }
            $env:NOVA_COMPANION_TOKEN = (Get-Content -Raw -LiteralPath $TokenFile).Trim()
        }
        New-Item -ItemType Directory -Force -Path $StateDir | Out-Null
        $process = Start-Process -FilePath $Python -ArgumentList '-m', 'companion.agent' -WorkingDirectory $RepoRoot -WindowStyle Hidden -PassThru
        Start-Sleep -Milliseconds 500
        if ($process.HasExited) { throw 'NOVA companion exited during startup; inspect companion/state/agent.log.' }
        Write-Host "[OK] NOVA companion started (PID $($process.Id))." -ForegroundColor Green
        Test-TradingView | Out-Null
    }
    'stop' {
        $process = Get-CompanionProcess
        if (-not $process) { Write-Host '[OFFLINE] NOVA companion is not running.' -ForegroundColor Yellow; exit 0 }
        Stop-Process -Id $process.Id
        Write-Host '[OK] NOVA companion stopped.' -ForegroundColor Green
    }
}

