# ============================================================
#  Local Assistant - Full Setup Script
#  Installs Python, Ollama, dependencies, and the AI model.
# ============================================================

$ErrorActionPreference = "Continue"
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$TempDir = Join-Path $env:TEMP "LocalAssistantSetup"

# ── Helper functions ──────────────────────────────────────────

function Write-Step($num, $total, $msg) {
    Write-Host ""
    Write-Host "  [$num/$total] $msg" -ForegroundColor Cyan
}

function Write-OK($msg) {
    Write-Host "         OK  $msg" -ForegroundColor Green
}

function Write-Warn($msg) {
    Write-Host "         !!  $msg" -ForegroundColor Yellow
}

function Write-Fail($msg) {
    Write-Host "         XX  $msg" -ForegroundColor Red
}

function Test-CommandExists($cmd) {
    $null = Get-Command $cmd -ErrorAction SilentlyContinue
    return $?
}

function Refresh-Path {
    # Reload PATH from registry so newly installed programs are found
    $machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
}

# ── Start ─────────────────────────────────────────────────────

Write-Host ""
Write-Host "  ============================================" -ForegroundColor Magenta
Write-Host "    Local Assistant - Full Setup" -ForegroundColor Magenta
Write-Host "  ============================================" -ForegroundColor Magenta

New-Item -ItemType Directory -Force -Path $TempDir | Out-Null

$totalSteps = 5

# ══════════════════════════════════════════════════════════════
# STEP 1: Python
# ══════════════════════════════════════════════════════════════

Write-Step 1 $totalSteps "Checking for Python..."

$pythonInstalled = $false

# Check common Python locations
$pythonCandidates = @("python", "python3", "py")
foreach ($cmd in $pythonCandidates) {
    if (Test-CommandExists $cmd) {
        try {
            $ver = & $cmd --version 2>&1
            if ($ver -match "Python 3\.(\d+)") {
                $minor = [int]$Matches[1]
                if ($minor -ge 10) {
                    $pythonInstalled = $true
                    $pythonCmd = $cmd
                    Write-OK "Found $ver"
                    break
                }
            }
        } catch {}
    }
}

if (-not $pythonInstalled) {
    Write-Warn "Python 3.10+ not found. Installing Python 3.12..."

    $pythonUrl = "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe"
    $pythonInstaller = Join-Path $TempDir "python-installer.exe"

    Write-Host "         Downloading Python..." -ForegroundColor Gray
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $pythonUrl -OutFile $pythonInstaller -UseBasicParsing

        Write-Host "         Installing Python (this may take a minute)..." -ForegroundColor Gray

        # Silent install with PATH enabled and for all users
        $installArgs = @(
            "/quiet",
            "InstallAllUsers=1",
            "PrependPath=1",
            "Include_pip=1",
            "Include_test=0"
        )

        $process = Start-Process -FilePath $pythonInstaller -ArgumentList $installArgs -Wait -PassThru -Verb RunAs
        
        if ($process.ExitCode -eq 0) {
            Refresh-Path
            Start-Sleep -Seconds 2
            $pythonCmd = "python"
            Write-OK "Python installed successfully"
        } else {
            Write-Fail "Python installer returned code $($process.ExitCode)"
            Write-Warn "Please install Python manually from https://www.python.org/downloads/"
            Write-Warn "IMPORTANT: Check 'Add Python to PATH' during installation!"
        }
    }
    catch {
        Write-Fail "Could not download Python: $_"
        Write-Host ""
        Write-Host "         Please install Python manually:" -ForegroundColor Yellow
        Write-Host "         https://www.python.org/downloads/" -ForegroundColor White
        Write-Host "         Make sure to check 'Add Python to PATH'" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "         After installing Python, run this installer again." -ForegroundColor Yellow
        Read-Host "         Press Enter to exit"
        exit 1
    }
}

# Verify Python works
Refresh-Path
$pythonCmd = "python"
try {
    $null = & $pythonCmd --version 2>&1
} catch {
    # Try py launcher as fallback
    $pythonCmd = "py"
    try {
        $null = & $pythonCmd --version 2>&1
    } catch {
        Write-Fail "Python still not found after install."
        Write-Warn "You may need to restart this terminal or your computer, then run the installer again."
        Read-Host "Press Enter to exit"
        exit 1
    }
}

# ══════════════════════════════════════════════════════════════
# STEP 2: Ollama
# ══════════════════════════════════════════════════════════════

Write-Step 2 $totalSteps "Checking for Ollama..."

$ollamaInstalled = Test-CommandExists "ollama"

if (-not $ollamaInstalled) {
    # Also check the default install location
    $ollamaPath = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
    if (Test-Path $ollamaPath) {
        $ollamaInstalled = $true
        Write-OK "Found Ollama at default location"
    }
}

if ($ollamaInstalled) {
    try {
        $ollamaVer = & ollama --version 2>&1
        Write-OK "Found Ollama ($ollamaVer)"
    } catch {
        Write-OK "Found Ollama"
    }
} else {
    Write-Warn "Ollama not found. Installing Ollama..."

    $ollamaUrl = "https://ollama.com/download/OllamaSetup.exe"
    $ollamaInstaller = Join-Path $TempDir "OllamaSetup.exe"

    Write-Host "         Downloading Ollama..." -ForegroundColor Gray
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $ollamaUrl -OutFile $ollamaInstaller -UseBasicParsing

        Write-Host "         Installing Ollama..." -ForegroundColor Gray

        # Run the Ollama installer
        $process = Start-Process -FilePath $ollamaInstaller -ArgumentList "/SILENT" -Wait -PassThru -Verb RunAs

        Start-Sleep -Seconds 3
        Refresh-Path

        if (Test-CommandExists "ollama") {
            Write-OK "Ollama installed successfully"
        } else {
            # Check default path
            $ollamaDefaultPath = Join-Path $env:LOCALAPPDATA "Programs\Ollama"
            if (Test-Path (Join-Path $ollamaDefaultPath "ollama.exe")) {
                $env:Path += ";$ollamaDefaultPath"
                Write-OK "Ollama installed (added to PATH for this session)"
            } else {
                Write-Warn "Ollama installed but may need a restart to be found on PATH"
            }
        }
    }
    catch {
        Write-Fail "Could not download/install Ollama: $_"
        Write-Host ""
        Write-Host "         Please install Ollama manually:" -ForegroundColor Yellow
        Write-Host "         https://ollama.com/download" -ForegroundColor White
        Write-Host ""
        Write-Host "         After installing, run this installer again." -ForegroundColor Yellow
    }
}

# ══════════════════════════════════════════════════════════════
# STEP 3: Python dependencies
# ══════════════════════════════════════════════════════════════

Write-Step 3 $totalSteps "Installing Python libraries..."

$reqFile = Join-Path $ProjectDir "requirements.txt"
if (Test-Path $reqFile) {
    & $pythonCmd -m pip install --upgrade pip 2>&1 | Out-Null
    $pipResult = & $pythonCmd -m pip install -r $reqFile 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Warn "Retrying with --user flag..."
        & $pythonCmd -m pip install --user -r $reqFile
    }
    Write-OK "Python libraries installed"
} else {
    Write-Fail "requirements.txt not found at $reqFile"
}

# Also install PyInstaller for building the exe
Write-Host "         Installing PyInstaller (for building .exe)..." -ForegroundColor Gray
& $pythonCmd -m pip install pyinstaller 2>&1 | Out-Null
Write-OK "PyInstaller ready"

# ══════════════════════════════════════════════════════════════
# STEP 4: Ensure Ollama is running
# ══════════════════════════════════════════════════════════════

Write-Step 4 $totalSteps "Starting Ollama service..."

# Check if Ollama is already running
try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434" -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
    Write-OK "Ollama is already running"
}
catch {
    Write-Host "         Starting Ollama in the background..." -ForegroundColor Gray
    try {
        Start-Process "ollama" -ArgumentList "serve" -WindowStyle Hidden
        Start-Sleep -Seconds 3
        Write-OK "Ollama started"
    }
    catch {
        Write-Warn "Could not start Ollama automatically."
        Write-Warn "Please start Ollama manually before using the assistant."
    }
}

# ══════════════════════════════════════════════════════════════
# STEP 5: Pull the AI model
# ══════════════════════════════════════════════════════════════

Write-Step 5 $totalSteps "Downloading AI model (Llama 3.1 8B - ~4.7 GB)..."
Write-Host "         This is a one-time download and may take several minutes." -ForegroundColor Gray
Write-Host ""

try {
    & ollama pull llama3.1:8b
    Write-OK "Model ready"
}
catch {
    Write-Warn "Could not pull model. Make sure Ollama is running and try:"
    Write-Warn "  ollama pull llama3.1:8b"
}

# ══════════════════════════════════════════════════════════════
# Cleanup and finish
# ══════════════════════════════════════════════════════════════

# Clean up temp files
Remove-Item -Recurse -Force $TempDir -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "  ============================================" -ForegroundColor Green
Write-Host "    Setup Complete!" -ForegroundColor Green
Write-Host "  ============================================" -ForegroundColor Green
Write-Host ""
Write-Host "  To start the assistant:" -ForegroundColor White
Write-Host ""
Write-Host "    Option 1: Double-click  run.bat" -ForegroundColor Yellow
Write-Host "    Option 2: Run           python main.py" -ForegroundColor Yellow
Write-Host ""
Write-Host "  To build a standalone .exe:" -ForegroundColor White
Write-Host "    Run:  python build.py" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Ollama needs to be running for the AI chat" -ForegroundColor Gray
Write-Host "  to work. It usually starts automatically." -ForegroundColor Gray
Write-Host ""
Write-Host "  ============================================" -ForegroundColor Green
Write-Host ""
