#!/usr/bin/env python3
"""
Frontend setup script for Academic Paper Manager
Handles Node.js and npm setup issues
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(command, cwd=None, shell=True):
    """Run a command and return success status"""
    try:
        if isinstance(command, str):
            cmd = command
        else:
            cmd = command if shell else command
        
        result = subprocess.run(
            cmd,
            cwd=cwd,
            shell=shell,
            check=True,
            capture_output=True,
            text=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr
    except FileNotFoundError:
        return False, "Command not found"

def find_npm():
    """Find npm executable on the system"""
    # Common npm locations on Windows
    npm_candidates = [
        "npm",
        "npm.cmd",
        "npm.exe",
        shutil.which("npm"),
        "C:\\Program Files\\nodejs\\npm.cmd",
        "C:\\Program Files (x86)\\nodejs\\npm.cmd",
        os.path.expanduser("~\\AppData\\Roaming\\npm\\npm.cmd"),
    ]
    
    for npm_path in npm_candidates:
        if npm_path and Path(npm_path).exists():
            success, _ = run_command(f'"{npm_path}" --version')
            if success:
                return npm_path
        elif npm_path:
            success, _ = run_command(f"{npm_path} --version")
            if success:
                return npm_path
    
    return None

def setup_frontend():
    """Setup frontend dependencies"""
    print("⚛️ Frontend Setup")
    print("-" * 30)
    
    frontend_dir = Path("frontend")
    if not frontend_dir.exists():
        print("✗ Frontend directory not found")
        return False
    
    # Check Node.js
    print("Checking Node.js...")
    success, output = run_command("node --version")
    if not success:
        print("✗ Node.js not found. Please install from https://nodejs.org/")
        return False
    
    node_version = output.strip()
    print(f"✓ Node.js {node_version}")
    
    # Find npm
    print("Looking for npm...")
    npm_path = find_npm()
    
    if not npm_path:
        print("✗ npm not found. Trying alternative approaches...")
        
        # Try using npx to install dependencies
        print("Trying npx...")
        success, _ = run_command("npx --version")
        if success:
            print("✓ Found npx, using it to install dependencies")
            success, output = run_command("npx npm install", cwd=frontend_dir)
            if success:
                print("✓ Dependencies installed via npx")
                return True
        
        # Try using corepack (newer Node.js versions)
        print("Trying corepack...")
        success, _ = run_command("corepack --version")
        if success:
            print("✓ Found corepack, enabling npm")
            run_command("corepack enable")
            success, output = run_command("npm install", cwd=frontend_dir)
            if success:
                print("✓ Dependencies installed via corepack")
                return True
        
        print("✗ Could not find a way to install npm dependencies")
        print("Please ensure npm is properly installed and in your PATH")
        return False
    
    print(f"✓ Found npm at: {npm_path}")
    
    # Install dependencies
    print("Installing frontend dependencies...")
    if npm_path.endswith('.cmd') or ' ' in npm_path:
        cmd = f'"{npm_path}" install'
    else:
        cmd = f"{npm_path} install"
    
    success, output = run_command(cmd, cwd=frontend_dir)
    
    if success:
        print("✓ Frontend dependencies installed successfully")
        
        # Try to build frontend
        print("Building frontend...")
        if npm_path.endswith('.cmd') or ' ' in npm_path:
            build_cmd = f'"{npm_path}" run build'
        else:
            build_cmd = f"{npm_path} run build"
        
        success, output = run_command(build_cmd, cwd=frontend_dir)
        if success:
            print("✓ Frontend built successfully")
            
            # Copy to backend static directory
            dist_dir = frontend_dir / "dist"
            static_dir = Path("backend/app/static")
            
            if dist_dir.exists():
                if static_dir.exists():
                    shutil.rmtree(static_dir)
                shutil.copytree(dist_dir, static_dir)
                print("✓ Frontend files copied to backend")
        else:
            print("⚠ Frontend build failed, but dependencies are installed")
            print("You can build manually later with: npm run build")
        
        return True
    else:
        print(f"✗ Failed to install dependencies: {output}")
        return False

def main():
    """Main frontend setup function"""
    print("🎨 Academic Paper Manager - Frontend Setup")
    print("=" * 50)
    
    success = setup_frontend()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ Frontend setup completed!")
        print("\nYou can now run the full application with:")
        print("  python main.py")
    else:
        print("❌ Frontend setup failed!")
        print("\nYou can still run the backend-only version with:")
        print("  python main.py --no-frontend")
        print("\nTo fix frontend issues:")
        print("1. Ensure Node.js is installed from https://nodejs.org/")
        print("2. Restart your terminal/command prompt")
        print("3. Run this script again")
    
    print("=" * 50)

if __name__ == "__main__":
    main()