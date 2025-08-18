#!/usr/bin/env python3
"""
Comprehensive test runner for Academic Paper Manager
Runs backend and frontend tests with coverage reporting
"""

import os
import sys
import subprocess
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

def run_command(command, cwd=None, check=True):
    """Run a shell command and return the result."""
    print(f"Running: {command}")
    if cwd:
        print(f"Working directory: {cwd}")
    
    result = subprocess.run(
        command,
        shell=True,
        cwd=cwd,
        check=check
    )
    
    return result

def run_backend_tests():
    """Run backend Python tests."""
    print("Running backend tests...")
    print("-" * 30)
    
    try:
        # Install test dependencies
        run_command(f"{sys.executable} -m pip install pytest pytest-cov pytest-asyncio", cwd=PROJECT_ROOT)
        
        # Run tests with coverage
        result = run_command(
            f"{sys.executable} -m pytest backend/tests/ -v --cov=backend/app --cov-report=html --cov-report=term",
            cwd=PROJECT_ROOT,
            check=False
        )
        
        print(f"Backend tests completed with exit code: {result.returncode}")
        return result.returncode == 0
        
    except Exception as e:
        print(f"Backend tests failed: {e}")
        return False

def run_frontend_tests():
    """Run frontend JavaScript/TypeScript tests."""
    print("Running frontend tests...")
    print("-" * 30)
    
    try:
        # Install dependencies
        run_command("npm install", cwd=FRONTEND_DIR)
        
        # Run tests with coverage
        result = run_command("npm run test:run -- --coverage", cwd=FRONTEND_DIR, check=False)
        
        print(f"Frontend tests completed with exit code: {result.returncode}")
        return result.returncode == 0
        
    except Exception as e:
        print(f"Frontend tests failed: {e}")
        return False

def run_integration_tests():
    """Run integration tests."""
    print("Running integration tests...")
    print("-" * 30)
    
    try:
        # Run integration tests (if they exist)
        integration_test_dir = PROJECT_ROOT / "tests" / "integration"
        if integration_test_dir.exists():
            result = run_command(
                f"{sys.executable} -m pytest tests/integration/ -v",
                cwd=PROJECT_ROOT,
                check=False
            )
            return result.returncode == 0
        else:
            print("No integration tests found, skipping...")
            return True
            
    except Exception as e:
        print(f"Integration tests failed: {e}")
        return False

def run_linting():
    """Run code linting and formatting checks."""
    print("Running linting and formatting checks...")
    print("-" * 30)
    
    backend_lint_success = True
    frontend_lint_success = True
    
    try:
        # Backend linting
        print("Checking backend code...")
        run_command(f"{sys.executable} -m pip install black flake8 mypy", cwd=PROJECT_ROOT)
        
        # Check formatting with black
        result = run_command("black --check backend/", cwd=PROJECT_ROOT, check=False)
        if result.returncode != 0:
            print("Backend code formatting issues found. Run 'black backend/' to fix.")
            backend_lint_success = False
        
        # Check with flake8
        result = run_command("flake8 backend/ --max-line-length=100", cwd=PROJECT_ROOT, check=False)
        if result.returncode != 0:
            print("Backend linting issues found.")
            backend_lint_success = False
        
    except Exception as e:
        print(f"Backend linting failed: {e}")
        backend_lint_success = False
    
    try:
        # Frontend linting
        print("Checking frontend code...")
        result = run_command("npm run lint", cwd=FRONTEND_DIR, check=False)
        if result.returncode != 0:
            print("Frontend linting issues found.")
            frontend_lint_success = False
        
    except Exception as e:
        print(f"Frontend linting failed: {e}")
        frontend_lint_success = False
    
    return backend_lint_success and frontend_lint_success

def generate_test_report():
    """Generate comprehensive test report."""
    print("Generating test report...")
    
    report = {
        "timestamp": subprocess.check_output(["date"], text=True).strip(),
        "platform": subprocess.check_output(["python", "--version"], text=True).strip(),
        "tests": {
            "backend": {"status": "unknown", "coverage": None},
            "frontend": {"status": "unknown", "coverage": None},
            "integration": {"status": "unknown"},
            "linting": {"status": "unknown"}
        }
    }
    
    # Try to read coverage reports
    try:
        # Backend coverage
        backend_coverage_file = PROJECT_ROOT / "htmlcov" / "index.html"
        if backend_coverage_file.exists():
            report["tests"]["backend"]["coverage_report"] = str(backend_coverage_file)
    except:
        pass
    
    try:
        # Frontend coverage
        frontend_coverage_file = FRONTEND_DIR / "coverage" / "index.html"
        if frontend_coverage_file.exists():
            report["tests"]["frontend"]["coverage_report"] = str(frontend_coverage_file)
    except:
        pass
    
    # Save report
    report_file = PROJECT_ROOT / "test_report.json"
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"Test report saved to: {report_file}")

def main():
    """Main test runner function."""
    print("Academic Paper Manager Test Suite")
    print("=" * 50)
    
    results = {
        "backend": False,
        "frontend": False,
        "integration": False,
        "linting": False
    }
    
    # Run all test suites
    results["backend"] = run_backend_tests()
    results["frontend"] = run_frontend_tests()
    results["integration"] = run_integration_tests()
    results["linting"] = run_linting()
    
    # Generate report
    generate_test_report()
    
    # Summary
    print("\n" + "=" * 50)
    print("Test Results Summary:")
    print("-" * 20)
    
    all_passed = True
    for test_type, passed in results.items():
        status = "PASS" if passed else "FAIL"
        print(f"{test_type.capitalize()}: {status}")
        if not passed:
            all_passed = False
    
    print("-" * 20)
    overall_status = "PASS" if all_passed else "FAIL"
    print(f"Overall: {overall_status}")
    print("=" * 50)
    
    # Exit with appropriate code
    sys.exit(0 if all_passed else 1)

if __name__ == "__main__":
    main()