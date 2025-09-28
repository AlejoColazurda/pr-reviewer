#!/bin/bash

# PR Reviewer - Setup Script
# This script sets up the development environment for both backend and frontend

set -e

echo "🚀 Setting up PR Reviewer development environment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if required tools are installed
check_requirements() {
    print_status "Checking requirements..."
    
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is required but not installed"
        exit 1
    fi
    
    if ! command -v node &> /dev/null; then
        print_error "Node.js is required but not installed"
        exit 1
    fi
    
    if ! command -v npm &> /dev/null; then
        print_error "npm is required but not installed"
        exit 1
    fi
    
    if ! command -v git &> /dev/null; then
        print_error "Git is required but not installed"
        exit 1
    fi
    
    print_success "All requirements satisfied"
}

# Setup backend
setup_backend() {
    print_status "Setting up backend..."
    
    cd backend
    
    # Create virtual environment
    print_status "Creating Python virtual environment..."
    python3 -m venv .venv
    
    # Activate virtual environment
    print_status "Activating virtual environment..."
    source .venv/bin/activate
    
    # Upgrade pip
    print_status "Upgrading pip..."
    pip install --upgrade pip
    
    # Install dependencies
    print_status "Installing Python dependencies..."
    pip install -r requirements.txt
    
    # Setup .env file
    if [ ! -f ".env" ]; then
        print_status "Creating backend/.env file..."
        cp .env.example .env
        print_warning "Please edit backend/.env and add your OpenAI API key"
    else
        print_warning "backend/.env already exists, skipping creation"
    fi
    
    cd ..
    print_success "Backend setup complete"
}

# Setup frontend
setup_frontend() {
    print_status "Setting up frontend..."
    
    cd frontend
    
    # Install dependencies
    print_status "Installing Node.js dependencies..."
    npm install
    
    # Setup .env file
    if [ ! -f ".env" ]; then
        print_status "Creating frontend/.env file..."
        cp .env.example .env
    else
        print_warning "frontend/.env already exists, skipping creation"
    fi
    
    cd ..
    print_success "Frontend setup complete"
}

# Main setup
main() {
    check_requirements
    setup_backend
    setup_frontend
    
    print_success "Setup complete! 🎉"
    echo ""
    echo "Next steps:"
    echo "1. Edit backend/.env and add your OpenAI API key"
    echo "2. Start the backend: cd backend && source .venv/bin/activate && uvicorn app:app --reload"
    echo "3. Start the frontend: cd frontend && npm run dev"
    echo "4. Open http://localhost:5173 in your browser"
    echo ""
    echo "For more information, see README.md"
}

main "$@"