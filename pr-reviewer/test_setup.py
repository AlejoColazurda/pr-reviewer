#!/usr/bin/env python3
"""
Test script to verify PR Reviewer setup and functionality
Run this after setup to ensure everything is working correctly
"""

import os
import sys
import json
import requests
import subprocess
from pathlib import Path

def print_status(message, status="INFO"):
    colors = {
        "INFO": "\033[94m",
        "SUCCESS": "\033[92m", 
        "WARNING": "\033[93m",
        "ERROR": "\033[91m",
        "END": "\033[0m"
    }
    print(f"{colors.get(status, '')}{status}: {message}{colors['END']}")

def check_python_deps():
    """Check if Python dependencies are installed"""
    print_status("Checking Python dependencies...")
    
    try:
        import fastapi
        import uvicorn
        import git
        import openai
        import yaml
        import pandas
        print_status("All Python dependencies found", "SUCCESS")
        return True
    except ImportError as e:
        print_status(f"Missing Python dependency: {e}", "ERROR")
        return False

def check_backend_config():
    """Check backend configuration"""
    print_status("Checking backend configuration...")
    
    env_path = Path("backend/.env")
    if not env_path.exists():
        print_status("backend/.env not found. Copy from backend/.env.example", "WARNING")
        return False
    
    # Check if API key is configured
    with open(env_path) as f:
        content = f.read()
        if "sk-proj-XXXXXXX" in content:
            print_status("OpenAI API key not configured in backend/.env", "WARNING")
            return False
    
    print_status("Backend configuration looks good", "SUCCESS")
    return True

def check_frontend_deps():
    """Check if frontend dependencies are installed"""
    print_status("Checking frontend dependencies...")
    
    node_modules = Path("frontend/node_modules")
    if not node_modules.exists():
        print_status("Frontend dependencies not installed. Run 'cd frontend && npm install'", "ERROR")
        return False
    
    print_status("Frontend dependencies found", "SUCCESS")
    return True

def test_backend_startup():
    """Test if backend starts correctly"""
    print_status("Testing backend startup...")
    
    try:
        # Start backend in background
        process = subprocess.Popen(
            ["python", "-m", "uvicorn", "app:app", "--port", "8001"],
            cwd="backend",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Wait a bit for startup
        import time
        time.sleep(3)
        
        # Test health endpoint
        try:
            response = requests.get("http://localhost:8001/health", timeout=5)
            if response.status_code == 200:
                health_data = response.json()
                print_status(f"Backend health check passed: {health_data.get('status')}", "SUCCESS")
                success = True
            else:
                print_status(f"Health check failed with status {response.status_code}", "ERROR")
                success = False
        except requests.RequestException as e:
            print_status(f"Failed to connect to backend: {e}", "ERROR")
            success = False
        
        # Clean up
        process.terminate()
        process.wait()
        
        return success
        
    except Exception as e:
        print_status(f"Backend startup test failed: {e}", "ERROR")
        return False

def test_analyzer():
    """Test analyzer functionality"""
    print_status("Testing analyzer...")
    
    try:
        sys.path.append("backend")
        from analyzer import extract_js_ts_exports, detect_sql_breaks
        
        # Test JS extraction
        js_code = """
        export function testFunc(a, b) { return a + b; }
        export const arrow = (x) => x * 2;
        """
        
        exports = extract_js_ts_exports(js_code)
        if "testFunc" in exports and exports["testFunc"] == 2:
            print_status("JS/TS extraction test passed", "SUCCESS")
        else:
            print_status("JS/TS extraction test failed", "ERROR")
            return False
        
        # Test SQL detection
        sql_code = "DROP TABLE users; ALTER TABLE posts DROP COLUMN content;"
        changes = detect_sql_breaks(sql_code, "test.sql")
        if len(changes) >= 2:
            print_status("SQL breaking change detection passed", "SUCCESS")
        else:
            print_status("SQL detection test failed", "ERROR")
            return False
        
        return True
        
    except Exception as e:
        print_status(f"Analyzer test failed: {e}", "ERROR")
        return False

def test_summarize_endpoint():
    """Test the summarize endpoint with demo data"""
    print_status("Testing summarize endpoint...")
    
    try:
        # Start backend in background
        process = subprocess.Popen(
            ["python", "-m", "uvicorn", "app:app", "--port", "8002"],
            cwd="backend", 
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        import time
        time.sleep(3)
        
        # Test summarize with sample data
        test_data = {
            "findings": [
                {
                    "file": "api.ts",
                    "kind": "express_route_removed", 
                    "detail": "GET /v1/users",
                    "severity": "high"
                }
            ]
        }
        
        response = requests.post(
            "http://localhost:8002/summarize",
            json=test_data,
            timeout=10
        )
        
        if response.status_code == 200:
            summary = response.json()
            if summary.get("ok") and "summary" in summary:
                print_status("Summarize endpoint test passed", "SUCCESS")
                success = True
            else:
                print_status("Summarize returned invalid response", "ERROR")
                success = False
        else:
            print_status(f"Summarize failed with status {response.status_code}", "ERROR")
            success = False
        
        # Clean up
        process.terminate()
        process.wait()
        
        return success
        
    except Exception as e:
        print_status(f"Summarize endpoint test failed: {e}", "ERROR")
        return False

def main():
    """Run all tests"""
    print_status("🔍 PR Reviewer Setup Test", "INFO")
    print("=" * 50)
    
    tests = [
        ("Python Dependencies", check_python_deps),
        ("Backend Configuration", check_backend_config), 
        ("Frontend Dependencies", check_frontend_deps),
        ("Backend Startup", test_backend_startup),
        ("Analyzer Functionality", test_analyzer),
        ("Summarize Endpoint", test_summarize_endpoint),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        if test_func():
            passed += 1
    
    print("\n" + "=" * 50)
    print_status(f"Tests passed: {passed}/{total}", "SUCCESS" if passed == total else "WARNING")
    
    if passed == total:
        print_status("🎉 All tests passed! Your PR Reviewer setup is ready.", "SUCCESS")
        print("\nNext steps:")
        print("1. Start backend: cd backend && source .venv/bin/activate && uvicorn app:app --reload")
        print("2. Start frontend: cd frontend && npm run dev") 
        print("3. Open http://localhost:5173")
    else:
        print_status("❌ Some tests failed. Check the errors above.", "ERROR")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())