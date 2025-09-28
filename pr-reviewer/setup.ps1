# PR Reviewer - Setup Script for Windows PowerShell
# This script sets up the development environment for both backend and frontend

param(
    [switch]$SkipChecks
)

function Write-Status {
    param($Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param($Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param($Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param($Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Test-Command {
    param($Command)
    try {
        Get-Command $Command -ErrorAction Stop | Out-Null
        return $true
    } catch {
        return $false
    }
}

function Test-Requirements {
    Write-Status "Checking requirements..."
    
    $missing = @()
    
    if (-not (Test-Command "python")) {
        if (-not (Test-Command "python3")) {
            $missing += "Python 3"
        }
    }
    
    if (-not (Test-Command "node")) {
        $missing += "Node.js"
    }
    
    if (-not (Test-Command "npm")) {
        $missing += "npm"
    }
    
    if (-not (Test-Command "git")) {
        $missing += "Git"
    }
    
    if ($missing.Count -gt 0) {
        Write-Error "Missing required tools: $($missing -join ', ')"
        Write-Error "Please install them and run this script again"
        exit 1
    }
    
    Write-Success "All requirements satisfied"
}

function Setup-Backend {
    Write-Status "Setting up backend..."
    
    Set-Location backend
    
    # Create virtual environment
    Write-Status "Creating Python virtual environment..."
    $pythonCmd = if (Test-Command "python3") { "python3" } else { "python" }
    & $pythonCmd -m venv .venv
    
    # Activate virtual environment
    Write-Status "Activating virtual environment..."
    & .\.venv\Scripts\Activate.ps1
    
    # Upgrade pip
    Write-Status "Upgrading pip..."
    python -m pip install --upgrade pip
    
    # Install dependencies
    Write-Status "Installing Python dependencies..."
    pip install -r requirements.txt
    
    # Setup .env file
    if (-not (Test-Path ".env")) {
        Write-Status "Creating backend/.env file..."
        Copy-Item .env.example .env
        Write-Warning "Please edit backend/.env and add your OpenAI API key"
    } else {
        Write-Warning "backend/.env already exists, skipping creation"
    }
    
    Set-Location ..
    Write-Success "Backend setup complete"
}

function Setup-Frontend {
    Write-Status "Setting up frontend..."
    
    Set-Location frontend
    
    # Install dependencies
    Write-Status "Installing Node.js dependencies..."
    npm install
    
    # Setup .env file
    if (-not (Test-Path ".env")) {
        Write-Status "Creating frontend/.env file..."
        Copy-Item .env.example .env
    } else {
        Write-Warning "frontend/.env already exists, skipping creation"
    }
    
    Set-Location ..
    Write-Success "Frontend setup complete"
}

function Main {
    Write-Host "🚀 Setting up PR Reviewer development environment..." -ForegroundColor Cyan
    
    if (-not $SkipChecks) {
        Test-Requirements
    }
    
    Setup-Backend
    Setup-Frontend
    
    Write-Success "Setup complete! 🎉"
    Write-Host ""
    Write-Host "Next steps:"
    Write-Host "1. Edit backend\.env and add your OpenAI API key"
    Write-Host "2. Start the backend:"
    Write-Host "   cd backend"
    Write-Host "   .\.venv\Scripts\Activate.ps1"
    Write-Host "   uvicorn app:app --reload"
    Write-Host "3. Start the frontend: cd frontend && npm run dev"
    Write-Host "4. Open http://localhost:5173 in your browser"
    Write-Host ""
    Write-Host "For more information, see README.md"
}

try {
    Main
} catch {
    Write-Error "Setup failed: $_"
    exit 1
}